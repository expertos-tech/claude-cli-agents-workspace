# Plano: o que não se perde do request `scripts-given-repo-and-path`

Este plano guarda, sem resumo, tudo o que o request `scripts-given-repo-and-path` produziu e que não foi para os
scripts independentes (`components/scripts/`). Ele existe para que
o request possa ser cancelado sem perda: as decisões, o inventário, os cenários e o código ficam aqui, versionados, e a
branch remota fica como histórico.

## 1. Por que este plano existe

- O request `scripts-given-repo-and-path` (em `doing`) construiu, no produto, as bibliotecas da branch de trabalho
  (`workspace/scripts/workbranch/`), a entrada `workspace/scripts/work-branch.py` com os perfis do produto e do
  mantenedor, o `check-push` do `git-flow.py` e as suítes de teste de tudo isso. Nada disso entrou no `developer`.
- Em 2026-12-13 o dono decidiu que os scripts que controlam o fluxo ficam juntos, em `components/scripts/`,
  mantidos por agentes que leem só aquela pasta; o mantenedor e o produto passam a usá-la quando o dono autorizar.
- As bibliotecas foram copiadas para `components/scripts/workbranch/` e evoluíram lá; o resto do que o request fez virou
  componentes novos de `components/scripts/`, escritos de novo a partir do contrato, não copiados.
- O dono decidiu cancelar o request e não levar o código dele para o `developer`. Este plano é a ressalva: o que não
  existe em nenhum outro lugar fica escrito aqui antes do cancelamento.

## 2. A branch remota

- Branch: `refactor/scripts-given-repo-and-path`, último commit `3cf8a8b` (`docs(requests): scripts-given-repo-and-path,
  step3 done`), saída do `developer` em `8edeb93`.
- Clone local: `.work/clones/2026-12-10-scripts-given-repo-and-path/claude-cli-agents-workspace`, limpo, tudo enviado.
- 29 commits, 51 arquivos, 17104 linhas acrescentadas e 35 removidas. Os commits, em ordem (os de merge do `developer`
  omitidos):

  - `920d021` docs(requests): scripts-given-repo-and-path, the inventory and the owner's decisions of the work branch
  - `c31d76a` docs(requests): scripts-given-repo-and-path, the work branches synced first; step1 done
  - `190b8b3` chore(requests): scripts-given-repo-and-path, step2 started
  - `68a3970` feat(scripts): the work branch libraries, their common part and the record
  - `ffd67a2` test(scripts): the work branch suite gives the product's scripts as paths
  - `00ff87b` feat(scripts): the work branch libraries: life, hooks, leave, push, place, run, link, transition
  - `dd6a1e0` docs(requests): scripts-given-repo-and-path, the owner's definition of a regression
  - `66f322a` fix(scripts): a transition commit leaves the person's other files untouched
  - `ed1ebf0` docs(requests): scripts-given-repo-and-path, where step2 stopped
  - `06ba2b2` feat(scripts): work-branch.py, the product's entry of the work branch libraries, and its profile
  - `6fabc0e` fix(scripts): work-branch.py keeps what aiwp-cmds.sh does where no decision changed it
  - `5f8e4c3` docs(requests): scripts-given-repo-and-path, the scope of the entry and where step2 is
  - `3b2d589` feat(scripts): work-branch.py status and close carry the Docker copies and playgrounds
  - `9407f18` test(scripts): in-process tests of work-branch.py and the work branch libraries for the coverage gate
  - `1dbb5c2` test(scripts): the gate's suite expects the work branch suites
  - `714cbed` docs(requests): scripts-given-repo-and-path, one pattern for both sides (D-10) and step3
  - `0d3fb11` feat(scripts): the work branch entry runs a data root inside the work repository
  - `a5271cd` docs(requests): scripts-given-repo-and-path, the filter of branch types (D-11)
  - `a13d252` test(tests): the maintenance's work branch scenarios on the product's entry
  - `ad0b0d3` fix(scripts): a close run again deletes the merged branch an earlier close left
  - `acfe903` feat(scripts): the work branch entry starts a request by the person's decision
  - `3cf8a8b` docs(requests): scripts-given-repo-and-path, step3 done

## 3. O que foi para os scripts independentes

| No request (`workspace/scripts/`) | Nos scripts independentes (`components/scripts/`) | Como foi |
| --- | --- | --- |
| `workbranch/` (12 módulos: `common`, `record`, `place`, `link`, `life`, `hooks`, `settings`, `push`, `leave`, `requests`, `transition`, `run`) | `workbranch/` | Copiado igual em `3cf8a8b`; depois as referências ao workspace saíram, os lugares e status passaram a vir da entrada e o push forçado saiu (`429a50eb`) |
| `tests/workbranch/` (`helpers.py`, `test-workbranch.sh`, `test_*.py`) | `workbranch/tests/` | Copiado igual; os programas externos viraram substitutos em `workbranch/tests/standins/` |
| `work-branch.py` (a entrada) e `work-branch.json` (o perfil do produto) | `workbranch/workbranch.py` com perfil em JSON (`05f23757`) | Escrito de novo, genérico, a partir das decisões D-10 e D-11; o original não foi copiado |
| `git-flow.py` `check-push` | `flow/` (`check-push`, `check-create`, `start`, `check-commit`, `type`, tabela por `--table`) | Escrito de novo a partir do contrato |
| o leitor de linha de comando do `guard-bash.py`, usado por `place.py` | `shell-line/` | Escrito de novo a partir do contrato |
| `run-record.py` (`init`, `run`) | `run-record/` | Escrito de novo a partir do contrato |
| `index.py` e `lib/index-driver.sh` | `index/` | Escrito de novo a partir do contrato |
| P2, as publicações do fluxo (etapa 5) | `publication/` | Escrito de novo |
| P5, o ambiente da sessão (etapa 6) | `session-env/` | Escrito de novo |
| P6, o veredito do fluxo (etapa 6) | `flow-verdict/` | Escrito de novo |

## 4. O que não foi para os scripts independentes

O código completo de cada arquivo está no apêndice C: o arquivo inteiro quando é novo, o diff quando o request só
mudou um arquivo que já existia.

| Arquivo | Linhas | O que é |
| --- | --- | --- |
| `workspace/scripts/work-branch.py` | 2337 | A entrada do produto: liga a organização do workspace aos parâmetros das bibliotecas; `open`, `run`, `status`, `push`, `close`, `merged`, `index`, `drop`, `archive`, os hooks, o stop check, as partes Docker de `status` e `close` |
| `workspace/scripts/work-branch.json` | 57 | O perfil do produto: os caminhos dos programas do workspace e a organização |
| `tests/caw-work-branch.json` | 49 | O perfil do mantenedor sobre a mesma entrada (D-10): a fonte é a própria raiz, a pasta de dados `maintainers/` dentro do repositório de trabalho, a transição no `developer` da raiz, a lista de tipos de branch (D-11) |
| `tests/test-caw-work-branch.sh` | 2163 | Os 62 cenários do comportamento do mantenedor (`tests/test-caw-work.sh` portado), cada diferença marcada com a decisão do dono |
| `workspace/scripts/tests/work-branch/test-work-branch.sh` | 2581 | Os cenários da branch de trabalho do `test-aiwp-cmds.sh` portados para a entrada nova, cada diferença marcada |
| `workspace/scripts/tests/test_work_branch.py`, `test_work_branch_commands.py`, `test_work_branch_inside.py` | 679, 901, 600 | Testes no mesmo processo da entrada, para o gate de cobertura |
| `workspace/scripts/tests/test_workbranch_common.py`, `_life`, `_place`, `_push`, `_requests`, `_transition` | 229, 446, 383, 416, 422, 646 | Testes no mesmo processo das bibliotecas, para o gate de cobertura |
| `workspace/scripts/tests/workbranch_fake.py` | 305 | Os substitutos dos programas externos usados pelos testes no mesmo processo |
| `workspace/scripts/git-flow.py`, `tests/test_git_flow.py` | diff de 58 e 56 | O `check-push` do fluxo: só a própria branch, nunca forçado |
| `workspace/scripts/index.py`, `tests/test_index.py` | diff de 6 e 6 | O ajuste do índice que a entrada usa |
| `workspace/scripts/check-workspace.sh`, `tests/check-workspace/test-check-workspace.sh` | diff de 4 e 4 | As suítes da branch de trabalho no gate do produto |
| `workspace/scripts/README.md` | diff de 1 | A linha de `work-branch.py` |
| `tests/proofs.json`, `tests/test-proofs.py` | diff de 20 e 7 | A área de prova `work-branch` |
| `maintainers/requests/doing/scripts-given-repo-and-path.md`, `maintainers/requests/index.json` | | O request e a entrada do índice: apêndices A e B |

## 5. O que continua pendente fora dos scripts independentes

Do request original, isto não foi para `components/scripts/` e continua valendo:

1. BR-6: a varredura de termos da empresa sai do mantenedor por inteiro: a varredura do que sai de um clone no push,
   `push --accept-terms` e a lista aceita, `repo-terms` de `tests/check.sh` e a lista que ele grava para o gate do
   produto, `tests/lib/terms.sh`, e toda regra, skill e documento do mantenedor que os cite. Em 2026-12-13 continuam
   todos no `developer` (`tests/lib/terms.sh` e 17 menções a `accept-terms` em `tests/caw-work.sh`).
2. Etapa 4: a troca das skills, regras, hooks e documentos dos dois lados para as entradas novas; agora, para os
   componentes de `components/scripts/`. `workspace/scripts/aiwp-cmds.sh` e `tests/caw-work.sh` continuam como estão até lá
   (D-1).
3. Etapa 6: o resto do inventário. Cada script do produto e do mantenedor que ainda deduz raiz, pasta de dados,
   clones, projetos, estado, prefixo de configuração, remoto ou nome de clone de onde está (as tabelas de "Findings",
   apêndice A), com P5 e P6 do lado do mantenedor (`tests/caw-guard.py`, que repete o corpo de `flow_verdict` e tem
   sua própria cópia de `session-env`).
4. As cópias dentro do mantenedor listadas em "Findings": o teste de "raiz principal de um clone de trabalho" seis
   vezes, a leitura do idioma três vezes, o nome do clone seis vezes, a abertura de um clone duas vezes.
5. Os fechamentos de etapa registrados: um ensaio inteiro do fluxo depois que o plano `promote-base-from-changelog`
   entrar no `developer`; o gate do produto rodado uma vez, no fim da última etapa que mexe nos scripts do produto.
6. A janela do apagamento da branch integrada no fechamento (`components/scripts/workbranch`, `05f23757`): um push simples, feito
   só enquanto o remoto ainda está no commit julgado integrado; o git não tem apagamento condicional que não seja um
   push forçado, então um commit enviado entre a checagem e o apagamento pode se perder.

## 6. O cancelamento, como foi feito (2026-12-13)

- `6a922dd` "chore(requests): put back scripts-given-repo-and-path" (`bash tests/caw-work.sh close
  2026-12-10-scripts-given-repo-and-path --discard`): o request voltou para `to-do` e o clone saiu.
- `96afa41` "chore(requests): drop scripts-given-repo-and-path": o request está em `maintainers/archive/dropped/`.
- As branches remotas `refactor/scripts-given-repo-and-path` e `feat/execute-before-action` foram apagadas pelo dono,
  no terminal. Tudo o que a primeira tinha está neste plano (o apêndice C com cada arquivo novo inteiro e o diff de cada
  alterado, o apêndice D com as bibliotecas originais; conferido por script, nenhum dos 51 arquivos faltando); perdeu-se
  só o histórico intermediário dos commits. Os 4 commits só da segunda (`6d69883`, `88f379a`, `7a8b7b8`, `0cbb0c8`: o
  nome `execute-before-action.sh`, a seção de conflitos de regras e scripts, o script primeiro no merge) foram
  descartados com ela e com o stash da raiz, por decisão do dono: o caminho seguiu com `execute-before-commit.sh`.
- O clone `.work/clones/2026-12-13-execute-before-action` saiu (`close --discard`).
- `aea11f4`: as dependências saíram do índice: o `after` de `bugfix-flow`, `custom-my-scripts` e
  `multi-step-requests`, o `notWith` de `run-commit-message-not-a-path`; o `custom-my-scripts` voltou a ser elegível.

## 7. Decisões

- D-1, o drop: feito (`96afa41`).
- D-2, manter a branch remota: revista pelo dono; a branch foi apagada, depois de conferido que o conteúdo está todo
  neste plano.
- D-3, fechar o clone: feito.
- D-4, a dependência de `custom-my-scripts`: tirada (`aea11f4`); a ordem se decide quando existir o request que leva
  os componentes de `components/scripts/` ao mantenedor e ao produto.
- D-5: os itens da seção 5 viram requests próprios quando o dono pedir, cada um com este plano como referência.
- D-6, este plano no `developer` e no índice: feito (`9459108`).

## 8. As medições do tempo de teste

O motivo de tudo: o request `scripts-given-repo-and-path` gastou horas de teste para um trabalho que caberia em
minutos. As medições abaixo vêm de registros de execução reais (`run-record.py`), das transcrições das sessões e de um
teste refeito fora do fluxo, em `tmp/`. Os registros e o teste foram apagados depois; os números ficam aqui.

### 8.1. O request original

O registro do clone do request: 299 passos, 446 minutos só de teste. Os comandos mais pesados:

| Vezes | Minutos | Comando |
| --- | --- | --- |
| 14 | 112,6 | `test-work-branch.sh` inteiro |
| 6 | 100,3 | `check.sh --part product` (o gate do produto) |
| 20 | 92,6 | `test-workbranch.sh` inteiro |
| 6 | 44,0 | `test-caw-work-branch.sh` |
| 3 | 32,0 | `test-caw-work.sh` |
| 1 | 17,0 | os defeitos plantados do gate |
| 7 | 13,2 | `validate.sh --only coverage` |

Por etapa: step1 21 execuções e 0,2 minuto; step2 168 e 170,3 minutos; step3 110 e 275,7 minutos. Dois commits só de
documentação (`714cbed` e `a5271cd`, as decisões D-10 e D-11) custaram perto de 50 minutos de teste cada.

### 8.2. O mesmo trabalho com a regra nova

Um clone do `developer` em `tmp/`, sem remoto real, fora do fluxo (sem `caw-work.sh`, sem push), e um subagente que
seguia as regras do clone como o developer do request. No step1 e no step2 ele recebeu o código pronto, sem commit, e
seguiu o fluxo dali (testes e commit); no step3 recebeu só a especificação (as decisões D-10 e D-11 e o texto da etapa)
e desenvolveu.

| Etapa | Original | Novo | Redução |
| --- | --- | --- | --- |
| step1 (código pronto) | 21 execuções, 0,2 min | 6 execuções, 0,0 min | — |
| step2 (código pronto) | 168 execuções, 170,3 min | 36 execuções, 15,5 min | 91% |
| step3 (desenvolvido da especificação) | 110 execuções, 275,7 min | 36 execuções, ~8,2 min | 97% |
| Total | 446 min | ~24 min | ~95% |

O que aconteceu no caminho:

- No step2, a suíte de cenários da entrada falhou num cenário (a mensagem de recusa de um request que não pode
  começar). O código e o teste eram os do fim do step2 original, que passou lá: a diferença veio do `developer` ter
  andado. O original só ajustou isso no step3.
- O subagente então rodou o gate do produto: o request listava "the product gate" como prova do step2, e a skill
  `/request` mandava rodar "the ones the line below its heading names" e "the whole matrix" no fim da etapa, apesar da
  HARD RULE do script. O teste foi parado; a regra foi corrigida (`93826e2`: o que um request, uma etapa ou um plano
  listam nunca amplia o que o script indica) e o step2 refeito sobre ela, sem gate.
- Desvios do subagente, nenhum defeito novo do produto: a suíte inteira rodada de novo só para listar as falhas (~177
  s); `test-caw-guard.sh` rodado porque o request o listava (14 s, antes da correção); um merge refeito com amend, só
  local (efeito da montagem do teste, o código no stage durante a atualização); um `rm -rf` dentro de `bash -c`
  barrado por uma checagem de segurança do Claude Code e refeito com o caminho literal.

A comparação de código do step3, estática (a execução cruzada dos cenários foi interrompida sem resultado):

| | Original | Novo |
| --- | --- | --- |
| Linhas acrescentadas | ~5.000, em 4 commits | ~1.470, em 2 commits |
| `workbranch/requests.py` (`start`, elegibilidade) | criada | não existe: a lógica ficou na entrada, contra a D-10 ("cada peça na sua biblioteca") |
| Cenários do mantenedor | 62 | 26 |
| Testes no mesmo processo, para o gate de cobertura | ~1.000 linhas | nenhum |

Parte da redução veio de entregar menos e de receber as decisões prontas (no original elas nasceram no meio do step3).
O que o teste prova é o jeito de testar: o script antes de cada leva, uma suíte inteira só quando tudo nela é novo, e
depois de uma falha só o que falhou.

### 8.3. Um request que trocou de regra no meio

O request `2026-12-13-merge-takes-every-work` rodou parte no fluxo antigo e parte no novo (a troca por volta das
20:36, quando o `developer` com a regra entrou na branch):

| | Fluxo antigo | Fluxo novo |
| --- | --- | --- |
| Execuções de teste | 67 | 16 |
| Tempo de teste | 143,9 min | 8,5 min |
| `check.sh --part product` | 4 vezes, 54,3 min | nenhuma |
| `check.sh --merge` | 1 vez, 40,4 min | 1 vez, 1,7 min |
| `test-caw-work.sh` | 10 vezes, 38,6 min | 6 vezes, 0,5 min (todas com `--only`) |
| `test-aiwp-gate.sh` | 19 vezes, 8,8 min | 3 vezes, 5,9 min |

A comparação justa é a do `check.sh --merge`: o mesmo comando sobre quase o mesmo diff, de 40 para menos de 2
minutos, por pular as provas de área numa branch de trabalho. O `test-aiwp-gate.sh` é o teste mais lento que sobra
(um cenário leva de 2 a 4 minutos).

### 8.4. O que não muda: um request só de documentos

As duas sessões de `/caw-changelog-update` seguidas de `/caw-merge`: a de 2026-12-10 levou 160,5 minutos de sessão,
dos quais 144,6 parados à espera do `/caw-merge` e 8,6 no prompt do push, ~7,3 de trabalho; a de 2026-12-13, 8,8
minutos de sessão, ~5,7 de trabalho, com 5 versões numeradas e um conflito resolvido. As duas rodaram só validações e
lint: um trabalho só de documentos nunca disparou suíte, e a diferença entre elas está na espera, não no teste.

### 8.5. O que fica

- A regra que dá o ganho: `execute-before-commit.sh` antes de todo teste, só o que o diff tem, e nada que um request,
  uma etapa ou um plano listem a mais (`111a935`, `93826e2`; os requests abertos alinhados em `aea11f4`).
- O ajuste fino se faz no detalhe: uma etapa por vez, medida num caso real, com a tabela original contra novo.
- Ainda manda uma prova fixa: a regra do ensaio do fluxo (`.claude/rules/git.md` "Proofs") para um request que muda o
  git flow, e o `/promote` e o `/bugfix`, deixados como estão por decisão do dono.
- Uma melhoria possível: uma suíte que imprima a lista das falhas no fim tira o motivo de rodá-la de novo.

## Apêndice A: o request original, sem alteração

O arquivo `maintainers/requests/doing/scripts-given-repo-and-path.md` da branch, em `3cf8a8b`, em inglês como foi
salvo.

```markdown
# Functional request: every script runs on the repository and the path it is given

**Session:** rq-scripts-path | rq-given-path

This prompt is a development environment; our only concern is the security of the data.

Continues the survey of request `product-first-maintenance-rule` (its step3) and the plan `scripts-no-copy`.

## 1. Objective

A script runs on the repository and the path it is given, never on what it infers from where it lives or from a fixed
name. Today each script carries "where it runs" inside it (its root is the folder above it, the clone has a fixed name,
the base is `developer`, the requests live in `maintainers/` or `custom/`, the clone's settings use `caw.` or `aiwp.`),
so the product and the maintenance could not share one script for the same job: they became two copies that drifted,
and about 29 fixes of the maintenance never reached the product. The owner calls this a strong concept error.

## 3. Business rules

- BR-1: The rule: every script of the product (`workspace/scripts/`, its `lib/` and `facade/`) and of the maintenance
  (`tests/`, but the test suites and fixtures) takes the repository, the clone path, the base, the data root and the
  settings prefix it works on as input. The maintenance and the product differ only by what they pass, or by a
  `caw-<name>` script that loads the product's and implements only the difference.
- BR-2: Inventory first: every script that infers a location (from its own folder, a fixed name, a fixed branch, a
  fixed data root or settings prefix), each with the line, what it infers and the input that replaces it, written in
  "Findings" below, with the survey of the pairs already there.
- BR-3: The owner guides the work: each step starts by showing the owner, in plain text, what it will change in each
  script (the inputs, the rules each side keeps, examples of the result before and after), and changes code only with
  the owner's direction. The owner's decisions are written in this request.
- BR-4: A pair that does the same job: the rules only the maintenance has enter the product first, tested there
  first; the protections only the product has enter the maintenance; then the maintenance calls the product's script
  with its own inputs and keeps only the difference the owner decides.
- BR-5: Same input, same result: after each change, each side gives the same output as before for the same input,
  but what the owner decided.
- BR-6: The maintenance's company-terms scan is removed completely: the scan of what leaves a work clone at push,
  `push --accept-terms` and its accepted list, `repo-terms` of `tests/check.sh` and the list it writes for the
  product gate, `tests/lib/terms.sh`, and every rule, skill and document of the maintenance that names them. The
  product's check (`custom-terms` of its gate, the cleaning of `bug-report.py`) stays.

## 4. Acceptance criteria

- AC-1: Given "Findings", when read after step1, then each script that infers a location has its line, what it
  infers, the input that replaces it and the owner's decision.
- AC-2: Given a script changed, when it runs from another folder with its inputs given, then it works on what it was
  given; no line of it derives a location from its own folder or a fixed name, but a default the owner accepted.
- AC-3: Given the maintenance's new entry after step3, when the scenarios of `tests/test-caw-work.sh` of the work
  branch run against it, then they give the result they give against `tests/caw-work.sh`, but the differences the
  owner decided (D-3, D-7, D-8), each scenario that changes named with its decision; it calls the product's
  libraries, and each maintenance rule that entered the product has a scenario in the product's tests.
- AC-4: Given a maintenance work branch after step3, when a commit that carries `config/.env` is pushed, or a push
  names another work branch, then the push is refused.
- AC-5: Given a maintenance work branch after step4, when a commit is pushed, then no company-terms scan runs and no
  line about it prints; no maintenance script, rule, skill or document names the scan.
- AC-6: Given `tests/lib/flow.sh` after step5, when the flow rehearsal runs, then it passes with the publication on
  the product's scripts; a fix published while an earlier way down is pending is refused.
- AC-7: Given the product's new entry after step2, when the scenarios of
  `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh` of the work branch run against it, then they give the result
  they give against `workspace/scripts/aiwp-cmds.sh`, but the differences the owner decided, each named; each new
  library, copied to a folder outside the workspace and given its parameters, runs on what it was given.

## 7. Out of scope

- Moving the maintenance's scripts out of `tests/` (plan `maintenance-scripts-folder`).
- The choice of the proofs of a difference (P7: `tests/proofs.py` and the suite selection of the product's gate), a
  design change of the product's gate.
- Conflicts and duplicates of rules, skills and agents (request `maintainer-layer-conflicts`).

## Depends on

- product-first-maintenance-rule: the rule "the product first, the maintenance by reference" in the skills and the
  field `target` of the index.

## Findings

From the survey of `product-first-maintenance-rule` step3 (2026-12-09; line numbers of that commit). Pairs P4 and
P8 were done there, and the product's side of P5; P3 (the company-terms scan) is removed from the maintenance (BR-6);
P5 and P6 enter the inventory; P7 is out of scope.

### P6: the root guard's decision, `tests/caw-guard.py` and `workspace/scripts/guard-bash.py`

`tests/caw-guard.py` already loads the product's guard and adds only its difference (`developer` free at the root,
the maintenance's names); lines 200-208 repeat the body of `flow_verdict` (`guard-bash.py` 3574-3580). With the rule
of BR-1, `flow_verdict` takes the repository kinds to judge and the maintenance calls it.

### P5: the session environment, `tests/caw-guard.py` and `workspace/scripts/setup-claude.sh`

`product-first-maintenance-rule` brought the product's `write_session_env` (`setup-claude.sh`) to the maintenance's
rule: with the git facade missing it writes nothing. The maintenance still runs its own copy, `cmd_session_env` of
`tests/caw-guard.py` (the facade first on `PATH`, once per `CLAUDE_ENV_FILE`). With the rule of BR-1, the product's
logic takes the facade folder and the env file it is given, and the maintenance calls it.

### The locations each side infers

| Inferred today | Maintenance (`tests/caw-work.sh`) | Product (`workspace/scripts/aiwp-cmds.sh`) |
| --- | --- | --- |
| Root | the folder above the script (line 383) | the folder above the script |
| Clone | one per work, fixed name `claude-cli-agents-workspace` (`clone_dir`, line 386) | `.work/clones/<work>/<repo>`, several repos |
| Base | `developer` (61 mentions) | by the repo's kind (`git-flow.py` table) |
| Clone settings | `caw.branch`, `caw.base`, `caw.pushed`, `caw.flow`, `caw.proof`, `caw.tag` | `aiwp.*` |
| Requests | `maintainers/`, the same repository: start, put back, drop and archive are transition commits on `developer` | `custom/`, a repository of its own |

### P1: `tests/caw-work.sh` (2284 lines) and `workspace/scripts/aiwp-cmds.sh` (2248)

- Functions: 74 (1777 lines) in the maintenance, 82 (1881) in the product; 46 and 54 exist on one side only. Of the
  28 with the same name, 3 are identical (`die`, `flow_locks_apply`, `settings_language`), 3 similar (`works_json`,
  `copies_status`, `cmd_precommit`) and 22 do the same job with other rules (`open`, `close`, `run`, `push`,
  pre-push, `merged`, `drop`, `archive`, `status`, the clone hooks).
- History on `developer`: 41 commits on the maintenance's script (17 `fix`), 50 on the product's (22 `fix`), 12 on
  both. Fixes only in the maintenance include: start over refuses a clone with no recorded push; `run` takes only a
  closed list of commands and exact git options and never pushes around the clone's hooks; close deletes read-only
  trees before the branch; a promotion publishes only a sha whose planned proof passed.
- Only in the maintenance: never a force push (a rewrite of pushed commits is refused, with how to keep the change);
  the company-terms scan of what leaves, with the owner's acceptance; `run` by an allow-list, paths inside the clone,
  the proof record and the index merge-driver check; close against `origin/<base>`, deleting the merged remote
  branch; transition commits checked against `origin/developer` by `index.py shape`; `start` as its own command,
  `publish`, `push --accept-terms`.
- Only in the product: a commit that carries `.env` or `local.settings.json` refused at push, and gitleaks on what
  leaves (Docker needed); in a session, a clone pushes only its own branch (`git-flow.py check-ref`); several repos,
  `.env` copies, the owning session; `up`, `down`, `deploy`, `rollback`, `playground`, `custom-main`, step records.
- Examples: an amend of a pushed commit is pushed with a lease by the product and refused by the maintenance; a commit
  adding `config/.env` is refused by the product and pushed by the maintenance; `git push origin
  HEAD:refs/heads/feat/other-work` from a clone is refused by the product and let through by the maintenance; `run
  <work> -- cat /etc/hosts` is refused by the maintenance and run by the product.
- What carries over as is (it takes the clone path): never force, the `run` allow-list, close against the remote,
  deleting the merged branch, removing read-only trees. What needs inputs: `open` and `status` (several repos, the
  base of each). What stays the maintenance's: the transition commits at the root.

### P2: `tests/lib/flow.sh` (1199) and `workspace/scripts/aiwp-flow.sh` (577) with `lib/flow-production.sh`, `lib/flow-bugfix.sh`, `lib/flow-down.sh`, `lib/flow-cycle.sh`

- Both use the product's libraries for the lock, tags, atomic push, merge lock, closing check, order and pull request;
  the orchestration is written twice: tag and publish (`flow_publish` 662 : `publish_repo`, `publish_main`,
  `fix_publish_repo`), the pull request of a protected branch, the document proof, the requests a promotion moves, the
  fix and the way down.
- Only in the maintenance: publication only with recorded passes (the ledger); two tag series in one atomic push;
  requests moved inside the version commit, checked by `shape`; the adapted way-down merge proven by its areas; the
  cycle close inside `down`.
- Only in the product: a fix refused while an earlier fix's way down is pending (`flow-bugfix.sh` line 239); the
  `CHANGELOG.md` rebuilt on the way down (`flow-bugfix.py down-changelog`); the document proof in a worktree with the
  repo's own lint settings; several repos in dependency order.

### Already by reference, and maintenance only

- By reference: `tests/caw-session-index.py`, `tests/caw-session-name.py`, `tests/caw-order.py`, `tests/facade/git`,
  `tests/caw-ask-question-format.py` (its `root` mode), and since `product-first-maintenance-rule` `tests/caw-guard.sh`
  and the `env` of `tests/caw-telemetry.py`.
- Maintenance only, no product counterpart: `tests/caw-language.py`, `tests/caw-migrate-index.py`,
  `tests/flow-lab.sh`, `tests/review-fixtures.sh`, `tests/lib/layers.sh`, `tests/proof-lab/`.
- Copies inside the maintenance: the "main root of a work clone" test six times (`caw-session-index.py`,
  `caw-ask-question-format.py`, `caw-guard.py`, `caw-telemetry.py`, `proofs.py`, `lib/flow.sh`), the language read
  three times.

### Inventory (step1)

Survey of 2026-12-10 on `45cbf44`, line numbers of that commit; every script of `workspace/scripts/` (with `lib/`,
`facade/`, `performance/`) and of `tests/` but the suites and fixtures. Not a finding: a script finding its own code
(a sibling module, library or data file such as `git-flow.json`) from its own folder. "Root from its folder" is
`root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"` in shell and `ROOT = os.path.dirname(HERE)` in Python. The
input names (`AIWP_DATA_ROOT`...) are the proposal of the decisions below.

#### The kinds of location and the input proposed for each

| Inferred | Today | Proposed input (default: the product's layout of today) |
| --- | --- | --- |
| Root | from the script's folder, 16 shell and 14 Python scripts; `CLAUDE_PROJECT_DIR` first in the three hooks and `docker-network.py` | `--root` where the script has a CLI, else `AIWP_ROOT`; default the folder above the script |
| Data root | `custom/` written in about 40 scripts; `maintainers/` in 8 of `tests/` | `AIWP_DATA_ROOT`, default `custom` |
| Clones | `.work/clones/<work>/<repo>` built in 12 scripts | `AIWP_CLONES_DIR`, default `<root>/.work/clones` |
| Projects | `projects/` in 20 scripts | `AIWP_PROJECTS_DIR`, default `<root>/projects` |
| Work, state, logs | `.work/` (merges, cache, usage-log, playgrounds, deploy, logs), `.history/` (merge-orders, session names, check-ledger), `logs/` (usage, prompts, telemetry) | `AIWP_WORK_DIR`, `AIWP_STATE_DIR`, `AIWP_LOG_DIR`; defaults `.work`, `.history`, `logs` |
| Base and permanents | `developer`, `qa`, `main` written in 25 scripts, though `git-flow.json` holds `kinds.<kind>.permanents` | the flow table, always; no input of its own |
| Settings prefix | `aiwp.*` read in 5 scripts with no helper (30 reads in `aiwp-cmds.sh`); `caw.*` in 5 of `tests/`; `guard_flow.py:168` judges only `aiwp.` (`tests/caw-guard.py:119` patches it) | `AIWP_CONFIG_PREFIX`, default `aiwp`, read through one helper |
| Remote | `origin` written in `index.py`, `tests/caw-work.sh`, `lib/flow.sh`, `caw-migrate-index.py`, `proof-lab/` | `AIWP_REMOTE`, default `origin` |
| Clone name | `claude-cli-agents-workspace` in 6 files of `tests/` | the repository's name, given like any repo of the product |
| Work name | the clone's parent folder: `aiwp-cmds.sh:1279,1594,1984,2219`, `aiwp-gate.sh:542,780` | the clone's setting `<prefix>.work` |

#### What blocks the root as an input

The libraries and sibling scripts are reached through the work root (`. "$root/scripts/lib/..."`), never through the
script's own folder: a root given as input would load code from there. `aiwp-cmds.sh:451,463,749,866,1049,1071,2036,
2212,2230`, `aiwp-gate.sh:156,159,287,298,402,449`, `aiwp-flow.sh:184`, `history.sh:48`, `init-repo.sh:54,225,277`,
`aiwp-project-state.sh:63`, `custom-repos.sh:121`, `sonar.sh:56`, `sync-env.sh:46`, `validate.sh:72`,
`check-workspace.sh:169`, `check-ledger.sh:50-51`, `lib/flow-direct.sh:173`, `lib/flow-down.sh:150`,
`lib/flow-order.sh:39`; in Python `usage-log.py:233`, `session-title.py:589`, `prompt-log.py:599`, `run-tools.py:27`,
`performance/measure.py:719`, `rules-config.py:887`, `guard_flow.py:677,691`.

#### Product: the shell scripts

| Script | Lines | Infers | Input |
| --- | --- | --- | --- |
| `aiwp-cmds.sh` | 334 (85 uses), 335 and `clone_path` 374-387 (55), 340 and `source_repo` 389-408 (121), 405-408 (23), 339, 1509, 2028-2031, 1111-1143 and 30 reads, 1347-1413 and 2051 | root, clones, data root, projects, permanents (`protected_re`, `aiwp.base \|\| developer`, deploy `developer`), prefix, `.work/playgrounds` and `.work/deploy` | root, clones, data root, projects, the table, prefix, work |
| `aiwp-gate.sh` | 154 (68), 155 and 196-201, 171, 205-208 (19), 592/598/902, 200/539-541/782-795, 928-974/1146/1240-1242 (23 lines), 656 | root, clones, `.history/merge-orders`, projects, data root, prefix, permanents, `.work/merges` | root, clones, state, projects, data root, prefix, the table, work |
| `aiwp-flow.sh` | 176 (16), 336 (9), 245-250, 297-310/404 | root, data root, projects, permanents | root, data root, projects, the table |
| `custom-repos.sh` | 116, 118 (70), 126/717, 399/575, 417-450/787-883 | root, data root, `.work/custom-main`, `tmp/` and `.work/undone-repos`, permanents | root, data root, work, the table |
| `aiwp.sh` | 748 (already `--workspace`), 17, 1315, 1320/1380/1700-1745, 1713-1734 | the writable folders (the one definition), logs, projects and data root, permanents | logs, projects, data root, the table |
| `aiwp-project-state.sh` | 60, 135/206/232/242-245, 230/262-322 | root, permanents, projects and `custom/pocs` | root, the table, projects, data root |
| `init-repo.sh`, `history.sh`, `sync-env.sh`, `validate.sh`, `sonar.sh`, `check-workspace.sh` | 51/112/164-218; 45/49/73-88; 43/74/82-91; 69/179-446/398; 53; 129 | root; `main` at init; projects, data root; `.history`; the writable list copied (`sync-env.sh:74`, `validate.sh:220,376,446`) | root, the table, projects, data root, state; the list read from `aiwp.sh` |
| `pilot-mode.sh`, `setup-claude.sh`, `release-notice.sh`, `my-docker.sh`, `run-tools.sh` | 98; 146-167/436/80; 69; 55; 52 | data root (root already `--root` or `CLAUDE_PROJECT_DIR`); `Edit(/.work/clones/**)` | data root, clones |
| `guard-bash.sh`, `guard-write.sh`, `guard-subagent-model.sh` | 258, 42, 42 (`usage_note` copied three times) | `.work/usage-log/on` | work |
| `check-ledger.sh` | 15 | `.history/check-ledger` | state |
| `lib/env.sh`, `lib/projects.sh`, `lib/flow-lock.sh` | 26; 30-104; 29-31/41/85 | data root, projects, `.work/merges` | arguments: data root, projects, work |
| `lib/flow-close.sh`, `lib/flow-down.sh`, `lib/flow-bugfix.sh`, `lib/flow-adopt.sh`, `lib/flow-commit.sh`, `lib/flow-order.sh` | 71; 31/79-83/222; 124-154/204/315/335; 54/71/126/133; 40-41; 46 | `.work/merges` rebuilt, clones, prefix, permanents, `.work/release-tests`, `.history/merge-orders` | work, clones, prefix, the table, state |
| `lib/flow-merge.sh`, `lib/flow-cycle.sh`, `lib/flow-direct.sh`, `lib/index-driver.sh` | 49-50; 25-43; 71/84-85/185; 11/209-210 | permanents; the driver name `aiwp-index` | the table; `${INDEX_DRIVER:-aiwp-index}` |
| `facade/git` | 67 | root of its cache from its folder | `AIWP_ROOT` or `CLAUDE_PROJECT_DIR` |

No finding: `heavy-run.sh`, `lib/flow-hooks.sh`, `lib/flow-pr.sh`, `lib/flow-tag.sh`, `lib/flow-production.sh`.

#### Product: flow, guard, index and record (Python)

| Script | Lines | Infers | Input |
| --- | --- | --- | --- |
| `flow-promote.py`, `flow-production.py`, `flow-projects.py`, `flow-direct.py`, `flow-adopt.py`, `index.py` | 95; 105/159/310; 49; 80; 214-224; 1660 | permanents written in code (`SOURCE, DESTINATION = 'developer', 'qa'`, `ROUTES`...) | the table |
| `flow-bugfix.py`, `flow-production.py`, `flow-promote.py`, `flow-projects.py`, `flow-deps.py`, `index.py` | 78/225; 277/292/544/554; 431-489; 74/96/101; 654; 1610 | `projects/` (the `startswith('projects/')` test written three times) | projects |
| `flow-direct.py`, `git-flow.py`/`git-flow.json`, `index.py`, `guard-bash.py` | 79/102-118; 197 and json:14; 410/816-835; 847/3645 | the data root `custom` (the kind `custom` resolved in four places) | data root |
| `guard_flow.py` | 61 (no `--root` in `cmd_facade` 906), 392, 398, 168, 677/691 | root, clones, projects, prefix `aiwp`, the names of the flow scripts | root, clones, projects, prefix |
| `guard-bash.py` | 847/882/1686/1689/2080 and 2287/2292/2316/3411, 3568-3580 | clones, projects, data root, `.history`, `.work/cache`; `flow_verdict` judges only a clone (P6) | clones, projects, data root, state, work; the repository kinds to judge |
| `attempts.py`, `run-record.py` | 116-121; 436/540/964/1094, 195 | clones; `.work/logs`; `AGENT_ENV = 'CAW_AGENT_ID'`, the maintenance's name inside the product | clones, work; `AIWP_AGENT_ID` with the maintenance passing its own |
| `flow-probe.py` | 530-544 | the usage log found by `scripts/usage-log.py` above the data root: from `maintainers/` it never finds it (it sits in `workspace/scripts/`), so the event is never written | work |
| `index.py` | 1621/2195 | the remote `origin` | remote |
| `flow-*.py` (8), `attempts.py`, `guard_flow.py` | `--root default=os.path.dirname(HERE)` | root, already an input with a default | keep |

No finding: `flow-docs.py`, `flow-refs.py`, `flow-version.py` (`--source` already given), `guard-subagent-model.py`,
`request-format.py`. Repeated: `load_sibling()` ten times, the release of `Unreleased` (`flow-direct.py:132`,
`flow-bugfix.py:144`), the repository of a folder three times.

#### Product: the other Python scripts

| Script | Lines | Infers | Input |
| --- | --- | --- | --- |
| `bug-report.py`, `prompt-log.py`, `rules-config.py`, `workspace-import.py`, `run-tools.py`, `performance/measure.py`, `session-index.py`, `session-title.py` | 60-61; 46; 58-61 (about 30 uses); 206-210/287/363/2803/5515 (about 30); 82; 768; 85; 545 | data root `custom/` | data root |
| `prompt-log.py`, `agent-copy.py`, `workspace-import.py`, `work-folder.py`, `performance/measure.py`, `session-title.py` | 339; 1038; 1615/1669/2380/4556/5204; 312; 796; 526 | projects | projects |
| `usage-log.py`, `run-cached.py`, `bug-report.py`, `operation-report.py`, `playground.py`, `session-title.py`, `qa-copy.py` | 87-91; 38-39; 169; 286; 2071/2260; 128/114-116; 237 | `.work/usage-log`, `.work/cache`, `.work/logs`, `logs/usage`, `.work/playgrounds`, `.work/request.md`, `.history/merge-orders`, `tmp/qa` | work, state, logs |
| `prompt-log.py`, `performance/request-time.py`, `performance/measure.py`, `session-title.py` | 45; 227/940; 73/121/123; 88-93 | `logs/prompts`; the clone pattern `.work/clones` in regexes | logs, clones |
| `qa-copy.py`, `session-rename.py`, `workspace-import.py` | 112, 91, 205 | root from its folder with no `--root` (only `main(root=)`) | `--root` |
| `prompt-log.py`, `performance/measure.py` | 738, 750 | `--root` hidden | a public `--root` |
| `docker-network.py` | 895-897 | root by `CLAUDE_PROJECT_DIR` then its folder | keep |
| `bug-report.py`, `operation-report.py`, `usage-log.py`, `rules-config.py`, `work-folder.py`, `performance/request-time.py`, `session-index.py` | `--root` with a default | root, already an input | keep |

No finding: `ask-question-format.py` (its shared temp marker on purpose), `docker_stacks.py` and `my-docker.py`
(`AIWP_CUSTOM_DIR`). Repeated: the transcripts folder (`usage-log.py:745`, `measure.py:709`, `request-time.py:933`),
`AIWP_CUSTOM_DIR` read twice and written once more (`run-tools.py:82`).

#### Maintenance: `tests/`

| Script | Lines | Infers | Input |
| --- | --- | --- | --- |
| `caw-work.sh` | 407-409, 410/648, 417/647/2458/2462, 465-466/2174, 478-489/709-711/1373; after 407: `developer` 53, `origin` 83, `caw.` 18 | root, clone name, data root `maintainers`, base `caw.base \|\| developer`, remote | P1 (steps 2 to 4) |
| `lib/flow.sh` | 26-41 (from `caw-work.sh`), 120/453/475/492-536, 145-147/586/968/973/1206/1247, 184/669-674/1313, 69-80 | data root, base, prefix `caw.`, remote | P2 (step5) |
| `caw-guard.py` | 58-59, 119, 132, 186-208, 239, 275 | root, prefix `(aiwp\|caw)`, base `developer` free at the root, the body of `flow_verdict` again (P6), the merge-orders path again, `tmp/` | P6 (step6) |
| `caw-guard.sh`, `facade/git`, `caw-order.py`, `caw-session-name.py`, `caw-session-index.py`, `caw-ask-question-format.py` | 45; 31; 20-45; 43/70-74/78/89; 27/108; 83-85/321 | root from the folder; `maintainers` and `.history/session-names` in the profile | root by `CLAUDE_PROJECT_DIR`; the profile gives the data root |
| `lib/caw_common.py`, `caw-telemetry.py`, `proofs.py` | 37-38/54-68; 128-140/145; 84-85/417-420/578 | clone name, the marker `tests/caw-work.sh`; its own looser main-root test; `logs/telemetry`; `caw.base` | one main-root test (the product's `WORK_NAME`); logs; prefix |
| `check.sh` | 221, 265-271, 389/394 | root, `maintainers`, the product's `workspace/custom/` | root, data root |
| `caw-migrate-index.py` | 101/1257, 107, 109, 113-114, 491-493/1072/1112 | root, `maintainers`, repo name, `origin/developer`, remote | root, data root, repo, the table, remote |
| `flow-lab.sh`, `proof-lab/reference.sh`, `proof-lab/defects.py`, `lib/layers.sh` | 147/152-158 (42 `developer`, 20 `caw.`); 86-87/158/618-683; 96-103/274-316; 235 | root, clone name, base, prefix, data root, remote, `tmp/proof-lab` | root, clone name, the table, prefix, data root, remote |

No finding: `caw-language.py`, `review-fixtures.sh`, `proof-lab/reference/approve.py`. Copies: the main root of a
clone (`caw_common.py:54-68`, and its looser copy `caw-telemetry.py:128-134`); the clone name six times; opening a
clone (`caw-work.sh:1370-1388`, `lib/flow.sh:67-85`); the `maintainers/` of a commit (`caw-work.sh:716-727`,
`lib/flow.sh:508-515`).

### The owner's decisions: the work branch (P1)

Taken with the owner on 2026-12-10, step1, one point at a time (BR-3).

- D-1, the approach: the existing scripts are not changed. New libraries are written in the product, one per
  responsibility, and new thin entry scripts on each side; `workspace/scripts/aiwp-cmds.sh` and `tests/caw-work.sh`
  stay as they are until the new ones replace them. The maintenance's `tests/caw-work.sh` is the base, the more
  evolved one; then only the product's rules it lacks are added.
- D-2, the libraries know no place: each takes what it works on as parameters (a path, a repository, a remote, a
  branch, a file, a data root). From its own folder it finds only its own code; copied out of the workspace, it runs.
- D-3, the concept: a work branch is a branch of a repository with a path where it is checked out (a clone is only how
  it is made). The git flow (`workspace/scripts/git-flow.py`, `git-flow.json`) decides what may and may not happen to
  it: its type, base and start, creating it, a commit, a ref moved, a push, a merge. Its record lives in the path's own
  git configuration, in the branch's native section (`branch.<name>.base`, `branch.<name>.pushed`,
  `branch.<name>.session`): no `aiwp.` or `caw.` prefix.
- D-4, the responsibilities: the flow (existing, gains the push check: only the own branch, never a force); the work
  branch's life (open, resume, status, close, discard, start over); the branch's git hooks; what may not leave (the
  local env files, the secret scan); the push; running a command in the branch's path with the execution record; the
  link of a work and its request; the transition commit of the index in the repository that holds the data root. The
  index is already `workspace/scripts/index.py --root`. Out of these: Docker, deploy, playground, and the flow's
  publications (P2, step5).
- D-5, the language: Python (standard library, `python3 -I`), testable per function and portable; in bash only the
  one-line git hooks.
- D-6, never a force: a commit not pushed yet may be amended or rebased; a pushed one never. When the flow would need
  a force, the script stops, explains why and prints the command for the person to run in a terminal; a session never
  runs it.
- D-7, `run` has no list of commands: it asks the guard's judge of place, one library shared by `run`, the Bash guard
  and the write guard (today two judges: `in_clone` of `guard_flow.py`, `path_kind` of `guard-bash.py`), the rule the
  product already uses (`approval`, `guard-bash.py:2246`). Every command of the line stays in the session's own work
  branch path and reaches no remote system: it runs, with no question, recorded. A wrong place (a permanent branch,
  another session's work branch, a path named outside the own branch): denied, saying where the right place is,
  with no way around. The right place but reaching a remote, or a line the judge cannot tell: refused with the command
  through `workspace/scripts/run-record.py run`, which the permission mode judges and which is still recorded. The
  maintenance's closed list (`tests/caw-work.sh:1436`) goes. The session that owns a work branch is recorded at open.
- D-8, the secret scan: gitleaks at push on both sides, as the product does; Docker down refuses the push and the
  commit stays in the path. The maintenance's company-terms scan goes in step4 (BR-6).
- D-9, the criterion of every protection: the product in real use is the evidence, and Claude Code's auto mode judges
  what a rule leaves open; zero failures is not the goal. What must never be lost: no regression (BR-5), nothing
  deleted that must stay, and a revert always able to fix a serious mistake (history never rewritten, D-6).
  A regression is losing anything that worked and was not asked: not part of a request, plan, flow or the person's own
  ask (asked to add only a health-full endpoint, removing the existing health is one; a CSS fix for one layout bug
  that changes the page's layout is one). Replacing script-a by script-b because this request says so, or deleting
  script-a once script-b is validated and the owner asks, is not. So a library is never stricter than the script it
  replaces where that one worked: the transition commit of `custom/` keeps requiring clean only the paths the move
  writes, and never touches the person's other files.
- D-10, one pattern for both sides (the owner, 2026-12-12, step3): every group of operations is a library or a
  function of the product, and both sides call the product's one entry with their parameters: the maintenance gets a
  profile, not a script of its own. Nothing of either side is lost (the union of what both do), and the commands have
  one shape on both sides. The entry never asks where it runs: a behavior that differs follows a fact of the layout
  the profile gives (the data root inside the work repository or in a repository of its own, the repository cloned
  being the root itself), never the name of a side. So `start`, `merged` in the work branch, the index's arguments,
  `drop` with a reason, the language carried into a clone and `open` with `<work>` optional enter the product, tested
  there first.
- D-11, the filter of branch types (the owner, 2026-12-13, step3): the git flow takes any lowercase `<type>/<slug>`
  as ordinary (`hotfix/x`, `wip/x`), while the maintenance refuses a type out of its list (the product's commit types
  plus `style`, `fix-qa`, `fix-main`; `tests/caw-work.sh` `ordinary_re`). The list is a parameter of the profile, on
  top of the flow's answer: the maintenance's profile gives it, the product's gives none and keeps the flow's answer
  alone. `git-flow.py` does not change.

## Authorizations

- Authorized: removing the maintenance's company-terms scan, a protection of what leaves a work clone. Reason: the
  owner: "remove this validation completely in the maintainer"; the owner never asked for it and it kept warning.

## Assumed decisions

- Open: target of the index. Decided: `both`. Reason: it changes the product's scripts and the maintenance's.
- Open: rules specific to the maintenance. Decided: the owner states them per script in each step (BR-3). Reason: the
  request is built with the owner.
- Open: order. Decided: after `product-first-maintenance-rule` (required); never with `maintainer-layer-conflicts`.
  Reason: it uses that rule and field; both change maintenance scripts.
- Open: priority. Decided: `high`, equal to the criticality. Reason: the default.
- Open: acceptance criteria. Decided: AC-1 to AC-6, derived from the BRs and the survey. Reason: the ideas bring the
  rule and the pairs.

## 11. Steps and effort

The order the owner decided on 2026-12-10: the work branches of both sides synced first (steps 2 to 4), on the
decisions D-1 to D-9; each later step starts by showing the owner its pair (BR-3).

### step1: inventory of every script that infers a location, decided with the owner

Why: the changes stand on it and on the owner's direction. Covers: BR-1, BR-2, BR-3, AC-1. Proofs: none (it changes
only this request).

### step2: the work branches synced, the product's libraries and entry

Why: the product first (BR-4): the libraries of the work branch, one per responsibility of D-4, under
`workspace/scripts/workbranch/`, each taking what it works on as parameters (D-2), in Python (D-5), in the order
place and record, then life, hooks, leave and push, then run, then link and transition; `git-flow.py` gains its push
check (only the own branch, never a force, D-6); then the product's new thin entry, which maps the workspace's
layout to their parameters, shown to the owner once the libraries are in (the owner, 2026-12-10: the libraries
first, the script that calls them after). `workspace/scripts/aiwp-cmds.sh` is not changed (D-1). Covers:
BR-1, BR-4, BR-5, AC-2, AC-7. Proofs: the unit tests of each library, `bash tests/check.sh --part product --base
origin/developer --i18n-pending`, the work-branch scenarios of `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh`
against the new entry and, since `git-flow.py` changes, the flow's proofs (`.claude/rules/git.md` "Proofs": the flow
rehearsal, `python3 -m unittest discover -s workspace/scripts/tests -p test_guard_flow.py`,
`bash tests/test-caw-guard.sh`).

### step3: the work branches synced, the maintenance's entry

Why: the maintenance on the product's entry, with its own layout only (D-10): the profile
`tests/caw-work-branch.json` gives the source (the root itself), the data root `maintainers/` inside the work
repository, the transition on the root's `developer`; no script of its own. What the maintenance does and the entry
did not enters the product first, each piece in its library, driven by a fact of the layout: `start`, `merged` in the
work branch, the index's arguments, `drop` with a reason, the language carried into a clone, `open` with `<work>`
optional. `tests/caw-work.sh` is not changed (D-1). Covers: BR-1, BR-4, BR-5, AC-2, AC-3, AC-4. Proofs: the product's
tests of each new piece first; the work-branch scenarios of `bash tests/test-caw-work.sh` ported to a suite against
the profile, each difference the owner decided marked; and the proofs of each area it changes, as
`bash tests/check.sh --list` prints them.

### step4: the switch to the new entries

Why: the skills, rules, hooks and documents of both sides call the new entries; the work-branch commands leave
`workspace/scripts/aiwp-cmds.sh` and `tests/caw-work.sh` (what is out of D-4 stays there until its own step: Docker,
deploy, playground, the flow's publications); with them the maintenance's company-terms scan goes (BR-6:
`tests/lib/terms.sh`, `repo-terms` of `tests/check.sh` and the list it writes, `push --accept-terms`, and every
mention). Covers: BR-5, BR-6, AC-5. Proofs: those of each area it changes, as `bash tests/check.sh --list` prints them,
the product's first, among them `python3 tests/test-proofs.py`, `bash tests/test-check.sh` and the planted defects
(`python3 tests/proof-lab/defects.py run --name merge --defect-alone --expect-caught --proof 'bash tests/check.sh
--merge --base origin/developer --i18n-pending'`); `bash tests/test-install.sh` (`/caw-test-install`) when it changes
a hook or a path of the installer.

### step5: P2, the git flow publications on the product's scripts

Why: publication, tags and the hard rules of the flow. Covers: BR-1, BR-3, BR-4, BR-5, AC-2, AC-6. Proofs:
`bash tests/check.sh --part product --base origin/developer --i18n-pending` first, then the flow rehearsal
(`bash tests/flow-lab.sh rehearse <work>`), `python3 -m unittest discover -s workspace/scripts/tests -p
test_guard_flow.py`, `bash tests/test-caw-guard.sh` and `bash tests/test-caw-work.sh`.

### step6: the other scripts of the inventory, P5 and P6 among them

Why: the rule end to end, each pair shown to the owner first (BR-3). Covers: BR-1, BR-3, BR-5, AC-2. Proofs: those of
each area it changes, as `bash tests/check.sh --list` prints them, the product's first; `bash tests/test-install.sh`
(`/caw-test-install`) when it changes a path of the installer.

## Stopped

On 2026-12-10, in step2. Done: the libraries of `workspace/scripts/workbranch/` and `git-flow.py check-push`; the
product's entry `workspace/scripts/work-branch.py` with its profile `work-branch.json` (the layout given by path with
the root; the protections fixed in the code) and its suite `workspace/scripts/tests/work-branch/`, the work-branch
scenarios of `test-aiwp-cmds.sh` ported, each difference the owner decided marked; the regressions found against
`aiwp-cmds.sh` fixed (an unreachable remote, a second local branch, close's base, run with no run-record.py, the
project state and the missing tags at open).

The owner's scope of the entry (2026-12-10): the work commands (open, run, status, push, close, merged, index, drop,
archive, the hooks, the stop check) and the Docker parts of status and close (the copy groups and the playgrounds,
through `agent-copy.py` and `playground.py` by path), brought in now so step4 switches status and close whole;
`_open-way-down` goes with the bugfix flow in step5; up, down, deploy, rollback, playground stay for step6, promote,
bugfix, qa for step5.

The end of step2: the Docker parts of status and close are in, and every proof passed but the flow rehearsal, which
fails at `promote qa --open` on a defect of `developer` this work does not touch: the changelog numbered up to
`0.30.0` while the product's one tag is `v0.1.0` (plan `promote-base-from-changelog`). The owner, 2026-12-12: step3
goes on, and step2 closes with one whole rehearsal once that fix is on `developer`.

Step3, done on 2026-12-13 (D-10, D-11): the maintenance's profile `tests/caw-work-branch.json` on the product's entry;
the entry gained `start` (and `--start-anyway`, carried from `order-is-a-question`), `merged` in the work branch, the
index's arguments, `drop` holding the move alone, the root's language in a clone, `open` with `<work>` optional, the
profile's list of branch types, and a close run again deleting the merged branch an earlier close left; the suite
`tests/test-caw-work-branch.sh` (62 scenarios, each difference marked with its decision), a proof of its own area
`work-branch`. The product gate passed on a13d252; the rounds after it changed a few functions, proven by their own
tests, so the gate runs again once, at the end of the last step that touches the product's scripts (the owner,
2026-12-13: a heavy proof is never rerun for a round of one or two functions).

Next: step4. At step4: the request `pocs-tools-type-repos` runs beside this one and changes the model of POCs and
tools (one repository per type) in `aiwp-cmds.sh open`; the switch carries what it changed into the entry, or it
changes the entry if this one lands first.
```

## Apêndice B: a entrada do índice do request

A entrada de `scripts-given-repo-and-path` em `maintainers/requests/index.json` da branch, em `3cf8a8b`.

```json
{
  "kind": "request",
  "name": "scripts-given-repo-and-path",
  "path": "maintainers/requests/doing/scripts-given-repo-and-path.md",
  "status": "doing",
  "summary": "every script of the product and the maintenance runs on the repository and the path it is given; the maintenance's company-terms scan removed; the work clones and the git flow pairs on the product's scripts, guided by the owner",
  "keywords": [
    "scripts",
    "given path",
    "repository",
    "no copy",
    "caw-work",
    "aiwp-cmds",
    "flow.sh",
    "aiwp-flow",
    "terms scan removed",
    "inputs"
  ],
  "created": "2026-12-10",
  "since": "2026-12-10",
  "history": [
    {
      "at": "2026-12-10T02:16:04Z",
      "event": "status",
      "from": null,
      "to": "to-do"
    },
    {
      "at": "2026-12-10T04:42:05Z",
      "event": "status",
      "from": "to-do",
      "to": "doing"
    },
    {
      "at": "2026-12-10T04:42:35Z",
      "event": "step",
      "from": "pending",
      "to": "doing",
      "step": "step1"
    },
    {
      "at": "2026-12-10T06:19:01Z",
      "event": "step",
      "from": "doing",
      "to": "done",
      "step": "step1"
    },
    {
      "at": "2026-12-10T06:19:10Z",
      "event": "step",
      "from": "pending",
      "to": "doing",
      "step": "step2"
    },
    {
      "at": "2026-12-13T07:32:05Z",
      "event": "step",
      "from": "pending",
      "to": "done",
      "step": "step3"
    }
  ],
  "criticality": "high",
  "priority": "high",
  "target": "both",
  "ready": true,
  "type": "refactor",
  "after": [
    {
      "name": "product-first-maintenance-rule",
      "order": "required"
    }
  ],
  "notWith": [
    "maintainer-layer-conflicts"
  ],
  "plan": "scripts-no-copy",
  "steps": [
    {
      "id": "step1",
      "profile": [
        "developer"
      ],
      "model": "claude-opus-5-5",
      "effort": "high",
      "status": "done"
    },
    {
      "id": "step2",
      "profile": [
        "developer"
      ],
      "model": "claude-opus-5-5",
      "effort": "high",
      "status": "doing"
    },
    {
      "id": "step3",
      "profile": [
        "developer"
      ],
      "model": "claude-opus-5-5",
      "effort": "high",
      "status": "done"
    },
    {
      "id": "step4",
      "profile": [
        "developer"
      ],
      "model": "claude-opus-5-5",
      "effort": "high",
      "status": "pending"
    },
    {
      "id": "step5",
      "profile": [
        "developer"
      ],
      "model": "claude-opus-5-5",
      "effort": "high",
      "status": "pending"
    },
    {
      "id": "step6",
      "profile": [
        "developer"
      ],
      "model": "claude-opus-5-5",
      "effort": "high",
      "status": "pending"
    }
  ]
}
```

<!-- markdownlint-disable MD010 -->
<!-- The code below is kept verbatim, its tabs included. -->

## Apêndice C: o código que não foi para os scripts independentes

Cada arquivo da branch, em `3cf8a8b`, que não foi copiado para `components/scripts/`: o arquivo inteiro quando o request o criou, o diff contra `8edeb93` (a saída do `developer`) quando o request mudou um arquivo que já existia.

### `tests/caw-work-branch.json` (novo, 49 linhas)

```json
{
  "name": "caw-work",
  "command": "python3 -I -B workspace/scripts/work-branch.py --root . --profile tests/caw-work-branch.json",
  "remote": "origin",
  "works": ".work/clones",
  "repos": {
    "projects": null,
    "own": [],
    "single": ".",
    "single_name": "claude-cli-agents-workspace"
  },
  "data": {
    "root": "maintainers",
    "own_repository": false,
    "branch": "developer",
    "remote": "origin",
    "clean": "repo"
  },
  "scripts": {
    "git_flow": "workspace/scripts/git-flow.py",
    "guard_bash": "workspace/scripts/guard-bash.py",
    "run_record": "workspace/scripts/run-record.py",
    "index": "workspace/scripts/index.py",
    "index_driver": "workspace/scripts/lib/index-driver.sh",
    "session_rename": "tests/caw-session-name.py",
    "validate": "workspace/scripts/validate.sh",
    "compose": "workspace/docker/compose.yaml",
    "gitleaks_config": "workspace/docker/config/gitleaks-history.toml",
    "project_state": null,
    "custom_repos": null,
    "agent_copy": null,
    "playground": null
  },
  "playgrounds": null,
  "hooks_cwd": ".",
  "work_files": [".request", "attempts.json", "agent-*.compose.yaml", "agent-*.ports.env", "agent-test-install.log"],
  "gate_record": ".gate-{clone}",
  "settings": ".claude/settings.local.json",
  "clone_settings": ".claude/settings.local.json",
  "index_args": ["--group-alias", "all=prod", "--self-repo", "claude-cli-agents-workspace"],
  "types": ["feat", "fix", "docs", "refactor", "test", "chore", "perf", "build", "ci", "style", "fix-qa", "fix-main"],
  "index_status": {
    "run_command": "/caw-request",
    "person": "owner",
    "plan_command": "/caw-new-request",
    "works_source": "caw-work.sh status",
    "close_command": "python3 -I -B workspace/scripts/work-branch.py --root . --profile tests/caw-work-branch.json close"
  }
}
```

### `tests/proofs.json` (alterado: o diff)

```diff
diff --git a/tests/proofs.json b/tests/proofs.json
index 702b170..6be46ad 100644
--- a/tests/proofs.json
+++ b/tests/proofs.json
@@ -60,6 +60,26 @@
         }
       ]
     },
+    {
+      "name": "work-branch",
+      "about": "The work branches on the product's entry: workspace/scripts/work-branch.py, its libraries of workspace/scripts/workbranch/ and its two profiles, the product's (workspace/scripts/work-branch.json) and the maintenance's (tests/caw-work-branch.json), proven here by the work-branch scenarios of tests/test-caw-work.sh run against the entry with the maintenance's profile, each difference the owner decided marked. The product's own suites of the entry are the product gate's (product-scripts). While changing a command, its scenarios run alone (--only <scenario>); the proof of the area is the whole suite.",
+      "paths": [
+        "tests/caw-work-branch.json",
+        "tests/test-caw-work-branch.sh",
+        "workspace/scripts/work-branch.py",
+        "workspace/scripts/work-branch.json",
+        "workspace/scripts/workbranch/"
+      ],
+      "proofs": [
+        {
+          "name": "caw-work-branch",
+          "command": ["bash", "tests/test-caw-work-branch.sh"],
+          "accepts": "prefix",
+          "refuses": ["--only"],
+          "about": "The work-branch scenarios on the product's entry with the maintenance's profile, all of them: a pass with --only <scenario> is no proof of the area."
+        }
+      ]
+    },
     {
       "name": "migrate-index",
       "about": "The one move of maintainers/ to the index, run once by the owner: tests/caw-migrate-index.py, its answers and the READMEs it writes, judged on throwaway repositories with a bare origin, and its dry run of this checkout.",
```

### `tests/test-caw-work-branch.sh` (novo, 2163 linhas)

```bash
#!/usr/bin/env bash
# The work-branch scenarios of tests/test-caw-work.sh, run against the product's entry workspace/scripts/work-branch.py
# with the maintenance's profile (tests/caw-work-branch.json), in a throwaway repository: the entry, its workbranch
# package and the product scripts its profile names copied into a repo with developer and main, a local bare remote,
# and a stub of the secret scan (AIWP_SECRETS_CMD). This repository is never touched.
# Every assertion is the old suite's but where a comment "# difference: D-<n>, <why>" names the owner's decision that
# changed it (scripts-given-repo-and-path): D-3 the record is branch.<name>.* of the clone's own configuration; D-4
# and D-6 the push check of the flow, only the own branch in a session and never a force; D-7 run asks the judge of
# place, no closed list; D-8 the secret scan (gitleaks) at push, the company-terms scan not ported; D-10 one entry,
# one shape of commands and the product's wording; D-11 the filter of branch types is the profile's. Two differences
# hold everywhere and are not marked each time: open names its branch with --branch (D-10), and the messages name
# the entry's command ($CMD), not tests/caw-work.sh (D-10).
# Run: bash tests/test-caw-work-branch.sh [--only <test_name>]
# check takes the status of the test right before it on purpose: SC2319 does not apply. The tests run through a list
# built at run time: SC2329 does not apply. The backticks in single quotes are Markdown, not command substitutions:
# SC2016 does not apply.
# shellcheck disable=SC2016,SC2319,SC2329
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
SCRIPTS="$(cd "$HERE/../workspace/scripts" && pwd -P)"
BASE="$(cd "$(mktemp -d)" && pwd -P)"
trap 'chmod -R u+rwX "$BASE" 2>/dev/null; rm -rf "$BASE"' EXIT
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.com GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.com
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE CLAUDE_CODE_SESSION_ID AIWP_TERMS_FILE
# Every scenario runs as a command of a Claude Code session, whoever runs the suite; detached runs one as a terminal.
export CLAUDECODE=1
TODAY="$(date +%Y-%m-%d)"
B="feat/sample-change"
W="$TODAY-sample-change"
# The entry's command as its messages name it: the profile's "command".
CMD="python3 -I -B workspace/scripts/work-branch.py --root . --profile tests/caw-work-branch.json"
FAILED=0
COUNT=0
OUT=""
RC=0
CURRENT=""
R=""
REMOTE=""
C=""

check() { # description, status (0 = ok)
  if [ "$2" -ne 0 ]; then
    FAILED=$((FAILED + 1))
    echo "FAIL $CURRENT: $1 (rc=$RC out=[$OUT])"
  fi
}
has() { case "$OUT" in *"$1"*) check "has [$1]" 0 ;; *) check "missing [$1]" 1 ;; esac; }
hasnt() { case "$OUT" in *"$1"*) check "unexpected [$1]" 1 ;; *) check "no [$1]" 0 ;; esac; }
rc_is() { [ "$RC" -eq "$1" ]; check "rc $1" $?; }
rc_not() { [ "$RC" -ne "$1" ]; check "rc not $1" $?; }
eq() { [ "$2" = "$3" ]; check "$1: expected [$2] got [$3]" $?; }

# Fresh root: the entry, its package, its profile and the product scripts the profile names copied, developer and main
# pushed to a bare remote, and the stub of the secret scan: a commit of the range that adds a line holding LEAKED is a
# finding; SCAN_EXIT forces its exit code.
fixture() {
  R="$BASE/root.$CURRENT"
  REMOTE="$BASE/remote.$CURRENT.git"
  rm -rf "$R" "$REMOTE"
  git init -q --bare -b main "$REMOTE"
  git init -q -b main "$R"
  mkdir -p "$R/tests" "$R/workspace/scripts/lib"
  cp "$HERE/caw-work-branch.json" "$R/tests/"
  cp "$SCRIPTS/work-branch.py" "$SCRIPTS/git-flow.py" "$SCRIPTS/git-flow.json" "$SCRIPTS/guard-bash.py" \
    "$SCRIPTS/guard_flow.py" "$SCRIPTS/index.py" "$SCRIPTS/index.schema.json" "$R/workspace/scripts/"
  cp -R "$SCRIPTS/workbranch" "$R/workspace/scripts/workbranch"
  rm -rf "$R/workspace/scripts/workbranch/__pycache__"
  cp "$SCRIPTS/lib/index-driver.sh" "$R/workspace/scripts/lib/"
  printf 'tmp/\n.work/\n.history/\n__pycache__/\n.claude/settings.local.json\n' >"$R/.gitignore"
  printf '# sample\n' >"$R/README.md"
  git -C "$R" add -A
  git -C "$R" commit -q -m base
  git -C "$R" branch developer
  git -C "$R" switch -q developer
  git -C "$R" remote add origin "$REMOTE"
  git -C "$R" push -q origin main developer
  cat >"$BASE/scan.sh" <<'STUB'
#!/usr/bin/env bash
[ -z "${SCAN_EXIT:-}" ] || exit "$SCAN_EXIT"
# shellcheck disable=SC2086  # the range is a list of revisions
if git -C "$1" log -p -m $2 | grep -q '^+.*LEAKED'; then echo "finding in $2"; exit 1; fi
exit 0
STUB
  chmod +x "$BASE/scan.sh"
  export AIWP_SECRETS_CMD="$BASE/scan.sh"
  unset SCAN_EXIT
  C="$R/.work/clones/$W/claude-cli-agents-workspace"
}

# The entry from the root, as the session runs it: the root and the profile given.
entry() { python3 -I -B "$R/workspace/scripts/work-branch.py" --root "$R" --profile "$R/tests/caw-work-branch.json" "$@"; }
run() {
  OUT="$(cd "$R" && entry "$@" 2>&1)"
  RC=$?
}

# A key of the record of the clone: branch.<its branch>.<key> of its own configuration (D-3).
rec() { git -C "${2:-$C}" config --local --get "branch.$(git -C "${2:-$C}" symbolic-ref --short HEAD).$1"; }
# The product's index script on the maintainers/ of a checkout (the root or the clone), as a session writes it.
ix_at() { # checkout, index.py arguments...
  local at="$1"
  shift
  AIWP_INDEX_NOW=2026-12-06T10:00:00Z python3 -I -B "$R/workspace/scripts/index.py" --root "$at/maintainers" "$@" >/dev/null
}
remote_sha() { git -C "$REMOTE" rev-parse -q --verify "${1#refs/}" 2>/dev/null || echo none; }
commit_in() { # file, content, [message]: commits in the clone; the hooks' output lands in OUT
  mkdir -p "$(dirname "$C/$1")"
  printf '%s\n' "$2" >"$C/$1"
  git -C "$C" add -f -- "$1"
  OUT="$(git -C "$C" commit -q -m "${3:-change $1}" 2>&1)"
  RC=$?
}
in_clone() { # git command in the clone; output in OUT
  OUT="$(git -C "$C" "$@" 2>&1)"
  RC=$?
}
# Takes the work branch into developer on the remote, as /caw-merge does from the root.
merge_into_developer() {
  git -C "$R" fetch -q origin
  git -C "$R" merge -q --no-edit "origin/$B" >/dev/null
  git -C "$R" push -q origin developer
}

test_open_pushes_a_branch_with_hooks() {
  fixture
  run open --branch "$B"
  rc_is 0
  has "pushed: $B"
  has "path: .work/clones/$W/claude-cli-agents-workspace"
  eq "branch" "$B" "$(git -C "$C" symbolic-ref --short HEAD)"
  eq "starts at origin/developer" "$(remote_sha developer)" "$(git -C "$C" rev-parse HEAD)"
  eq "branch on the remote" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
  eq "origin is the root's origin" "$REMOTE" "$(git -C "$C" remote get-url origin)"
  # difference: D-3, the record is branch.<name>.* of the clone's configuration, not caw.branch.
  eq "base recorded" developer "$(rec base)"
  eq "upstream" "origin/$B" "$(git -C "$C" rev-parse --abbrev-ref '@{upstream}')"
  eq "no other local branch" "$B" "$(git -C "$C" for-each-ref --format='%(refname:short)' refs/heads)"
  eq "hooks path is the clone's own" "$C/.git/hooks" "$(git -C "$C" config core.hooksPath)"
  local h
  for h in pre-commit post-commit post-merge post-rewrite pre-push; do
    [ -x "$C/.git/hooks/$h" ]; check "hook $h" $?
    grep -qF "$R/workspace/scripts/work-branch.py" "$C/.git/hooks/$h"; check "hook $h calls the entry by its absolute path" $?
  done
  eq "root untouched" "" "$(git -C "$R" status --porcelain)"
  eq "root branches" "developer main" "$(git -C "$R" for-each-ref --format='%(refname:short)' refs/heads | tr '\n' ' ' | sed 's/ $//')"
  run open --branch "$B"
  rc_is 0
  has "(already open)"
  # A clone of the same branch opened another day is reused where it is.
  mv "$R/.work/clones/$W" "$R/.work/clones/2026-01-01-sample-change"
  run open --branch "$B"
  rc_is 0
  has "path: .work/clones/2026-01-01-sample-change/claude-cli-agents-workspace (already open)"
  [ ! -e "$R/.work/clones/$W" ]; check "no second clone" $?
}

test_open_refuses_bad_names() {
  fixture
  run open --branch developer
  rc_is 2
  run open --branch main
  rc_is 2
  # A type the product's flow takes but the maintenance's list has not: the profile's filter refuses it (D-11, the
  # same answer, now from the profile's list).
  run open --branch feature/sample
  rc_is 2
  has "must be one of feat fix docs refactor test chore perf build ci style fix-qa fix-main"
  # The product's flow is always asked, its reason shown, even for a name of the maintenance's list.
  # difference: D-10, the product's wording: the flow's reason after "--branch: ", with no "refused: ".
  run open --branch feat/Bad_Slug
  rc_is 2
  has "feat/Bad_Slug matches no branch type of the flow"
  run open --branch feat/main
  rc_is 2
  has "feat/main: the slug cannot be a base (main)"
  run open --branch fix/developer
  rc_is 2
  has "the slug cannot be a base (developer)"
  run open --branch fix-qa-abc1234/sample
  rc_is 2
  has "never by open"
  run open
  rc_is 2
  git -C "$R" tag feat/tagged
  run open --branch feat/tagged
  rc_is 1
  has "is the name of a tag"
  # A tag only on the remote is refused too.
  git -C "$R" tag fix/remote-tag
  git -C "$R" push -q origin fix/remote-tag
  git -C "$R" tag -d fix/remote-tag >/dev/null
  run open --branch fix/remote-tag
  rc_is 1
  has "tag on origin"
  # A branch already on the remote with no clone here.
  # difference: D-10, the product's wording: "already exists on the remote of .", "open already on <branch>, not ...".
  git -C "$R" push -q origin developer:refs/heads/docs/elsewhere
  run open --branch docs/elsewhere
  rc_is 1
  has "docs/elsewhere already exists on the remote"
  [ -z "$(ls -A "$R/.work/clones" 2>/dev/null)" ]; check "nothing created" $?
  # Another branch with the same slug, the same day.
  run open --branch "$B"
  rc_is 0
  run open --branch fix/sample-change
  rc_is 1
  has "is open already on $B, not fix/sample-change"
}

test_open_needs_an_origin() {
  fixture
  git -C "$R" remote remove origin
  run open --branch "$B"
  rc_is 1
  has "no origin remote"
  [ ! -e "$R/.work/clones/$W" ]; check "nothing created" $?
}

# The value of "language" in a settings file, or "-" when the file has none or cannot be read.
language_of() {
  python3 -I -c 'import json, sys
try:
    data = json.load(open(sys.argv[1], encoding="utf-8"))
except (OSError, ValueError):
    data = None
print(data.get("language", "-") if isinstance(data, dict) else "-")' "$1"
}

# BR-1, BR-3: open gives a new clone the root's preferred language, so a session there neither asks it again nor misses it.
test_open_copies_the_preferred_language() {
  fixture
  mkdir -p "$R/.claude"
  printf '{\n  "language": "portuguese",\n  "model": "x"\n}\n' >"$R/.claude/settings.local.json"
  run open --branch "$B"
  rc_is 0
  has "language: portuguese (from the root .claude/settings.local.json)"
  eq "clone language" "portuguese" "$(language_of "$C/.claude/settings.local.json")"
  eq "only the language is copied" '{"language": "portuguese"}' "$(python3 -I -c 'import json, sys; print(json.dumps(json.load(open(sys.argv[1]))))' "$C/.claude/settings.local.json")"
  git -C "$C" check-ignore -q -- .claude/settings.local.json; check "git ignores it in the clone" $?
  eq "clone clean" "" "$(git -C "$C" status --porcelain)"
  eq "no temp file left" "settings.local.json" "$(ls -A "$C/.claude")"
  eq "root file untouched" "portuguese" "$(language_of "$R/.claude/settings.local.json")"
}

# A clone file keeps its other keys, and a language of its own is never replaced.
test_open_merges_the_language_into_the_clone_file() {
  fixture
  mkdir -p "$R/.claude"
  printf '{"language": "portuguese"}\n' >"$R/.claude/settings.local.json"
  run open --branch "$B"
  rc_is 0
  mkdir -p "$C/.claude"
  printf '{"permissions": {"allow": ["Bash(ls)"]}, "env": {"A": "1"}}\n' >"$C/.claude/settings.local.json"
  run open --branch "$B"
  rc_is 0
  has "(already open)"
  has "language: portuguese"
  eq "language added" "portuguese" "$(language_of "$C/.claude/settings.local.json")"
  eq "other keys kept" '{"permissions": {"allow": ["Bash(ls)"]}, "env": {"A": "1"}, "language": "portuguese"}' \
    "$(python3 -I -c 'import json, sys; print(json.dumps(json.load(open(sys.argv[1]))))' "$C/.claude/settings.local.json")"
  printf '{"language": "spanish", "model": "y"}\n' >"$C/.claude/settings.local.json"
  run open --branch "$B"
  rc_is 0
  hasnt "language: portuguese"
  eq "own language kept" '{"language": "spanish", "model": "y"}' "$(cat "$C/.claude/settings.local.json")"
  # A malformed clone file is left as it is, with a warning; open still succeeds.
  printf '{"language": \n' >"$C/.claude/settings.local.json"
  run open --branch "$B"
  rc_is 0
  has "attention: "
  has "left as it is"
  eq "malformed file untouched" '{"language": ' "$(cat "$C/.claude/settings.local.json")"
  printf '["portuguese"]\n' >"$C/.claude/settings.local.json"
  run open --branch "$B"
  rc_is 0
  has "left as it is"
  eq "not an object: untouched" '["portuguese"]' "$(cat "$C/.claude/settings.local.json")"
}

# No language at the root (no file, no key, an empty one, a malformed file): nothing written, nothing said.
test_open_without_a_root_language_writes_nothing() {
  fixture
  run open --branch "$B"
  rc_is 0
  hasnt "language:"
  hasnt "attention: the language"
  [ ! -e "$C/.claude/settings.local.json" ]; check "no file without the root file" $?
  local body
  for body in '{"model": "x"}' '{"language": "  "}' '{"language": 3}' '{"language": ' '["portuguese"]'; do
    mkdir -p "$R/.claude"
    printf '%s\n' "$body" >"$R/.claude/settings.local.json"
    run open --branch "$B"
    rc_is 0
    hasnt "language:"
    hasnt "attention"
    [ ! -e "$C/.claude/settings.local.json" ]; check "nothing written for [$body]" $?
  done
}

# A clone where git would not ignore .claude/settings.local.json gets no file: it would be committed.
test_open_copies_the_language_only_where_git_ignores_it() {
  fixture
  # The default global excludes file ($XDG_CONFIG_HOME/git/ignore, else ~/.config/git/ignore) may ignore it already.
  local XDG_CONFIG_HOME="$BASE/xdg"
  export XDG_CONFIG_HOME
  printf 'tmp/\n.work/\n__pycache__/\n' >"$R/.gitignore"
  git -C "$R" commit -q -am "no ignore of the local settings"
  git -C "$R" push -q origin developer
  mkdir -p "$R/.claude"
  printf '{"language": "portuguese"}\n' >"$R/.claude/settings.local.json"
  run open --branch "$B"
  rc_is 0
  has "attention: "
  has "git does not ignore"
  [ ! -e "$C/.claude/settings.local.json" ]; check "nothing written" $?
}

test_every_commit_is_pushed() {
  fixture
  run open --branch "$B"
  commit_in a.txt one
  rc_is 0
  has "caw-work: pushed $B"
  eq "remote has the commit" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
  eq "tracking ref follows" "$(git -C "$C" rev-parse HEAD)" "$(git -C "$C" rev-parse "origin/$B")"
}

# AC-4 (replaces the company-terms scenarios, D-8): a commit that carries a local env file is never pushed, by the
# hooks or by push; a secret the scan finds is not pushed either; amending the commits not on the remote is enough.
test_a_local_env_file_is_not_pushed() {
  fixture
  run open --branch "$B"
  local pushed
  pushed="$(remote_sha "heads/$B")"
  commit_in config/.env "KEY=local"
  has "config/.env"
  has "NOT pushed"
  eq "remote unchanged" "$pushed" "$(remote_sha "heads/$B")"
  eq "the commit stays" "change config/.env" "$(git -C "$C" log -1 --format=%s)"
  run push "$W"
  rc_is 1
  has "config/.env"
  eq "push refuses it too" "$pushed" "$(remote_sha "heads/$B")"
  # Removing it in a later commit is not enough: the first one would still leave.
  git -C "$C" rm -q --cached config/.env
  OUT="$(git -C "$C" commit -q -m "drop the env file" 2>&1)"
  has "NOT pushed"
  eq "still not pushed" "$pushed" "$(remote_sha "heads/$B")"
  # Rewriting the commits not on the remote is: the push is a fast-forward.
  git -C "$C" reset -q --soft "$pushed"
  OUT="$(git -C "$C" commit -q --allow-empty -m "no env file" 2>&1)"
  has "caw-work: pushed $B"
  eq "pushed after the rewrite" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
}

test_a_secret_is_not_pushed() {
  fixture
  run open --branch "$B"
  local pushed
  pushed="$(remote_sha "heads/$B")"
  commit_in notes.txt "token LEAKED here"
  has "NOT pushed"
  eq "remote unchanged" "$pushed" "$(remote_sha "heads/$B")"
  run push "$W"
  rc_is 1
  eq "push refuses it too" "$pushed" "$(remote_sha "heads/$B")"
  # The scan that cannot run refuses the push as well (Docker down, D-8): the commit stays in the clone.
  git -C "$C" reset -q --hard "$pushed"
  export SCAN_EXIT=2
  commit_in clean.txt clean
  has "NOT pushed"
  eq "not pushed when the scan cannot run" "$pushed" "$(remote_sha "heads/$B")"
  unset SCAN_EXIT
  run push "$W"
  rc_is 0
  eq "pushed once the scan runs" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
}

# AC-4: in a session only the own work branch leaves the clone; another work branch, a new one included, is refused.
test_a_push_of_another_work_branch_is_refused() {
  fixture
  run open --branch "$B"
  commit_in a.txt one
  in_clone push -q origin HEAD:refs/heads/chore/side
  rc_not 0
  has "refused"
  eq "no side branch" none "$(remote_sha heads/chore/side)"
  git -C "$R" push -q origin developer:refs/heads/fix/other-work
  local other
  other="$(remote_sha heads/fix/other-work)"
  in_clone push -q origin HEAD:refs/heads/fix/other-work
  rc_not 0
  eq "another work branch unchanged" "$other" "$(remote_sha heads/fix/other-work)"
  in_clone push -q origin --delete fix/other-work
  rc_not 0
  eq "another work branch not deleted" "$other" "$(remote_sha heads/fix/other-work)"
}

test_rewriting_pushed_commits_is_refused() {
  fixture
  run open --branch "$B"
  commit_in a.txt one
  local pushed
  pushed="$(remote_sha "heads/$B")"
  printf 'two\n' >>"$C/a.txt"
  OUT="$(git -C "$C" commit -q -am amended --amend 2>&1)"
  has "force push"
  has "git -C $C reset --soft $pushed"
  has "NOT pushed"
  eq "remote unchanged by the amend" "$pushed" "$(remote_sha "heads/$B")"
  in_clone push -q --force origin "HEAD:refs/heads/$B"
  rc_not 0
  has "force push"
  eq "remote unchanged by --force" "$pushed" "$(remote_sha "heads/$B")"
  in_clone push -q --force-with-lease origin "HEAD:refs/heads/$B"
  rc_not 0
  has "force push"
  eq "remote unchanged by a lease" "$pushed" "$(remote_sha "heads/$B")"
}

test_rebase_pushes_at_the_end() {
  fixture
  run open --branch "$B"
  # Two commits left unpushed: the scan cannot run, so the hooks refuse.
  # difference: D-8, the scan that cannot run is the secret scan, not a terms list that names no file.
  export SCAN_EXIT=2
  commit_in b.txt b
  has "NOT pushed"
  commit_in c.txt c
  unset SCAN_EXIT
  OUT="$(GIT_SEQUENCE_EDITOR=true git -C "$C" rebase -q -i --force-rebase HEAD~2 2>&1)"
  RC=$?
  rc_is 0
  hasnt "HEAD is not on"
  has "caw-work: pushed $B"
  eq "the rebase is pushed at the end" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
}

test_a_merge_is_pushed() {
  fixture
  run open --branch "$B"
  commit_in a.txt one
  printf 'news\n' >"$R/news.txt"
  git -C "$R" add news.txt
  git -C "$R" commit -q -m news
  git -C "$R" push -q origin developer
  in_clone fetch -q origin
  in_clone merge -q --no-edit origin/developer
  has "caw-work: pushed $B"
  eq "merge pushed" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
}

test_protected_refs_are_refused() {
  fixture
  run open --branch "$B"
  commit_in a.txt one
  local dev main
  dev="$(remote_sha developer)"
  main="$(remote_sha main)"
  # difference: D-4, D-6, the refusals are the flow's (git-flow.py check-push), in its wording.
  in_clone push -q origin HEAD:developer
  rc_not 0
  has "developer is a permanent branch"
  eq "developer unchanged" "$dev" "$(remote_sha developer)"
  in_clone push -q origin HEAD:main
  rc_not 0
  has "main is a permanent branch"
  eq "main unchanged" "$main" "$(remote_sha main)"
  in_clone push -q origin HEAD:qa
  rc_not 0
  has "qa is a permanent branch"
  eq "no qa" none "$(remote_sha qa)"
  git -C "$C" tag v9.9.9
  in_clone push -q origin v9.9.9
  rc_not 0
  has "a tag (v9.9.9) is created only by the flow"
  eq "no tag on the remote" none "$(remote_sha tags/v9.9.9)"
  in_clone push -q origin HEAD:refs/notes/x
  rc_not 0
  has "never refs/notes/x"
  # difference: D-4, D-6, in a session only the own branch leaves: another branch is refused, its deletion too.
  in_clone push -q origin HEAD:refs/heads/chore/side
  rc_not 0
  eq "no side branch" none "$(remote_sha heads/chore/side)"
  in_clone push -q origin --delete developer
  rc_not 0
  eq "developer not deleted" "$dev" "$(remote_sha developer)"
}

# BR-5, AC-4: the throwaway repository of tests/test-install.sh, in the clone's own tmp/, takes main as that script
# pushes it (a snapshot commit over HEAD, made by commit-tree); main to origin, a tag and a force push stay refused.
test_scratch_destination_in_tmp_takes_the_test_installation() {
  fixture
  run open --branch "$B"
  commit_in a.txt one
  local dir="$C/tmp/test-install/20261118-120000" snap main pushed
  mkdir -p "$dir"
  git init -q --bare "$dir/remote.git"
  snap="$(git -C "$C" commit-tree "$(git -C "$C" write-tree)" -p HEAD -m "test installation snapshot")"
  in_clone push -q "$dir/remote.git" "$snap:refs/heads/main"
  rc_is 0
  eq "the snapshot reached the throwaway repository" "$snap" "$(git --git-dir="$dir/remote.git" rev-parse -q --verify main)"
  # Any branch, developer included, and the scan still ran on it.
  in_clone push "$dir/remote.git" HEAD:refs/heads/developer
  rc_is 0
  hasnt "refused"
  # The same clone still never pushes main to origin.
  # difference: D-4, D-6, the flow's wording.
  main="$(remote_sha main)"
  in_clone push -q origin HEAD:main
  rc_not 0
  has "main is a permanent branch"
  eq "main unchanged on origin" "$main" "$(remote_sha main)"
  # A tag and a force push stay refused there too.
  git -C "$C" tag v9.9.9
  in_clone push -q "$dir/remote.git" v9.9.9
  rc_not 0
  has "never pushes a tag"
  pushed="$(git --git-dir="$dir/remote.git" rev-parse main)"
  in_clone push -q --force "$dir/remote.git" HEAD:refs/heads/main
  rc_not 0
  has "force push"
  eq "main kept in the throwaway repository" "$pushed" "$(git --git-dir="$dir/remote.git" rev-parse main)"
  # difference: D-8, what the scan stops is a secret, not a company term.
  commit_in b.txt "token LEAKED"
  in_clone push -q "$dir/remote.git" HEAD:refs/heads/side
  rc_not 0
  eq "nothing with the secret" none "$(git --git-dir="$dir/remote.git" rev-parse -q --verify side || echo none)"
}

# A secret already on origin was scanned when it left: the test installation, whose throwaway repository starts empty,
# does not scan the whole history again; a secret only in the clone is still stopped.
# difference: D-8, the secret scan in place of the terms scan; the scan of a range has no line per file.
test_scratch_destination_skips_what_origin_has() {
  fixture
  printf 'an old LEAKED line\n' >"$R/old.txt"
  git -C "$R" add -- old.txt
  git -C "$R" commit -q -m "an old commit, already public"
  git -C "$R" push -q origin developer
  run open --branch "$B"
  local dir="$C/tmp/test-install/20261118-120000" snap
  mkdir -p "$dir"
  git init -q --bare "$dir/remote.git"
  snap="$(git -C "$C" commit-tree "$(git -C "$C" write-tree)" -p HEAD -m "test installation snapshot")"
  in_clone push -q "$dir/remote.git" "$snap:refs/heads/main"
  rc_is 0
  eq "the snapshot reached the throwaway repository" "$snap" "$(git --git-dir="$dir/remote.git" rev-parse -q --verify main)"
  # A secret the clone adds, not on origin, is still stopped there.
  printf 'a new LEAKED line\n' >"$C/new.txt"
  git -C "$C" add new.txt
  git -C "$C" commit -q --no-verify -m "a new secret" >/dev/null 2>&1
  snap="$(git -C "$C" commit-tree "$(git -C "$C" write-tree)" -p HEAD -m "test installation snapshot")"
  in_clone push -q "$dir/remote.git" "$snap:refs/heads/side"
  rc_not 0
  eq "nothing with the secret" none "$(git --git-dir="$dir/remote.git" rev-parse -q --verify side || echo none)"
}

# BR-5: only an absolute path strictly inside the clone's tmp/, links resolved: never outside it, never by a named
# remote, never a relative path or a URL.
# difference: D-4, D-6, the flow's wording: "main is a permanent branch".
test_scratch_destination_is_only_the_clones_tmp() {
  fixture
  run open --branch "$B"
  commit_in a.txt one
  local snap target
  snap="$(git -C "$C" rev-parse HEAD)"
  mkdir -p "$C/tmp" "$BASE/outside.$CURRENT"
  for target in "$BASE/outside.$CURRENT/r.git" "$C/r.git" "$C/tmp/../r.git" "$C/tmp/link.git" "$C/tmp/named.git"; do
    rm -rf "$target"
    git init -q --bare "$target"
  done
  rm -rf "$C/tmp/link.git"
  ln -s "$BASE/outside.$CURRENT/r.git" "$C/tmp/link.git"
  for target in "$BASE/outside.$CURRENT/r.git" "$C/r.git" "$C/tmp/../r.git" "$C/tmp/link.git" "file://$C/tmp/named.git"; do
    in_clone push -q "$target" "$snap:refs/heads/main"
    rc_not 0
    has "main is a permanent branch"
  done
  git -C "$C" remote add scratch "$C/tmp/named.git"
  in_clone push -q scratch "$snap:refs/heads/main"
  rc_not 0
  has "main is a permanent branch"
  OUT="$(cd "$C" && git push -q tmp/named.git "$snap:refs/heads/main" 2>&1)"
  RC=$?
  rc_not 0
  has "main is a permanent branch"
  eq "nothing reached outside tmp/" none "$(git --git-dir="$BASE/outside.$CURRENT/r.git" rev-parse -q --verify main || echo none)"
  eq "nothing by a name or a relative path" none "$(git --git-dir="$C/tmp/named.git" rev-parse -q --verify main || echo none)"
}

test_run_refuses_paths_outside_the_clone_and_its_git_dir() {
  fixture
  run open --branch "$B"
  # difference: D-7, run asks the judge of place: a path outside the clone, or in its git dir, is denied, nothing run;
  # the judge's wording says where the right place is.
  run run "$W" -- touch marker ../../escape
  rc_is 1
  has "is outside the work branch path"
  [ ! -e "$C/marker" ] && [ ! -e "$R/tmp/escape" ]; check "nothing ran" $?
  run run "$W" -- cat "$BASE/scan.sh"
  rc_is 1
  run run "$W" -- ls "~"
  rc_is 1
  run run "$W" -- ls ~/x
  rc_is 1
  ln -s "$BASE" "$C/link"
  run run "$W" -- cat link/x
  rc_is 1
  rm "$C/link"
  # Attached values of short options and --opt=value.
  run run "$W" -- cp "-t$BASE" README.md
  rc_is 1
  # difference: D-7, D-9, the judge reads a value glued to a cluster of short options after its first letter only,
  # as the Bash guard does (cp -t<dir> denied); one glued after a later letter (cp -at<dir>) is not seen: the
  # permission mode judges what the guard leaves open. Not asserted here.
  run run "$W" -- cp "--target-directory=$BASE" README.md
  rc_is 1
  [ ! -e "$BASE/README.md" ]; check "nothing copied outside" $?
  # The clone's git dir: its hooks and config.
  run run "$W" -- rm .git/hooks/pre-push
  rc_is 1
  [ -f "$C/.git/hooks/pre-push" ]; check "pre-push kept" $?
  run run "$W" -- cp README.md .git/config
  rc_is 1
  run run "$W" -- chmod -x .git/hooks/pre-push
  rc_is 1
  run run "$W" -- sed -i s/hooks/x/ .git/config
  rc_is 1
  run run "$W" -- mv .git moved
  rc_is 1
  run run "$W" -- rm -r sub/../.git
  rc_is 1
  run run "$W" -- touch .GIT/x
  rc_is 1
  eq "hooks path unchanged" "$C/.git/hooks" "$(git -C "$C" config core.hooksPath)"
  [ -x "$C/.git/hooks/pre-push" ]; check "pre-push still executable" $?
  run run "$W" -- rm -rf .
  rc_is 1
  run run "$W" -- chmod -R 777 .
  rc_is 1
  [ -d "$C/.git" ]; check "clone kept" $?
  run run nope -- ls
  rc_is 2
  run run 2026-01-01-missing -- ls
  rc_is 1
  run run "$W" ls
  rc_is 2
}

# difference: D-7, run has no closed list (replaces run_refuses_what_is_not_on_its_list, run_allows_its_list and
# run_refuses_abbreviated_and_grouped_options): what stays in the clone and reaches no remote runs, recorded; a command
# that reaches a remote, or one the judge cannot tell, runs nothing and is refused with the command that runs it
# through the execution record, for the permission mode to judge.
test_run_judges_the_place() {
  fixture
  run open --branch "$B"
  printf 'echo "ok-sh $*"\n' >"$C/ok.sh"
  printf 'print("ok-py")\n' >"$C/s.py"
  run run "$W" -- bash ok.sh one two
  rc_is 0
  eq "bash script with arguments" "ok-sh one two" "$OUT"
  run run "$W/claude-cli-agents-workspace" -- sh ok.sh
  eq "sh script" "ok-sh " "$OUT"
  run run "$W" -- python3 -I -B s.py
  eq "python script" ok-py "$OUT"
  local args
  while IFS= read -r args; do
    # shellcheck disable=SC2086  # each line is a command, split on purpose
    run run "$W" -- $args </dev/null
    [ "$RC" -eq 0 ]; check "allowed: $args" $?
  done <<'LIST'
cat README.md
ls -la
grep -n sample README.md
mkdir -p sub/dir
touch sub/dir/f
cp README.md sub/
rm -r sub
git status --short
LIST
  run run "$W" -- git add ok.sh s.py
  rc_is 0
  run run "$W" -- git commit -q -m "add the scripts"
  rc_is 0
  has "caw-work: pushed $B"
  eq "commit through run pushed" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
  # A remote: nothing runs, the command of the execution record is given.
  local dev
  dev="$(remote_sha developer)"
  run run "$W" -- git push origin HEAD:refs/heads/developer
  rc_is 1
  has "git reaches a remote system or acts outside the work branch path"
  has "Nothing was run"
  eq "developer unchanged" "$dev" "$(remote_sha developer)"
  run run "$W" -- curl example.com
  rc_is 1
  has "Nothing was run"
}

# The steps of a record, one per line: n script step exit_code result commit dirty session (- when it has none).
record_steps() { # request-steps.json
  python3 -I -c 'import json, sys
for s in json.load(open(sys.argv[1], encoding="utf-8"))["steps"]:
    print(s["n"], s["script"], s["step"], s["exit_code"], s["result"], s["commit"], s["dirty"], s.get("session", "-"))
' "$1"
}

# The execution record of a work branch (workspace/scripts/run-record.py, in the root as the product has it; the other
# scenarios run with no such file, so open and run are there exactly what they were): open gives the clone its
# identity, out of git, and its folder of logs at the root; run keeps the output, the exit code and the refusals of the
# command and records each step; nothing of it is ever committed or left as a file not committed at the root.
test_open_and_run_keep_the_execution_record() {
  fixture
  local session_was="${CLAUDE_CODE_SESSION_ID+set}" session_id="${CLAUDE_CODE_SESSION_ID-}"
  unset CLAUDE_CODE_SESSION_ID
  local record="$R/workspace/scripts/run-record.py" id logs base head
  cp "$SCRIPTS/run-record.py" "$record"
  git -C "$R" add workspace/scripts/run-record.py
  git -C "$R" commit -q -m "the execution record"
  git -C "$R" push -q origin developer
  base="$(remote_sha developer)"
  run open --branch "$B"
  rc_is 0
  has "pushed: $B"
  hasnt "attention:"
  hasnt "id:"
  id="$(head -n 1 "$C/.work-branch-hash" 2>/dev/null)"
  [[ "$id" =~ ^[0-9a-f]{12}$ ]]; check "the id is line 1 of .work-branch-hash: [$id]" $?
  eq "the branch, its base and its start" "branch: $B|base: developer|start: $base" "$(sed -n 2,4p "$C/.work-branch-hash" | tr '\n' '|' | sed 's/|$//')"
  eq "the identity is out of git" "" "$(git -C "$C" status --porcelain)"
  eq "by the clone's exclude file, not .gitignore" "1 0" "$(grep -cx '/.work-branch-hash' "$C/.git/info/exclude") $(grep -c 'work-branch-hash' "$C/.gitignore")"
  logs="$R/.work/logs/$id"
  [ -d "$logs" ]; check "the folder of the logs at the root" $?
  eq "root untouched" "" "$(git -C "$R" status --porcelain)"
  # A clone already open keeps its identity.
  run open --branch "$B"
  rc_is 0
  has "(already open)"
  eq "the same id" "$id" "$(head -n 1 "$C/.work-branch-hash")"
  eq "one exclude line" "1" "$(grep -cx '/.work-branch-hash' "$C/.git/info/exclude")"
  # run: the output and the exit code as they are, the output in the log, the step in the record.
  printf 'echo "ok-sh $*"\necho to-err >&2\nexit 3\n' >"$C/step.sh"
  run run "$W" -- bash step.sh one two
  rc_is 3
  eq "the output as it is" "ok-sh one two"$'\n'"to-err" "$OUT"
  eq "the log" "ok-sh one two"$'\n'"to-err" "$(cat "$logs/bash/001-step.log" 2>&1)"
  run run "$W" -- git status --short
  rc_is 0
  eq "git through the record" "?? step.sh" "$OUT"
  CLAUDE_CODE_SESSION_ID=session-acme-1 run run "$W/claude-cli-agents-workspace" -- python3 -m unittest --help
  rc_is 0
  has "usage:"
  # A refused command runs nothing and records nothing.
  # difference: D-7, the judge of place refuses, with its own wording.
  run run "$W" -- touch marker ../../escape
  rc_is 1
  has "is outside the work branch path"
  run run "$W" -- curl example.com
  rc_is 1
  has "Nothing was run"
  # A commit through run: the hooks push it, and the identity is never in it.
  run run "$W" -- git add --all
  rc_is 0
  run run "$W" -- git commit -q -m "a step"
  rc_is 0
  head="$(git -C "$C" rev-parse HEAD)"
  eq "the commit holds the script only" "step.sh" "$(git -C "$C" show --name-only --format= HEAD)"
  eq "the hooks pushed it" "$head" "$(remote_sha "heads/$B")"
  # A clone opened before the record (no identity) gets the same one at its first run: its branch and start are the same.
  rm "$C/.work-branch-hash"
  run run "$W" -- bash step.sh
  rc_is 3
  eq "the identity is back" "$id" "$(head -n 1 "$C/.work-branch-hash" 2>/dev/null)"
  eq "the steps" "1 bash step 3 fail $base True -
2 git status 0 pass $base True -
3 python3 unittest 0 pass $base True session-acme-1
4 git add 0 pass $base True -
5 git commit 0 pass $base True -
6 bash step 3 fail $head False -" "$(record_steps "$logs/request-steps.json" 2>&1)"
  eq "one log per step" "bash/001-step.log bash/006-step.log git/002-status.log git/004-add.log git/005-commit.log python3/003-unittest.log" \
    "$(cd "$logs" && find . -name '*.log' | sed 's|^\./||' | sort | tr '\n' ' ' | sed 's/ $//')"
  OUT="$(python3 -I -B "$record" show --root "$R" --clone "$C" 2>&1)"
  RC=$?
  rc_is 0
  has "id: $id  branch: $B  base: developer"
  eq "no session id in a folder or file name" "" "$(find "$R/.work" -name '*session-acme*')"
  eq "the clone is clean" "" "$(git -C "$C" status --porcelain)"
  eq "the root has no file not committed" "" "$(git -C "$R" status --porcelain)"
  # --level and --class pass through to the record as they are; a value off its list or another option: 2, nothing
  # run or recorded.
  run run "$W" --level 1 --class environment -- bash step.sh
  rc_is 3
  eq "the level and the class" "7 1 environment" "$(python3 -I -c 'import json, sys
s = json.load(open(sys.argv[1], encoding="utf-8"))["steps"][-1]
print(s["n"], s.get("level"), s.get("class"))' "$logs/request-steps.json" 2>&1)"
  run run "$W" --level 7 -- bash step.sh
  rc_is 2
  run run "$W" --bogus -- bash step.sh
  rc_is 2
  # difference: D-10, the product's usage line names <work>/<clone>.
  has "[--level 1|2|3|4|production] [--class <class>] -- <command>..."
  eq "nothing more recorded" "7" "$(python3 -I -c 'import json, sys
print(len(json.load(open(sys.argv[1], encoding="utf-8"))["steps"]))' "$logs/request-steps.json" 2>&1)"
  [ -z "$session_was" ] || export CLAUDE_CODE_SESSION_ID="$session_id"
}

test_push_command() {
  fixture
  run open --branch "$B"
  export SCAN_EXIT=2
  commit_in a.txt one
  has "NOT pushed"
  unset SCAN_EXIT
  run push "$W"
  rc_is 0
  has "caw-work: pushed $B"
  eq "pushed by push" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
  run push "$W/claude-cli-agents-workspace"
  rc_is 0
  # difference: D-8, a secret in place of a company term.
  commit_in b.txt "LEAKED"
  local pushed
  pushed="$(remote_sha "heads/$B")"
  run push "$W"
  rc_is 1
  eq "a secret is not pushed" "$pushed" "$(remote_sha "heads/$B")"
  git -C "$C" switch -q -c other
  run push "$W"
  rc_is 1
  has "HEAD is not on $B"
  run push
  rc_is 2
  run push bad
  rc_is 2
  run push 2026-01-01-missing
  rc_is 1
}

test_status() {
  fixture
  run status
  has "no clone under .work/clones/"
  run open --branch "$B"
  run status "$W"
  rc_is 0
  # difference: D-10, the product's status line also names the base and the owner.
  has ".work/clones/$W/claude-cli-agents-workspace  branch=$B base=developer ahead=0 not-pushed=0 uncommitted=0 owner=none in-developer=yes"
  commit_in a.txt one
  printf 'x\n' >"$C/dirty.txt"
  commit_in b.txt "LEAKED"
  run status
  has "branch=$B base=developer ahead=2 not-pushed=1 uncommitted=1 owner=none in-developer=no"
  run status bad
  rc_is 2
}

test_close_refuses_what_would_be_lost() {
  fixture
  run open --branch "$B"
  commit_in a.txt one
  printf 'x\n' >"$C/dirty.txt"
  run close "$W"
  rc_is 1
  has "files changed and not committed"
  has "$B is not in origin/developer"
  rm "$C/dirty.txt"
  printf 'y\n' >>"$C/a.txt"
  git -C "$C" stash -q
  run close "$W"
  rc_is 1
  has "a stash"
  git -C "$C" stash drop -q
  commit_in b.txt "LEAKED"
  run close "$W"
  rc_is 1
  has "commits not on the remote"
  printf 'notes\n' >"$R/.work/clones/$W/notes.txt"
  printf '{"attempts": []}\n' >"$R/.work/clones/$W/attempts.json"
  run close "$W"
  has "notes.txt: not a clone made by open"
  hasnt "attempts.json"
  [ -d "$C" ]; check "clone kept" $?
  run close bad
  rc_is 2
  run close "$W" --force
  rc_is 2
  run close 2026-01-01-missing
  rc_is 1
}

# difference: D-10, the product's wording: "deleted on the remote: <branch> (it is merged)".
test_close_after_the_merge_deletes_the_remote_branch() {
  fixture
  run open --branch "$B"
  commit_in a.txt one
  merge_into_developer
  # The effort-ladder counter is part of the work folder: no reason to refuse, deleted with it.
  printf '{"attempts": []}\n' >"$R/.work/clones/$W/attempts.json"
  run close "$W"
  rc_is 0
  has "deleted on the remote: $B"
  has "closed: .work/clones/$W"
  [ ! -e "$R/.work/clones/$W" ]; check "folder removed, the counter with it" $?
  eq "remote branch deleted" none "$(remote_sha "heads/$B")"
  eq "developer kept" "$(git -C "$R" rev-parse developer)" "$(remote_sha developer)"
}

test_close_discard() {
  fixture
  run open --branch "$B"
  commit_in a.txt one
  commit_in b.txt "LEAKED"
  local pushed
  pushed="$(remote_sha "heads/$B")"
  run close "$W" --discard
  rc_is 0
  # difference: D-10, the product's wording: "closed:" for a discarded work too.
  has ".work/clones/$W"
  [ ! -e "$R/.work/clones/$W" ]; check "folder removed" $?
  eq "remote branch stays" "$pushed" "$(remote_sha "heads/$B")"
}

# Builds a test installation inside the clone as tests/test-install.sh leaves it (git-ignored tmp/test-install/
# <timestamp>/: core folders 555, files 444, executables 555, a bare remote.git), with two symlinks out of the work
# folder: to a read-only file and to a read-only folder of $BASE, which close must leave as they are.
read_only_install_in_clone() {
  local d="$C/tmp/test-install/20261118-101500"
  mkdir -p "$d/workspace/rules/skills/merge" "$d/workspace/scripts" "$d/home" "$BASE/outside.$CURRENT/dir"
  git init -q --bare "$d/remote.git"
  printf '# agents\n' >"$d/workspace/AGENTS.md"
  printf '# merge\n' >"$d/workspace/rules/skills/merge/SKILL.md"
  printf '#!/usr/bin/env bash\n' >"$d/workspace/scripts/aiwp.sh"
  printf 'keep\n' >"$BASE/outside.$CURRENT/file"
  printf 'keep\n' >"$BASE/outside.$CURRENT/dir/inner"
  ln -s "$BASE/outside.$CURRENT/file" "$d/workspace/link-to-file"
  ln -s "$BASE/outside.$CURRENT/dir" "$d/workspace/link-to-dir"
  chmod 444 "$d/workspace/AGENTS.md" "$d/workspace/rules/skills/merge/SKILL.md" "$BASE/outside.$CURRENT/file" \
    "$BASE/outside.$CURRENT/dir/inner"
  chmod 555 "$d/workspace/scripts/aiwp.sh" "$BASE/outside.$CURRENT/dir"
  find "$d/remote.git" -type f -exec chmod 444 {} +
  find "$d/remote.git" "$d/workspace" -type d -exec chmod 555 {} +
}
# Checks that what the symlinks of read_only_install_in_clone point at kept its modes and content.
outside_untouched() {
  [ ! -w "$BASE/outside.$CURRENT/file" ] && [ ! -w "$BASE/outside.$CURRENT/dir" ] &&
    [ ! -w "$BASE/outside.$CURRENT/dir/inner" ] && [ "$(cat "$BASE/outside.$CURRENT/dir/inner")" = keep ]
  check "the targets of the symlinks kept their modes" $?
}

# difference: D-10, the product's wording: "deleted on the remote".
test_close_after_a_test_installation_in_the_clone() {
  fixture
  run open --branch "$B"
  commit_in a.txt one
  read_only_install_in_clone
  merge_into_developer
  run close "$W"
  rc_is 0
  [ ! -e "$R/.work/clones/$W" ]; check "folder removed completely" $?
  eq "remote branch deleted" none "$(remote_sha "heads/$B")"
  case "$OUT" in *"closed: .work/clones/$W"*"deleted on the remote: $B"*) check "folder first, then the remote" 0 ;;
    *) check "folder first, then the remote" 1 ;; esac
  outside_untouched
}

test_close_discard_with_a_read_only_tree() {
  fixture
  run open --branch "$B"
  commit_in a.txt one
  read_only_install_in_clone
  local pushed
  pushed="$(remote_sha "heads/$B")"
  run close "$W" --discard
  rc_is 0
  has ".work/clones/$W"
  [ ! -e "$R/.work/clones/$W" ]; check "folder removed completely" $?
  eq "remote branch stays" "$pushed" "$(remote_sha "heads/$B")"
  outside_untouched
}

# A folder that cannot be deleted in full: close stops before the remote and says so; a later close finishes.
test_close_failed_delete_keeps_the_remote_branch() {
  fixture
  run open --branch "$B"
  commit_in a.txt one
  merge_into_developer
  local pushed
  pushed="$(remote_sha "heads/$B")"
  chmod 555 "$R/.work/clones"
  if [ ! -w "$R/.work/clones" ]; then
    run close "$W"
    rc_is 1
    has ".work/clones/$W could not be deleted in full"
    has "its merged branches stay on the remote"
    hasnt "deleted on the remote"
    [ -d "$R/.work/clones/$W/claude-cli-agents-workspace" ]; check "clone kept" $?
    eq "remote branch kept" "$pushed" "$(remote_sha "heads/$B")"
  fi
  chmod 755 "$R/.work/clones"
  run close "$W"
  rc_is 0
  has "closed: .work/clones/$W"
  has "deleted on the remote: $B"
  eq "remote branch deleted" none "$(remote_sha "heads/$B")"
  [ ! -e "$R/.work/clones/$W" ]; check "folder removed" $?
}

# Requests in progress: a fixture with the index of maintainers/: sample and other ready in to-do, idea an idea
# (ready false), each with its file, on developer, pushed; the merge driver declared (.gitattributes), as this
# repository has them.
requests_fixture() {
  fixture
  cp "$HERE/../.gitattributes" "$R/.gitattributes"
  mkdir -p "$R/maintainers/requests/to-do"
  printf '# Sample request\n\nBody.\n' >"$R/maintainers/requests/to-do/sample.md"
  printf '# Other request\n' >"$R/maintainers/requests/to-do/other.md"
  printf '# Idea\n' >"$R/maintainers/requests/to-do/idea.md"
  ix_at "$R" add request sample summary="A sample" ready=true
  ix_at "$R" add request other summary="Another" ready=true
  ix_at "$R" add request idea summary="An idea" ready=false
  git -C "$R" add -A
  git -C "$R" commit -q -m requests
  git -C "$R" push -q origin developer
}

dev_title() { git -C "$REMOTE" log -1 --format=%s developer; }
# The status of an item in the indexes of a tree-ish of the remote (default developer): its "status" field, or none.
status_on_remote() { # name, [tree-ish], [kind]
  local c out
  for c in requests plans archive; do
    out="$(git -C "$REMOTE" show "${2:-developer}:maintainers/$c/index.json" 2>/dev/null | python3 -I -c '
import json, sys
text = sys.stdin.read()
for item in (json.loads(text) if text.strip() else {}).get("items", []):
    if item.get("name") == sys.argv[1] and item.get("kind") == sys.argv[2]:
        print(item.get("status"))' "$1" "${3:-request}")"
    [ -z "$out" ] || { echo "$out"; return 0; }
  done
  echo none
}
on_remote() { git -C "$REMOTE" cat-file -e "developer:$1" 2>/dev/null; }
# The fields of a request in the index of a checkout's maintainers/, as index.py show prints them.
show_at() { # checkout, name
  python3 -I -B "$R/workspace/scripts/index.py" --root "$1/maintainers" show "$2" 2>&1
}

# start makes one transition commit on origin/developer, only the rename of the request and its entry's move fields,
# and the clone opened after it holds the move.
test_start_moves_the_request_and_pushes() {
  requests_fixture
  local before
  before="$(remote_sha developer)"
  run start sample.md --branch "$B"
  rc_is 0
  has "pushed: developer $(remote_sha developer | cut -c1-7) chore(requests): start sample"
  has "next: $CMD open --branch $B --request sample"
  eq "one commit on origin/developer" "$before" "$(git -C "$REMOTE" rev-parse developer^)"
  eq "title" "chore(requests): start sample" "$(dev_title)"
  git -C "$REMOTE" log -1 --format=%B developer | grep -qF "in progress on the branch $B"; check "body names the branch" $?
  eq "only the rename and the index" "$(printf 'M\tmaintainers/requests/index.json\nR100\tmaintainers/requests/to-do/sample.md\tmaintainers/requests/doing/sample.md')" \
    "$(git -C "$REMOTE" diff --name-status -M100% developer^ developer | LC_ALL=C sort)"
  OUT="$(python3 -I -B "$R/workspace/scripts/index.py" --root "$R/maintainers" shape "$(remote_sha developer)" request:sample --to doing 2>&1)"
  RC=$?
  rc_is 0
  eq "status doing" doing "$(status_on_remote sample)"
  eq "other unchanged" to-do "$(status_on_remote other)"
  eq "root equal to origin" "$(remote_sha developer)" "$(git -C "$R" rev-parse developer)"
  eq "root clean" "" "$(git -C "$R" status --porcelain)"
  run open --branch "$B" --request sample
  rc_is 0
  has "request: maintainers/requests/doing/sample.md (in progress in .work/clones/$W)"
  [ -f "$C/maintainers/requests/doing/sample.md" ]; check "the branch holds the move" $?
  [ ! -e "$C/maintainers/requests/to-do/sample.md" ]; check "not in to-do on the branch" $?
  eq "recorded" "maintainers/requests/doing/sample.md" "$(cat "$R/.work/clones/$W/.request")"
  eq "open moved no base" "chore(requests): start sample" "$(dev_title)"
  run start sample
  rc_is 1
  has "request:sample is in doing on origin/developer already: the request is in progress (/caw-request sample resumes it or starts over)"
  has "nothing was committed or pushed"
}

# Asserts that start refused and changed nothing: rc 1, the reason, origin/developer and the root where they were, the
# request still in to-do.
refused_unchanged() { # reason, remote developer before, root HEAD before
  rc_is 1
  has "$1"
  has "nothing was committed or pushed"
  eq "origin/developer unchanged" "$2" "$(remote_sha developer)"
  eq "root HEAD unchanged" "$3" "$(git -C "$R" rev-parse HEAD)"
  on_remote maintainers/requests/to-do/sample.md; check "still in to-do on origin" $?
}

test_start_refuses_a_local_commit() {
  requests_fixture
  printf 'x\n' >"$R/local.txt"
  git -C "$R" add local.txt
  git -C "$R" commit -q -m local
  local dev head
  dev="$(remote_sha developer)"
  head="$(git -C "$R" rev-parse HEAD)"
  run start sample
  refused_unchanged "developer has 1 commit(s) not on origin/developer" "$dev" "$head"
}

# difference: D-10, the product's wording: "in the repository", not "at the root".
test_start_refuses_an_uncommitted_file() {
  requests_fixture
  local dev head
  dev="$(remote_sha developer)"
  head="$(git -C "$R" rev-parse HEAD)"
  printf 'x\n' >"$R/loose.txt"
  run start sample
  refused_unchanged "1 file(s) not committed in the repository" "$dev" "$head"
  [ -f "$R/loose.txt" ]; check "the loose file is kept" $?
  rm "$R/loose.txt"
  printf 'more\n' >>"$R/README.md"
  run start sample
  refused_unchanged "1 file(s) not committed in the repository" "$dev" "$head"
  eq "the change is kept" " M README.md" "$(git -C "$R" status --porcelain)"
}

test_start_refuses_a_request_not_on_origin() {
  requests_fixture
  local dev head
  dev="$(remote_sha developer)"
  head="$(git -C "$R" rev-parse HEAD)"
  run start missing
  refused_unchanged "request:missing is not in the index of origin/developer" "$dev" "$head"
  # difference: D-10, the product's wording: "through the merge", the maintenance's skills not named.
  has "take that branch into the base through the merge, then run start again"
  printf '# Loose\n' >"$R/maintainers/requests/to-do/loose.md"
  run start loose
  refused_unchanged "request:loose is not on origin/developer, and maintainers/requests/to-do/loose.md is not committed" "$dev" "$head"
  has "Commit it on the branch that wrote it"
  rm "$R/maintainers/requests/to-do/loose.md"
  printf '# New\n' >"$R/maintainers/requests/to-do/new.md"
  ix_at "$R" add request new summary="New" ready=true
  git -C "$R" add -A
  git -C "$R" commit -q -m "new request"
  head="$(git -C "$R" rev-parse HEAD)"
  run start new
  refused_unchanged "request:new is not on origin/developer: committed here only" "$dev" "$head"
  has "Take its commit there through the merge, then run start again"
}

test_start_refuses_a_change_besides_the_move() {
  requests_fixture
  local dev head
  dev="$(remote_sha developer)"
  head="$(git -C "$R" rev-parse HEAD)"
  # A pre-commit hook that slips another file into the commit.
  printf '#!/usr/bin/env bash\nprintf "extra\\n" >extra.txt\ngit add extra.txt\n' >"$R/.git/hooks/pre-commit"
  chmod +x "$R/.git/hooks/pre-commit"
  run start sample
  rc_is 1
  has "the commit is not only chore(requests): start sample: rolled back, nothing was pushed"
  has "FAIL shape: extra.txt: changed by the commit, and not a file of this operation"
  eq "origin/developer unchanged" "$dev" "$(remote_sha developer)"
  eq "root rolled back" "$head" "$(git -C "$R" rev-parse HEAD)"
  [ -f "$R/maintainers/requests/to-do/sample.md" ] && [ ! -e "$R/maintainers/requests/doing" ]
  check "the tree is as before" $?
  eq "root clean" "" "$(git -C "$R" status --porcelain)"
  [ ! -e "$R/extra.txt" ]; check "the hook's file went with the commit" $?
  # A hook that changes a line of the request: no longer a pure rename.
  printf '#!/usr/bin/env bash\nprintf "changed\\n" >>maintainers/requests/doing/sample.md\ngit add maintainers/requests/doing/sample.md\n' >"$R/.git/hooks/pre-commit"
  run start sample
  rc_is 1
  has "is not a pure rename: its content changed"
  eq "origin/developer unchanged" "$dev" "$(remote_sha developer)"
  eq "root rolled back" "$head" "$(git -C "$R" rev-parse HEAD)"
  eq "root clean" "" "$(git -C "$R" status --porcelain)"
  # A hook that changes another entry of the index, then one that changes another field of the request's own entry.
  printf '#!/usr/bin/env bash\nAIWP_INDEX_NOW=2026-12-06T10:00:00Z python3 -I -B workspace/scripts/index.py --root maintainers set other priority=high >/dev/null\ngit add maintainers/requests/index.json\n' >"$R/.git/hooks/pre-commit"
  run start sample
  rc_is 1
  has "FAIL shape: request:other: its entry changed, and it is not an item of this operation"
  eq "origin/developer unchanged" "$dev" "$(remote_sha developer)"
  eq "root rolled back" "$head" "$(git -C "$R" rev-parse HEAD)"
  printf '#!/usr/bin/env bash\nAIWP_INDEX_NOW=2026-12-06T10:00:00Z python3 -I -B workspace/scripts/index.py --root maintainers set sample priority=high >/dev/null\ngit add maintainers/requests/index.json\n' >"$R/.git/hooks/pre-commit"
  run start sample
  rc_is 1
  has "FAIL shape: request:sample"
  eq "origin/developer unchanged" "$dev" "$(remote_sha developer)"
  eq "root rolled back" "$head" "$(git -C "$R" rev-parse HEAD)"
  eq "root clean" "" "$(git -C "$R" status --porcelain)"
  eq "still to-do" to-do "$(status_on_remote sample)"
}

test_start_refuses_off_developer() {
  requests_fixture
  local dev head
  git -C "$R" switch -q -c feat/elsewhere
  dev="$(remote_sha developer)"
  head="$(git -C "$R" rev-parse HEAD)"
  run start sample
  # difference: D-10, the product's wording: "the repository is on".
  refused_unchanged "the repository is on feat/elsewhere, not developer" "$dev" "$head"
}

# The eligibility of the plan, read from the index of origin/developer: an idea, a required predecessor still
# pending (the owner's decision, refused without it: order-is-a-question BR-6), a request merged already; a suggested
# one out of order is a warning, and it starts.
test_start_checks_the_eligibility() {
  requests_fixture
  local dev head
  ix_at "$R" set other 'after=[{"name": "sample", "order": "required"}]'
  printf '# Late\n' >"$R/maintainers/requests/to-do/late.md"
  ix_at "$R" add request late summary="Late" ready=true 'after=[{"name": "sample", "order": "suggested"}]'
  printf '# Finished\n' >"$R/maintainers/requests/to-do/finished.md"
  ix_at "$R" add request finished summary="Finished" ready=true
  ix_at "$R" move finished doing
  ix_at "$R" move finished dev
  git -C "$R" add -A
  git -C "$R" commit -q -m "orders"
  git -C "$R" push -q origin developer
  dev="$(remote_sha developer)"
  head="$(git -C "$R" rev-parse HEAD)"
  run start idea
  refused_unchanged "not eligible: request:idea" "$dev" "$head"
  run start other
  refused_unchanged "request:other starts only with the owner's decision: required sample is to-do; /caw-request asks it" "$dev" "$head"
  run start finished
  refused_unchanged "request:finished is in dev on origin/developer: it was merged and does not run again" "$dev" "$head"
  run start late
  rc_is 0
  has "warning: suggested sample is to-do"
  has "pushed: developer"
  eq "late in doing" doing "$(status_on_remote late)"
}

# The last history entry of a request in the index of a tree-ish of the remote, as JSON with its keys sorted, with
# "at" left out when a second argument says so.
last_entry_on_remote() { # name, [no-at]
  git -C "$REMOTE" show developer:maintainers/requests/index.json | python3 -I -c '
import json, sys
item = next(i for i in json.load(sys.stdin)["items"] if i.get("name") == sys.argv[1])
last = dict(item["history"][-1])
if sys.argv[2]:
    last.pop("at")
print(json.dumps(last, sort_keys=True))' "$1" "${2:-}"
}

# order-is-a-question AC-6, AC-7, BR-6: a request held only by the owner's decision (its required after in doing).
# The maintenance's index eligible is the product's, byte for byte, with no "not eligible:" line; start refuses it,
# nothing committed or pushed; start --start-anyway makes the start commit with the product's body line and the
# product's history entry (accepted), its shape checked; an idea stays refused with the option; the option on any
# other transition is a usage error; an eligible request with the option starts as it would without it.
test_start_anyway_by_the_owners_decision() {
  requests_fixture
  local dev head product prc copy
  printf '# B\n' >"$R/maintainers/requests/to-do/b.md"
  ix_at "$R" add request b summary="B" ready=true
  ix_at "$R" move b doing
  printf '# A\n' >"$R/maintainers/requests/to-do/a.md"
  ix_at "$R" add request a summary="A" ready=true 'after=[{"name": "b", "order": "required"}]'
  ix_at "$R" set idea 'after=[{"name": "b", "order": "required"}]'
  git -C "$R" add -A
  git -C "$R" commit -q -m "a after b, b started"
  git -C "$R" push -q origin developer
  dev="$(remote_sha developer)"
  head="$(git -C "$R" rev-parse HEAD)"
  # AC-7: the product's eligible and the maintenance's, the same output and exit code.
  product="$(python3 -I -B "$R/workspace/scripts/index.py" --root "$R/maintainers" eligible a 2>&1)"
  prc=$?
  run index eligible a
  rc_is 3
  eq "index eligible: the product's exit code" "$prc" "$RC"
  eq "index eligible: the product's output" "$product" "$OUT"
  eq "only the question" "ask: request:a: required b is doing" "$OUT"
  # AC-6: refused without the decision, nothing committed or pushed.
  run start a
  refused_unchanged "request:a starts only with the owner's decision: required b is doing; /caw-request asks it" "$dev" "$head"
  eq "still to-do" to-do "$(status_on_remote a)"
  # An idea stays refused with the option: ready is not true.
  run start idea --start-anyway
  refused_unchanged "ready is not true" "$dev" "$head"
  eq "the idea still to-do" to-do "$(status_on_remote idea)"
  # The option on put back, drop and archive: usage errors, nothing done.
  run drop a --start-anyway
  rc_is 2
  run archive --start-anyway
  rc_is 2
  run close "$W" --discard --start-anyway
  rc_is 2
  eq "origin/developer unchanged by the usage errors" "$dev" "$(remote_sha developer)"
  # The product's move on the same index, in a copy: the entry the start must write, but for its time.
  copy="$BASE/copy.$CURRENT"
  rm -rf "$copy"
  mkdir -p "$copy"
  cp -R "$R/maintainers" "$copy/maintainers"
  AIWP_INDEX_NOW=2026-12-07T10:00:00Z python3 -I -B "$R/workspace/scripts/index.py" --root "$copy/maintainers" \
    move a doing --start-anyway >/dev/null
  product="$(python3 -I -c '
import json, sys
item = next(i for i in json.load(open(sys.argv[1]))["items"] if i.get("name") == "a")
last = dict(item["history"][-1])
last.pop("at")
print(json.dumps(last, sort_keys=True))' "$copy/maintainers/requests/index.json")"
  run start a --start-anyway --branch feat/a-thing
  rc_is 0
  has "pushed: developer $(remote_sha developer | cut -c1-7) chore(requests): start a"
  eq "one commit on origin/developer" "$dev" "$(git -C "$REMOTE" rev-parse developer^)"
  eq "title" "chore(requests): start a" "$(dev_title)"
  git -C "$REMOTE" log -1 --format=%B developer | grep -qxF -- "- started by the person's decision, out of: required b is doing"
  check "the body names the decision, as the product's" $?
  git -C "$REMOTE" log -1 --format=%B developer | grep -qxF -- "- in progress on the branch feat/a-thing"
  check "the body names the branch" $?
  eq "a in doing" doing "$(status_on_remote a)"
  eq "the history entry keeps the decision" '{"accepted": ["required b is doing"], "event": "status", "from": "to-do", "to": "doing"}' \
    "$(last_entry_on_remote a no-at)"
  eq "the product's entry, but for its time" "$product" "$(last_entry_on_remote a no-at)"
  OUT="$(python3 -I -B "$R/workspace/scripts/index.py" --root "$R/maintainers" shape "$(remote_sha developer)" request:a --to doing 2>&1)"
  RC=$?
  rc_is 0
  eq "root equal to origin" "$(remote_sha developer)" "$(git -C "$R" rev-parse developer)"
  eq "root clean" "" "$(git -C "$R" status --porcelain)"
  # An eligible request with the option: started as without it, no decision recorded.
  run start sample --start-anyway
  rc_is 0
  eq "sample in doing" doing "$(status_on_remote sample)"
  ! git -C "$REMOTE" log -1 --format=%B developer | grep -qF "person's decision"
  check "no decision in the body of an eligible start" $?
  eq "no accepted on an eligible start" '{"event": "status", "from": "to-do", "to": "doing"}' "$(last_entry_on_remote sample no-at)"
}

# origin/developer moved between the fetch and the push: fetched, made again once; moved again: rolled back.
test_start_redoes_once_when_the_remote_moved() {
  requests_fixture
  local other="$BASE/other.$CURRENT" moved
  rm -rf "$other"
  git clone -q "$REMOTE" "$other"
  git -C "$other" switch -q developer
  # A pre-push hook of the root that pushes another commit to developer first: once, or every time with ALWAYS.
  cat >"$R/.git/hooks/pre-push" <<HOOK
#!/usr/bin/env bash
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE
if [ -e "$BASE/moved.$CURRENT" ] && [ ! -e "$BASE/always.$CURRENT" ]; then exit 0; fi
touch "$BASE/moved.$CURRENT"
git -C "$other" fetch -q origin
git -C "$other" reset -q --hard origin/developer
git -C "$other" commit -q --allow-empty -m "moved elsewhere"
git -C "$other" push -q origin HEAD:refs/heads/developer
HOOK
  chmod +x "$R/.git/hooks/pre-push"
  rm -f "$BASE/moved.$CURRENT" "$BASE/always.$CURRENT"
  run start sample
  rc_is 0
  has "origin/developer moved during the push: developer fast-forwarded to it"
  has "pushed: developer"
  eq "title" "chore(requests): start sample" "$(dev_title)"
  eq "on top of the other commit" "moved elsewhere" "$(git -C "$REMOTE" log -1 --format=%s developer^)"
  eq "root equal to origin" "$(remote_sha developer)" "$(git -C "$R" rev-parse developer)"
  # Moved again on the second push too: stop, nothing pushed.
  touch "$BASE/always.$CURRENT"
  run start other
  rc_is 1
  has "origin/developer moved again during the push: rolled back; nothing was pushed"
  moved="$(remote_sha developer)"
  eq "origin/developer holds only the other commits" "moved elsewhere" "$(dev_title)"
  on_remote maintainers/requests/to-do/other.md; check "other still in to-do on origin" $?
  [ -f "$R/maintainers/requests/to-do/other.md" ]; check "other still in to-do at the root" $?
  eq "root holds no start commit" "" "$(git -C "$R" rev-list "$moved..HEAD")"
  eq "root clean" "" "$(git -C "$R" status --porcelain)"
  rm -f "$R/.git/hooks/pre-push"
}

# A merge commit at the root's developer, not on the remote, as /caw-merge phase 2 makes before its push; prints it.
other_merge() {
  local side
  side="$(git -C "$R" commit-tree "HEAD^{tree}" -p HEAD -m "feature of another session")"
  git -C "$R" commit-tree "HEAD^{tree}" -p HEAD -p "$side" -m "Merge feature into developer"
}

# Asserts a transition commit refused because another operation moved the root: rc 1, the reason, origin/developer
# where it was, the root's developer on the other commit, the request still in to-do at the root and on origin.
moved_refused() { # remote developer before, the other commit
  rc_is 1
  # difference: D-10, the product's wording: "moving the repository".
  has "another operation is moving the repository; run it again once it ends"
  hasnt "pushed: developer"
  eq "origin/developer unchanged" "$1" "$(remote_sha developer)"
  eq "the root keeps the other commit" "$2" "$(git -C "$R" rev-parse developer)"
  git -C "$REMOTE" cat-file -e "$2" 2>/dev/null; check "the other commit is not on the remote" $((1 - $?))
  [ -f "$R/maintainers/requests/to-do/sample.md" ] && [ ! -e "$R/maintainers/requests/doing/sample.md" ]
  check "still in to-do at the root" $?
  show_at "$R" sample | grep -q 'status: to-do'; check "to-do in the root's index" $?
  on_remote maintainers/requests/to-do/sample.md; check "still in to-do on origin" $?
  eq "root clean" "" "$(git -C "$R" status --porcelain)"
}

# difference: D-10, test_start_refuses_when_developer_moves_before_its_commit is not ported: the moments it reached
# through the old script's test hooks (CAW_TEST_HOOK_AFTER_CHECKS, CAW_TEST_HOOK_AFTER_OPERATION, and
# CAW_TEST_HOOK_BEFORE_COMMIT, CAW_TEST_HOOK_BEFORE_PUSH below) are the seam of the product's library (transition.commit
# hook=), which the entry does not expose; they are proven there (workspace/scripts/tests/workbranch/test_transition.py:
# test_moved_before_the_commit, test_moved_at_the_commit_undoes_only_its_commit, test_the_push_sends_only_its_commit).

# HEAD moved between the check before the commit and the commit itself. Moved inside git commit (its pre-commit hook):
# the commit fails, only the files of the move are undone. Moved after the commit, before the push: refused, the
# other commit kept.
# difference: D-10, the moments the old script's test hooks (CAW_TEST_HOOK_*) reached have no hook in the product's
# library: the moves a git hook of the root can make are kept (in git commit, and before the push).
test_transition_commit_undoes_only_its_own_commit() {
  requests_fixture
  local dev x
  dev="$(remote_sha developer)"
  x="$(other_merge)"
  # Moved by the root's pre-commit hook: git commit refuses its own ref update (HEAD is not what it read).
  printf '#!/usr/bin/env bash\nunset GIT_INDEX_FILE\ngit update-ref refs/heads/developer %s\n' "$x" >"$R/.git/hooks/pre-commit"
  chmod +x "$R/.git/hooks/pre-commit"
  run start sample
  rm -f "$R/.git/hooks/pre-commit"
  moved_refused "$dev" "$x"
  git -C "$R" reset -q --hard "$dev"
  run start sample
  rc_is 0
  eq "a normal start after them" doing "$(status_on_remote sample)"
}

# Something lands on the root's developer during the push itself: the push sends the commit of the operation by its
# sha: origin/developer is exactly that commit, on the base, and the other commit is not published.
# difference: D-10, the moment is reached by a pre-push hook of the root (no CAW_TEST_HOOK_AT_PUSH in the product).
test_transition_push_sends_only_its_commit() {
  requests_fixture
  local dev made
  dev="$(remote_sha developer)"
  cat >"$R/.git/hooks/pre-push" <<'HOOK'
#!/usr/bin/env bash
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE
git update-ref refs/heads/developer "$(git commit-tree "HEAD^{tree}" -p HEAD -m "landed during the push")"
HOOK
  chmod +x "$R/.git/hooks/pre-push"
  run start sample
  rm -f "$R/.git/hooks/pre-push"
  rc_is 0
  made="$(git -C "$R" rev-parse developer^)"
  has "pushed: developer $(git -C "$R" rev-parse --short "$made") chore(requests): start sample"
  eq "origin/developer is the commit of the operation" "$made" "$(remote_sha developer)"
  eq "on the base read before the checks" "$dev" "$(git -C "$REMOTE" rev-parse developer^)"
  eq "the other commit stays at the root only" "landed during the push" "$(git -C "$R" log -1 --format=%s developer)"
  git -C "$REMOTE" cat-file -e "$(git -C "$R" rev-parse developer)" 2>/dev/null
  check "the other commit is not on the remote" $((1 - $?))
  eq "status doing" doing "$(status_on_remote sample)"
}

# Another operation moves the root's developer while start runs, and writes a file under maintainers/ of its own.
# The rollback undoes only the files of the move; the other file stays, and nothing else under maintainers/ is touched.
# difference: D-10, the moment is reached by the root's pre-commit hook (no CAW_TEST_HOOK_AFTER_OPERATION in the
# product), and the product's wording.
test_transition_rollback_keeps_a_file_it_did_not_write() {
  requests_fixture
  local dev x
  dev="$(remote_sha developer)"
  x="$(other_merge)"
  printf '#!/usr/bin/env bash\nunset GIT_INDEX_FILE\ngit update-ref refs/heads/developer %s\nprintf "notes\\n" >maintainers/requests/to-do/notes-of-another.md\n' "$x" >"$R/.git/hooks/pre-commit"
  chmod +x "$R/.git/hooks/pre-commit"
  run start sample
  rm -f "$R/.git/hooks/pre-commit"
  rc_is 1
  has "another operation is moving the repository; run it again once it ends"
  has "only the files of this operation under maintainers/ were undone"
  has "were not written by this operation and stay as they are"
  has "  maintainers/requests/to-do/notes-of-another.md"
  hasnt "pushed: developer"
  eq "origin/developer unchanged" "$dev" "$(remote_sha developer)"
  eq "the root keeps the other commit" "$x" "$(git -C "$R" rev-parse developer)"
  [ -f "$R/maintainers/requests/to-do/sample.md" ] && [ ! -e "$R/maintainers/requests/doing/sample.md" ]
  check "the move is undone" $?
  [ ! -e "$R/maintainers/requests/doing" ]; check "the folder the move made is gone" $?
  show_at "$R" sample | grep -q 'status: to-do'; check "to-do in the root's index" $?
  eq "the other file is still there" notes "$(cat "$R/maintainers/requests/to-do/notes-of-another.md" 2>&1)"
  eq "only the other file is left" "?? maintainers/requests/to-do/notes-of-another.md" "$(git -C "$R" status --porcelain -uall)"
}

test_start_usage() {
  requests_fixture
  run start
  rc_is 2
  run start a/b.md
  rc_is 2
  run start README.md
  rc_is 2
  run start sample --branch bad
  rc_is 2
  run start sample --branch feature/sample
  rc_is 2
  run start sample --bogus
  rc_is 2
  run start sample other
  rc_is 2
  on_remote maintainers/requests/to-do/sample.md; check "nothing moved" $?
}

# drop, a transition commit of the move alone: a request of to-do or a plan in planning to the archive's dropped/;
# refused for a request in doing and for a reason given (it goes in a work branch).
test_drop_is_a_transition_commit() {
  requests_fixture
  mkdir -p "$R/maintainers/plans/planning"
  printf '# Plan\n' >"$R/maintainers/plans/planning/old-plan.md"
  ix_at "$R" add plan old-plan summary="An old plan"
  git -C "$R" add -A
  git -C "$R" commit -q -m plan
  git -C "$R" push -q origin developer
  local dev
  run drop other --reason "absorbed"
  rc_is 2
  has "go in a work branch"
  run drop other
  rc_is 0
  has "pushed: developer"
  eq "title" "chore(requests): drop other" "$(dev_title)"
  eq "the rename and the two indexes" "$(printf 'A\tmaintainers/archive/index.json\nM\tmaintainers/requests/index.json\nR100\tmaintainers/requests/to-do/other.md\tmaintainers/archive/dropped/other.md')" \
    "$(git -C "$REMOTE" diff --name-status -M100% developer^ developer | LC_ALL=C sort)"
  eq "dropped" dropped "$(status_on_remote other)"
  run drop plan:old-plan
  rc_is 0
  eq "plan dropped" dropped "$(status_on_remote old-plan developer plan)"
  # difference: D-10, the product's title of a plan's drop is chore(plans), the scope of what moves.
  eq "plan title" "chore(plans): drop old-plan" "$(dev_title)"
  run start sample
  dev="$(remote_sha developer)"
  run drop sample
  rc_is 1
  has "request:sample is in doing: only a request in to-do drops"
  has "nothing was committed or pushed"
  eq "nothing pushed" "$dev" "$(remote_sha developer)"
  run drop nope
  rc_is 1
  has "nope cannot be dropped"
}

# archive, a transition commit: the requests in main and the plans promoted for more than N days, listed; with none,
# nothing committed.
test_archive_is_a_transition_commit() {
  requests_fixture
  local dev s
  run archive
  rc_is 0
  has "nothing to archive: nothing committed"
  dev="$(remote_sha developer)"
  eq "nothing pushed" "$dev" "$(remote_sha developer)"
  for s in doing dev qa main; do
    AIWP_INDEX_NOW=2026-11-01T10:00:00Z python3 -I -B "$R/workspace/scripts/index.py" --root "$R/maintainers" move sample "$s" >/dev/null
  done
  git -C "$R" add -A
  git -C "$R" commit -q -m "sample in production"
  git -C "$R" push -q origin developer
  run archive --days x
  rc_is 2
  run archive --requests --days 7
  rc_is 0
  has "archived: request:sample maintainers/archive/requests/sample.md"
  has "pushed: developer"
  eq "title" "chore(archive): archive 1 requests and 0 plans" "$(dev_title)"
  eq "archived" archived "$(status_on_remote sample)"
  git -C "$REMOTE" log -1 --format=%B developer | grep -qF -- "- request:sample -> maintainers/archive/requests/sample.md"
  check "the body lists it" $?
}

# open --request: only once per work and per request.
# difference: D-10, open --request of a request in to-do starts it first (the product's open, run before any clone,
# so the new branch holds the move): the refusal "not on origin/developer: run start first" is gone.
test_open_request_refusals() {
  requests_fixture
  run open --branch "$B" --request ../x
  rc_is 2
  [ ! -e "$R/.work/clones/$W" ]; check "nothing created" $?
  eq "branch not pushed" none "$(remote_sha "heads/$B")"
  run open --branch "$B" --request sample.md
  rc_is 0
  has "chore(requests): start sample"
  eq "started on origin/developer" doing "$(status_on_remote sample)"
  [ -f "$C/maintainers/requests/doing/sample.md" ]; check "the branch holds the move" $?
  run open --branch fix/another-thing --request sample
  rc_is 1
  has "maintainers/requests/doing/sample.md is in progress in .work/clones/$W"
  [ ! -e "$R/.work/clones/$TODAY-another-thing" ]; check "nothing created" $?
  run start other
  run open --branch "$B" --request other
  rc_is 1
  has ".work/clones/$W records another request (maintainers/requests/doing/sample.md)"
  run open --branch "$B" --request sample
  rc_is 0
  has "(already open)"
  eq "still recorded" "maintainers/requests/doing/sample.md" "$(cat "$R/.work/clones/$W/.request")"
}

# status names the request of each work and the stale ones.
test_status_names_the_request_and_the_stale_ones() {
  requests_fixture
  run start sample
  run open --branch "$B" --request sample
  run start other
  rc_is 0
  run status
  rc_is 0
  has ".work/clones/$W  request=maintainers/requests/doing/sample.md"
  has "branch=$B"
  has "stale: maintainers/requests/doing/other.md"
  hasnt "stale: maintainers/requests/doing/sample.md"
  run status "$W"
  has "request=maintainers/requests/doing/sample.md"
  hasnt "stale:"
}

# close --discard puts the request back to to-do by the reverse transition commit, before the folder goes.
test_close_discard_puts_the_request_back() {
  requests_fixture
  run start sample --branch "$B"
  run open --branch "$B" --request sample
  commit_in a.txt one
  local pushed start_sha
  pushed="$(remote_sha "heads/$B")"
  start_sha="$(remote_sha developer)"
  run close "$W" --discard
  rc_is 0
  has "pushed: developer"
  has "chore(requests): put back sample"
  has "request: maintainers/requests/to-do/sample.md (to-do again)"
  has ".work/clones/$W"
  eq "one commit on the start" "$start_sha" "$(git -C "$REMOTE" rev-parse developer^)"
  eq "title" "chore(requests): put back sample" "$(dev_title)"
  eq "only the rename and the index" "$(printf 'M\tmaintainers/requests/index.json\nR100\tmaintainers/requests/doing/sample.md\tmaintainers/requests/to-do/sample.md')" \
    "$(git -C "$REMOTE" diff --name-status -M100% developer^ developer | LC_ALL=C sort)"
  eq "status to-do" to-do "$(status_on_remote sample)"
  [ -f "$R/maintainers/requests/to-do/sample.md" ] && [ ! -e "$R/maintainers/requests/doing/sample.md" ]
  check "to-do again at the root" $?
  [ ! -e "$R/.work/clones/$W" ]; check "folder removed" $?
  eq "remote branch stays" "$pushed" "$(remote_sha "heads/$B")"
  run start sample
  rc_is 0
}

# The reverse commit is under the checks of start: refused, nothing is deleted; a request no longer in doing/ on
# origin/developer is not moved.
test_close_discard_refused_keeps_the_work() {
  requests_fixture
  run start sample
  run open --branch "$B" --request sample
  local dev
  dev="$(remote_sha developer)"
  printf 'x\n' >"$R/loose.txt"
  run close "$W" --discard
  rc_is 1
  # difference: D-10, the product's wording: "in the repository", not "at the root".
  has "1 file(s) not committed in the repository"
  has ".work/clones/$W was not deleted"
  [ -d "$C" ]; check "clone kept" $?
  eq "origin/developer unchanged" "$dev" "$(remote_sha developer)"
  rm "$R/loose.txt"
  # /caw-merge took it to dev meanwhile.
  ix_at "$R" move sample dev
  git -C "$R" add -A
  git -C "$R" commit -q -m "to dev"
  git -C "$R" push -q origin developer
  dev="$(remote_sha developer)"
  run close "$W" --discard
  rc_is 0
  has "attention: maintainers/requests/doing/sample.md is not on origin/developer"
  [ ! -e "$R/.work/clones/$W" ]; check "folder removed" $?
  eq "origin/developer unchanged" "$dev" "$(remote_sha developer)"
}

# A plain close after the merge: the record of the request is no obstacle, nothing moves, and a request /caw-merge
# left in doing/ is named.
test_close_after_the_merge_with_a_request() {
  requests_fixture
  run start sample
  run open --branch "$B" --request sample
  commit_in a.txt one
  merge_into_developer
  local dev
  dev="$(remote_sha developer)"
  run close "$W"
  rc_is 0
  # difference: D-10, the product's wording: "deleted on the remote".
  has "closed: .work/clones/$W"
  has "deleted on the remote: $B"
  has "attention: maintainers/requests/doing/sample.md is still in doing/"
  eq "no commit on developer" "$dev" "$(remote_sha developer)"
}

# merged moves the request of the work to dev in the work branch, with its Execution block and repos (this repository
# at the work's HEAD before it), in one commit checked by shape and pushed by the hooks; again: already; refused with
# another change not committed, nothing changed.
test_merged_moves_the_request_to_dev_in_the_branch() {
  requests_fixture
  run start sample
  run open --branch "$B" --request sample
  commit_in a.txt one
  local judged head
  judged="$(git -C "$C" rev-parse HEAD)"
  printf 'x\n' >"$C/stray.txt"
  printf '\n## Execution\n\nDone.\n' >>"$C/maintainers/requests/doing/sample.md"
  run merged "$W"
  rc_is 1
  has "has changes not committed besides maintainers/requests/doing/sample.md"
  eq "nothing committed" "$judged" "$(git -C "$C" rev-parse HEAD)"
  rm "$C/stray.txt"
  run merged "$W"
  rc_is 0
  has "committed: "
  has "request: maintainers/requests/dev/sample.md (dev; claude-cli-agents-workspace at ${judged:0:12})"
  eq "title" "chore(requests): merged sample into developer" "$(git -C "$C" log -1 --format=%s)"
  git -C "$C" log -1 --format=%B | grep -qF -- "- the Execution block of the merge"; check "the body names the block" $?
  eq "pushed by the hooks" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
  OUT="$(show_at "$C" sample)"
  has "status: dev"
  has "\"sha\": \"$judged\""
  grep -q '^## Execution' "$C/maintainers/requests/dev/sample.md"; check "the block is in the file" $?
  eq "clean" "" "$(git -C "$C" status --porcelain)"
  OUT="$(python3 -I -B "$R/workspace/scripts/index.py" --root "$C/maintainers" shape HEAD request:sample --to dev --set repos --edited 2>&1)"
  RC=$?
  rc_is 0
  head="$(git -C "$C" rev-parse HEAD)"
  run merged "$W"
  rc_is 0
  has "already: request:sample is in dev"
  eq "no new commit" "$head" "$(git -C "$C" rev-parse HEAD)"
}

# merged with no clone, at the root on developer: --request names it (to-do goes straight to dev), committed at the
# root and not pushed (/caw-merge pushes developer); usage and refusals change nothing.
test_merged_at_the_root() {
  requests_fixture
  local dev head
  dev="$(remote_sha developer)"
  head="$(git -C "$R" rev-parse HEAD)"
  run merged
  rc_is 2
  run merged --request nope
  rc_is 1
  # difference: D-10, the product's wording: "unknown request".
  has "request:nope: unknown request"
  run merged --request idea.md
  rc_is 0
  has "request: maintainers/requests/dev/idea.md (dev; claude-cli-agents-workspace at ${head:0:12})"
  eq "one commit at the root" "$head" "$(git -C "$R" rev-parse HEAD^)"
  eq "not pushed" "$dev" "$(remote_sha developer)"
  eq "clean" "" "$(git -C "$R" status --porcelain)"
  git -C "$R" switch -q -c feat/elsewhere
  run merged --request sample
  rc_is 1
  has "runs at the root on developer only"
}

# Start over: the remote work branch and the folder go, the request stays in doing/ with no commit, and a new clone of
# the same branch starts from the base.
test_close_start_over() {
  requests_fixture
  run start sample
  run open --branch "$B" --request sample
  commit_in a.txt one
  local dev
  dev="$(remote_sha developer)"
  run close "$W" --start-over
  rc_is 2
  run close "$W" --discard --start-over
  rc_is 0
  # difference: D-10, the product's wording: "deleted on the remote: <branch> (start over)", then "closed:".
  has "deleted on the remote: $B (start over)"
  has ".work/clones/$W"
  has "next: $CMD open --branch $B --request sample"
  eq "remote branch deleted" none "$(remote_sha "heads/$B")"
  [ ! -e "$R/.work/clones/$W" ]; check "folder removed" $?
  eq "no commit on developer" "$dev" "$(remote_sha developer)"
  on_remote maintainers/requests/doing/sample.md; check "still in doing/" $?
  run open --branch "$B" --request sample
  rc_is 0
  has "pushed: $B"
  eq "new clone from the base" "$dev" "$(git -C "$C" rev-parse HEAD)"
  [ ! -e "$C/a.txt" ]; check "the old work is gone" $?
}

# Start over never deletes a commit pushed to the work branch from elsewhere (the lease).
test_close_start_over_keeps_a_branch_pushed_from_elsewhere() {
  requests_fixture
  run start sample
  run open --branch "$B" --request sample
  commit_in a.txt one
  local other="$BASE/other.$CURRENT" pushed
  rm -rf "$other"
  git clone -q "$REMOTE" "$other"
  git -C "$other" switch -q "$B"
  git -C "$other" commit -q --allow-empty -m "from elsewhere"
  git -C "$other" push -q origin "$B"
  pushed="$(remote_sha "heads/$B")"
  run close "$W" --discard --start-over
  rc_is 1
  # difference: D-10, the product's wording: "on the remote".
  has "could not be deleted on the remote"
  [ -d "$C" ]; check "clone kept" $?
  eq "remote branch kept" "$pushed" "$(remote_sha "heads/$B")"
}

# Start over with no record of the sha pushed last is refused, never leasing on the tracking ref: here a fetch brought
# a commit pushed from elsewhere into it, which that lease would have deleted.
# difference: D-3, the sha pushed last is branch.<name>.pushed, not caw.pushed.
test_close_start_over_refuses_without_caw_pushed() {
  requests_fixture
  run start sample
  run open --branch "$B" --request sample
  commit_in a.txt one
  local other="$BASE/other.$CURRENT" pushed
  rm -rf "$other"
  git clone -q "$REMOTE" "$other"
  git -C "$other" switch -q "$B"
  git -C "$other" commit -q --allow-empty -m "from elsewhere"
  git -C "$other" push -q origin "$B"
  pushed="$(remote_sha "heads/$B")"
  git -C "$C" config --unset "branch.$B.pushed"
  git -C "$C" fetch -q origin
  eq "the tracking ref holds the commit from elsewhere" "$pushed" "$(git -C "$C" rev-parse "refs/remotes/origin/$B")"
  run close "$W" --discard --start-over
  rc_is 1
  has "records no sha it pushed"
  has "git push origin --delete $B"
  [ -d "$C" ]; check "clone kept" $?
  eq "remote branch kept" "$pushed" "$(remote_sha "heads/$B")"
  on_remote maintainers/requests/doing/sample.md; check "still in doing/" $?
}

# Resume: the folder gone, the branch on the remote: --resume checks it out, with no commit on the base.
test_open_resume() {
  requests_fixture
  run start sample
  run open --branch "$B" --request sample
  commit_in a.txt one
  local pushed dev
  pushed="$(remote_sha "heads/$B")"
  dev="$(remote_sha developer)"
  rm -rf "${R:?}/.work/clones/$W"
  run open --branch "$B" --request sample
  rc_is 1
  has "--resume to go on with it"
  run open --branch "$B" --request sample --resume
  rc_is 0
  has "resumed: $B from origin"
  hasnt "pushed: $B"
  eq "at the remote branch" "$pushed" "$(git -C "$C" rev-parse HEAD)"
  eq "upstream" "origin/$B" "$(git -C "$C" rev-parse --abbrev-ref '@{upstream}')"
  [ -f "$C/a.txt" ]; check "the work is there" $?
  eq "no commit on developer" "$dev" "$(remote_sha developer)"
  eq "recorded" "maintainers/requests/doing/sample.md" "$(cat "$R/.work/clones/$W/.request")"
  commit_in b.txt two
  eq "the next commit is pushed" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
  # --resume of a branch that is not on the remote starts from developer.
  run open --branch fix/fresh-start --resume
  rc_is 0
  has "fix/fresh-start is not on the remote"
  has "pushed: fix/fresh-start"
}

# A command of a terminal outside Claude Code: run in a grandchild whose parent has exited (a double fork), with
# CLAUDECODE removed, so no Claude Code process is above it even when the suite runs in a session.
detached() { # command...
  env -u CLAUDECODE python3 -I -c '
import os, subprocess, sys, time
read, write = os.pipe()
middle = os.fork()
if middle == 0:
    os.close(read)
    parent = os.getpid()
    if os.fork() == 0:
        while os.getppid() == parent:
            time.sleep(0.005)
        code = subprocess.call(sys.argv[1:])
        os.write(write, str(code).encode())
    os._exit(0)
os.close(write)
os.waitpid(middle, 0)
answer = b""
while True:
    chunk = os.read(read, 16)
    if not chunk:
        break
    answer += chunk
sys.exit(int(answer) if answer else 1)
' "$@"
}

# A root with v0.1.0 on main and qa adopted at main, all pushed, then one commit on developer.
flow_fixture() {
  fixture
  git -C "$R" tag -a v0.1.0 -m v0.1.0
  git -C "$R" push -q origin HEAD:main HEAD:qa v0.1.0
  printf 'feature\n' >"$R/feature.txt"
  git -C "$R" add feature.txt
  git -C "$R" commit -q -m "feat: a feature"
  git -C "$R" push -q origin developer
}

# qa, like developer and main, never leaves a work clone in a session; outside a session (a terminal) the ref locks
# step aside, and the scan of what leaves still holds.
test_flow_locks_step_aside_outside_a_session() {
  fixture
  git -C "$R" push -q origin main:qa
  run open --branch "$B"
  commit_in a.txt one
  local qa
  qa="$(remote_sha qa)"
  # difference: D-4, D-6, the flow's wording.
  in_clone push -q origin HEAD:qa
  rc_not 0
  has "qa is a permanent branch"
  eq "qa unchanged in a session" "$qa" "$(remote_sha qa)"
  OUT="$(detached git -C "$C" push -q origin HEAD:qa 2>&1)"
  RC=$?
  rc_is 0
  eq "a terminal moves qa" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha qa)"
  # difference: D-8, the secret scan holds outside a session (the terms scan did before).
  printf 'LEAKED\n' >"$C/t.txt"
  git -C "$C" add t.txt
  git -C "$C" commit -q --no-verify -m "a secret" >/dev/null 2>&1
  OUT="$(detached git -C "$C" push -q origin HEAD:refs/heads/chore/secret 2>&1)"
  RC=$?
  rc_not 0
  eq "the secret scan holds outside a session" none "$(remote_sha heads/chore/secret)"
}

# open takes the base and the start from the flow (fix-qa/ from the last version of qa, never its tip), refuses a
# way-down name, and the commit lock holds the clone's own branch on its base.
test_open_takes_the_base_from_the_flow() {
  flow_fixture
  git -C "$R" commit -q --allow-empty -m "after the version"
  git -C "$R" push -q origin developer:qa
  B="fix-qa/login-null"
  W="$TODAY-login-null"
  C="$R/.work/clones/$W/claude-cli-agents-workspace"
  run open --branch "$B"
  rc_is 0
  # difference: D-3, the base is branch.<name>.base.
  eq "base" qa "$(rec base)"
  eq "start: the last version of qa" "$(git -C "$R" rev-parse 'v0.1.0^{commit}')" "$(git -C "$C" rev-parse HEAD)"
  run open --branch "fix-qa-abc1234/login-null"
  rc_is 2
  has "only by the way down"
  run open --branch qa
  rc_is 2
  commit_in b.txt two
  rc_is 0
  git -C "$C" config "branch.$B.base" developer
  commit_in c.txt three
  rc_not 0
  has "refused"
  git -C "$C" config "branch.$B.base" qa
  git -C "$C" switch -q --detach
  commit_in d.txt four
  rc_not 0
  has "never on a detached HEAD"
  B="feat/sample-change"
  W="$TODAY-sample-change"
  C="$R/.work/clones/$W/claude-cli-agents-workspace"
}

# open of a clone already open writes its hooks again and points its core.hooksPath at them: a clone opened before a
# hook existed gets it and its locks hold.
# difference: D-10, the facade of the root (tests/facade/git) is not this suite's: its refusal of the session's own
# git config of the hooks stays with tests/test-caw-work.sh until step4.
test_open_repairs_the_hooks_of_an_old_clone() {
  flow_fixture
  run open --branch "$B"
  rc_is 0
  local h
  rm -f "$C/.git/hooks/pre-commit" "$C/.git/hooks/pre-push" "$C/.git/hooks/post-commit"
  git -C "$C" config --unset core.hooksPath
  git -C "$C" config --add core.hooksPath "$BASE/no-hooks"
  git -C "$C" config --add core.hooksPath "$BASE/no-hooks-either"
  run open --branch "$B"
  rc_is 0
  has "(already open)"
  eq "hooks path repaired, one value" "$C/.git/hooks" "$(git -C "$C" config --get-all core.hooksPath)"
  for h in pre-commit pre-push post-commit post-merge post-rewrite; do
    [ -x "$C/.git/hooks/$h" ]; check "hook $h back" $?
  done
  git -C "$C" switch -q --detach
  commit_in d.txt four
  rc_not 0
  has "never on a detached HEAD"
  git -C "$C" reset -q
  rm -f "$C/d.txt"
  git -C "$C" switch -q "$B"
  commit_in e.txt five
  rc_is 0
  eq "the push hook runs again" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
}

test_index_is_the_product_script_on_maintainers() {
  fixture
  mkdir -p "$R/maintainers/requests/to-do"
  printf '# sample\n' >"$R/maintainers/requests/to-do/sample-change.md"
  AIWP_INDEX_NOW=2026-12-06T10:00:00Z run index add request sample-change summary="A sample" ready=true focus=all
  rc_is 0
  has "added: request:sample-change to-do maintainers/requests/to-do/sample-change.md"
  local direct args
  for args in "list" "next" "next all" "check" "show sample-change"; do
    # shellcheck disable=SC2086  # the words of args are the arguments
    direct="$(cd "$R" && python3 -I -B workspace/scripts/index.py --root maintainers --group-alias all=prod --self-repo claude-cli-agents-workspace $args 2>&1)"
    # shellcheck disable=SC2086
    run index $args
    rc_is 0
    eq "index $args" "$direct" "$OUT"
  done
  has "focus: all"
  run index next
  has "prod  request:sample-change  to-do"
  run index show nope
  rc_is 2
}

# index status gets the maintenance's run, plan and close commands, the groups of maintainers/groups.json, the works
# of .work/clones/ that record a request, with their clones and the session of their request from the store of session
# names, and the language of the root's .claude/settings.local.json (none: English); a request in doing is never
# offered to run.
test_index_status_passes_the_names_and_the_works() {
  fixture
  cp "$SCRIPTS/session-title.py" "$SCRIPTS/session-rename.py" "$R/workspace/scripts/"
  cp "$HERE/caw-session-name.py" "$HERE/caw-session-index.py" "$R/tests/"
  mkdir -p "$R/tests/lib"
  cp "$HERE/lib/caw_common.py" "$R/tests/lib/"
  mkdir -p "$R/maintainers/requests/to-do" "$R/maintainers/plans/planning" "$R/.history/session-names" "$BASE/config.$CURRENT/sessions"
  printf '[{"id": "flow", "title": {"en": "Flow", "pt": "Fluxo", "es": "Flujo"}}]\n' >"$R/maintainers/groups.json"
  printf '{"applied": "rq-busy", "kind": "rq", "words": "busy", "request": "busy.md", "time": 1}\n' \
    >"$R/.history/session-names/s1.json"
  printf '# sample\n' >"$R/maintainers/requests/to-do/sample-change.md"
  printf '# busy\n' >"$R/maintainers/requests/to-do/busy.md"
  printf '# idle\n' >"$R/maintainers/requests/to-do/idle.md"
  printf '# draft\n' >"$R/maintainers/plans/planning/draft-idea.md"
  ix_at "$R" add request sample-change summary="A sample" ready=true subject=flow
  ix_at "$R" add request busy summary="Busy" ready=true
  ix_at "$R" add request idle summary="Idle" ready=true
  ix_at "$R" add plan draft-idea summary="A draft" criticality=high
  ix_at "$R" move busy doing
  ix_at "$R" move idle doing
  mkdir -p "$C/.git"
  printf 'maintainers/requests/doing/busy.md\n' >"$R/.work/clones/$W/.request"
  rm -f "$R/.claude/settings.local.json"
  CLAUDE_CONFIG_DIR="$BASE/config.$CURRENT" AIWP_INDEX_NOW=2026-12-06T10:00:00Z run index status
  rc_is 0
  has "### Flow"
  has "| 🔵 | 1 | — | busy running: session rq-busy, branch - | Busy |"
  has "| 🔵 | 2 | — | idle running: no open work, branch - | Idle |"
  # difference: D-10, the close command of the board is the entry's (the profile's close_command).
  has "- $W (busy): session rq-busy is not running — resume: /caw-request busy, in a new session; end: python3 -I -B workspace/scripts/work-branch.py --root . --profile tests/caw-work-branch.json close $W --discard"
  has "- Request: \`/caw-request sample-change\`, in a new session"
  has "- Plan: \`/caw-new-request draft-idea\` turns it into a request (or the architect)"
  hasnt "\`/caw-request busy\`"
  hasnt "\`/caw-request idle\`"
  AIWP_INDEX_NOW=2026-12-06T10:00:00Z run index status --doing
  rc_is 0
  has "| 🔵 | busy | maintainers/requests/doing/busy.md | Busy | $W; branch -; clones claude-cli-agents-workspace; no steps"
  has "| 🔵 | idle | maintainers/requests/doing/idle.md | Idle | no open work; branch -; clones none; no steps"
  hasnt "/caw-request"
  mkdir -p "$R/.claude"
  printf '{\n  "language": "portuguese"\n}\n' >"$R/.claude/settings.local.json"
  AIWP_INDEX_NOW=2026-12-06T10:00:00Z run index status
  rc_is 0
  has "**Próximo a rodar**"
  has "- Request: \`/caw-request sample-change\`, numa sessão nova"
  hasnt "Next to run"
  printf 'not json\n' >"$R/.claude/settings.local.json"
  AIWP_INDEX_NOW=2026-12-06T10:00:00Z run index status
  rc_is 0
  has "**Next to run**"
  run index status --works '[]'
  rc_is 2
  has "--works given twice"
  printf '{\n  "language": "portuguese"\n}\n' >"$R/.claude/settings.local.json"
  run index status --language english
  rc_is 0
  has "**Next to run**"
  hasnt "Próximo a rodar"
}

# open configures the merge driver of the index in the clone (new or reused); a merge run in the clone where an index
# changed and the driver is not configured is refused before merging, naming the configuration and open; configured,
# both changes merge; a merge whose indexes then fail check exits 1, naming the failure.
test_run_merges_an_index_only_with_its_driver() {
  local head want
  fixture
  cp "$HERE/../.gitattributes" "$R/.gitattributes"
  mkdir -p "$R/maintainers/requests/to-do"
  printf '# sample\n' >"$R/maintainers/requests/to-do/sample-change.md"
  ix_at "$R" add request sample-change summary="A sample" ready=true
  git -C "$R" add -A
  git -C "$R" commit -q -m "the index"
  git -C "$R" push -q origin developer
  run open --branch "$B"
  rc_is 0
  want="python3 -I -B '$R/workspace/scripts/index.py' merge-driver %O %A %B %P"
  eq "open configures the driver" "$want" "$(git config --file "$C/.git/config" merge.aiwp-index.driver)"
  # Adjacent fields of one item: a text conflict as plain text.
  ix_at "$C" set sample-change priority=high
  OUT="$(git -C "$C" commit -q -am "priority" 2>&1)"
  ix_at "$R" set sample-change ready=false
  git -C "$R" commit -q -am "ready"
  git -C "$R" push -q origin developer
  git -C "$C" config --unset merge.aiwp-index.driver
  head="$(git -C "$C" rev-parse HEAD)"
  run run "$W" -- git fetch -q origin
  run run "$W" -- git merge --no-edit -qm "Merge origin/developer into $B" origin/developer
  rc_is 1
  has "refused before merging: merge.aiwp-index.driver is not configured in $C, and maintainers/requests/index.json (merge=aiwp-index in .gitattributes) changed since the merge base"
  eq "nothing merged" "$head" "$(git -C "$C" rev-parse HEAD)"
  run open --branch "$B"
  has "(already open)"
  eq "a reused clone gets it back" "$want" "$(git -C "$C" config merge.aiwp-index.driver)"
  run run "$W" -- git merge --no-edit -m "Merge origin/developer into $B" origin/developer
  rc_is 0
  OUT="$(python3 -I -B "$R/workspace/scripts/index.py" --root "$C/maintainers" show sample-change 2>&1)"
  has "priority: high"
  has "ready: false"
  eq "the merge pushed" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
  # A merge whose indexes then fail check: exit 1, the failure named.
  printf '# stray\n' >"$R/maintainers/requests/to-do/stray.md"
  ix_at "$R" set sample-change summary="A sample, changed"
  git -C "$R" add -A
  git -C "$R" commit -q -m "a stray file"
  git -C "$R" push -q origin developer
  run run "$W" -- git fetch -q origin
  run run "$W" -- git merge --no-edit -m "Merge origin/developer into $B" origin/developer
  rc_is 1
  has "FAIL file-entry: maintainers/requests/to-do/stray.md has no entry"
  has "the index check failed after the merge"
}

# difference: D-10, the usage is the product's entry's, one shape of commands for both sides: its own usage line, open
# with [<work>] and --branch, run and push of <work>[/<clone>] (no --accept-terms: D-8).
test_usage() {
  fixture
  run --help
  rc_is 0
  has "Usage: python3 -I -B scripts/work-branch.py --root <folder> --profile <file> <command> [args]"
  has "open [<work>] [<repo>...] [--branch <type>/<slug>] [--request <name> [--start-anyway]] [--resume]"
  has "run <work>[/<clone>] [--level 1|2|3|4|production] [--class <class>] -- <command>..."
  has "push <work>[/<clone>]"
  hasnt "--accept-terms"
  has "start <name> [--branch <type>/<slug>] [--start-anyway]"
  has "close <work> [--discard [--start-over]]"
  has "index <command> [args]"
  run
  rc_is 2
  run nope
  rc_is 2
}

only=""
if [ "${1:-}" = "--only" ]; then
  [ $# -ge 2 ] || { echo "error: --only needs a test name" >&2; exit 2; }
  only="$2"
fi
tests="$(declare -F | awk '{print $3}' | grep '^test_')"
if [ -n "$only" ]; then
  printf '%s\n' "$tests" | grep -qxF -- "$only" || { echo "error: --only $only: no such test (a test_ function of this file)" >&2; exit 2; }
  tests="$only"
fi
for t in $tests; do
  CURRENT="$t"
  "$t"
  COUNT=$((COUNT + 1))
done
if [ "$FAILED" -eq 0 ]; then echo "ok: $COUNT tests"; else echo "failed: $FAILED checks"; exit 1; fi
```

### `tests/test-proofs.py` (alterado: o diff)

```diff
diff --git a/tests/test-proofs.py b/tests/test-proofs.py
index 8b97488..01d6d4f 100644
--- a/tests/test-proofs.py
+++ b/tests/test-proofs.py
@@ -746,6 +746,11 @@ class RealMap(unittest.TestCase):
         work = next(p for a in data['areas'] if a['name'] == 'work-clones' for p in a['proofs'])
         self.assertTrue(proofs.proof_matches(work, ['bash', 'tests/test-caw-work.sh']))
         self.assertFalse(proofs.proof_matches(work, ['bash', 'tests/test-caw-work.sh', '--only', 'test_usage']))
+        branch = next(p for a in data['areas'] if a['name'] == 'work-branch' for p in a['proofs'])
+        self.assertTrue(proofs.proof_matches(branch, ['bash', 'tests/test-caw-work-branch.sh']))
+        self.assertFalse(
+            proofs.proof_matches(branch, ['bash', 'tests/test-caw-work-branch.sh', '--only', 'test_usage'])
+        )
         gate = next(a for a in data['areas'] if a['name'] == 'gate')
         defect_run = next(p for p in gate['proofs'] if p['name'] == 'planted-defects')
         self.assertIn('--jobs', defect_run['command'])
@@ -757,6 +762,8 @@ class RealMap(unittest.TestCase):
             ('workspace/scripts/lib/flow-merge.sh', ['git-flow', 'work-clones', 'product-scripts']),
             ('workspace/scripts/check-ledger.sh', ['git-flow', 'work-clones', 'product-scripts']),
             ('workspace/scripts/run-cached.py', ['root-guard', 'installer', 'product-scripts']),
+            ('tests/caw-work-branch.json', ['work-branch']),
+            ('workspace/scripts/workbranch/push.py', ['work-branch', 'product-scripts']),
             ('workspace/rules/security.md', ['review-fixtures']),
             ('workspace/rules/review.md', ['review-fixtures']),
             ('workspace/rules/agents/reviewer.md', ['review-fixtures']),
```

### `workspace/scripts/README.md` (alterado: o diff)

```diff
diff --git a/workspace/scripts/README.md b/workspace/scripts/README.md
index 3913b82..7fb3b28 100644
--- a/workspace/scripts/README.md
+++ b/workspace/scripts/README.md
@@ -10,6 +10,7 @@ In an installed workspace the scripts never write in the core: their output goes
 | --- | --- | --- |
 | `validate.sh` | Runs the validation tools of `docker/compose.yaml` in Docker and prints PASS/FAIL per check: `secrets`, `vuln`, `iac`, `shell`, `dockerfile`, `markdown`, `mermaid`, `terraform`, `python`, `typescript`, `coverage` (and `cost`). The `secrets` check also fails when git tracks a `.env` or a `local.settings.json`. Compose reads `custom/env/docker.env` (else the defaults of `docker/.env.example`) and mounts the workspace read-only | `bash scripts/validate.sh --path projects/billing --only secrets,markdown` |
 | `aiwp-cmds.sh` | Work area: `open` a clone of a project (or of `custom/`, for a POC or the plans and requests of `/draft-prompt` and `/new-request`) in `.work/clones/<work>/`, on the branch of the request, whose type, base and start come from `git-flow.py` (`--branch fix-main/<slug>` from the last version of the remote `main`, `fix-qa/<slug>` from the last version of `qa`: the clones of `/bugfix`, which enter `qa` or `main` only through `bugfix publish`; the way-down branches `fix-qa-<sha>/`, `fix-main-<sha>/` are refused, opened only by `bugfix down`), pushed at every commit after a secret scan of the commits, with the merge driver of the index in its git config (new or reused: `lib/index-driver.sh`); inside a Claude Code session its git hooks also refuse a commit off the clone's branch or on a branch of another base, and a push of anything but that branch (a permanent branch, a tag, another ref); `open --request <name>` records the request the work runs, asked of the index of `custom/`, and moves one of `to-do` to `doing` once the clones are open (`index move`, committed alone in `custom/` and pushed; a request written by hand, its file untracked or changed there and its entry not committed, is scanned for secrets with `validate.sh --only secrets` before any clone and committed as it is, its file and its entry only, before the move; a secret found, a scan that did not run, a request the index refuses (`ready` false), one held only by the person's decision (a `required` after pending, a `notWith` in `doing`: `index eligible` exit 3) without `--start-anyway`, one already in progress or recorded by another work is refused before anything is created; with `--start-anyway`, the person's decision that `/request` asks, the move records the reasons accepted and the start commit names them). Each of these commits of `custom/` is made on a temporary git index from `HEAD` and checked by `index.py shape` before `HEAD` moves (compare and swap, once more on a new `HEAD`; `lib/index-driver.sh`): only the rename of that file and only that entry's move fields; anything else refuses it, nothing committed or pushed, the move put back, `--resume` checks out a branch already on the remote; `run`, `status` (the request of each work, the Docker copy groups of each clone and their ports, its playground, and `stale:` for a file of `custom/requests/doing/` no work records), `push`, `close` (refuses a folder holding anything but clones and the work's own files: gate files, `.request`, `attempts.json`, `agent-*`; destroys the work's copy groups and playgrounds; `--discard` puts the work's request back in `to-do` the same way (`index move`, the commit checked by `shape`); `--discard --start-over` deletes the remote work branches first, with the lease of the last push, and keeps the request in `doing/`, marking its `## Stopped` section `Discarded on <date>: started over.`); `up <work>/<clone>` publishes the task's copy in its own `agent_<MMDD>-<slug>` group, on random free ports in 61000-65535 set in an override file outside the clone (`AGENT_PORT_<SERVICE>_<PORT>` variables), on internal networks only but `<group>_edge` for a service that publishes a port (a service with a key off the safe list starts with a warning and gets no auto-allow of `exec`; what the isolation needs is still refused), `down` stops it; `deploy <repo> [developer\|main]` updates the final stack (`/docker-deploy`) with a rollback tag first, `rollback` returns to it. `up`, `deploy` and `rollback` run `docker-network.py guard` first: while a Docker network or address pool collides with a network of the machine, nothing is created, box C is printed and the exit code is 3; after their compose up the check runs again for the group, and a network of it that collides takes it down at once (a copy destroyed, a final stack `docker compose down`, never `-v`), box C, exit 3. `playground <work>/<clone>` (or `<repo>`, the final stack from `projects/<repo>` as checked out) runs the project without Docker, box C's option 2, through `playground.py`; `playground --stop`, `--destroy` and `--status` manage it, and the gate's merge destroys a copy's playground with its copy groups. `index <command>` runs `index.py --root custom <command>`, adding nothing but to `set <name> --step <id> ...`, a step record of `/request`, which it commits at once in `custom/` from `HEAD` (`chore(requests): step <id> of <name>`, checked by `shape --step`, another session's change not committed left as it is) and pushes; `merged <work>/<clone> [--request <name>]` (`/merge` step 8) moves the request of a clone phase 2 merged `doing` (or `to-do`) `→ dev`, with its Execution block, and records the clone's repo with the sha phase 1 judged (`repos`), in one commit of `custom/` checked by `shape --to dev --set repos --edited`, pushed (refused, nothing changed: phase 1 or 2 not done, a fix of `qa` or `main`, a request in `qa`, `main` or the archive, uncommitted changes in `requests/index.json`; again: `already`); `drop <name> [--reason <text>] [--by <name>]` (`/request --drop`, `/draft-prompt --drop`) drops a request in `to-do` or a plan in `planning` to `custom/archive/dropped/` in a commit of the move alone, then records the reason and the substitute (the references moved to it) with the archive's `README.md` when missing in a second commit, and pushes `custom/` once (refused, nothing changed: a request a work records, one in `doing`, `dev`, `qa` or `main`, a plan `promoted`, uncommitted changes in what it commits); `archive [--plans\|--requests] [--days N]` (`/archive`) lists and moves the requests in `main` and the plans `promoted` older than N days (default 7) in one commit of `custom/`, pushed; nothing old enough: nothing committed; `custom-main [--refresh]` prints and keeps `.work/custom-main/`, the read-only copy of `main` of `custom/` the container stacks start from (`custom-repos.sh main-copy`). Its `_stop-check` is the `Stop` hook | `bash scripts/aiwp-cmds.sh --help` |
+| `work-branch.py` (+ `work-branch.json`, `workbranch/`) | The work branches of a workspace, a thin entry over the libraries of `workbranch/` (each takes what it works on as parameters: the repository, the path, the remote, the branch, the data root): `--root <folder> --profile <file>` (both required; the profile the layout, its places relative to the root) then `start <name> [--branch <type>/<slug>]`, `open [<work>] [<repo>...] [--branch <type>/<slug>] [--request <name>] [--resume]` (no `<work>`: the work of a clone open on that branch, else `<today>-<slug>`; the profile's `types`, a list, filters the branch types the git flow takes, `null` keeps the flow's answer; every clone gets its execution record and, with `clone_settings`, the root's `language`), `run <work>[/<clone>] ... -- <command>`, `status [<work>]` (`in-<base>=yes\|no`), `push <work>[/<clone>]`, `close <work> [--discard [--start-over]]`, `merged [<work>[/<clone>]] [--request <name>]`, `index <command>` (the profile's `index_args` on every call), `drop <name> [--reason <text>] [--by <name>]`, `archive`, `hook` (the clone's hooks: the commit lock, the push after each commit, the pre-push: never a force, only the own branch in a session, no local env file, no secret; a scratch destination inside the clone's `tmp/` takes any branch, never a tag). Two layouts, told by the profile's facts, never its name: the data root a repository of its own (transition commits on the tip of its branch, pushed after), or a folder of the root that is the one repository the works clone (`repos.single` `.`, `data.own_repository` false: transition commits on what the remote holds, checked there and pushed at once; `start` runs before the clone opens; `merged` commits in the work branch; `drop` holds the move alone). `--help` has the rest | `python3 -I -B scripts/work-branch.py --root . --profile scripts/work-branch.json open billing-api --branch feat/invoice-total --request invoice-total` |
 | `aiwp-gate.sh` | The only ways into `projects/`, called through `aiwp-cmds.sh`: `gate` (the destination from the branch type, `git-flow.py`; phase 1: updated base, the merge lock (the branch brings only its own commits, nothing of another permanent branch, a merge commit included), the merge of the base refused first, merging nothing, when an `index.json` with the attribute `merge=aiwp-index` changed and the clone's driver of the index is not configured (naming it and `open`, which writes it), then `index.py check` on the data root of each index the branch brings in, full tests (a clone of `custom/` itself, which has none: the tests of what changed by kind, the index check, the rules configuration build, and `my-docker.py check` of each container stack of `my-dockers/` it changes, a failure refusing like a failing test, no docker a warning; a branch that adds or changes a file under the old `my-docker/` refused, naming `aiwp docker-fix`), `validate.sh`, env files and secrets, the audit of what leaves the base; only the hard rules refuse (secrets, env files, a failing test command, checks that change tracked files, the normalization scope rules), every other failing check of `validate.sh` is a warning under "Warnings" of the audit; phase 2 `--merge`: the merge lock again, then a fast-forward of the checked sha into the destination under the repository's lock and log (`lib/flow-lock.sh`, `.work/merges/<repo>/`), inside Claude Code only after a `/merge` the person typed in the session, with no argument, newer than its last merge and than 12 hours, one `/merge` per work; a `fix-qa/` or `fix-main/` clone is refused there (it enters with its version and tag, `bugfix publish`), a way-down clone of `/bugfix` enters under the person's `/bugfix` and names the next step; then the work branch leaves the remote with its shas logged first (the normalization branch too), the closing check names anything left pending, and the clone's Docker copy groups are destroyed; a clone of the older flow is refused with the way out; a normalization branch is judged on what it adds), `apply` (Terraform plan from `main`, then apply of that plan), the steps of `/normalize-projects`: `developer`, `checkpoint` (the annotated tags, pushed) and `bring` (`--from`; an empty destination folder is accepted, the source's own filters and fsmonitor never run; a folder with missing objects, a snapshot taken while git wrote or a gone `objects/info/alternates`, gives every complete branch and tag and names the others, or fails saying so and leaves nothing), and of `/import-workspace`: `bring` and `bring-branch` (one commit of a local folder outside the workspace, a branch, `HEAD` or a full sha, as a new local branch of a project; the folder may be the own git folder `<repo>/.git/worktrees/<name>` of a worktree moved with its workspace; a ref that points to a missing object or misses one in its history is refused, saying so; never a taken name, never a push) | `bash scripts/aiwp-gate.sh --help` |
 | `aiwp-flow.sh` | The promotions (a target of `custom/`, `promote main <target>`: `lib/flow-direct.sh` with `flow-direct.py`, from `developer` straight to `main` with a final tag, no `qa`), the fixes and the adoption of `qa`, called through `aiwp-cmds.sh promote` (`/promote`), `aiwp-cmds.sh bugfix` (`/bugfix`) and `aiwp-cmds.sh qa` (`/normalize-projects`, `lib/flow-adopt.sh`): `promote qa --plan [<project>...]` (read only after a fetch of branches and tags: the projects with something to promote and the ones left out, or the plan of the projects named, with the projects they depend on joined by the graph); `promote qa <project>...` inside Claude Code only after the person's `/promote qa` in the session (recorded apart from `/merge`'s, in `.history/merge-orders/promote/<session id>`; spent when a promotion ends): under the lock and log of each repo (`.work/merges/<repo>/promote-qa.log`), pending work on `developer` or a state no step matches stops it before anything changes; per repo the version commit `chore(release): <tag>` on the tip of `developer` (its `CHANGELOG.md` released as `[X.Y.Z-rc.N]`, the cycle renamed in place; a project root repo with its "Components" table), the build (`--test <repo>=<its build command>`) in a worktree of that commit under `.work/release-tests/`, every repo before any push (the test of the difference and the review of the integration run on the published candidate, `rules/quality.md` "Test levels"), then `developer`, `qa` and the annotated tag on that one commit in one atomic push (a refused `qa` moves nothing and tags nothing), the local refs, the requests of the index of `custom/` in `dev` whose sha is in `qa` in every repository of the git flow of their `repos` moved to `qa` in one commit of `custom/` (`chore(requests): promote <n> requests to qa`, `index_promote_commit` of `lib/index-driver.sh`, from `HEAD` by compare and swap; a stop after the publication moves them on the rerun, once), the closing check, and `promotion done` with the tag and commit of each repo; a dependency unchanged since its version in use reuses its tag; run again, it goes on from where it stopped. `promote main --plan [<project>...]` and `promote main <project>... [--rc <repo>=<tag>]... [--test <repo>=<command>]... [--untested <repo>]... [--lock <repo>=<command>]...` (`/promote main`, under the person's order for `main`): the newest candidate of `qa` (`--rc`: the one the person confirmed; what entered `qa` after it stays out) to `main` with the version commit `chore(release): <tag>` (`CHANGELOG.md` made final, the references to its dependencies' candidates made final with `flow-refs.py` and the lockfiles regenerated by `--lock`; a root repo's Components and "Production versions" tables; a first production joins `main` to the candidate's tree first, by plumbing), the full suites of the repos this production changes and of their dependents (`production_proof` of `lib/flow-production.sh`, all run and consolidated), then the document proof of each repo promoted (`flow-docs.py` and `validate.sh --only markdown` on the documents that differ from `main`); nothing moves on `main` while a suite or a document fails, and the stop names the route, `/bugfix qa` and the rerun (a failing test of `promote qa`: a `fix/<slug>` clone from `developer`, `/merge` and the rerun), `main` and the final tag in one atomic push (a protected `main`: a pull request from `promote-main/<tag>`, tagged after its merge on the judged tree), the cycle close of `qa` and `developer` (`lib/flow-cycle.sh`), the requests in `qa` whose sha is now in `main` moved to `main` the same way (`promote <n> requests to main`, after those a stopped promotion to `qa` left in `dev`), the closing check and `promotion done`; resumable from its log `.work/merges/<repo>/promote-main.log`. `bugfix plan\|publish\|down <work>` (`lib/flow-bugfix.sh`, `lib/flow-down.sh`; `bugfix --help`): the `fix-qa/` or `fix-main/` clones of a work, one unit published in dependency order, inside Claude Code only after the person's `/bugfix qa` or `/bugfix main` (`.history/merge-orders/bugfix/<session id>`, spent when the fix ends); `publish` checks the gate's phase 1 of each clone, the destination unchanged, the merge lock again and no earlier way down pending, makes the version commit `chore(release): <tag>` on the judged commit (a new candidate rc.N on `qa`, the cycle renamed in place; a patch X.Y.(Z+1) on `main`; never a major, a used version stops), tests it, pushes the destination and the tag in one atomic push, records the shas and deletes the fix branch, then opens the way down; `down` takes each repo one step down (`main` -> `qa` -> `developer`, `qa` -> `developer`): a way-down clone `.work/clones/<work>-to-<lower>/` on `fix-<upper>-<sha>/<slug>` from the tip of the branch below, the merge of the carried commit with `CHANGELOG.md` rebuilt (`flow-bugfix.py down-changelog`), a conflict left to the session; the gate takes each step in (a protected `qa`: a pull request, the step done when `qa` holds the carried commit or a squash of the judged step, its tree with the destination before as its one parent: `flow_squash_holds` of `lib/flow-close.sh`, which `way_down_pending` reads too); with no step left, the closing check and `fix done`; resumable from the logs `.work/merges/<repo>/<branch>.log` and the record `.work/merges/.fixes/<work>` | `bash scripts/aiwp-flow.sh --help`, `bash scripts/aiwp-cmds.sh bugfix --help` |
 | `git-flow.py` (+ `git-flow.json`) | The git flow `developer` → `qa` → `main` from its one source of truth, `git-flow.json` (data only: the permanent branches, the branch types by name, versions, scope, and the kinds of repository: `project`, every type, and `custom`, `custom/` and its POCs and tools of their own, `developer` and `main` with ordinary branches only): `type <branch>`, `kind <repo>` (the kind of a repository by its path), `base <branch>`, `start --repo <path> <branch>` (the commit a branch starts from: the tip of `developer` for `<type>/<slug>`, `main` before the adoption; the last version, the newest tag but `ai-workspace-migration/*`, of `qa` for `fix-qa/<slug>` and of `main` for `fix-main/<slug>`; the tip of `developer` or `qa` for the way downs `fix-qa-<sha>/` and `fix-main-<sha>/`), and the locks: `check-create` (the caller and the start), `check-commit` (the base the clone recorded), `check-merge` (the destination, and only the branch's own commits: none of another permanent branch, by sha or by content: a cherry-pick, a squash), `check-ref` (a permanent branch or a tag never moves directly), `session` (whether a command comes from a Claude Code session: `CLAUDECODE` or a Claude Code ancestor process; "no session" only when the walk reaches pid 1 with none, an inconclusive walk keeps the locks; the one session test of the facade, the clone hooks and the gate's merge order). `--kind` on `base`, `start` and `check-create` refuses a type the kind lacks (a `fix-qa/` of `custom/`). `table` prints the table for rules and skills to cite, its kinds included. Exit 0 allowed, 1 refused with the reason, 2 usage | `python3 -I scripts/git-flow.py table` |
```

### `workspace/scripts/check-workspace.sh` (alterado: o diff)

```diff
diff --git a/workspace/scripts/check-workspace.sh b/workspace/scripts/check-workspace.sh
index e1a281f..c0603b4 100644
--- a/workspace/scripts/check-workspace.sh
+++ b/workspace/scripts/check-workspace.sh
@@ -38,6 +38,8 @@ tests/docker-network/test-docker-network.sh
 tests/playground/test-playground.sh
 tests/qa-copy/test-qa-copy.sh
 tests/sonar/test-sonar.sh
+tests/workbranch/test-workbranch.sh
+tests/work-branch/test-work-branch.sh
 "
 
 # Locales every document of the product repository is translated to (check_i18n).
@@ -551,6 +553,8 @@ suite_inputs() {
     tests/playground/test-playground.sh) echo "playground.py aiwp-cmds.sh lib/flow-hooks.sh agent-copy.py docker-network.py guard-bash.sh guard-bash.py lib/projects.sh tests/playground tests/test_playground.py guard_flow.py git-flow.py git-flow.json lib/index-driver.sh" ;;
     tests/qa-copy/test-qa-copy.sh) echo "qa-copy.py tests/qa-copy tests/test_qa_copy.py" ;;
     tests/sonar/test-sonar.sh) echo "sonar.sh lib/env.sh tests/sonar ../docker/sonar/compose.yaml" ;;
+    tests/workbranch/test-workbranch.sh) echo "workbranch tests/workbranch git-flow.py git-flow.json guard-bash.py guard_flow.py run-record.py index.py index.schema.json" ;;
+    tests/work-branch/test-work-branch.sh) echo "work-branch.py work-branch.json workbranch tests/work-branch agent-copy.py git-flow.py git-flow.json guard-bash.py guard_flow.py run-record.py index.py index.schema.json lib/index-driver.sh session-rename.py" ;;
     tests/attempts/test-attempts.sh) echo "attempts.py tests/attempts tests/test_attempts.py" ;;
     tests/index/test-index.sh) echo "index.py index.schema.json tests/index tests/test_index.py lib/index-driver.sh" ;;
     tests/workspace-import/test-workspace-import.sh) echo "workspace-import.py prompt-log.py aiwp-cmds.sh lib/flow-hooks.sh aiwp-gate.sh lib/projects.sh tests/workspace-import tests/test_workspace_import.py lib/flow-merge.sh lib/flow-lock.sh lib/flow-close.sh lib/index-driver.sh index.py index.schema.json" ;;
```

### `workspace/scripts/git-flow.py` (alterado: o diff)

```diff
diff --git a/workspace/scripts/git-flow.py b/workspace/scripts/git-flow.py
index bf2d18e..7b468af 100644
--- a/workspace/scripts/git-flow.py
+++ b/workspace/scripts/git-flow.py
@@ -13,6 +13,7 @@ Usage: python3 -I scripts/git-flow.py type <branch>
        python3 -I scripts/git-flow.py check-commit --repo <path> [--remote <name>] <branch> <recorded-base>
        python3 -I scripts/git-flow.py check-merge --repo <path> [--remote <name>] <branch> <destination>
        python3 -I scripts/git-flow.py check-ref <ref> <old-sha> <new-sha>
+       python3 -I scripts/git-flow.py check-push [--repo <path>] [--locks] <own-branch> <ref> <old-sha> <new-sha>
        python3 -I scripts/git-flow.py table
        python3 -I scripts/git-flow.py session
        python3 -I scripts/git-flow.py --help
@@ -73,6 +74,14 @@ check-ref <ref> <old-sha> <new-sha>
                      A direct move of a ref (all zeros: none): creating, moving or deleting a permanent branch is
                      refused; creating a tag is refused (only the flow tags); moving or deleting a tag is always
                      refused (a published tag never moves). Any other branch or ref is allowed.
+check-push <own-branch> <ref> <old-sha> <new-sha>
+                     One ref of a push from a work branch path, as its pre-push hook gets it (<old-sha> what the
+                     remote holds, <new-sha> what is sent; all zeros: none). A force is always refused: <old-sha> and
+                     <new-sha> both given and <old-sha> not an ancestor of <new-sha>, or a commit --repo does not hold
+                     (--repo is needed to judge such a move). With --locks (the flow locks of a session) also every
+                     ref check-ref refuses, and any ref but refs/heads/<own-branch>, whose deletion passes; the own
+                     branch must be a work branch of the flow (a type, never permanent). Without --locks <own-branch>
+                     is not judged.
 table                Prints the table of the flow in Markdown, for rules and skills to cite.
 session              Whether the caller comes from a Claude Code session, the one test the git facade and the hooks
                      of the clones share: CLAUDECODE is set, or a process above the caller (its parent, the parent of
@@ -612,12 +621,16 @@ def cmd_check_merge(flow, args):
     return EXIT_OK
 
 
-def cmd_check_ref(flow, args):
-    """Checks a direct move of a ref."""
-    ref, old, new = args.ref, args.old_sha, args.new_sha
+def ref_move(command, ref, old, new):
+    """Checks the form of a ref move (a full ref name, two hex shas); returns (old is none, new is none)."""
     if not ref.startswith('refs/') or not SHA_RE.fullmatch(old) or not SHA_RE.fullmatch(new):
-        raise Usage('check-ref <ref> <old-sha> <new-sha>: a full ref name (refs/...) and two hex shas (zeros: none)')
-    old_none, new_none = set(old) == {'0'}, set(new) == {'0'}
+        raise Usage(f'{command} <ref> <old-sha> <new-sha>: a full ref name (refs/...) and two hex shas (zeros: none)')
+    return set(old) == {'0'}, set(new) == {'0'}
+
+
+def judge_ref(flow, ref, old, new):
+    """Raises Refused for a direct move of a ref the flow never allows: a permanent branch, a tag."""
+    old_none, new_none = ref_move('check-ref', ref, old, new)
     if ref.startswith('refs/heads/') and ref[len('refs/heads/') :] in flow.reserved:
         name = ref[len('refs/heads/') :]
         raise Refused(f'{name} is a permanent branch: only /merge, /promote and /bugfix move it; work on a branch of '
@@ -629,6 +642,35 @@ def cmd_check_ref(flow, args):
                           f'gets a new version')  # fmt: skip
         if not new_none:
             raise Refused(f'a tag ({tag}) is created only by the flow: /promote and /bugfix tag the versions')
+
+
+def cmd_check_ref(flow, args):
+    """Checks a direct move of a ref."""
+    judge_ref(flow, args.ref, args.old_sha, args.new_sha)
+    print(f'ok: {args.ref}')
+    return EXIT_OK
+
+
+def cmd_check_push(flow, args):
+    """Checks one ref of a push from a work branch path: never a force; with --locks, only its own branch."""
+    ref, old, new, own = args.ref, args.old_sha, args.new_sha, args.own_branch
+    old_none, new_none = ref_move('check-push', ref, old, new)
+    if args.locks:
+        judge_ref(flow, ref, old, new)
+        work_branch(flow, own, 'nothing leaves a work branch path whose own branch it is')
+        if ref != f'refs/heads/{own}':
+            raise Refused(f'a work branch path pushes only its own branch {own}, never {ref}; other work is another '
+                          f'work branch')  # fmt: skip
+    if not old_none and not new_none:
+        if args.repo is None:
+            raise Usage(f'check-push needs --repo to judge a move of {ref}')
+        git = Git(args.repo)
+        held, sent = git.commit(old), git.commit(new)
+        if held is None or sent is None or not git.is_ancestor(held, sent):
+            raise Refused(f'{ref} on the remote ({short(old)}) is not in what this push sends: that is a force push, '
+                          f'which a work branch never does; to keep the change, commit it on top of what is pushed: '
+                          f'git reset --soft {short(old)}, then git commit (a commit the remote has and this path '
+                          f'lacks: git fetch, then merge it)')  # fmt: skip
     print(f'ok: {ref}')
     return EXIT_OK
 
@@ -800,6 +842,11 @@ def parse_args(argv):
     ref = commands.add_parser('check-ref', add_help=False)
     for positional in ('ref', 'old_sha', 'new_sha'):
         ref.add_argument(positional)
+    push = commands.add_parser('check-push', add_help=False)
+    push.add_argument('--repo')
+    push.add_argument('--locks', action='store_true')
+    for positional in ('own_branch', 'ref', 'old_sha', 'new_sha'):
+        push.add_argument(positional)
     return parser.parse_args(argv)
 
 
@@ -812,6 +859,7 @@ COMMANDS = {
     'check-commit': cmd_check_commit,
     'check-merge': cmd_check_merge,
     'check-ref': cmd_check_ref,
+    'check-push': cmd_check_push,
     'table': cmd_table,
 }
 
```

### `workspace/scripts/index.py` (alterado: o diff)

```diff
diff --git a/workspace/scripts/index.py b/workspace/scripts/index.py
index 2bfef19..f550174 100644
--- a/workspace/scripts/index.py
+++ b/workspace/scripts/index.py
@@ -23,7 +23,7 @@ Usage: python3 -I -B scripts/index.py --root <data root> [--group-alias <from>=<
 --works-source <l>   the source of the open works, in the source fields of status --json (default aiwp-cmds.sh
                      status; the maintenance passes caw-work.sh status). Given once.
 --close-command <c>  the command that ends an open work, in Dead sessions of status (default bash scripts/aiwp-cmds.sh
-                     close; the maintenance passes bash tests/caw-work.sh close). Given once.
+                     close; the maintenance passes bash tests/caw-work.sh close), up to 160 characters. Given once.
 
 Collections, under the data root, each with its index.json at its own root ({"version": 1, "items": [...]}), created
 by the first write that needs it (a missing index is an empty collection):
@@ -443,6 +443,8 @@ RUN_COMMAND, PLAN_COMMAND, WORKS_SOURCE = '/request', '/new-request', 'aiwp-cmds
 CLOSE_COMMAND = 'bash scripts/aiwp-cmds.sh close'
 RUN_COMMAND_RE = re.compile(r'/[a-z0-9][a-z0-9-]*')
 WORKS_SOURCE_RE = re.compile(r'[A-Za-z0-9][A-Za-z0-9 ._/-]{0,79}')
+# A close command is a whole command line, the entry of the work branches with its root and profile included.
+CLOSE_COMMAND_RE = re.compile(r'[A-Za-z0-9][A-Za-z0-9 ._/-]{0,159}')
 
 
 class Usage(Exception):
@@ -3787,7 +3789,7 @@ def parse_global(argv):
                 '--run-command': ('run', RUN_COMMAND_RE),
                 '--plan-command': ('plan', RUN_COMMAND_RE),
                 '--works-source': ('works', WORKS_SOURCE_RE),
-                '--close-command': ('close', WORKS_SOURCE_RE),
+                '--close-command': ('close', CLOSE_COMMAND_RE),
             }[option]
             if key in names:
                 raise Usage(f'{option} given twice')
```

### `workspace/scripts/tests/check-workspace/test-check-workspace.sh` (alterado: o diff)

```diff
diff --git a/workspace/scripts/tests/check-workspace/test-check-workspace.sh b/workspace/scripts/tests/check-workspace/test-check-workspace.sh
index cd87cba..d0f3e34 100644
--- a/workspace/scripts/tests/check-workspace/test-check-workspace.sh
+++ b/workspace/scripts/tests/check-workspace/test-check-workspace.sh
@@ -29,7 +29,7 @@ STUB_LOG="$BASE_DIR/stub.log"
 FAKE_BIN="$BASE_DIR/fakebin"
 export STUB_LOG
 # The suites the gate must run, in order. The tree stubs exactly these.
-EXPECTED_SUITES="tests/test-projects-layout.sh tests/check-workspace/test-check-workspace.sh tests/guard-subagent-model/test-guard-subagent-model.sh tests/guard-bash/test-guard-bash.sh tests/setup-claude/test-setup-claude.sh tests/attempts/test-attempts.sh tests/index/test-index.sh tests/heavy-run/test-heavy-run.sh tests/aiwp-cmds/test-aiwp-cmds.sh tests/aiwp-gate/test-aiwp-gate.sh tests/git-flow/test-git-flow.sh tests/aiwp-project-state/test-aiwp-project-state.sh tests/custom-repos/test-custom-repos.sh tests/aiwp/test-aiwp.sh tests/aiwp-update/test-aiwp-update.sh tests/aiwp-update-list/test-aiwp-update-list.sh tests/pilot-mode/test-pilot-mode.sh tests/sync-env/test-sync-env.sh tests/run-tools/test-run-tools.sh tests/my-docker/test-my-docker.sh tests/docker-fix/test-docker-fix.sh tests/workspace-import/test-workspace-import.sh tests/workspace-import/test-workspace-import-folders.sh tests/workspace-import/test-workspace-import-git.sh tests/docker-network/test-docker-network.sh tests/playground/test-playground.sh tests/qa-copy/test-qa-copy.sh tests/sonar/test-sonar.sh"
+EXPECTED_SUITES="tests/test-projects-layout.sh tests/check-workspace/test-check-workspace.sh tests/guard-subagent-model/test-guard-subagent-model.sh tests/guard-bash/test-guard-bash.sh tests/setup-claude/test-setup-claude.sh tests/attempts/test-attempts.sh tests/index/test-index.sh tests/heavy-run/test-heavy-run.sh tests/aiwp-cmds/test-aiwp-cmds.sh tests/aiwp-gate/test-aiwp-gate.sh tests/git-flow/test-git-flow.sh tests/aiwp-project-state/test-aiwp-project-state.sh tests/custom-repos/test-custom-repos.sh tests/aiwp/test-aiwp.sh tests/aiwp-update/test-aiwp-update.sh tests/aiwp-update-list/test-aiwp-update-list.sh tests/pilot-mode/test-pilot-mode.sh tests/sync-env/test-sync-env.sh tests/run-tools/test-run-tools.sh tests/my-docker/test-my-docker.sh tests/docker-fix/test-docker-fix.sh tests/workspace-import/test-workspace-import.sh tests/workspace-import/test-workspace-import-folders.sh tests/workspace-import/test-workspace-import-git.sh tests/docker-network/test-docker-network.sh tests/playground/test-playground.sh tests/qa-copy/test-qa-copy.sh tests/sonar/test-sonar.sh tests/workbranch/test-workbranch.sh tests/work-branch/test-work-branch.sh"
 # How many suites the gate has: a new suite changes one line of this file, not every count below.
 SUITE_COUNT="$(echo "$EXPECTED_SUITES" | wc -w | tr -d ' ')"
 PASS=0
@@ -2143,7 +2143,7 @@ test_gate_runs_only_the_suite_of_what_changed() {
   has "the others say why they did not run" "SKIP suite scripts/tests/setup-claude/test-setup-claude.sh"
   has "the time of the check is printed" "PASS suites ("
   new_tree selection-no-suite
-  put scripts/session-rename.py
+  put scripts/bug-report.py
   branch_gate
   eq "a script with no suite runs none" "0" "$(grep -c '^suite ' "$STUB_LOG")"
   new_tree selection-gate
```

### `workspace/scripts/tests/test_git_flow.py` (alterado: o diff)

```diff
diff --git a/workspace/scripts/tests/test_git_flow.py b/workspace/scripts/tests/test_git_flow.py
index d6b5a43..819a0ad 100644
--- a/workspace/scripts/tests/test_git_flow.py
+++ b/workspace/scripts/tests/test_git_flow.py
@@ -637,6 +637,62 @@ class TestCheckRef(Base):
             self.assertEqual(code, gf.EXIT_USAGE, argv)
 
 
+class TestCheckPush(Base):
+    """One ref of a push from a work branch path: never a force; with --locks, only its own branch."""
+
+    def push(self, *argv, locks=True):
+        """The argv of check-push on the fake repository, --locks when asked."""
+        return ['check-push', '--repo', '.', *(['--locks'] if locks else []), *argv]
+
+    def test_the_own_branch_creation_fast_forward_and_deletion_pass(self):
+        """Created, moved forward, deleted: with the locks and without."""
+        work = self.repo.chain(self.dev, 2)
+        for locks in (True, False):
+            self.assertEqual(self.answer(*self.push('feat/x', 'refs/heads/feat/x', ZERO, work[0], locks=locks)),
+                             'ok: refs/heads/feat/x')  # fmt: skip
+            self.assertIn('ok:', self.answer(*self.push('feat/x', 'refs/heads/feat/x', work[0], work[1], locks=locks)))
+            self.assertIn('ok:', self.answer(*self.push('feat/x', 'refs/heads/feat/x', work[1], ZERO, locks=locks)))
+
+    def test_a_force_is_always_refused(self):
+        """An old commit not in what is sent, or one the repository lacks: with the locks and without."""
+        side = self.repo.commit(self.root)
+        for locks in (True, False):
+            self.assert_refused(self.push('feat/x', 'refs/heads/feat/x', self.dev, side, locks=locks),
+                                'that is a force push', f'git reset --soft {self.dev[:12]}')  # fmt: skip
+            self.assert_refused(self.push('feat/x', 'refs/heads/feat/x', ONE, self.dev, locks=locks), 'force push')
+        self.assert_refused(self.push('feat/x', 'refs/tags/v1.0.0', self.dev, side, locks=False), 'force push')
+
+    def test_the_locks_refuse_any_ref_but_the_own_branch(self):
+        """A permanent branch, a tag, another work branch, a ref outside refs/heads/."""
+        work = self.repo.commit(self.dev)
+        self.assert_refused(self.push('feat/x', 'refs/heads/developer', self.dev, work), 'developer is a permanent')
+        self.assert_refused(self.push('feat/x', 'refs/tags/v1.0.0', ZERO, work), 'created only by the flow')
+        self.assert_refused(self.push('feat/x', 'refs/heads/feat/y', ZERO, work), 'only its own branch feat/x',
+                            'never refs/heads/feat/y')  # fmt: skip
+        self.assert_refused(self.push('feat/x', 'refs/heads/feat/y', work, ZERO), 'only its own branch')
+        self.assert_refused(self.push('feat/x', 'refs/notes/commits', ZERO, work), 'never refs/notes/commits')
+
+    def test_the_locks_refuse_an_own_branch_of_no_work_type(self):
+        """A permanent own branch, or a name of no type, sends nothing."""
+        work = self.repo.commit(self.dev)
+        self.assert_refused(self.push('developer', 'refs/heads/developer', self.dev, work), 'permanent')
+        self.assert_refused(self.push('Feat/x', 'refs/heads/Feat/x', ZERO, work), 'matches no branch type')
+
+    def test_without_locks_any_ref_that_is_no_force_passes(self):
+        """Outside a session the ref locks step aside; the force does not."""
+        work = self.repo.commit(self.dev)
+        self.assertIn('ok:', self.answer(*self.push('feat/x', 'refs/heads/developer', self.dev, work, locks=False)))
+        self.assertIn('ok:', self.answer(*self.push('feat/x', 'refs/tags/v9.0.0', ZERO, work, locks=False)))
+
+    def test_usage_errors(self):
+        """A short ref name, a sha that is not hex, a missing argument, a move with no --repo."""
+        for argv in (['feat/x', 'feat/x', ZERO, ONE], ['feat/x', 'refs/heads/feat/x', 'xyz', ONE],
+                     ['feat/x', 'refs/heads/feat/x', ONE], ['feat/x', 'refs/heads/feat/x', ONE, TWO]):  # fmt: skip
+            code, _, err = self.run_main('check-push', *argv)
+            self.assertEqual(code, gf.EXIT_USAGE, argv)
+        self.assertIn('needs --repo', err)
+
+
 class TestTable(Base):
     """The readable table."""
 
```

### `workspace/scripts/tests/test_index.py` (alterado: o diff)

```diff
diff --git a/workspace/scripts/tests/test_index.py b/workspace/scripts/tests/test_index.py
index dbcdf73..1a639b0 100644
--- a/workspace/scripts/tests/test_index.py
+++ b/workspace/scripts/tests/test_index.py
@@ -2686,6 +2686,12 @@ Other statuses: requests to-do 7, doing 2, dev 1, qa 1, main 1; plans planning 3
                       '--works', works)[1]  # fmt: skip
         self.assertIn('resume: /caw-request login-sso, in a new session; end: bash tests/caw-work.sh close w1 '
                       '--discard\n', caw)  # fmt: skip
+        entry = 'python3 -I -B workspace/scripts/work-branch.py --root . --profile tests/caw-work-branch.json close'
+        caw = self.ix('--close-command', entry, 'status', '--works', works)[1]
+        self.assertIn(f'end: {entry} w1 --discard\n', caw)
+        code, _, err = self.ix('--close-command', 'x' * 161, 'status', '--works', works)
+        self.assertEqual(code, 2)
+        self.assertIn('--close-command', err)
         self.assertEqual(self.ok('next').splitlines()[0].split()[1], 'request:login-audit')
 
     def test_doing_is_never_offered_to_run(self):
```

### `workspace/scripts/tests/test_work_branch.py` (novo, 679 linhas)

```python
"""Unit tests of scripts/work-branch.py, in-process so the coverage gate measures it: the entry's arguments, its
dispatch and exit codes, the layout of a profile and the helpers of the places and of the data root.

git, the git flow and every subprocess are stood in for (workbranch_fake.EntryCase), so they run where git, bash and
docker are not installed; the folders are real, under a temporary root. The commands themselves are
test_work_branch_commands.py. Names are invented (billing-api, example.com).
"""

import json
import os
import subprocess
import unittest
from unittest import mock

import workbranch_fake as fake
from workbranch import common, link


class TestMain(fake.EntryCase):
    """main: the help, --root and --profile, the commands, the exit codes 0, 1 and 2."""

    def test_help(self):
        """--help prints the usage, exit 0; no argument, the usage on stderr, exit 2."""
        code, out, _ = self.call(self.wb.main, ['--help'])
        self.assertEqual(code, 0)
        self.assertIn('Usage: python3 -I -B scripts/work-branch.py', out)
        code, _, err = self.call(self.wb.main, [])
        self.assertEqual(code, 2)
        self.assertIn('Usage:', err)
        self.assertEqual(self.main('help')[0], 0)
        with mock.patch.object(self.wb.sys, 'argv', ['work-branch.py', '-h']):
            self.assertEqual(self.call(self.wb.main)[0], 0)

    def test_root_and_profile_are_required(self):
        """Missing, or without a value: exit 2."""
        code, _, err = self.call(self.wb.main, ['--root'])
        self.assertEqual(code, 2)
        self.assertIn('--root needs a value', err)
        code, _, err = self.call(self.wb.main, ['--root', self.root, 'status'])
        self.assertEqual(code, 2)
        self.assertIn('are required', err)
        self.assertEqual(self.main()[0], 2)

    def test_unknown_and_out_of_scope_commands(self):
        """A command of aiwp-cmds.sh, or none: exit 2."""
        code, _, err = self.main('promote', 'qa')
        self.assertEqual(code, 2)
        self.assertIn('bash scripts/aiwp-cmds.sh promote', err)
        code, _, err = self.main('frobnicate')
        self.assertEqual(code, 2)
        self.assertIn('unknown command: frobnicate', err)

    def test_dispatch_and_exit_codes(self):
        """Each command reaches its function; Stop, Usage and Refused give 1 or 2."""
        for command in self.wb.COMMANDS:
            with mock.patch.dict(self.wb.COMMANDS, {command: mock.Mock(return_value=0)}):
                self.assertEqual(self.main(command, 'x')[0], 0)
                self.wb.COMMANDS[command].assert_called_once()
        with mock.patch.object(self.wb, 'cmd_stop_check', return_value=0) as stop:
            self.assertEqual(self.main('_stop-check')[0], 0)
        stop.assert_called_once()
        with mock.patch.dict(self.wb.COMMANDS, {'push': mock.Mock(side_effect=common.Usage('bad'))}):
            code, _, err = self.main('push')
        self.assertEqual((code, err.strip()), (2, 'error: bad'))
        with mock.patch.dict(self.wb.COMMANDS, {'push': mock.Mock(side_effect=common.Refused('refused: no'))}):
            code, _, err = self.main('push')
        self.assertEqual((code, err.strip()), (1, 'refused: no'))
        with mock.patch.dict(self.wb.COMMANDS, {'push': mock.Mock(side_effect=self.wb.Stop(1))}):
            self.assertEqual(self.main('push')[0], 1)

    def test_a_bad_profile_is_a_usage_error(self):
        """A root or profile that cannot be read: exit 2."""
        code, _, err = self.call(self.wb.main, ['--root', os.path.join(self.root, 'gone'), '--profile',
                                                self.profile_path, 'status'])  # fmt: skip
        self.assertEqual(code, 2)
        self.assertIn('--root is no folder', err)


class TestLayout(fake.EntryCase):
    """Layout: the profile's places as absolute paths."""

    def write_profile(self, data):
        """Writes the profile file; returns its path."""
        path = os.path.join(self.root, 'other.json')
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(data if isinstance(data, str) else json.dumps(data))
        return path

    def test_the_places(self):
        """Paths, labels, the entry's argv, the prefixes."""
        layout = self.layout
        self.assertEqual(layout.works, self.works)
        self.assertEqual(layout.data_repo, self.data)
        self.assertEqual(layout.label(), 'custom/')
        self.assertEqual(layout.doing_prefix(), 'custom/requests/doing')
        self.assertEqual(layout.data_prefix(), '')
        self.assertEqual(layout.rel(self.source), 'projects/billing-api')
        self.assertEqual(layout.entry('hook')[-5:], ['--root', self.root, '--profile', self.profile_path, 'hook'])
        self.assertIsNotNone(layout.scripts['agent_copy'])
        data = fake.profile()
        data['data'] = dict(data['data'], own_repository=False)
        data['scripts'] = dict(data['scripts'], agent_copy=None)
        data['playgrounds'] = None
        layout = self.wb.Layout(self.root, self.write_profile(data))
        self.assertEqual(layout.data_repo, self.root)
        self.assertEqual(layout.data_prefix(), 'custom/')
        self.assertIsNone(layout.scripts['agent_copy'])
        self.assertIsNone(layout.playgrounds)

    def test_a_profile_that_is_not_one(self):
        """Unreadable, a key missing, a place outside the root, a clean mode unknown."""
        with self.assertRaisesRegex(common.Usage, 'cannot be read as JSON'):
            self.wb.Layout(self.root, self.write_profile('{'))
        with self.assertRaisesRegex(common.Usage, 'is not a profile'):
            self.wb.Layout(self.root, self.write_profile({'name': 'x'}))
        with self.assertRaisesRegex(common.Usage, 'relative to the root'):
            self.wb.Layout(self.root, self.write_profile(fake.profile(works='/etc')))
        with self.assertRaisesRegex(common.Usage, 'relative to the root'):
            self.wb.Layout(self.root, self.write_profile(fake.profile(works='a/../..')))
        data = fake.profile()
        data['data'] = dict(data['data'], clean='all')
        with self.assertRaisesRegex(common.Usage, 'data.clean'):
            self.wb.Layout(self.root, self.write_profile(data))


class TestEnvironment(fake.EntryCase):
    """session_id, locks and agent from the environment and the git flow."""

    def test_session_and_agent(self):
        """A safe session id only; agent when CLAUDECODE is set."""
        self.assertIsNone(self.wb.session_id())
        os.environ['CLAUDE_CODE_SESSION_ID'] = 'abc-123'
        self.assertEqual(self.wb.session_id(), 'abc-123')
        os.environ['CLAUDE_CODE_SESSION_ID'] = '../etc'
        self.assertIsNone(self.wb.session_id())
        self.assertFalse(self.wb.agent())
        os.environ['CLAUDECODE'] = '1'
        self.assertTrue(self.wb.agent())

    def test_locks(self):
        """The environment, or the git flow's session: only its "no session" (exit 1) releases them."""
        self.flow.on('session', code=1)
        self.assertFalse(self.wb.locks(self.layout))
        self.flow.on('session', code=0)
        self.assertTrue(self.wb.locks(self.layout))
        self.flow.on('session', code=1)
        os.environ['CLAUDECODE'] = '1'
        self.assertTrue(self.wb.locks(self.layout))


class TestScripts(fake.EntryCase):
    """flow_out, index, driver, push_data: the product scripts the entry calls."""

    def test_index_and_driver(self):
        """index.py on the data root; the shell function through bash, captured or not."""
        self.answer('show', out='{}')
        self.assertEqual(self.wb.index(self.layout, 'show', 'x').stdout, '{}')
        self.assertEqual(self.ran('show')[0][-4:], ['--root', self.data, 'show', 'x'])
        self.answer('index_push', code=0, out='said')
        self.assertEqual(self.wb.driver(self.layout, 'index_push', 'a'), (0, 'said'))
        self.assertEqual(self.wb.driver(self.layout, 'index_push', 'a', capture=False), (0, ''))
        self.assertEqual(self.wb.flow_out(self.layout, 'type', 'x'), (0, '', ''))

    def test_push_data(self):
        """The data root's repository pushed with the commits of the run; none when it is no repository."""
        self.call(self.wb.push_data, self.layout, ['sha1'])
        self.assertEqual(self.ran('index_push')[0][-2:], ['custom/', 'sha1'])
        data = fake.profile()
        data['data'] = dict(data['data'], own_repository=False)
        path = os.path.join(self.root, 'p2.json')
        with open(path, 'w', encoding='utf-8') as handle:
            json.dump(data, handle)
        layout = self.wb.Layout(self.root, path)
        self.runs.clear()
        self.call(self.wb.push_data, layout)
        self.assertEqual(self.ran('index_push'), [])
        os.makedirs(os.path.join(self.root, '.git'))
        self.call(self.wb.push_data, layout)
        self.assertEqual(len(self.ran('index_push')), 1)


class TestPlaces(fake.EntryCase):
    """source_of, clone_path and the work folders."""

    def top(self, path):
        """The fake git answers path as its own top."""
        self.git.on('rev-parse', '--show-toplevel', out=path + '\n', path=path)

    def test_source_of_a_project(self):
        """A folder of projects at any depth; its clone name joins the parts with --."""
        nested = os.path.join(self.projects, 'acme', 'billing-api')
        os.makedirs(nested)
        self.top(self.source)
        self.top(nested)
        self.assertEqual(self.wb.source_of(self.layout, 'billing-api/'), (self.source, 'billing-api', 'billing-api'))
        self.assertEqual(self.wb.source_of(self.layout, 'acme/billing-api')[1], 'acme--billing-api')

    def test_source_of_refusals(self):
        """Absolute, .., empty, missing, the projects folder itself, not the top of a repository."""
        self.assertIn('is a folder relative to projects/', self.stops(2, self.wb.source_of, self.layout, '/etc'))
        self.stops(2, self.wb.source_of, self.layout, '../x')
        self.stops(2, self.wb.source_of, self.layout, '')
        self.assertIn('repo not found', self.stops(1, self.wb.source_of, self.layout, 'missing'))
        self.stops(2, self.wb.source_of, self.layout, '.')
        self.assertIn('not the root of a git repo', self.stops(1, self.wb.source_of, self.layout, 'billing-api'))

    def test_source_of_the_data_root_and_own_folders(self):
        """The data root's repository by its name; a POC of its own; '.' for a single repository."""
        self.top(self.data)
        self.assertEqual(self.wb.source_of(self.layout, 'custom'), (self.data, 'custom', 'custom'))
        poc = os.path.join(self.data, 'pocs', 'scanner')
        self.assertIn('not found', self.stops(1, self.wb.source_of, self.layout, 'custom/pocs/scanner'))
        os.makedirs(poc)
        self.assertIn('not a repository of its own', self.stops(1, self.wb.source_of, self.layout,
                                                                 'custom/pocs/scanner'))  # fmt: skip
        os.makedirs(os.path.join(poc, '.git'))
        self.top(poc)
        self.assertEqual(self.wb.source_of(self.layout, 'custom/pocs/scanner')[1], 'custom--pocs--scanner')
        self.layout.single = '.'
        self.top(self.root)
        self.assertEqual(self.wb.source_of(self.layout, '.')[1], os.path.basename(self.root))

    def test_source_of_a_link_out_of_projects(self):
        """A project folder that is a link elsewhere: its name from the argument's parts."""
        elsewhere = os.path.join(self.root, 'elsewhere')
        os.makedirs(elsewhere)
        os.symlink(elsewhere, os.path.join(self.projects, 'linked'))
        self.top(elsewhere)
        self.assertEqual(self.wb.source_of(self.layout, './linked')[1], 'linked')

    def test_clone_path(self):
        """Absolute, relative to the root, or <work>/<clone>; refused elsewhere or when it is no clone; a <work> that is
        no work name: 2."""
        clone = self.clone()
        self.assertEqual(self.wb.clone_path(self.layout, '2026-12-10-total/billing-api'), clone)
        self.assertEqual(self.wb.clone_path(self.layout, '.work/clones/2026-12-10-total/billing-api'), clone)
        self.assertEqual(self.wb.clone_path(self.layout, clone), clone)
        self.assertIn('not found', self.stops(1, self.wb.clone_path, self.layout, '2026-12-01-gone/x'))
        self.assertIn('<work> must be', self.stops(2, self.wb.clone_path, self.layout, 'gone/x'))
        self.assertIn('is not a clone under', self.stops(1, self.wb.clone_path, self.layout, '../../projects'))
        self.assertEqual(self.wb.clone_path(self.layout, '2026-12-10-total'), clone)
        other = self.clone(name='other-api')
        self.assertIn('holds 2 clones (billing-api other-api): name one',
                      self.stops(1, self.wb.clone_path, self.layout, '2026-12-10-total'))  # fmt: skip
        self.assertEqual(self.wb.clone_path(self.layout, '2026-12-10-total/other-api'), other)
        self.assertIn('is not a clone under', self.stops(1, self.wb.clone_path, self.layout, self.works))
        os.makedirs(os.path.join(self.works, '2026-12-10-total', 'plain'))
        self.assertIn('not a clone', self.stops(1, self.wb.clone_path, self.layout, '2026-12-10-total/plain'))

    def test_work_folders_and_clones(self):
        """The works and their clones; none without the works folder."""
        clone = self.clone()
        os.makedirs(os.path.join(self.works, '2026-12-10-total', 'notes'))
        fake.write(os.path.join(self.works, 'a-file'))
        self.assertEqual(self.wb.work_folders(self.layout), [os.path.dirname(clone)])
        self.assertEqual(self.wb.branch_paths(self.layout), [clone])
        self.layout.works = os.path.join(self.root, 'none')
        self.assertEqual(self.wb.work_folders(self.layout), [])

    def test_records(self):
        """read_record None for no work branch; old_key reads aiwp.<key>."""
        clone = self.clone(base='developer')
        self.assertEqual(self.wb.read_record(clone)['base'], 'developer')
        self.git.on('for-each-ref', code=128, path='/none')
        self.assertIsNone(self.wb.read_record('/none'))
        self.assertIsNone(self.wb.old_key(clone, 'source'))
        self.git.config[clone]['aiwp.source'] = self.source
        self.assertEqual(self.wb.old_key(clone, 'source'), self.source)
        link.record(os.path.dirname(clone), 'custom/requests/doing/total.md')
        self.assertEqual(
            self.wb.recorded_request(self.layout, os.path.dirname(clone)), 'custom/requests/doing/total.md'
        )


class TestDataRoot(fake.EntryCase):
    """The data root's repository: its branch, the checks of its files, the request entry."""

    def setUp(self):
        """The data root is the top of its repository."""
        super().setUp()
        self.git.on('rev-parse', '--show-toplevel', out=self.data + '\n')

    def test_data_branch(self):
        """The profile's, else the one checked out; none: stop 1."""
        self.git.on('symbolic-ref', out='developer\n')
        self.assertEqual(self.wb.data_branch(self.layout), 'developer')
        self.layout.data_branch = 'main'
        self.assertEqual(self.wb.data_branch(self.layout), 'main')
        self.layout.data_branch = None
        self.git.on('symbolic-ref', code=1)
        self.assertIn('is not on a branch', self.stops(1, self.wb.data_branch, self.layout))

    def test_require_index(self):
        """A repository and the index scripts."""
        self.wb.require_index(self.layout)
        os.remove(self.layout.scripts['index_driver'])
        self.assertIn('index-driver.sh not found', self.stops(1, self.wb.require_index, self.layout))
        os.remove(self.layout.scripts['index'])
        self.assertIn('index.py not found', self.stops(1, self.wb.require_index, self.layout))
        self.git.on('rev-parse', '--show-toplevel', code=128)
        self.assertIn('is not a git repo', self.stops(1, self.wb.require_index, self.layout))

    def test_files_of_the_data_root(self):
        """porcelain, tracked, clean_file, require_clean and require_committed."""
        self.git.on('status', out=' M requests/index.json\n')
        self.assertIn('another session', self.stops(1, self.wb.require_clean, self.layout, 'requests/index.json'))
        self.assertEqual(self.git.called('status')[-1][-1], 'requests/index.json')
        self.assertIn('has changes not committed', self.stops(1, self.wb.require_committed, self.layout, 'a.md'))
        self.git.on('status', out='')
        self.wb.require_clean(self.layout, 'x')
        self.wb.require_committed(self.layout, 'a.md')
        self.assertTrue(self.wb.clean_file(self.layout, 'a.md'))
        self.git.on('ls-files', code=1)
        self.assertIn('is not committed', self.stops(1, self.wb.require_committed, self.layout, 'a.md'))
        self.git.on('rev-parse', '--show-toplevel', code=128)
        self.stops(1, self.wb.require_clean, self.layout, 'x')
        self.stops(1, self.wb.require_committed, self.layout, 'x')

    def test_request_entry(self):
        """The status and path; a name the index lacks, an index it cannot read, an entry with no fields."""
        self.answer('show', out=json.dumps({'item': {'status': 'to-do', 'path': 'custom/requests/to-do/a.md'}}))
        self.assertEqual(self.wb.request_entry(self.layout, 'a', 'after'), ('to-do', 'custom/requests/to-do/a.md'))
        self.answer('show', code=2, err='error: no request:a')
        self.assertIn('request not found in the index of custom/: a (no request:a); after',
                      self.stops(1, self.wb.request_entry, self.layout, 'a', 'after'))  # fmt: skip
        self.answer('show', code=1, err='refused: broken')
        self.assertIn('cannot be read: broken', self.stops(1, self.wb.request_entry, self.layout, 'a', 'after'))
        self.answer('show', out='{}')
        self.assertIn('gave no entry', self.stops(1, self.wb.request_entry, self.layout, 'a', 'after'))


class TestScan(fake.EntryCase):
    """scan_files: the secret scan of files of the data root, through validate.sh once docker answers."""

    def setUp(self):
        """docker found."""
        super().setUp()
        patcher = mock.patch.object(self.wb.shutil, 'which', return_value='/usr/bin/docker')
        self.which = patcher.start()
        self.addCleanup(patcher.stop)

    def test_docker_must_answer(self):
        """No docker, docker info failing or not starting: not run."""
        self.which.return_value = None
        self.assertEqual(self.wb.scan_files(self.layout, ['a.md']), (2, 'Docker did not respond'))
        self.which.return_value = '/usr/bin/docker'
        self.answer('info', code=1)
        self.assertEqual(self.wb.scan_files(self.layout, ['a.md'])[0], 2)
        self.answer('info', result=OSError('no'))
        self.assertEqual(self.wb.scan_files(self.layout, ['a.md'])[0], 2)

    def test_the_outcomes(self):
        """Clean, a secret (a finding printed), exit 1 with no finding, validate.sh not running; the list removed."""

        def check_listing(argv, **kwargs):
            """The listing holds the files under the data root."""
            with open(argv[-1], encoding='utf-8') as handle:
                self.assertEqual(handle.read(), 'custom/requests/to-do/a.md\n')
            return fake.completed(0)

        self.answer('--only', result=check_listing)
        self.assertEqual(self.wb.scan_files(self.layout, ['requests/to-do/a.md']), (0, ''))
        self.assertEqual(os.listdir(os.path.join(self.root, 'tmp')), [])
        self.answer('--only', code=1, out='\x1b[31mFinding: key\x1b[0m')
        result, _, err = self.call(self.wb.scan_files, self.layout, ['a.md'])
        self.assertEqual(result, (1, ''))
        self.assertIn('Finding: key', err)
        self.answer('--only', code=1, out='broken')
        self.assertEqual(self.call(self.wb.scan_files, self.layout, ['a.md'])[0][0], 2)
        self.answer('--only', result=subprocess.TimeoutExpired('bash', 1))
        self.assertIn('validate.sh did not run', self.wb.scan_files(self.layout, ['a.md'])[1])


class TestPending(fake.EntryCase):
    """pending_request, commit_pending, transition_commit and move_request: the commits of the data root."""

    def setUp(self):
        """The data root a repository; a request file on disk."""
        super().setUp()
        self.git.on('rev-parse', '--show-toplevel', out=self.data + '\n')
        fake.write(os.path.join(self.data, 'requests', 'to-do', 'total.md'), '# total\n')
        self.git.on('hash-object', out='blob1')

    def test_pending_request(self):
        """Committed: '-'; ignored, a secret, a scan not run, a probe refused: stop 1; else the blobs."""
        self.assertEqual(self.wb.pending_request(self.layout, 'total', 'after'), '-')
        self.git.on('status', out='?? requests/to-do/total.md\n')
        self.git.on('check-ignore', code=0)
        self.assertIn('is ignored by git', self.stops(1, self.wb.pending_request, self.layout, 'total', 'after'))
        self.git.on('check-ignore', code=1)
        with mock.patch.object(self.wb, 'scan_files', return_value=(1, '')):
            self.assertIn('holds a secret', self.stops(1, self.wb.pending_request, self.layout, 'total', 'after'))
        with mock.patch.object(self.wb, 'scan_files', return_value=(2, 'Docker did not respond')):
            self.assertIn('did not run (Docker', self.stops(1, self.wb.pending_request, self.layout, 'total', 'a'))
        with mock.patch.object(self.wb, 'scan_files', return_value=(0, '')) as scan:
            self.answer('index_commit_object', code=1, err='other entries')
            self.assertIn('cannot be committed as request:total alone',
                          self.stops(1, self.wb.pending_request, self.layout, 'total', 'a'))  # fmt: skip
            self.assertEqual(scan.call_args.args[1], ['requests/to-do/total.md', 'requests/index.json'])
            self.answer('index_commit_object', code=0)
            self.git.on('cat-file', '-e', code=0)
            self.assertEqual(self.wb.pending_request(self.layout, 'total', 'a'), 'blob1,blob1')
        self.assertIn('request:total --edited', self.ran('index_commit_object')[-1])

    def test_commit_pending(self):
        """Blobs changed after the scan, a refused commit: stop 1; else committed, its sha kept."""
        own = []
        self.assertIn('changed after the secret scan', self.stops(1, self.wb.commit_pending, self.layout, own,
                                                                  'total', 'other', 'line', 'a'))  # fmt: skip
        self.answer('index_commit', code=1)
        self.assertIn('was refused', self.stops(1, self.wb.commit_pending, self.layout, own, 'total', 'blob1,blob1',
                                                'line', 'a'))  # fmt: skip
        os.environ['CLAUDECODE'] = '1'
        self.answer('index_commit', code=0, out='x\nsha1\n')
        self.git.on('rev-parse', '--short', out='sha1')
        _, out, _ = self.call(self.wb.commit_pending, self.layout, own, 'total', 'blob1,blob1', 'line', 'a')
        self.assertEqual(own, ['sha1'])
        self.assertIn('committed in custom/: sha1 chore(requests): add total', out)
        self.assertIn('[#automatic-agent-commit]', self.ran('index_commit')[-1][9])

    def test_transition_commit(self):
        """On the tip of the data branch, the profile's clean mode; None for nothing to move."""
        self.layout.data_branch = 'developer'
        with mock.patch.object(self.wb.transition, 'commit', return_value=None) as commit:
            self.assertIsNone(self.wb.transition_commit(self.layout, [], 't', 'b', lambda move: None))
        self.assertEqual(commit.call_args.kwargs['on'], 'head')
        self.assertEqual(commit.call_args.kwargs['clean'], 'own')
        own = []
        self.git.on('rev-parse', '--short', out='abc')
        with mock.patch.object(self.wb.transition, 'commit', return_value={'sha': 'abc1', 'title': 't'}):
            result, out, _ = self.call(self.wb.transition_commit, self.layout, own, 't', 'b', lambda move: None)
        self.assertEqual((result, own), ('abc1', ['abc1']))
        self.assertIn('committed in custom/: abc t', out)

    def test_move_request(self):
        """The index move inside one transition commit; refused by index.py or the commit: stop 1."""
        self.layout.data_branch = 'developer'

        def commit(*args, **kwargs):
            """Runs the operation as transition.commit would."""
            move = self.wb.transition.Move(args[4])
            args[5](move)
            self.moved = move
            return {'sha': 's', 'title': move.title}

        with mock.patch.object(self.wb.transition, 'commit', side_effect=commit):
            self.call(self.wb.move_request, self.layout, [], 'total', 'to-do', 'doing', 't', 'b', 'after')
        self.assertEqual(self.moved.shape, ['request:total', '--to', 'doing'])
        self.answer('move', code=1, err='refused: not eligible')
        with mock.patch.object(self.wb.transition, 'commit', side_effect=commit):
            err = self.stops(1, self.wb.move_request, self.layout, [], 'total', 'to-do', 'doing', 't', 'b', 'after')
        self.assertIn('index move total doing refused: not eligible', err)
        with mock.patch.object(self.wb.transition, 'commit', side_effect=common.Refused('t: rolled back')):
            err = self.stops(1, self.wb.move_request, self.layout, [], 'total', 'to-do', 'doing', 't', 'b', 'after')
        self.assertIn('the commit of the move of request:total to doing was refused (above); after', err)
        self.git.on('status', out=' M requests/index.json\n')
        self.assertIn('another session', self.stops(1, self.wb.move_request, self.layout, [], 'total', 'to-do',
                                                    'doing', 't', 'b', 'after'))  # fmt: skip

    def test_move_request_by_the_person_s_decision(self):
        """--start-anyway goes to index move; the reasons it accepted are one more line of the body."""
        self.layout.data_branch = 'developer'

        def commit(*args, **kwargs):
            """Runs the operation as transition.commit would."""
            move = self.wb.transition.Move(args[4], kwargs['body'])
            args[5](move)
            self.moved = move
            return {'sha': 's', 'title': move.title}

        self.answer('move', out='moved\naccepted: required b is doing\n')
        with mock.patch.object(self.wb.transition, 'commit', side_effect=commit):
            self.call(self.wb.move_request, self.layout, [], 'total', 'to-do', 'doing', 't', '- in progress', 'after',
                      True)  # fmt: skip
        self.assertEqual(self.moved.body, "- in progress\n- started by the person's decision, out of: required b is "
                                          'doing')  # fmt: skip
        self.assertIn('--start-anyway', self.runs[-1][0])
        self.answer('move', out='moved\n')
        with mock.patch.object(self.wb.transition, 'commit', side_effect=commit):
            self.call(self.wb.move_request, self.layout, [], 'total', 'to-do', 'doing', 't', '', 'after')
        self.assertEqual(self.moved.body, '')
        self.assertNotIn('--start-anyway', self.runs[-1][0])


class TestResolveRequest(fake.EntryCase):
    """resolve_request: the --request of open, every refusal before anything is created."""

    def setUp(self):
        """The data root a repository; the index answers request:total in to-do and eligible."""
        super().setUp()
        self.git.on('rev-parse', '--show-toplevel', out=self.data + '\n')
        self.folder = os.path.join(self.works, '2026-12-10-total')
        self.status('to-do')

    def status(self, status):
        """The index gives request:total this status."""
        path = f'custom/requests/{status}/total.md'
        self.answer('show', out=json.dumps({'item': {'status': status, 'path': path}}))

    def resolve(self, given):
        """resolve_request of given for the work folder."""
        return self.call(self.wb.resolve_request, self.layout, given, self.folder)

    def test_pending_and_doing(self):
        """A request of to-do (its file path too), or one in doing."""
        with mock.patch.object(self.wb, 'pending_request', return_value='-'):
            self.assertEqual(self.resolve('request:total.md')[0], ('pending', 'total', '-'))
            self.assertEqual(self.resolve('./custom/requests/to-do/total.md')[0], ('pending', 'total', '-'))
            self.assertEqual(self.resolve(f'{self.root}/custom/requests/to-do/total.md')[0][0], 'pending')
        self.status('doing')
        self.assertEqual(self.resolve('total')[0], ('doing', 'total', '-'))

    def test_refusals(self):
        """A path elsewhere, no name, another status folder, a doing file, not eligible, merged, archived, linked."""
        self.assertEqual(self.resolve('docs/total.md')[0], 2)
        self.assertEqual(self.resolve('request:../x')[0], 2)
        code, _, err = self.resolve('custom/requests/doing/total.md')
        self.assertEqual(code, 1)
        self.assertIn('is to-do', err)
        fake.write(os.path.join(self.data, 'requests', 'doing', 'total.md'))
        self.assertIn('is in progress', self.resolve('total')[2])
        os.remove(os.path.join(self.data, 'requests', 'doing', 'total.md'))
        self.answer('eligible', code=1, out='blocked: after billing\n')
        self.assertIn('blocked: after billing; nothing was created', self.resolve('total')[2])
        self.answer('eligible', code=1)
        self.assertIn('not eligible', self.resolve('total')[2])
        self.answer('eligible', code=3, out='ask: request:total: required billing is to-do\n')
        self.assertIn("request:total starts only with the person's decision: required billing is to-do; /request asks "
                      'it (open --start-anyway); nothing was created', self.resolve('total')[2])  # fmt: skip
        with mock.patch.object(self.wb, 'pending_request', return_value='-'):
            found = self.call(self.wb.resolve_request, self.layout, 'total', self.folder, True)[0]
        self.assertEqual(found, ('pending', 'total', '-'))
        self.answer('eligible', code=1, out='not eligible: request:total: ready is not true\n')
        code, _, err = self.call(self.wb.resolve_request, self.layout, 'total', self.folder, True)
        self.assertEqual(code, 1)
        self.assertIn('ready is not true', err)
        self.status('qa')
        self.assertIn('was merged', self.resolve('total')[2])
        self.status('dropped')
        self.assertIn('in the archive', self.resolve('total')[2])
        self.status('doing')
        os.makedirs(os.path.join(self.works, '2026-12-10-other'))
        link.record(os.path.join(self.works, '2026-12-10-other'), 'custom/requests/doing/total.md')
        os.chdir(self.root)
        code, _, err = self.resolve('total')
        self.assertEqual(code, 1)
        self.assertIn('is in progress in', err)


class TestOpenHelpers(fake.EntryCase):
    """require_start_source, write_record, reopen, the notes and start_line."""

    def test_require_start_source(self):
        """A version start needs the base on the remote (or locally with no remote)."""
        self.git.on('remote', 'get-url', out='https://example.com/billing-api.git')
        self.git.on('ls-remote', out=f'{fake.SHA_A}\trefs/heads/main\n')
        self.wb.require_start_source(self.layout, 'billing-api', self.source, 'main', 'fix-qa/')
        self.git.on('ls-remote', out='')
        self.assertIn(
            'has no main on its remote',
            self.stops(1, self.wb.require_start_source, self.layout, 'billing-api', self.source, 'main', 'fix-qa/'),
        )
        self.git.on('ls-remote', code=128)
        self.assertIn('could not read the remote', self.stops(1, self.wb.require_start_source, self.layout, 'r',
                                                               self.source, 'main', 'k'))  # fmt: skip
        self.git.on('remote', 'get-url', out='')
        self.git.on('rev-parse', out=fake.SHA_A)
        self.wb.require_start_source(self.layout, 'r', self.source, 'main', 'k')
        self.git.on('rev-parse', code=1)
        self.assertIn('has no main:', self.stops(1, self.wb.require_start_source, self.layout, 'r', self.source,
                                                  'main', 'k'))  # fmt: skip

    def test_write_record(self):
        """The record, the hooks and the driver; the session only when there is one."""
        clone = self.clone()
        with mock.patch.object(self.wb.hooks, 'install') as install, \
                mock.patch.object(self.wb.life, 'configure_index_driver') as driver:  # fmt: skip
            self.wb.write_record(self.layout, clone, self.source, 'project', 'developer', None)
            self.wb.write_record(self.layout, clone, self.source, 'project', 'developer', 's-1')
        store = self.git.config[clone]
        self.assertEqual(store['branch.feat/total.base'], 'developer')
        self.assertEqual(store['branch.feat/total.session'], 's-1')
        self.assertIn('_scan-secrets', store['branch.feat/total.scanner'])
        self.assertEqual(install.call_args.args[1][-1], 'hook')
        self.assertEqual(driver.call_count, 2)

    def reopen(self, clone, branch='feat/total'):
        """reopen of the clone for billing-api: (code or None, stdout, stderr)."""
        with mock.patch.object(self.wb, 'write_record') as write:
            result = self.call(self.wb.reopen, self.layout, clone, self.source, 'billing-api', branch, 'project',
                               '2026-12-10-total', 'billing-api')  # fmt: skip
        self.written = write
        return result

    def test_reopen(self):
        """Its record written anew; another repo's or another branch refused; an old clone's branches tidied."""
        clone = self.clone(base='developer', source=self.source)
        code, out, _ = self.reopen(clone)
        self.assertIsNone(code)
        self.assertIn('(already open)', out)
        self.assertEqual(self.written.call_args.args[4], 'developer')
        self.assertIn('is open already on feat/total, not feat/other', self.reopen(clone, 'feat/other')[2])
        self.git.config[clone]['branch.feat/total.source'] = self.root
        self.assertIn('is not a clone of billing-api', self.reopen(clone)[2])
        with mock.patch.object(self.wb, 'write_record', side_effect=common.Refused('no hooks')):
            self.git.config[clone]['branch.feat/total.source'] = self.source
            self.assertEqual(self.call(self.wb.reopen, self.layout, clone, self.source, 'billing-api', 'feat/total',
                                       'project', 'w', 'n')[0], 1)  # fmt: skip

    def test_reopen_an_old_clone(self):
        """No record: the source by its URL, the branch and base of aiwp.*; other branches deleted, or refused."""
        clone = self.clone(others=['side'])
        self.git.config[clone].update({'aiwp.branch': 'feat/total'})
        self.git.on('remote', 'get-url', out='https://example.com/b.git')
        self.flow.on('base', out='developer')
        self.git.on('rev-list', out='')
        code, out, _ = self.reopen(clone)
        self.assertIsNone(code)
        self.assertEqual(self.git.called('branch', '-q', '-D'), [('branch', '-q', '-D', 'side')])
        self.assertEqual(self.written.call_args.args[4], 'developer')
        self.git.on('rev-list', out=fake.SHA_A)
        self.assertIn('with commits not on the remote', self.reopen(clone)[2])
        self.git.on('rev-list', out='')
        self.flow.on('base', code=1, why='no base')
        self.assertIn('no base', self.reopen(clone)[2])
        self.git.on('remote', 'get-url', out='')
        self.git.on('remote', 'get-url', out='https://example.com/x.git', path=clone)
        self.assertIn('is not a clone of', self.reopen(clone)[2])

    def test_notes(self):
        """note_output; the state of a project; the tags of an own repository."""
        script = self.layout.scripts['project_state']
        self.assertEqual(self.wb.note_output(None, [], self.root, 1), '')
        self.answer(script, out='said')
        self.assertEqual(self.wb.note_output(script, [], self.root, 1), 'said')
        self.answer(script, result=subprocess.TimeoutExpired('bash', 1))
        self.assertEqual(self.wb.note_output(script, [], self.root, 1), '')
        self.assertEqual(self.wb.state_note(self.layout, self.data), [])
        self.assertEqual(self.wb.state_note(self.layout, self.projects), [])
        cases = {
            'none': 'has no AI-WORKSPACE-PROJECT marker',
            'outdated': 'migrations 0002, 0003 pending',
            'current': 'is up to date',
            'newer': 'newer than the workspace',
            'workspace': "the workspace's own repository",
        }
        for state, part in cases.items():
            fields = ['project', '', '', state, '1.0.0', '1.1.0', '0002,0003', '', '', '', '', 'yes']
            self.answer(script, out='\t'.join(fields) + '\n')
            lines = self.wb.state_note(self.layout, self.source)
            self.assertIn('has a way down pending', lines[0])
            self.assertIn(part, lines[1])
        self.answer(script, out='project\t\t\tunknown\n')
        self.assertEqual(self.wb.state_note(self.layout, self.source), [])
        self.answer(script, out='tool\n')
        self.assertEqual(self.wb.state_note(self.layout, self.source), [])
        tools = self.layout.scripts['custom_repos']
        self.answer(tools, out='missing tag: v1.2.0 of scanner\nok: x\n')
        self.assertEqual(self.wb.tag_note(self.layout, self.source), [])
        self.assertEqual(
            self.wb.tag_note(self.layout, os.path.join(self.data, 'pocs', 'scanner')),
            ['attention: v1.2.0 of scanner, a published version with no tag; the work goes on'],
        )

    def test_start_line(self):
        """Pre-adoption (none for the data root), a tag, a versioned branch with no tag, nothing."""
        start = {'from': 'pre-adoption', 'base': 'main', 'start': fake.SHA_A}
        self.assertIsNone(self.wb.start_line(self.layout, 'custom', 'feat/x', start, False))
        self.assertIn('has no developer', self.wb.start_line(self.layout, 'billing-api', 'feat/x', start, False))
        start['from'] = 'tag=v1.0.0'
        self.assertIn('the last version of main, v1.0.0 (aaaaaaa)', self.wb.start_line(self.layout, 'r', 'b', start,
                                                                                        True))  # fmt: skip
        start['from'] = None
        self.assertIn('no version tag yet', self.wb.start_line(self.layout, 'r', 'b', start, True))
        self.assertIsNone(self.wb.start_line(self.layout, 'r', 'b', start, False))


if __name__ == '__main__':
    unittest.main()
```

### `workspace/scripts/tests/test_work_branch_commands.py` (novo, 901 linhas)

```python
"""Unit tests of the commands of scripts/work-branch.py (open, run, status, push, close, merged, index, drop, archive,
hook, _scan-secrets, _stop-check), in-process so the coverage gate measures them.

The libraries the commands hand their work to (life.open, run.run, push.push, transition.commit...) are patched
where a test is about the command's own decisions; git, the git flow and every subprocess are stood in for
(workbranch_fake.EntryCase), so nothing runs git, bash or docker. Names are invented (billing-api, example.com).
"""

import json
import os
import runpy
import subprocess
import sys
import unittest
from unittest import mock

import workbranch_fake as fake
from workbranch import common, hooks, life, link, push, run, transition

WORK = '2026-12-10-total'


def item(status, kind='request', name='total', **extra):
    """The JSON of index.py show for an item."""
    found = {'kind': kind, 'name': name, 'status': status, 'path': f'custom/{kind}s/{status}/{name}.md'}
    found.update(extra)
    return json.dumps({'item': found})


def runs_operation(result=None):
    """A stand-in of transition.commit that runs the operation on a Move, as the real one does; returns its result,
    or None when the operation found nothing to move."""

    def commit(repo, data_root, branch, remote, title, operation, index_py, **options):
        """Runs the operation; the result of the commit."""
        move = transition.Move(title, options.get('body', ''))
        try:
            operation(move)
        except common.Refused as exc:
            raise common.Refused(f'{title} was refused by the operation: rolled back:\n  {exc}') from exc
        commit.moves.append(move)
        if move.nothing:
            return None
        return result or {'sha': fake.SHA_B, 'title': move.title}

    commit.moves = []
    return commit


class Data(fake.EntryCase):
    """A workspace whose data root is the top of its repository, on developer."""

    def setUp(self):
        """The data root a repository; its branch the profile's."""
        super().setUp()
        self.git.on('rev-parse', '--show-toplevel', out=self.data + '\n')
        self.git.on('symbolic-ref', out='developer\n', path=self.data)


class TestOpen(Data):
    """cmd_open: the arguments, the git flow's checks, each repo opened, the request started."""

    def setUp(self):
        """The git flow gives feat a base; billing-api is a repository with a remote."""
        super().setUp()
        self.flow.on('type', out='feat')
        self.flow.on('base', out='developer')
        self.flow.on('kind', out='project')
        self.git.on('rev-parse', '--show-toplevel', out=self.source + '\n', path=self.source)
        self.git.on('remote', 'get-url', out='https://example.com/billing-api.git')
        self.git.on('ls-remote', out='')
        patcher = mock.patch.object(life, 'open', side_effect=self.opened)
        self.open = patcher.start()
        self.addCleanup(patcher.stop)

    def opened(self, src, url, branch, clone, **options):
        """life.open stand-in: records the clone in the fake git."""
        os.makedirs(os.path.join(clone, '.git'))
        self.git.record(clone, branch, base='developer')
        return {'branch': branch, 'base': 'developer', 'start': fake.SHA_A, 'from': 'tag=v1.0.0', 'resumed': False,
                'pushed': True, 'lines': ['pushed: ' + branch]}  # fmt: skip

    def test_usage(self):
        """Options without values, unknown ones, a bad work, no repo."""
        for args, part in (
            (['--branch'], '--branch needs a value'),
            (['--request', ''], '--request needs a file'),
            (['--frob'], 'unknown option'),
            (['total'], '<work> must be'),
            ([], '<work> must be'),
            ([WORK], 'needs at least one <repo>'),
        ):
            code, _, err = self.main('open', *args)
            self.assertEqual(code, 2, args)
            self.assertIn(part, err)

    def test_the_flow_refuses(self):
        """No type or check-create of the branch: 2; no base: 1; a repo's kind refused: 1."""
        self.flow.on('type', code=1, why='not a branch name')
        self.assertEqual(self.main('open', WORK, 'billing-api')[0], 2)
        self.flow.on('type', out='feat')
        self.flow.on('check-create', code=1, why='locked')
        self.assertEqual(self.main('open', WORK, 'billing-api')[0], 2)
        self.flow.on('check-create', code=0)
        self.flow.on('check-create', '--by', 'open', '--kind', code=1, why='a custom branch')
        code, _, err = self.main('open', WORK, 'billing-api')
        self.assertEqual(code, 1)
        self.assertIn('billing-api: a custom branch; nothing was created', err)
        self.flow.on('check-create', '--by', 'open', '--kind', code=0)
        self.flow.on('base', code=1)
        self.assertEqual(self.main('open', WORK, 'billing-api')[0], 1)

    def test_open_a_new_branch(self):
        """life.open with the remote URL, the entry's hook and scanner; the source recorded; the lines said."""
        code, out, _ = self.main('open', WORK, 'billing-api', '--branch', 'feat/total')
        self.assertEqual(code, 0)
        clone = os.path.join(self.works, WORK, 'billing-api')
        args, options = self.open.call_args
        self.assertEqual(args, (self.source, 'https://example.com/billing-api.git', 'feat/total', clone))
        self.assertEqual(options['hook_command'][-1], 'hook')
        self.assertEqual(options['scanner'][-1], '_scan-secrets')
        self.assertTrue(options['local_start'])
        self.assertEqual(self.git.config[clone]['branch.feat/total.source'], self.source)
        self.assertIn('start: feat/total starts from the last version of developer', out)
        self.assertIn(f'path: .work/clones/{WORK}/billing-api', out)

    def test_no_list_of_types_keeps_the_flow_s_answer(self):
        """The product's profile has no list of types (null): any type the flow takes opens."""
        self.assertIsNone(self.layout.types)
        code, out, err = self.main('open', WORK, 'billing-api', '--branch', 'hotfix/total')
        self.assertEqual(code, 0, err)
        self.assertEqual(self.open.call_args.args[2], 'hotfix/total')

    def test_open_with_no_remote_or_on_the_remote(self):
        """No remote: pushed to the source itself; the branch there already: refused without --resume."""
        self.git.on('remote', 'get-url', out='')
        code, out, _ = self.main('open', WORK, 'billing-api')
        self.assertEqual(code, 0)
        self.assertIn('has no remote', out)
        self.assertEqual(self.open.call_args.args[1], self.source)
        self.git.on('ls-remote', out=f'{fake.SHA_A}\trefs/heads/feat/other\n')
        code, _, err = self.main('open', '2026-12-10-other', 'billing-api')
        self.assertEqual(code, 1)
        self.assertIn('already exists on the remote', err)
        self.assertEqual(self.main('open', '2026-12-10-other', 'billing-api', '--resume')[0], 0)
        self.assertTrue(self.open.call_args.kwargs['resume'])
        self.git.on('ls-remote', out='')
        code, out, _ = self.main('open', '2026-12-10-third', 'billing-api', '--resume')
        self.assertIn('is not on the remote of billing-api', out)

    def test_open_refused_by_life(self):
        """A refusal of life.open stops 1 naming the repo."""
        self.open.side_effect = common.Refused('could not fetch origin')
        code, _, err = self.main('open', WORK, 'billing-api')
        self.assertEqual(code, 1)
        self.assertIn('billing-api: could not fetch origin', err)

    def test_reopen_and_the_old_name(self):
        """A clone that exists is reopened; one under the source's base name of the same source is reused."""
        with mock.patch.object(self.wb, 'reopen') as reopen:
            self.clone(WORK, 'billing-api')
            self.assertEqual(self.main('open', WORK, 'billing-api')[0], 0)
            reopen.assert_called_once()
            nested = os.path.join(self.projects, 'acme', 'billing-api')
            os.makedirs(nested)
            self.git.on('rev-parse', '--show-toplevel', out=nested + '\n', path=nested)
            self.clone(WORK, 'billing-api', source=nested)
            self.assertEqual(self.main('open', WORK, 'acme/billing-api')[0], 0)
            self.assertEqual(reopen.call_args.args[1], os.path.join(self.works, WORK, 'billing-api'))

    def test_a_versioned_branch_and_one_repo(self):
        """fix-qa/: the base checked on every remote first; a profile with one repository needs no <repo>."""
        self.flow.on('type', out='fix-qa')
        self.flow.on('base', out='qa')
        self.layout.single = 'billing-api'
        with mock.patch.object(self.wb, 'Layout', return_value=self.layout), \
                mock.patch.object(self.wb, 'require_start_source') as start:  # fmt: skip
            code, _, _ = self.main('open', WORK, '--branch', 'fix-qa/total')
        self.assertEqual(code, 0)
        self.assertEqual(start.call_args.args[1:], ('billing-api', self.source, 'qa', 'fix-qa/'))
        self.assertFalse(self.open.call_args.kwargs['local_start'])

    def test_open_with_a_request(self):
        """In to-do: committed if pending, moved to doing, the data root pushed, the work recording it; in doing:
        pushed and recorded."""
        with mock.patch.object(self.wb, 'resolve_request', return_value=('pending', 'total', 'blobs')), \
                mock.patch.object(self.wb, 'commit_pending') as pending, \
                mock.patch.object(self.wb, 'move_request') as move, \
                mock.patch.object(self.wb, 'push_data') as pushed:  # fmt: skip
            code, out, _ = self.main('open', WORK, 'billing-api', '--request', 'total')
        self.assertEqual(code, 0)
        pending.assert_called_once()
        self.assertEqual(move.call_args.args[3:6], ('to-do', 'doing', 'chore(requests): start total'))
        pushed.assert_called_once()
        self.assertEqual(link.recorded(os.path.join(self.works, WORK)), 'custom/requests/doing/total.md')
        self.assertIn('request: custom/requests/doing/total.md', out)
        with mock.patch.object(self.wb, 'resolve_request', return_value=('doing', 'total', '-')), \
                mock.patch.object(self.wb, 'push_data') as pushed, \
                mock.patch.object(self.wb, 'reopen'):  # fmt: skip
            self.assertEqual(self.main('open', WORK, 'billing-api', '--request', 'total')[0], 0)
        pushed.assert_called_once_with(self.layout if False else mock.ANY)
        with mock.patch.object(self.wb, 'resolve_request', return_value=('pending', 'total', '-')), \
                mock.patch.object(self.wb, 'commit_pending') as pending, \
                mock.patch.object(self.wb, 'move_request'), mock.patch.object(self.wb, 'push_data'), \
                mock.patch.object(self.wb, 'reopen'):  # fmt: skip
            self.main('open', WORK, 'billing-api', '--request', 'total')
        pending.assert_not_called()


class TestRunAndPush(fake.EntryCase):
    """cmd_run and cmd_push."""

    def setUp(self):
        """One clone."""
        super().setUp()
        self.path = self.clone(base='developer')

    def test_run_usage(self):
        """A target and -- <command> are needed; --level and --class take a value."""
        for args in ([], ['x'], [f'{WORK}/billing-api', '--'], [f'{WORK}/billing-api', '--level'],
                     [f'{WORK}/billing-api', 'ls']):  # fmt: skip
            self.assertEqual(self.main('run', *args)[0], 2, args)

    def test_run(self):
        """run.run with the paths of the profile; Asked and Denied: exit 1 with the message."""
        with mock.patch.object(run, 'run', return_value=4) as ran:
            code = self.main('run', f'{WORK}/billing-api', '--level', '1', '--class', 'unit', '--', 'npm', 'test')[0]
        self.assertEqual(code, 4)
        self.assertEqual(ran.call_args.args[:2], (self.path, ['npm', 'test']))
        self.assertEqual((ran.call_args.kwargs['level'], ran.call_args.kwargs['klass']), ('1', 'unit'))
        with mock.patch.object(run, 'run', side_effect=run.Asked('refused: a push', ['git', 'push'])):
            code, _, err = self.main('run', f'{WORK}/billing-api', '--', 'git', 'push')
        self.assertEqual((code, err.strip()), (1, 'refused: a push'))
        with mock.patch.object(run, 'run', side_effect=run.Denied('denied: elsewhere')):
            self.assertEqual(self.main('run', f'{WORK}/billing-api', '--', 'ls')[0], 1)

    def test_push(self):
        """Pushed with its short sha; refused: exit 1; usage: exit 2."""
        self.git.on('rev-parse', '--short', out='abc1234')
        with mock.patch.object(push, 'push', return_value=fake.SHA_B):
            code, out, _ = self.main('push', f'{WORK}/billing-api')
        self.assertEqual((code, out.strip()), (0, 'aiwp: pushed feat/total abc1234'))
        with mock.patch.object(push, 'push', side_effect=common.Refused('refused: a force push')):
            code, _, err = self.main('push', f'{WORK}/billing-api')
        self.assertEqual(code, 1)
        self.assertIn('aiwp: refused: a force push', err)
        self.assertEqual(self.main('push')[0], 2)

    def test_a_target_whose_work_is_no_work_name(self):
        """A relative target whose <work> is no work name is a usage error, nothing run; one that is, missing: 1."""
        with mock.patch.object(run, 'run') as ran:
            code, _, err = self.main('run', 'nope', '--', 'ls')
        self.assertEqual(code, 2)
        self.assertIn('<work> must be <yyyy-mm-dd>-<kebab-slug>: nope', err)
        ran.assert_not_called()
        self.assertEqual(self.main('push', 'bad/billing-api')[0], 2)
        self.assertEqual(self.main('push', '2026-01-01-missing')[0], 1)
        self.git.on('rev-parse', '--short', out='abc1234')
        with mock.patch.object(push, 'push', return_value=fake.SHA_B):
            self.assertEqual(self.main('push', f'.work/clones/{WORK}/billing-api')[0], 0)
            self.assertEqual(self.main('push', self.path)[0], 0)


class TestStatus(fake.EntryCase):
    """cmd_status with the Docker copies and the playgrounds."""

    def setUp(self):
        """Two works: one recording a request, one plain; docker found."""
        super().setUp()
        self.path = self.clone(base='developer', session='s-1')
        self.bare = self.clone('2026-12-10-bare', 'billing-api')
        self.git.on('for-each-ref', code=128, path=self.bare)
        link.record(os.path.dirname(self.path), 'custom/requests/doing/total.md')
        patcher = mock.patch.object(self.wb, 'docker_found', return_value=True)
        self.docker = patcher.start()
        self.addCleanup(patcher.stop)
        patcher = mock.patch.object(life, 'status', return_value={'branch': 'feat/total', 'base': 'developer',
                                    'ahead': 2, 'not_pushed': 1, 'uncommitted': 0, 'in_base': False,
                                    'fetched': True})  # fmt: skip
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_everything(self):
        """Requests, clones, copies, playgrounds of the work and of final/, the stale requests."""
        fake.write(os.path.join(os.path.dirname(self.path), 'agent-billing-api.compose.yaml'),
                   'services: {}\nname: "agent_total_billing-api"\n')  # fmt: skip
        self.answer(self.layout.scripts['agent_copy'], out='agent_total_billing-api\trunning\t8080\n\n')
        playground = os.path.join(self.root, '.work', 'playgrounds', WORK, 'billing-api')
        fake.write(os.path.join(playground, 'playground.json'), '{}')
        fake.write(os.path.join(self.root, '.work', 'playgrounds', 'final', 'billing-api', 'playground.json'), '{}')
        fake.write(os.path.join(self.root, '.work', 'playgrounds', 'final', 'loose'), '')
        self.answer(self.layout.scripts['playground'], out='playground: up\n')
        fake.write(os.path.join(self.data, 'requests', 'doing', 'stale.md'))
        code, out, _ = self.main('status')
        self.assertEqual(code, 0)
        self.assertIn(f'.work/clones/{WORK}  request=custom/requests/doing/total.md (missing)', out)
        self.assertIn('branch=feat/total base=developer ahead=2 not-pushed=1 uncommitted=0 owner=s-1', out)
        self.assertIn('branch=? base=?', out)
        self.assertIn('  copy: agent_total_billing-api running ports=8080', out)
        self.assertTrue(any('--group' in argv for argv in self.ran(self.layout.scripts['agent_copy'])))
        self.assertIn('  playground: up', out)
        self.assertIn('\nplayground: up', out)
        self.assertIn('stale: custom/requests/doing/stale.md', out)

    def test_one_work_and_docker_down(self):
        """status <work>: only that work; Docker down said once; a copy list that fails; no clone."""
        self.docker.return_value = False
        code, out, _ = self.main('status', WORK)
        self.assertEqual(out.count('Docker: not reachable'), 1)
        self.docker.return_value = True
        self.answer(self.layout.scripts['agent_copy'], code=1)
        self.answer(self.layout.scripts['playground'], code=1)
        fake.write(os.path.join(self.root, '.work', 'playgrounds', WORK, 'billing-api', 'playground.json'), '{}')
        code, out, _ = self.main('status', WORK)
        self.assertIn('copy: the groups could not be listed', out)
        self.assertIn('its state cannot be read', out)
        self.assertIn('no clone under .work/clones/2026-12-10-none', self.main('status', '2026-12-10-none')[1])
        self.assertEqual(self.main('status', 'a', 'b')[0], 2)
        self.assertEqual(self.main('status', 'bad')[0], 2)

    def test_no_docker_scripts(self):
        """A profile with no agent_copy or playgrounds: none of those lines."""
        self.layout.scripts['agent_copy'] = None
        self.layout.playgrounds = None
        with mock.patch.object(self.wb, 'Layout', return_value=self.layout):
            code, out, _ = self.main('status')
        self.assertNotIn('copy:', out)
        self.assertEqual(self.wb.copies_status(self.layout, self.path, {}), [])
        self.assertEqual(self.wb.override_group(os.path.join(self.root, 'none.yaml')), None)
        fake.write(os.path.join(self.root, 'plain.yaml'), 'name: other\n')
        self.assertIsNone(self.wb.override_group(os.path.join(self.root, 'plain.yaml')))

    def test_script_run(self):
        """Captured, or its output passed through."""
        self.answer(self.layout.scripts['playground'], out='said')
        self.assertEqual(self.wb.script_run(self.layout, 'playground', ['status']), (0, 'said'))
        self.assertEqual(self.wb.script_run(self.layout, 'playground', ['status'], capture=False), (0, ''))


class TestDestroy(fake.EntryCase):
    """destroy_copies and destroy_playgrounds."""

    def test_copies(self):
        """agent-copy.py destroy of the groups and --under each clone; Docker down; nothing to do."""
        clone = self.clone()
        fake.write(os.path.join(os.path.dirname(clone), 'agent-billing-api.compose.yaml'), 'name: "agent_t"\n')
        with mock.patch.object(self.wb, 'docker_found', return_value=True):
            self.assertTrue(self.call(self.wb.destroy_copies, self.layout, [clone])[0])
        self.assertEqual(self.ran('destroy')[0][-4:], ['destroy', 'agent_t', '--under', clone])
        with mock.patch.object(self.wb, 'docker_found', return_value=False):
            result, out, _ = self.call(self.wb.destroy_copies, self.layout, [clone])
        self.assertFalse(result)
        self.assertIn('no copy destroyed', out)
        self.assertTrue(self.wb.destroy_copies(self.layout, []))
        with mock.patch.object(self.wb.shutil, 'which', return_value=None):
            self.assertFalse(self.wb.docker_found())
        self.layout.scripts['agent_copy'] = None
        self.assertTrue(self.wb.destroy_copies(self.layout, [clone]))

    def test_playgrounds(self):
        """Each playground stopped and deleted, the folder after; one failing: False."""
        base = os.path.join(self.root, '.work', 'playgrounds', WORK)
        self.assertTrue(self.wb.destroy_playgrounds(self.layout, WORK))
        os.makedirs(os.path.join(base, 'billing-api'))
        fake.write(os.path.join(base, 'loose'))
        self.answer(self.layout.scripts['playground'], code=1)
        self.assertFalse(self.wb.destroy_playgrounds(self.layout, WORK))
        self.assertEqual(self.ran(self.layout.scripts['playground'])[0][-1], '--delete')
        self.layout.playgrounds = None
        self.assertTrue(self.wb.destroy_playgrounds(self.layout, WORK))


class TestClose(Data):
    """cmd_close: what would be lost, the copies and playgrounds, the request put back or started over."""

    def setUp(self):
        """One clone of billing-api in WORK, recording request total in doing (committed, in the index)."""
        super().setUp()
        self.path = self.clone(base='developer', source=self.source)
        self.folder = os.path.dirname(self.path)
        fake.write(os.path.join(self.folder, '.gate-billing-api'), 'x')
        self.request = fake.write(os.path.join(self.data, 'requests', 'doing', 'total.md'), '# total\n')
        link.record(self.folder, 'custom/requests/doing/total.md')
        self.answer('show', out=item('doing'))
        for name, value in (('close', {'lose': [], 'delete': []}), ('start_over', 'deleted on the remote: x')):
            patcher = mock.patch.object(life, name, return_value=value)
            setattr(self, name, patcher.start())
            self.addCleanup(patcher.stop)
        patcher = mock.patch.object(self.wb, 'push_data')
        self.pushed = patcher.start()
        self.addCleanup(patcher.stop)

    def test_usage(self):
        """Unknown words, a bad work, --start-over without --discard."""
        for args in ([], ['x'], [WORK, '--frob'], [WORK, 'other'], [WORK, '--start-over']):
            self.assertEqual(self.main('close', *args)[0], 2, args)
        self.assertEqual(self.main('close', '2026-12-10-none')[0], 1)

    def test_close_merged(self):
        """Nothing lost: the folder goes; the request still in doing is said."""
        code, out, _ = self.main('close', WORK)
        self.assertEqual(code, 0)
        self.assertFalse(os.path.exists(self.folder))
        self.assertIn(f'closed: .work/clones/{WORK}', out)
        self.assertIn('is still in doing/', out)
        self.assertEqual(self.close.call_args.kwargs['base_in'], (self.source, 'projects/billing-api'))

    def test_refused_when_something_would_be_lost(self):
        """Commits off the remote or a folder that is no clone: refused, the folder kept."""
        self.close.return_value = {'lose': ['commits not on the remote'], 'delete': []}
        os.makedirs(os.path.join(self.folder, 'notes'))
        code, _, err = self.main('close', WORK)
        self.assertEqual(code, 1)
        self.assertIn('billing-api: commits not on the remote', err)
        self.assertIn('notes: not a clone made by open', err)
        self.assertTrue(os.path.isdir(self.folder))

    def test_discard_puts_the_request_back(self):
        """--discard: deleted anyway, the request moved back to to-do in one transition commit."""
        self.close.return_value = {'lose': ['commits not on the remote'], 'delete': []}
        with mock.patch.object(self.wb, 'move_request') as move:
            code, out, _ = self.main('close', WORK, '--discard')
        self.assertEqual(code, 0)
        self.assertEqual(move.call_args.args[3:6], ('doing', 'to-do', 'chore(requests): put back total'))
        self.assertIn('pending again', out)
        self.pushed.assert_called_once()

    def test_discard_refusals(self):
        """A to-do file of the same name, the index not in doing: nothing deleted."""
        fake.write(os.path.join(self.data, 'requests', 'to-do', 'total.md'))
        code, _, err = self.main('close', WORK, '--discard')
        self.assertEqual(code, 1)
        self.assertIn('cannot go back there', err)
        os.remove(os.path.join(self.data, 'requests', 'to-do', 'total.md'))
        self.answer('show', out=item('dev'))
        self.assertIn('is dev in the index', self.main('close', WORK, '--discard')[2])
        self.assertTrue(os.path.isdir(self.folder))

    def test_discard_of_a_request_gone(self):
        """The request no longer in doing: an attention line, no move; an old clone's source by aiwp.source."""
        os.remove(self.request)
        del self.git.config[self.path]['branch.feat/total.source']
        self.git.config[self.path]['aiwp.source'] = self.source
        with mock.patch.object(self.wb, 'move_request') as move:
            code, out, _ = self.main('close', WORK, '--discard')
        self.assertEqual(code, 0)
        self.assertIn('is not in doing/', out)
        move.assert_not_called()

    def test_start_over(self):
        """Each remote work branch deleted with its lease; the request marked Stopped, committed, kept in doing."""
        fake.write(self.request, '# total\n\n## Stopped\n\nwhy\n')
        self.answer('date', out='2026-12-10\n')
        self.git.on('rev-parse', 'HEAD', out=fake.SHA_C)
        self.git.on('rev-parse', '--short', out='ccc')
        os.environ['CLAUDECODE'] = '1'
        code, out, err = self.main('close', WORK, '--discard', '--start-over')
        self.assertEqual(code, 0, err)
        self.start_over.assert_called_once()
        with open(self.request, encoding='utf-8') as handle:
            self.assertTrue(handle.read().endswith('Discarded on 2026-12-10: started over.\n'))
        message = self.git.called('commit')[-1][3]
        self.assertTrue(message.startswith('chore(requests): start over total'))
        self.assertTrue(message.endswith(transition.MARKER))
        self.assertIn('stays in doing/', out)
        self.git.called('commit').clear()
        os.makedirs(os.path.join(self.path, '.git'))
        code, out, _ = self.main('close', WORK, '--discard', '--start-over')
        self.assertEqual(code, 0)

    def test_start_over_refusals(self):
        """A remote branch that stays keeps the folder; a commit that fails stops 1."""
        self.start_over.side_effect = common.Refused('no sha pushed')
        code, _, err = self.main('close', WORK, '--discard', '--start-over')
        self.assertEqual(code, 1)
        self.assertIn('a remote work branch of', err)
        self.assertTrue(os.path.isdir(self.folder))
        self.start_over.side_effect = None
        fake.write(self.request, '## Stopped\n')
        self.git.on('commit', code=1)
        self.assertIn('commit it by path', self.main('close', WORK, '--discard', '--start-over')[2])

    def test_copies_playgrounds_and_a_folder_that_stays(self):
        """A copy or playground not destroyed is an attention line; a folder not deleted in full stops 1."""
        with mock.patch.object(self.wb, 'destroy_copies', return_value=False), \
                mock.patch.object(self.wb, 'destroy_playgrounds', return_value=False), \
                mock.patch.object(life, 'remove_folder', return_value=False):  # fmt: skip
            code, out, err = self.main('close', WORK)
        self.assertEqual(code, 1)
        self.assertIn('a copy group of', out)
        self.assertIn('a playground of', out)
        self.assertIn('could not be deleted in full', err)

    def test_close_a_work_with_no_request(self):
        """No request recorded: closed, nothing else."""
        os.remove(os.path.join(self.folder, '.request'))
        code, out, _ = self.main('close', WORK)
        self.assertEqual(code, 0)
        self.assertNotIn('request', out)


class TestMerged(Data):
    """cmd_merged: the request to dev with the repo and the sha phase 1 judged."""

    def setUp(self):
        """A clone whose gate record holds a sha in developer; request total in doing."""
        super().setUp()
        self.path = self.clone(base='developer', source=self.source)
        self.folder = os.path.dirname(self.path)
        self.gate = fake.write(os.path.join(self.folder, '.gate-billing-api'), f'{fake.SHA_A} phase 1\n')
        fake.write(os.path.join(self.data, 'requests', 'doing', 'total.md'), '# total\n')
        link.record(self.folder, 'custom/requests/doing/total.md')
        self.flow.on('type', out='feat')
        self.answer('show', out=item('doing', repos=[{'name': 'other', 'sha': fake.SHA_C}, 'junk']))
        self.git.on('rev-parse', '--short', out='abc')
        self.commit = runs_operation()
        patcher = mock.patch.object(transition, 'commit', side_effect=self.commit)
        patcher.start()
        self.addCleanup(patcher.stop)
        patcher = mock.patch.object(self.wb, 'push_data')
        self.pushed = patcher.start()
        self.addCleanup(patcher.stop)

    def merged(self, *args):
        """main merged <work>/billing-api args."""
        return self.main('merged', f'{WORK}/billing-api', *args)

    def test_usage(self):
        """No target, two targets, --request without a name, a bad name, no request recorded."""
        self.assertEqual(self.main('merged')[0], 2)
        self.assertEqual(self.main('merged', 'a', 'b')[0], 2)
        self.assertEqual(self.merged('--request')[0], 2)
        self.assertEqual(self.merged('--request', '../x')[0], 2)
        os.remove(os.path.join(self.folder, '.request'))
        self.assertIn('records no request', self.merged()[2])

    def test_merged_into_dev(self):
        """index move dev and set repos= (the other repos kept, sorted), committed with the Execution block."""
        self.git.on('status', '--porcelain', '--untracked-files=all', answer=[(0, '', ''), (0, ' M x', '')])
        code, out, _ = self.merged()
        self.assertEqual(code, 0)
        move = self.commit.moves[-1]
        self.assertEqual(move.shape, ['request:total', '--to', 'dev', '--set', 'repos', '--edited'])
        repos = [argv for argv in self.ran('set')][-1][-1]
        self.assertEqual(json.loads(repos[len('repos='):]), [{'name': 'billing-api', 'sha': fake.SHA_A},
                                                             {'name': 'other', 'sha': fake.SHA_C}])  # fmt: skip
        self.assertIn('request: custom/requests/dev/total.md (dev; billing-api at aaaaaaaaaaaa)', out)
        self.pushed.assert_called_once()

    def test_already(self):
        """Nothing changed by the operation: already, exit 0."""
        self.answer('show', out=item('dev'))
        os.makedirs(os.path.join(self.data, 'requests', 'dev'))
        os.rename(os.path.join(self.data, 'requests', 'doing', 'total.md'),
                  os.path.join(self.data, 'requests', 'dev', 'total.md'))  # fmt: skip
        code, out, _ = self.merged('--request', 'request:total.md')
        self.assertEqual(code, 0)
        self.assertIn('already: request:total is in dev', out)

    def test_refusals_of_the_clone(self):
        """No record, no base, a fix branch, no gate record, no sha, a sha not in the base yet."""
        self.git.config[self.path]['branch.feat/total.base'] = ''
        self.assertIn('records no base', self.merged()[2])
        self.git.config[self.path]['branch.feat/total.base'] = 'developer'
        self.flow.on('type', out='fix-qa')
        self.assertIn('/bugfix records its request', self.merged()[2])
        self.flow.on('type', out='feat')
        fake.write(self.gate, 'nothing\n')
        self.assertIn('records no sha', self.merged()[2])
        os.rename(self.gate, self.gate + '.merged')
        self.assertIn('records no sha', self.merged()[2])
        os.remove(self.gate + '.merged')
        self.assertIn('phase 1 of the gate has not passed', self.merged()[2])
        fake.write(self.gate, fake.SHA_A + '\n')
        self.git.on('merge-base', code=1)
        self.assertIn('does not hold', self.merged()[2])
        del self.git.config[self.path]['branch.feat/total.source']
        self.assertIn('not a clone made by open', self.merged()[2])

    def test_refusals_of_the_request(self):
        """In qa, its file gone, its JSON unreadable, a secret in the edit, a scan not run, a refused commit."""
        self.answer('show', out=item('qa'))
        self.assertIn('merged records a request in to-do, doing or dev', self.merged()[2])
        self.answer('show', out=item('to-do'))
        self.git.on('cat-file', '-e', code=0)
        self.assertIn('not found', self.merged()[2])
        self.answer('show', out=item('doing'))
        self.git.on('ls-files', code=1)
        self.assertIn('is not committed', self.merged()[2])
        self.git.on('ls-files', code=0)
        self.git.on('status', '--porcelain', '--', 'requests/doing/total.md', out=' M requests/doing/total.md')
        with mock.patch.object(self.wb, 'scan_files', return_value=(1, '')):
            self.assertIn('holds a secret', self.merged()[2])
        with mock.patch.object(self.wb, 'scan_files', return_value=(2, 'Docker did not respond')):
            self.assertIn('did not run', self.merged()[2])
        with mock.patch.object(self.wb, 'scan_files', return_value=(0, '')):
            self.assertEqual(self.merged()[0], 0)
        self.assertIn('the Execution block', self.commit.moves[-1].body)
        self.git.on('status', '--porcelain', '--', 'requests/doing/total.md', out='')
        self.answer('move', code=1, err='refused: locked')
        self.assertIn('into dev was refused', self.merged()[2])
        self.answer('move', code=0)
        self.answer('set', code=1, err='refused: bad')
        self.assertIn('index set total repos= refused: bad', self.merged()[2])
        with mock.patch.object(self.wb, 'request_entry', return_value=('doing', 'p')):
            self.answer('show', out='nope')
            self.assertIn('could not be read', self.merged()[2])

    def test_a_request_of_to_do_written_by_hand(self):
        """Not in HEAD: scanned and committed first."""
        self.answer('show', out=item('to-do'))
        fake.write(os.path.join(self.data, 'requests', 'to-do', 'total.md'))
        self.git.on('cat-file', '-e', code=1)
        with mock.patch.object(self.wb, 'pending_request', return_value='b1') as pending, \
                mock.patch.object(self.wb, 'commit_pending') as commit:  # fmt: skip
            self.assertEqual(self.merged('--request', 'total')[0], 0)
        pending.assert_called_once()
        commit.assert_called_once()
        with mock.patch.object(self.wb, 'pending_request', return_value='-'), \
                mock.patch.object(self.wb, 'commit_pending') as commit:  # fmt: skip
            self.merged('--request', 'total')
        commit.assert_not_called()


class TestIndex(Data):
    """cmd_index: status with the works and the language, the step record, the rest passed through."""

    def test_status(self):
        """--works from session-rename.py (or as built), --language from the settings."""
        clone = self.clone()
        link.record(os.path.dirname(clone), 'custom/requests/doing/total.md')
        fake.write(os.path.join(self.root, '.claude', 'settings.local.json'), '{"language": " pt-BR "}')
        self.answer(self.layout.scripts['session_rename'], out='[{"work": "renamed"}]')
        self.assertEqual(self.main('index', 'status')[0], 0)
        argv = self.ran('--works')[-1]
        self.assertEqual(argv[argv.index('--works') + 1], '[{"work": "renamed"}]')
        self.assertEqual(argv[-2:], ['--language', 'pt-BR'])
        self.answer(self.layout.scripts['session_rename'], code=1)
        self.main('index', 'status', '--language=en')
        argv = self.ran('--works')[-1]
        self.assertIn('"request": "custom/requests/doing/total.md"', argv[argv.index('--works') + 1])
        self.assertEqual(argv.count('--language=en'), 1)
        self.assertNotIn('--language', argv)

    def test_settings_language(self):
        """None, unreadable, not an object, not a string: ''."""
        self.assertEqual(self.wb.settings_language(self.layout), '')
        for text in ('{', '[1]', '{"language": 3}'):
            fake.write(self.layout.settings, text)
            self.assertEqual(self.wb.settings_language(self.layout), '')

    def test_passed_through(self):
        """Any other command: index.py with its exit code."""
        self.answer('list', code=3)
        self.assertEqual(self.main('index', 'list')[0], 3)
        self.assertEqual(self.ran('list')[-1][-3:], ['--root', self.data, 'list'])

    def test_step_record(self):
        """Committed at once from HEAD and pushed; already (3); a usage error of index.py (2); a failure (1)."""
        self.git.on('rev-parse', '-q', out=fake.SHA_A)
        self.answer('index_head_set', out='step 1: done\ncommit: sha9\n')
        with mock.patch.object(self.wb, 'push_data') as pushed:
            code, out, err = self.main('index', 'set', 'request:total', '--step', '1', 'status=done')
        self.assertEqual(code, 0, err)
        self.assertIn('step 1: done', out)
        pushed.assert_called_once_with(mock.ANY, ['sha9'])
        self.assertIn('- status=done', self.ran('index_head_set')[-1][9])
        self.answer('index_head_set', code=3)
        self.assertEqual(self.main('index', 'set', 'total', '--step=1', 'status=done')[0], 0)
        self.answer('index_head_set', code=2)
        self.assertEqual(self.main('index', 'set', 'total', '--step', '1', 'x=y')[0], 2)
        self.answer('index_head_set', code=1)
        os.environ['CLAUDECODE'] = '1'
        self.assertEqual(self.main('index', 'set', 'total', '--step', '1', 'x=y', '--force')[0], 1)
        self.assertEqual(self.main('index', 'set', 'total', '--step')[0], 2)
        self.git.on('rev-parse', '-q', code=1)
        self.answer('set', code=5)
        self.assertEqual(self.main('index', 'set', 'total', '--step', '1', 'x=y')[0], 5)


class TestDrop(Data):
    """cmd_drop: a request of to-do or a plan in planning to the archive's dropped/, two commits."""

    def setUp(self):
        """request total in to-do."""
        super().setUp()
        self.answer('show', out=item('to-do'))
        self.answer('drop', out='dropped: request:total\n')
        self.answer('set', out='set: reason\n')
        self.commit = runs_operation()
        patcher = mock.patch.object(transition, 'commit', side_effect=self.commit)
        patcher.start()
        self.addCleanup(patcher.stop)
        patcher = mock.patch.object(self.wb, 'push_data')
        self.pushed = patcher.start()
        self.addCleanup(patcher.stop)

    def test_usage(self):
        """No name, two names, --reason or --by without a value, index.py's usage error."""
        for args in ([], ['a', 'b'], ['a', '--reason'], ['a', '--by'], ['--x']):
            self.assertEqual(self.main('drop', *args)[0], 2, args)
        self.answer('show', code=2, err='error: bad spec')
        self.assertEqual(self.main('drop', 'request:total')[0], 2)

    def test_drop(self):
        """Dropped and its details recorded, with the README of the archive once."""
        code, out, _ = self.main('drop', 'request:total', '--reason', 'no longer needed', '--by', 'other')
        self.assertEqual(code, 0, out)
        first, second = self.commit.moves
        self.assertEqual(first.shape, ['request:total', '--to', 'dropped'])
        self.assertEqual(second.shape, ['request:total', '--to', 'dropped', '--set', 'reason,by', '--readme'])
        self.assertIn('- reason: no longer needed', second.body)
        self.assertTrue(os.path.isfile(os.path.join(self.data, 'archive', 'README.md')))
        self.assertIn('dropped: request:total', out)
        self.assertIsNone(self.wb.archive_readme(self.layout))
        self.answer('drop', out='already: request:total\n')
        self.answer('set', out='')
        self.answer('show', out=item('dropped', kind='plan'))
        self.assertEqual(self.main('drop', 'plan:total')[0], 0)
        self.assertTrue(self.commit.moves[2].nothing)

    def test_refusals(self):
        """In progress in a work, in doing, merged, a promoted plan, an unreadable index, a refused drop."""
        os.makedirs(os.path.join(self.works, WORK))
        link.record(os.path.join(self.works, WORK), 'custom/requests/doing/total.md')
        self.assertIn('is in progress in', self.main('drop', 'total')[2])
        os.remove(os.path.join(self.works, WORK, '.request'))
        for status, part in (('doing', 'only a request in to-do drops'), ('main', 'already entered main')):
            self.answer('show', out=item(status))
            self.assertIn(part, self.main('drop', 'total')[2])
        self.answer('show', out=item('promoted', kind='plan'))
        self.assertIn('is promoted', self.main('drop', 'plan:total')[2])
        self.answer('show', out='{}')
        self.assertIn('could not be read', self.main('drop', 'total')[2])
        self.answer('show', out=item('to-do'))
        self.answer('drop', code=4, err='refused: no')
        self.assertEqual(self.main('drop', 'total')[0], 4)
        self.answer('drop', out='ok')
        self.answer('set', code=1, err='bad')
        self.assertEqual(self.main('drop', 'total', '--by', 'x')[0], 1)
        with mock.patch.object(transition, 'commit', side_effect=common.Refused('rolled back')):
            self.assertEqual(self.main('drop', 'total')[0], 1)


class TestArchive(Data):
    """cmd_archive: what index.py archive moved, in one commit."""

    def setUp(self):
        """transition.commit runs the operation."""
        super().setUp()
        self.commit = runs_operation()
        patcher = mock.patch.object(transition, 'commit', side_effect=self.commit)
        patcher.start()
        self.addCleanup(patcher.stop)
        patcher = mock.patch.object(self.wb, 'push_data')
        self.pushed = patcher.start()
        self.addCleanup(patcher.stop)

    def test_archive(self):
        """The title counts the requests and plans; the README added once."""
        self.answer('archive', out='archived: request:a archive/requests/a.md\narchived: plan:b archive/plans/b.md\n'
                    'note\n')  # fmt: skip
        code, out, _ = self.main('archive', '--days', '3')
        self.assertEqual(code, 0)
        move = self.commit.moves[-1]
        self.assertEqual(move.title, 'chore(archive): archive 1 requests and 1 plans')
        self.assertEqual(move.shape, ['request:a', 'plan:b', '--to', 'archived', '--readme'])
        self.assertIn('- the README of the archive', move.body)
        self.main('archive')
        self.assertEqual(self.commit.moves[-1].shape[-1], 'archived')

    def test_nothing_or_refused(self):
        """Nothing to archive: nothing committed; index.py refusing: its code."""
        self.answer('archive', out='nothing to archive\n')
        code, out, _ = self.main('archive')
        self.assertEqual(code, 0)
        self.assertIn('nothing committed', out)
        self.answer('archive', code=2, err='bad days')
        self.assertEqual(self.main('archive', '--days', 'x')[0], 2)


class TestHook(fake.EntryCase):
    """cmd_hook: what a clone's hooks exec."""

    def setUp(self):
        """One clone; the locks of a session decided by the git flow."""
        super().setUp()
        self.path = self.clone(base='developer')
        self.flow.on('session', code=1)

    def test_usage(self):
        """A hook of the list and a path."""
        self.assertEqual(self.main('hook', 'pre-commit')[0], 2)
        self.assertEqual(self.main('hook', 'post-checkout', self.path)[0], 2)

    def test_each_hook(self):
        """pre-commit and pre-push with the locks; post-* with the push said on stdout or stderr."""
        with mock.patch.object(hooks, 'pre_commit') as pre:
            self.assertEqual(self.main('hook', 'pre-commit', self.path)[0], 0)
        self.assertEqual(pre.call_args.args[2], False)
        self.assertEqual(os.getcwd(), self.root)
        with mock.patch.object(hooks, 'pre_push') as pre:
            self.main('hook', 'pre-push', self.path, 'upstream', 'url', stdin='a b c d\n')
            self.main('hook', 'pre-push', self.path)
        self.assertEqual(pre.call_args_list[0].args[1:3], ('upstream', ['a b c d']))
        self.assertEqual(pre.call_args_list[1].args[1], 'origin')
        with mock.patch.object(hooks, 'post', return_value='pushed feat/total abc') as post:
            code, out, _ = self.main('hook', 'post-rewrite', self.path, 'rebase')
        self.assertEqual(post.call_args.args[3], 'rebase')
        self.assertIn('aiwp: pushed feat/total abc', out)
        with mock.patch.object(hooks, 'post', return_value='NOT pushed') as post:
            code, _, err = self.main('hook', 'post-commit', self.path)
        self.assertIsNone(post.call_args.args[3])
        self.assertIn('aiwp: NOT pushed', err)
        with mock.patch.object(hooks, 'post', return_value=None):
            self.assertEqual(self.main('hook', 'post-merge', self.path), (0, '', ''))

    def test_a_refusal(self):
        """Exit 1, the reason once prefixed."""
        with mock.patch.object(hooks, 'pre_commit', side_effect=common.Refused('refused: not on your branch')):
            code, _, err = self.main('hook', 'pre-commit', self.path)
        self.assertEqual((code, err.strip()), (1, 'aiwp: refused: not on your branch'))
        self.layout.hooks_cwd = os.path.join(self.root, 'none')
        with mock.patch.object(self.wb, 'Layout', return_value=self.layout), mock.patch.object(hooks, 'pre_commit'):
            self.assertEqual(self.main('hook', 'pre-commit', self.path)[0], 0)


class TestScanCommand(fake.EntryCase):
    """cmd_scan: the secret scan of what leaves (gitleaks through compose, or AIWP_SECRETS_CMD)."""

    def test_usage_and_the_replacement(self):
        """Two arguments; AIWP_SECRETS_CMD runs with the path and the range."""
        self.assertEqual(self.main('_scan-secrets', 'x')[0], 2)
        os.environ['AIWP_SECRETS_CMD'] = '/bin/scan'
        self.answer('/bin/scan', code=1)
        self.assertEqual(self.main('_scan-secrets', self.root, 'a --not b')[0], 1)
        self.assertEqual(self.ran('/bin/scan')[-1], ['/bin/scan', self.root, 'a --not b'])

    def test_gitleaks(self):
        """No docker or a path outside: 2 (not run); else gitleaks' exit; a timeout: 2."""
        clone = self.clone()
        with mock.patch.object(self.wb.shutil, 'which', return_value=None):
            self.assertIn('docker not found', self.main('_scan-secrets', clone, 'a')[2])
        with mock.patch.object(self.wb.shutil, 'which', return_value='/usr/bin/docker'):
            self.assertEqual(self.main('_scan-secrets', '/etc', 'a')[0], 2)
            self.answer('gitleaks', code=1)
            self.assertEqual(self.main('_scan-secrets', clone, f'{fake.SHA_A} --not {fake.SHA_B}')[0], 1)
            argv = self.ran('gitleaks')[-1]
            self.assertIn(f'/work/.work/clones/{WORK}/billing-api', argv)
            self.assertIn('/work/docker/config/gitleaks-history.toml', argv)
            self.answer('gitleaks', result=subprocess.TimeoutExpired('docker', 1))
            self.assertEqual(self.main('_scan-secrets', clone, 'a')[0], 2)


class TestStopCheck(fake.EntryCase):
    """cmd_stop_check: the Stop hook blocks once for the session's own commits off the remote."""

    def setUp(self):
        """Three clones: the session's, one with no owner, another session's; each with commits off the remote."""
        super().setUp()
        self.clone(WORK, 'billing-api', base='developer', session='s-1')
        self.clone(WORK, 'orphan', base='developer')
        self.clone(WORK, 'theirs', base='developer', session='s-2')
        self.git.on('rev-list', out=fake.SHA_A)

    def test_blocks_for_the_own_clone(self):
        """decision block, naming the session's clone only."""
        code, out, _ = self.main('_stop-check', stdin=json.dumps({'session_id': 's-1'}))
        self.assertEqual(code, 0)
        said = json.loads(out)
        self.assertEqual(said['decision'], 'block')
        self.assertIn(f'{WORK}/billing-api', said['reason'])
        self.assertNotIn('theirs', said['reason'])

    def test_warns_for_a_clone_with_no_owner(self):
        """No own clone: a system message for the orphan; nothing when the hook is active or all is pushed."""
        said = json.loads(self.main('_stop-check', stdin='not json')[1])
        self.assertIn(f'{WORK}/orphan', said['systemMessage'])
        self.assertEqual(self.main('_stop-check', stdin='[1]')[0], 0)
        self.assertEqual(self.main('_stop-check', stdin='{"stop_hook_active": true}'), (0, '', ''))
        self.git.on('rev-list', out='')
        self.assertEqual(self.main('_stop-check', stdin='{}'), (0, '', ''))


class TestAsAScript(unittest.TestCase):
    """work-branch.py run as a script, in-process (runpy): its own folder put first on sys.path, main's exit code."""

    def test_help_exits_0(self):
        """--help: SystemExit 0."""
        script = str(fake.SCRIPTS / 'work-branch.py')
        here = os.path.dirname(os.path.realpath(script))
        with mock.patch.object(sys, 'argv', [script, '--help']), \
                mock.patch.object(sys, 'path', [p for p in sys.path if p != here]), \
                mock.patch('sys.stdout'):  # fmt: skip
            with self.assertRaises(SystemExit) as caught:
                runpy.run_path(script, run_name='__main__')
        self.assertEqual(caught.exception.code, 0)


if __name__ == '__main__':
    unittest.main()
```

### `workspace/scripts/tests/test_work_branch_inside.py` (novo, 600 linhas)

```python
"""Unit tests of scripts/work-branch.py for the layout whose data root is a folder of the one repository the works
clone, the root itself (repos.single '.', data.own_repository false), and of start and the other commands the request
scripts-given-repo-and-path added (start, open with no <work>, the clone's language and record, run by <work>, status
in-<base>), in-process so the coverage gate measures them.

git, the git flow and every subprocess are stood in for (workbranch_fake.EntryCase); transition.commit runs the
operation and the checks it is given. Names are invented (billing-api, example.com).
"""

import json
import os
import shutil
import tempfile
import time
import unittest
from unittest import mock

import workbranch_fake as fake
from workbranch import common, life, link, requests, run, settings, transition

WORK = '2026-12-10-total'
TYPES = ['feat', 'fix', 'docs']


def item(status, kind='request', name='total', **extra):
    """The JSON of index.py show for an item of maintainers/."""
    found = {'kind': kind, 'name': name, 'status': status, 'path': f'maintainers/{kind}s/{status}/{name}.md'}
    found.update(extra)
    return json.dumps({'item': found})


def inside_profile():
    """The profile of the layout: the root the one repository, maintainers/ in it."""
    return fake.profile(
        repos={'projects': None, 'own': [], 'single': '.', 'single_name': 'billing-api'},
        data={
            'root': 'maintainers',
            'own_repository': False,
            'branch': 'developer',
            'remote': 'origin',
            'clean': 'repo',
        },
        clone_settings='.claude/settings.local.json',
        index_args=['--self-repo', 'billing-api'],
        types=TYPES,
        index_status={
            'run_command': '/caw-request',
            'plan_command': '/caw-new-request',
            'works_source': 'status',
            'close_command': 'wb close',
        },
    )


class Commits:
    """A stand-in of transition.commit: runs the checks on a copy folder and the operation on a Move, as the real one
    does; keeps the moves, the checks' problems and the options; raises what refuse holds."""

    def __init__(self, copy):
        """No commit yet; copy is the folder the checks get."""
        self.copy = copy
        self.moves, self.problems, self.options = [], [], []
        self.refuse = None

    def __call__(self, repo, data_root, branch, remote, title, operation, index_py, **options):
        """The result of the commit, None when nothing moved."""
        self.options.append(options)
        if self.refuse:
            raise self.refuse
        if options.get('checks'):
            self.problems.append(options['checks'](self.copy))
        move = transition.Move(title, options.get('body', ''))
        try:
            operation(move)
        except common.Refused as exc:
            raise common.Refused(f'{title} was refused by the operation: rolled back:\n  {exc}') from exc
        self.moves.append(move)
        return None if move.nothing else {'sha': fake.SHA_B, 'title': move.title}


class Inside(fake.EntryCase):
    """A workspace laid out as the maintenance: the root a repository on developer holding maintainers/."""

    PROFILE = inside_profile()

    def setUp(self):
        """The data root maintainers/ with its requests, the root a repository, transition.commit stood in for."""
        super().setUp()
        self.data = os.path.join(self.root, 'maintainers')
        for status in ('to-do', 'doing'):
            os.makedirs(os.path.join(self.data, 'requests', status), exist_ok=True)
        self.git.on('rev-parse', '--show-toplevel', out=self.root + '\n')
        self.git.on('symbolic-ref', out='developer\n', path=self.root)
        self.git.on('rev-parse', '--short', out='abc1234\n')
        self.copy = os.path.realpath(tempfile.mkdtemp(prefix='work-branch-copy-'))
        self.addCleanup(shutil.rmtree, self.copy, True)
        self.commits = Commits(self.copy)
        patcher = mock.patch.object(transition, 'commit', side_effect=self.commits)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.flow.on('type', out='feat')
        self.flow.on('base', out='developer')
        self.flow.on('kind', out='project')


class TestLayout(Inside):
    """The facts of the layout, read from the profile."""

    def test_facts(self):
        """The root the repository, the data root in it, transitions on the remote; the product's layout not."""
        self.assertTrue(self.layout.repo_is_root and self.layout.data_in_work)
        self.assertEqual(self.layout.on, 'remote')
        self.assertIsNone(self.layout.projects)
        self.assertEqual(self.layout.index_args, ['--self-repo', 'billing-api'])
        self.assertEqual(self.wb.data_rel(self.layout), 'maintainers')
        self.assertEqual(self.wb.remote_where(self.layout), 'origin/developer')
        self.layout.single = None
        self.assertFalse(self.layout.data_in_work)
        self.assertEqual(self.layout.on, 'head')

    def test_a_clone_settings_outside_is_a_usage_error(self):
        """clone_settings is relative to the clone, inside it."""
        with open(self.profile_path, 'w', encoding='utf-8') as handle:
            json.dump(fake.profile(clone_settings='../x.json'), handle)
        with self.assertRaises(common.Usage):
            self.wb.Layout(self.root, self.profile_path)

    def test_types_is_a_list_or_null(self):
        """The list of branch types of the profile; a word or an empty list is a usage error; null or absent: none."""
        self.assertEqual(self.layout.types, TYPES)
        for wrong in ('feat', []):
            with open(self.profile_path, 'w', encoding='utf-8') as handle:
                json.dump(fake.profile(types=wrong), handle)
            with self.assertRaises(common.Usage):
                self.wb.Layout(self.root, self.profile_path)
        for none in ({'types': None}, {}):
            with open(self.profile_path, 'w', encoding='utf-8') as handle:
                json.dump(fake.profile(**none), handle)
            self.assertIsNone(self.wb.Layout(self.root, self.profile_path).types)

    def test_a_repo_other_than_the_root(self):
        """No projects folder: only the repositories of the profile."""
        self.assertIn('one of the repositories of the profile', self.stops(2, self.wb.source_of, self.layout, 'x'))
        self.assertEqual(self.wb.state_note(self.layout, self.root), [])
        self.assertEqual(self.wb.source_of(self.layout, '.'), (self.root, 'billing-api', '.'))

    def test_the_push_of_the_data_root_is_the_transition_s(self):
        """push_data does nothing: each transition commit was pushed as it was made."""
        self.wb.push_data(self.layout)
        self.assertEqual(self.ran('index_push'), [])


class TestStart(Inside):
    """start: the move to doing on what the remote holds, its checks read on the remote's copy."""

    def test_start(self):
        """The checks run on the copy, the move, the output; the body names the branch."""
        self.answer('show', out=item('to-do'))
        code, out, err = self.main('start', 'total.md', '--branch', 'feat/total')
        self.assertEqual(code, 0, err)
        self.assertEqual(self.commits.problems, [[]])
        move = self.commits.moves[-1]
        self.assertEqual((move.title, move.body), ('chore(requests): start total', '- in progress on the branch '
                                                                                   'feat/total'))  # fmt: skip
        self.assertEqual(move.shape, ['request:total', '--to', 'doing'])
        self.assertEqual(self.commits.options[-1]['on'], 'remote')
        self.assertEqual(self.commits.options[-1]['index_args'], ['--self-repo', 'billing-api'])
        self.assertIn('pushed: developer abc1234 chore(requests): start total', out)
        self.assertIn('request: maintainers/requests/doing/total.md (in progress); next: wb open --branch feat/total '
                      '--request total', out)  # fmt: skip
        self.assertIn(['--self-repo', 'billing-api', 'eligible', 'request:total'],
                      [argv[-4:] for argv in self.ran('eligible')])  # fmt: skip

    def test_usage_and_refusals(self):
        """No name, two names, a --branch the flow refuses, a refused commit (index.py's code kept)."""
        for args in ([], ['a', 'b'], ['a', '--branch'], ['--x'], ['../x']):
            self.assertEqual(self.main('start', *args)[0], 2, args)
        self.flow.on('check-create', code=1, why='a base')
        self.assertEqual(self.main('start', 'total', '--branch', 'main')[0], 2)
        self.flow.on('check-create', code=0)
        self.commits.refuse = common.Refused('refused: chore(requests): start total: nothing was committed or pushed')
        code, _, err = self.main('start', 'total')
        self.assertEqual(code, 1)
        self.assertIn('refused: chore(requests): start total', err)
        self.commits.refuse = common.Refused('x')
        self.commits.refuse.__cause__ = self.wb.IndexRefused('index', 3)
        self.assertEqual(self.main('start', 'total')[0], 3)

    def test_held_by_the_person_s_decision(self):
        """Eligible exit 3: refused naming the reasons, the run command and start --start-anyway, nothing moved; with
        the option the move carries it and the body names the decision; an exit 1 refuses with it too."""
        self.answer('show', out=item('to-do'))
        self.answer('eligible', code=3, out='ask: request:total: required b is doing\n')
        self.main('start', 'total')
        held = "request:total starts only with the person's decision: required b is doing; /caw-request asks it"
        self.assertEqual(self.commits.problems[-1], [f'{held} (start --start-anyway)'])
        self.answer('move', out='moved\naccepted: required b is doing\n')
        code, _, err = self.main('start', 'total', '--start-anyway', '--branch', 'feat/total')
        self.assertEqual(code, 0, err)
        self.assertEqual(self.commits.problems[-1], [])
        self.assertEqual(self.commits.moves[-1].body, "- in progress on the branch feat/total\n- started by the "
                                                      "person's decision, out of: required b is doing")  # fmt: skip
        self.assertIn('--start-anyway', self.ran('move')[-1])
        self.answer('eligible', code=1, out='not eligible: request:total: ready is not true\n')
        self.main('start', 'total', '--start-anyway')
        self.assertEqual(self.commits.problems[-1], ['not eligible: request:total: ready is not true'])

    def test_the_person_the_profile_names(self):
        """index_status.person names who decides in the refusal."""
        names = dict(inside_profile()['index_status'], person='owner')
        with open(self.profile_path, 'w', encoding='utf-8') as handle:
            json.dump(dict(inside_profile(), index_status=names), handle)
        self.answer('show', out=item('to-do'))
        self.answer('eligible', code=3, out='ask: request:total: notWith b is doing\n')
        self.main('start', 'total')
        held = "request:total starts only with the owner's decision: notWith b is doing; /caw-request asks it"
        self.assertEqual(self.commits.problems[-1], [f'{held} (start --start-anyway)'])

    def test_a_branch_type_off_the_list(self):
        """--branch of a type the flow takes and the profile's list lacks: 2, the list said, nothing moved."""
        code, _, err = self.main('start', 'total', '--branch', 'hotfix/total')
        self.assertEqual(code, 2)
        self.assertIn('<type>/<slug> must be one of feat fix docs, a / and a kebab-case slug: hotfix/total', err)
        self.assertEqual(self.commits.moves, [])

    def test_start_in_a_data_root_of_its_own(self):
        """The product's layout: resolved in its index, committed first when written by hand, moved, pushed."""
        self.layout.single = None
        self.layout.data_own = True
        with mock.patch.object(self.wb, 'resolve_request', return_value=('pending', 'total', 'blobs')) as resolve, \
                mock.patch.object(self.wb, 'commit_pending') as pending, \
                mock.patch.object(self.wb, 'move_request') as move, \
                mock.patch.object(self.wb, 'push_data') as pushed:  # fmt: skip
            self.wb.start_request(self.layout, 'total', None, 'nothing was changed')
            resolve.return_value = ('pending', 'total', '-')
            self.wb.start_request(self.layout, 'total', 'feat/total', 'nothing was changed')
            resolve.return_value = ('doing', 'total', '-')
            self.assertIn('is in doing already', self.stops(1, self.wb.start_request, self.layout, 'total', None, 'x'))
        resolve.assert_called_with(self.layout, 'total', None, False, 'start')
        pending.assert_called_once()
        self.assertEqual(move.call_args.args[3:7], ('to-do', 'doing', 'chore(requests): start total',
                                                    '- in progress on the branch feat/total'))  # fmt: skip
        self.assertEqual(pushed.call_count, 2)


class TestOpen(Inside):
    """open with no <work>, a request started before its clone, the clone's language and execution record."""

    def setUp(self):
        """life.open records the clone; the remote's copy holds the index."""
        super().setUp()
        self.git.on('remote', 'get-url', out='https://example.com/acme.git')
        self.git.on('ls-remote', out='')
        self.git.on('rev-parse', '-q', '--verify', 'refs/remotes/origin/developer^{commit}', out=fake.SHA_A + '\n')
        patcher = mock.patch.object(life, 'open', side_effect=self.opened)
        self.open = patcher.start()
        self.addCleanup(patcher.stop)
        patcher = mock.patch.object(transition, 'remote_copy', side_effect=self.remote_copy)
        patcher.start()
        self.addCleanup(patcher.stop)
        patcher = mock.patch.object(run, 'start_record')
        self.record = patcher.start()
        self.addCleanup(patcher.stop)

    def remote_copy(self, repo, base, rel, name):
        """A folder for the copy (removed by the code), the copy itself, or none for no base."""
        tmp = tempfile.mkdtemp(prefix='work-branch-remote-')
        return tmp, (os.path.join(tmp, name) if base else None)

    def opened(self, src, url, branch, clone, **options):
        """life.open stand-in: records the clone in the fake git."""
        os.makedirs(os.path.join(clone, '.git'))
        self.git.record(clone, branch, base='developer')
        return {'branch': branch, 'base': 'developer', 'start': fake.SHA_A, 'from': '', 'resumed': False,
                'pushed': True, 'lines': ['pushed: ' + branch]}  # fmt: skip

    def test_no_work_and_a_request_of_to_do(self):
        """<today>-<slug>; the request started first; the language and the record of the clone."""
        self.answer('show', out=item('to-do'))
        with mock.patch.object(settings, 'copy_language', return_value='language: pt (from the root x)') as lang:
            code, out, err = self.main('open', '--branch', 'feat/total', '--request', 'total')
        self.assertEqual(code, 0, err)
        work = f'{time.strftime("%Y-%m-%d")}-total'
        clone = os.path.join(self.works, work, 'billing-api')
        self.assertEqual(self.open.call_args.args[0], self.root)
        self.assertIn('chore(requests): start total', out)
        self.assertLess(out.index('chore(requests): start total'), out.index('path: '))
        self.assertIn('language: pt (from the root x)', out)
        self.assertEqual(lang.call_args.args[1:3], (clone, '.claude/settings.local.json'))
        self.record.assert_called_once()
        self.assertEqual(link.recorded(os.path.join(self.works, work)), 'maintainers/requests/doing/total.md')
        lang.return_value = None
        self.answer('show', out=item('doing'))
        with mock.patch.object(self.wb, 'reopen') as reopen:
            self.assertEqual(self.main('open', '--branch', 'feat/total', '--request', 'total')[0], 0)
        self.assertEqual(reopen.call_args.args[1], clone)
        self.assertEqual(len(self.commits.moves), 1)

    def test_start_anyway_goes_with_a_request(self):
        """--start-anyway alone is a usage error; with --request of a request held by the decision it starts."""
        code, _, err = self.main('open', '--branch', 'feat/total', '--start-anyway')
        self.assertEqual(code, 2)
        self.assertIn("--start-anyway goes only with --request: the start of a request held by the person's", err)
        self.answer('show', out=item('to-do'))
        self.answer('eligible', code=3, out='ask: request:total: required b is doing\n')
        self.main('open', '--branch', 'feat/total', '--request', 'total')
        self.assertIn('(open --start-anyway)', self.commits.problems[-1][0])
        self.answer('move', out='moved\naccepted: required b is doing\n')
        # The first open made the clone (the stand-in of the commit refuses nothing): this one reopens it.
        with mock.patch.object(self.wb, 'reopen'):
            code, _, err = self.main('open', '--branch', 'feat/total', '--request', 'total', '--start-anyway')
        self.assertEqual(code, 0, err)
        self.assertIn("- started by the person's decision, out of: required b is doing", self.commits.moves[-1].body)

    def test_a_branch_type_off_the_list(self):
        """A type the flow takes and the profile's list lacks: 2, after the flow's own answer, before any clone."""
        code, _, err = self.main('open', '--branch', 'hotfix/total')
        self.assertEqual(code, 2)
        self.assertIn('must be one of feat fix docs', err)
        self.open.assert_not_called()
        self.flow.on('check-create', code=1, why='refused: a base')
        code, _, err = self.main('open', '--branch', 'hotfix/total')
        self.assertIn('refused: a base', err)
        self.assertNotIn('must be one of', err)

    def test_the_repository_needs_its_remote(self):
        """The data root inside the work repository: the root with no remote is refused before anything."""
        self.git.on('remote', 'get-url', code=2)
        code, _, err = self.main('open', '--branch', 'feat/total', '--request', 'total')
        self.assertEqual(code, 1)
        self.assertIn('. has no origin remote', err)
        self.assertIn('nothing was created', err)
        self.open.assert_not_called()
        self.assertEqual(self.commits.moves, [])

    def test_a_request_that_does_not_run(self):
        """Merged, archived, unknown on the remote, an unreadable index, no remote copy, no fetch: refused before
        any clone."""
        for found, part in ((item('dev'), 'it was merged'), (item('archived'), 'in the archive')):
            self.answer('show', out=found)
            self.assertIn(part, self.main('open', WORK, '--request', 'total')[2])
        self.answer('show', code=2, err='error: not found')
        self.git.on('cat-file', code=1)
        self.assertIn('is not in the index of origin/developer', self.main('open', WORK, '--request', 'total')[2])
        self.answer('show', code=1, err='refused: broken')
        self.assertIn('in the index of origin/developer: broken', self.main('open', WORK, '--request', 'total')[2])
        self.git.on('rev-parse', '-q', '--verify', 'refs/remotes/origin/developer^{commit}', code=1)
        self.assertIn('origin/developer has no index', self.main('open', WORK, '--request', 'total')[2])
        self.git.on('fetch', code=1, err='offline')
        self.assertIn('could not fetch origin', self.main('open', WORK, '--request', 'total')[2])
        self.open.assert_not_called()

    def test_the_work_of_a_branch_open_already(self):
        """A clone of the root on that branch, in any work folder, is reused; a slug that makes no work name: 2."""
        old = self.clone('2026-12-01-total', 'billing-api', base='developer', source=self.root)
        self.clone('2026-12-02-other', 'billing-api', branch='feat/other', base='developer', source=self.root)
        sources = [('.', self.root, 'billing-api', '.')]
        self.assertEqual(self.wb.work_of_branch(self.layout, 'feat/total', sources), '2026-12-01-total')
        self.assertTrue(os.path.isdir(old))
        self.assertIn('gives no work name', self.stops(2, self.wb.work_of_branch, self.layout, 'feat/Bad_Slug', []))
        self.assertEqual(self.main('open')[0], 2)

    def test_settle_without_the_keys(self):
        """No clone_settings and no run-record.py: nothing."""
        self.layout.clone_settings = None
        os.remove(self.layout.scripts['run_record'])
        clone = self.clone()
        self.assertEqual(self.call(self.wb.settle, self.layout, clone)[1], '')
        self.record.assert_not_called()


class TestCloseInside(Inside):
    """close: the put back before anything is deleted, a start over that commits nothing, the merged branch deleted
    on the remote."""

    def setUp(self):
        """One clone of the root in WORK, recording request total."""
        super().setUp()
        self.path = self.clone(base='developer', source=self.root)
        self.folder = os.path.dirname(self.path)
        link.record(self.folder, 'maintainers/requests/doing/total.md')
        self.answer('show', out=item('doing'))
        self.git.on('rev-parse', '-q', '--verify', 'refs/remotes/origin/developer^{commit}', out=fake.SHA_A + '\n')
        stand_ins = {
            'close': {'lose': [], 'delete': [('https://example.com/acme.git', 'feat/total')]},
            'start_over': 'deleted on the remote: feat/total (start over)',
            'delete_remote_branch': (True, 'deleted on the remote: feat/total (it is merged)'),
        }
        for name, value in stand_ins.items():
            patcher = mock.patch.object(life, name, return_value=value)
            setattr(self, name, patcher.start())
            self.addCleanup(patcher.stop)

    def test_close_merged(self):
        """Judged on the remote (base_in None); the merged branch deleted once the folder is gone."""
        code, out, _ = self.main('close', WORK)
        self.assertEqual(code, 0)
        self.assertIsNone(self.close.call_args.kwargs['base_in'])
        self.assertIn('deleted on the remote: feat/total (it is merged)', out)
        self.assertEqual(self.delete_remote_branch.call_args.args[:3], (self.root, 'https://example.com/acme.git',
                                                                        'feat/total'))  # fmt: skip

    def test_a_close_deleted_in_part_deletes_the_merged_branch_when_run_again(self):
        """The folder deleted only in part: refused, the merged branch kept beside it; run again with the clone gone,
        it is deleted with the lease of the tip judged merged; a folder gone meanwhile: deleted too."""
        self.close.return_value = {'lose': [], 'delete': [('https://example.com/acme.git', 'feat/total')],
                                   'sha': fake.SHA_A}  # fmt: skip
        git = self.git

        def in_part(folder):
            """The clone goes with its record, the folder stays."""
            shutil.rmtree(self.path)
            git.branches.pop(self.path, None)
            git.config.pop(self.path, None)
            return False

        with mock.patch.object(life, 'remove_folder', side_effect=in_part):
            code, _, err = self.main('close', WORK)
        self.assertEqual(code, 1)
        self.assertIn('could not be deleted in full', err)
        self.delete_remote_branch.assert_not_called()
        self.assertEqual(life.pending_deletions(self.folder), [('https://example.com/acme.git', 'feat/total',
                                                                fake.SHA_A)])  # fmt: skip
        code, out, err = self.main('close', WORK)
        self.assertEqual(code, 0, err)
        self.assertIn('closed: ', out)
        self.assertEqual(self.delete_remote_branch.call_args.args[:3], (self.root, 'https://example.com/acme.git',
                                                                        'feat/total'))  # fmt: skip
        self.assertEqual(self.delete_remote_branch.call_args.kwargs['sha'], fake.SHA_A)
        self.assertEqual(life.pending_deletions(self.folder), [])
        self.assertFalse(os.path.exists(life.pending_file(self.folder)))
        life.remember_deletions(self.folder, [('https://example.com/acme.git', 'feat/total', fake.SHA_A)])
        code, out, _ = self.main('close', WORK)
        self.assertEqual(code, 0)
        self.assertIn('(deleted already)', out)
        self.assertEqual(self.delete_remote_branch.call_count, 2)
        self.assertEqual(life.pending_deletions(self.folder), [])
        self.assertEqual(self.main('close', WORK)[0], 1)

    def test_discard_puts_back_first(self):
        """The put back on the remote, its check there; then the folder goes."""
        code, out, err = self.main('close', WORK, '--discard')
        self.assertEqual(code, 0, err)
        self.assertEqual(self.commits.problems, [[]])
        self.assertEqual(self.commits.moves[-1].title, 'chore(requests): put back total')
        self.assertLess(out.index('put back total'), out.index('closed: '))
        self.assertIn('request: maintainers/requests/to-do/total.md (to-do again)', out)
        self.close.assert_not_called()

    def test_discard_refused_or_nothing_to_move(self):
        """A refused put back keeps the folder; a request no longer in doing on the remote is said; no fetch: 1."""
        self.commits.refuse = common.Refused('refused: 1 file(s) not committed')
        code, _, err = self.main('close', WORK, '--discard')
        self.assertEqual(code, 1)
        self.assertIn('was not deleted: fix what the lines above say', err)
        self.assertTrue(os.path.isdir(self.folder))
        self.git.on('fetch', code=1, err='offline')
        self.assertIn('was not put back; nothing was deleted', self.main('close', WORK, '--discard')[2])
        self.git.on('fetch', code=0)
        self.git.on('cat-file', code=1)
        code, out, _ = self.main('close', WORK, '--discard')
        self.assertEqual(code, 0)
        self.assertIn('is not on origin/developer (moved or put back already)', out)

    def test_start_over_commits_nothing(self):
        """The remote branch deleted, the request kept in doing, nothing committed, the next open said."""
        git = self.git

        def gone(folder):
            """The folder and its clone's record gone, as the real deletion leaves them."""
            shutil.rmtree(folder)
            git.branches.pop(self.path, None)
            git.config.pop(self.path, None)
            return True

        with mock.patch.object(life, 'remove_folder', side_effect=gone):
            code, out, err = self.main('close', WORK, '--discard', '--start-over')
        self.assertEqual(code, 0, err)
        self.start_over.assert_called_once()
        self.assertEqual(self.git.called('commit'), [])
        self.assertIn('next: wb open --branch feat/total --request total', out)


class TestMergedInside(Inside):
    """merged in the work branch: the request of the work, or --request; at the root with no <work>."""

    def setUp(self):
        """A clone of the root recording request total; the index.py of that checkout present."""
        super().setUp()
        self.path = self.clone(base='developer', source=self.root)
        self.folder = os.path.dirname(self.path)
        link.record(self.folder, 'maintainers/requests/doing/total.md')
        self.script = fake.write(os.path.join(self.path, 'scripts', 'index.py'))
        patcher = mock.patch.object(requests, 'merged_in_branch')
        self.merged = patcher.start()
        self.addCleanup(patcher.stop)
        self.merged.return_value = {'already': False, 'commit': fake.SHA_B, 'sha': fake.SHA_A,
                                    'to': 'maintainers/requests/dev/total.md',
                                    'output': 'pushed feat/total'}  # fmt: skip

    def test_merged(self):
        """By <work> alone; the index.py of the clone, the repo's name, the base; the lines said."""
        code, out, err = self.main('merged', WORK)
        self.assertEqual(code, 0, err)
        args, options = self.merged.call_args
        self.assertEqual(args, (self.path, 'maintainers', self.script, 'total', 'billing-api', 'developer'))
        self.assertEqual(options['index_args'], ['--self-repo', 'billing-api'])
        self.assertIn('pushed feat/total', out)
        self.assertIn('committed: abc1234 chore(requests): merged total into developer', out)
        self.assertIn('request: maintainers/requests/dev/total.md (dev; billing-api at aaaaaaaaaaaa)', out)
        self.merged.return_value = {'already': True, 'sha': fake.SHA_A}
        self.assertIn('already: request:total is in dev with billing-api', self.main('merged', WORK)[1])
        self.merged.side_effect = common.Refused('refused: request:total is qa')
        self.assertIn('error: refused: request:total is qa', self.main('merged', WORK)[2])

    def test_at_the_root(self):
        """No <work>: --request needed, the root on developer."""
        self.assertIn('needs --request <name>', self.main('merged')[2])
        fake.write(os.path.join(self.root, 'scripts', 'index.py'))
        self.assertEqual(self.main('merged', '--request', 'total')[0], 0)
        self.assertEqual(self.merged.call_args.args[0], self.root)
        self.git.on('symbolic-ref', out='feat/x\n', path=self.root)
        self.assertIn('runs at the root on developer only', self.main('merged', '--request', 'total')[2])

    def test_refusals(self):
        """No request recorded, a fix branch, no record, no index.py in the clone."""
        os.remove(os.path.join(self.folder, '.request'))
        self.assertIn('records no request', self.main('merged', WORK)[2])
        self.flow.on('type', out='fix-qa')
        self.assertIn('/bugfix records its request', self.main('merged', WORK, '--request', 'total')[2])
        self.flow.on('type', out='feat')
        os.remove(self.script)
        self.assertIn('not found in .work/clones', self.main('merged', WORK, '--request', 'total')[2])
        self.git.config[self.path]['branch.feat/total.base'] = ''
        self.assertIn('not a clone made by open', self.main('merged', WORK, '--request', 'total')[2])


class TestDropInside(Inside):
    """drop: the move alone, its checks on the remote's copy; --reason and --by a usage error."""

    def test_drop(self):
        """The checks, the move, the title by the kind."""
        self.answer('show', out=item('planning', kind='plan'))
        self.answer('drop', out='dropped: plan:total\n')
        code, out, err = self.main('drop', 'plan:total')
        self.assertEqual(code, 0, err)
        move = self.commits.moves[-1]
        self.assertEqual((move.title, move.shape), ('chore(plans): drop total', ['plan:total', '--to', 'dropped']))
        self.assertIn('its reason and substitute, if any, go in a work branch', move.body)
        self.assertEqual(self.commits.problems, [[]])
        self.assertIn('dropped: plan:total', out)

    def test_usage_and_refusals(self):
        """--reason, --by, a bad name: 2; index.py refusing the show or the drop: its code."""
        self.assertIn('drop <name> alone', self.main('drop', 'total', '--reason', 'x')[2])
        self.assertEqual(self.main('drop', 'total', '--by', 'x')[0], 2)
        self.assertEqual(self.main('drop', 'request:../x')[0], 2)
        self.answer('show', code=2, err='error: not found')
        self.assertEqual(self.main('drop', 'total.md')[0], 1)
        self.answer('show', out=item('to-do'))
        self.answer('drop', code=4, err='refused: no')
        self.assertEqual(self.main('drop', 'total')[0], 4)


class TestOtherCommands(Inside):
    """The step record written as is, index status with the close command, status in-<base>, the pre-push origin."""

    def test_step_record_and_index_status(self):
        """index set --step runs index.py as it is; status passes the profile's options and the close command."""
        self.git.on('rev-parse', '-q', out=fake.SHA_A)
        self.assertEqual(self.main('index', 'set', 'total', '--step', '1', 'status=done')[0], 0)
        self.assertEqual(self.ran('index_head_set'), [])
        self.assertEqual(self.ran('set')[-1][-9:], ['--root', self.data, '--self-repo', 'billing-api', 'set', 'total',
                                                     '--step', '1', 'status=done'])  # fmt: skip
        self.assertEqual(self.main('index', 'status')[0], 0)
        argv = self.ran('--works')[-1]
        self.assertEqual(argv[argv.index('--close-command') + 1], 'wb close')
        self.assertIn('--self-repo', argv)

    def test_status_line(self):
        """in-<base>=yes|no, and the note of a fetch that failed."""
        clone = self.clone(base='developer')
        state = {'branch': 'feat/total', 'base': 'developer', 'ahead': 1, 'not_pushed': 0, 'uncommitted': 0,
                 'in_base': False, 'fetched': False}  # fmt: skip
        with mock.patch.object(life, 'status', return_value=state):
            line = self.wb.clone_line(self.layout, clone)
        self.assertTrue(line.endswith('owner=none in-developer=no  (origin not fetched: as of the last fetch)'))
        state.update(in_base=True, fetched=True)
        with mock.patch.object(life, 'status', return_value=state):
            self.assertTrue(self.wb.clone_line(self.layout, clone).endswith('in-developer=yes'))

    def test_pre_push_gets_the_origin(self):
        """The hook passes the profile's remote as the one whose commits count as sent to a scratch destination."""
        with mock.patch.object(self.wb.hooks, 'pre_push') as pre_push:
            self.assertEqual(self.main('hook', 'pre-push', '/p', '/p/tmp/x.git', stdin='')[0], 0)
        self.assertEqual(pre_push.call_args.kwargs['origin'], 'origin')


if __name__ == '__main__':
    unittest.main()
```

### `workspace/scripts/tests/test_workbranch_common.py` (novo, 229 linhas)

```python
"""Unit tests of scripts/workbranch/common.py and record.py, in-process so the coverage gate measures them.

git and the git flow are stood in for (subprocess.run patched, or workbranch_fake.FakeGit), so they run where git is
not installed; one round trip of the record runs on a throwaway repository when git is on the machine. The suite of
tests/workbranch/ stays out of this discover: that folder has no __init__.py. Names are invented (billing-api).
"""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import workbranch_fake as fake
from workbranch import common, record

TESTS = Path(__file__).resolve().parent


class TestDiscover(unittest.TestCase):
    """The suites of tests/workbranch/ (real git, a copy of the package) never run in this discover."""

    def test_the_folder_of_the_suite_is_no_package(self):
        """No __init__.py, so discover -s tests does not recurse into it and finds none of its tests."""
        self.assertFalse((TESTS / 'workbranch' / '__init__.py').exists())
        found = unittest.TestLoader().discover(str(TESTS), pattern='test_life.py', top_level_dir=str(TESTS))
        self.assertEqual(found.countTestCases(), 0)


class TestGit(unittest.TestCase):
    """common.git, out, rev and is_ancestor over a stand-in subprocess.run."""

    def run_with(self, result):
        """Patches subprocess.run of common to return result (or raise it); returns the mock."""
        patcher = mock.patch.object(common.subprocess, 'run')
        run = patcher.start()
        self.addCleanup(patcher.stop)
        if isinstance(result, BaseException):
            run.side_effect = result
        else:
            run.return_value = result
        return run

    def test_git_runs_with_the_path_and_no_prompt(self):
        """The argv is git -C <path> <args>; the environment never waits on a terminal; extra env is added."""
        run = self.run_with(fake.completed(0, 'ok\n'))
        done = common.git('/tmp/billing-api', 'status', env={'GIT_INDEX_FILE': 'x'}, stdin='in')
        self.assertEqual(done.stdout, 'ok\n')
        argv = run.call_args.args[0]
        self.assertEqual(argv[:3], ['git', '-C', '/tmp/billing-api'])
        env = run.call_args.kwargs['env']
        self.assertEqual(env['GIT_TERMINAL_PROMPT'], '0')
        self.assertEqual(env['GIT_INDEX_FILE'], 'x')
        self.assertEqual(run.call_args.kwargs['input'], 'in')

    def test_a_failure_is_refused_with_gits_message(self):
        """check: stderr first, then stdout, then the exit code."""
        self.run_with(fake.completed(1, '', 'fatal: bad\n'))
        with self.assertRaisesRegex(common.Refused, 'git log: fatal: bad'):
            common.git('/x', 'log')
        self.run_with(fake.completed(1, 'said on stdout', ''))
        with self.assertRaisesRegex(common.Refused, 'said on stdout'):
            common.git('/x', 'log')
        self.run_with(fake.completed(5, '', ''))
        with self.assertRaisesRegex(common.Refused, 'exit 5'):
            common.git('/x', 'log')

    def test_no_check_returns_the_failure(self):
        """check=False: the CompletedProcess of a failure is returned."""
        self.run_with(fake.completed(1, '', 'no'))
        self.assertEqual(common.git('/x', 'log', check=False).returncode, 1)

    def test_a_hung_call_is_refused(self):
        """A timeout is a refusal naming the seconds."""
        self.run_with(subprocess.TimeoutExpired('git', 3))
        with self.assertRaisesRegex(common.Refused, 'did not end in 3s'):
            common.git('/x', 'fetch', timeout=3)

    def test_out_rev_and_is_ancestor(self):
        """out strips; rev is None for a failure or an empty answer; is_ancestor is the exit code."""
        self.run_with(fake.completed(0, f'  {fake.SHA_A}\n'))
        self.assertEqual(common.out('/x', 'rev-parse', 'HEAD'), fake.SHA_A)
        self.assertEqual(common.rev('/x', 'HEAD'), fake.SHA_A)
        self.assertTrue(common.is_ancestor('/x', fake.SHA_A, fake.SHA_B))
        self.run_with(fake.completed(0, ''))
        self.assertIsNone(common.rev('/x', 'HEAD'))
        self.run_with(fake.completed(128, '', 'bad'))
        self.assertIsNone(common.rev('/x', 'HEAD'))
        self.assertFalse(common.is_ancestor('/x', fake.SHA_A, fake.SHA_B))


class TestPlaces(unittest.TestCase):
    """common.physical and common.inside on real folders."""

    def setUp(self):
        """A temporary folder with a child and a link to it."""
        self.base = os.path.realpath(tempfile.mkdtemp(prefix='workbranch-common-'))
        self.addCleanup(shutil.rmtree, self.base, True)
        os.makedirs(os.path.join(self.base, 'billing-api', 'src'))
        os.symlink(os.path.join(self.base, 'billing-api'), os.path.join(self.base, 'link'))

    def test_physical(self):
        """A link resolves; a file or a missing path is None."""
        self.assertEqual(common.physical(os.path.join(self.base, 'link')), os.path.join(self.base, 'billing-api'))
        self.assertIsNone(common.physical(os.path.join(self.base, 'missing')))

    def test_inside_never_by_prefix_only(self):
        """The folder itself and a child are inside; a sibling sharing the prefix is not."""
        top = os.path.join(self.base, 'billing-api')
        self.assertTrue(common.inside(top, top))
        self.assertTrue(common.inside(os.path.join(top, 'src'), top))
        self.assertTrue(common.inside(os.path.join(self.base, 'link', 'src'), top))
        self.assertFalse(common.inside(top + '-v2', top))


class TestFlow(unittest.TestCase):
    """common.flow: the git flow's exit, stdout and reason."""

    def patch_run(self, result):
        """Patches subprocess.run of common to return or raise result."""
        patcher = mock.patch.object(common.subprocess, 'run')
        run = patcher.start()
        self.addCleanup(patcher.stop)
        if isinstance(result, BaseException):
            run.side_effect = result
        else:
            run.return_value = result
        return run

    def test_the_prefixes_of_the_reason_go(self):
        """refused: and error: are taken off the reason."""
        self.patch_run(fake.completed(1, '', 'refused: a force push\n'))
        self.assertEqual(common.flow('/f.py', 'check-push'), (1, '', 'a force push'))
        self.patch_run(fake.completed(2, '', 'error: usage'))
        self.assertEqual(common.flow('/f.py', 'type'), (2, '', 'usage'))

    def test_an_answer_and_an_empty_reason(self):
        """stdout stripped; no stderr gives the exit code as the reason."""
        run = self.patch_run(fake.completed(0, 'work\n', ''))
        self.assertEqual(common.flow('/f.py', 'type', 'feat/x'), (0, 'work', 'git-flow.py exit 0'))
        self.assertEqual(run.call_args.args[0][1:5], ['-I', '-B', '/f.py', 'type'])

    def test_a_flow_that_cannot_run(self):
        """An OSError or a timeout is exit 1 with the reason."""
        self.patch_run(OSError('no python'))
        code, out, why = common.flow('/f.py', 'type')
        self.assertEqual((code, out), (common.EXIT_REFUSED, ''))
        self.assertIn('could not run', why)
        self.patch_run(subprocess.TimeoutExpired('python3', 1))
        self.assertEqual(common.flow('/f.py', 'type')[0], 1)


class TestRecord(unittest.TestCase):
    """record.branch_of, read and write over FakeGit."""

    def setUp(self):
        """A fake git."""
        self.git = fake.FakeGit().install(self)

    def test_the_branch_that_records_a_base(self):
        """Among several local branches, the one with a base is the work branch."""
        self.git.record('/w', 'feat/total', others=['side'], base='developer')
        self.assertEqual(record.branch_of('/w'), 'feat/total')

    def test_one_local_branch_with_no_record(self):
        """No base recorded and one local branch: that branch."""
        self.git.record('/w', 'feat/total')
        self.assertEqual(record.branch_of('/w'), 'feat/total')

    def test_no_work_branch_path(self):
        """No repository, two recorded branches, or several branches with none recorded."""
        self.git.on('for-each-ref', code=128, path='/none')
        with self.assertRaisesRegex(record.NotAWorkBranch, 'not a repository'):
            record.branch_of('/none')
        self.git.record('/two', 'feat/a', others=['feat/b'], base='developer')
        self.git.config['/two']['branch.feat/b.base'] = 'developer'
        with self.assertRaisesRegex(record.NotAWorkBranch, 'two local branches'):
            record.branch_of('/two')
        self.git.record('/many', 'feat/a', others=['feat/b'])
        with self.assertRaisesRegex(record.NotAWorkBranch, 'found: feat/a, feat/b'):
            record.branch_of('/many')
        self.git.branches['/empty'] = []
        with self.assertRaisesRegex(record.NotAWorkBranch, 'found: none'):
            record.branch_of('/empty')
        self.assertTrue(issubclass(record.NotAWorkBranch, common.Refused))

    def test_read_decodes_the_json_keys(self):
        """leave and scanner are JSON; an unreadable one is None; a missing key is None."""
        self.git.record('/w', 'feat/total', base='developer', leave='["env-files"]', scanner='not json')
        rec = record.read('/w')
        self.assertEqual(rec['branch'], 'feat/total')
        self.assertEqual(rec['base'], 'developer')
        self.assertEqual(rec['leave'], ['env-files'])
        self.assertIsNone(rec['scanner'])
        self.assertIsNone(rec['session'])

    def test_write_sets_removes_and_refuses_an_unknown_key(self):
        """A value is written (JSON for the JSON keys), None removes the key, another key is a usage error."""
        self.git.record('/w', 'feat/total', base='developer', pushed=fake.SHA_A)
        record.write('/w', scanner=['scan', '--x'], pushed=None, session='s-1')
        store = self.git.config['/w']
        self.assertEqual(store['branch.feat/total.scanner'], '["scan", "--x"]')
        self.assertNotIn('branch.feat/total.pushed', store)
        self.assertEqual(store['branch.feat/total.session'], 's-1')
        with self.assertRaises(common.Usage):
            record.write('/w', owner='me')


@unittest.skipUnless(shutil.which('git'), 'git is not installed')
class TestRecordOnGit(unittest.TestCase):
    """The record on a throwaway repository: what write puts, read gets back."""

    def test_round_trip(self):
        """write then read, in the path's own configuration."""
        base = tempfile.mkdtemp(prefix='workbranch-record-')
        self.addCleanup(shutil.rmtree, base, True)
        env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1')
        subprocess.run(['git', 'init', '-q', '-b', 'feat/total', base], check=True, env=env)
        subprocess.run(['git', '-C', base, '-c', 'user.name=T', '-c', 'user.email=t@example.com', 'commit', '-q',
                        '--allow-empty', '-m', 'one'], check=True, env=env)  # fmt: skip
        record.write(base, base='developer', leave=['secrets'])
        rec = record.read(base)
        self.assertEqual((rec['branch'], rec['base'], rec['leave']), ('feat/total', 'developer', ['secrets']))


if __name__ == '__main__':
    unittest.main()
```

### `workspace/scripts/tests/test_workbranch_life.py` (novo, 446 linhas)

```python
"""Unit tests of scripts/workbranch/life.py, in-process so the coverage gate measures them.

git and the git flow are stood in for (workbranch_fake.FakeGit and FakeFlow; subprocess.run patched for the merge
driver), so they run where git is not installed; the folders (the env files, the removal of a read-only tree) are
real, under a temporary folder. Names are invented (billing-api, example.com).
"""

import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from unittest import mock

import workbranch_fake as fake
from workbranch import common, hooks, life, push

BRANCH = 'feat/total'
URL = 'https://example.com/billing-api.git'


class Base(unittest.TestCase):
    """A temporary folder, a fake git and a fake git flow."""

    def setUp(self):
        """The folder and the fakes."""
        self.base = os.path.realpath(tempfile.mkdtemp(prefix='workbranch-life-'))
        self.addCleanup(self.cleanup)
        self.git = fake.FakeGit().install(self)
        self.flow = fake.FakeFlow().install(self)
        self.flow.on('type', out='feat')
        self.source = os.path.join(self.base, 'billing-api')
        self.path = os.path.join(self.base, 'works', 'one', 'billing-api')

    def cleanup(self):
        """Removes the temporary folder, a read-only tree included."""
        life.remove_folder(self.base)


class TestEnvFiles(Base):
    """copy_env_files: the local env files, never over a file, never from a nested repository or through a link."""

    def test_copy(self):
        """.env and local.settings.json copied to the same place; the rest left."""
        fake.write(os.path.join(self.source, '.env'), 'A=1\n')
        fake.write(os.path.join(self.source, 'api', 'local.settings.json'), '{}')
        fake.write(os.path.join(self.source, 'api', 'app.py'), '')
        fake.write(os.path.join(self.source, 'node_modules', 'x', '.env'), 'no')
        fake.write(os.path.join(self.source, 'nested', '.git', 'HEAD'), '')
        fake.write(os.path.join(self.source, 'nested', '.env'), 'no')
        fake.write(os.path.join(self.source, 'kept', '.env'), 'source')
        fake.write(os.path.join(self.path, 'kept', '.env'), 'mine')
        os.symlink(os.path.join(self.source, '.env'), os.path.join(self.source, 'api', '.env'))
        copied = life.copy_env_files(self.source, self.path)
        self.assertEqual(sorted(copied), ['.env', os.path.join('api', 'local.settings.json')])
        with open(os.path.join(self.path, 'kept', '.env'), encoding='utf-8') as handle:
            self.assertEqual(handle.read(), 'mine')

    def test_a_target_outside_is_never_written(self):
        """A target folder that resolves outside the path (a link) is skipped."""
        fake.write(os.path.join(self.source, 'out', '.env'), 'A=1\n')
        os.makedirs(self.path)
        os.symlink(self.base, os.path.join(self.path, 'out'))
        self.assertEqual(life.copy_env_files(self.source, self.path), [])


class TestRemoveFolder(Base):
    """remove_folder: a read-only tree goes; a link is only unlinked."""

    def test_read_only_tree(self):
        """Files and folders made writable first."""
        target = fake.write(os.path.join(self.path, 'src', 'a.py'), 'x')
        os.symlink(target, os.path.join(self.path, 'link'))
        os.chmod(target, 0o444)
        os.chmod(os.path.dirname(target), 0o555)
        self.assertTrue(life.remove_folder(self.path))
        self.assertTrue(life.remove_folder(self.path))

    def test_a_link_is_unlinked(self):
        """The folder it points at stays."""
        os.makedirs(self.source)
        link = os.path.join(self.base, 'link')
        os.symlink(self.source, link)
        self.assertTrue(life.remove_folder(link))
        self.assertTrue(os.path.isdir(self.source))

    def test_a_chmod_that_fails_is_ignored(self):
        """An OSError on one entry does not stop the removal."""
        fake.write(os.path.join(self.path, 'a'), 'x')
        with mock.patch.object(life.os, 'chmod', side_effect=OSError('no')):
            self.assertTrue(life.remove_folder(self.path))

    def test_a_parent_that_cannot_be_written_keeps_it_all(self):
        """The folder could never go: nothing of it is deleted."""
        kept = fake.write(os.path.join(self.path, 'a'), 'x')
        with mock.patch.object(life.os, 'access', return_value=False):
            self.assertFalse(life.remove_folder(self.path))
        self.assertTrue(os.path.isfile(kept))


class TestPending(Base):
    """The merged branches a close still has to delete, kept beside its folder."""

    def test_remember_read_and_forget(self):
        """Kept with those already there, read back, forgotten; a sha missing is not kept; unreadable: none."""
        os.makedirs(self.path)
        self.assertEqual(life.pending_deletions(self.path), [])
        self.assertEqual(os.path.dirname(life.pending_file(self.path)), os.path.dirname(self.path))
        self.assertTrue(life.remember_deletions(self.path, [(URL, BRANCH, fake.SHA_A), (URL, 'feat/x', None)]))
        self.assertTrue(life.remember_deletions(self.path, [(URL, 'fix/other', fake.SHA_B)]))
        self.assertEqual(life.pending_deletions(self.path), [(URL, BRANCH, fake.SHA_A), (URL, 'fix/other', fake.SHA_B)])
        life.forget_deletions(self.path)
        life.forget_deletions(self.path)
        self.assertEqual(life.pending_deletions(self.path), [])
        fake.write(life.pending_file(self.path), '[{"url": 1}]')
        self.assertEqual(life.pending_deletions(self.path), [])
        self.assertFalse(life.remember_deletions(os.path.join(self.base, 'no', 'such'), [(URL, BRANCH, fake.SHA_A)]))


class TestDriver(Base):
    """configure_index_driver: the shell function through bash."""

    def test_ok_and_refused(self):
        """Exit 0 passes; another is refused with its stderr."""
        with mock.patch.object(life.subprocess, 'run', return_value=fake.completed(0)) as run:
            life.configure_index_driver(self.path, '/lib.sh', '/i.py')
        self.assertEqual(run.call_args.args[0][-3:], ['/lib.sh', self.path, '/i.py'])
        with mock.patch.object(life.subprocess, 'run', return_value=fake.completed(1, '', 'no driver\n')):
            with self.assertRaisesRegex(common.Refused, 'could not be configured: no driver'):
                life.configure_index_driver(self.path, '/lib.sh', '/i.py')


class TestOpen(Base):
    """open around create and first_push."""

    def options(self, **extra):
        """The keyword arguments of open."""
        found = {'kind': 'project', 'git_flow': '/f.py', 'hook_command': ['hook']}
        found.update(extra)
        return found

    def test_an_existing_path_or_a_refused_name(self):
        """The path exists; the flow refuses (usage or refusal); the name is a tag."""
        os.makedirs(self.path)
        with self.assertRaisesRegex(common.Refused, 'exists already'):
            life.open(self.source, URL, BRANCH, self.path, **self.options())
        shutil.rmtree(self.path)
        self.flow.on('check-create', code=2, why='not a branch name')
        with self.assertRaises(common.Usage):
            life.open(self.source, URL, BRANCH, self.path, **self.options())
        self.flow.on('check-create', code=1, why='developer is locked')
        with self.assertRaisesRegex(common.Refused, 'locked'):
            life.open(self.source, URL, BRANCH, self.path, **self.options())
        self.flow.on('check-create', code=0)
        self.git.on('show-ref', code=0)
        with self.assertRaisesRegex(common.Refused, 'name of a tag'):
            life.open(self.source, URL, BRANCH, self.path, **self.options())

    def test_a_failure_removes_what_it_created(self):
        """create failing: the path and the parent it made go."""
        self.git.on('show-ref', code=1)

        def broken(*args, **kwargs):
            """Creates the path, then fails."""
            os.makedirs(self.path)
            raise common.Refused('could not fetch origin')

        with mock.patch.object(life, 'create', side_effect=broken):
            with self.assertRaisesRegex(common.Refused, 'could not fetch origin; nothing was created'):
                life.open(self.source, URL, BRANCH, self.path, **self.options())
        self.assertFalse(os.path.exists(os.path.dirname(self.path)))
        os.makedirs(os.path.dirname(self.path))
        with mock.patch.object(life, 'create', side_effect=OSError('disk')), \
                mock.patch.object(life.os, 'rmdir', side_effect=OSError('busy')):  # fmt: skip
            with self.assertRaises(common.Refused):
                life.open(self.source, URL, BRANCH, self.path, **self.options())

    def test_open_then_the_first_push(self):
        """The result of create with the lines of the first push and whether pushed is recorded."""
        self.git.on('show-ref', code=1)
        self.git.record(self.path, BRANCH, base='developer', pushed=fake.SHA_A)
        result = {'branch': BRANCH, 'resumed': False, 'lines': ['copied: .env']}
        with mock.patch.object(life, 'create', return_value=result) as create, \
                mock.patch.object(life, 'first_push', return_value=['pushed: feat/total']):  # fmt: skip
            found = life.open(self.source, URL, BRANCH, self.path, **self.options(local_start=True))
        self.assertEqual(found['lines'], ['copied: .env', 'pushed: feat/total'])
        self.assertTrue(found['pushed'])
        self.assertTrue(create.call_args.kwargs['local_start'])


class TestCreate(Base):
    """create: the clone, its tracking refs dropped, the start of the git flow, the record and the hooks."""

    def setUp(self):
        """git answers a fetched remote with no branch of the name; the flow starts from developer."""
        super().setUp()
        self.git.record(self.path, BRANCH, others=['developer'])
        self.git.on('branch', '-q', '-D', answer=self.delete_branch)
        self.git.on('for-each-ref', '--format=%(refname)', out='refs/remotes/origin/developer\nrefs/tags/v1.0.0\n')
        self.git.on('ls-remote', out='')
        self.flow.on('start', out=f'developer {fake.SHA_A} tag=v1.0.0')
        patcher = mock.patch.object(hooks, 'install', return_value='/hooks')
        self.install = patcher.start()
        self.addCleanup(patcher.stop)

    def delete_branch(self, path, args, stdin, env):
        """git branch -q -D <name>: the local branch goes from the fake."""
        self.git.branches[path].remove(args[3])
        return 0, '', ''

    def create(self, **extra):
        """create with the defaults of the test."""
        options = {'resume': False, 'checks': ('secrets',), 'scanner': ['scan'], 'env_files_from': None,
                   'index_driver': None, 'local_start': False}  # fmt: skip
        options.update(extra)
        return life.create(self.source, URL, BRANCH, self.path, 'project', '/f.py', ['hook'], 'origin', 's-1',
                           options['resume'], options['checks'], options['scanner'], options['env_files_from'],
                           options['index_driver'], local_start=options['local_start'])  # fmt: skip

    def test_a_new_branch(self):
        """Cloned, the source's refs dropped, the branch made from the start, the other branches deleted, recorded."""
        os.makedirs(self.source)
        fake.write(os.path.join(self.source, '.env'), 'A=1')
        with mock.patch.object(life, 'configure_index_driver') as configure:
            result = self.create(env_files_from=self.source, index_driver=('/lib.sh', '/i.py'))
        self.assertEqual(result, {'branch': BRANCH, 'base': 'developer', 'start': fake.SHA_A, 'from': 'tag=v1.0.0',
                                  'resumed': False, 'pushed': False, 'lines': ['copied: .env']})  # fmt: skip
        stdin = [stdin for _, args, stdin, _ in self.git.calls if args[:1] == ('update-ref',)][0]
        self.assertEqual(stdin, 'delete refs/remotes/origin/developer\ndelete refs/tags/v1.0.0\n')
        self.assertEqual(self.git.called('switch')[0], ('switch', '-q', '--no-track', '-c', BRANCH, fake.SHA_A))
        self.assertEqual(self.git.called('branch', '-q', '-D'), [('branch', '-q', '-D', 'developer')])
        store = self.git.config[self.path]
        self.assertEqual(store[f'branch.{BRANCH}.base'], 'developer')
        self.assertEqual(store[f'branch.{BRANCH}.leave'], '["secrets"]')
        configure.assert_called_once_with(self.path, '/lib.sh', '/i.py')
        self.install.assert_called_once_with(self.path, ['hook'])

    def test_no_fetch(self):
        """Refused, or with local_start the local base of the source, with an attention line."""
        self.git.on('for-each-ref', '--format=%(refname)', out='')
        self.git.on('fetch', code=1)
        with self.assertRaisesRegex(common.Refused, 'could not fetch origin'):
            self.create()
        result = self.create(local_start=True)
        self.assertIn('the branch starts from the local developer', result['lines'][0])
        self.assertIn(('start', '--repo', self.source, '--remote', ''), [c[:5] for c in self.flow.calls])

    def test_refusals_of_the_remote_and_the_flow(self):
        """ls-remote failing; the flow refusing the start; a tag of the name; the branch there without resume."""
        self.git.on('ls-remote', code=128)
        with self.assertRaisesRegex(common.Refused, 'could not read origin'):
            self.create()
        self.git.on('ls-remote', out='')
        self.flow.on('start', code=1, why='no developer')
        with self.assertRaisesRegex(common.Refused, 'no developer'):
            self.create()
        self.flow.on('start', out='developer x')
        self.git.on('ls-remote', out=f'{fake.SHA_B}\trefs/tags/{BRANCH}\n')
        with self.assertRaisesRegex(common.Refused, 'name of a tag on origin'):
            self.create()
        self.git.on('ls-remote', out=f'{fake.SHA_B}\trefs/heads/{BRANCH}\n')
        with self.assertRaisesRegex(common.Refused, 'is on origin already'):
            self.create()

    def test_resume(self):
        """The remote's branch is gone on from; without it, an attention line and the base."""
        self.git.on('ls-remote', out=f'{fake.SHA_B}\trefs/heads/{BRANCH}\n')
        self.git.on('rev-parse', out=fake.SHA_B)
        result = self.create(resume=True)
        self.assertEqual((result['resumed'], result['from'], result['start']), (True, 'remote', fake.SHA_B))
        self.git.on('rev-parse', code=1)
        with self.assertRaisesRegex(common.Refused, 'could not fetch feat/total'):
            self.create(resume=True)
        self.git.on('ls-remote', out='')
        self.assertIn('is not on origin', self.create(resume=True)['lines'][0])


class TestFirstPush(Base):
    """first_push: a resumed branch tracks the remote; a new one is pushed; a failure is an attention line."""

    def setUp(self):
        """A recorded work branch."""
        super().setUp()
        self.git.record(self.path, BRANCH, base='developer')
        self.git.on('rev-parse', out=fake.SHA_B)

    def test_resumed(self):
        """Its sha recorded as pushed."""
        self.assertEqual(life.first_push(self.path, 'origin', '/f.py', BRANCH, True),
                         [f'resumed: {BRANCH} from origin ({fake.SHA_B[:12]})'])  # fmt: skip
        self.assertEqual(self.git.config[self.path][f'branch.{BRANCH}.pushed'], fake.SHA_B)

    def test_pushed_or_not(self):
        """Pushed (upstream set when the tracking ref exists), or the refusal and an attention line."""
        with mock.patch.object(push, 'push', return_value=fake.SHA_B):
            self.assertEqual(life.first_push(self.path, 'origin', '/f.py', BRANCH, False), [f'pushed: {BRANCH}'])
        self.assertTrue(self.git.called('branch', '-q', f'--set-upstream-to=origin/{BRANCH}'))
        self.git.on('rev-parse', code=1)
        count = len(self.git.called('branch'))
        with mock.patch.object(push, 'push', return_value=fake.SHA_B):
            life.first_push(self.path, 'origin', '/f.py', BRANCH, False)
        self.assertEqual(len(self.git.called('branch')), count)
        with mock.patch.object(push, 'push', side_effect=common.Refused('NOT pushed')):
            lines = life.first_push(self.path, 'origin', '/f.py', BRANCH, False)
        self.assertEqual(lines[0], 'NOT pushed')
        self.assertIn('first push of feat/total failed', lines[1])


class TestStatusAndClose(Base):
    """status and close: what a path holds and what closing it would lose."""

    def setUp(self):
        """A recorded work branch on developer."""
        super().setUp()
        self.git.record(self.path, BRANCH, base='developer')

    def test_status(self):
        """Ahead, not pushed, uncommitted, in base, fetched."""
        self.git.on('rev-list', '--count', out='2\n')
        self.git.on('rev-list', 'HEAD', out=f'{fake.SHA_A}\n{fake.SHA_B}\n')
        self.git.on('status', out=' M a.py\n?? b.py\n')
        self.git.on('fetch', code=1)
        state = life.status(self.path, 'origin')
        self.assertEqual(state, {'branch': BRANCH, 'base': 'developer', 'ahead': 2, 'not_pushed': 2, 'uncommitted': 2,
                                 'in_base': True, 'fetched': False})  # fmt: skip
        self.git.on('rev-list', code=128)
        state = life.status(self.path, 'origin')
        self.assertEqual((state['ahead'], state['not_pushed']), (None, 0))

    def test_close_of_no_work_branch_or_no_fetch(self):
        """No record, or a remote that cannot be fetched: something would be lost."""
        self.git.on('for-each-ref', code=128, path='/none')
        self.assertIn('not a repository', life.close('/none', 'origin')['lose'][0])
        self.git.on('fetch', code=1)
        self.assertIn('could not be fetched', life.close(self.path, 'origin')['lose'][0])

    def test_close_judged_on_the_remote(self):
        """Merged in origin/developer and on the remote: nothing lost, its branch to delete."""
        self.git.on('remote', 'get-url', out=URL)
        self.git.on('rev-parse', out=fake.SHA_A)
        self.assertEqual(life.close(self.path, 'origin'), {'lose': [], 'delete': [(URL, BRANCH)], 'sha': fake.SHA_A})
        self.git.on('rev-parse', code=1)
        self.assertEqual(life.close(self.path, 'origin'), {'lose': [], 'delete': [], 'sha': None})
        self.git.on('merge-base', code=1)
        self.git.on('status', out=' M a\n')
        self.git.on('stash', out='stash@{0}\n')
        self.git.on('rev-list', out=fake.SHA_A)
        self.assertEqual(life.close(self.path, 'origin')['lose'], ['files changed and not committed', 'a stash',
                         'commits not on the remote', 'feat/total is not in origin/developer'])  # fmt: skip

    def test_close_judged_in_the_source(self):
        """base_in: the local base of the source, no fetch."""
        self.git.on('fetch', code=1)
        self.git.on('remote', 'get-url', out=URL)
        self.git.on('rev-parse', out=fake.SHA_A)
        found = life.close(self.path, 'origin', base_in=(self.source, 'projects/billing-api'))
        self.assertEqual(found, {'lose': [], 'delete': [(URL, BRANCH)], 'sha': fake.SHA_A})
        self.assertEqual(self.git.called('fetch'), [])
        self.git.on('rev-parse', '-q', '--verify', f'refs/remotes/origin/{BRANCH}^{{commit}}', code=1)
        self.assertEqual(life.close(self.path, 'origin', base_in=(self.source, 'x'))['delete'], [])
        found = life.close(self.path, 'origin', base_in=('', 'projects/billing-api'))
        self.assertEqual(found['lose'], ['feat/total is not in developer of projects/billing-api'])


class TestRemote(Base):
    """delete_remote_branch and start_over: never a permanent branch, the lease of the sha pushed."""

    def setUp(self):
        """A recorded work branch that pushed SHA_A."""
        super().setUp()
        self.git.record(self.path, BRANCH, base='developer', pushed=fake.SHA_A)
        self.git.on('remote', 'get-url', out=URL)

    def test_delete_remote_branch(self):
        """Deleted; not a work branch or no URL; a failed push."""
        self.assertEqual(life.delete_remote_branch(self.source, URL, BRANCH, '/f.py')[0], True)
        self.assertEqual(self.git.called('push')[-1], ('push', '-q', URL, '--delete', f'refs/heads/{BRANCH}'))
        self.assertFalse(life.delete_remote_branch(self.source, '', BRANCH, '/f.py')[0])
        self.flow.on('type', out='permanent')
        self.assertFalse(life.delete_remote_branch(self.source, URL, 'developer', '/f.py')[0])
        self.flow.on('type', out='feat')
        self.git.on('push', code=1)
        found, line = life.delete_remote_branch(self.source, URL, BRANCH, '/f.py')
        self.assertFalse(found)
        self.assertIn('could not delete', line)

    def test_delete_remote_branch_with_the_sha_judged_merged(self):
        """An earlier close's deletion: gone already, moved since (kept), or deleted with the lease of that sha."""
        self.git.on('ls-remote', out='')
        self.assertEqual(life.delete_remote_branch(self.source, URL, BRANCH, '/f.py', sha=fake.SHA_A),
                         (True, f'not on the remote: {BRANCH}'))  # fmt: skip
        self.git.on('ls-remote', out=f'{fake.SHA_B}\trefs/heads/{BRANCH}\n')
        found, line = life.delete_remote_branch(self.source, URL, BRANCH, '/f.py', sha=fake.SHA_A)
        self.assertFalse(found)
        self.assertIn('moved on the remote since it was judged merged', line)
        self.assertEqual(self.git.called('push'), [])
        self.git.on('ls-remote', out=f'{fake.SHA_A}\trefs/heads/{BRANCH}\n')
        self.assertTrue(life.delete_remote_branch(self.source, URL, BRANCH, '/f.py', sha=fake.SHA_A)[0])
        self.assertEqual(self.git.called('push')[-1], ('push', '-q', f'--force-with-lease=refs/heads/{BRANCH}:'
                                                       f'{fake.SHA_A}', URL, f':refs/heads/{BRANCH}'))  # fmt: skip

    def test_start_over_with_the_lease(self):
        """The deletion carries the lease of the sha pushed last."""
        self.git.on('ls-remote', out=f'{fake.SHA_A}\trefs/heads/{BRANCH}\n')
        self.assertEqual(life.start_over(self.path, 'origin', '/f.py'), f'deleted on the remote: {BRANCH} (start over)')
        self.assertEqual(self.git.called('push')[-1],
                         ('push', '-q', f'--force-with-lease=refs/heads/{BRANCH}:{fake.SHA_A}', URL,
                          f':refs/heads/{BRANCH}'))  # fmt: skip

    def test_start_over_refusals(self):
        """A permanent branch, no remote, an unreadable remote, nothing there, no sha pushed, a refused push."""
        self.flow.on('type', out='permanent')
        with self.assertRaisesRegex(common.Refused, 'never deleted'):
            life.start_over(self.path, 'origin', '/f.py')
        self.flow.on('type', out='feat')
        self.git.on('remote', 'get-url', out='')
        with self.assertRaisesRegex(common.Refused, 'has no remote'):
            life.start_over(self.path, 'origin', '/f.py')
        self.git.on('remote', 'get-url', out=URL)
        self.git.on('ls-remote', code=128)
        with self.assertRaisesRegex(common.Refused, 'cannot be read'):
            life.start_over(self.path, 'origin', '/f.py')
        self.git.on('ls-remote', out='')
        self.assertEqual(life.start_over(self.path, 'origin', '/f.py'), f'not on the remote: {BRANCH}')
        self.git.on('ls-remote', out=f'{fake.SHA_B}\trefs/heads/{BRANCH}\n')
        self.git.on('push', code=1)
        with self.assertRaisesRegex(common.Refused, 'could not be deleted'):
            life.start_over(self.path, 'origin', '/f.py')
        del self.git.config[self.path][f'branch.{BRANCH}.pushed']
        with self.assertRaisesRegex(common.Refused, 'records no sha it pushed'):
            life.start_over(self.path, 'origin', '/f.py')
        self.assertEqual(len(self.git.called('push')), 1)

    def test_fetch_and_off_remote(self):
        """fetch prunes; off_remote lists the commits no tracking ref has."""
        self.assertTrue(life.fetch(self.path, 'origin'))
        self.assertEqual(self.git.called('fetch')[-1], ('fetch', '-q', '--prune', 'origin'))
        self.git.on('rev-list', out=f'{fake.SHA_A}\n')
        self.assertEqual(life.off_remote(self.path, 'origin'), [fake.SHA_A])
        self.assertIsInstance(subprocess.SubprocessError(), Exception)
        self.assertTrue(stat.S_IRWXU)


if __name__ == '__main__':
    unittest.main()
```

### `workspace/scripts/tests/test_workbranch_place.py` (novo, 383 linhas)

```python
"""Unit tests of scripts/workbranch/place.py and run.py, in-process so the coverage gate measures them.

The judge reads command lines with the product's Bash guard (guard-bash.py, loaded from its path as the libraries
are given it); the record of each path and the git flow's type are stood in for (workbranch_fake.FakeGit, a patched
is_permanent), so nothing runs git. The judge's three outcomes are the point: run, deny, ask. Names are invented
(billing-api).
"""

import io
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import workbranch_fake as fake
from workbranch import common, place, run

SCRIPTS = Path(__file__).resolve().parent.parent
GUARD = str(SCRIPTS / 'guard-bash.py')
SESSION = 'session-one'


class Places(unittest.TestCase):
    """Three work branch paths under a temporary folder: own (this session, feat/total), other (another session,
    feat/other) and main (developer, permanent); a fake git records them; is_permanent answers from the name."""

    def setUp(self):
        """The folders, the records and the patches."""
        self.base = os.path.realpath(tempfile.mkdtemp(prefix='workbranch-place-'))
        self.addCleanup(shutil.rmtree, self.base, True)
        self.own = os.path.join(self.base, 'works', 'one', 'billing-api')
        self.other = os.path.join(self.base, 'works', 'two', 'billing-api')
        self.main = os.path.join(self.base, 'main')
        self.loose = os.path.join(self.base, 'loose')
        for folder in (self.own, self.other, self.main, self.loose, os.path.join(self.own, 'src')):
            os.makedirs(folder, exist_ok=True)
        fake.write(os.path.join(self.own, 'src', 'app.py'), 'print(1)\n')
        self.git = fake.FakeGit().install(self)
        self.git.record(self.own, 'feat/total', base='developer', session=SESSION)
        self.git.record(self.other, 'feat/other', base='developer', session='session-two')
        self.git.record(self.main, 'developer')
        patcher = mock.patch.object(place, 'is_permanent', side_effect=lambda b, f: b in ('developer', 'main'))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.paths = [self.own, self.other, self.main]

    def judge(self, line, cwd=None, session=SESSION, own_path=None):
        """The verdict of a line run from cwd (default: the own path)."""
        return place.judge(line, cwd or self.own, own_path, self.paths, session, '/f.py', GUARD)


class TestJudge(Places):
    """place.judge on whole lines."""

    def test_run_in_the_own_path(self):
        """Commands that stay in the path run; the verdict names the place and its branch."""
        for line in ('ls -la', 'cat src/app.py > out.txt', 'cd src && python3 app.py', 'X=1', 'echo hi 2>&1',
                     'echo hi > /dev/null'):  # fmt: skip
            verdict = self.judge(line)
            self.assertEqual(verdict.outcome, place.RUN, (line, verdict.reason))
            self.assertEqual((verdict.place, verdict.branch), (self.own, 'feat/total'))
        self.assertEqual(self.judge('ls', cwd=os.path.join(self.own, 'src')).outcome, place.RUN)

    def test_deny_the_wrong_place(self):
        """No work branch path, a permanent branch, another session's path: denied, naming the own branch."""
        verdict = self.judge('ls', cwd=self.loose)
        self.assertEqual(verdict.outcome, place.DENY)
        self.assertIn('is in no work branch path', verdict.reason)
        self.assertIn(f'This session works on feat/total at {self.own}', verdict.reason)
        self.assertIn(place.MUST_NOT, verdict.reason)
        self.assertIn('a permanent branch', self.judge('ls', cwd=self.main).reason)
        self.assertIn('another session', self.judge('ls', cwd=self.other).reason)
        verdict = self.judge('ls', cwd=self.loose, session=None, own_path=self.own)
        self.assertIn('works on feat/total', verdict.reason)
        self.assertIn('has no work branch path', self.judge('ls', cwd=self.loose, session='nobody').reason)

    def test_deny_a_path_that_is_no_work_branch_path(self):
        """A path of the list whose record cannot be read."""
        self.git.on('for-each-ref', code=128, path=self.other)
        verdict = self.judge('ls', cwd=self.other)
        self.assertEqual(verdict.outcome, place.DENY)
        self.assertIn('is no work branch path', verdict.reason)

    def test_deny_a_command_that_leaves_the_path(self):
        """A folder, a path or a redirection outside: another work branch path, a permanent one, or elsewhere."""
        cases = {
            f'cat {self.other}/x': 'another work branch',
            f'cat {self.main}/x': 'a permanent branch',
            'cat /etc/hosts': 'is outside the work branch path',
            f'echo x > {self.loose}/f': 'is outside',
            f'cd {self.loose} && ls': 'is outside',
            f'git -C {self.other} status': 'another work branch',
            f'cmd --out={self.loose}/x': 'is outside',
        }
        for line, part in cases.items():
            verdict = self.judge(line)
            self.assertEqual(verdict.outcome, place.DENY, (line, verdict.reason))
            self.assertIn(part, verdict.reason, line)
            self.assertIn('This session works on feat/total', verdict.reason)

    def test_ask_what_reaches_out_or_cannot_be_told(self):
        """A push, ssh, a variable, a wrapper, the .git of the path, a line it cannot read."""
        for line in (
            'git push origin feat/total',
            'ssh host ls',
            'cat $HOME/x',
            'sudo ls',
            f'rm -rf {self.own}',
            'rm -rf .git',
            'cat .env',
            'echo "unclosed',
            'cd $DIR',
            'bash -c "$(cat x)"',
            '> out',
        ):
            verdict = self.judge(line)
            self.assertEqual(verdict.outcome, place.ASK, (line, verdict.reason))
            self.assertTrue(verdict.reason)

    def test_a_deny_wins_over_an_ask(self):
        """A line with both: the deny."""
        self.assertEqual(self.judge('git push origin x; cat /etc/hosts').outcome, place.DENY)

    def test_a_path_with_no_session_warns(self):
        """A record with no session runs with a warning in a session; a terminal is not checked."""
        self.git.config[self.own].pop('branch.feat/total.session')
        verdict = self.judge('ls')
        self.assertEqual(verdict.outcome, place.RUN)
        self.assertIn('records no session', verdict.warnings[0])
        self.assertEqual(self.judge('ls', session=None).warnings, ())

    def test_a_path_that_cannot_be_resolved(self):
        """An OSError while judging an entry asks."""
        with mock.patch.object(place._Judge, 'entry', side_effect=OSError('too long')):
            verdict = self.judge('ls')
        self.assertEqual((verdict.outcome, verdict.reason), (place.ASK, 'a path of the line cannot be resolved'))


class TestEntries(Places):
    """_Judge.entry and word on walk entries the guard rarely gives, built by hand."""

    def judgement(self):
        """A judgement placed in the own path."""
        judge = place._Judge(place.load_guard(GUARD), self.paths, SESSION, '/f.py')
        self.assertEqual(judge.check_place(self.own), (None, ()))
        return judge

    def entry(self, argv, **fields):
        """A walk entry of argv in the own path."""
        found = {'argv': argv, 'folder': self.own, 'redirects': [], 'remote': False, 'wrappers': frozenset(),
                 'env': {}, 'vars': {}}  # fmt: skip
        found.update(fields)
        return found

    def test_the_rare_entries(self):
        """A guard reason, a remote, an unknown folder, an unclear wrapper, popd, cd to - and an unresolved cd."""
        judge = self.judgement()
        self.assertEqual(judge.entry({'reason': 'unreadable'}), (place.ASK, 'unreadable'))
        self.assertIn('another machine', judge.entry(self.entry(['ssh'], remote=True))[1])
        self.assertIn('cannot be told', judge.entry(self.entry(['ls'], folder=None))[1])
        self.assertIn('xargs runs it', judge.entry(self.entry(['ls'], wrappers=frozenset({'xargs'})))[1])
        self.assertIsNone(judge.entry(self.entry(['popd'])))
        self.assertIsNone(judge.entry(self.entry(['cd', '-'])))
        self.assertIsNone(judge.entry(self.entry(['cd', 'src'])))
        with mock.patch.object(judge.guard, 'resolve_folder', return_value=None):
            self.assertIn('where cd x leads', judge.entry(self.entry(['cd', 'x']))[1])
        self.assertIsNone(judge.entry(self.entry(['X=1'], bare=True)))
        self.assertIsNone(judge.entry(self.entry(['echo'], redirects=[('>&', '2'), ('>', '/dev/null')])))
        self.assertEqual(judge.entry(self.entry(['echo'], env={'OUT': '/etc/x'}))[0], place.DENY)

    def test_word_and_outside(self):
        """A word it cannot read as one path asks; an option's value outside denies; a URL or a wildcard is no path."""
        judge = self.judgement()
        self.assertIsNone(judge.word('src/app.py', self.own))
        self.assertEqual(judge.word('--file=/etc/passwd', self.own)[0], place.DENY)
        self.assertIsNone(judge.outside('https://example.com/x', self.own))
        self.assertIsNone(judge.outside('/etc/*.conf', self.own))
        self.assertIsNone(judge.outside('a b', self.own))
        self.assertIsNone(judge.outside('--flag=', self.own))
        with mock.patch.object(judge.guard, 'word_stays', side_effect=ValueError('NUL')):
            self.assertEqual(judge.word('x', self.own)[0], place.ASK)

    def test_owner_of(self):
        """The deepest path holding the folder; a variable or nothing is None."""
        nested = os.path.join(self.own, 'src')
        self.assertEqual(place.owner_of(os.path.join(nested, 'x'), [self.own, nested]), nested)
        self.assertIsNone(place.owner_of('$HOME', [self.own]))
        self.assertIsNone(place.owner_of('', [self.own]))

    def test_worst(self):
        """The first deny, else the first ask, else None."""
        self.assertIsNone(place.worst([None, None]))
        self.assertEqual(place.worst([None, ('ask', 'a'), ('deny', 'd')]), ('deny', 'd'))
        self.assertEqual(place.worst([('ask', 'a'), ('ask', 'b')]), ('ask', 'a'))

    def test_own_path_of(self):
        """The path whose record names the session; none without a session."""
        self.assertEqual(place.own_path_of(SESSION, self.paths), self.own)
        self.assertIsNone(place.own_path_of(None, self.paths))
        self.assertIsNone(place.own_path_of('nobody', self.paths))

    def test_the_guard_is_loaded_once_and_must_exist(self):
        """The same module for the same path; a missing file is a usage error."""
        self.assertIs(place.load_guard(GUARD), place.load_guard(GUARD))
        with self.assertRaises(common.Usage):
            place.load_guard(os.path.join(self.base, 'guard-bash.py'))

    def test_a_walk_that_cannot_read_the_line(self):
        """The guard raising ValueError on the line: ask."""
        guard = place.load_guard(GUARD)
        with mock.patch.object(guard, 'walk', side_effect=ValueError('deep')):
            verdict = self.judge('ls')
        self.assertEqual((verdict.outcome, verdict.reason), (place.ASK, 'the line cannot be read in full'))


class TestIsPermanent(unittest.TestCase):
    """place.is_permanent asks git-flow.py type."""

    def test_answers(self):
        """permanent only on exit 0 and that word; a flow that cannot run is refused."""
        with mock.patch.object(place.subprocess, 'run', return_value=fake.completed(0, 'permanent\n')):
            self.assertTrue(place.is_permanent('developer', '/f.py'))
        with mock.patch.object(place.subprocess, 'run', return_value=fake.completed(0, 'feat\n')):
            self.assertFalse(place.is_permanent('feat/x', '/f.py'))
        with mock.patch.object(place.subprocess, 'run', side_effect=OSError('none')):
            with self.assertRaisesRegex(common.Refused, 'did not answer'):
                place.is_permanent('x', '/f.py')


class TestRun(Places):
    """run.run: the judge first, then the command through the execution record."""

    def setUp(self):
        """A run-record.py stand-in file (its presence turns the record on) and a patched subprocess.run."""
        super().setUp()
        self.record_py = fake.write(os.path.join(self.base, 'run-record.py'), '')
        self.git.on('rev-parse', '--show-toplevel', out=self.own + '\n')
        patcher = mock.patch.object(run.subprocess, 'run', return_value=fake.completed(0))
        self.sub = patcher.start()
        self.addCleanup(patcher.stop)
        self.err = io.StringIO()

    def call(self, argv, verdict, run_record=None, **options):
        """run.run of argv with the judge giving verdict."""
        with mock.patch.object(place, 'judge', return_value=verdict) as judge:
            code = run.run(self.own, argv, SESSION, [self.other], self.base, run_record, '/f.py', GUARD,
                           stderr=self.err, **options)  # fmt: skip
        self.judged = judge.call_args
        return code

    def test_usage(self):
        """No command, a missing folder, a folder inside the path."""
        with self.assertRaises(common.Usage):
            run.run(self.own, [], None, [], self.base, None, '/f.py', GUARD)
        with self.assertRaisesRegex(common.Usage, 'no such folder'):
            run.run(os.path.join(self.base, 'gone'), ['ls'], None, [], self.base, None, '/f.py', GUARD)
        self.git.on('rev-parse', '--show-toplevel', out=self.base + '\n')
        with self.assertRaisesRegex(common.Usage, 'not a folder inside it'):
            run.run(self.own, ['ls'], None, [], self.base, None, '/f.py', GUARD)

    def test_run_with_no_record(self):
        """No run-record.py: the command as it is, in the path; warnings printed."""
        self.sub.return_value = fake.completed(3)
        verdict = place.Verdict(place.RUN, warnings=('records no session',))
        self.assertEqual(self.call(['ls', '-la'], verdict), 3)
        self.assertEqual(self.sub.call_args.args[0], ['ls', '-la'])
        self.assertEqual(self.sub.call_args.kwargs['cwd'], self.own)
        self.assertIn('warning: records no session', self.err.getvalue())
        self.assertEqual(self.judged.args[0], 'ls -la')
        self.assertIn(self.own, self.judged.args[3])

    def test_run_through_the_record(self):
        """The record started once (init with the base) when the path has none, then run-record.py run."""
        self.sub.side_effect = [fake.completed(1, '', 'cannot init'), fake.completed(0)]
        code = self.call(['npm', 'test'], place.Verdict(place.RUN), self.record_py, level='1', klass='unit')
        self.assertEqual(code, 0)
        init, ran = (call.args[0] for call in self.sub.call_args_list)
        self.assertEqual(init[4:], ['init', '--root', self.base, '--clone', self.own, '--base', 'developer'])
        self.assertIn('attention: the execution record', self.err.getvalue())
        self.assertEqual(ran[-3:], ['--', 'npm', 'test'])
        for part in ('--script', 'npm', '--level', '1', '--class', 'unit'):
            self.assertIn(part, ran)
        fake.write(os.path.join(self.own, '.work-branch-hash'), 'x')
        self.sub.side_effect = None
        self.call(['npm', 'test'], place.Verdict(place.RUN), self.record_py)
        self.assertEqual(self.sub.call_args.args[0][4], 'run')

    def test_deny_runs_nothing(self):
        """Denied with the reason."""
        with self.assertRaisesRegex(run.Denied, 'wrong place'):
            self.call(['ls'], place.Verdict(place.DENY, 'denied: wrong place'))
        self.sub.assert_not_called()

    def test_ask_gives_the_command(self):
        """Asked, nothing run: the command through the record, or as it is in the path."""
        fake.write(os.path.join(self.own, '.work-branch-hash'), 'x')
        with self.assertRaises(run.Asked) as caught:
            self.call(['git', 'push'], place.Verdict(place.ASK, 'a push'), self.record_py, level='2')
        self.assertIn('through the execution record', str(caught.exception))
        self.assertEqual(caught.exception.command[-3:], ['--', 'git', 'push'])
        with self.assertRaises(run.Asked) as caught:
            self.call(['git', 'push'], place.Verdict(place.ASK, 'a push'))
        self.assertEqual(caught.exception.command, ['git', 'push'])
        self.assertIn(f'in {self.own}', str(caught.exception))
        self.sub.assert_not_called()

    def test_a_merge_goes_through_run_merge(self):
        """git merge: run_merge with the index scripts."""
        with mock.patch.object(run, 'run_merge', return_value=0) as merge:
            self.assertEqual(self.call(['git', 'merge', 'x'], place.Verdict(place.RUN), index_py='/i.py'), 0)
        self.assertEqual(merge.call_args.args[:3], (self.own, ['git', 'merge', 'x'], ['git', 'merge', 'x']))


class TestMerge(unittest.TestCase):
    """run.run_merge, merge_revs and index_lib: the protection of the index around a merge."""

    def setUp(self):
        """A patched subprocess.run and a fake git."""
        self.git = fake.FakeGit().install(self)
        patcher = mock.patch.object(run.subprocess, 'run', return_value=fake.completed(0))
        self.sub = patcher.start()
        self.addCleanup(patcher.stop)

    def test_merge_revs(self):
        """The revisions, not the options nor the message."""
        self.assertEqual(run.merge_revs(['--no-ff', '-m', 'msg', 'origin/developer']), ['origin/developer'])
        self.assertEqual(run.merge_revs(['--message', 'm', '-qm', 'x', 'a', '-', 'b']), ['a', '-', 'b'])
        self.assertEqual(run.merge_revs(['-mq', 'a']), ['a'])

    def test_abort_or_no_driver(self):
        """--abort, or no index-driver.sh: the merge runs as it is."""
        self.assertEqual(run.run_merge('/w', ['git', 'merge', '--abort'], ['c'], '/i.py', '/lib.sh'), 0)
        self.assertEqual(run.run_merge('/w', ['git', 'merge', 'x'], ['c'], '/i.py', None), 0)
        self.assertEqual(self.sub.call_count, 2)

    def test_the_driver_is_required_before(self):
        """index_driver_require failing: refused, nothing merged."""
        with mock.patch.object(run, 'index_lib', return_value=(1, '')) as lib:
            with self.assertRaisesRegex(common.Refused, 'not configured'):
                run.run_merge('/w', ['git', 'merge', 'x'], ['c'], '/i.py', '/lib.sh')
        self.assertEqual(lib.call_args.args[:3], ('/lib.sh', 'index_driver_require', '/w'))
        self.sub.assert_not_called()

    def test_the_changed_indexes_are_checked_after(self):
        """A merge that moved HEAD: index_check_changed; a failure refused, the merge standing."""
        self.git.on('rev-parse', answer=[(0, fake.SHA_A, ''), (0, fake.SHA_B, '')])
        with mock.patch.object(run, 'index_lib', side_effect=[(0, ''), (1, 'index broken')]):
            with self.assertRaisesRegex(common.Refused, 'index broken\nthe index check failed'):
                run.run_merge('/w', ['git', 'merge', 'x'], ['c'], '/i.py', '/lib.sh')
        self.git.on('rev-parse', answer=[(0, fake.SHA_A, ''), (0, fake.SHA_B, '')])
        with mock.patch.object(run, 'index_lib', side_effect=[(0, ''), (0, '')]):
            self.assertEqual(run.run_merge('/w', ['git', 'merge', 'x'], ['c'], '/i.py', '/lib.sh'), 0)
        self.git.on('rev-parse', out=fake.SHA_A)
        with mock.patch.object(run, 'index_lib') as lib:
            self.assertEqual(run.run_merge('/w', ['git', 'merge'], ['c'], '/i.py', '/lib.sh'), 0)
        lib.assert_not_called()

    def test_index_lib(self):
        """The function called through bash with its library; the exit code and the message."""
        self.sub.return_value = fake.completed(1, 'out', '')
        self.assertEqual(run.index_lib('/lib.sh', 'f', 'a'), (1, 'out'))
        self.assertEqual(self.sub.call_args.args[0][:2], ['bash', '-c'])
        self.assertEqual(self.sub.call_args.args[0][-3:], ['/lib.sh', 'f', 'a'])


class TestStartRecordTimeout(unittest.TestCase):
    """The subprocess of the record start is only ever run, never waited on forever by this library."""

    def test_record_argv(self):
        """The argv of run-record.py run, with no option."""
        self.assertEqual(
            run.record_argv('/r.py', '/m', '/w', ['ls']),
            ['python3', '-I', '-B', '/r.py', 'run', '--root', '/m', '--clone', '/w', '--', 'ls'],
        )
        self.assertTrue(issubclass(run.Asked, common.Refused))
        self.assertIsInstance(subprocess.CompletedProcess([], 0), subprocess.CompletedProcess)


if __name__ == '__main__':
    unittest.main()
```

### `workspace/scripts/tests/test_workbranch_push.py` (novo, 416 linhas)

```python
"""Unit tests of scripts/workbranch/leave.py, push.py, hooks.py and link.py, in-process so the coverage gate measures
them.

git and the git flow are stood in for (workbranch_fake.FakeGit and FakeFlow, subprocess.run patched for the secret
scan), so they run where git is not installed. The refusals are the point: a force push, another branch in a session,
a permanent branch, a local env file, a scanner that did not run. Names are invented (billing-api).
"""

import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from unittest import mock

import workbranch_fake as fake
from workbranch import common, hooks, leave, link, push

PATH = '/work/2026-12-10-total/billing-api'
BRANCH = 'feat/total'


class Base(unittest.TestCase):
    """A fake git with a recorded work branch at PATH, and a fake git flow that types feat/ as a work branch."""

    def setUp(self):
        """The fakes, installed for the test."""
        self.git = fake.FakeGit().install(self)
        self.flow = fake.FakeFlow().install(self)
        self.flow.on('type', out='feat')
        self.git.record(PATH, BRANCH, base='developer')

    def scanner(self, result):
        """Patches the subprocess.run of leave (the secret scan) with result, returned or raised."""
        patcher = mock.patch.object(leave.subprocess, 'run')
        run = patcher.start()
        self.addCleanup(patcher.stop)
        if isinstance(result, BaseException):
            run.side_effect = result
        else:
            run.return_value = result
        return run


class TestLeave(Base):
    """What may not leave: the env files and the secret scan, on the commits the remote lacks."""

    def remote(self, *shas, code=0):
        """The remote holds these shas (ls-remote), each known locally."""
        lines = ''.join(f'{sha}\trefs/heads/x{i}\n' for i, sha in enumerate(shas))
        self.git.on('ls-remote', out=lines, code=code)
        self.git.on('rev-parse', out=fake.SHA_C)

    def test_nothing_to_judge(self):
        """No check, or a deletion (zero sha): nothing to say."""
        self.assertEqual(leave.check(PATH, 'origin', fake.SHA_A, []), [])
        self.assertEqual(leave.check(PATH, 'origin', fake.ZERO), [])

    def test_an_unknown_check_is_a_usage_error(self):
        """Only env-files and secrets."""
        with self.assertRaisesRegex(common.Usage, 'not a check'):
            leave.check(PATH, 'origin', fake.SHA_A, ['lint'])

    def test_an_unreadable_remote_lets_nothing_leave(self):
        """ls-remote failing is a problem."""
        self.remote(code=128)
        self.assertEqual(leave.check(PATH, 'origin', fake.SHA_A), ['the remote cannot be read to know what is '
                                                                    'already there'])  # fmt: skip

    def test_remote_known_keeps_the_local_commits_once(self):
        """A sha the path lacks, an empty line and a repeat are left out."""
        self.git.on('ls-remote', out=f'{fake.SHA_A}\trefs/heads/a\n{fake.SHA_A}\trefs/heads/b\n\n{fake.SHA_B}\tx\n')
        self.git.on('rev-parse', out=fake.SHA_A)
        self.git.on('rev-parse', '-q', '--verify', f'{fake.SHA_B}^{{commit}}', code=1)
        self.assertEqual(leave.remote_known(PATH, 'origin'), [fake.SHA_A])

    def test_commits_that_cannot_be_read(self):
        """rev-list failing is a problem."""
        self.remote(fake.SHA_C)
        self.git.on('rev-list', code=128)
        self.assertEqual(leave.check(PATH, 'origin', fake.SHA_A), [f'the commits of {fake.SHA_A[:12]} cannot be read'])

    def test_nothing_new_leaves_freely(self):
        """No commit the remote lacks: no scan at all."""
        self.remote()
        self.git.on('rev-list', out='0\n')
        run = self.scanner(fake.completed(1))
        self.assertEqual(leave.check(PATH, 'origin', fake.SHA_A, scanner=['scan']), [])
        run.assert_not_called()

    def test_an_env_file_is_refused(self):
        """A .env or local.settings.json at any depth; a look-alike is not."""
        self.remote(fake.SHA_C)
        self.git.on('rev-list', out='2\n')
        self.git.on('-c', out='src/app.py\n.env\napi/local.settings.json\n.env.example\n')
        problems = leave.check(PATH, 'origin', fake.SHA_A, ['env-files'])
        self.assertEqual(len(problems), 1)
        self.assertIn('.env, api/local.settings.json', problems[0])
        args = self.git.called('-c')[0]
        self.assertIn('--not', args)
        self.assertIn(fake.SHA_C, args)

    def test_the_secret_scan_outcomes(self):
        """0 clean, 1 a secret, anything else or no scanner or an error: the scan did not run."""
        self.remote()
        self.git.on('rev-list', out='1\n')
        self.git.on('-c', out='src/app.py\n')
        run = self.scanner(fake.completed(0))
        self.assertEqual(leave.check(PATH, 'origin', fake.SHA_A, scanner=['scan']), [])
        self.assertEqual(run.call_args.args[0], ['scan', PATH, fake.SHA_A])
        self.scanner(fake.completed(1, 'Finding: key', ''))
        self.assertIn('a secret in the commits', leave.check(PATH, 'origin', fake.SHA_A, scanner=['scan'])[0])
        self.assertEqual(len(leave.check(PATH, 'origin', fake.SHA_A, ['secrets'], ['scan'])), 1)
        self.assertEqual(self.git.called('-c')[-1][0], '-c')
        self.scanner(fake.completed(3, '', ''))
        self.assertEqual(leave.check(PATH, 'origin', fake.SHA_A, scanner=['scan']),
                         ['the secret scan did not run (exit 3)'])  # fmt: skip
        self.scanner(OSError('missing'))
        self.assertIn('did not run (missing)', leave.check(PATH, 'origin', fake.SHA_A, scanner=['scan'])[0])
        self.assertEqual(leave.check(PATH, 'origin', fake.SHA_A, scanner=None),
                         ['the secret scan did not run: no scanner command was given'])  # fmt: skip


class TestPush(Base):
    """push.push: only the recorded work branch, never forced, what leaves judged first."""

    def setUp(self):
        """HEAD on the branch at SHA_B; leave.check passes unless a test says otherwise."""
        super().setUp()
        self.git.on('symbolic-ref', out=f'{BRANCH}\n')
        self.git.on('rev-parse', out=fake.SHA_B)
        patcher = mock.patch.object(leave, 'check', return_value=[])
        self.check = patcher.start()
        self.addCleanup(patcher.stop)

    def test_a_new_branch_is_pushed_and_recorded(self):
        """The remote has none: a plain push of HEAD to the same name, pushed= recorded."""
        self.git.on('ls-remote', out='')
        self.assertEqual(push.push(PATH, 'origin', '/f.py'), fake.SHA_B)
        self.assertEqual(self.git.called('push')[0], ('push', '-q', 'origin', f'HEAD:refs/heads/{BRANCH}'))
        self.assertEqual(self.git.config[PATH][f'branch.{BRANCH}.pushed'], fake.SHA_B)
        self.assertEqual(self.check.call_args.args[3], list(leave.CHECKS))

    def test_a_permanent_or_untyped_branch_never_leaves(self):
        """The git flow types it permanent, or gives it no type."""
        self.flow.on('type', out='permanent')
        with self.assertRaisesRegex(common.Refused, 'not a work branch of the flow'):
            push.push(PATH, 'origin', '/f.py')
        self.flow.on('type', code=1)
        with self.assertRaisesRegex(common.Refused, 'not a work branch of the flow'):
            push.push(PATH, 'origin', '/f.py')
        self.assertEqual(self.git.called('push'), [])

    def test_head_elsewhere_or_no_commit(self):
        """HEAD on another branch, or the branch with no commit."""
        self.git.on('symbolic-ref', out='other\n')
        with self.assertRaisesRegex(common.Refused, 'HEAD is not on feat/total'):
            push.push(PATH, 'origin', '/f.py')
        self.git.on('symbolic-ref', out=f'{BRANCH}\n')
        self.git.on('rev-parse', code=128)
        with self.assertRaisesRegex(common.Refused, 'has no commit'):
            push.push(PATH, 'origin', '/f.py')

    def test_an_unreadable_remote(self):
        """ls-remote failing: nothing pushed."""
        self.git.on('ls-remote', code=128)
        with self.assertRaisesRegex(common.Refused, 'cannot be read'):
            push.push(PATH, 'origin', '/f.py')

    def test_the_remote_ahead_is_fetched_first(self):
        """The remote holds a commit this path lacks."""
        self.git.on('ls-remote', out=f'{fake.SHA_A}\trefs/heads/{BRANCH}\n')
        self.git.on('rev-parse', '-q', '--verify', f'{fake.SHA_A}^{{commit}}', code=1)
        with self.assertRaisesRegex(common.Refused, 'lacks .*fetch'):
            push.push(PATH, 'origin', '/f.py')

    def test_a_force_push_is_refused_with_the_commands_of_a_person(self):
        """The remote's commit is known but not under HEAD: a rewrite, refused, never pushed."""
        self.git.on('ls-remote', out=f'other\trefs/heads/feat/other\n{fake.SHA_A}\trefs/heads/{BRANCH}\n')
        self.git.on('merge-base', code=1)
        with self.assertRaises(common.Refused) as caught:
            push.push(PATH, 'origin', '/f.py')
        text = str(caught.exception)
        self.assertIn('that is a force push', text)
        self.assertIn(f'--force-with-lease=refs/heads/{BRANCH}:{fake.SHA_A}', text)
        self.assertIn('outside Claude Code', text)
        self.assertEqual(self.git.called('push'), [])

    def test_a_fast_forward_is_pushed(self):
        """The remote's commit is under HEAD: pushed."""
        self.git.on('ls-remote', out=f'{fake.SHA_A}\trefs/heads/{BRANCH}\n')
        self.assertEqual(push.push(PATH, 'origin', '/f.py'), fake.SHA_B)

    def test_what_leaves_is_refused(self):
        """leave.check's problems stop the push; the record's checks and scanner are given."""
        self.git.config[PATH][f'branch.{BRANCH}.leave'] = '["secrets"]'
        self.git.on('ls-remote', out='')
        self.check.return_value = ['these commits carry a local env file: .env']
        with self.assertRaisesRegex(common.Refused, 'env file.*\nNOT pushed'):
            push.push(PATH, 'origin', '/f.py')
        self.assertEqual(self.check.call_args.args[3], ['secrets'])

    def test_git_refuses_the_push(self):
        """The push itself fails: its message and what to do."""
        self.git.on('ls-remote', out='')
        self.git.on('push', code=1, err='remote: hook declined')
        with self.assertRaisesRegex(common.Refused, 'hook declined\nNOT pushed'):
            push.push(PATH, 'origin', '/f.py')
        self.assertNotIn(f'branch.{BRANCH}.pushed', self.git.config[PATH])

    def test_remote_sha_reads_only_the_branch(self):
        """Another ref of the answer is not the branch."""
        self.git.on('ls-remote', out=f'{fake.SHA_A}\trefs/heads/feat/totals\n')
        self.assertIsNone(push.remote_sha(PATH, 'origin', BRANCH))


class TestHooks(Base):
    """The hooks: install, pre-commit, post-* and pre-push."""

    def test_install_writes_the_hooks_and_the_hooks_path(self):
        """Each hook execs the command; core.hooksPath set once in the path's own config file."""
        gitdir = tempfile.mkdtemp(prefix='workbranch-hooks-')
        self.addCleanup(shutil.rmtree, gitdir, True)
        self.git.on('rev-parse', '--absolute-git-dir', out=gitdir + '\n')
        folder = hooks.install(PATH, ['python3', '/s/work branch.py', 'hook'])
        self.assertEqual(folder, os.path.join(gitdir, 'hooks'))
        for name in hooks.HOOKS:
            target = os.path.join(folder, name)
            with open(target, encoding='utf-8') as handle:
                text = handle.read()
            self.assertIn(f"exec python3 '/s/work branch.py' hook {name} ", text)
            self.assertTrue(os.stat(target).st_mode & stat.S_IXUSR)
        replace = self.git.called('config', '--file')
        self.assertEqual(replace[-1][-2:], ('core.hooksPath', folder))
        self.git.on('config', '--file', out=folder + '\n')
        count = len(self.git.called('config', '--file'))
        hooks.install(PATH, ['hook'])
        self.assertEqual(len(self.git.called('config', '--file')), count + 1)

    def test_install_refuses_an_empty_command(self):
        """No command, or an empty word."""
        with self.assertRaises(common.Usage):
            hooks.install(PATH, [])
        with self.assertRaises(common.Usage):
            hooks.install(PATH, ['python3', ''])

    def test_install_never_writes_against_the_current_directory(self):
        """No git dir, or a relative one: refused, nothing written where the test runs."""
        cwd = tempfile.mkdtemp(prefix='workbranch-cwd-')
        self.addCleanup(shutil.rmtree, cwd, True)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(cwd)
        for answer in ({'code': 128}, {'out': '\n'}, {'out': '.git\n'}):
            self.git.on('rev-parse', '--absolute-git-dir', **answer)
            with self.assertRaisesRegex(common.Refused, 'no git dir for its hooks'):
                hooks.install(PATH, ['hook'])
        self.assertEqual(os.listdir(cwd), [])

    def test_rebasing(self):
        """The head-name of a rebase in progress (relative or absolute git path), or None."""
        top = tempfile.mkdtemp(prefix='workbranch-rebase-')
        self.addCleanup(shutil.rmtree, top, True)
        fake.write(os.path.join(top, '.git', 'rebase-merge', 'head-name'), f'refs/heads/{BRANCH}\n')
        self.git.on('rev-parse', '--git-path', 'rebase-merge/head-name', out='.git/rebase-merge/head-name\n')
        self.git.on('rev-parse', '--git-path', 'rebase-apply/head-name', out='/nowhere/head-name\n')
        self.assertEqual(hooks.rebasing(top), f'refs/heads/{BRANCH}')
        self.git.on('rev-parse', '--git-path', 'rebase-merge/head-name', out='/nowhere/x\n')
        self.assertIsNone(hooks.rebasing(top))

    def test_pre_commit_without_locks_allows(self):
        """No locks: no question asked."""
        hooks.pre_commit(PATH, '/f.py', False)
        self.assertEqual(self.git.calls, [])

    def test_pre_commit_with_locks(self):
        """Only the own branch, with a base, and the git flow's check-commit."""
        self.git.on('symbolic-ref', out=f'refs/heads/{BRANCH}\n')
        hooks.pre_commit(PATH, '/f.py', True)
        self.assertEqual(self.flow.calls[-1], ('check-commit', '--repo', PATH, BRANCH, 'developer'))
        self.flow.on('check-commit', code=1, why='developer is locked')
        with self.assertRaisesRegex(common.Refused, 'developer is locked'):
            hooks.pre_commit(PATH, '/f.py', True)

    def test_pre_commit_refuses_another_branch_in_a_session(self):
        """Another branch, or a detached HEAD with no rebase."""
        self.git.on('symbolic-ref', out='refs/heads/developer\n')
        with self.assertRaisesRegex(common.Refused, 'never on developer'):
            hooks.pre_commit(PATH, '/f.py', True)
        self.git.on('symbolic-ref', code=1)
        with mock.patch.object(hooks, 'rebasing', return_value=None):
            with self.assertRaisesRegex(common.Refused, 'never on a detached HEAD'):
                hooks.pre_commit(PATH, '/f.py', True)
        with mock.patch.object(hooks, 'rebasing', return_value=f'refs/heads/{BRANCH}'):
            hooks.pre_commit(PATH, '/f.py', True)
        with mock.patch.object(hooks, 'rebasing', return_value='odd'):
            with self.assertRaisesRegex(common.Refused, 'never on odd'):
                hooks.pre_commit(PATH, '/f.py', True)

    def test_pre_commit_with_no_base(self):
        """A branch with no recorded base is no work branch made by open."""
        self.git.record('/plain', 'feat/x')
        with self.assertRaisesRegex(common.Refused, 'records no base'):
            hooks.pre_commit('/plain', '/f.py', True)

    def test_post_pushes_or_skips(self):
        """An amend's post-rewrite and a detached HEAD skip; a commit inside a rebase skips; else it pushes."""
        self.assertIsNone(hooks.post(PATH, 'origin', '/f.py', 'amend'))
        self.git.on('symbolic-ref', code=1)
        self.assertIsNone(hooks.post(PATH, 'origin', '/f.py'))
        self.git.on('symbolic-ref', out=f'refs/heads/{BRANCH}\n')
        with mock.patch.object(hooks, 'rebasing', return_value='refs/heads/x'):
            self.assertIsNone(hooks.post(PATH, 'origin', '/f.py'))
            with mock.patch.object(push, 'push', return_value=fake.SHA_B):
                self.assertEqual(hooks.post(PATH, 'origin', '/f.py', 'rebase'), f'pushed {BRANCH} {fake.SHA_B[:12]}')
        with mock.patch.object(hooks, 'rebasing', return_value=None):
            with mock.patch.object(push, 'push', side_effect=common.Refused('NOT pushed')):
                self.assertEqual(hooks.post(PATH, 'origin', '/f.py'), 'NOT pushed')

    def test_pre_push_refuses_a_malformed_line(self):
        """A ref line of git is four words."""
        with self.assertRaisesRegex(common.Refused, 'is not'):
            hooks.pre_push(PATH, 'origin', ['refs/heads/x abc'], '/f.py', True)

    def test_pre_push_asks_the_flow_then_judges_what_leaves(self):
        """Each ref to check-push (--locks in a session), then leave.check with the record's checks."""
        line = f'refs/heads/{BRANCH} {fake.SHA_B} refs/heads/{BRANCH} {fake.ZERO}'
        with mock.patch.object(leave, 'check', return_value=[]) as check:
            hooks.pre_push(PATH, 'origin', [line, ''], '/f.py', True)
        self.assertEqual(self.flow.calls[-1][:4], ('check-push', '--repo', PATH, '--locks'))
        self.assertEqual(check.call_args.args[:4], (PATH, 'origin', fake.SHA_B, list(leave.CHECKS)))
        with mock.patch.object(leave, 'check', return_value=['a secret', 'an env file']):
            with self.assertRaisesRegex(common.Refused, 'a secret\nan env file'):
                hooks.pre_push(PATH, 'origin', [line], '/f.py', False)

    def test_pre_push_refuses_a_force_or_another_branch(self):
        """The flow's refusal stops the push before what leaves is judged."""
        self.flow.on('check-push', code=1, why='a force push is never allowed')
        line = f'refs/heads/{BRANCH} {fake.SHA_B} refs/heads/developer {fake.SHA_A}'
        with mock.patch.object(leave, 'check') as check:
            with self.assertRaisesRegex(common.Refused, 'a force push'):
                hooks.pre_push(PATH, 'origin', [line], '/f.py', True)
        check.assert_not_called()

    def test_pre_push_of_no_work_branch(self):
        """With locks, refused; without, every check of what leaves still runs."""
        self.git.on('for-each-ref', code=128, path='/plain')
        line = f'refs/heads/x {fake.SHA_B} refs/heads/x {fake.ZERO}'
        with self.assertRaises(common.Refused):
            hooks.pre_push('/plain', 'origin', [line], '/f.py', True)
        with mock.patch.object(leave, 'check', return_value=[]) as check:
            hooks.pre_push('/plain', 'origin', [line], '/f.py', False)
        self.assertEqual(self.flow.calls[-1][3], '-')
        self.assertEqual(check.call_args.args[3:], (list(leave.CHECKS), None))


class TestLink(unittest.TestCase):
    """link: the request a work folder records."""

    def setUp(self):
        """A folder of works with two works."""
        self.works = os.path.realpath(tempfile.mkdtemp(prefix='workbranch-link-'))
        self.addCleanup(shutil.rmtree, self.works, True)
        self.one = os.path.join(self.works, '2026-12-10-one')
        self.two = os.path.join(self.works, '2026-12-10-two')
        os.makedirs(self.one)
        os.makedirs(self.two)
        fake.write(os.path.join(self.works, 'a-file'), 'x')

    def test_record_and_recorded(self):
        """The first line; an empty file or none is no record; with a prefix, only <prefix>/<a file name>."""
        self.assertIsNone(link.recorded(self.one))
        fake.write(os.path.join(self.one, '.request'), '\n')
        self.assertIsNone(link.recorded(self.one))
        path = link.record(self.one, 'custom/requests/doing/total.md')
        self.assertEqual(path, os.path.join(self.one, '.request'))
        self.assertEqual(link.recorded(self.one), 'custom/requests/doing/total.md')
        self.assertEqual(link.recorded(self.one, 'custom/requests/doing/'), 'custom/requests/doing/total.md')
        self.assertIsNone(link.recorded(self.one, 'custom/requests/to-do'))
        link.record(self.one, 'custom/requests/doing/sub/total.md')
        self.assertIsNone(link.recorded(self.one, 'custom/requests/doing'))

    def test_recording_and_check(self):
        """One request, one work: another work recording it, or this work recording another one, refused."""
        self.assertEqual(link.recording(os.path.join(self.works, 'none'), 'x'), [])
        link.record(self.two, 'custom/requests/doing/total.md')
        self.assertEqual(link.recording(self.works, 'custom/requests/doing/total.md'), ['2026-12-10-two'])
        with self.assertRaisesRegex(common.Refused, 'in progress in'):
            link.check(self.one, 'custom/requests/doing/total.md', self.works)
        link.check(self.two, 'custom/requests/doing/total.md', self.works)
        with self.assertRaisesRegex(common.Refused, 'records another request'):
            link.check(self.two, 'custom/requests/doing/other.md', self.works, 'custom/requests/doing')

    def test_stale(self):
        """The doing files no work records; a dot file or a folder is none; no folder, none."""
        doing = os.path.join(self.works, 'doing')
        self.assertEqual(link.stale(self.works, doing, 'custom/requests/doing'), [])
        fake.write(os.path.join(doing, 'total.md'))
        fake.write(os.path.join(doing, 'other.md'))
        fake.write(os.path.join(doing, '.keep'))
        os.makedirs(os.path.join(doing, 'sub'))
        link.record(self.one, 'custom/requests/doing/total.md')
        self.assertEqual(link.stale(self.works, doing, 'custom/requests/doing/'), ['custom/requests/doing/other.md'])


class TestScanTimeout(Base):
    """The secret scan that hangs did not run."""

    def test_timeout(self):
        """A timeout is the scan not run."""
        self.scanner(subprocess.TimeoutExpired('scan', 1))
        self.assertIn('did not run', leave.scan(PATH, [fake.SHA_A], ['scan']))


if __name__ == '__main__':
    unittest.main()
```

### `workspace/scripts/tests/test_workbranch_requests.py` (novo, 422 linhas)

```python
"""Unit tests of scripts/workbranch/requests.py and settings.py, and of the scratch destination of hooks.py and the
other remote of leave.py, in-process so the coverage gate measures them.

git and index.py are stood in for (workbranch_fake.FakeGit; transition.index_run patched by a table of index.py's
answers); the files of the work branch path are real, under a temporary folder. Names are invented (billing-api).
"""

import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

import workbranch_fake as fake
from workbranch import common, hooks, leave, requests, settings, transition

HEAD = fake.SHA_A
PARENT = fake.SHA_B
TREE = fake.SHA_C
PROBE = fake.SHA_D


def item(status, name='total', kind='request', **extra):
    """An item of index.py show --json, its path relative to the folder above the data root maintainers/."""
    found = {'kind': kind, 'name': name, 'status': status, 'path': f'maintainers/{kind}s/{status}/{name}.md'}
    found.update(extra)
    return found


class Index:
    """A stand-in of transition.index_run: answers by the first word of index.py's command (after the global
    options), with (code, stdout, stderr) or a callable of the argv; calls keeps each argv."""

    def __init__(self, case):
        """No answer yet; patched for the case."""
        self.answers = {}
        self.calls = []
        patcher = mock.patch.object(transition, 'index_run', side_effect=self)
        patcher.start()
        case.addCleanup(patcher.stop)

    def on(self, word, code=0, out='', err='', answer=None):
        """Answers the command word."""
        self.answers[word] = answer or (lambda *args: (code, out, err))
        return self

    def __call__(self, index_py, data, *args):
        """The CompletedProcess of the answer to the first command word known."""
        self.calls.append(args)
        for word in args:
            if word in self.answers:
                code, out, err = self.answers[word](*args)
                return fake.completed(code, out, err)
        return fake.completed(0)


class Base(unittest.TestCase):
    """A temporary work branch path holding the data root maintainers/ with its requests index, a fake git, an
    index.py stand-in."""

    def setUp(self):
        """The path, the files, the fakes."""
        self.path = os.path.realpath(tempfile.mkdtemp(prefix='workbranch-requests-'))
        self.addCleanup(shutil.rmtree, self.path, True)
        self.data = os.path.join(self.path, 'maintainers')
        fake.write(os.path.join(self.data, 'requests', 'index.json'), '{}\n')
        fake.write(os.path.join(self.data, 'requests', 'doing', 'total.md'), '# total\n')
        self.git = fake.FakeGit().install(self)
        self.index = Index(self)
        self.said = []

    def shown(self, found):
        """index.py show answers this item."""
        self.index.on('show', out=json.dumps({'item': found}))


class TestShowAndChecks(Base):
    """show, not_on_remote and the checks of start, put back and drop on a copy of the remote's data root."""

    def test_show(self):
        """The item; index.py's refusal with its code and message; no item in its output."""
        self.shown(item('doing'))
        self.assertEqual(requests.show('/i.py', self.data, 'request:total', ['--self-repo', 'x'])[1]['status'],
                         'doing')  # fmt: skip
        self.assertEqual(self.index.calls[-1], ('--self-repo', 'x', 'show', 'request:total', '--json'))
        self.index.on('show', code=2, err='error: not found: total')
        self.assertEqual(requests.show('/i.py', self.data, 'request:total'), (2, None, 'not found: total'))
        self.index.on('show', out='not json')
        self.assertEqual(requests.show('/i.py', self.data, 'request:total')[0], 1)

    def test_not_on_remote(self):
        """A file not committed, one committed here only, one nowhere: each says how to take it there."""
        fake.write(os.path.join(self.data, 'requests', 'to-do', 'total.md'), '# total\n')
        self.git.on('status', '--porcelain', out='?? maintainers/requests/to-do/total.md\n')
        self.assertIn('is not committed', requests.not_on_remote(self.path, 'maintainers', 'total', 'origin/dev'))
        self.git.on('status', '--porcelain', out='')
        self.assertIn('committed here only', requests.not_on_remote(self.path, 'maintainers', 'total', 'origin/dev'))
        self.git.on('cat-file', code=1)
        self.assertIn('is not in the index of origin/dev',
                      requests.not_on_remote(self.path, 'maintainers', 'total', 'origin/dev'))  # fmt: skip

    def start(self):
        """start_problems on the copy, the warnings collected."""
        return requests.start_problems('/i.py', self.data, 'total', repo=self.path, data_rel='maintainers',
                                       where='origin/developer', run_command='/caw-request',
                                       say=self.said.append)  # fmt: skip

    def test_start_problems(self):
        """Not found, unreadable, each status, and eligible with its warnings."""
        self.index.on('show', code=2, err='error: not found')
        self.git.on('cat-file', code=1)
        self.assertIn('is not in the index of origin/developer', self.start()[0])
        self.index.on('show', code=1, err='refused: broken')
        self.assertEqual(self.start(), ['the index of origin/developer cannot be read: broken'])
        for status, part in (('doing', 'in progress (/caw-request total'), ('dev', 'it was merged'),
                             ('archived', 'in the archive')):  # fmt: skip
            self.shown(item(status))
            self.assertIn(part, self.start()[0])
        self.shown(item('to-do'))
        self.index.on('eligible', out='warning: request:old is suggested first\n')
        self.assertEqual(self.start(), [])
        self.assertEqual(self.said, ['warning: request:old is suggested first'])
        self.index.on('eligible', code=1, out='warning: w\nnot eligible: ready is false\n')
        self.assertEqual(self.start(), ['not eligible: ready is false'])
        self.index.on('eligible', code=1)
        self.assertEqual(self.start(), ['not eligible'])

    def test_a_start_held_by_the_person_s_decision(self):
        """Eligible exit 3: a problem naming the reasons, unless anyway; held_by_decision and accepted_line."""
        self.shown(item('to-do'))
        self.index.on('eligible', code=3, out='ask: request:total: required b is doing\n')
        self.assertEqual(self.start(), ["request:total starts only with the person's decision: required b is doing; "
                                        '/caw-request asks it (start --start-anyway)'])  # fmt: skip
        found = requests.start_problems('/i.py', self.data, 'total', repo=self.path, data_rel='maintainers',
                                        where='origin/developer', run_command='/caw-request', anyway=True)  # fmt: skip
        self.assertEqual(found, [])
        held = requests.held_by_decision('total', '', person='owner', run_command='/r', hint='open')
        self.assertEqual(held, "request:total starts only with the owner's decision: ; /r asks it (open "
                               '--start-anyway)')  # fmt: skip
        self.assertEqual(requests.accepted_line('moved\naccepted: a; b\n'),
                         "- started by the person's decision, out of: a; b")  # fmt: skip
        self.assertEqual(requests.accepted_line('moved\n'), '')
        self.assertEqual(requests.with_line('', 'x'), 'x')
        self.assertEqual(requests.with_line('a', ''), 'a')
        self.assertEqual(requests.with_line('a', 'x'), 'a\nx')

    def test_put_back_problems(self):
        """Doing passes; another status or an unknown name is a problem."""
        self.shown(item('doing'))
        self.assertEqual(requests.put_back_problems('/i.py', self.data, 'total', where='origin/developer'), [])
        self.shown(item('to-do'))
        self.assertIn('not doing', requests.put_back_problems('/i.py', self.data, 'total', where='o/d')[0])
        self.index.on('show', code=2, err='error: not found')
        self.assertIn('cannot be put back', requests.put_back_problems('/i.py', self.data, 'total', where='o/d')[0])

    def test_drop_problems(self):
        """A request in to-do and a plan in planning pass; each other case names why."""

        def drop(spec='total'):
            """drop_problems of spec."""
            return requests.drop_problems('/i.py', self.data, spec, where='origin/developer', close_hint='wb close',
                                          archive_command='wb archive')  # fmt: skip

        self.shown(item('to-do'))
        self.assertEqual(drop(), [])
        self.shown(item('planning', kind='plan'))
        self.assertEqual(drop('plan:total'), [])
        for found, part in ((item('doing'), 'wb close <work> --discard'), (item('qa'), 'already entered qa'),
                            (item('promoted', kind='plan'), 'by wb archive'),
                            (item('dropped'), 'in the archive already')):  # fmt: skip
            self.shown(found)
            self.assertIn(part, drop()[0])
        self.index.on('show', code=2, err='error: not found')
        self.assertIn('cannot be dropped: not found (the index of origin/developer)', drop()[0])

    def test_move_operation(self):
        """The items, the move, the shape; a refusal of index.py raised."""
        operation = requests.move_operation('/i.py', self.data, 'request:total', 'doing', ['--self-repo', 'x'])
        move = transition.Move('t')
        operation(move)
        self.assertEqual((move.items, move.shape), (['request:total'], ['request:total', '--to', 'doing']))
        self.assertEqual(self.index.calls[-1], ('--self-repo', 'x', 'move', 'request:total', 'doing'))
        self.index.on('move', code=1, err='refused: not eligible')
        with self.assertRaisesRegex(common.Refused, 'index move request:total doing refused: not eligible'):
            operation(transition.Move('t'))
        self.index.on('move', out='moved\naccepted: required b is doing\n')
        operation = requests.move_operation('/i.py', self.data, 'request:total', 'doing', [], anyway=True)
        move = transition.Move('t', '- in progress on the branch feat/total')
        operation(move)
        self.assertEqual(self.index.calls[-1], ('move', 'request:total', 'doing', '--start-anyway'))
        self.assertEqual(move.body, "- in progress on the branch feat/total\n- started by the person's decision, out "
                                    'of: required b is doing')  # fmt: skip

    def test_small_helpers(self):
        """repos_with, recorded_sha, in_repo."""
        found = item('doing', repos=[{'name': 'b', 'sha': 'x'}, {'name': 'a', 'sha': 'y'}, 'junk'])
        self.assertEqual(json.loads(requests.repos_with(found, 'a', HEAD)), [{'name': 'a', 'sha': HEAD},
                                                                            {'name': 'b', 'sha': 'x'}])  # fmt: skip
        self.assertEqual(requests.recorded_sha(found, 'b'), 'x')
        self.assertEqual(requests.recorded_sha(found, 'c'), '')
        self.assertEqual(requests.in_repo('maintainers', 'maintainers/requests/x.md'), 'maintainers/requests/x.md')
        self.assertEqual(requests.in_repo('a/maintainers', 'maintainers/r/x.md'), 'a/maintainers/r/x.md')
        self.assertEqual(requests.in_repo('.', 'custom/requests/x.md'), 'requests/x.md')


class TestMergedInBranch(Base):
    """merged_in_branch: the refusals before anything is written, the move and its commit, already."""

    def setUp(self):
        """A clean path on HEAD whose request total is in doing and committed."""
        super().setUp()
        self.shown(item('doing'))
        self.git.on('rev-parse', '-q', '--verify', 'HEAD^{commit}', out=HEAD + '\n')
        self.git.on('rev-parse', '-q', '--verify', 'HEAD^^{commit}', out=PARENT + '\n')
        self.git.on('write-tree', out=TREE + '\n')
        self.git.on('rev-parse', 'HEAD^{tree}', out=fake.SHA_B + '\n')
        self.git.on('commit-tree', out=PROBE + '\n')
        self.git.on('log', '-1', out='feat: total\n')

    def merged(self, data_rel='maintainers', marker=False):
        """merged_in_branch of total into developer."""
        return requests.merged_in_branch(self.path, data_rel, '/i.py', 'total', 'billing-api', 'developer',
                                         index_args=['--self-repo', 'billing-api'], agent_marker=marker)  # fmt: skip

    def test_refusals_before_anything_is_written(self):
        """No index, index.py refusing, a status not mergeable, the file missing, other changes, not tracked."""
        with self.assertRaisesRegex(common.Refused, 'has no index of requests/'):
            self.merged('nowhere')
        self.index.on('show', code=2, err='error: not found: total')
        with self.assertRaisesRegex(common.Refused, 'request:total: not found: total; nothing was changed'):
            self.merged()
        self.shown(item('qa'))
        with self.assertRaisesRegex(common.Refused, 'is qa: merged records a request in to-do, doing or dev'):
            self.merged()
        self.shown(item('to-do'))
        with self.assertRaisesRegex(common.Refused, 'to-do/total.md not found'):
            self.merged()
        self.shown(item('doing'))
        self.git.on('status', '--porcelain', '--untracked-files=all',
                    out=' M maintainers/requests/doing/total.md\n?? notes.md\n')  # fmt: skip
        with self.assertRaisesRegex(common.Refused, r'changes not committed besides \S+ \(\?\? notes.md\)'):
            self.merged()
        self.git.on('status', '--porcelain', '--untracked-files=all', out='')
        self.git.on('ls-files', code=1)
        with self.assertRaisesRegex(common.Refused, 'is not committed'):
            self.merged()
        self.assertNotIn('move', [call[2] for call in self.index.calls if len(call) > 2])

    def test_the_move_and_its_commit(self):
        """Moved to dev, repos set, staged, the probe checked by shape, committed with the Execution block line."""
        self.git.on('rev-parse', '-q', '--verify', ':maintainers/requests/dev/total.md', out='blob-new\n')
        self.git.on('commit', '-q', out='pushed feat/total\n')
        result = self.merged(marker=True)
        self.assertFalse(result['already'])
        self.assertEqual(result['to'], 'maintainers/requests/dev/total.md')
        self.assertEqual(result['output'], 'pushed feat/total')
        words = [call[2] for call in self.index.calls]
        self.assertEqual(words, ['show', 'move', 'set', 'shape'])
        self.assertEqual(self.index.calls[-1][3:], (PROBE, 'request:total', '--to', 'dev', '--set', 'repos',
                                                    '--edited'))  # fmt: skip
        message = self.git.called('commit', '-q', '-m')[-1][3]
        self.assertIn('chore(requests): merged total into developer\n\n- billing-api at aaaaaaaaaaaa', message)
        self.assertIn('- the Execution block of the merge', message)
        self.assertTrue(message.endswith(transition.MARKER))

    def test_already_and_nothing_new(self):
        """In dev with its own commit on top: already; the tree unchanged: already at HEAD."""
        self.shown(item('dev', repos=[{'name': 'billing-api', 'sha': PARENT}]))
        self.git.on('log', '-1', out='chore(requests): merged total into developer\n')
        fake.write(os.path.join(self.data, 'requests', 'dev', 'total.md'), '# total\n')
        self.assertEqual(self.merged(), {'already': True, 'sha': PARENT})
        self.git.on('log', '-1', out='feat: other\n')
        self.git.on('rev-parse', 'HEAD^{tree}', out=TREE + '\n')
        self.assertEqual(self.merged(), {'already': True, 'sha': HEAD})
        self.assertNotIn('move', [call[2] for call in self.index.calls])

    def test_refusals_after_the_move_put_it_back(self):
        """index.py refusing the move or the set, git add failing, the shape refusing, the commit failing."""
        moved = os.path.join(self.data, 'requests', 'dev', 'total.md')
        source = os.path.join(self.data, 'requests', 'doing', 'total.md')

        def move(*args):
            """index move: the file to dev/."""
            os.makedirs(os.path.dirname(moved), exist_ok=True)
            os.replace(source, moved)
            return 0, '', ''

        self.index.on('move', code=1, err='refused: no')
        with self.assertRaisesRegex(common.Refused, 'index move request:total dev refused: no'):
            self.merged()
        self.index.on('move', answer=move)
        self.index.on('set', code=1, err='refused: bad repos')
        with self.assertRaisesRegex(common.Refused, 'repos= refused: bad repos'):
            self.merged()
        self.assertTrue(os.path.isfile(source))
        self.assertFalse(os.path.exists(os.path.dirname(moved)))
        self.index.on('set')
        self.git.on('add', code=1, err='index locked')
        with self.assertRaisesRegex(common.Refused, 'index locked; nothing was changed'):
            self.merged()
        self.git.on('add')
        self.index.on('shape', code=1, out='not only the move')
        with self.assertRaisesRegex(common.Refused, 'not only the move\nthe commit of request:total into dev is not'):
            self.merged()
        self.git.on('commit-tree', code=1, err='no tree')
        with self.assertRaisesRegex(common.Refused, 'no tree'):
            self.merged()
        self.git.on('commit-tree', out=PROBE + '\n')
        self.index.on('shape')
        self.git.on('commit', '-q', code=1, err='hook refused')
        with self.assertRaisesRegex(common.Refused, 'hook refused\nthe commit of request:total into dev failed'):
            self.merged()


class TestSettings(unittest.TestCase):
    """copy_language: the language of a settings file into the same file of a path, git-ignored there."""

    def setUp(self):
        """A source settings file and a path, a fake git ignoring the file."""
        self.base = os.path.realpath(tempfile.mkdtemp(prefix='workbranch-settings-'))
        self.addCleanup(shutil.rmtree, self.base, True)
        self.source = fake.write(os.path.join(self.base, 'root.json'), json.dumps({'language': 'Português'}))
        self.path = os.path.join(self.base, 'clone')
        os.makedirs(self.path)
        self.git = fake.FakeGit().install(self)
        self.target = os.path.join(self.path, '.claude', 'settings.local.json')

    def copy(self):
        """copy_language into .claude/settings.local.json of the path."""
        return settings.copy_language(self.source, self.path, '.claude/settings.local.json', label='root.json')

    def test_written_kept_and_never_replaced(self):
        """Written when absent; kept with the other keys; a language there is never replaced."""
        self.assertEqual(self.copy(), 'language: Português (from the root root.json)')
        self.assertEqual(settings.read_object(self.target), {'language': 'Português'})
        fake.write(self.target, json.dumps({'model': 'x'}))
        self.copy()
        self.assertEqual(settings.read_object(self.target), {'model': 'x', 'language': 'Português'})
        fake.write(self.target, json.dumps({'language': 'English'}))
        self.assertIsNone(self.copy())
        self.assertEqual(settings.language_of(self.target), 'English')
        self.assertEqual(settings.language_of(os.path.join(self.base, 'none.json')), '')

    def test_nothing_or_left_as_it_is(self):
        """No language at the source; a file git would commit; .claude no folder; the file not an object; a write
        that fails."""
        fake.write(self.source, json.dumps(['not', 'an object']))
        self.assertIsNone(self.copy())
        fake.write(self.source, json.dumps({'language': 'es'}))
        self.git.on('check-ignore', code=1)
        self.assertIn('git does not ignore', self.copy())
        self.git.on('check-ignore', code=0)
        fake.write(os.path.join(self.path, '.claude'), 'a file')
        self.assertIn('.claude of the clone is not a folder', self.copy())
        os.remove(os.path.join(self.path, '.claude'))
        fake.write(self.target, '[1]')
        self.assertIn('is not a JSON object', self.copy())
        os.remove(self.target)
        with mock.patch.object(settings.os, 'replace', side_effect=OSError('read-only')):
            self.assertIn('was not copied into the clone (read-only)', self.copy())
        self.assertEqual([name for name in os.listdir(os.path.dirname(self.target))], [])


class TestScratch(unittest.TestCase):
    """The scratch destination of a push, and what leaves judged with another remote counted as sent."""

    def setUp(self):
        """A path with a tmp/ folder holding a throwaway repository, a fake git and git flow."""
        self.base = os.path.realpath(tempfile.mkdtemp(prefix='workbranch-scratch-'))
        self.addCleanup(shutil.rmtree, self.base, True)
        self.path = os.path.join(self.base, 'clone')
        self.scratch = os.path.join(self.path, 'tmp', 'throwaway.git')
        os.makedirs(self.scratch)
        self.git = fake.FakeGit().install(self)
        self.flow = fake.FakeFlow().install(self)
        self.git.record(self.path, 'feat/total', base='developer')
        self.git.on('remote', out='origin\n')

    def test_scratch(self):
        """An absolute folder strictly inside tmp/ is one; a named remote, a URL, tmp/ itself, a path outside or
        missing are not."""
        self.assertTrue(hooks.scratch(self.path, self.scratch))
        self.assertFalse(hooks.scratch(self.path, 'origin'))
        self.assertFalse(hooks.scratch(self.path, 'https://example.com/x.git'))
        self.assertFalse(hooks.scratch(self.path, os.path.join(self.path, 'tmp')))
        self.assertFalse(hooks.scratch(self.path, self.base))
        self.assertFalse(hooks.scratch(self.path, os.path.join(self.path, 'tmp', 'gone')))
        self.assertFalse(hooks.scratch(self.path, ''))
        self.git.on('remote', out=f'origin\n{self.scratch}\n')
        self.assertFalse(hooks.scratch(self.path, self.scratch))

    def test_pre_push_to_a_scratch_destination(self):
        """Any branch passes (no --locks); a tag or another ref refused in a session; origin's commits sent."""
        line = f'refs/heads/feat/total {fake.SHA_B} refs/heads/main {fake.ZERO}'
        with mock.patch.object(leave, 'check', return_value=[]) as check:
            hooks.pre_push(self.path, self.scratch, [line], '/f.py', True, origin='origin')
        self.assertNotIn('--locks', self.flow.calls[-1])
        self.assertEqual(check.call_args.kwargs['also'], 'origin')
        for ref, part in (('refs/tags/v1', 'never pushes a tag'), ('refs/notes/x', 'a ref outside refs/heads/')):
            with self.assertRaisesRegex(common.Refused, part):
                hooks.pre_push(self.path, self.scratch, [f'x {fake.SHA_B} {ref} {fake.ZERO}'], '/f.py', True)
        with mock.patch.object(leave, 'check', return_value=[]) as check:
            hooks.pre_push(self.path, 'origin', [line], '/f.py', True, origin='origin')
        self.assertIsNone(check.call_args.kwargs['also'])

    def test_leave_counts_the_other_remote_as_sent(self):
        """The commits of also leave the range; an also that cannot be read widens it."""
        self.git.on('ls-remote', 'origin', out=f'{fake.SHA_C}\trefs/heads/developer\n')
        self.git.on('ls-remote', self.scratch, out='')
        self.git.on('rev-parse', out=fake.SHA_C + '\n')
        self.git.on('rev-list', '--count', out='0\n')
        self.assertEqual(leave.check(self.path, self.scratch, fake.SHA_B, [], also='origin'), [])
        self.assertEqual(leave.check(self.path, self.scratch, fake.SHA_B, ['env-files'], also='origin'), [])
        self.assertIn(('rev-list', '--count', fake.SHA_B, '--not', fake.SHA_C), self.git.called('rev-list'))
        self.git.on('ls-remote', 'origin', code=128)
        self.assertEqual(leave.check(self.path, self.scratch, fake.SHA_B, ['env-files'], also='origin'), [])
        self.assertIn(('rev-list', '--count', fake.SHA_B), self.git.called('rev-list'))


if __name__ == '__main__':
    unittest.main()
```

### `workspace/scripts/tests/test_workbranch_transition.py` (novo, 646 linhas)

```python
"""Unit tests of scripts/workbranch/transition.py, in-process so the coverage gate measures them.

git and index.py are stood in for (workbranch_fake.FakeGit; index_run and subprocess.run patched); the files of the
data root are real, under a temporary folder. commit is driven through its steps with its helpers patched one by one,
each refusal checked to roll back; the helpers themselves, rollback above all (only its own paths, never another
file), are tested on their own. Names are invented (billing-api).
"""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

import workbranch_fake as fake
from workbranch import common, transition

BASE = fake.SHA_A
MADE = fake.SHA_B
OTHER = fake.SHA_C


class Repo(unittest.TestCase):
    """A temporary repository folder with a data root custom/ holding requests/index.json, and a fake git."""

    def setUp(self):
        """The folder, its data root and the fake."""
        self.top = os.path.realpath(tempfile.mkdtemp(prefix='workbranch-transition-'))
        self.addCleanup(shutil.rmtree, self.top, True)
        self.data = os.path.join(self.top, 'custom')
        fake.write(os.path.join(self.data, 'requests', 'index.json'), '{}\n')
        fake.write(os.path.join(self.data, 'requests', 'to-do', 'total.md'), '# total\n')
        self.git = fake.FakeGit().install(self)
        self.said = []

    def say(self, line):
        """Collects a line the code says."""
        self.said.append(line)


class TestHelpers(Repo):
    """The small helpers: Move, locate, the trees, the status, index_files."""

    def test_move_message(self):
        """The title, the body, the marker last."""
        move = transition.Move('chore(requests): start total', '- in progress')
        self.assertEqual(move.message(False), 'chore(requests): start total\n\n- in progress')
        self.assertTrue(transition.Move('t').message(True).endswith('\n\n' + transition.MARKER))

    def test_index_run(self):
        """python -I -B index.py --root <data> <args>."""
        with mock.patch.object(transition.subprocess, 'run', return_value=fake.completed(0, 'ok')) as run:
            self.assertEqual(transition.index_run('/i.py', self.data, 'show', 'x').stdout, 'ok')
        self.assertEqual(run.call_args.args[0][1:], ['-I', '-B', '/i.py', '--root', self.data, 'show', 'x'])

    def test_locate(self):
        """The top and the data root relative to it; usage errors for the rest."""
        self.git.on('rev-parse', '--show-toplevel', out=self.top + '\n')
        self.assertEqual(transition.locate(self.top, 'custom'), (self.top, 'custom'))
        self.assertEqual(transition.locate(self.top, self.top), (self.top, '.'))
        with self.assertRaisesRegex(common.Usage, 'not a folder'):
            transition.locate(os.path.join(self.top, 'gone'), 'custom')
        with self.assertRaisesRegex(common.Usage, 'no folder of'):
            transition.locate(self.top, 'missing')
        with self.assertRaisesRegex(common.Usage, 'no folder of'):
            transition.locate(self.top, '/')
        self.git.on('rev-parse', '--show-toplevel', code=128)
        with self.assertRaisesRegex(common.Usage, 'not the top'):
            transition.locate(self.top, 'custom')

    def test_prefix_tree_under_and_index_files(self):
        """The data root '.' and a folder."""
        self.assertEqual((transition.prefix_of('.'), transition.prefix_of('custom')), ('', 'custom/'))
        self.assertEqual(transition.tree_of(BASE, '.'), f'{BASE}^{{tree}}')
        self.assertEqual(transition.tree_of(BASE, 'custom'), f'{BASE}:custom')
        self.assertTrue(transition.under('anything', '.'))
        self.assertFalse(transition.under('src/a.py', 'custom'))
        status = {'custom/requests/index.json': ' M', 'custom/requests/to-do/index.json': '??',
                  'custom/requests/to-do/total.md': ' M', 'src/index.json': ' M'}  # fmt: skip
        self.assertEqual(transition.index_files(status, 'custom'), ['custom/requests/index.json'])

    def test_status_map_and_data_folders(self):
        """The -z status by path; the folders but .git."""
        self.git.on('status', out=' M custom/requests/index.json\0?? custom/new.md\0\0')
        self.assertEqual(transition.status_map(self.top), {'custom/requests/index.json': ' M', 'custom/new.md': '??'})
        os.makedirs(os.path.join(self.data, '.git', 'objects'))
        folders = transition.data_folders(self.data)
        self.assertIn(os.path.join(self.data, 'requests', 'to-do'), folders)
        self.assertNotIn(os.path.join(self.data, '.git'), folders)

    def test_remote_copy(self):
        """No base, no tree there, a copy, and a failed extraction that removes its folder."""
        tmp, copy = transition.remote_copy(self.top, None, 'custom', 'custom')
        self.assertIsNone(copy)
        shutil.rmtree(tmp)
        self.git.on('cat-file', '-t', out='blob')
        tmp, copy = transition.remote_copy(self.top, BASE, 'custom', 'custom')
        self.assertIsNone(copy)
        shutil.rmtree(tmp)
        self.git.on('cat-file', '-t', out='tree')
        self.git.on('read-tree', answer=lambda p, a, s, e: (fake.write(e['GIT_INDEX_FILE'], 'i'), (0, '', ''))[1])
        tmp, copy = transition.remote_copy(self.top, BASE, 'custom', 'custom')
        self.addCleanup(shutil.rmtree, tmp, True)
        self.assertEqual(copy, os.path.join(tmp, 'custom'))
        self.assertTrue(os.path.isdir(copy))
        self.assertFalse(os.path.exists(os.path.join(tmp, '.index')))
        self.git.on('checkout-index', code=1, err='bad')
        made = []
        real = tempfile.mkdtemp

        def mkdtemp(**kwargs):
            """Keeps the folder made."""
            made.append(real(**kwargs))
            return made[-1]

        with mock.patch.object(transition.tempfile, 'mkdtemp', side_effect=mkdtemp):
            with self.assertRaises(common.Refused):
                transition.remote_copy(self.top, BASE, 'custom', 'custom')
        self.assertFalse(os.path.exists(made[0]))

    def test_has_index(self):
        """A collection folder holding index.json at base."""
        self.git.on('ls-tree', code=128)
        self.assertFalse(transition.has_index(self.top, BASE, 'custom'))
        self.git.on('ls-tree', out='plans\nrequests\n')
        self.git.on('cat-file', '-e', code=1)
        self.git.on('cat-file', '-e', f'{BASE}:custom/requests/index.json', code=0)
        self.assertTrue(transition.has_index(self.top, BASE, 'custom'))
        self.git.on('cat-file', '-e', code=1)
        self.assertFalse(transition.has_index(self.top, BASE, '.'))

    def test_head_moved(self):
        """None when HEAD is the branch at want; the reason otherwise."""
        self.git.on('rev-parse', out=BASE)
        self.git.on('symbolic-ref', out='refs/heads/developer')
        self.assertIsNone(transition.head_moved(self.top, 'developer', BASE))
        self.assertIn('HEAD aaaaaaaaaaaa on developer, not bbbbbbbbbbbb', transition.head_moved(self.top, 'developer',
                                                                                              MADE))  # fmt: skip
        self.git.on('symbolic-ref', code=1)
        self.git.on('rev-parse', code=1)
        self.assertIn('HEAD none on a detached HEAD', transition.head_moved(self.top, 'developer', BASE))

    def test_refusal(self):
        """The title, then each line of each problem indented."""
        self.assertEqual(str(transition.refusal('t', ['a\nb', '', 'c'])), 't:\n  a\n  b\n  c')

    def test_fetch(self):
        """A failed fetch is refused, saying nothing was committed."""
        transition.fetch(self.top, 'origin')
        self.git.on('fetch', code=1, err='no network')
        with self.assertRaisesRegex(common.Refused, 'could not fetch origin.*nothing was committed'):
            transition.fetch(self.top, 'origin')

    def test_hook(self):
        """None does nothing; an error of the seam is ignored."""
        transition._hook(None, 'AFTER_CHECKS')
        seen = []
        transition._hook(seen.append, 'AT_PUSH')
        transition._hook(mock.Mock(side_effect=RuntimeError('x')), 'AT_PUSH')
        self.assertEqual(seen, ['AT_PUSH'])

    def test_push(self):
        """By its sha, never forced: pushed, refused with git's message, or the call refused."""
        self.assertEqual(transition._push(self.top, 'origin', MADE, 'developer'), (True, ''))
        self.assertEqual(self.git.called('push')[-1], ('push', '-q', 'origin', f'{MADE}:refs/heads/developer'))
        self.git.on('push', code=1, err='rejected\n')
        self.assertEqual(transition._push(self.top, 'origin', MADE, 'developer'), (False, 'rejected'))
        self.git.on('push', code=1)
        self.assertEqual(transition._push(self.top, 'origin', MADE, 'developer'), (False, 'exit 1'))
        with mock.patch.object(common, 'git', side_effect=common.Refused('timeout')):
            self.assertEqual(transition._push(self.top, 'origin', MADE, 'developer'), (False, 'timeout'))

    def test_commit_only_its_paths(self):
        """git commit --only of the paths on disk or in HEAD; None when nothing is left or git refuses."""
        self.git.on('cat-file', '-e', code=1)
        self.git.on('rev-parse', out=MADE)
        paths = ['custom/requests/index.json', 'custom/requests/doing/gone.md']
        self.assertEqual(transition._commit(self.top, paths, 'msg'), MADE)
        self.assertEqual(self.git.called('commit')[-1], ('commit', '-q', '-m', 'msg', '--only', '--',
                                                         'custom/requests/index.json'))  # fmt: skip
        self.assertIsNone(transition._commit(self.top, ['custom/requests/doing/gone.md'], 'msg'))
        self.git.on('add', code=1)
        self.assertIsNone(transition._commit(self.top, paths, 'msg'))
        self.git.on('add', code=0)
        self.git.on('commit', code=1)
        self.assertIsNone(transition._commit(self.top, paths, 'msg'))


class TestOwnPaths(Repo):
    """own_paths, _own and written: the files the operation wrote."""

    def show(self, answers):
        """Patches index_run: show answers per data root (a dict of root to stdout, or an exception)."""

        def run(index_py, root, *args):
            """index.py show stand-in."""
            found = answers.get(root, '')
            if isinstance(found, BaseException):
                raise found
            return fake.completed(0, found)

        patcher = mock.patch.object(transition, 'index_run', side_effect=run)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_own_paths(self):
        """The file in the copy and in the repository, and the index.json of its collection."""
        copy = os.path.join(self.top, 'copy')
        os.makedirs(copy)
        item = {'item': {'path': 'custom/requests/to-do/total.md'}}
        moved = {'item': {'path': 'custom/requests/doing/total.md'}}
        self.show({copy: json.dumps(item), self.data: json.dumps(moved)})
        self.assertEqual(transition.own_paths(self.top, 'custom', ['request:total'], '/i.py', copy),
                         ['custom/requests/doing/total.md', 'custom/requests/index.json',
                          'custom/requests/to-do/total.md'])  # fmt: skip
        self.show({self.data: json.dumps({'item': {'path': 'short/x'}}), copy: 'not json'})
        self.assertEqual(transition.own_paths(self.top, 'custom', ['request:total'], '/i.py', copy), [])
        self.show({self.top: json.dumps({'item': {'path': 'x/requests/a.md'}})})
        self.assertEqual(transition.own_paths(self.top, '.', ['request:a'], '/i.py', None),
                         ['requests/a.md', 'requests/index.json'])  # fmt: skip
        self.show({self.data: subprocess.TimeoutExpired('i', 1)})
        self.assertEqual(transition.own_paths(self.top, 'custom', ['request:a'], '/i.py', '/missing'), [])

    def test_own_reads_a_copy_and_removes_it(self):
        """No items: none; a copy that cannot be made: the repository only."""
        self.assertEqual(transition._own(self.top, 'custom', BASE, 'custom', [], '/i.py'), [])
        with mock.patch.object(transition, 'remote_copy', side_effect=common.Refused('x')), \
                mock.patch.object(transition, 'own_paths', return_value=['p']) as own:  # fmt: skip
            self.assertEqual(transition._own(self.top, 'custom', BASE, 'custom', ['request:a'], '/i.py'), ['p'])
        self.assertIsNone(own.call_args.args[4])
        tmp = tempfile.mkdtemp()
        with mock.patch.object(transition, 'remote_copy', return_value=(tmp, None)), \
                mock.patch.object(transition, 'own_paths', return_value=[]):  # fmt: skip
            transition._own(self.top, 'custom', BASE, 'custom', ['request:a'], '/i.py')
        self.assertFalse(os.path.exists(tmp))

    def test_written(self):
        """The own paths and every path under the data root whose status changed."""
        before = mock.Mock(status={'custom/requests/index.json': ' M', 'src/a.py': ' M'})
        self.git.on('status', out='?? custom/requests/doing/total.md\0 M src/a.py\0 M src/b.py\0')
        with mock.patch.object(transition, '_own', return_value=['custom/requests/to-do/total.md']):
            found = transition.written(self.top, 'custom', before, ['request:total'], '/i.py', BASE, 'custom')
        self.assertEqual(found, ['custom/requests/doing/total.md', 'custom/requests/index.json',
                                 'custom/requests/to-do/total.md'])  # fmt: skip


class TestRollback(Repo):
    """Before, restore and rollback: only the operation's own paths go back; nothing else is touched."""

    def test_before_and_put_back(self):
        """The person's bytes and mode back; an absent file removed; a path not saved left."""
        index = os.path.join(self.data, 'requests', 'index.json')
        fake.write(index, 'person\n')
        os.chmod(index, 0o600)
        os.makedirs(os.path.join(self.data, 'requests', 'folder'))
        self.git.on('status', out=' M custom/requests/index.json\0 D custom/requests/gone.md\0?? src/x.py\0'
                    '?? custom/requests/folder\0')  # fmt: skip
        before = transition.Before(self.top, 'custom')
        self.assertEqual(before.saved['custom/requests/index.json'][0], b'person\n')
        self.assertIsNone(before.saved['custom/requests/gone.md'])
        self.assertNotIn('src/x.py', before.saved)
        self.assertNotIn('custom/requests/folder', before.saved)
        fake.write(index, 'operation\n')
        fake.write(os.path.join(self.data, 'requests', 'gone.md'), 'again')
        self.assertTrue(before.put_back(self.top, 'custom/requests/index.json'))
        self.assertTrue(before.put_back(self.top, 'custom/requests/gone.md'))
        self.assertTrue(before.put_back(self.top, 'custom/requests/gone.md'))
        self.assertFalse(before.put_back(self.top, 'src/x.py'))
        with open(index, encoding='utf-8') as handle:
            self.assertEqual(handle.read(), 'person\n')
        self.assertEqual(os.stat(index).st_mode & 0o777, 0o600)
        self.assertFalse(os.path.exists(os.path.join(self.data, 'requests', 'gone.md')))

    def test_restore(self):
        """As the commit holds it, or removed from the index and the disk."""
        self.git.on('cat-file', '-e', code=0)
        transition.restore(self.top, BASE, 'custom/requests/index.json')
        self.assertEqual(self.git.called('checkout')[-1], ('checkout', '-q', BASE, '--', 'custom/requests/index.json'))
        new = fake.write(os.path.join(self.data, 'requests', 'doing', 'total.md'), 'x')
        transition.restore(self.top, None, 'custom/requests/doing/total.md')
        self.assertFalse(os.path.exists(new))
        self.assertTrue(self.git.called('rm', '-q', '-f', '--cached'))
        transition.restore(self.top, None, 'custom/requests/doing/total.md')

    def test_rollback_of_a_commit_it_made(self):
        """HEAD at made: back to its parent (compare and swap); its paths and the commit's back; a new folder goes;
        a file of the person outside the own paths is never touched."""
        person = fake.write(os.path.join(self.data, 'notes.md'), 'mine\n')
        self.git.on('status', out=' M custom/requests/index.json\0?? custom/notes.md\0')
        before = transition.Before(self.top, 'custom')
        fake.write(os.path.join(self.data, 'requests', 'index.json'), 'moved\n')
        fake.write(os.path.join(self.data, 'requests', 'doing', 'total.md'), '# total\n')
        self.git.on('rev-parse', '-q', '--verify', 'HEAD^{commit}', out=MADE)
        self.git.on('rev-parse', '-q', '--verify', f'{MADE}^^{{commit}}', out=BASE)
        self.git.on('diff', out='custom/requests/doing/total.md\0custom/requests/to-do/total.md\0')
        own = ['custom/requests/index.json', 'custom/requests/doing/total.md']
        self.git.on('cat-file', '-e', code=1)
        self.git.on('cat-file', '-e', f'{BASE}:custom/requests/to-do/total.md', code=0)
        self.assertTrue(transition.rollback(self.top, 'custom', 'developer', BASE, before, MADE, own, self.say))
        self.assertEqual(self.git.called('update-ref')[0][-3:], ('HEAD', BASE, MADE))
        touched = {args[-1] for args in self.git.called('checkout') + self.git.called('rm') + self.git.called('reset')}
        self.assertEqual(touched, {'custom/requests/to-do/total.md', 'custom/requests/doing/total.md',
                                   'custom/requests/index.json'})  # fmt: skip
        with open(os.path.join(self.data, 'requests', 'index.json'), encoding='utf-8') as handle:
            self.assertEqual(handle.read(), '{}\n')
        self.assertFalse(os.path.exists(os.path.join(self.data, 'requests', 'doing')))
        with open(person, encoding='utf-8') as handle:
            self.assertEqual(handle.read(), 'mine\n')
        self.assertEqual(self.said, [])

    def test_rollback_with_nothing_committed(self):
        """HEAD still base: it stays; the own paths put back as base holds them."""
        self.git.on('status', out='')
        before = transition.Before(self.top, 'custom')
        self.git.on('rev-parse', out=BASE)
        self.git.on('cat-file', '-e', code=0)
        self.assertTrue(transition.rollback(self.top, 'custom', 'developer', BASE, before, None,
                                            ['custom/requests/index.json'], self.say))  # fmt: skip
        self.assertEqual(self.git.called('update-ref')[0][-2:], (BASE, BASE))
        self.assertEqual(self.git.called('checkout')[-1][-1], 'custom/requests/index.json')

    def test_rollback_when_another_operation_moved_the_branch(self):
        """HEAD elsewhere: it stays; only the own paths go back; what else changed is named, never touched."""
        self.git.on('status', out='')
        before = transition.Before(self.top, '.')
        self.git.on('rev-parse', out=OTHER)
        self.git.on('cat-file', '-e', code=1)
        self.git.on('status', out='?? custom/requests/index.json\0?? custom/other.md\0')
        self.assertFalse(transition.rollback(self.top, '.', 'developer', BASE, before, MADE,
                                             ['custom/requests/index.json'], self.say))  # fmt: skip
        self.assertEqual(self.git.called('update-ref'), [])
        self.assertIn('was moved by another operation', self.said[0])
        self.assertIn('under the repository', self.said[0])
        self.assertEqual(self.said[-1], '  custom/other.md')
        self.said.clear()
        self.git.on('status', out='')
        self.assertFalse(transition.rollback(self.top, 'custom', 'developer', BASE, before, MADE, [], self.say))
        self.assertEqual(len(self.said), 1)

    def test_rollback_of_a_failed_swap(self):
        """update-ref refused (HEAD moved between): not moved; the own paths as HEAD holds them."""
        self.git.on('status', out='')
        before = transition.Before(self.top, 'custom')
        self.git.on('rev-parse', out=BASE)
        self.git.on('update-ref', code=1)
        self.assertFalse(transition.rollback(self.top, 'custom', 'developer', BASE, before, None, [], self.say))
        self.git.on('rev-parse', code=1)
        self.assertFalse(transition.rollback(self.top, 'custom', 'developer', BASE, before, MADE, [], self.say))

    def test_rollback_resets_a_path_of_the_person(self):
        """A path the person had changed: unstaged when a commit was made, the person's bytes back."""
        index = os.path.join(self.data, 'requests', 'index.json')
        fake.write(index, 'person\n')
        self.git.on('status', out=' M custom/requests/index.json\0')
        before = transition.Before(self.top, 'custom')
        fake.write(index, 'operation\n')
        self.git.on('rev-parse', '-q', '--verify', 'HEAD^{commit}', out=MADE)
        self.git.on('rev-parse', '-q', '--verify', f'{MADE}^^{{commit}}', out=BASE)
        transition.rollback(self.top, 'custom', 'developer', BASE, before, MADE, ['custom/requests/index.json'],
                            self.say)  # fmt: skip
        self.assertEqual(self.git.called('reset')[-1], ('reset', '-q', BASE, '--', 'custom/requests/index.json'))
        with open(index, encoding='utf-8') as handle:
            self.assertEqual(handle.read(), 'person\n')


class TestRepoProblems(Repo):
    """repo_problems: on the branch, clean, equal to the remote, an index there."""

    def setUp(self):
        """On developer, clean, equal, with an index."""
        super().setUp()
        self.git.on('symbolic-ref', out='developer')
        self.git.on('rev-parse', out=BASE)
        self.git.on('rev-list', out='0')
        patcher = mock.patch.object(transition, 'has_index', return_value=True)
        self.has_index = patcher.start()
        self.addCleanup(patcher.stop)

    def test_none(self):
        """Nothing wrong."""
        self.assertEqual(transition.repo_problems(self.top, 'custom', 'developer', 'origin', BASE), [])

    def test_every_problem(self):
        """Another branch, files not committed, ahead and behind, no index."""
        self.git.on('symbolic-ref', code=1)
        self.git.on('status', out=' M a\n?? b\n')
        self.git.on('rev-list', out='2')
        self.has_index.return_value = False
        problems = transition.repo_problems(self.top, 'custom', 'developer', 'origin', BASE)
        self.assertEqual(len(problems), 5)
        self.assertIn('a detached HEAD', problems[0])
        self.assertIn('2 file(s) not committed', problems[1])
        self.assertIn('2 commit(s) not on origin/developer', problems[2])
        self.assertIn('behind', problems[3])
        self.assertIn('no index at custom/', problems[4])
        problems = transition.repo_problems(self.top, '.', 'developer', 'origin', BASE, on='head')
        self.assertIn('developer has no index at the repository root', problems[-1])

    def test_own_clean_no_base_no_branch(self):
        """clean own: the index.json files only; no base; no local branch."""
        self.git.on('status', out=' M custom/requests/index.json\0 M src/a.py\0')
        problems = transition.repo_problems(self.top, 'custom', 'developer', 'origin', None, clean='own')
        self.assertIn("custom/requests/index.json has changes not committed (another session's?)", problems[0])
        self.assertEqual(problems[1], 'origin has no developer')
        self.git.on('status', out='')
        self.assertEqual(transition.repo_problems(self.top, 'custom', 'developer', 'origin', None, 'own', 'head'),
                         ['the repository has no commit on developer'])  # fmt: skip
        self.git.on('rev-parse', code=1)
        self.assertEqual(transition.repo_problems(self.top, 'custom', 'developer', 'origin', BASE),
                         ['the repository has no developer branch'])  # fmt: skip


class TestShape(Repo):
    """_shape and shape_problems: one commit on base, and index.py shape."""

    def test_shape(self):
        """Passed with its line; a commit not on base; index.py refusing (its lines, or its exit)."""
        self.git.on('rev-list', out=f'{MADE} {BASE}')
        with mock.patch.object(transition, 'index_run', return_value=fake.completed(0, 'shape: ok\n')) as run:
            self.assertEqual(transition._shape(self.top, 'custom', BASE, MADE, ['request:a'], '/i.py'),
                             ([], 'shape: ok'))  # fmt: skip
        self.assertEqual(run.call_args.args, ('/i.py', self.data, 'shape', MADE, 'request:a'))
        self.git.on('rev-list', out=f'{MADE} {OTHER}')
        with mock.patch.object(transition, 'index_run', return_value=fake.completed(1, 'a\n', 'b\n')):
            self.assertEqual(transition.shape_problems(self.top, '.', BASE, MADE, [], '/i.py'),
                             ['the commit is not one commit on the remote branch', 'a', 'b'])  # fmt: skip
        with mock.patch.object(transition, 'index_run', return_value=fake.completed(3)):
            self.assertEqual(transition.shape_problems(self.top, '.', BASE, MADE, [], '/i.py')[-1],
                             'index.py shape: exit 3')  # fmt: skip


class TestCommit(Repo):
    """commit, through its steps, with its helpers patched: each refusal rolls back and pushes nothing."""

    def setUp(self):
        """Every check passing: located, fetched, base at BASE, no problem, HEAD where expected, committed at MADE on
        BASE, the shape passed, pushed."""
        super().setUp()
        self.patches = {}
        for name, value in {
            'locate': (self.top, 'custom'),
            'fetch': None,
            'remote_copy': None,
            'repo_problems': [],
            'head_moved': None,
            'written': ['custom/requests/index.json'],
            'rollback': True,
            '_commit': MADE,
            '_shape': ([], 'shape: ok'),
            '_push': (True, ''),
        }.items():
            patcher = mock.patch.object(transition, name, return_value=value)
            self.patches[name] = patcher.start()
            self.addCleanup(patcher.stop)
        self.patches['remote_copy'].side_effect = lambda *a: (tempfile.mkdtemp(), os.path.join(self.top, 'copy'))
        self.git.on('rev-parse', out=BASE)
        self.git.on('rev-list', out=f'{MADE} {BASE}')
        self.git.on('merge', code=0)

    def operation(self, move):
        """The move of request:total to doing."""
        move.items = ['request:total']
        move.shape = ['request:total', '--to', 'doing']

    def commit(self, operation=None, **options):
        """transition.commit with the test's defaults."""
        return transition.commit(self.top, 'custom', 'developer', 'origin', 'chore(requests): start total',
                                 operation or self.operation, '/i.py', say=self.say, **options)  # fmt: skip

    def test_committed_and_pushed(self):
        """The result; the checks given the copy; the hook at each moment; the shape line said."""
        moments = []
        checks = mock.Mock(return_value=[])
        result = self.commit(checks=checks, hook=moments.append, shape_line=True, agent_marker=True)
        self.assertEqual(result, {'sha': MADE, 'title': 'chore(requests): start total', 'items': ['request:total'],
                                  'redone': False})  # fmt: skip
        self.assertEqual(moments, list(transition.MOMENTS))
        checks.assert_called_once_with(os.path.join(self.top, 'copy'))
        self.assertIn('shape: ok', self.said)
        self.assertTrue(self.patches['_commit'].call_args.args[2].endswith(transition.MARKER))
        self.patches['rollback'].assert_not_called()

    def test_on_head(self):
        """No fetch, no push: the tip of the branch."""
        result = self.commit(on='head')
        self.assertEqual(result['pushed'], False)
        self.patches['fetch'].assert_not_called()
        self.patches['_push'].assert_not_called()

    def test_usage(self):
        """clean and on are closed lists."""
        with self.assertRaises(common.Usage):
            self.commit(clean='all')
        with self.assertRaises(common.Usage):
            self.commit(on='tip')

    def test_refused_before_the_operation(self):
        """The checks of the repository and of the caller, or HEAD moved after them: nothing written."""
        self.patches['repo_problems'].return_value = ['the repository is on qa, not developer']
        operation = mock.Mock()
        with self.assertRaisesRegex(common.Refused, 'nothing was committed or pushed:\n  the repository is on qa'):
            self.commit(operation, checks=lambda copy: ['not eligible'])
        self.patches['repo_problems'].return_value = []
        self.patches['remote_copy'].side_effect = lambda *a: (tempfile.mkdtemp(), None)
        self.patches['head_moved'].return_value = 'developer moved'
        with self.assertRaisesRegex(common.Refused, 'developer moved'):
            self.commit(operation, checks=mock.Mock(side_effect=AssertionError('no copy: never called')))
        operation.assert_not_called()
        self.patches['rollback'].assert_not_called()

    def test_the_operation_refused_or_nothing_to_move(self):
        """A refusal rolls back its own paths; nothing to move returns None, nothing committed."""

        def refused(move):
            """index.py refuses."""
            move.items = ['request:total']
            raise common.Refused('not eligible')

        with self.assertRaisesRegex(common.Refused, 'refused by the operation: rolled back.*\n  not eligible'):
            self.commit(refused)
        self.assertEqual(self.patches['rollback'].call_args.args[5:7], (None, ['custom/requests/index.json']))

        def nothing(move):
            """Already there."""
            move.nothing = True

        self.assertIsNone(self.commit(nothing))
        self.patches['_commit'].assert_not_called()

    def test_no_shape_or_a_dirty_own_path(self):
        """An operation naming no shape, or an own path the person had changed (not edited): rolled back."""
        with self.assertRaisesRegex(common.Refused, 'named no shape'):
            self.commit(lambda move: None)
        with mock.patch.object(transition, 'Before') as before:
            before.return_value.status = {'custom/requests/index.json': ' M'}
            with self.assertRaisesRegex(common.Refused, 'had changes not committed.*\n  custom/requests/index.json'):
                self.commit()
            self.assertEqual(self.commit(edited=['custom/requests/index.json'])['sha'], MADE)
        self.assertEqual(self.patches['rollback'].call_count, 2)
        self.patches['_commit'].assert_called_once()

    def test_head_moved_after_the_operation(self):
        """Rolled back, nothing committed."""
        self.patches['head_moved'].side_effect = [None, 'developer moved']
        with self.assertRaisesRegex(common.Refused, 'rolled back; nothing was committed or pushed:\n  developer moved'):
            self.commit()
        self.patches['_commit'].assert_not_called()

    def test_the_commit_fails(self):
        """git refused the commit: rolled back, with HEAD moved or not."""
        self.patches['_commit'].return_value = None
        with self.assertRaisesRegex(common.Refused, 'the commit of chore.* failed: rolled back'):
            self.commit()
        self.patches['head_moved'].side_effect = [None, None, 'developer moved']
        with self.assertRaisesRegex(common.Refused, 'the commit failed; rolled back.*\n  developer moved'):
            self.commit()

    def test_the_commit_is_not_on_base(self):
        """Its parent is not base: undone, nothing pushed."""
        self.git.on('rev-list', out=f'{MADE} {OTHER}')
        self.git.on('rev-parse', '-q', '--verify', f'{MADE}^^{{commit}}', out=OTHER)
        with self.assertRaisesRegex(common.Refused, '(?s)its commit was undone.*made on cccccccccccc'):
            self.commit()
        self.git.on('rev-parse', '-q', '--verify', f'{MADE}^^{{commit}}', code=1)
        with self.assertRaisesRegex(common.Refused, 'made on no parent'):
            self.commit()
        self.assertEqual(self.patches['rollback'].call_args.args[5], MADE)
        self.patches['_push'].assert_not_called()

    def test_the_shape_refused(self):
        """index.py shape refused: rolled back, files left by something else named."""
        self.patches['_shape'].return_value = (['an extra file'], '')
        with self.assertRaisesRegex(common.Refused, 'is not only chore.*\n  an extra file'):
            self.commit()
        self.assertEqual(self.said, [])
        with mock.patch.object(transition, 'status_map', side_effect=[{}, {'x': '??'}]):
            with self.assertRaises(common.Refused):
                self.commit()
        self.assertIn('something else wrote them', self.said[-1])

    def test_head_moved_before_the_push(self):
        """Undone, nothing pushed."""
        self.patches['head_moved'].side_effect = [None, None, 'developer moved']
        with self.assertRaisesRegex(common.Refused, 'its commit was undone; nothing was pushed'):
            self.commit()
        self.patches['_push'].assert_not_called()

    def test_pushed_while_the_branch_moved(self):
        """Pushed, then HEAD found moved: an attention line."""
        self.patches['head_moved'].side_effect = [None, None, None, 'moved']
        self.assertEqual(self.commit()['sha'], MADE)
        self.assertIn('moved during the push', self.said[-1])

    def test_a_refused_push(self):
        """The remote did not move: refused with git's reason, rolled back."""
        self.patches['_push'].return_value = (False, 'rejected')
        with self.assertRaisesRegex(common.Refused, r'was refused \(rejected\): rolled back'):
            self.commit()
        self.patches['rollback'].return_value = False
        with self.assertRaisesRegex(common.Refused, 'moved meanwhile'):
            self.commit()

    def test_a_push_then_no_fetch(self):
        """The fetch after a failed push fails."""
        self.patches['_push'].return_value = (False, 'rejected')
        self.patches['fetch'].side_effect = [None, common.Refused('offline')]
        with self.assertRaisesRegex(common.Refused, 'cannot be fetched: rolled back'):
            self.commit()

    def test_the_remote_moved_during_the_push(self):
        """Fast-forwarded and made again once; a second move, a remote that no longer holds it, or no fast-forward:
        refused."""
        self.patches['_push'].side_effect = [(False, 'stale'), (True, '')]
        self.git.on('rev-parse', answer=[(0, BASE, ''), (0, OTHER, ''), (0, OTHER, '')])
        self.git.on('rev-list', out=f'{MADE} {OTHER}')
        self.git.on('rev-list', '--parents', '-n', '1', MADE, answer=[(0, f'{MADE} {BASE}', ''),
                                                                      (0, f'{MADE} {OTHER}', '')])  # fmt: skip
        result = self.commit()
        self.assertTrue(result['redone'])
        self.assertIn('fast-forwarded to it', self.said[0])
        self.patches['_push'].side_effect = None
        self.patches['_push'].return_value = (False, 'stale')
        self.git.on('rev-parse', answer=[(0, BASE, ''), (0, OTHER, ''), (0, OTHER, ''), (0, fake.SHA_D, '')])
        self.git.on('rev-list', '--parents', '-n', '1', MADE, answer=[(0, f'{MADE} {BASE}', ''),
                                                                      (0, f'{MADE} {OTHER}', '')])  # fmt: skip
        with self.assertRaisesRegex(common.Refused, 'moved again during the push'):
            self.commit()
        self.git.on('rev-parse', answer=[(0, BASE, ''), (0, OTHER, '')])
        self.git.on('rev-list', '--parents', '-n', '1', MADE, out=f'{MADE} {BASE}')
        self.git.on('merge-base', code=1)
        with self.assertRaisesRegex(common.Refused, 'no longer holds developer'):
            self.commit()
        self.git.on('rev-parse', answer=[(0, BASE, ''), (1, '', '')])
        with self.assertRaisesRegex(common.Refused, 'no longer holds developer'):
            self.commit()
        self.git.on('rev-parse', answer=[(0, BASE, ''), (0, OTHER, '')])
        self.git.on('merge-base', code=0)
        self.git.on('merge', code=1)
        with self.assertRaisesRegex(common.Refused, 'could not be fast-forwarded'):
            self.commit()


if __name__ == '__main__':
    unittest.main()
```

### `workspace/scripts/tests/work-branch/test-work-branch.sh` (novo, 2581 linhas)

```bash
#!/usr/bin/env bash
# The work-branch scenarios of scripts/tests/aiwp-cmds/test-aiwp-cmds.sh, run against scripts/work-branch.py with the
# product's profile (scripts/work-branch.json) in a throwaway workspace: a project with a bare remote, a custom/ repo
# with none, and stubs for the secret scan and for docker. The real workspace is never touched. Every assertion is the
# old suite's but where a comment "# difference: <which>" names why it changed: one of the owner's decided differences
# (the record keys, run judged by place, never a force, only the own branch in a session) or one named in the report
# of the request's step2 (the wording or rule of a library).
# Run: bash scripts/tests/work-branch/test-work-branch.sh [--only <test_name>]
# check takes the status of the test right before it on purpose: SC2319 does not apply.
# shellcheck disable=SC2319
set -uo pipefail

# A command of these tests with no CLAUDECODE is a terminal's. The hooks of a clone also tell a session by Claude Code
# among the processes above a command (python3 -I scripts/git-flow.py session), so when the suite runs inside a session
# (an agent, a person's !) it runs itself once more detached from its caller: in a grandchild whose parent has exited
# (a double fork), its output where the caller's goes and its exit code passed back. AIWP_TEST_DETACHED only marks
# that second run; it relaxes no lock.
if [ -z "${AIWP_TEST_DETACHED:-}" ]; then
  AIWP_TEST_DETACHED=1 exec python3 -I -c '
import os, subprocess, sys, time
read, write = os.pipe()
middle = os.fork()
if middle == 0:
    os.close(read)
    parent = os.getpid()
    if os.fork() == 0:
        while os.getppid() == parent:
            time.sleep(0.005)
        code = subprocess.call(sys.argv[1:])
        os.write(write, str(code).encode())
    os._exit(0)
os.close(write)
os.waitpid(middle, 0)
answer = b""
while True:
    chunk = os.read(read, 16)
    if not chunk:
        break
    answer += chunk
sys.exit(int(answer) if answer else 1)
' bash "${BASH_SOURCE[0]}" "$@"
fi

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPT_DIR="$(cd "$HERE/../.." && pwd)"
SCRIPT="$SCRIPT_DIR/work-branch.py"
BASE="$(cd "$(mktemp -d)" && pwd -P)"
trap 'rm -rf "$BASE"' EXIT
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.com GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.com
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE
# The commits open and close make in custom/ carry [#automatic-agent-commit] only inside Claude Code.
unset CLAUDECODE
# The owner of a clone is the session of CLAUDE_CODE_SESSION_ID at open: a test names its session itself (as_session).
unset CLAUDE_CODE_SESSION_ID
FAILED=0
COUNT=0
OUT=""
RC=0
CURRENT=""
R=""
W="2026-11-16-sample-change"

check() { # description, status (0 = ok)
  if [ "$2" -ne 0 ]; then
    FAILED=$((FAILED + 1))
    echo "FAIL $CURRENT: $1 (rc=$RC out=[$OUT])"
  fi
}
has() { case "$OUT" in *"$1"*) check "has [$1]" 0 ;; *) check "missing [$1]" 1 ;; esac; }
hasnt() { case "$OUT" in *"$1"*) check "unexpected [$1]" 1 ;; *) check "no [$1]" 0 ;; esac; }
rc_is() { [ "$RC" -eq "$1" ]; check "rc $1" $?; }
eq() { [ "$2" = "$3" ]; check "$1: expected [$2] got [$3]" $?; }

# Fresh workspace: scripts/work-branch.py with its profile and the workbranch package, the scripts the profile names
# (the git flow, the guard's parser, the execution record, the index and its driver), projects/app (developer and
# main, a bare remote, a git-ignored .env) and a custom/ repo with no remote.
fixture() {
  R="$BASE/ws.$CURRENT"
  rm -rf "$R" "$BASE/remote.$CURRENT.git"
  mkdir -p "$R/scripts/lib" "$R/projects" "$R/tmp"
  cp "$SCRIPT" "$SCRIPT_DIR/work-branch.json" "$R/scripts/"
  cp -R "$SCRIPT_DIR/workbranch" "$R/scripts/workbranch"
  cp "$SCRIPT_DIR/lib/index-driver.sh" "$R/scripts/lib/"
  cp "$SCRIPT_DIR/git-flow.py" "$SCRIPT_DIR/git-flow.json" "$SCRIPT_DIR/guard-bash.py" "$SCRIPT_DIR/guard_flow.py" "$R/scripts/"
  cp "$SCRIPT_DIR/index.py" "$SCRIPT_DIR/index.schema.json" "$R/scripts/"
  cp "$SCRIPT_DIR/agent-copy.py" "$R/scripts/"
  git init -q --bare -b main "$BASE/remote.$CURRENT.git"
  git init -q -b main "$R/projects/app"
  printf '.env\n' >"$R/projects/app/.gitignore"
  printf 'v1\n' >"$R/projects/app/app.txt"
  git -C "$R/projects/app" add -A
  git -C "$R/projects/app" commit -q -m base
  git -C "$R/projects/app" branch developer
  git -C "$R/projects/app" switch -q developer
  git -C "$R/projects/app" remote add origin "$BASE/remote.$CURRENT.git"
  git -C "$R/projects/app" push -q origin main developer
  printf 'KEY=local\n' >"$R/projects/app/.env"
  git init -q -b main "$R/custom"
  printf '# custom\n' >"$R/custom/README.md"
  git -C "$R/custom" add -A
  git -C "$R/custom" commit -q -m base
  # The secret scan stub: a commit in the range that adds a line with LEAKED is a finding; SCAN_EXIT forces an exit.
  cat >"$BASE/scan.sh" <<'STUB'
#!/usr/bin/env bash
[ -z "${SCAN_EXIT:-}" ] || exit "$SCAN_EXIT"
[ -z "${SCAN_EAT_STDIN:-}" ] || cat >/dev/null
# shellcheck disable=SC2086  # the range is a list of revisions
if git -C "$1" log -p -m $2 | grep -q '^+.*LEAKED'; then echo "finding in $2"; exit 1; fi
exit 0
STUB
  chmod +x "$BASE/scan.sh"
  export AIWP_SECRETS_CMD="$BASE/scan.sh"
  unset SCAN_EXIT
  # The file scan open --request runs on a request it commits: docker info answers DOCKER_INFO_EXIT (default 0); the
  # validate.sh stub logs each call and finds a GitHub token shape in a listed file, printing what gitleaks prints.
  cat >"$BASE/docker-info.sh" <<'STUB'
#!/usr/bin/env bash
exit "${DOCKER_INFO_EXIT:-0}"
STUB
  cat >"$BASE/validate.sh" <<'STUB'
#!/usr/bin/env bash
echo "validate $*" >>"$VALIDATE_LOG"
list=""
while [ $# -gt 0 ]; do [ "$1" = --files ] && list="$2"; shift; done
while IFS= read -r p; do
  if grep -Eq 'ghp_[0-9A-Za-z]{36}' "$p"; then
    printf 'Finding:     REDACTED\nRuleID:      github-pat\nFile:        /work/%s\nleaks found: 1\n' "$p"
    exit 1
  fi
done <"$list"
echo "PASS secrets"
STUB
  chmod +x "$BASE/docker-info.sh" "$BASE/validate.sh"
  export AIWP_DOCKER="$BASE/docker-info.sh" AIWP_VALIDATE="$BASE/validate.sh" VALIDATE_LOG="$BASE/validate.$CURRENT.log"
  rm -f "$VALIDATE_LOG"
  unset DOCKER_INFO_EXIT
}

# The entry as the workspace calls it: its root and its profile given, absolute.
entry() { python3 -I -B "$R/scripts/work-branch.py" --root "$R" --profile "$R/scripts/work-branch.json" "$@"; }
run() {
  OUT="$(cd "$R" && entry "$@" 2>&1)"
  RC=$?
}

clone() { echo "$R/.work/clones/$W/${1:-app}"; }
as_session() { # session id, work-branch.py arguments...: runs it as that Claude Code session would, the output in OUT
  local id="$1"
  shift
  OUT="$(cd "$R" && CLAUDE_CODE_SESSION_ID="$id" entry "$@" 2>&1)"
  RC=$?
}
stop_as() { # session id: the Stop hook of that session, its output in OUT
  OUT="$(printf '{"stop_hook_active": false, "session_id": "%s"}' "$1" | entry _stop-check)"
}
# A key of the record of a clone: branch.<its branch>.<key> of its own configuration.
rec() { git -C "$1" config --local --get "branch.$(git -C "$1" for-each-ref --format='%(refname:short)' refs/heads).$2"; }
remote_sha() { git -C "$BASE/remote.$CURRENT.git" rev-parse -q --verify "refs/heads/$1" 2>/dev/null || echo none; }
commit_in() { # clone, file, content: commits and returns the hook output in OUT
  printf '%s\n' "$3" >"$1/$2"
  git -C "$1" add -- "$2"
  OUT="$(git -C "$1" commit -q -m "change $2" 2>&1)"
  RC=$?
}

test_open_creates_a_pushed_clone() {
  fixture
  run open "$W" app
  rc_is 0
  has "path: .work/clones/$W/app"
  has "pushed: feat/sample-change"
  has "copied: .env"
  local c
  c="$(clone)"
  eq "branch" "feat/sample-change" "$(git -C "$c" symbolic-ref --short HEAD)"
  eq "origin is the real remote" "$BASE/remote.$CURRENT.git" "$(git -C "$c" remote get-url origin)"
  eq "starts at the base" "$(git -C "$R/projects/app" rev-parse developer)" "$(git -C "$c" rev-parse HEAD)"
  eq "branch on the remote" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha feat/sample-change)"
  [ -x "$(git -C "$c" rev-parse --git-path hooks)/pre-push" ] || [ -x "$c/.git/hooks/pre-push" ]; check "pre-push hook" $?
  [ -f "$c/.env" ]; check ".env copied" $?
  # difference: the record keys are branch.<name>.*, not aiwp.*
  eq "base recorded" developer "$(rec "$c" base)"
  # The merge driver of the index (index-json BR-10), in the clone's own configuration, the workspace's index.py.
  eq "the driver of the index" "python3 -I -B '$R/scripts/index.py' merge-driver %O %A %B %P" \
    "$(git config --file "$c/.git/config" merge.aiwp-index.driver)"
  eq "its name" "the index.json merge of scripts/index.py" "$(git -C "$c" config merge.aiwp-index.name)"
  git -C "$c" config --unset merge.aiwp-index.driver
  run open "$W" app
  rc_is 0
  has "(already open)"
  eq "a reused clone gets it back" "python3 -I -B '$R/scripts/index.py' merge-driver %O %A %B %P" \
    "$(git -C "$c" config merge.aiwp-index.driver)"
}

# product-urgent-fixes BR-19, AC-20: run goes through the execution record of the work branch (scripts/run-record.py,
# copied in here; the other scenarios run with none, so run is there exactly what it was): the output and the exit code
# as they are, the step in .work/logs/<id>/request-steps.json with the --level and --class it passes through, the
# footer built from it; a value off the list of run-record.py is refused with 2, running nothing.
test_run_goes_through_the_execution_record() {
  fixture
  cp "$(dirname "$SCRIPT")/run-record.py" "$R/scripts/"
  run open "$W" app
  rc_is 0
  local c id record
  c="$(clone)"
  run run "$W/app" -- sh -c 'echo plain'
  rc_is 0
  eq "the output as it is" "plain" "$OUT"
  id="$(head -n 1 "$c/.work-branch-hash" 2>/dev/null)"
  [[ "$id" =~ ^[0-9a-f]{12}$ ]]; check "the identity of the branch: [$id]" $?
  eq "its base" "base: developer" "$(sed -n 3p "$c/.work-branch-hash")"
  eq "out of git" "" "$(git -C "$c" status --porcelain)"
  run run "$W/app" --level 1 --class environment -- sh -c 'echo "Error: port 5432 busy"; exit 3'
  rc_is 3
  eq "the failure as it is" "Error: port 5432 busy" "$OUT"
  run run "$W/app" --level 2 -- true
  rc_is 0
  record="$R/.work/logs/$id/request-steps.json"
  eq "the steps with their level, class and signature" "- pass - -
1 fail environment sh -c echo \"Error: port 5432 busy\"; exit 3: Error: port <n> busy
2 pass - -" "$(python3 -I -c 'import json, sys
for s in json.load(open(sys.argv[1], encoding="utf-8"))["steps"]:
    print(s.get("level", "-"), s["result"], s.get("class", "-"), s.get("signature", "-"))
' "$record" 2>&1)"
  OUT="$(cd "$R" && python3 -I -B scripts/run-record.py footer --root . --work ".work/clones/$W" 2>&1)"
  RC=$?
  rc_is 0
  has "━━━ TESTS: "
  has "━━━ SUBAGENTS ━"
  has "━━━ SCRIPTS ━"
  has "failed"
  has "passed"
  hasnt "level 1"
  # difference: run asks the judge of place: a command that reaches a remote runs nothing, and the refusal gives the
  # command that runs it through the execution record.
  run run "$W/app" -- git push origin feat/sample-change
  rc_is 1
  has "Nothing was run. Run it yourself through the execution record"
  has "run-record.py run --root $R --clone $c"
  run run "$W/app" --level 5 -- touch marker
  rc_is 2
  [ ! -e "$c/marker" ]; check "nothing ran" $?
  run run "$W/app" --class -- true
  rc_is 2
  run run "$W/app" --verbose -- true
  rc_is 2
  has "usage: run <work>/<clone> [--level 1|2|3|4|production] [--class <class>] -- <command>..."
  run run "$W/app" --level 1
  rc_is 2
}

# W-16 of git-flow: open of a clone already open writes its hooks again and points its core.hooksPath at them (the
# clone's own configuration file, scripts/lib/flow-hooks.sh), so a clone opened before a hook existed gets it and its
# locks hold.
test_open_repairs_the_hooks_of_an_old_clone() {
  fixture
  run open "$W" app
  rc_is 0
  local c hooks h
  c="$(clone)"
  hooks="$(git -C "$c" rev-parse --absolute-git-dir)/hooks"
  eq "hooks path is the clone's own" "$hooks" "$(git -C "$c" config core.hooksPath)"
  # An old clone: no commit lock, no push hooks, and its hooks path pointed elsewhere; a commit of a session
  # (CLAUDECODE) on a detached HEAD goes through.
  rm -f "$hooks/pre-commit" "$hooks/pre-push" "$hooks/post-commit"
  git -C "$c" config core.hooksPath "$BASE/no-hooks"
  git -C "$c" switch -q --detach
  printf 'one\n' >"$c/one.txt"
  git -C "$c" add one.txt
  OUT="$(CLAUDECODE=1 git -C "$c" commit -q -m one 2>&1)"
  RC=$?
  rc_is 0
  git -C "$c" reset -q --hard HEAD^
  git -C "$c" switch -q feat/sample-change
  run open "$W" app
  rc_is 0
  has "(already open)"
  eq "hooks path repaired" "$hooks" "$(git -C "$c" config core.hooksPath)"
  for h in pre-commit pre-push post-commit post-merge post-rewrite; do
    [ -x "$hooks/$h" ]; check "hook $h back" $?
  done
  git -C "$c" switch -q --detach
  printf 'two\n' >"$c/two.txt"
  git -C "$c" add two.txt
  OUT="$(CLAUDECODE=1 git -C "$c" commit -q -m two 2>&1)"
  RC=$?
  [ "$RC" -ne 0 ]; check "the commit lock holds again" $?
  has "never on a detached HEAD"
  git -C "$c" reset -q
  rm -f "$c/two.txt"
  git -C "$c" switch -q feat/sample-change
  commit_in "$c" three.txt three
  rc_is 0
  eq "the push hook runs again" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha feat/sample-change)"
}

# Design item 5 of the request's step2: a clone of the old shape (aiwp.* keys, the developer git clone --local copied,
# no record, no hooks) opened again is repaired: its record (branch.<name>.*) and hooks written anew, its other local
# branch (on the remote) deleted, and the aiwp.* keys left in place.
test_open_repairs_a_clone_of_the_old_shape() {
  fixture
  local c
  c="$(clone)"
  mkdir -p "$R/.work/clones/$W"
  git clone -q --local "$R/projects/app" "$c"
  git -C "$c" remote set-url origin "$BASE/remote.$CURRENT.git"
  git -C "$c" fetch -q origin
  git -C "$c" switch -q -c feat/sample-change origin/developer
  git -C "$c" push -q origin feat/sample-change
  git -C "$c" config aiwp.source "$R/projects/app"
  git -C "$c" config aiwp.branch feat/sample-change
  git -C "$c" config aiwp.base developer
  run open "$W" app
  rc_is 0
  has "path: .work/clones/$W/app (already open)"
  eq "the record written" "developer $R/projects/app" "$(rec "$c" base) $(rec "$c" source)"
  eq "the aiwp keys left in place" "feat/sample-change developer" "$(git -C "$c" config aiwp.branch) $(git -C "$c" config aiwp.base)"
  eq "one local branch" feat/sample-change "$(git -C "$c" for-each-ref --format='%(refname:short)' refs/heads)"
  commit_in "$c" a.txt a
  has "aiwp: pushed feat/sample-change"
  eq "the hooks push again" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha feat/sample-change)"
}

test_open_refuses_bad_arguments() {
  fixture
  run open not-a-work app
  rc_is 2
  run open "$W" ../outside
  rc_is 2
  run open "$W" missing
  rc_is 1
  run open "$W" app --branch main
  rc_is 2
  run open "$W" app --branch feat/developer
  rc_is 2
  [ ! -e "$R/.work/clones/$W" ]; check "nothing created" $?
}

# scripts-given-repo-and-path D-11: the git flow takes any lowercase <type>/<slug> as ordinary; the profile's types,
# a list, filters on top of that answer (2, the list said, nothing created), and the product's profile has none
# (null), so the flow's answer alone holds.
test_open_takes_the_types_of_the_profile() {
  fixture
  run open "$W" app --branch hotfix/sample-change
  rc_is 0
  has "pushed: hotfix/sample-change"
  python3 -I -c 'import json, sys
data = json.load(open(sys.argv[1], encoding="utf-8"))
data["types"] = ["feat", "fix"]
json.dump(data, open(sys.argv[1], "w", encoding="utf-8"))' "$R/scripts/work-branch.json"
  run open 2026-11-16-other app --branch hotfix/other
  rc_is 2
  has "<type>/<slug> must be one of feat fix, a / and a kebab-case slug: hotfix/other"
  [ ! -e "$R/.work/clones/2026-11-16-other" ]; check "nothing created" $?
  eq "nothing pushed" none "$(remote_sha hotfix/other)"
  run open 2026-11-16-other app --branch fix/other
  rc_is 0
  has "pushed: fix/other"
}

test_every_commit_is_pushed() {
  fixture
  run open "$W" app
  local c
  c="$(clone)"
  local held
  commit_in "$c" a.txt one
  has "aiwp: pushed feat/sample-change"
  eq "remote has the commit" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha feat/sample-change)"
  held="$(remote_sha feat/sample-change)"
  printf 'two\n' >>"$c/a.txt"
  OUT="$(git -C "$c" commit -q -am amended --amend 2>&1)"
  # difference: a push is never forced (D-6): the amend of a pushed commit is refused, the remote keeps its commit,
  # and the commands a person runs in a terminal are printed; the change is kept by committing on top of the remote.
  eq "an amend of a pushed commit is not pushed" "$held" "$(remote_sha feat/sample-change)"
  has "that is a force push"
  has "a person runs these in a terminal outside Claude Code"
  has "push --force-with-lease=refs/heads/feat/sample-change:$held"
  git -C "$c" reset -q --soft "$held"
  OUT="$(git -C "$c" commit -q -m "two, on top" 2>&1)"
  eq "the change on top is pushed" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha feat/sample-change)"
  commit_in "$c" b.txt b
  commit_in "$c" c.txt c
  OUT="$(GIT_SEQUENCE_EDITOR=true git -C "$c" rebase -q -i "HEAD~2" --exec true 2>&1)"
  hasnt "HEAD is not on"
  eq "a rebase is pushed at the end" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha feat/sample-change)"
  held="$(remote_sha feat/sample-change)"
  OUT="$(git -C "$c" commit -q --amend -m "rewritten again" --no-verify 2>&1)"
  # difference: a push is never forced (D-6): --no-verify still runs the push, which refuses the rewrite.
  eq "--no-verify does not skip the push, which refuses the rewrite" "$held" "$(remote_sha feat/sample-change)"
  has "that is a force push"
}

test_prepush_refuses_bases_env_files_and_secrets() {
  fixture
  run open "$W" app
  local c before
  c="$(clone)"
  before="$(remote_sha developer)"
  commit_in "$c" n.txt new
  # Inside a Claude Code session (the flow locks); outside one, scripts/tests/git-flow/test-git-flow.sh.
  OUT="$(CLAUDECODE=1 git -C "$c" push origin HEAD:developer 2>&1)"
  RC=$?
  [ "$RC" -ne 0 ]; check "push to developer refused" $?
  # difference: in a session, a push of anything but the own branch is refused by git-flow.py check-push --locks,
  # whose reason names the permanent branch.
  has "developer is a permanent branch"
  eq "developer untouched" "$before" "$(remote_sha developer)"
  printf 'K=1\n' >"$c/conf.env"
  printf 'K=1\n' >"$c/.env"
  git -C "$c" add -f .env
  OUT="$(git -C "$c" commit -q -m env 2>&1)"
  has "carry a local env file"
  has "NOT pushed"
  [ "$(remote_sha feat/sample-change)" != "$(git -C "$c" rev-parse HEAD)" ]; check "env commit stays local" $?
  git -C "$c" reset -q --hard HEAD~1
  commit_in "$c" s.txt "token LEAKED"
  # difference: wording of a library (leave.py): "a secret in the commits that would leave", not "in the commits above".
  has "a secret in the commits that would leave"
  [ "$(remote_sha feat/sample-change)" != "$(git -C "$c" rev-parse HEAD)" ]; check "secret stays local" $?
  run status "$W"
  has "not-pushed=1"
  git -C "$c" reset -q --hard HEAD~1
  export SCAN_EXIT=3
  commit_in "$c" ok.txt fine
  has "the secret scan did not run (exit 3)"
  unset SCAN_EXIT
  run push "$W/app"
  rc_is 0
  has "aiwp: pushed"
  eq "pushed once the scan runs" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha feat/sample-change)"
}

test_stop_check_blocks_once_while_a_commit_is_off_the_remote() {
  fixture
  as_session s-one open "$W" app
  local c
  c="$(clone)"
  stop_as s-one
  eq "all pushed: silent" "" "$OUT"
  export SCAN_EXIT=3
  commit_in "$c" x.txt x
  unset SCAN_EXIT
  stop_as s-one
  has '"decision": "block"'
  has "$W/app"
  OUT="$(echo '{"stop_hook_active": true, "session_id": "s-one"}' | entry _stop-check)"
  eq "second stop in a row passes" "" "$OUT"
  # Not JSON, or no session id: no session owns the clone, so nothing to block.
  OUT="$(echo 'not json' | entry _stop-check)"
  hasnt '"decision": "block"'
}

# product-urgent-fixes BR-1, BR-2 (AC-1, AC-2, AC-3): the Stop hook asks only the session that owns the clone; a
# clone with no owner warns; a session that opens another one's clone again becomes its owner, and status shows it.
test_stop_check_asks_only_the_owner_of_the_clone() {
  fixture
  as_session s-one open "$W" app
  as_session s-two open "$W-b" app --branch feat/other-change
  rc_is 0
  local c1 c2
  c1="$(clone)"
  c2="$R/.work/clones/$W-b/app"
  # difference: the record keys are branch.<name>.*, not aiwp.*
  eq "open records the owner" "s-one" "$(rec "$c1" session)"
  export SCAN_EXIT=3
  commit_in "$c1" one.txt one
  commit_in "$c2" two.txt two
  unset SCAN_EXIT
  stop_as s-one
  has '"decision": "block"'
  has "$W/app"
  hasnt "$W-b/app"
  stop_as s-two
  has '"decision": "block"'
  has "$W-b/app"
  hasnt "$W/app[ .]"
  stop_as s-three
  eq "a session with no clone of its own is not asked" "" "$OUT"
  # AC-3: s-three resumes the work of s-one (open again) and becomes its owner; s-one is asked no more.
  as_session s-three open "$W" app
  rc_is 0
  has "(already open)"
  stop_as s-three
  has '"decision": "block"'
  has "$W/app"
  stop_as s-one
  eq "the former owner is not asked" "" "$OUT"
  run status "$W"
  has "owner=s-three"
  # A terminal opening it again leaves the owner as it is.
  run open "$W" app
  # difference: the record keys are branch.<name>.*, not aiwp.*
  eq "a terminal keeps the owner" "s-three" "$(rec "$c1" session)"
  # AC-2: a clone with no owner (opened before the owner was recorded, or by a terminal) warns, never blocks.
  # difference: the record keys are branch.<name>.*, not aiwp.*
  git -C "$c1" config --unset "branch.feat/sample-change.session"
  stop_as s-three
  hasnt '"decision": "block"'
  has '"systemMessage"'
  has "no owning session: $W/app"
  run status "$W"
  has "owner=none"
  # A session id that could break a path or a command is not recorded.
  as_session 'x;rm' open "$W" app
  # difference: the record keys are branch.<name>.*, not aiwp.*
  eq "an invalid id is not recorded" "" "$(rec "$c1" session || true)"
}

test_close_keeps_what_would_be_lost() {
  fixture
  run open "$W" app
  local c
  c="$(clone)"
  commit_in "$c" a.txt a
  printf 'dirty\n' >"$c/d.txt"
  run close "$W"
  rc_is 1
  has "files changed and not committed"
  has "is not in developer"
  rm "$c/d.txt"
  git -C "$R/projects/app" fetch -q origin feat/sample-change
  git -C "$R/projects/app" merge -q --ff-only FETCH_HEAD
  # The effort-ladder counter is part of the work folder; any other file that is no clone is still refused.
  printf '{"attempts": []}\n' >"$R/.work/clones/$W/attempts.json"
  printf 'notes\n' >"$R/.work/clones/$W/notes.txt"
  run close "$W"
  rc_is 1
  has "notes.txt: not a clone made by open"
  hasnt "attempts.json"
  [ -f "$R/.work/clones/$W/attempts.json" ]; check "nothing deleted on a refusal" $?
  rm "$R/.work/clones/$W/notes.txt"
  run close "$W"
  rc_is 0
  has "closed: .work/clones/$W"
  [ ! -e "$R/.work/clones/$W" ]; check "folder deleted, the counter with it" $?
  run open "$W" app
  rc_is 1
  has "already exists on the remote"
  run open "$W" app --branch fix/second-try
  c="$(clone)"
  commit_in "$c" b.txt b
  run close "$W" --discard
  rc_is 0
  [ "$(remote_sha feat/sample-change)" != none ]; check "discard keeps the remote branch" $?
}

# Regression of the port: open prints the state of a project of projects/ (the profile's project_state, its porcelain
# line) and each version with no tag of a POC or tool of its own (custom_repos check), before it opens; both are
# notes, never a failure. The fixture copies neither script, so the other scenarios print none, as before.
test_open_prints_the_state_of_a_project_and_the_tags_of_an_own_repo() {
  fixture
  cat >"$R/scripts/aiwp-project-state.sh" <<'STUB'
#!/usr/bin/env bash
[ "$*" = "--porcelain -- app" ] || exit 2
printf 'project\tapp\tprojects/app\toutdated\t1.2.0\t1.4.0\tm1,m2\tdeveloper\tyes\tdeveloper\tno\tyes\n'
STUB
  cat >"$R/scripts/custom-repos.sh" <<'STUB'
#!/usr/bin/env bash
[ "$*" = "check custom/pocs/demo" ] || exit 2
echo "missing tag: custom/pocs/demo 0.2.0"
echo "ok: something else"
exit 1
STUB
  git init -q -b main "$R/custom/pocs/demo"
  printf 'demo\n' >"$R/custom/pocs/demo/demo.txt"
  git -C "$R/custom/pocs/demo" add -A
  git -C "$R/custom/pocs/demo" commit -q -m base
  run open "$W" app
  rc_is 0
  has "attention: projects/app has a way down pending: a fix merged on main or qa is not in the branch below it yet"
  has "attention: projects/app is on workspace version 1.2.0, the workspace on 1.4.0, with migrations m1, m2 pending. Ask the person for authorization to run /normalize-projects app; the work goes on either way"
  hasnt "custom/pocs/demo"
  run open 2026-11-17-demo-change custom/pocs/demo --branch poc/demo-change
  has "attention: custom/pocs/demo 0.2.0, a published version with no tag; the work goes on"
  hasnt "something else"
  hasnt "is on workspace version"
}

# Fake docker on PATH: records every call in DOCKER_LOG. The state it answers from lives in $STUB: containers/<project>
# (one line: the compose folder; the container is c-<project>, running, web 80/tcp on host port 61500), mounts/<project>
# (the source of one bind of that container),
# res/<kind>.<project> (the lines of docker <kind> ls for that label), config.json (docker compose config --format json).
docker_stub() {
  STUB="$BASE/stub.$CURRENT"
  rm -rf "$STUB"
  mkdir -p "$BASE/bin" "$STUB/containers" "$STUB/res" "$STUB/mounts"
  export STUB
  cat >"$BASE/bin/docker" <<'STUB'
#!/usr/bin/env bash
echo "docker $*" >>"$DOCKER_LOG"
label="com.docker.compose.project"
case "$*" in
  "version "*) [ -z "${DOCKER_DOWN:-}" ] || exit 1; echo 28.0 ;;
  "ps -aq --filter label=$label="*) p="${4##*=}"; [ ! -f "$STUB/containers/$p" ] || echo "c-$p" ;;
  "ps -aq --filter label=$label" | "ps -aq") for f in "$STUB"/containers/*; do [ -f "$f" ] && echo "c-${f##*/}"; done ;;
  "ps --format "*) [ -z "${BUSY:-}" ] || echo "0.0.0.0:$BUSY->80/tcp" ;;
  "inspect -f "*) echo "app-web sha256:aaa" ;;
  "inspect "*)
    shift
    sep=""
    printf '['
    for id in "$@"; do
      p="${id#c-}"
      mounts="[]"
      [ ! -f "$STUB/mounts/$p" ] || mounts="[{\"Source\":\"$(cat "$STUB/mounts/$p")\"}]"
      printf '%s{"Id":"%s","Name":"/%s-web-1","Config":{"Labels":{"%s":"%s","%s.working_dir":"%s","com.docker.compose.service":"web"}},"State":{"Running":true},"NetworkSettings":{"Ports":{"80/tcp":[{"HostIp":"0.0.0.0","HostPort":"61500"}]}},"Mounts":%s}' \
        "$sep" "$id" "$p" "$label" "$p" "$label" "$(cat "$STUB/containers/$p")" "$mounts"
      sep=","
    done
    printf ']\n'
    ;;
  "network ls --filter label=$label="* | "volume ls --filter label=$label="* | "image ls --filter label=$label="*)
    kind="${1}"
    p="${4#label="$label"=}"
    [ ! -f "$STUB/res/$kind.$p" ] || cat "$STUB/res/$kind.$p"
    ;;
  "image ls --format "*) printf 'rollback-20260101-000001\nrollback-20260102-000001\nrollback-20260103-000001\nrollback-20260104-000001\npublished-20260105-000001-abc1234\nlatest\n' ;;
  "image inspect app-web:rollback-latest") [ -z "${NO_ROLLBACK:-}" ]; exit ;;
  compose*" config --format json"* | compose*" config --no-path-resolution --format json"*) cat "$STUB/config.json" ;;
  compose*" config --images"*) echo app-web ;;
  compose*" ps -aq"*) [ -n "${STACK_DOWN:-}" ] || echo c1 ;;
  compose*" up -d --build"*)
    echo "cwd $PWD" >>"$DOCKER_LOG"
    [ -z "${UP_STATE:-}" ] || cp "$UP_STATE" "$FAKE_DOCKER_STATE"
    for a in "$@"; do case "$a" in *.binds.compose.yaml) cp "$a" "$STUB/binds.yaml" ;; esac; done
    [ -z "${UP_FAILS:-}" ] || exit 1
    ;;
esac
exit 0
STUB
  chmod +x "$BASE/bin/docker"
  export DOCKER_LOG="$BASE/docker.$CURRENT.log"
  : >"$DOCKER_LOG"
  unset DOCKER_DOWN BUSY STACK_DOWN NO_ROLLBACK UP_FAILS
}

dock() { # work-branch.py with the docker stub first on PATH; output in OUT
  OUT="$(cd "$R" && PATH="$BASE/bin:$PATH" entry "$@" 2>&1)"
  RC=$?
}

test_status_lists_the_groups_of_each_clone() {
  fixture
  docker_stub
  run open "$W" app
  clone >"$STUB/containers/agent_1116-sample-change"
  echo /elsewhere >"$STUB/containers/agent_0101-other"
  dock status
  rc_is 0
  has "copy: agent_1116-sample-change running 1/1 ports=web:80->61500"
  hasnt "agent_0101-other"
  printf 'name: "agent_1116-sample-change--app"\n' >"$R/.work/clones/$W/agent-app.compose.yaml"
  dock status "$W"
  has "copy: agent_1116-sample-change--app down ports=-"
  DOCKER_DOWN=1 dock status
  rc_is 0
  has "Docker: not reachable"
  [ "$(printf '%s\n' "$OUT" | grep -c 'Docker: not reachable')" -eq 1 ]; check "said once" $?
}

test_close_destroys_only_the_copy_groups_by_label() {
  fixture
  docker_stub
  run open "$W" app
  local g=agent_1116-sample-change
  clone >"$STUB/containers/$g"
  # A project that is not a copy, started by hand in the clone: never touched.
  clone >"$STUB/containers/app"
  echo "${g}_default" >"$STUB/res/network.$g"
  echo "${g}_data" >"$STUB/res/volume.$g"
  printf 'sha256:bbb %s-web:latest\nsha256:ccc other-name:latest\nsha256:ddd <none>:<none>\n' "$g" >"$STUB/res/image.$g"
  echo "app_data" >"$STUB/res/volume.app"
  dock close "$W" --discard
  rc_is 0
  has "destroyed: $g (1 containers, 1 networks, 1 volumes, 2 images)"
  has "kept: app (not a copy group)"
  has "kept: other-name:latest"
  grep -qx "docker rm -f c-$g" "$DOCKER_LOG"; check "containers by label" $?
  grep -qx "docker network rm ${g}_default" "$DOCKER_LOG"; check "networks" $?
  grep -qx "docker volume rm -f ${g}_data" "$DOCKER_LOG"; check "volumes" $?
  grep -qx "docker image rm $g-web:latest" "$DOCKER_LOG"; check "built image" $?
  grep -qx "docker image rm sha256:ddd" "$DOCKER_LOG"; check "untagged image of the group" $?
  grep -q 'other-name\|c-app\|app_data\|label=com.docker.compose.project=app ' "$DOCKER_LOG" &&
    ! grep -q 'rm .*\(other-name\|c-app\|app_data\)' "$DOCKER_LOG"; check "another project removed" $?
  [ ! -e "$R/.work/clones/$W" ]; check "folder closed" $?
}

test_a_name_that_is_not_a_copy_group_is_never_destroyed() {
  fixture
  docker_stub
  echo /x >"$STUB/containers/app"
  echo "app_data" >"$STUB/res/volume.app"
  local name
  for name in app agent_1116 agent_11-x AGENT_1116-x agent_1116-X agent_1116--x/.. claude-cli-agents-tools; do
    OUT="$(PATH="$BASE/bin:$PATH" python3 -I "$R/scripts/agent-copy.py" destroy "$name" 2>&1)"
    RC=$?
    rc_is 1
    has "refused: $name is not a copy group"
  done
  ! grep -q '^docker \(rm\|network rm\|volume rm\|image rm\)' "$DOCKER_LOG"; check "nothing removed" $?
  OUT="$(PATH="$BASE/bin:$PATH" python3 -I "$R/scripts/agent-copy.py" destroy agent_1116-x 2>&1)"
  RC=$?
  rc_is 0
  has "nothing to destroy: agent_1116-x"
  OUT="$(DOCKER_DOWN=1 PATH="$BASE/bin:$PATH" python3 -I "$R/scripts/agent-copy.py" destroy agent_1116-x 2>&1)"
  RC=$?
  rc_is 1
  has "Docker: not reachable: nothing destroyed"
}

# Regression of the port: status prints the playground of each clone (.work/playgrounds/<work>/<clone>, indented) and,
# with no work given, those of .work/playgrounds/final/ before the stale requests; close stops and deletes the work's
# playgrounds (playground.py stop --delete), and one that stays is an attention line, the folder going anyway. A stub
# stands in for scripts/playground.py, which the fixture does not copy.
test_status_and_close_of_the_playgrounds() {
  fixture
  run open "$W" app
  cat >"$R/scripts/playground.py" <<'STUB'
import os, shutil, sys
args = sys.argv[1:]
folder = args[args.index('--folder') + 1]
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'playground.log'), 'a', encoding='utf-8') as log:
    log.write(' '.join(args[:1] + [os.path.basename(folder)] + args[-1:]) + '\n')
if args[0] == 'status':
    if os.path.exists(os.path.join(folder, 'broken')):
        sys.exit(1)
    print(f'playground: {os.path.basename(folder)} running on 127.0.0.1:61600')
elif args[0] == 'stop':
    if os.path.exists(os.path.join(folder, 'stuck')):
        print(f'could not stop {os.path.basename(folder)}')
        sys.exit(1)
    shutil.rmtree(folder)
STUB
  mkdir -p "$R/.work/playgrounds/$W/app" "$R/.work/playgrounds/final/billing--api" "$R/.work/playgrounds/final/web"
  touch "$R/.work/playgrounds/$W/app/playground.json" "$R/.work/playgrounds/final/billing--api/playground.json"
  touch "$R/.work/playgrounds/final/web/playground.json" "$R/.work/playgrounds/final/web/broken"
  run status
  rc_is 0
  has ".work/clones/$W/app  branch=feat/sample-change"
  has "
  playground: app running on 127.0.0.1:61600"
  has "
playground: billing--api running on 127.0.0.1:61600
playground: .work/playgrounds/final/web: its state cannot be read"
  run status "$W"
  hasnt "billing--api"
  mkdir -p "$R/.work/playgrounds/$W/api"
  touch "$R/.work/playgrounds/$W/api/stuck"
  run close "$W"
  rc_is 0
  has "could not stop api"
  has "attention: a playground of .work/playgrounds/$W was not destroyed (above); the folder goes anyway"
  has "closed: .work/clones/$W"
  [ ! -e "$R/.work/playgrounds/$W/app" ]; check "the clone's playground deleted" $?
  [ -d "$R/.work/playgrounds/$W/api" ]; check "the stuck one stays" $?
  [ -d "$R/.work/playgrounds/final/web" ]; check "the final playgrounds untouched" $?
}

test_run_and_status() {
  fixture
  run open "$W" app
  run run "$W/app" -- pwd
  rc_is 0
  has ".work/clones/$W/app"
  run run "$W/app" pwd
  rc_is 2
  run run ../../projects/app -- pwd
  rc_is 1
  has "is not a clone under .work/clones"
  run run "$W/nowhere" -- pwd
  rc_is 1
  has "not found"
  OUT="$(cd "$R" && entry run "$R/projects/app" -- pwd 2>&1)"
  RC=$?
  rc_is 1
  has "is not a clone under .work/clones"
  run status
  has ".work/clones/$W/app  branch=feat/sample-change base=developer ahead=0 not-pushed=0 uncommitted=0"
  # difference: run has no list of commands and asks the judge of place: a path outside the clone is denied, nothing
  # run; a command that reaches a remote is refused with the command to run, here (no run-record.py) as it is.
  run run "$W/app" -- cat "$R/projects/app/app.txt"
  rc_is 1
  has "denied: $R/projects/app/app.txt is outside the work branch path"
  hasnt "v1"
  run run "$W/app" -- git push origin feat/sample-change
  rc_is 1
  has "Nothing was run. Run it yourself in $(cd "$(clone)" && pwd -P)"
  has "git push origin feat/sample-change"
  hasnt "run-record.py"
}

test_open_custom_for_a_poc() {
  fixture
  run open "$W" custom --branch poc/sample
  rc_is 0
  has "has no remote"
  local c
  c="$(clone custom)"
  # difference: the record keys are branch.<name>.*, not aiwp.*
  eq "base of a repo with no developer" main "$(rec "$c" base)"
  hasnt "the git flow is not adopted"
  eq "a clone of custom/ gets the driver of the index" "python3 -I -B '$R/scripts/index.py' merge-driver %O %A %B %P" \
    "$(git -C "$c" config merge.aiwp-index.driver)"
  commit_in "$c" pocs.md poc
  eq "pushed to custom itself" "$(git -C "$c" rev-parse HEAD)" "$(git -C "$R/custom" rev-parse refs/heads/poc/sample)"
}

test_prepush_reads_every_ref_before_the_scanner() {
  fixture
  run open "$W" app
  local c before
  c="$(clone)"
  before="$(remote_sha main)"
  commit_in "$c" a.txt a
  export SCAN_EAT_STDIN=1
  OUT="$(CLAUDECODE=1 git -C "$c" push origin HEAD:refs/heads/feat/sample-change HEAD:refs/heads/main 2>&1)"
  RC=$?
  [ "$RC" -ne 0 ]; check "a second ref to main is still refused" $?
  eq "main untouched" "$before" "$(remote_sha main)"
  git -C "$c" switch -q -c fix/other
  commit_in "$c" s.txt "token LEAKED"
  OUT="$(git -C "$c" push origin feat/sample-change fix/other 2>&1)"
  RC=$?
  [ "$RC" -ne 0 ]; check "a secret in a second ref is still refused" $?
  eq "the secret branch never reached the remote" none "$(remote_sha fix/other)"
  unset SCAN_EAT_STDIN
}

test_prepush_scans_what_the_remote_lacks_not_the_local_tracking_refs() {
  fixture
  # projects/app has a local commit nobody pushed; the remote is unreachable when open runs.
  printf 'TOKEN=LEAKED\n' >"$R/projects/app/local.txt"
  git -C "$R/projects/app" add local.txt
  git -C "$R/projects/app" commit -q -m local
  mv "$BASE/remote.$CURRENT.git" "$BASE/away.git"
  run open "$W" app
  has "could not fetch developer"
  mv "$BASE/away.git" "$BASE/remote.$CURRENT.git"
  local c
  c="$(clone)"
  run push "$W/app"
  rc_is 1
  # difference: wording of a library (leave.py): "a secret in the commits that would leave".
  has "a secret in the commits that would leave"
  eq "nothing reached the remote" none "$(remote_sha feat/sample-change)"
}

test_close_and_stop_look_at_branches_stashes_and_extra_files() {
  fixture
  as_session s-one open "$W" app
  local c
  c="$(clone)"
  export SCAN_EXIT=3
  commit_in "$c" a.txt a
  unset SCAN_EXIT
  git -C "$c" switch -q --detach HEAD~1
  stop_as s-one
  has '"decision": "block"'
  run close "$W"
  rc_is 1
  has "commits not on the remote"
  git -C "$c" switch -q feat/sample-change
  run push "$W/app"
  git -C "$R/projects/app" fetch -q origin feat/sample-change
  git -C "$R/projects/app" merge -q --ff-only FETCH_HEAD
  printf 'wip\n' >"$c/w.txt"
  git -C "$c" stash -q -u
  mkdir -p "$R/.work/clones/$W/notes"
  run close "$W"
  rc_is 1
  has "a stash"
  has "notes: not a clone made by open"
  [ -d "$R/.work/clones/$W" ]; check "nothing deleted" $?
}

test_every_kind_of_env_file_commit_is_refused() {
  fixture
  run open "$W" app
  local c
  c="$(clone)"
  rm -f "$c/.env"
  printf 'K=1\n' >"$c/a.env"
  git -C "$c" add a.env
  git -C "$c" commit -q -m "a.env" >/dev/null 2>&1
  OUT="$(git -C "$c" mv a.env .env 2>&1 && git -C "$c" commit -q -m rename 2>&1)"
  has "carry a local env file"
  git -C "$c" reset -q --hard HEAD~1
  git -C "$c" switch -q -c side
  printf 'K=1\n' >"$c/.env"
  git -C "$c" add -f .env
  git -C "$c" commit -q -m side-env >/dev/null 2>&1
  git -C "$c" switch -q feat/sample-change
  OUT="$(git -C "$c" merge -q --no-ff -m merge side 2>&1)"
  has "carry a local env file"
  [ "$(remote_sha feat/sample-change)" != "$(git -C "$c" rev-parse HEAD)" ]; check "merge with .env not pushed" $?
}

test_a_merge_is_pushed() {
  fixture
  run open "$W" app
  local c
  c="$(clone)"
  git -C "$c" switch -q -c side
  commit_in "$c" s.txt s
  git -C "$c" switch -q feat/sample-change
  commit_in "$c" m.txt m
  git -C "$c" merge -q --no-ff -m merge side >/dev/null 2>&1
  eq "post-merge pushed" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha feat/sample-change)"
}

test_prepush_scans_against_the_remote_being_pushed_to() {
  fixture
  printf 'token=LEAKED\n' >"$R/custom/local.txt"
  git -C "$R/custom" add local.txt
  git -C "$R/custom" commit -q -m local
  run open "$W" custom --branch poc/sample
  local c
  c="$(clone custom)"
  git init -q --bare "$BASE/external.$CURRENT.git"
  OUT="$(git -C "$c" push "$BASE/external.$CURRENT.git" HEAD:refs/heads/x 2>&1)"
  RC=$?
  [ "$RC" -ne 0 ]; check "a push to another remote is scanned against that remote" $?
  # difference: wording of a library (leave.py): "a secret in the commits that would leave", not "in the commits above".
  has "a secret in the commits that would leave"
  ! git -C "$BASE/external.$CURRENT.git" rev-parse -q --verify refs/heads/x >/dev/null; check "nothing reached the other remote" $?
}

test_a_commit_on_a_detached_head_is_not_lost() {
  fixture
  as_session s-one open "$W" app
  local c
  c="$(clone)"
  git -C "$c" switch -q --detach
  printf 'precious\n' >"$c/p.txt"
  git -C "$c" add p.txt
  git -C "$c" commit -q -m precious >/dev/null 2>&1
  stop_as s-one
  has '"decision": "block"'
  run close "$W"
  rc_is 1
  has "commits not on the remote"
  [ -d "$c" ]; check "the clone stays" $?
}

# Creates a repo at projects/$1 with one commit on main and developer, and no remote.
local_repo() {
  git init -q -b main "$R/projects/$1"
  printf '%s\n' "$1" >"$R/projects/$1/readme.txt"
  git -C "$R/projects/$1" add readme.txt
  git -C "$R/projects/$1" commit -q -m base
  git -C "$R/projects/$1" switch -q -c developer
}

# A repo inside a repo: its clone is named after its whole path (/ as --), run and status reach it, a clone opened
# under the last folder (as before) is reused, and a clone folder of another repo with the same name is refused.
test_open_names_a_nested_repo_after_its_path() {
  fixture
  local_repo app/inner
  run open "$W" app/inner
  rc_is 0
  has "path: .work/clones/$W/app--inner"
  # difference: the record keys are branch.<name>.*, not aiwp.*
  eq "source" "$R/projects/app/inner" "$(rec "$(clone app--inner)" source)"
  run run "$W/app--inner" -- git rev-parse --abbrev-ref HEAD
  rc_is 0
  has "feat/sample-change"
  run status "$W"
  has ".work/clones/$W/app--inner  branch=feat/sample-change"
  mv "$(clone app--inner)" "$(clone inner)"
  run open "$W" app/inner
  rc_is 0
  has "path: .work/clones/$W/inner (already open)"
  [ ! -e "$(clone app--inner)" ]; check "no second clone of the same repo" $?
  local w2="2026-11-17-other-change"
  local_repo app--inner
  run open "$w2" app--inner
  rc_is 0
  has "path: .work/clones/$w2/app--inner"
  run open "$w2" app/inner
  rc_is 1
  has ".work/clones/$w2/app--inner exists and is not a clone of app/inner"
  run open "$w2" .
  rc_is 2
}

# AC-1: a fix-main/ clone (/bugfix main) starts from main of the remote (production), never from developer nor from
# a local main behind the remote, and records the base main; the hotfix bridge is gone.
test_open_fix_main_starts_from_the_remote_main() {
  fixture
  local hw="2026-11-17-hotfix-login-null" remote="$BASE/remote.$CURRENT.git" c
  printf 'unreleased\n' >"$R/projects/app/unreleased.txt"
  git -C "$R/projects/app" add unreleased.txt
  git -C "$R/projects/app" commit -q -m "unreleased work"
  git -C "$R/projects/app" push -q origin developer
  rm -rf "$BASE/other"
  git clone -q -b main "$remote" "$BASE/other"
  printf 'released later\n' >"$BASE/other/released.txt"
  git -C "$BASE/other" add released.txt
  git -C "$BASE/other" commit -q -m "released by another release"
  git -C "$BASE/other" push -q origin main
  run open "$hw" app --branch fix-main/login-null
  rc_is 0
  hasnt "hotfix:"
  has "start: fix-main/login-null starts from the tip of main, which has no version tag yet"
  has "pushed: fix-main/login-null"
  has "path: .work/clones/$hw/app"
  c="$R/.work/clones/$hw/app"
  eq "branch" fix-main/login-null "$(git -C "$c" symbolic-ref --short HEAD)"
  eq "starts at the remote main" "$(remote_sha main)" "$(git -C "$c" rev-parse HEAD)"
  if git -C "$c" merge-base --is-ancestor "$(remote_sha developer)" HEAD; then check "no commit of developer" 1; fi
  # difference: the record keys are branch.<name>.*, not aiwp.*
  eq "base recorded" main "$(rec "$c" base)"
  eq "no hotfix mark" "" "$(git -C "$c" config --get aiwp.hotfix)"
  # Regression: git clone --local copied the checked-out developer as a local branch, which close saw as commits off
  # the remote; a fix clone holds only its fix branch.
  eq "only the fix branch" fix-main/login-null "$(git -C "$c" for-each-ref --format='%(refname:short)' refs/heads)"
  run close "$hw"
  rc_is 1
  has "fix-main/login-null is not in main"
  hasnt "commits not on the remote"
  eq "projects/app untouched" developer "$(git -C "$R/projects/app" symbolic-ref --short HEAD)"
  run status "$hw"
  has "branch=fix-main/login-null base=main ahead=0"
  run open "$hw" app --branch fix-main/login-null
  rc_is 0
  has "(already open)"
  run open "$hw" app
  rc_is 1
  has ".work/clones/$hw/app is open already on fix-main/login-null, not feat/hotfix-login-null: use another <work>"
  run open "$W" app
  run open "$W" app --branch fix-main/login-null
  rc_is 1
  has "is open already on feat/sample-change, not fix-main/login-null"
  run open 2026-11-17-other-fix app --branch fix-main/session-expiry
  rc_is 0
  has "pushed: fix-main/session-expiry"
}

# Regression: projects/<repo> cloned with developer as its default branch has no local main; a fix-main/ open read
# refs/heads/main, exited 128 and left a half-made clone behind.
test_open_fix_main_without_a_local_main() {
  fixture
  local hw="2026-11-17-hotfix-no-local-main" c
  git -C "$R/projects/app" branch -q -D main
  run open "$hw" app --branch fix-main/no-local-main
  rc_is 0
  has "pushed: fix-main/no-local-main"
  c="$R/.work/clones/$hw/app"
  eq "branch" fix-main/no-local-main "$(git -C "$c" symbolic-ref --short HEAD)"
  eq "starts at the remote main" "$(remote_sha main)" "$(git -C "$c" rev-parse HEAD)"
  eq "projects/app still has no local main" "" "$(git -C "$R/projects/app" branch --list main)"
}

# AC-8: a repo with no main stops a fix-main/ open with a warning, and nothing is created for any repo; a repo with no
# developer (before the adoption) is no reason to stop any more: the bridge that needed it is gone.
test_open_fix_main_refuses_a_repo_without_main_or_developer() {
  fixture
  local hw="2026-11-17-hotfix-login-null" remote="$BASE/remote.$CURRENT.git"
  git -C "$remote" update-ref -d refs/heads/main
  run open "$hw" app --branch fix-main/login-null
  rc_is 1
  has "app has no main on its remote: a fix-main/ branch starts from the last version of main; nothing was created"
  [ ! -e "$R/.work/clones/$hw" ]; check "no clone folder" $?
  eq "no branch on the remote" none "$(remote_sha fix-main/login-null)"
  local_repo solo
  git -C "$R/projects/solo" branch -q -D main
  run open "$hw" solo --branch fix-main/login-null
  rc_is 1
  has "solo has no main: a fix-main/ branch starts from the last version of main"
  # Several repos: one refused, none created.
  local_repo good
  run open "$hw" good solo --branch fix-main/login-null
  rc_is 1
  [ ! -e "$R/.work/clones/$hw" ]; check "nothing created for the good repo either" $?
  # Regression: a repo that does not exist stops the check of the others, never passes as an empty folder.
  run open "$hw" good missing --branch fix-main/login-null
  rc_is 1
  has "repo not found: missing"
  hasnt "missing has no main"
  [ ! -e "$R/.work/clones/$hw" ]; check "nothing created with a missing repo" $?
  run open "$hw" good --from-main
  rc_is 2
  has "unknown option: --from-main"
  run open "$hw" good --branch fix-main/main
  rc_is 2
  has "the slug cannot be a base (main)"
  [ ! -e "$R/.work/clones/$hw" ]; check "still nothing created" $?
  run open "$hw" good --branch fix-main/login-null
  rc_is 0
  has "attention: good has no remote"
  eq "no remote: from the local main" "$(git -C "$R/projects/good" rev-parse main)" "$(git -C "$R/.work/clones/$hw/good" rev-parse HEAD)"
}

# The index of custom/ (scripts/index.py on custom/, the clock fixed) and a request committed in requests/to-do/ with
# its entry, ready to start (extra arguments are fields).
ixc() { (cd "$R" && AIWP_INDEX_NOW="${AIWP_INDEX_NOW:-2026-12-06T10:00:00Z}" python3 -I -B scripts/index.py --root custom "$@"); }
todo_request() { # name, field=value...
  local name="$1"
  shift
  mkdir -p "$R/custom/requests/to-do"
  printf '# %s\n' "$name" >"$R/custom/requests/to-do/$name.md"
  ixc add request "$name" summary="the $name request" ready=true "$@" >/dev/null || echo "FAIL fixture: add $name"
  git -C "$R/custom" add -- requests/index.json "requests/to-do/$name.md"
  git -C "$R/custom" commit -q -m "add $name" -- requests/index.json "requests/to-do/$name.md"
}
custom_remote() {
  git init -q --bare -b main "$BASE/custom.$CURRENT.git"
  git -C "$R/custom" remote add origin "$BASE/custom.$CURRENT.git"
  git -C "$R/custom" push -q origin main
}
custom_commits() { git -C "$R/custom" rev-list --count HEAD; }
custom_title() { git -C "$R/custom" log -1 --format=%s; }
# The state of custom/ the tests compare: HEAD and the porcelain status with untracked files.
custom_state() { git -C "$R/custom" rev-parse HEAD; git -C "$R/custom" status --porcelain --untracked-files=all; }
# A field of a request's entry in the index, as JSON.
entry_field() { ixc show "request:$1" --json | python3 -I -c 'import json, sys; print(json.dumps(json.load(sys.stdin)["item"].get(sys.argv[1])))' "$2"; }
# The paths a commit of custom/ changes, renames as R<score>, sorted.
custom_paths() { git -C "$R/custom" show -M --format= --name-status "${1:-HEAD}" | LC_ALL=C sort; }

# AC-1 of index-json part 3: open --request moves the request to-do -> doing through the index, in one commit holding
# the rename (content 100% equal) and its entry, pushed; resuming makes no second commit.
test_open_request_moves_it_to_doing_once() {
  fixture
  custom_remote
  todo_request r
  local before
  before="$(custom_commits)"
  export CLAUDECODE=1
  run open "$W" app --request r.md
  unset CLAUDECODE
  rc_is 0
  has "path: .work/clones/$W/app"
  has "shape: ok"
  has "committed in custom/"
  has "chore(requests): start r"
  has "pushed: custom/ main"
  # W-6: the commit it sits on (the request added, not pushed) leaves with it, named.
  has "  with a commit it sits on, not a transition of the index: $(git -C "$R/custom" log -1 --format=%h HEAD~1) add r"
  has "request: custom/requests/doing/r.md (in progress in .work/clones/$W)"
  [ -f "$R/custom/requests/doing/r.md" ] && [ ! -e "$R/custom/requests/to-do/r.md" ]; check "moved to doing/" $?
  eq "one commit in custom/" "$((before + 1))" "$(custom_commits)"
  eq "start commit title" "chore(requests): start r" "$(custom_title)"
  git -C "$R/custom" log -1 --format=%B | grep -q "in progress: .work/clones/$W, branch feat/sample-change, repos app"; check "body names the work" $?
  git -C "$R/custom" log -1 --format=%B | grep -qx '\[#automatic-agent-commit\]'; check "agent trailer inside Claude Code" $?
  eq "the rename and its entry only" "$(printf 'M\trequests/index.json\nR100\trequests/to-do/r.md\trequests/doing/r.md')" "$(custom_paths)"
  eq "the entry is doing" '"doing"' "$(entry_field r status)"
  eq "one history entry more" 2 "$(ixc history r | wc -l | tr -d ' ')"
  eq "custom/ clean" "" "$(git -C "$R/custom" status --porcelain)"
  eq "pushed to the remote of custom/" "$(git -C "$R/custom" rev-parse HEAD)" "$(git -C "$BASE/custom.$CURRENT.git" rev-parse main)"
  eq "the work records it" "custom/requests/doing/r.md" "$(cat "$R/.work/clones/$W/.request")"
  run status
  has ".work/clones/$W  request=custom/requests/doing/r.md"
  has ".work/clones/$W/app  branch=feat/sample-change"
  hasnt "stale:"
  # Resume in the same work: found in doing through the index, the clone reused, no new commit.
  run open "$W" app --request r
  rc_is 0
  has "(already open)"
  eq "no second start commit" "$((before + 1))" "$(custom_commits)"
  run open "$W" app --request custom/requests/doing/r.md
  rc_is 0
  eq "the path form too" "$((before + 1))" "$(custom_commits)"
}

# A request held only by the person's decision (its required after not delivered: index eligible exit 3): open
# --request and start refuse it naming the reasons and the option, nothing created or committed; open --request
# --start-anyway starts it, the reasons in its history entry (accepted) and in the commit body; an idea stays refused
# with the option; --start-anyway without --request is a usage error.
test_open_request_start_anyway_by_the_person_s_decision() {
  fixture
  todo_request b
  todo_request a 'after=[{"name": "b", "order": "required"}]'
  todo_request idea 'after=[{"name": "b", "order": "required"}]'
  ixc set idea ready=false >/dev/null
  git -C "$R/custom" commit -q -m "idea not ready" -- requests/index.json
  local state
  state="$(custom_state)"
  run open "$W" app --request a
  rc_is 1
  has "request:a starts only with the person's decision: required b is to-do; /request asks it (open --start-anyway); nothing was created"
  [ ! -e "$R/.work/clones/$W" ]; check "nothing cloned" $?
  run start a
  rc_is 1
  has "request:a starts only with the person's decision: required b is to-do; /request asks it (start --start-anyway)"
  eq "custom/ unchanged" "$state" "$(custom_state)"
  run open "$W" app --start-anyway
  rc_is 2
  has "--start-anyway goes only with --request"
  run open "$W" app --request idea --start-anyway
  rc_is 1
  has "ready is not true"
  eq "custom/ unchanged by the refusals" "$state" "$(custom_state)"
  run open "$W" app --request a --start-anyway
  rc_is 0
  has "chore(requests): start a"
  eq "the entry is doing" '"doing"' "$(entry_field a status)"
  git -C "$R/custom" log -1 --format=%B | grep -qxF -- "- started by the person's decision, out of: required b is to-do"
  check "the body names the decision" $?
  case "$(ixc history a | tail -n 1)" in *"-> doing  accepted: required b is to-do") check "accepted in history" 0 ;; *) check "accepted in history" 1 ;; esac
  eq "the rename and its entry only" "$(printf 'M\trequests/index.json\nR100\trequests/to-do/a.md\trequests/doing/a.md')" "$(custom_paths)"
  # In doing it resumes: the option changes nothing.
  run open "$W" app --request a --start-anyway
  rc_is 0
  has "(already open)"
}

test_open_request_commits_an_untracked_request_then_moves_it() {
  fixture
  mkdir -p "$R/custom/requests/to-do"
  printf '# U, written by hand\n' >"$R/custom/requests/to-do/u.md"
  ixc add request u summary="by hand" ready=true >/dev/null
  # Unrelated work in custom/: an untracked note, a staged file and a changed tracked one stay as they are.
  printf 'draft\n' >"$R/custom/notes.md"
  printf 'staged\n' >"$R/custom/staged.md"
  git -C "$R/custom" add -- staged.md
  printf 'changed\n' >>"$R/custom/README.md"
  local before
  before="$(custom_commits)"
  run open "$W" app --request u
  rc_is 0
  has "committed in custom/: "
  has "chore(requests): add u"
  has "chore(requests): start u"
  has "request: custom/requests/doing/u.md (in progress in .work/clones/$W)"
  [ -f "$R/custom/requests/doing/u.md" ] && [ ! -e "$R/custom/requests/to-do/u.md" ]; check "moved to doing/" $?
  eq "two commits in custom/" "$((before + 2))" "$(custom_commits)"
  eq "the add commit holds the request and its entry" "$(printf 'A\trequests/index.json\nA\trequests/to-do/u.md')" "$(custom_paths HEAD~1)"
  eq "the file as written" "# U, written by hand" "$(git -C "$R/custom" show HEAD~1:requests/to-do/u.md)"
  eq "then the rename and the entry" "$(printf 'M\trequests/index.json\nR100\trequests/to-do/u.md\trequests/doing/u.md')" "$(custom_paths)"
  grep -q "^validate --only secrets --path custom --files " "$VALIDATE_LOG"; check "the files were scanned" $?
  eq "the rest of custom/ untouched" "A  staged.md
 M README.md
?? notes.md" "$(git -C "$R/custom" status --porcelain --untracked-files=all | sort)"
  eq "staged.md still staged, not committed" "staged" "$(git -C "$R/custom" show :staged.md)"
  eq "the work records it" "custom/requests/doing/u.md" "$(cat "$R/.work/clones/$W/.request")"
}

test_open_request_commits_a_changed_request_then_moves_it() {
  fixture
  todo_request c
  printf 'more, not committed\n' >>"$R/custom/requests/to-do/c.md"
  printf 'draft\n' >"$R/custom/notes.md"
  local before
  before="$(custom_commits)"
  run open "$W" app --request c.md
  rc_is 0
  has "chore(requests): add c"
  has "chore(requests): start c"
  eq "two commits in custom/" "$((before + 2))" "$(custom_commits)"
  eq "the change committed first" "M	requests/to-do/c.md" "$(custom_paths HEAD~1)"
  eq "with the text on disk" "# c
more, not committed" "$(git -C "$R/custom" show HEAD:requests/doing/c.md)"
  eq "then the rename" "$(printf 'M\trequests/index.json\nR100\trequests/to-do/c.md\trequests/doing/c.md')" "$(custom_paths)"
  eq "only notes.md left out" "?? notes.md" "$(git -C "$R/custom" status --porcelain --untracked-files=all)"
  # A committed request needs no scan: the next one goes straight to the rename.
  rm -f "$VALIDATE_LOG"
  todo_request d
  run open 2026-11-17-other app --branch feat/other --request d
  rc_is 0
  hasnt "chore(requests): add d"
  [ ! -e "$VALIDATE_LOG" ]; check "no scan of a committed request" $?
  # Another entry changed and not committed in requests/index.json: refused before any clone, nothing changed.
  printf 'by hand\n' >>"$R/custom/requests/to-do/e.md"
  ixc add request e summary=e ready=true >/dev/null
  ixc set d priority=high >/dev/null
  local state
  state="$(custom_state)"
  run open 2026-11-18-third app --branch feat/third --request e
  rc_is 1
  has "cannot be committed as request:e alone"
  has "request:d: its entry changed, and it is not an item of this operation"
  [ ! -e "$R/.work/clones/2026-11-18-third" ]; check "nothing cloned" $?
  eq "custom/ unchanged" "$state" "$(custom_state)"
}

test_open_request_with_a_secret_is_refused_with_nothing_changed() {
  fixture
  mkdir -p "$R/custom/requests/to-do"
  # An invented token in the shape gitleaks' github-pat rule finds, built at run time so no file holds it.
  printf '# S\ntoken: %s%s\n' "ghp_" "0123456789abcdefghijABCDEFGHIJabcdef" >"$R/custom/requests/to-do/s.md"
  ixc add request s summary=s ready=true >/dev/null
  printf 'draft\n' >"$R/custom/notes.md"
  local before
  before="$(custom_state)"
  run open "$W" app --request s
  rc_is 1
  has "leaks found"
  has "holds a secret"
  hasnt "ghp_0123"
  [ ! -e "$R/.work/clones/$W" ]; check "nothing cloned" $?
  eq "no branch on the remote" none "$(remote_sha feat/sample-change)"
  eq "custom/ unchanged" "$before" "$(custom_state)"
  [ ! -e "$R/custom/requests/doing" ]; check "nothing moved" $?
  # The same file tracked, with the secret as a change not committed: refused the same way.
  rm -f "$R/custom/requests/to-do/s.md" "$R/custom/requests/index.json"
  todo_request t
  printf 'token: %s%s\n' "ghp_" "0123456789abcdefghijABCDEFGHIJabcdef" >>"$R/custom/requests/to-do/t.md"
  before="$(custom_state)"
  run open "$W" app --request t
  rc_is 1
  has "custom/requests/to-do/t.md holds a secret"
  eq "custom/ unchanged again" "$before" "$(custom_state)"
  [ ! -e "$R/.work/clones/$W" ]; check "still nothing cloned" $?
}

test_open_request_refuses_when_the_scan_cannot_run() {
  fixture
  mkdir -p "$R/custom/requests/to-do"
  printf '# U\n' >"$R/custom/requests/to-do/u.md"
  ixc add request u summary=u ready=true >/dev/null
  local before
  before="$(custom_state)"
  export DOCKER_INFO_EXIT=1
  run open "$W" app --request u
  unset DOCKER_INFO_EXIT
  rc_is 1
  has "the secret scan of custom/requests/to-do/u.md did not run (Docker did not respond)"
  has "commit it and requests/index.json by path in custom/"
  [ ! -e "$VALIDATE_LOG" ]; check "validate not called without Docker" $?
  [ ! -e "$R/.work/clones/$W" ]; check "nothing cloned" $?
  eq "custom/ unchanged" "$before" "$(custom_state)"
  # validate.sh failing with no finding (a tool error) is no pass either.
  printf '#!/usr/bin/env bash\necho "FAIL secrets: image pull failed"\nexit 1\n' >"$BASE/validate.sh"
  run open "$W" app --request u
  rc_is 1
  has "the secret scan of custom/requests/to-do/u.md did not run"
  eq "custom/ still unchanged" "$before" "$(custom_state)"
  # Ignored by custom/.gitignore: refused before any scan.
  printf 'requests/to-do/i.md\n' >"$R/custom/.gitignore"
  printf '# I\n' >"$R/custom/requests/to-do/i.md"
  ixc add request i summary=i ready=true >/dev/null
  run open "$W" app --request i
  rc_is 1
  has "custom/requests/to-do/i.md is ignored by git in custom/"
  [ ! -e "$R/.work/clones/$W" ]; check "still nothing cloned" $?
}

test_open_request_refuses_before_anything_is_created() {
  fixture
  todo_request c
  run open "$W" app --request nope.md
  rc_is 1
  has "request not found in the index of custom/: nope"
  run open "$W" app --request .work/request.md
  rc_is 2
  run open "$W" app --request custom/requests/qa/c.md
  rc_is 2
  run open "$W" app --request
  rc_is 2
  run open "$W" app --request custom/requests/doing/c.md
  rc_is 1
  has "request:c is to-do (custom/requests/to-do/c.md), not in doing/"
  # A required predecessor still pending, an idea not ready: refused, naming why.
  todo_request first
  todo_request second 'after=[{"name":"first","order":"required"}]'
  run open "$W" app --request second
  rc_is 1
  has "request:second starts only with the person's decision: required first is to-do; /request asks it"
  todo_request idea ready=false
  run open "$W" app --request idea
  rc_is 1
  has "ready"
  # A file of the same name in doing/: refused.
  mkdir -p "$R/custom/requests/doing"
  printf '# C in progress\n' >"$R/custom/requests/doing/c.md"
  run open "$W" app --request c
  rc_is 1
  has "custom/requests/doing/c.md exists: that request is in progress"
  rm -f "$R/custom/requests/doing/c.md"
  [ ! -e "$R/.work/clones/$W" ]; check "nothing created" $?
  eq "no branch on the remote" none "$(remote_sha feat/sample-change)"
  eq "c did not move" '"to-do"' "$(entry_field c status)"
  # Merged already: refused.
  ixc move first dev >/dev/null
  git -C "$R/custom" add -A
  git -C "$R/custom" commit -q -m "first merged"
  run open "$W" app --request first
  rc_is 1
  has "request:first is in dev: it was merged and does not run again"
  # Another work records the request in doing/; a work that records another request.
  run open "$W" app --request c
  rc_is 0
  run open 2026-11-17-other app --branch feat/other --request c
  rc_is 1
  # difference: wording of a library (link.py): "resume it there, or start it over".
  has "is in progress in .work/clones/$W: resume it there, or start it over"
  [ ! -e "$R/.work/clones/2026-11-17-other" ]; check "no other work created" $?
  todo_request d
  run open "$W" app --request d
  rc_is 1
  has ".work/clones/$W records another request (custom/requests/doing/c.md)"
  eq "d did not move" '"to-do"' "$(entry_field d status)"
}

# A stand-in for scripts/index.py that runs the real one, then, after the command named in FAKE_INDEX_ON (move or
# set), spoils what it wrote as FAKE_INDEX says: field (a field of the item's entry no move changes), other (another
# entry), content (the item's file), so the commit is not the operation alone and the shape check refuses it.
fake_index() {
  mv "$R/scripts/index.py" "$R/scripts/index-real.py"
  cat >"$R/scripts/index.py" <<'PY'
import json, os, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__))
code = subprocess.call([sys.executable, '-I', '-B', os.path.join(here, 'index-real.py'), *sys.argv[1:]])
argv = sys.argv[1:]
on, how = os.environ.get('FAKE_INDEX_ON'), os.environ.get('FAKE_INDEX')
if code == 0 and on and how and on in argv:
    root = argv[argv.index('--root') + 1]
    name = argv[argv.index(on) + 1].split(':')[-1]
    path = os.path.join(root, 'requests', 'index.json')
    data = json.load(open(path))
    for item in data['items']:
        if how == 'field' and item['name'] == name:
            item['priority'] = 'low'
        if how == 'other' and item['name'] != name:
            item['summary'] = 'changed by another hand'
        if how == 'content' and item['name'] == name:
            with open(os.path.join(os.path.dirname(root), item['path']), 'a') as handle:
                handle.write('one more line\n')
    if how != 'content':
        with open(path, 'w') as handle:
            json.dump(data, handle, indent=2)
            handle.write('\n')
sys.exit(code)
PY
}

# AC-1: a start commit with any other difference than the rename and the entry's move is refused before HEAD moves:
# nothing is committed or pushed, and the move is put back while it is still what the script wrote.
test_open_request_refuses_a_commit_that_is_not_the_move_alone() {
  fixture
  custom_remote
  todo_request r
  todo_request o
  git -C "$R/custom" push -q origin main
  fake_index
  local state remote how w
  state="$(custom_state)"
  remote="$(git -C "$BASE/custom.$CURRENT.git" rev-parse main)"
  for how in field other; do
    w="2026-11-2$([ "$how" = field ] && echo 0 || echo 1)-$how"
    FAKE_INDEX_ON=move FAKE_INDEX=$how run open "$w" app --branch "feat/$how" --request r
    rc_is 1
    has "is not that operation alone"
    has "the move written on disk was put back"
    has "the commit of the move of request:r to doing was refused"
    hasnt "pushed: custom/"
    eq "$how: custom/ as it was" "$state" "$(custom_state)"
    eq "$how: nothing pushed" "$remote" "$(git -C "$BASE/custom.$CURRENT.git" rev-parse main)"
  done
  has "FAIL shape: request:o: its entry changed, and it is not an item of this operation"
  FAKE_INDEX_ON=move FAKE_INDEX=field run open 2026-11-22-again app --branch feat/again --request r
  has "FAIL shape: request:r: field priority changed"
  # The file's content changed: not a pure rename; what is no longer the script's is left on disk, and named.
  FAKE_INDEX_ON=move FAKE_INDEX=content run open 2026-11-23-content app --branch feat/content --request r
  rc_is 1
  has "is not a pure rename: its content changed"
  # difference: a refused transition commit is rolled back in full by transition.py, the operation's own writes
  # included, so the content changed by the operation is put back too and custom/ is as it was.
  has "the move written on disk was put back"
  eq "content: custom/ as it was" "$state" "$(custom_state)"
  eq "content: HEAD as it was" "$(printf '%s' "$state" | head -n 1)" "$(git -C "$R/custom" rev-parse HEAD)"
  eq "content: nothing pushed" "$remote" "$(git -C "$BASE/custom.$CURRENT.git" rev-parse main)"
}

test_close_discard_puts_the_request_back_in_to_do() {
  fixture
  todo_request r
  run open "$W" app --request r
  local c before
  c="$(clone)"
  commit_in "$c" a.txt half-done
  # A file of the same name in to-do/, or a change not committed in doing/ or in the index: refused, nothing deleted.
  printf '# another r\n' >"$R/custom/requests/to-do/r.md"
  run close "$W" --discard
  rc_is 1
  has "custom/requests/to-do/r.md exists"
  [ -d "$c" ]; check "folder kept" $?
  rm -f "$R/custom/requests/to-do/r.md"
  printf 'not committed\n' >>"$R/custom/requests/doing/r.md"
  run close "$W" --discard
  rc_is 1
  has "has changes not committed"
  [ -d "$c" ]; check "folder kept again" $?
  git -C "$R/custom" checkout -q -- requests/doing/r.md
  printf ' ' >>"$R/custom/requests/index.json"
  run close "$W" --discard
  rc_is 1
  has "custom/ has changes not committed in what this commit would hold"
  [ -d "$c" ]; check "folder kept a third time" $?
  git -C "$R/custom" checkout -q -- requests/index.json
  before="$(custom_commits)"
  run close "$W" --discard
  rc_is 0
  has "closed: .work/clones/$W"
  has "shape: ok"
  has "attention: custom/ has no remote: the commit stays in custom/"
  has "request: custom/requests/to-do/r.md (pending again)"
  [ -f "$R/custom/requests/to-do/r.md" ] && [ ! -e "$R/custom/requests/doing/r.md" ]; check "back in to-do" $?
  eq "one commit in custom/" "$((before + 1))" "$(custom_commits)"
  eq "put back title" "chore(requests): put back r" "$(custom_title)"
  eq "the rename and its entry only" "$(printf 'M\trequests/index.json\nR100\trequests/doing/r.md\trequests/to-do/r.md')" "$(custom_paths)"
  eq "the entry is to-do" '"to-do"' "$(entry_field r status)"
  ! git -C "$R/custom" log -1 --format=%B | grep -q '\[#automatic-agent-commit\]'; check "no agent trailer outside Claude Code" $?
  eq "custom/ clean" "" "$(git -C "$R/custom" status --porcelain)"
  [ "$(remote_sha feat/sample-change)" != none ]; check "discard keeps the remote branch" $?
  run close 2026-11-17-none --start-over
  rc_is 2
  run close "$W" --bogus
  rc_is 2
}

# AC-1: the put back with any other difference is refused: nothing committed or pushed, the move put back.
test_close_discard_refuses_a_commit_that_is_not_the_move_alone() {
  fixture
  custom_remote
  todo_request r
  todo_request o
  git -C "$R/custom" push -q origin main
  run open "$W" app --request r
  rc_is 0
  fake_index
  local state remote
  state="$(custom_state)"
  remote="$(git -C "$BASE/custom.$CURRENT.git" rev-parse main)"
  FAKE_INDEX_ON=move FAKE_INDEX=other run close "$W" --discard
  rc_is 1
  has "FAIL shape: request:o: its entry changed"
  has "the move written on disk was put back"
  has "the request stays in doing/"
  eq "custom/ as it was" "$state" "$(custom_state)"
  eq "nothing pushed" "$remote" "$(git -C "$BASE/custom.$CURRENT.git" rev-parse main)"
}

test_status_names_the_request_and_flags_stale_doing_files() {
  fixture
  todo_request old
  ixc move old doing >/dev/null
  git -C "$R/custom" add -A
  git -C "$R/custom" commit -q -m "old in doing"
  todo_request r
  run status
  has "no clone under .work/clones/"
  has "stale: custom/requests/doing/old.md (no open work records it: /request old.md resumes it or starts over)"
  run open "$W" app --request r
  run status
  has ".work/clones/$W  request=custom/requests/doing/r.md"
  has "stale: custom/requests/doing/old.md"
  hasnt "stale: custom/requests/doing/r.md"
  run status "$W"
  has ".work/clones/$W  request=custom/requests/doing/r.md"
  hasnt "stale:"
  # The file left doing/ while the work stays open: named missing.
  git -C "$R/custom" mv requests/doing/r.md requests/r2.md
  run status
  has ".work/clones/$W  request=custom/requests/doing/r.md (missing)"
  # A plain close after the work merged: the work goes; a file still in doing/ becomes stale.
  git -C "$R/custom" mv requests/r2.md requests/doing/r.md
  git -C "$R/projects/app" fetch -q origin feat/sample-change
  git -C "$R/projects/app" merge -q --ff-only FETCH_HEAD
  run close "$W"
  rc_is 0
  has "attention: custom/requests/doing/r.md is still in doing/: /merge moves it to dev/"
  run status
  has "stale: custom/requests/doing/r.md"
}

test_start_over_deletes_the_work_and_its_remote_branch() {
  fixture
  todo_request r
  run open "$W" app --request r
  local c dev before w2="2026-11-17-sample-change"
  c="$(clone)"
  dev="$(remote_sha developer)"
  commit_in "$c" a.txt half-done
  printf -- '---\n\n## Stopped — 2026-11-16\n\nwave 1 done\n' >>"$R/custom/requests/doing/r.md"
  git -C "$R/custom" commit -q -m stopped -- requests/doing/r.md
  # Someone else pushed to the branch: the lease keeps it, nothing deleted.
  git clone -q -b feat/sample-change "$BASE/remote.$CURRENT.git" "$BASE/other.$CURRENT"
  git -C "$BASE/other.$CURRENT" commit -q --allow-empty -m "from elsewhere"
  git -C "$BASE/other.$CURRENT" push -q origin feat/sample-change
  run close "$W" --discard --start-over
  rc_is 1
  has "could not be deleted on the remote"
  [ -d "$c" ]; check "folder kept" $?
  eq "branch kept" "$(git -C "$BASE/other.$CURRENT" rev-parse HEAD)" "$(remote_sha feat/sample-change)"
  git -C "$c" pull -q --no-rebase --no-edit origin feat/sample-change
  before="$(custom_commits)"
  run close "$W" --discard --start-over
  rc_is 0
  # difference: wording of a library (life.py): the line ends "(start over)", not the clone's name.
  has "deleted on the remote: feat/sample-change (start over)"
  has "closed: .work/clones/$W"
  has "request: custom/requests/doing/r.md stays in doing/"
  [ ! -e "$R/.work/clones/$W" ]; check "no old work folder" $?
  eq "no remote branch" none "$(remote_sha feat/sample-change)"
  eq "developer untouched" "$dev" "$(remote_sha developer)"
  eq "still in doing/" "Discarded on $(date +%Y-%m-%d): started over." "$(tail -n 1 "$R/custom/requests/doing/r.md")"
  eq "one commit in custom/" "$((before + 1))" "$(custom_commits)"
  eq "start over title" "chore(requests): start over r" "$(custom_title)"
  eq "custom/ clean" "" "$(git -C "$R/custom" status --porcelain)"
  eq "the entry still doing" '"doing"' "$(entry_field r status)"
  # The new clone: same branch name, from the base, no start commit.
  run open "$w2" app --branch feat/sample-change --request r
  rc_is 0
  has "pushed: feat/sample-change"
  eq "new clone from the base" "$(git -C "$R/projects/app" rev-parse developer)" "$(git -C "$R/.work/clones/$w2/app" rev-parse HEAD)"
  eq "no new commit in custom/" "$((before + 1))" "$(custom_commits)"
  eq "the new work records it" "custom/requests/doing/r.md" "$(cat "$R/.work/clones/$w2/.request")"
  # A ## Stopped section already marked: no second line, no commit.
  run close "$w2" --discard --start-over
  rc_is 0
  eq "no second Discarded line" 1 "$(grep -c '^Discarded on' "$R/custom/requests/doing/r.md")"
  eq "no commit for an unchanged file" "$((before + 1))" "$(custom_commits)"
}

test_resume_opens_the_remote_branch_when_the_folder_is_gone() {
  fixture
  todo_request r
  run open "$W" app --request r
  local c sha before
  c="$(clone)"
  commit_in "$c" a.txt wave-one
  sha="$(git -C "$c" rev-parse HEAD)"
  rm -rf "${R:?}/.work/clones/$W"
  before="$(custom_commits)"
  run status
  has "stale: custom/requests/doing/r.md"
  run open "$W" app --request r
  rc_is 1
  has "already exists on the remote of app: choose another --branch (or --resume to go on with it)"
  run open "$W" app --request r --resume
  rc_is 0
  # difference: wording of a library (life.py): the remote is named, "from origin".
  has "resumed: feat/sample-change from origin"
  eq "on the remote branch" "$sha" "$(git -C "$c" rev-parse HEAD)"
  eq "no commit in custom/" "$before" "$(custom_commits)"
  commit_in "$c" b.txt wave-two
  has "aiwp: pushed feat/sample-change"
  eq "the next commit is pushed" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha feat/sample-change)"
  run status "$W"
  has "not-pushed=0"
  run open 2026-11-17-fresh app --branch feat/fresh --resume
  rc_is 0
  has "attention: feat/fresh is not on the remote of app: it starts from developer"
}

# What phase 1 and phase 2 of the gate leave for merged, without running them: the clone's HEAD recorded as the sha
# phase 1 judged, kept by a passed phase 2 (.work/clones/<work>/.gate-<clone>.merged; .gate-<clone> while phase 2 has not
# passed), and developer of projects/<repo> and of its remote at it.
gate_passed() { # clone
  local c sha
  c="$(clone "${1:-app}")"
  sha="$(git -C "$c" rev-parse HEAD)"
  rm -f "$R/.work/clones/$W/.gate-${1:-app}"
  printf '%s %s %s\n' "$sha" "$(git -C "$R/projects/app" rev-parse developer)" "$(date +%s)" \
    >"$R/.work/clones/$W/.gate-${1:-app}.merged"
  git -C "$R/projects/app" fetch -q origin feat/sample-change
  git -C "$R/projects/app" merge -q --ff-only "$sha"
  git -C "$R/projects/app" push -q origin developer
}
execution() { printf -- '\n---\n\n## Execution — 2026-12-06, merged into developer\n\n%s\n' "$2" >>"$R/custom/requests/$1"; }

# BR-2 and AC-1 of index-json part 3: /merge's merged takes the request doing -> dev with its Execution block in one
# commit of custom/, recording the repo with the sha phase 1 judged; run again it says already; a later merge of the
# same repo replaces its sha; anything else in the commit refuses it, nothing pushed.
test_merged_moves_the_request_to_dev_with_the_judged_sha() {
  fixture
  custom_remote
  todo_request r
  git -C "$R/custom" push -q origin main
  run open "$W" app --request r
  rc_is 0
  local c sha before
  c="$(clone)"
  commit_in "$c" a.txt "done"
  # Before phase 1: refused, nothing changed.
  run merged "$W/app"
  rc_is 1
  has "phase 1 of the gate has not passed for $W/app"
  sha="$(git -C "$c" rev-parse HEAD)"
  printf '%s x 0\n' "$sha" >"$R/.work/clones/$W/.gate-app"
  run merged "$W/app"
  rc_is 1
  has "developer of projects/app does not hold $sha yet: run phase 2 first"
  gate_passed app
  execution doing/r.md "- AC-1 proven: the test of a.txt"
  printf ' ' >>"$R/custom/requests/index.json"
  run merged "$W/app"
  rc_is 1
  has "changes not committed in what this commit would hold"
  git -C "$R/custom" checkout -q -- requests/index.json
  rm -f "$VALIDATE_LOG"
  before="$(custom_commits)"
  export CLAUDECODE=1
  run merged "$W/app"
  unset CLAUDECODE
  rc_is 0
  has "shape: ok"
  has "chore(requests): merged r into developer"
  has "pushed: custom/ main"
  has "request: custom/requests/dev/r.md (dev; app at ${sha:0:12})"
  grep -q "^validate --only secrets --path custom --files " "$VALIDATE_LOG"; check "the Execution block was scanned" $?
  eq "one commit" "$((before + 1))" "$(custom_commits)"
  eq "its paths" "$(printf 'D\trequests/doing/r.md\nA\trequests/dev/r.md\nM\trequests/index.json' | LC_ALL=C sort)" \
    "$(git -C "$R/custom" show --no-renames --format= --name-status HEAD | LC_ALL=C sort)"
  git -C "$R/custom" log -1 --format=%B | grep -q "app at ${sha:0:12}, the commit phase 1 judged"; check "body names the sha" $?
  git -C "$R/custom" log -1 --format=%B | grep -q "the Execution block of the merge"; check "body names the block" $?
  eq "status dev" '"dev"' "$(entry_field r status)"
  eq "repos" "[{\"name\": \"app\", \"sha\": \"$sha\"}]" "$(entry_field r repos)"
  git -C "$R/custom" show HEAD:requests/dev/r.md | grep -q "AC-1 proven"; check "the block committed with the move" $?
  eq "custom/ clean" "" "$(git -C "$R/custom" status --porcelain)"
  eq "pushed" "$(git -C "$R/custom" rev-parse HEAD)" "$(git -C "$BASE/custom.$CURRENT.git" rev-parse main)"
  eq "check" "OK" "$(ixc check)"
  # Again: nothing to commit.
  before="$(custom_commits)"
  run merged "$W/app"
  rc_is 0
  has "already: request:r is in dev with app at ${sha:0:12}"
  eq "no commit" "$before" "$(custom_commits)"
  # A later merge of the same repo (the request of several merges): its sha replaced, the request stays dev.
  commit_in "$c" b.txt more
  gate_passed app
  sha="$(git -C "$c" rev-parse HEAD)"
  run merged "$W/app"
  rc_is 0
  eq "the sha replaced" "[{\"name\": \"app\", \"sha\": \"$sha\"}]" "$(entry_field r repos)"
  eq "only the index" "M	requests/index.json" "$(custom_paths)"
  eq "one history entry for dev" 1 "$(ixc history r | grep -c 'doing -> dev')"
  # A request in qa is refused.
  ixc move r qa >/dev/null
  git -C "$R/custom" add -A && git -C "$R/custom" commit -q -m qa
  run merged "$W/app"
  rc_is 1
  has "refused: request:r is qa"
}

# A pre-receive hook of the remote of custom/ that refuses every push (on), or none (off).
custom_refuse() {
  local hook="$BASE/custom.$CURRENT.git/hooks/pre-receive"
  if [ "$1" = on ]; then
    printf '#!/usr/bin/env bash\necho "refused by the test" >&2\nexit 1\n' >"$hook"
    chmod +x "$hook"
  else
    rm -f "$hook"
  fi
}
custom_on_remote() { git -C "$BASE/custom.$CURRENT.git" rev-parse main; }

# W-6 of the merge review of index-json part 3: the commit of open --request and of merged made and not pushed (its
# push failed; a run stopped before it leaves the same state): run again, each moves nothing more and pushes it, once,
# naming it; once pushed, a rerun says nothing of custom/; a commit not pushed that is not a transition stops the push
# of a rerun, named, nothing pushed.
test_a_request_commit_left_unpushed_is_pushed_by_the_rerun() {
  fixture
  custom_remote
  todo_request r
  git -C "$R/custom" push -q origin main
  local start merged before c
  custom_refuse on
  run open "$W" app --request r
  rc_is 0
  has "attention: the push of custom/ failed"
  start="$(git -C "$R/custom" rev-parse HEAD)"
  [ "$start" != "$(custom_on_remote)" ]
  check "the start commit stays only in custom/" $?
  custom_refuse off
  before="$(custom_commits)"
  run open "$W" app --request r
  rc_is 0
  has "(already open)"
  has "pushed: custom/ main"
  has "  with a commit an earlier run left unpushed: $(git -C "$R/custom" log -1 --format=%h "$start") chore(requests): start r"
  eq "the start commit pushed" "$start" "$(custom_on_remote)"
  eq "no second start commit" "$before" "$(custom_commits)"
  run open "$W" app --request r
  rc_is 0
  hasnt "pushed: custom/"
  hasnt "left unpushed"
  # merged.
  c="$(clone)"
  commit_in "$c" a.txt "done"
  gate_passed app
  custom_refuse on
  run merged "$W/app"
  rc_is 0
  has "attention: the push of custom/ failed"
  merged="$(git -C "$R/custom" rev-parse HEAD)"
  custom_refuse off
  before="$(custom_commits)"
  run merged "$W/app"
  rc_is 0
  has "already: request:r is in dev"
  has "  with a commit an earlier run left unpushed: $(git -C "$R/custom" log -1 --format=%h "$merged") chore(requests): merged r into developer"
  eq "the merged commit pushed" "$merged" "$(custom_on_remote)"
  eq "no second merged commit" "$before" "$(custom_commits)"
  # Another commit not pushed: a rerun pushes nothing, naming it.
  printf 'a note\n' >"$R/custom/notes.md"
  git -C "$R/custom" add notes.md
  git -C "$R/custom" commit -q -m "docs: a note"
  run merged "$W/app"
  rc_is 0
  has "attention: custom/ has commits not pushed that are not transitions of its index"
  has "  not pushed: $(git -C "$R/custom" log -1 --format=%h) docs: a note"
  eq "nothing pushed" "$merged" "$(custom_on_remote)"
}

# merged of a request that never went through doing (to-do -> dev, --request), one written by /merge itself (its
# entry not committed: an add first), and the refusals of a commit that is not the operation alone.
test_merged_from_to_do_and_refusals() {
  fixture
  custom_remote
  todo_request t
  todo_request o
  git -C "$R/custom" push -q origin main
  run open "$W" app
  rc_is 0
  local c sha state remote
  c="$(clone)"
  commit_in "$c" a.txt "done"
  gate_passed app
  sha="$(git -C "$c" rev-parse HEAD)"
  run merged "$W/app"
  rc_is 2
  has "records no request: give --request <name>"
  # A commit with another entry changed, or a field of the request beyond repos: refused, put back, nothing pushed.
  fake_index
  execution to-do/t.md "- AC-1 proven"
  state="$(custom_state)"
  remote="$(git -C "$BASE/custom.$CURRENT.git" rev-parse main)"
  FAKE_INDEX_ON=set FAKE_INDEX=field run merged "$W/app" --request t
  rc_is 1
  has "FAIL shape: request:t: field priority changed"
  has "the move written on disk was put back"
  eq "custom/ as it was" "$state" "$(custom_state)"
  eq "nothing pushed" "$remote" "$(git -C "$BASE/custom.$CURRENT.git" rev-parse main)"
  FAKE_INDEX_ON=set FAKE_INDEX=other run merged "$W/app" --request t
  rc_is 1
  has "FAIL shape: request:o: its entry changed"
  eq "custom/ as it was again" "$state" "$(custom_state)"
  run merged "$W/app" --request t
  rc_is 0
  has "chore(requests): merged t into developer"
  eq "to-do -> dev" '"dev"' "$(entry_field t status)"
  eq "repos" "[{\"name\": \"app\", \"sha\": \"$sha\"}]" "$(entry_field t repos)"
  # A request /merge wrote itself: its file and entry committed first, then the move.
  printf '# n\n\n## Requested\n\nby hand\n' >"$R/custom/requests/to-do/n.md"
  ixc add request n summary=n >/dev/null
  local before
  before="$(custom_commits)"
  run merged "$W/app" --request n
  rc_is 0
  has "chore(requests): add n"
  has "chore(requests): merged n into developer"
  eq "two commits" "$((before + 2))" "$(custom_commits)"
  eq "the add" "$(printf 'A\trequests/to-do/n.md\nM\trequests/index.json')" "$(custom_paths HEAD~1)"
  eq "check" "OK" "$(ixc check)"
  # A fix of qa or main is /bugfix's.
  run open 2026-11-30-fix app --branch fix-main/login-null
  printf '%s x 0\n' "$sha" >"$R/.work/clones/2026-11-30-fix/.gate-app"
  run merged 2026-11-30-fix/app --request o
  rc_is 1
  has "is a fix of main or its way down: /bugfix records its request"
}

# index passes custom/ to scripts/index.py and adds nothing: the same output and exit code as the script (AC-7).
# product-urgent-fixes BR-3: index set --step, a step record of /request, is committed at once in custom/ from HEAD
# (its entry only, checked by index shape --step) and pushed; another session's change not committed in
# requests/index.json stays on disk, out of the commit; the same record again commits nothing; a refusal commits
# nothing.
test_a_step_record_is_committed_at_once() {
  fixture
  custom_remote
  mkdir -p "$R/custom/requests/to-do"
  printf '# r\n\n## 11. Steps and effort\n\n### step1: it\n' >"$R/custom/requests/to-do/r.md"
  ixc add request r summary="the r request" ready=true \
    'steps=[{"id": "step1", "profile": ["developer"], "model": "m", "effort": "high", "status": "pending"}]' >/dev/null
  git -C "$R/custom" add -- requests/index.json requests/to-do/r.md
  git -C "$R/custom" commit -q -m "add r" -- requests/index.json requests/to-do/r.md
  todo_request o
  git -C "$R/custom" push -q origin main
  ixc set o summary="changed by another session" >/dev/null
  local before
  before="$(custom_commits)"
  export CLAUDECODE=1
  AIWP_INDEX_NOW=2026-12-06T11:00:00Z run index set r --step step1 status=doing effort=xhigh
  unset CLAUDECODE
  rc_is 0
  has "set: request:r step1 status, step1 effort"
  has "shape: ok"
  has "committed in custom/: $(git -C "$R/custom" rev-parse --short HEAD) chore(requests): step step1 of r"
  has "pushed: custom/ main"
  eq "one commit" "$((before + 1))" "$(custom_commits)"
  eq "its entry only" "$(printf 'M\trequests/index.json')" "$(custom_paths)"
  git -C "$R/custom" log -1 --format=%B | grep -qx -- '- status=doing'; check "the body names the change" $?
  git -C "$R/custom" log -1 --format=%B | grep -qx '\[#automatic-agent-commit\]'; check "agent trailer" $?
  eq "pushed" "$(git -C "$R/custom" rev-parse HEAD)" "$(git -C "$BASE/custom.$CURRENT.git" rev-parse main)"
  eq "the step on disk" '"doing"' "$(ixc show request:r --json | python3 -I -c 'import json, sys; print(json.dumps(json.load(sys.stdin)["item"]["steps"][0]["status"]))')"
  eq "the other session's change stays on disk" '"changed by another session"' "$(entry_field o summary)"
  ! git -C "$R/custom" show HEAD:requests/index.json | grep -q 'changed by another session'; check "and out of the commit" $?
  eq "only that change is left" " M requests/index.json" "$(git -C "$R/custom" status --porcelain)"
  AIWP_INDEX_NOW=2026-12-06T12:00:00Z run index set r --step step1 status=doing
  rc_is 0
  eq "the same record commits nothing" "$((before + 1))" "$(custom_commits)"
  # A record left unpushed (the remote unreachable) is a transition of the index: the next operation pushes it.
  mv "$BASE/custom.$CURRENT.git" "$BASE/custom.$CURRENT.away"
  AIWP_INDEX_NOW=2026-12-06T12:30:00Z run index set r --step step1 effort=high
  rc_is 0
  has "attention: the remote of custom/ could not be read"
  mv "$BASE/custom.$CURRENT.away" "$BASE/custom.$CURRENT.git"
  AIWP_INDEX_NOW=2026-12-06T13:00:00Z run index set r --step step1 status=done
  rc_is 0
  has "with a commit an earlier run left unpushed: $(git -C "$R/custom" rev-parse --short HEAD~1) chore(requests): step step1 of r"
  eq "both pushed" "$(git -C "$R/custom" rev-parse HEAD)" "$(git -C "$BASE/custom.$CURRENT.git" rev-parse main)"
  local now
  now="$(custom_commits)"
  run index set r --step step9 status=done
  rc_is 2
  has "has no step step9"
  eq "a refusal commits nothing" "$now" "$(custom_commits)"
  run index set r --step
  rc_is 2
}

test_index_is_the_script_on_custom() {
  fixture
  mkdir -p "$R/custom/requests/to-do"
  printf '# invoice export\n' >"$R/custom/requests/to-do/invoice-export.md"
  AIWP_INDEX_NOW=2026-12-06T10:00:00Z run index add request invoice-export summary="Export invoices" ready=true
  rc_is 0
  has "added: request:invoice-export to-do custom/requests/to-do/invoice-export.md"
  local direct args
  for args in "list" "next" "check" "show invoice-export"; do
    # shellcheck disable=SC2086  # the words of args are the arguments
    direct="$(cd "$R" && python3 -I -B scripts/index.py --root custom $args 2>&1)"
    # shellcheck disable=SC2086
    run index $args
    rc_is 0
    eq "index $args" "$direct" "$OUT"
  done
  has "status: to-do"
  run index show nope
  rc_is 2
  run index --root /tmp list
  rc_is 2
  has "--root given twice"
}

# new-request-status-script BR-5, BR-7, AC-3, AC-4, status-panel-layout BR-4, BR-5, status-panel BR-18, BR-20: index
# status gets the product's run, plan and close commands, the works of .work/clones/ that record a request, with their
# clones and the session of their request from the store of session names, and the language of the workspace's
# .claude/settings.local.json (none: English); a request in doing is never offered to run.
test_index_status_passes_the_names_and_the_works() {
  fixture
  cp "$SCRIPT_DIR/session-rename.py" "$R/scripts/"
  mkdir -p "$R/.history/session-names" "$BASE/config.$CURRENT/sessions"
  printf '{"applied": "rq-billing-sync", "kind": "rq", "words": "billing-sync", "request": "billing-sync.md", "time": 1}\n' \
    >"$R/.history/session-names/s1.json"
  mkdir -p "$R/custom/requests/to-do" "$R/custom/plans/planning"
  local name
  for name in invoice-export billing-sync ledger-csv; do
    printf '# %s\n' "$name" >"$R/custom/requests/to-do/$name.md"
    AIWP_INDEX_NOW=2026-12-06T10:00:00Z run index add request "$name" summary="The $name" ready=true
    rc_is 0
  done
  printf '# tax\n' >"$R/custom/plans/planning/tax-idea.md"
  AIWP_INDEX_NOW=2026-12-06T10:00:00Z run index add plan tax-idea summary="A tax idea"
  rc_is 0
  AIWP_INDEX_NOW=2026-12-06T10:00:00Z run index move billing-sync doing
  AIWP_INDEX_NOW=2026-12-06T10:00:00Z run index move ledger-csv doing
  mkdir -p "$(clone)/.git"
  printf 'custom/requests/doing/billing-sync.md\n' >"$R/.work/clones/$W/.request"
  rm -f "$R/.claude/settings.local.json"
  CLAUDE_CONFIG_DIR="$BASE/config.$CURRENT" AIWP_INDEX_NOW=2026-12-06T10:00:00Z run index status
  rc_is 0
  has "| 🔵 | 1 | — | billing-sync running: session rq-billing-sync, branch - | The billing-sync |"
  has "| 🔵 | 2 | — | ledger-csv running: no open work, branch - | The ledger-csv |"
  has "- $W (billing-sync): session rq-billing-sync is not running — resume: /request billing-sync, in a new session; end: bash scripts/aiwp-cmds.sh close $W --discard"
  has "- Request: \`/request invoice-export\`, in a new session"
  has "- Plan: \`/new-request tax-idea\` turns it into a request (or the architect)"
  hasnt "\`/request billing-sync\`"
  AIWP_INDEX_NOW=2026-12-06T10:00:00Z run index status --doing
  rc_is 0
  has "| 🔵 | billing-sync | custom/requests/doing/billing-sync.md | The billing-sync | $W; branch -; clones app; no steps"
  has "| 🔵 | ledger-csv | custom/requests/doing/ledger-csv.md | The ledger-csv | no open work; branch -; clones none;"
  hasnt "\`/request"
  mkdir -p "$R/.claude"
  printf '{\n  "language": "español"\n}\n' >"$R/.claude/settings.local.json"
  AIWP_INDEX_NOW=2026-12-06T10:00:00Z run index status
  rc_is 0
  has "**Siguiente a ejecutar**"
  has "- Request: \`/request invoice-export\`, en una sesión nueva"
  hasnt "Next to run"
  AIWP_INDEX_NOW=2026-12-06T10:00:00Z run index status --language=english
  rc_is 0
  has "**Next to run**"
  hasnt "Siguiente a ejecutar"
  run index status --doing --done
  rc_is 2
  has "one view at a time"
}

# A custom/ with a bare remote, the index script, and the items given added through it and committed (index-json
# part 2): "request <name> [field=value...]" or "plan <name> [field=value...]", one per argument string.
indexed_custom() {
  git init -q --bare -b main "$BASE/custom.$CURRENT.git"
  git -C "$R/custom" remote add origin "$BASE/custom.$CURRENT.git"
  git -C "$R/custom" push -q origin main
  local spec kind name folder
  for spec in "$@"; do
    read -r kind name _ <<<"$spec"
    folder="requests/to-do"
    [ "$kind" = request ] || folder="plans/planning"
    mkdir -p "$R/custom/$folder"
    printf '# %s\n' "$name" >"$R/custom/$folder/$name.md"
    # shellcheck disable=SC2086  # the words of spec are the arguments
    (cd "$R" && python3 -I -B scripts/index.py --root custom add $spec >/dev/null) || echo "FAIL fixture: add $spec"
  done
  git -C "$R/custom" add -A
  git -C "$R/custom" commit -q -m "add the items"
  git -C "$R/custom" push -q origin main
}

# /request --drop: the move alone in one commit, the reason, the substitute and the references in a second, pushed
# once, nothing asked (index-json part 2 BR-6, AC-5).
test_drop_moves_then_records_in_a_second_commit() {
  fixture
  export AIWP_INDEX_NOW=2026-12-06T10:00:00Z
  indexed_custom "request old summary=old" "request new summary=new" \
    'request x summary=x after=[{"name":"old","order":"required"}] notWith=["old"]'
  local before
  before="$(custom_commits)"
  run drop old --reason "absorbed by new" --by new </dev/null
  rc_is 0
  has "dropped: request:old to-do -> dropped custom/archive/dropped/old.md"
  has "chore(requests): drop old"
  has "chore(requests): record the drop of old"
  has "pushed: custom/ main"
  eq "two commits" "$((before + 2))" "$(custom_commits)"
  eq "the first commit is the move and the status" "$(printf 'M\tarchive/index.json\nM\trequests/index.json\nR100\trequests/to-do/old.md\tarchive/dropped/old.md')" \
    "$(git -C "$R/custom" show -M --format= --name-status HEAD~1 | sed 's/^A\tarchive\/index.json/M\tarchive\/index.json/' | LC_ALL=C sort)"
  eq "the first holds no reason" "" "$(git -C "$R/custom" show HEAD~1:archive/index.json | grep -E '"(reason|by)"')"
  eq "the second: the details, the references and the README" "$(printf 'A\tarchive/README.md\nM\tarchive/index.json\nM\trequests/index.json')" \
    "$(git -C "$R/custom" show --format= --name-status HEAD | LC_ALL=C sort)"
  eq "the second's body, a line each" "$(printf -- '- reason: absorbed by new\n- by: new, the references to it moved there\n- the README of the archive')" \
    "$(git -C "$R/custom" log -1 --format=%b HEAD | grep '^- ')"
  eq "the reason and the substitute" '"absorbed by new" new' "$(ixc show old --json | python3 -I -c 'import json, sys; i = json.load(sys.stdin)["item"]; print(json.dumps(i["reason"]), i["by"])')"
  eq "the references moved" '[{"name": "new", "order": "required"}] ["new"]' "$(ixc show x --json | python3 -I -c 'import json, sys; i = json.load(sys.stdin)["item"]; print(json.dumps(i["after"]), json.dumps(i["notWith"]))')"
  eq "pushed" "$(git -C "$R/custom" rev-parse HEAD)" "$(git -C "$BASE/custom.$CURRENT.git" rev-parse main)"
  eq "nothing left" "" "$(git -C "$R/custom" status --porcelain --untracked-files=all)"
  eq "check" "OK" "$(ixc check)"
  grep -q 'Nothing here is read unless the person asks' "$R/custom/archive/README.md"
  check "the archive README" $?
  # A plan with no reason: the move alone, one commit (the README is there already).
  mkdir -p "$R/custom/plans/planning"
  printf '# p\n' >"$R/custom/plans/planning/p.md"
  ixc add plan p summary=p >/dev/null
  git -C "$R/custom" add -A && git -C "$R/custom" commit -q -m "add p"
  before="$(custom_commits)"
  run drop plan:p
  rc_is 0
  eq "one commit" "$((before + 1))" "$(custom_commits)"
  eq "its title" "chore(plans): drop p" "$(custom_title)"
  unset AIWP_INDEX_NOW
}

# A drop is refused with the reason, nothing changed: a request whose clone is open, one in dev, a plan promoted,
# uncommitted changes in an index (index-json part 2 BR-6, AC-5).
test_drop_refuses_and_changes_nothing() {
  fixture
  export AIWP_INDEX_NOW=2026-12-06T10:00:00Z
  indexed_custom "request busy summary=busy ready=true" "request merged summary=merged" "plan p summary=p" \
    "request r summary=r"
  ixc move busy doing >/dev/null
  ixc move merged dev >/dev/null
  ixc move plan:p promoted --request r >/dev/null
  git -C "$R/custom" add -A && git -C "$R/custom" commit -q -m "moves"
  mkdir -p "$R/.work/clones/$W"
  printf 'custom/requests/doing/busy.md\n' >"$R/.work/clones/$W/.request"
  local state
  state="$(custom_state)"
  run drop busy --reason "not needed"
  rc_is 1
  has "refused: request:busy is in progress in .work/clones/$W (its clone is open)"
  has "close $W --discard"
  rm -rf "$R/.work/clones/$W"
  run drop busy
  rc_is 1
  has "refused: request:busy is in doing"
  run drop merged
  rc_is 1
  has "refused: request:merged is in dev"
  run drop plan:p
  rc_is 1
  has "refused: plan:p is promoted"
  run drop nope
  rc_is 2
  run drop
  rc_is 2
  eq "nothing changed" "$state" "$(custom_state)"
  printf ' ' >>"$R/custom/requests/index.json"
  run drop r
  rc_is 1
  has "changes not committed"
  eq "the file stays" "yes" "$([ -f "$R/custom/requests/to-do/r.md" ] && echo yes)"
  unset AIWP_INDEX_NOW
}

# /archive: a plan promoted 8 days ago is listed and archived in one commit; nothing old enough commits nothing
# (index-json part 2 BR-7, AC-6).
test_archive_lists_and_commits_once_or_not_at_all() {
  fixture
  export AIWP_INDEX_NOW=2026-11-28T10:00:00Z
  indexed_custom "plan old summary=old" "plan fresh summary=fresh" "request r summary=r"
  ixc move plan:old promoted --request r >/dev/null
  git -C "$R/custom" add -A && git -C "$R/custom" commit -q -m "promote old"
  export AIWP_INDEX_NOW=2026-12-05T10:00:00Z
  ixc move plan:fresh promoted --request r >/dev/null
  git -C "$R/custom" add -A && git -C "$R/custom" commit -q -m "promote fresh"
  git -C "$R/custom" push -q origin main
  export AIWP_INDEX_NOW=2026-12-06T10:00:00Z
  local before
  before="$(custom_commits)"
  run archive --plans
  rc_is 0
  has "archived: plan:old custom/archive/plans/old.md"
  hasnt "plan:fresh"
  has "chore(archive): archive 0 requests and 1 plans"
  has "pushed: custom/ main"
  eq "one commit" "$((before + 1))" "$(custom_commits)"
  eq "its paths" "$(printf 'A\tarchive/README.md\nA\tarchive/index.json\nM\tplans/index.json\nR100\tplans/promoted/old.md\tarchive/plans/old.md')" \
    "$(git -C "$R/custom" show -M --format= --name-status HEAD | LC_ALL=C sort)"
  eq "nothing left" "" "$(git -C "$R/custom" status --porcelain --untracked-files=all)"
  eq "check" "OK" "$(ixc check)"
  before="$(custom_commits)"
  run archive
  rc_is 0
  has "nothing to archive: nothing committed"
  eq "no commit" "$before" "$(custom_commits)"
  run archive --plans --requests
  rc_is 2
  eq "no commit either" "$before" "$(custom_commits)"
  unset AIWP_INDEX_NOW
}

# A drop or an archive whose push failed: the same operation run again moves nothing more and pushes its commits, each
# named as left by an earlier run (index-json part 1 BR-11, M-1 of the merge review); a commit with that title that is
# not that operation alone stays unpushed, named.
test_a_drop_or_archive_left_unpushed_is_pushed_by_the_rerun() {
  fixture
  export AIWP_INDEX_NOW=2026-11-28T10:00:00Z
  indexed_custom "request old summary=old" "request new summary=new" \
    'request x summary=x after=[{"name":"old","order":"required"}] notWith=["old"]' "plan p summary=p"
  ixc move plan:p promoted --request new >/dev/null
  git -C "$R/custom" add -A && git -C "$R/custom" commit -q -m "promote p"
  git -C "$R/custom" push -q origin main
  export AIWP_INDEX_NOW=2026-12-06T10:00:00Z
  local before drop record archived
  custom_refuse on
  run drop old --reason "absorbed by new" --by new
  rc_is 0
  has "attention: the push of custom/ failed"
  drop="$(git -C "$R/custom" rev-parse HEAD~1)"
  record="$(git -C "$R/custom" rev-parse HEAD)"
  custom_refuse off
  before="$(custom_commits)"
  run drop old --reason "absorbed by new" --by new
  rc_is 0
  has "already: request:old dropped"
  has "pushed: custom/ main"
  has "  with a commit an earlier run left unpushed: $(git -C "$R/custom" log -1 --format=%h "$drop") chore(requests): drop old"
  has "  with a commit an earlier run left unpushed: $(git -C "$R/custom" log -1 --format=%h "$record") chore(requests): record the drop of old"
  eq "the drop pushed" "$record" "$(custom_on_remote)"
  eq "no commit made again" "$before" "$(custom_commits)"
  # archive.
  custom_refuse on
  run archive --plans
  rc_is 0
  has "archived: plan:p custom/archive/plans/p.md"
  has "attention: the push of custom/ failed"
  archived="$(git -C "$R/custom" rev-parse HEAD)"
  custom_refuse off
  before="$(custom_commits)"
  run archive --plans
  rc_is 0
  has "nothing to archive: nothing committed"
  has "  with a commit an earlier run left unpushed: $(git -C "$R/custom" log -1 --format=%h "$archived") chore(archive): archive 0 requests and 1 plans"
  eq "the archive pushed" "$archived" "$(custom_on_remote)"
  eq "no commit made again" "$before" "$(custom_commits)"
  # A commit titled as the record of a drop that changes another field: not a transition, nothing pushed.
  ixc set x summary=changed >/dev/null
  git -C "$R/custom" add -A
  git -C "$R/custom" commit -q -m "chore(requests): record the drop of old"
  run drop old --reason "absorbed by new" --by new
  rc_is 0
  has "attention: custom/ has commits not pushed that are not transitions of its index"
  has "  not pushed: $(git -C "$R/custom" log -1 --format=%h) chore(requests): record the drop of old"
  eq "nothing pushed" "$archived" "$(custom_on_remote)"
  unset AIWP_INDEX_NOW
}

# start (G1) in a data root of its own: the move on the tip of its branch, pushed after; then open with no <work>
# (G6: today and the slug of --branch) links the request in doing; the same open again reuses the clone; status says
# whether the branch is in its base.
test_start_then_open_with_no_work() {
  fixture
  custom_remote
  todo_request r
  local work
  work="$(date +%Y-%m-%d)-r"
  run start r --branch feat/r
  rc_is 0
  has "committed in custom/"
  has "chore(requests): start r"
  has "pushed: custom/ main"
  has "request: custom/requests/doing/r.md (in progress); next: "
  [ -f "$R/custom/requests/doing/r.md" ]; check "moved to doing/" $?
  git -C "$R/custom" log -1 --format=%B | grep -qx -- "- in progress on the branch feat/r"; check "the body names the branch" $?
  run start r
  rc_is 1
  has "request:r is in doing already"
  run start r --branch main
  rc_is 2
  run open app --branch feat/r --request r
  rc_is 0
  has "path: .work/clones/$work/app"
  has "request: custom/requests/doing/r.md (in progress in .work/clones/$work)"
  run open app --branch feat/r
  rc_is 0
  has "path: .work/clones/$work/app (already open)"
  run open app
  rc_is 2
  has "<work> must be <yyyy-mm-dd>-<kebab-slug>, or --branch <type>/<slug> names it"
  run status "$work"
  rc_is 0
  has "owner=none in-developer=yes"
}

# The other layout (D-10 of the request scripts-given-repo-and-path): the data root maintainers/ a folder of the one
# repository the works clone, the root itself (repos.single "."), as the maintenance of this product lays itself out.
# The root is a git repository on developer with a bare remote; its scripts and its profile are committed in it, so
# the root is clean, as a transition commit needs it (clean "repo"). The behaviors that differ follow that fact, never
# the profile's name.
fixture_inside() {
  R="$BASE/in.$CURRENT"
  rm -rf "$R" "$BASE/remote.$CURRENT.git"
  mkdir -p "$R/scripts/lib"
  cp "$SCRIPT" "$R/scripts/"
  cp -R "$SCRIPT_DIR/workbranch" "$R/scripts/workbranch"
  rm -rf "$R/scripts/workbranch/__pycache__"
  cp "$SCRIPT_DIR/lib/index-driver.sh" "$R/scripts/lib/"
  cp "$SCRIPT_DIR/git-flow.py" "$SCRIPT_DIR/git-flow.json" "$SCRIPT_DIR/guard-bash.py" "$SCRIPT_DIR/guard_flow.py" "$R/scripts/"
  cp "$SCRIPT_DIR/index.py" "$SCRIPT_DIR/index.schema.json" "$R/scripts/"
  cat >"$R/scripts/inside.json" <<'JSON'
{
  "name": "caw",
  "command": "wb",
  "remote": "origin",
  "works": ".work/clones",
  "repos": {"projects": null, "own": [], "single": ".", "single_name": "app"},
  "data": {"root": "maintainers", "own_repository": false, "branch": "developer", "remote": "origin", "clean": "repo"},
  "scripts": {
    "git_flow": "scripts/git-flow.py", "guard_bash": "scripts/guard-bash.py", "run_record": "scripts/run-record.py",
    "index": "scripts/index.py", "index_driver": "scripts/lib/index-driver.sh",
    "session_rename": "scripts/session-rename.py", "validate": "scripts/validate.sh", "compose": "docker/compose.yaml",
    "gitleaks_config": "docker/config/gitleaks-history.toml", "project_state": null, "custom_repos": null,
    "agent_copy": null, "playground": null
  },
  "playgrounds": null,
  "hooks_cwd": ".",
  "work_files": [".request", "attempts.json", "agent-*.compose.yaml"],
  "gate_record": ".gate-{clone}",
  "settings": ".claude/settings.local.json",
  "clone_settings": ".claude/settings.local.json",
  "index_args": ["--group-alias", "all=prod", "--self-repo", "app"],
  "index_status": {"run_command": "/caw-request", "plan_command": "/caw-new-request", "works_source": "status"}
}
JSON
  printf '.work/\ntmp/\n.claude/settings.local.json\n' >"$R/.gitignore"
  git init -q --bare -b main "$BASE/remote.$CURRENT.git"
  git init -q -b main "$R"
  local name
  for name in r q old; do
    mkdir -p "$R/maintainers/requests/to-do"
    printf '# %s\n' "$name" >"$R/maintainers/requests/to-do/$name.md"
    ixm add request "$name" summary="the $name request" ready=true >/dev/null || echo "FAIL fixture: add $name"
  done
  git -C "$R" add -A
  git -C "$R" commit -q -m base
  git -C "$R" branch developer
  git -C "$R" switch -q developer
  git -C "$R" remote add origin "$BASE/remote.$CURRENT.git"
  git -C "$R" push -q origin main developer
  git -C "$R" fetch -q origin
  cat >"$BASE/scan.sh" <<'STUB'
#!/usr/bin/env bash
# shellcheck disable=SC2086  # the range is a list of revisions
if git -C "$1" log -p -m $2 | grep -q '^+.*LEAKED'; then echo "finding in $2"; exit 1; fi
exit 0
STUB
  chmod +x "$BASE/scan.sh"
  export AIWP_SECRETS_CMD="$BASE/scan.sh"
}
ixm() { (cd "$R" && AIWP_INDEX_NOW="2026-12-06T10:00:00Z" python3 -I -B scripts/index.py --root maintainers "$@"); }
run_in() {
  OUT="$(cd "$R" && python3 -I -B scripts/work-branch.py --root . --profile scripts/inside.json "$@" 2>&1)"
  RC=$?
}
on_remote() { git -C "$BASE/remote.$CURRENT.git" cat-file -e "developer:$1" 2>/dev/null; }

# start (G1): the move to doing in one transition commit on what the remote holds, its checks read there, pushed at
# once; refused, nothing committed, for a request not in to-do there, one the remote lacks, a root not clean.
test_inside_start_moves_on_the_remote() {
  fixture_inside
  run_in start r --branch feat/r
  rc_is 0
  has "pushed: developer"
  has "chore(requests): start r"
  has "request: maintainers/requests/doing/r.md (in progress); next: wb open --branch feat/r --request r"
  on_remote maintainers/requests/doing/r.md; check "doing/ on the remote" $?
  eq "the root is the remote" "$(git -C "$R" rev-parse developer)" "$(git -C "$BASE/remote.$CURRENT.git" rev-parse developer)"
  git -C "$R" log -1 --format=%B | grep -qx -- "- in progress on the branch feat/r"; check "the body names the branch" $?
  local tip
  tip="$(git -C "$R" rev-parse HEAD)"
  run_in start r
  rc_is 1
  has "request:r is in doing on origin/developer already"
  run_in start ghost
  rc_is 1
  has "request:ghost is not in the index of origin/developer"
  printf 'x\n' >"$R/stray.txt"
  run_in start q
  rc_is 1
  has "1 file(s) not committed in the repository"
  rm "$R/stray.txt"
  eq "nothing committed" "$tip" "$(git -C "$R" rev-parse HEAD)"
  run_in start
  rc_is 2
}

# open (G1, G5, G6): no <work> (today and the slug of --branch), a request of to-do started before the clone, so the
# new branch holds the move; the language of the root's settings in the clone; the same open again reuses the clone;
# run and push name the clone by its work alone; close --discard puts the request back before anything is deleted.
test_inside_open_starts_first_and_discard_puts_back() {
  fixture_inside
  local work c
  work="$(date +%Y-%m-%d)-q"
  mkdir -p "$R/.claude"
  printf '{"language": "pt-BR", "model": "x"}\n' >"$R/.claude/settings.local.json"
  run_in open --branch feat/q --request q
  rc_is 0
  has "pushed: developer"
  has "chore(requests): start q"
  has "language: pt-BR (from the root .claude/settings.local.json)"
  has "path: .work/clones/$work/app"
  has "request: maintainers/requests/doing/q.md (in progress in .work/clones/$work)"
  c="$R/.work/clones/$work/app"
  git -C "$c" cat-file -e HEAD:maintainers/requests/doing/q.md; check "the new branch holds the move" $?
  eq "the clone's language" '{"language": "pt-BR"}' "$(python3 -I -c 'import json, sys; print(json.dumps(json.load(open(sys.argv[1]))))' "$c/.claude/settings.local.json")"
  run_in open --branch feat/q --request q
  rc_is 0
  has "path: .work/clones/$work/app (already open)"
  hasnt "chore(requests): start q"
  run_in push "$work"
  rc_is 0
  has "caw: pushed feat/q"
  run_in open
  rc_is 2
  has "or --branch <type>/<slug> names it"
  printf 'x\n' >"$R/stray.txt"
  run_in close "$work" --discard
  rc_is 1
  has "was not deleted"
  [ -d "$c" ]; check "a refused put back deletes nothing" $?
  rm "$R/stray.txt"
  run_in close "$work" --discard
  rc_is 0
  has "chore(requests): put back q"
  has "request: maintainers/requests/to-do/q.md (to-do again)"
  on_remote maintainers/requests/to-do/q.md; check "to-do/ on the remote" $?
  [ ! -e "$R/.work/clones/$work" ]; check "the folder is gone" $?
}

# merged (G2) in the work branch before the merge, and close of a merged branch: judged in origin/developer, then its
# remote branch deleted.
test_inside_merged_in_the_branch_then_close() {
  fixture_inside
  local work="2026-12-10-r" c sha
  run_in open "$work" --branch feat/r --request r
  rc_is 0
  c="$R/.work/clones/$work/app"
  commit_in "$c" work.txt "done"
  sha="$(git -C "$c" rev-parse HEAD)"
  printf '\n## Execution\n\nmerged.\n' >>"$c/maintainers/requests/doing/r.md"
  run_in merged "$work"
  rc_is 0
  has "committed: "
  has "chore(requests): merged r into developer"
  has "request: maintainers/requests/dev/r.md (dev; app at ${sha:0:12})"
  git -C "$c" log -1 --format=%B | grep -qx -- "- the Execution block of the merge"; check "the block is named" $?
  git -C "$c" cat-file -e HEAD:maintainers/requests/dev/r.md; check "in dev/ in the branch" $?
  eq "pushed by the hooks" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha feat/r)"
  run_in merged "$work"
  rc_is 0
  has "already: request:r is in dev with app at ${sha:0:12}"
  printf 'x\n' >"$c/stray.txt"
  run_in merged "$work" --request r
  rc_is 1
  has "changes not committed besides maintainers/requests/dev/r.md (?? stray.txt)"
  rm "$c/stray.txt"
  run_in merged
  rc_is 2
  has "merged with no <work> needs --request <name>"
  run_in close "$work"
  rc_is 1
  has "feat/r is not in origin/developer"
  git -C "$R" fetch -q origin feat/r
  git -C "$R" merge -q --ff-only FETCH_HEAD
  git -C "$R" push -q origin developer
  run_in close "$work"
  rc_is 0
  has "closed: .work/clones/$work"
  has "deleted on the remote: feat/r (it is merged)"
  eq "the branch left the remote" none "$(remote_sha feat/r)"
}

# A close that deletes the folder only in part keeps the merged branch beside it; run again, even with the clone gone,
# it deletes that branch on the remote (with the lease of the tip judged merged), and never one moved since.
test_inside_close_deleted_in_part_deletes_the_merged_branch_again() {
  fixture_inside
  local work="2026-12-10-r" c
  run_in open "$work" --branch feat/r
  rc_is 0
  c="$R/.work/clones/$work/app"
  commit_in "$c" work.txt "done"
  git -C "$R" fetch -q origin feat/r
  git -C "$R" merge -q --ff-only FETCH_HEAD
  git -C "$R" push -q origin developer
  chmod 555 "$R/.work/clones"
  if [ ! -w "$R/.work/clones" ]; then
    run_in close "$work"
    rc_is 1
    has ".work/clones/$work could not be deleted in full"
    hasnt "deleted on the remote"
    [ -d "$c/.git" ]; check "a folder that could never go is kept whole, its record with it" $?
  fi
  chmod 755 "$R/.work/clones"
  # Deleted in part: the clone and its record gone, the merged branch kept beside the folder by the close.
  life_remember "$work" feat/r "$(remote_sha feat/r)"
  rm -rf "$c"
  run_in close "$work"
  rc_is 0
  has "closed: .work/clones/$work"
  has "deleted on the remote: feat/r (it is merged)"
  eq "the branch left the remote" none "$(remote_sha feat/r)"
  [ ! -e "$R/.work/clones/.$work.closing.json" ]; check "nothing left to delete" $?
  # A branch moved on the remote since it was judged merged stays.
  git -C "$R" push -q origin developer:refs/heads/feat/s
  mkdir -p "$R/.work/clones/2026-12-10-s"
  life_remember 2026-12-10-s feat/s "$(git -C "$R" rev-parse developer~1)"
  run_in close 2026-12-10-s
  rc_is 0
  has "feat/s moved on the remote since it was judged merged: it stays"
  eq "the moved branch stays" "$(git -C "$R" rev-parse developer)" "$(remote_sha feat/s)"
}

# work, branch, sha: writes what a close left to delete beside the work folder, through the product's library.
life_remember() {
  python3 -I -B -c 'import sys; sys.path.insert(0, sys.argv[1]); from workbranch import life
life.remember_deletions(sys.argv[2], [(sys.argv[3], sys.argv[4], sys.argv[5])])' \
    "$R/scripts" "$R/.work/clones/$1" "$(git -C "$R/.work/clones/$1/app" remote get-url origin 2>/dev/null ||
      git -C "$R" remote get-url origin)" "$2" "$3"
}

# start --start-anyway inside the work repository: a request held by its order is refused on the remote's index,
# nothing pushed; with the option the move carries it (accepted in its history entry, the decision in the body), on the
# remote; an eligible request with the option starts as without it.
test_inside_start_anyway_by_the_person_s_decision() {
  fixture_inside
  ixm set q 'after=[{"name": "r", "order": "required"}]' >/dev/null
  git -C "$R" commit -q -am "q after r"
  git -C "$R" push -q origin developer
  local dev
  dev="$(git -C "$BASE/remote.$CURRENT.git" rev-parse developer)"
  run_in start q
  rc_is 1
  has "request:q starts only with the person's decision: required r is to-do; /caw-request asks it (start --start-anyway)"
  eq "nothing pushed" "$dev" "$(git -C "$BASE/remote.$CURRENT.git" rev-parse developer)"
  run_in open --branch feat/q --request q
  rc_is 1
  has "/caw-request asks it (open --start-anyway)"
  [ ! -e "$R/.work/clones" ] || [ -z "$(ls -A "$R/.work/clones")" ]; check "nothing cloned" $?
  run_in start q --start-anyway --branch feat/q
  rc_is 0
  has "pushed: developer"
  on_remote maintainers/requests/doing/q.md; check "doing/ on the remote" $?
  git -C "$R" log -1 --format=%B | grep -qxF -- "- started by the person's decision, out of: required r is to-do"
  check "the body names the decision" $?
  git -C "$R" log -1 --format=%B | grep -qx -- "- in progress on the branch feat/q"; check "and the branch" $?
  case "$(ixm history q | tail -n 1)" in *"-> doing  accepted: required r is to-do") check "accepted in history" 0 ;; *) check "accepted in history" 1 ;; esac
  run_in start r --start-anyway
  rc_is 0
  ! git -C "$R" log -1 --format=%B | grep -qF "person's decision"; check "no decision for an eligible start" $?
}

# drop (G4) and archive inside the work repository: the commit holds the move alone (--reason and --by a usage error),
# its checks read on the remote; the index's global options of the profile (G3) on every call.
test_inside_drop_archive_and_index() {
  fixture_inside
  run_in drop old --reason "absorbed" --by r
  rc_is 2
  has "never in its transition commit: drop <name> alone"
  run_in drop old
  rc_is 0
  has "pushed: developer"
  has "chore(requests): drop old"
  on_remote maintainers/archive/dropped/old.md; check "dropped on the remote" $?
  run_in drop old
  rc_is 1
  has "request:old is dropped, in the archive already"
  run_in archive --days 0
  rc_is 0
  has "nothing to archive: nothing committed"
  run_in index list --group all
  rc_is 0
  sed 's/"all=prod"/"bad"/' "$R/scripts/inside.json" >"$R/tmp.json"
  OUT="$(cd "$R" && python3 -I -B scripts/work-branch.py --root . --profile tmp.json index list 2>&1)"
  RC=$?
  rc_is 2
  has "--group-alias needs <from>=<to>, got 'bad'"
  rm "$R/tmp.json"
  run_in status
  rc_is 0
  has "no clone under .work/clones/"
}

# difference: the entry's own help: its usage line, the commands of the work branch, and the commands it leaves to
# scripts/aiwp-cmds.sh named in one line.
test_usage() {
  fixture
  run --help
  rc_is 0
  has "Usage: python3 -I -B scripts/work-branch.py --root <folder> --profile <file> <command>"
  has "start <name> [--branch <type>/<slug>]"
  has "open [<work>] [<repo>...] [--branch <type>/<slug>] [--request <name> [--start-anyway]] [--resume]"
  has "run <work>[/<clone>] [--level 1|2|3|4|production] [--class <class>] -- <command>..."
  has "merged [<work>[/<clone>]] [--request <name>]"
  has "close <work> [--discard [--start-over]]"
  has "index <command> [args]"
  has "drop <name> [--reason <text>] [--by <name>]"
  has "archive [--plans|--requests] [--days <n>]"
  has "hook <name> <path> [git arguments]"
  has "Not here (scripts/aiwp-cmds.sh): up, down, deploy, rollback, playground, custom-main, gate, apply, developer,"
  hasnt "hotfix"
  run
  rc_is 2
  run nope
  rc_is 2
  run up "$W/app"
  rc_is 2
  has "not a command of work-branch.py"
  OUT="$(cd "$R" && python3 -I -B scripts/work-branch.py status 2>&1)"
  RC=$?
  rc_is 2
  has "--root <folder> and --profile <file> are required"
}

only=""
if [ "${1:-}" = "--only" ]; then
  [ $# -ge 2 ] || { echo "error: --only needs a test name" >&2; exit 2; }
  only="$2"
fi
tests="$(declare -F | awk '{print $3}' | grep '^test_')"
[ -z "$only" ] || tests="$only"
for t in $tests; do
  CURRENT="$t"
  "$t"
  COUNT=$((COUNT + 1))
done
if [ "$FAILED" -eq 0 ]; then echo "ok: $COUNT tests"; else echo "failed: $FAILED checks"; exit 1; fi
```

### `workspace/scripts/tests/workbranch_fake.py` (novo, 305 linhas)

```python
"""Stand-ins for git and the git flow in the in-process tests of the work branch libraries (scripts/workbranch/) and of
scripts/work-branch.py, so the coverage gate measures them where git is not installed (its container has none).

FakeGit replaces workbranch.common.git (common.out, common.rev and common.is_ancestor call it): each call is answered
by the first rule whose arguments start with the rule's, else by a small model of the record (git config --local of a
path, its local branches), else by exit 0 with no output. FakeFlow replaces workbranch.common.flow the same way. Not a
test module: discover reads only test*.py. Names are invented (billing-api, example.com).
"""

import contextlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from workbranch import common  # noqa: E402

SHA_A = 'a' * 40
SHA_B = 'b' * 40
SHA_C = 'c' * 40
SHA_D = 'd' * 40
ZERO = '0' * 40


def answer_of(answer, path, args, stdin, env):
    """The (code, stdout, stderr) of a rule's answer: a tuple, a callable of the call, or a list consumed in order
    (its last item answering every later call)."""
    if isinstance(answer, list):
        current = answer[0] if len(answer) == 1 else answer.pop(0)
        return answer_of(current, path, args, stdin, env)
    if callable(answer):
        return answer(path, args, stdin, env)
    return answer


class FakeGit:
    """common.git answered from rules (on), the record model (record) and the local branches (branches); calls keeps
    each call as (path, args, stdin, env)."""

    def __init__(self):
        """No rule, no record, no call yet."""
        self.rules = []
        self.calls = []
        self.branches = {}
        self.config = {}

    def on(self, *prefix, out='', code=0, err='', path=None, answer=None):
        """Answers the calls whose arguments start with prefix (at path only, when given) with answer, else with
        (code, out, err). A rule added later wins. Returns self."""
        self.rules.insert(0, (path, tuple(prefix), answer if answer is not None else (code, out, err)))
        return self

    def record(self, path, branch, others=(), **fields):
        """A work branch path: its local branches (branch first, then others) and the record of branch (fields:
        the values as git config holds them, text). Returns self."""
        self.branches[path] = [branch, *others]
        store = self.config.setdefault(path, {})
        for key, value in fields.items():
            store[f'branch.{branch}.{key}'] = value
        return self

    def called(self, *prefix, path=None):
        """The calls (their args) whose arguments start with prefix, at path when given."""
        return [args for at, args, _, _ in self.calls if (path is None or at == path) and args[: len(prefix)] == prefix]

    def builtin(self, path, args):
        """The answer of the record model, or None when the call is not one it models."""
        if args[:2] == ('config', '--local'):
            store = self.config.setdefault(path, {})
            if args[2] == '--get-regexp':
                lines = [f'{key} {value}' for key, value in store.items() if re.search(args[3], key)]
                return (0, '\n'.join(lines) + ('\n' if lines else ''), '') if lines else (1, '', '')
            if args[2] == '--get':
                return (0, store[args[3]] + '\n', '') if args[3] in store else (1, '', '')
            if args[2] == '--unset-all':
                store.pop(args[3], None)
                return 0, '', ''
            store[args[2]] = args[3]
            return 0, '', ''
        if args[0] == 'for-each-ref' and args[-1] == 'refs/heads' and path in self.branches:
            return 0, ''.join(f'{name}\n' for name in self.branches[path]), ''
        return None

    def __call__(self, path, *args, check=True, timeout=120, env=None, stdin=None):
        """common.git's signature: the CompletedProcess of the answer; check raises common.Refused as git does."""
        self.calls.append((path, args, stdin, env))
        found = None
        for at, prefix, answer in self.rules:
            if (at is None or at == path) and args[: len(prefix)] == prefix:
                found = answer_of(answer, path, args, stdin, env)
                break
        if found is None:
            found = self.builtin(path, args) or (0, '', '')
        code, out, err = found
        done = subprocess.CompletedProcess(['git', '-C', path, *args], code, out, err)
        if check and code != 0:
            raise common.Refused(f'git {" ".join(args)}: {(err or out).strip() or f"exit {code}"}')
        return done

    def install(self, case):
        """Replaces common.git with this fake for the test case. Returns self."""
        patcher = mock.patch.object(common, 'git', self)
        patcher.start()
        case.addCleanup(patcher.stop)
        return self


class FakeFlow:
    """common.flow answered from rules on its arguments (the git-flow.py command first); calls keeps each call's
    args. The default answer is exit 0 with no output."""

    def __init__(self):
        """No rule, no call yet."""
        self.rules = []
        self.calls = []

    def on(self, *prefix, out='', code=0, why=''):
        """Answers the calls whose arguments start with prefix with (code, out, why); a rule added later wins."""
        self.rules.insert(0, (tuple(prefix), (code, out, why or (f'git-flow.py exit {code}' if code else ''))))
        return self

    def __call__(self, git_flow, *args, timeout=120):
        """common.flow's signature: (exit code, stdout, the reason)."""
        self.calls.append(args)
        for prefix, answer in self.rules:
            if args[: len(prefix)] == prefix:
                return answer
        return 0, '', ''

    def install(self, case):
        """Replaces common.flow with this fake for the test case. Returns self."""
        patcher = mock.patch.object(common, 'flow', self)
        patcher.start()
        case.addCleanup(patcher.stop)
        return self


def completed(code=0, out='', err='', argv=('fake',)):
    """A CompletedProcess of a subprocess the test stands in for."""
    return subprocess.CompletedProcess(list(argv), code, out, err)


def write(path, text=''):
    """Writes a text file, its folders made first. Returns the path."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write(text)
    return path


def load_entry():
    """scripts/work-branch.py loaded as a module (its name has a hyphen), once."""
    if 'work_branch' not in sys.modules:
        spec = importlib.util.spec_from_file_location('work_branch', SCRIPTS / 'work-branch.py')
        module = importlib.util.module_from_spec(spec)
        sys.modules['work_branch'] = module
        spec.loader.exec_module(module)
    return sys.modules['work_branch']


SCRIPT_FILES = {
    'git_flow': 'scripts/git-flow.py',
    'guard_bash': 'scripts/guard-bash.py',
    'run_record': 'scripts/run-record.py',
    'index': 'scripts/index.py',
    'index_driver': 'scripts/lib/index-driver.sh',
    'session_rename': 'scripts/session-rename.py',
    'validate': 'scripts/validate.sh',
    'compose': 'docker/compose.yaml',
    'gitleaks_config': 'docker/config/gitleaks-history.toml',
    'project_state': 'scripts/aiwp-project-state.sh',
    'custom_repos': 'scripts/custom-repos.sh',
    'agent_copy': 'scripts/agent-copy.py',
    'playground': 'scripts/playground.py',
}


def profile(**changes):
    """A profile of work-branch.py, as scripts/work-branch.json lays out a workspace; changes replace top keys."""
    data = {
        'name': 'aiwp',
        'command': 'wb',
        'remote': 'origin',
        'works': '.work/clones',
        'repos': {'projects': 'projects', 'own': ['custom/pocs', 'custom/tools'], 'single': None},
        'data': {'root': 'custom', 'own_repository': True, 'branch': None, 'remote': 'origin', 'clean': 'own'},
        'scripts': dict(SCRIPT_FILES),
        'playgrounds': '.work/playgrounds',
        'hooks_cwd': '.',
        'work_files': ['gate-*.md', '.gate-*', '.request', 'agent-*.compose.yaml'],
        'gate_record': '.gate-{clone}',
        'settings': '.claude/settings.local.json',
        'index_status': {'run_command': '/request', 'plan_command': '/new-request', 'works_source': 'status'},
    }
    data.update(changes)
    return data


class EntryCase(unittest.TestCase):
    """A workspace root under a temporary folder (projects/billing-api, the data root custom/ with its requests, the
    works folder, the script files), its profile, a fake git and git flow, subprocess.run answered by rules (answer),
    and no Claude Code session in the environment. self.layout is its Layout; main and call run the entry."""

    PROFILE = None

    def left_nothing(self, scripts, cwd, there):
        """Fails the test that left a file in the scripts folder or in the folder it ran from (a path the fakes gave
        relative, resolved against the current directory): every write of a test goes under its temporary root."""
        self.assertEqual(sorted(set(os.listdir(SCRIPTS)) - scripts), [], f'left in {SCRIPTS}')
        self.assertEqual(sorted(set(os.listdir(cwd)) - there), [], f'left in {cwd}')

    def setUp(self):
        """The root, the profile, the fakes and the patches."""
        self.wb = load_entry()
        self.addCleanup(self.left_nothing, set(os.listdir(SCRIPTS)), os.getcwd(), set(os.listdir(os.getcwd())))
        self.root = os.path.realpath(tempfile.mkdtemp(prefix='work-branch-'))
        self.addCleanup(shutil.rmtree, self.root, True)
        self.addCleanup(os.chdir, os.getcwd())
        for rel in SCRIPT_FILES.values():
            write(os.path.join(self.root, rel))
        self.projects = os.path.join(self.root, 'projects')
        self.source = os.path.join(self.projects, 'billing-api')
        self.data = os.path.join(self.root, 'custom')
        self.works = os.path.join(self.root, '.work', 'clones')
        for folder in (self.source, os.path.join(self.data, 'requests', 'to-do'),
                       os.path.join(self.data, 'requests', 'doing'), self.works):  # fmt: skip
            os.makedirs(folder, exist_ok=True)
        self.profile_path = os.path.join(self.root, 'profile.json')
        with open(self.profile_path, 'w', encoding='utf-8') as handle:
            json.dump(self.PROFILE or profile(), handle)
        environ = mock.patch.dict(os.environ)
        environ.start()
        self.addCleanup(environ.stop)
        for name in ('CLAUDE_CODE_SESSION_ID', 'CLAUDECODE', 'AIWP_SECRETS_CMD', 'AIWP_DOCKER', 'AIWP_VALIDATE'):
            os.environ.pop(name, None)
        self.git = FakeGit().install(self)
        self.flow = FakeFlow().install(self)
        self.answers = []
        self.runs = []
        patcher = mock.patch.object(subprocess, 'run', side_effect=self.dispatch)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.layout = self.wb.Layout(self.root, self.profile_path)

    def answer(self, word, code=0, out='', err='', result=None):
        """Answers the subprocess.run calls whose argv holds the word (an element) with (code, out, err), or with
        result (a CompletedProcess, an exception raised, or a callable of the argv and keywords); later wins."""
        self.answers.insert(0, (word, result if result is not None else completed(code, out, err)))

    def dispatch(self, argv, **kwargs):
        """The stand-in of subprocess.run: the first answer whose word is in argv, else exit 0."""
        self.runs.append((list(argv), kwargs))
        for word, result in self.answers:
            if word in argv:
                if isinstance(result, BaseException):
                    raise result
                if callable(result):
                    return result(argv, **kwargs)
                return result
        return completed(0)

    def ran(self, word):
        """The argvs of the subprocess.run calls holding word."""
        return [argv for argv, _ in self.runs if word in argv]

    def call(self, function, *args, **kwargs):
        """Runs a function of the entry: (its result, or the code of Stop; stdout; stderr)."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                result = function(*args, **kwargs)
            except self.wb.Stop as stop:
                result = stop.code
        return result, out.getvalue(), err.getvalue()

    def main(self, *argv, stdin=''):
        """main with --root and --profile, stdin given: (exit code, stdout, stderr)."""
        with mock.patch.object(sys, 'stdin', io.StringIO(stdin)):
            return self.call(self.wb.main, ['--root', self.root, '--profile', self.profile_path, *argv])

    def stops(self, code, function, *args, **kwargs):
        """Asserts the function stops with code; returns its stderr."""
        result, _, err = self.call(function, *args, **kwargs)
        self.assertEqual(result, code, err)
        return err

    def clone(self, work='2026-12-10-total', name='billing-api', branch='feat/total', **fields):
        """A clone folder <works>/<work>/<name> with a .git folder, recorded in the fake git. Returns its path."""
        path = os.path.join(self.works, work, name)
        os.makedirs(os.path.join(path, '.git'), exist_ok=True)
        self.git.record(path, branch, **fields)
        self.git.on('rev-parse', '--show-toplevel', out=path + '\n', path=path)
        return path
```

### `workspace/scripts/work-branch.json` (novo, 57 linhas)

```json
{
  "name": "aiwp",
  "command": "python3 -I -B scripts/work-branch.py --root . --profile scripts/work-branch.json",
  "remote": "origin",
  "works": ".work/clones",
  "repos": {
    "projects": "projects",
    "own": [
      "custom/pocs",
      "custom/tools"
    ],
    "single": null,
    "single_name": null
  },
  "data": {
    "root": "custom",
    "own_repository": true,
    "branch": null,
    "remote": "origin",
    "clean": "own"
  },
  "scripts": {
    "git_flow": "scripts/git-flow.py",
    "guard_bash": "scripts/guard-bash.py",
    "run_record": "scripts/run-record.py",
    "index": "scripts/index.py",
    "index_driver": "scripts/lib/index-driver.sh",
    "session_rename": "scripts/session-rename.py",
    "validate": "scripts/validate.sh",
    "compose": "docker/compose.yaml",
    "gitleaks_config": "docker/config/gitleaks-history.toml",
    "project_state": "scripts/aiwp-project-state.sh",
    "custom_repos": "scripts/custom-repos.sh",
    "agent_copy": "scripts/agent-copy.py",
    "playground": "scripts/playground.py"
  },
  "playgrounds": ".work/playgrounds",
  "hooks_cwd": ".",
  "work_files": [
    "gate-*.md",
    ".gate-*",
    ".request",
    "attempts.json",
    "agent-*.compose.yaml",
    "agent-*.ports.env"
  ],
  "gate_record": ".gate-{clone}",
  "settings": ".claude/settings.local.json",
  "clone_settings": null,
  "index_args": [],
  "types": null,
  "index_status": {
    "run_command": "/request",
    "plan_command": "/new-request",
    "works_source": "aiwp-cmds.sh status"
  }
}
```

### `workspace/scripts/work-branch.py` (novo, 2337 linhas)

```python
#!/usr/bin/env python3
"""The work branches of a workspace: a thin entry over the libraries of scripts/workbranch/.

It maps a layout, given as a JSON profile and a root, to the parameters of the libraries (the source of each
repository, the works folder, the data root and its repository, the product scripts they call) and runs one command.
Nothing is inferred from where this file lives but its own code (the workbranch package beside it): the root and the
profile are required. The protections are fixed here, never in a profile: the secret scan and the refusal of local
env files at push, only the own branch leaving in a session, never a force, the scanner command.

Run: python3 -I -B scripts/work-branch.py --root <folder> --profile <file> <command> [args] (--help).
"""

import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.realpath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from workbranch import common, hooks, leave, life, link, push, record, requests, run, settings, transition  # noqa: E402

USAGE = """\
Usage: python3 -I -B scripts/work-branch.py --root <folder> --profile <file> <command> [args] [--help]

The work branches of a workspace: a branch of a repository checked out in its own path, <works>/<work>/<clone>/,
where everything is allowed; it is pushed at every commit and reaches its base only through the gate. --root is the
workspace's folder and --profile the JSON file of its layout (paths relative to the root: the sources of the
repositories, the works folder, the data root, the product scripts); both are required. <work> is
<yyyy-mm-dd>-<kebab-slug>, one folder per request.

Two layouts, told by the profile, never by its name: the data root a repository of its own (data.own_repository
true: its transition commits sit on the tip of its branch and are pushed after), or the data root a folder of the one
repository the works clone, the root itself (data.own_repository false, repos.single "."): its transition commits
sit right on what the remote holds, checked there, and are pushed at once (start, put back, drop, archive), a request
starts before its clone opens, and merged records the merge in the work branch.

Commands:
  start <name> [--branch <type>/<slug>] [--start-anyway]
        A request of to-do starts: "chore(requests): start <name>" moves it to doing (index.py move; --branch named
        in its body). Refused: a name the index lacks (inside the work repository: the remote's; how to take it there
        is said), a request not in to-do (in progress, merged, archived), one not eligible (index.py eligible exit 1:
        ready not true), or one held only by the person's decision without --start-anyway (eligible exit 3: a
        required predecessor not delivered, a notWith in doing; "request:<name> starts only with the <person>'s
        decision: <reasons>; <run_command> asks it (start --start-anyway)", <person> the profile's
        index_status.person, else person). A suggested predecessor out of order is a "warning:" line. Then: open
        --branch <type>/<slug> --request <name>.
        --start-anyway: the person decided (the run command asks, never the model): index.py move --start-anyway
        keeps the reasons as "accepted" in the history entry, and the commit body gets "- started by the person's
        decision, out of: <reasons>". An eligible request starts as without it; exit 1 of eligible still refuses.
        Only start and open --request take it.
  open [<work>] [<repo>...] [--branch <type>/<slug>] [--request <name> [--start-anyway]] [--resume]
        <work> omitted: the work of a clone of the repo open already on that --branch, else <today>-<slug> (the local
        date); with neither <work> nor --branch, a usage error.
        <repo>: a folder relative to the projects folder of the profile, at any depth, a repo inside another one
        included; <own folder>/<name> for a repository of its own (custom/pocs/<name>, custom/tools/<name>); or the
        name of the data root's repository (custom). Optional when the profile has one repository. For each: clones
        it to <works>/<work>/<clone>/ (<clone>: its path with each / as --), its remote the real one, on the branch
        (default feat/<slug of work>) the git flow starts (git-flow.py start: type, base and start are the flow's);
        records the base, the source, the kind, the owning session (CLAUDE_CODE_SESSION_ID) in branch.<name>.* of
        the clone's own configuration; installs its hooks (below), copies its .env and local.settings.json files,
        configures the merge driver of the index, and pushes the branch. Prints "path: <clone>". A clone open
        already is reused ("(already open)"): its record and hooks written anew (a clone of the old aiwp.* shape
        too, those keys left in place), its owner the session that opens it. A fix-qa/ or fix-main/ branch needs
        its base on the remote of every repo, checked before any clone.
        The profile's types, a list, filter the types the git flow takes (a type off it: 2, the list said; open
        and start --branch); null keeps the flow's answer alone. Inside the work repository, a root with no remote
        is refused before anything.
        Every clone, new or reused, also gets the execution record of its work branch (run-record.py init) and, with
        the profile's clone_settings, the "language" of the root's settings in that file of the clone (git-ignored
        there; its other keys kept, a language it has never replaced): "language: <it> (from the root <file>)".
        Inside the work repository, --request of a request in to-do runs start first, before any clone, so the new
        branch holds the move; one in doing there is linked.
        --request <name>: the request the work runs, through the index of the data root: in to-do it starts (a
        request not committed is scanned for secrets, then committed as "chore(requests): add <name>"; then the
        move, "chore(requests): start <name>", each checked by index.py shape); in doing it resumes. Refused before
        any clone: a name the index lacks, a request merged or archived, one not eligible, one held only by the
        person's decision without --start-anyway (as start; "(open --start-anyway)"), a doing/ file of the same
        name, another work recording it, a work recording another one; --start-anyway with no --request: 2. The data
        root is pushed after (no remote, or a failed push: an attention: line, the commits stay; a later run pushes
        what was left).
        --resume: a branch on the remote already is gone on from there.
  run <work>[/<clone>] [--level 1|2|3|4|production] [--class <class>] -- <command>...
        <work> alone names its one clone (run, push and merged). Runs the command in the clone through the
        execution record (run-record.py run), once the judge of place says it stays there: a wrong place is denied;
        a remote or an unclear command is refused with the command that runs it through the record, for the
        permission mode to judge.
  status [<work>]
        Per work that records a request: "<works>/<work>  request=<file>" ("(missing)" when gone). Per clone:
        "<path>  branch= base= ahead= not-pushed= uncommitted= owner= in-<base>=yes|no" (after a fetch; one that
        failed: "(<remote> not fetched: as of the last fetch)"), then its Docker copy groups ("  copy: <group>
        <state> ports=<ports>", agent-copy.py list; "Docker: not reachable" once) and its playground ("  playground:
        ...", playground.py status). Without <work>, last: the playgrounds of <playgrounds>/final/, then one "stale:
        <file>" line per file of requests/doing/ no work records.
  push <work>[/<clone>]
        Pushes the branch now, never forced, with the checks of what leaves.
  close <work> [--discard [--start-over]]
        Deletes <works>/<work>/ when no clone would lose anything (files not committed, a stash, commits off the
        remote, its branch not in <base> of the repository it was cloned from) and the folder holds only clones and
        the work's own files. Before the folder goes, the Docker copy groups of its clones are destroyed (agent-copy.py
        destroy: only agent_ groups, by their compose project label) and its playgrounds stopped and deleted
        (playground.py stop --delete); one that stays is an attention line, and the folder goes anyway. A clone of
        the root itself (repos.single ".") is judged in <remote>/<base> after a fetch, and its branch, merged there,
        is deleted on the remote once the folder is gone (a plain push --delete, never a permanent branch); a
        repository of its own keeps it (its gate deletes it). A folder whose works folder cannot be written is not
        touched; one deleted only in part keeps its merged branches in <works>/.<work>.closing.json, and close run
        again deletes them once the folder is gone (each with the lease of the tip judged merged).
        --discard deletes anyway and puts the request back in to-do ("chore(requests): put back <name>");
        --start-over first deletes each work branch on its remote (with the lease of the sha it pushed last), keeps
        the request in doing and marks its "## Stopped" section. Inside the work repository the put back runs before
        anything is deleted, and a start over commits nothing.
  merged [<work>[/<clone>]] [--request <name>]
        After the gate merged the clone: the request (the work's, else --request) goes to dev with the repo and the
        sha phase 1 judged, its Execution block committed with the move ("chore(requests): merged <name> into
        <base>"), then pushed. Run again: "already". Inside the work repository, before phase 1 and in the work
        branch: the move, repos=[<repos.single_name> at HEAD], its file with the Execution block, one commit checked
        by index.py shape first and pushed by the clone's hooks, run by the index.py of that checkout; with no <work>,
        at the root on its data branch (--request needed).
  index <command> [args]
        python3 -I -B <index.py> --root <data root> <index_args> <command> [args] (index_args: the profile's global
        options of index.py); status gets the names and the works of the profile; set <name> --step <id>
        <field>=<value>... is committed at once from HEAD and pushed (inside the work repository: written as is).
  drop <name> [--reason <text>] [--by <name>]
        A request in to-do or a plan in planning goes to the archive's dropped/, committed and pushed. Inside the
        work repository the commit holds the move alone: --reason and --by are a usage error (they go in a work
        branch after it, index.py set <name> reason=<text> by=<name>).
  archive [--plans|--requests] [--days <n>]
        The requests in main and plans promoted for more than <n> days (default 7) go to the archive, one commit.
  hook <name> <path> [git arguments]
        What the clone's hooks exec: pre-commit (the commit lock, in a session), post-commit, post-merge,
        post-rewrite (push the branch), pre-push (never a force; in a session only the own branch; no local env
        file, no secret). To a scratch destination, an absolute path inside the clone's own tmp/ (a test's throwaway
        repository), any branch passes; a tag, a ref outside refs/heads/ and a force stay refused, and what leaves is
        judged with the commits of the remote counted as sent.
  _stop-check
        The Claude Code Stop hook (its JSON on stdin): blocks once while a clone the session owns has a commit not
        on the remote; a clone with no owner warns.

Not here (scripts/aiwp-cmds.sh): up, down, deploy, rollback, playground, custom-main, gate, apply, developer,
checkpoint, bring, bring-branch, promote, bugfix, qa.

The locks of a session hold when CLAUDE_CODE_SESSION_ID or CLAUDECODE is set, or Claude Code is among the processes
above (git-flow.py session). Environment: AIWP_SECRETS_CMD replaces the gitleaks run (tests: it gets the path and the
range); AIWP_DOCKER and AIWP_VALIDATE replace docker and validate.sh in the scan of a request it commits (tests).

Examples:
  python3 -I -B scripts/work-branch.py --root . --profile scripts/work-branch.json open 2026-12-10-invoice-total \\
      billing-api --request invoice-total
  python3 -I -B scripts/work-branch.py --root . --profile scripts/work-branch.json start invoice-total \\
      --branch feat/invoice-total
  python3 -I -B scripts/work-branch.py --root . --profile scripts/work-branch.json open billing-api \\
      --branch feat/invoice-total --request invoice-total
  python3 -I -B scripts/work-branch.py --root . --profile scripts/work-branch.json run \\
      2026-12-10-invoice-total/billing-api --level 1 -- npm test

Exit: 0 ok; 1 refused or failed; 2 usage error.
"""

WORK_RE = re.compile(r'^[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9]+(-[a-z0-9]+)*$')
NAME_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]*$')
SESSION_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$')
VERSIONED = ('fix-qa', 'fix-main')
FIX_KINDS = ('fix-qa', 'fix-main', 'fix-qa-down', 'fix-main-down')
SCRIPT_KEYS = ('git_flow', 'guard_bash', 'run_record', 'index', 'index_driver', 'session_rename', 'validate',
               'compose', 'gitleaks_config')  # fmt: skip
# The scripts of the notes open prints, each optional in a profile (absent or null: no such note).
NOTE_KEYS = ('project_state', 'custom_repos')
# The scripts of the Docker copies and the playgrounds of status and close, each optional in a profile (absent or
# null: none of those lines or actions), with the profile's playgrounds folder.
DOCKER_KEYS = ('agent_copy', 'playground')
OVERRIDE_GROUP = re.compile(r'^name: "(agent_[0-9a-z_-]*)"$')
DOCKER_DOWN = 3
STATE_TIMEOUT = 20
TAGS_TIMEOUT = 30
ARCHIVE_README = """\
# Archive

What left the work: `requests/` (requests in production for more than the days of `/archive`), `plans/` (plans
promoted for more than those days) and `dropped/` (requests and plans dropped by `/request --drop` and
`/draft-prompt --drop`), each with its entry in `index.json`, written only by `scripts/index.py`.

Nothing here is read unless the person asks: no skill, rule or session lists these folders or opens their files on
its own. `/new-request --status --archive <days>` lists what was archived in the last days.
"""


class Stop(Exception):
    """Ends the command with an exit code, after its message was printed."""

    def __init__(self, code):
        """Keeps the exit code."""
        super().__init__(code)
        self.code = code


class IndexRefused(common.Refused):
    """index.py refused a command inside an operation: its exit code is the command's."""

    def __init__(self, message, code):
        """Keeps the message and index.py's exit code."""
        super().__init__(message)
        self.code = code


def say(line=''):
    """Prints a line on stdout at once (subprocesses write to the same stream)."""
    print(line, flush=True)


def tell(line):
    """Prints a line on stderr at once."""
    sys.stdout.flush()
    print(line, file=sys.stderr, flush=True)


def die(code, text):
    """Prints "error: <text>" on stderr and stops with the code."""
    tell(f'error: {text}')
    raise Stop(code)


class Layout:
    """The layout of a workspace: the root and the profile's places, as absolute paths, and its names."""

    def __init__(self, root, profile_path):
        """Reads the profile; raises common.Usage for a root or profile that is missing or not a profile."""
        self.root = common.physical(root)
        if self.root is None:
            raise common.Usage(f'--root is no folder: {root}')
        self.profile = os.path.realpath(profile_path)
        try:
            with open(self.profile, encoding='utf-8') as handle:
                data = json.load(handle)
        except (OSError, ValueError) as error:
            raise common.Usage(f'--profile cannot be read as JSON: {profile_path} ({error})') from error
        try:
            self.name = str(data['name'])
            self.command = str(data['command'])
            self.remote = str(data['remote'])
            self.works = self.path(data['works'])
            repos = data['repos']
            self.projects = self.path(repos['projects']) if repos.get('projects') else None
            self.own = [str(folder).strip('/') for folder in repos['own']]
            self.single = repos.get('single')
            self.single_name = str(repos['single_name']) if repos.get('single_name') else None
            data_root = data['data']
            self.data_rel = str(data_root['root']).strip('/')
            self.data_root = self.path(self.data_rel)
            self.data_own = bool(data_root['own_repository'])
            self.data_repo = self.data_root if self.data_own else self.root
            self.data_branch = data_root.get('branch')
            self.data_remote = str(data_root['remote'])
            self.clean = str(data_root['clean'])
            self.scripts = {key: self.path(data['scripts'][key]) for key in SCRIPT_KEYS}
            self.scripts.update(
                {
                    key: self.path(data['scripts'][key]) if data['scripts'].get(key) else None
                    for key in NOTE_KEYS + DOCKER_KEYS
                }
            )
            self.playgrounds = self.path(data['playgrounds']) if data.get('playgrounds') else None
            self.hooks_cwd = self.path(data['hooks_cwd'])
            self.work_files = [str(pattern) for pattern in data['work_files']]
            self.gate_record = str(data['gate_record'])
            self.settings = self.path(data['settings'])
            self.clone_settings = str(data['clone_settings']) if data.get('clone_settings') else None
            self.index_args = [str(word) for word in data.get('index_args') or []]
            types = data.get('types')
            if types is not None and not isinstance(types, list):
                raise TypeError('types')
            self.types = None if types is None else [str(word) for word in types]
            names = data['index_status']
            self.run_command = str(names['run_command'])
            self.plan_command = str(names['plan_command'])
            self.works_source = str(names['works_source'])
            self.close_command = str(names['close_command']) if names.get('close_command') else None
            # Who decides a start held by its order or its concurrency, as the refusal names them.
            self.person = str(names.get('person') or 'person')
        except (KeyError, TypeError, AttributeError) as error:
            raise common.Usage(f'--profile is not a profile of work-branch.py: {error} missing or wrong') from error
        if self.clean not in transition.CLEAN:
            raise common.Usage(f'--profile: data.clean is one of {", ".join(transition.CLEAN)}')
        if self.clone_settings is not None:
            self.relative(self.clone_settings)
        if self.types is not None and not self.types:
            raise common.Usage('--profile: types is a list of branch types, or null for every type the flow takes')

    def path(self, rel):
        """A place of the profile, relative to the root, as an absolute path."""
        rel = str(rel)
        if os.path.isabs(rel) or '..' in rel.split('/'):
            raise common.Usage(f'--profile: a place is relative to the root, inside it: {rel}')
        return os.path.normpath(os.path.join(self.root, rel))

    # The facts of the layout the behaviors follow, never the name of a profile.

    @property
    def repo_is_root(self):
        """Whether the one repository the works clone is the root itself (repos.single '.')."""
        return self.single == '.'

    @property
    def data_in_work(self):
        """Whether the data root is a folder of the work repository (the root itself, not a repository of its own).
        Its index then moves on the shared branch only by a transition commit that sits on what the remote holds and
        is pushed at once, the start of a request runs before its clone opens (so the new branch holds the move), and
        the record of a merge is a commit of the work branch."""
        return not self.data_own and self.repo_is_root

    @property
    def on(self):
        """Where a transition commit sits: 'remote' (on what the remote holds, pushed at once) when the data root is
        inside the work repository, else 'head' (on the tip of its branch, pushed after)."""
        return 'remote' if self.data_in_work else 'head'

    def relative(self, rel):
        """A path the profile gives relative to a folder (a clone), checked to stay inside it; returns it."""
        if os.path.isabs(rel) or '..' in rel.split('/'):
            raise common.Usage(f'--profile: a place is relative to the root, inside it: {rel}')
        return rel

    def rel(self, path):
        """A path relative to the root, for the messages."""
        return os.path.relpath(path, self.root)

    def label(self):
        """The data root's repository as the messages name it: <data root>/."""
        return f'{self.data_rel}/'

    def entry(self, *tail):
        """The argv that runs this entry with the root and the profile, absolute, then tail."""
        return [sys.executable, '-I', '-B', os.path.realpath(__file__), '--root', self.root, '--profile', self.profile,
                *tail]  # fmt: skip

    def doing_prefix(self):
        """The folder of the requests in progress as a work records them, relative to the root."""
        return f'{self.data_rel}/requests/doing'

    def data_prefix(self):
        """The data root relative to its repository, with a trailing /, '' when it is the repository."""
        rel = os.path.relpath(self.data_root, self.data_repo)
        return '' if rel == '.' else rel.replace(os.sep, '/') + '/'


# The environment the entry reads: the session, and whether the locks of a session hold.


def session_id():
    """The Claude Code session of the caller (CLAUDE_CODE_SESSION_ID), None when unset or not a safe id."""
    value = os.environ.get('CLAUDE_CODE_SESSION_ID', '')
    return value if SESSION_RE.match(value) else None


def locks(layout):
    """Whether the flow locks of a session hold: CLAUDE_CODE_SESSION_ID or CLAUDECODE set, or Claude Code among the
    processes above (git-flow.py session; only its "no session" releases them)."""
    if os.environ.get('CLAUDE_CODE_SESSION_ID') or os.environ.get('CLAUDECODE'):
        return True
    code, _, _ = common.flow(layout.scripts['git_flow'], 'session')
    return code != 1


def agent():
    """Whether a commit is made inside Claude Code (its message then ends with the agent marker)."""
    return bool(os.environ.get('CLAUDECODE'))


# The product scripts the entry calls: the git flow, the index and the shell functions of lib/index-driver.sh.


def flow_out(layout, *args):
    """Asks git-flow.py: (exit code, stdout, the reason)."""
    return common.flow(layout.scripts['git_flow'], *args)


def index(layout, *args, root=None):
    """Runs index.py on the data root (or root) with the profile's global options: its CompletedProcess."""
    return transition.index_run(layout.scripts['index'], root or layout.data_root, *layout.index_args, *args)


def driver(layout, function, *args, capture=True):
    """Calls a shell function of lib/index-driver.sh: (exit code, stdout). Its stderr goes to this stderr; with
    capture False its stdout too."""
    sys.stdout.flush()
    done = subprocess.run(
        ['bash', '-c', '. "$1" && shift && "$@"', 'index-driver', layout.scripts['index_driver'], function, *args],
        stdout=subprocess.PIPE if capture else None,
        text=True,
        stdin=subprocess.DEVNULL,
        check=False,
    )
    return done.returncode, (done.stdout or '') if capture else ''


def push_data(layout, own=()):
    """Pushes the data root's repository (index_push): the commits of this run and the transition commits an earlier
    run left; never fails the command (an attention: line says what stays). A layout whose transition commits are
    pushed as they are made (on 'remote') has nothing to push here."""
    if layout.on == 'remote':
        return
    if not layout.data_own and not os.path.isdir(os.path.join(layout.data_repo, '.git')):
        return
    driver(layout, 'index_push', layout.data_repo, layout.scripts['index'], layout.data_root, layout.label(), *own,
           capture=False)  # fmt: skip


# The places: a repo argument, a clone path, the work branch paths.


def source_of(layout, repo):
    """(the source repository's physical path, its clone name, its kind argument) of a repo argument; stops 1 or 2
    as aiwp-cmds.sh open does. '.' is the root itself, only for a profile whose one repository it is (repos.single)."""
    given = repo
    repo = repo.rstrip('/') if repo not in ('', '/') else repo
    data_name = layout.data_rel
    if repo == '.' and layout.repo_is_root:
        src, name = layout.root, layout.single_name or os.path.basename(layout.root)
    elif repo == data_name and layout.data_own:
        src, name = layout.data_root, data_name
    elif any(re.fullmatch(re.escape(own) + r'/[A-Za-z0-9][A-Za-z0-9._-]*', repo) for own in layout.own):
        src, name = os.path.join(layout.root, repo), repo.replace('/', '--')
        if not os.path.isdir(src):
            die(1, f'not found: {repo}')
        if not os.path.lexists(os.path.join(src, '.git')):
            die(1, f'{repo} is not a repository of its own yet; open {data_name}')
    else:
        if layout.projects is None:
            die(2, f'<repo> is one of the repositories of the profile: {given}')
        if repo.startswith('/') or '..' in repo or not repo:
            die(2, f'<repo> is a folder relative to {layout.rel(layout.projects)}/: {given}')
        src, name = os.path.join(layout.projects, repo), None
    real = common.physical(src)
    if real is None:
        die(1, f'repo not found: {given}')
    if layout.projects is not None and real == common.physical(layout.projects):
        die(2, f'<repo> is a folder relative to {layout.rel(layout.projects)}/: {given}')
    top = common.git(real, 'rev-parse', '--show-toplevel', check=False).stdout.strip()
    if not top or os.path.realpath(top) != real:
        die(1, f'not the root of a git repo: {given}')
    if name is None:
        projects = common.physical(layout.projects) if layout.projects else None
        if projects and common.inside(real, projects):
            name = os.path.relpath(real, projects).replace(os.sep, '--')
        else:
            parts = [part for part in repo.split('/') if part not in ('', '.')]
            name = '--'.join(parts)
    return real, name, repo


def clone_path(layout, given):
    """The physical path of <work>/<clone> under the works folder (also given relative to the root, or absolute; a
    <work> alone names its one clone); stops 2 when the <work> of a relative name is no work name, 1 when it leads
    out of the works folder or is no clone there."""
    works = layout.works
    if not given.startswith('/') and not given.startswith(layout.rel(works) + '/'):
        work = given.split('/', 1)[0]
        if work not in ('.', '..') and not WORK_RE.match(work):
            die(2, f'<work> must be <yyyy-mm-dd>-<kebab-slug>: {work}')
    if WORK_RE.match(given) and os.path.isdir(os.path.join(works, given)):
        found = clones_of(os.path.join(works, given))
        if len(found) != 1:
            names = ' '.join(os.path.basename(clone) for clone in found) or 'none'
            die(1, f'{layout.rel(works)}/{given} holds {len(found)} clones ({names}): name one, <work>/<clone>')
        given = os.path.join(given, os.path.basename(found[0]))
    if given.startswith('/'):
        path = given
    elif given.startswith(layout.rel(works) + '/'):
        path = os.path.join(layout.root, given)
    else:
        path = os.path.join(works, given)
    real = common.physical(path)
    if real is None:
        die(1, f'not found: {given}')
    real_works = common.physical(works) or works
    parent = os.path.dirname(real)
    if os.path.dirname(parent) != real_works:
        die(1, f'refused: {given} is not a clone under {layout.rel(works)}/<work>/')
    top = common.git(real, 'rev-parse', '--show-toplevel', check=False).stdout.strip()
    if os.path.realpath(top or '/') != real:
        die(1, f'not a clone: {given}')
    return real


def work_folders(layout):
    """The work folders of the works folder, sorted."""
    if not os.path.isdir(layout.works):
        return []
    return sorted(
        os.path.join(layout.works, name)
        for name in os.listdir(layout.works)
        if os.path.isdir(os.path.join(layout.works, name))
    )


def clones_of(folder):
    """The clones of a work folder (its folders holding .git), sorted."""
    return sorted(
        os.path.join(folder, name)
        for name in os.listdir(folder)
        if os.path.isdir(os.path.join(folder, name)) and os.path.isdir(os.path.join(folder, name, '.git'))
    )


def branch_paths(layout):
    """Every work branch path of the works folder: <works>/<work>/<clone>."""
    return [clone for folder in work_folders(layout) for clone in clones_of(folder)]


def recorded_request(layout, folder):
    """The request a work folder records, relative to the root, or None."""
    return link.recorded(folder, layout.doing_prefix())


def read_record(path):
    """The record of a clone, or None when it has none readable."""
    try:
        return record.read(path)
    except common.Refused:
        return None


def old_key(path, key):
    """A key of the old shape of a clone (aiwp.<key> of its own configuration), or None."""
    done = common.git(path, 'config', '--local', '--get', f'aiwp.{key}', check=False)
    return done.stdout.strip() if done.returncode == 0 and done.stdout.strip() else None


# The data root: its repository, the request files, the secret scan of a request committed by open.


def data_branch(layout):
    """The branch of the data root's repository the transition commits go on: the profile's, else the one checked
    out; stops 1 when there is none."""
    if layout.data_branch:
        return layout.data_branch
    branch = common.out(layout.data_repo, 'symbolic-ref', '-q', '--short', 'HEAD', check=False)
    if not branch:
        die(1, f'{layout.label()} is not on a branch: nothing was changed')
    return branch


def is_data_repo(layout):
    """Whether the data root's repository is a git repository at its own top."""
    top = common.git(layout.data_repo, 'rev-parse', '--show-toplevel', check=False).stdout.strip()
    return bool(top) and os.path.realpath(top) == common.physical(layout.data_repo)


def require_index(layout):
    """Stops 1 unless the data root's repository is a git repository and the index scripts are there."""
    if not is_data_repo(layout):
        die(1, f'{layout.label()} is not a git repo: the request cannot move; nothing was changed')
    if not os.path.isfile(layout.scripts['index']):
        die(1, f'{layout.rel(layout.scripts["index"])} not found: the request cannot move; nothing was changed')
    if not os.path.isfile(layout.scripts['index_driver']):
        die(1, f'{layout.rel(layout.scripts["index_driver"])} not found')


def dpath(layout, rel):
    """A path under the data root, relative to its repository."""
    return layout.data_prefix() + rel


def porcelain(layout, *paths, untracked=False):
    """git status --porcelain of paths under the data root (relative to it), in its repository."""
    args = ['status', '--porcelain'] + (['--untracked-files=all'] if untracked else [])
    return common.out(layout.data_repo, *args, '--', *[dpath(layout, p) for p in paths], check=False)


def tracked(layout, rel):
    """Whether a path under the data root is tracked by its repository."""
    done = common.git(layout.data_repo, 'ls-files', '--error-unmatch', '--', dpath(layout, rel), check=False)
    return done.returncode == 0


def clean_file(layout, rel):
    """Whether a path under the data root is tracked and has no change."""
    return tracked(layout, rel) and not porcelain(layout, rel)


def require_clean(layout, *paths):
    """Stops 1 unless the data root's repository is git and the paths given have no change not committed."""
    if not is_data_repo(layout):
        die(1, f'{layout.label()} is not a git repo; nothing was changed')
    dirty = porcelain(layout, *paths, untracked=True)
    if dirty:
        listed = ';'.join(dirty.splitlines())
        die(1, f'{layout.label()} has changes not committed in what this commit would hold (another session\'s?): '
               f'{listed}; commit them by path first; nothing was changed')  # fmt: skip


def require_committed(layout, rel):
    """Stops 1 unless the request file (relative to the data root) is committed with no change."""
    lab = layout.label()
    if not is_data_repo(layout):
        die(1, f'{lab} is not a git repo: the request cannot move; nothing was changed')
    if not tracked(layout, rel):
        die(1, f'{lab}{rel} is not committed in {lab}: commit it by path first; nothing was changed')
    if porcelain(layout, rel):
        die(1, f'{lab}{rel} has changes not committed: commit them by path in {lab} first; nothing was changed')


def request_entry(layout, name, after):
    """(status, path) of a request of the index; stops 1 for a name it lacks or an index it cannot read."""
    lab = layout.label()
    done = index(layout, 'show', f'request:{name}', '--json')
    said = (done.stdout + done.stderr).strip()
    if done.returncode == 2:
        die(1, f'request not found in the index of {lab}: {name} ({said.removeprefix("error: ")}); {after}')
    if done.returncode != 0:
        die(1, f'the index of {lab} cannot be read: {said.removeprefix("refused: ")}; {after}')
    try:
        item = json.loads(done.stdout)['item']
        return item['status'], item['path']
    except (ValueError, KeyError, TypeError):
        die(1, f'the index of {lab} gave no entry for request:{name}; {after}')
    return None, None


def scan_files(layout, rels):
    """Scans files of the data root (relative to it) for secrets as guard-bash scans a commit there (validate.sh
    --only secrets once docker info answers): (0 clean | 1 a secret | 2 not run, the reason)."""
    docker = os.environ.get('AIWP_DOCKER') or 'docker'
    validate = os.environ.get('AIWP_VALIDATE') or layout.scripts['validate']
    found = shutil.which(docker)
    try:
        answered = found and subprocess.run([found, 'info'], capture_output=True, timeout=15, check=False)
    except (OSError, subprocess.TimeoutExpired):
        answered = None
    if not answered or answered.returncode != 0:
        return 2, 'Docker did not respond'
    listing = os.path.join(layout.root, 'tmp', f'work-branch-scan.{os.getpid()}')
    try:
        os.makedirs(os.path.dirname(listing), exist_ok=True)
        with open(listing, 'w', encoding='utf-8') as handle:
            handle.write(''.join(f'{layout.data_rel}/{rel}\n' for rel in rels))
        done = subprocess.run(
            ['bash', validate, '--only', 'secrets', '--path', layout.data_rel, '--files', listing],
            cwd=layout.root, capture_output=True, text=True, timeout=180, stdin=subprocess.DEVNULL, check=False,
        )  # fmt: skip
    except (OSError, subprocess.TimeoutExpired) as error:
        return 2, f'validate.sh did not run ({error})'
    finally:
        if os.path.exists(listing):
            os.remove(listing)
    if done.returncode == 0:
        return 0, ''
    said = re.sub(r'\x1b\[[0-9;]*[A-Za-z]', '', done.stdout + done.stderr)
    tell('\n'.join(said.strip().splitlines()[-30:]))
    if done.returncode == 1 and re.search(r'leaks found|RuleID|Finding:|tracked by git', said):
        return 1, ''
    return 2, f'validate.sh exit {done.returncode} with no finding'


def pending_shape(layout, name):
    """The shape of the commit of a request of to-do written by hand: an addition, or its file edited."""
    known = common.git(layout.data_repo, 'cat-file', '-e', f'HEAD:{dpath(layout, f"requests/to-do/{name}.md")}',
                       check=False).returncode == 0  # fmt: skip
    return f'request:{name} --edited' if known else f'request:{name} --add'


def blobs(layout, rel):
    """The blobs of a request file and of requests/index.json as they are on disk."""
    files = (dpath(layout, rel), dpath(layout, 'requests/index.json'))
    return ','.join(common.out(layout.data_repo, 'hash-object', '--', f, check=False) for f in files)


def pending_request(layout, name, after):
    """'-' when a request of to-do is committed with its entry, else the blobs open commits once its scan passed and
    a commit of it alone passes index.py shape (built, not committed). Stops 1 before anything changes."""
    lab = layout.label()
    rel = f'requests/to-do/{name}.md'
    index_clean = not porcelain(layout, 'requests/index.json')
    if clean_file(layout, rel) and index_clean:
        return '-'
    ignored = common.git(layout.data_repo, 'check-ignore', '-q', '--no-index', '--', dpath(layout, rel), check=False)
    if ignored.returncode == 0:
        die(1, f'{lab}{rel} is ignored by git in {lab}: it cannot be committed; change {lab}.gitignore or rename it; '
               f'{after}')  # fmt: skip
    files = ([] if clean_file(layout, rel) else [rel]) + ([] if index_clean else ['requests/index.json'])
    code, why = scan_files(layout, files)
    if code == 1:
        die(1, f'{lab}{" ".join(files)} holds a secret (the scan above): take it out, then run it again; {after}')
    if code != 0:
        die(1, f'the secret scan of {lab}{rel} did not run ({why}): a request written by hand is committed only after '
               f'the scan passes. Start Docker and run it again, or commit it and requests/index.json by path in '
               f'{lab} yourself (guard-bash asks you to confirm), then run it again; {after}')  # fmt: skip
    head = common.out(layout.data_repo, 'rev-parse', 'HEAD')
    sys.stdout.flush()
    done = subprocess.run(
        ['bash', '-c', '. "$1" && shift && "$@"', 'index-driver', layout.scripts['index_driver'], 'index_commit_object',
         layout.data_repo, layout.scripts['index'], layout.data_root, 'probe', pending_shape(layout, name), head,
         dpath(layout, 'requests/index.json'), dpath(layout, rel)],
        capture_output=True, text=True, stdin=subprocess.DEVNULL, check=False,
    )  # fmt: skip
    if done.returncode == 1:
        die(1, f'{lab}{rel} and requests/index.json cannot be committed as request:{name} alone:\n'
               f'{done.stderr.strip()}\ncommit the other changes of {lab}requests/index.json first (another '
               f'session\'s?); {after}')  # fmt: skip
    return blobs(layout, rel)


def commit_pending(layout, own, name, scanned, line, after):
    """Commits a request of to-do written by hand as it is on disk (its file and its entry, index_commit, checked by
    index.py shape), once its blobs are still those the scan passed."""
    lab = layout.label()
    rel = f'requests/to-do/{name}.md'
    if blobs(layout, rel) != scanned:
        die(1, f'{lab}{rel} or requests/index.json changed after the secret scan: nothing committed in {lab}; {after}')
    title = f'chore(requests): add {name}'
    message = f'{title}\n\n- {line}' + (f'\n\n{transition.MARKER}' if agent() else '')
    paths = (dpath(layout, 'requests/index.json'), dpath(layout, rel))
    code, out = driver(layout, 'index_commit', layout.data_repo, layout.scripts['index'], layout.data_root, message,
                       pending_shape(layout, name), *paths)  # fmt: skip
    if code != 0:
        die(1, f'the commit of {lab}{rel} and its entry was refused (above): nothing committed in {lab}; {after}')
    sha = out.strip().splitlines()[-1]
    own.append(sha)
    say(f'committed in {lab}: {common.out(layout.data_repo, "rev-parse", "--short", sha)} {title}')


def transition_commit(layout, own, title, body, operation, **options):
    """One transition commit of the data root (transition.commit with the clean mode of the profile, the global
    options of index.py, the shape line said): on the tip of its branch, the push push_data's (on 'head'); or on what
    the remote holds, pushed at once (on 'remote': the data root inside the work repository). Returns the sha, or
    None when there was nothing to move; raises common.Refused as transition.commit does."""
    branch = data_branch(layout)
    result = transition.commit(
        layout.data_repo, layout.data_root, branch, layout.data_remote, title, operation,
        layout.scripts['index'], body=body, agent_marker=agent(), say=say, clean=layout.clean, on=layout.on,
        shape_line=True, index_args=layout.index_args, **options,
    )  # fmt: skip
    if result is None:
        return None
    own.append(result['sha'])
    short = common.out(layout.data_repo, 'rev-parse', '--short', result['sha'])
    if layout.on == 'remote':
        say(f'pushed: {branch} {short} {result["title"]}')
    else:
        say(f'committed in {layout.label()}: {short} {result["title"]}')
    return result['sha']


def remote_transition(layout, title, body, checks, operation):
    """A transition commit of a layout whose data root is inside the work repository (on 'remote'): the checks read
    the copy of the remote's data root; a refusal is said and stops 1 (index.py's own code when it refused the
    operation). Returns the sha, or None when there was nothing to move."""
    try:
        return transition_commit(layout, [], title, body, operation, checks=checks)
    except common.Refused as error:
        tell(f'refused: {str(error).removeprefix("refused: ")}')
        raise Stop(refused_code(error)) from error


def remote_where(layout):
    """The remote branch the transition commits of the layout sit on, as the messages name it: <remote>/<branch>."""
    return f'{layout.data_remote}/{data_branch(layout)}'


def move_request(layout, own, name, source, target, title, body, after, anyway=False):
    """Moves a request between two statuses (index move) in one transition commit, checked by index.py shape; a
    refusal puts the move back and stops 1, saying what follows (after). anyway: a start by the person's decision
    (index move --start-anyway), the reasons it accepted one more line of the body."""
    lab = layout.label()
    paths = ('requests/index.json', f'requests/{source}/{name}.md', f'requests/{target}/{name}.md')
    if porcelain(layout, *paths):
        die(1, f'{lab} has changes not committed in requests/index.json or the files of request:{name} (another '
               f'session\'s?): commit them by path first; {after}')  # fmt: skip

    def operation(move):
        """index move request:<name> <target> [--start-anyway]."""
        move.items = [f'request:{name}']
        done = index(layout, 'move', f'request:{name}', target, *([requests.ANYWAY] if anyway else []))
        if done.returncode != 0:
            said = (done.stdout + done.stderr).strip().removeprefix('refused: ')
            raise IndexRefused(f'index move {name} {target} refused: {said}', done.returncode)
        move.body = requests.with_line(move.body, requests.accepted_line(done.stdout))
        move.shape = [f'request:{name}', '--to', target]

    try:
        transition_commit(layout, own, title, body, operation)
    except common.Refused as error:
        tell(str(error))
        tell(f'nothing committed or pushed: the move written on disk was put back, {lab} is as it was')
        die(1, f'the commit of the move of request:{name} to {target} was refused (above); {after}')


# open


def request_name(layout, given):
    """(the name of a request given by its name, request:<name>, <name>.md or its file in to-do/ or doing/ of the data
    root, the status folder its file named or None). Stops 2 for a path elsewhere or no name."""
    lab = layout.label()
    folder = None
    if '/' in given:
        name = given.removeprefix(layout.root + '/').removeprefix('./')
        for status in ('to-do', 'doing'):
            prefix = f'{layout.data_rel}/requests/{status}/'
            if name.startswith(prefix):
                folder, name = status, name[len(prefix) :]
        if folder is None:
            die(2, f'--request is a name of the index of {lab}, or its file in {lab}requests/to-do/ or '
                   f'{lab}requests/doing/: {given}')  # fmt: skip
    else:
        name = given.removeprefix('request:')
    name = name.removesuffix('.md')
    if not NAME_RE.match(name) or name == 'README':
        die(2, f'--request names one request of the index of {lab}: {given}')
    return name, folder


def resolve_request(layout, given, work_folder, anyway=False, hint='open'):
    """The --request of open (and the request of start, work_folder None): ('pending', <name>, <scan>) for a request
    of to-do or ('doing', <name>, '-'). A request of to-do held only by the person's decision (index eligible exit 3)
    goes on with anyway (--start-anyway), else is refused naming its reasons and the command (hint) that takes the
    option. Stops 2 for a path elsewhere or no name, 1 for the refusals, before anything is created."""
    lab = layout.label()
    after = 'nothing was created'
    name, folder = request_name(layout, given)
    require_index(layout)
    status, path = request_entry(layout, name, after)
    if folder and folder != status:
        die(1, f'request:{name} is {status} ({path}), not in {folder}/; {after}')
    scan = '-'
    if status == 'to-do':
        if os.path.exists(os.path.join(layout.data_root, 'requests', 'doing', f'{name}.md')):
            die(1, f'{lab}requests/doing/{name}.md exists: that request is in progress ({layout.run_command} {name} '
                   f'resumes it or starts over); {after}')  # fmt: skip
        done = index(layout, 'eligible', f'request:{name}')
        if done.returncode == requests.ASK and not anyway:
            held = requests.held_by_decision(name, done.stdout + done.stderr, person=layout.person,
                                             run_command=layout.run_command, hint=hint)  # fmt: skip
            die(1, f'{held}; {after}')
        if done.returncode not in (0, requests.ASK):
            lines = (done.stdout + done.stderr).strip().splitlines()
            die(1, f'{lines[-1] if lines else "not eligible"}; {after}')
        scan = pending_request(layout, name, after)
    elif status == 'doing':
        require_committed(layout, f'requests/doing/{name}.md')
    elif status in ('dev', 'qa', 'main'):
        die(1, f'request:{name} is in {status}: it was merged and does not run again; {after}')
    else:
        die(1, f'request:{name} is {status}, in the archive: it does not run; {after}')
    if work_folder is not None:
        check_link(layout, work_folder, name)
    return ('pending' if status == 'to-do' else 'doing'), name, scan


def check_link(layout, work_folder, name):
    """Stops 1, before anything is created, when the work folder records another request or another work records
    request <name>."""
    try:
        link.check(layout.rel(work_folder), f'{layout.doing_prefix()}/{name}.md', layout.rel(layout.works),
                   layout.doing_prefix())  # fmt: skip
    except common.Refused as error:
        die(1, str(error))


def data_rel(layout):
    """The data root relative to its repository, '.' for the repository itself."""
    return layout.data_prefix().rstrip('/') or '.'


def remote_item(layout, spec, after):
    """The item of the index of the remote's data root (fetched first): (status, path). Stops 1 for a name it lacks
    (saying how to take it there) or an index it cannot read."""
    lab = layout.label()
    where = remote_where(layout)
    try:
        transition.fetch(layout.data_repo, layout.data_remote)
    except common.Refused as error:
        die(1, f'{error}; {after}')
    base = common.rev(layout.data_repo, f'refs/remotes/{where}')
    tmp, copy = transition.remote_copy(layout.data_repo, base, data_rel(layout), os.path.basename(layout.data_root))
    try:
        if copy is None:
            die(1, f'{where} has no index of {lab}; {after}')
        code, item, said = requests.show(layout.scripts['index'], copy, spec, layout.index_args)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if code == 2 and spec.startswith('request:'):
        die(1, f'{requests.not_on_remote(layout.data_repo, data_rel(layout), spec[8:], where)}; {after}')
    if code != 0:
        die(1, f'{spec} in the index of {where}: {said}; {after}')
    return item.get('status'), item.get('path')


def require_type(layout, branch):
    """Stops 2 when the profile's list of branch types (types) does not hold the type of a branch the git flow took:
    a filter on top of the flow's answer, never in its place; with no list (null) the flow's answer alone holds."""
    if layout.types is None:
        return
    if branch.split('/', 1)[0] not in layout.types:
        die(2, f'<type>/<slug> must be one of {" ".join(layout.types)}, a / and a kebab-case slug: {branch}')


def start_request(layout, name, branch, after, anyway=False, hint='start'):
    """The start of request <name> of to-do: moved to doing in one transition commit "chore(requests): start <name>"
    (its body naming the branch, when given). Inside the work repository it sits on what the remote holds and is
    pushed at once, its checks read there (in to-do, eligible); in a data root of its own the request is checked in
    its index, committed first when written by hand (after its secret scan), moved on the tip of its branch and the
    data root pushed. anyway (--start-anyway): the person decided to start a request held only by its order or its
    concurrency; its reasons go in the history entry (accepted) and one more line of the body; without it such a
    request is refused naming the command (hint) that takes the option. Stops 1 when refused."""
    title = f'chore(requests): start {name}'
    body = f'- in progress on the branch {branch}' if branch else ''
    if layout.data_in_work:
        index_py = layout.scripts['index']

        def checks(copy):
            """request:<name> in to-do and eligible, in the remote's index."""
            return requests.start_problems(index_py, copy, name, repo=layout.data_repo, data_rel=data_rel(layout),
                                           where=remote_where(layout), run_command=layout.run_command,
                                           index_args=layout.index_args, say=tell, anyway=anyway,
                                           person=layout.person, hint=hint)  # fmt: skip

        operation = requests.move_operation(index_py, layout.data_root, f'request:{name}', 'doing', layout.index_args,
                                            anyway)  # fmt: skip
        remote_transition(layout, title, body, checks, operation)
        return
    state = resolve_request(layout, name, None, anyway, hint)
    if state[0] == 'doing':
        die(1, f'request:{name} is in doing already: the request is in progress ({layout.run_command} {name} resumes '
               f'it or starts over); {after}')  # fmt: skip
    own = []
    if state[2] != '-':
        commit_pending(layout, own, name, state[2], 'written by hand, committed as it was by start', after)
    move_request(layout, own, name, 'to-do', 'doing', title, body, after, anyway)
    push_data(layout, own)


def cmd_start(layout, args):
    """start <name> [--branch <type>/<slug>] [--start-anyway]."""
    usage = 'usage: start <name> [--branch <type>/<slug>] [--start-anyway]'
    given, branch, anyway = None, None, False
    i = 0
    while i < len(args):
        if args[i] == '--branch':
            if i + 1 >= len(args) or not args[i + 1]:
                die(2, '--branch needs a value')
            branch, i = args[i + 1], i + 1
        elif args[i] == requests.ANYWAY:
            anyway = True
        elif args[i].startswith('-') or given is not None:
            die(2, usage)
        else:
            given = args[i]
        i += 1
    if not given:
        die(2, usage)
    name, _ = request_name(layout, given)
    if branch:
        code, _, why = flow_out(layout, 'check-create', '--by', 'open', branch)
        if code != 0:
            die(2, f'--branch: {why}')
        require_type(layout, branch)
    require_index(layout)
    start_request(layout, name, branch, 'nothing was changed', anyway)
    say(f'request: {layout.doing_prefix()}/{name}.md (in progress); next: {layout.command} open --branch '
        f'{branch or "<type>/<slug>"} --request {name}')  # fmt: skip
    return 0


def require_start_source(layout, repo, src, base, kind):
    """Stops 1, before anything is created, unless the repo has the permanent branch a version start reads on its
    remote (with no remote, locally)."""
    url = common.out(src, 'remote', 'get-url', layout.remote, check=False)
    if url:
        done = common.git(src, 'ls-remote', layout.remote, f'refs/heads/{base}', check=False, timeout=120)
        if done.returncode != 0:
            die(1, f'could not read the remote of {repo}: a {kind} branch starts from the last version of {base} of '
                   f'the remote; nothing was created')  # fmt: skip
        if f'refs/heads/{base}' not in done.stdout.split():
            die(1, f'{repo} has no {base} on its remote: a {kind} branch starts from the last version of {base}; '
                   f'nothing was created')  # fmt: skip
    elif common.rev(src, f'refs/heads/{base}') is None:
        die(1, f'{repo} has no {base}: a {kind} branch starts from the last version of {base}; nothing was created')


def write_record(layout, clone, src, kind, base, session):
    """Writes the record of a clone anew (base, source, kind, the checks of what leaves, the scanner, the session
    when there is one), its hooks and the merge driver of the index."""
    fields = {'base': base, 'source': src, 'kind': kind, 'leave': list(leave.CHECKS),
              'scanner': layout.entry('_scan-secrets')}  # fmt: skip
    if session:
        fields['session'] = session
    record.write(clone, **fields)
    hooks.install(clone, layout.entry('hook'))
    life.configure_index_driver(clone, layout.scripts['index_driver'], layout.scripts['index'])


def reopen(layout, clone, src, repo, branch, kind, work, name):
    """Opens a clone that exists again: refused when it is another repo's or on another branch; else its record and
    hooks written anew (a clone of the old aiwp.* shape: its other local branches, each on the remote, deleted; the
    aiwp.* keys left in place) and its owner the session that opens it."""
    shown = f'{layout.rel(layout.works)}/{work}/{name}'
    rec = read_record(clone)
    source = (rec or {}).get('source') or old_key(clone, 'source')
    if source is None:
        url = common.out(clone, 'remote', 'get-url', layout.remote, check=False)
        expected = common.out(src, 'remote', 'get-url', layout.remote, check=False) or src
        source = src if url and url == expected else None
    if source is None or os.path.realpath(source) != src:
        die(1, f'{shown} exists and is not a clone of {repo}')
    current = (rec or {}).get('branch') or old_key(clone, 'branch')
    if current != branch:
        die(1, f'{shown} is open already on {current or "another branch"}, not {branch}: use another <work>')
    if rec is None:
        for other in common.out(clone, 'for-each-ref', '--format=%(refname:short)', 'refs/heads').splitlines():
            if other == branch:
                continue
            if common.out(clone, 'rev-list', other, '--not', f'--remotes={layout.remote}', check=False):
                die(1, f'{shown} holds the local branch {other} with commits not on the remote: push or delete it, '
                       f'then open again')  # fmt: skip
            common.git(clone, 'branch', '-q', '-D', other)
    base = (rec or {}).get('base') or old_key(clone, 'base')
    if not base:
        code, said, why = flow_out(layout, 'base', '--kind', kind, branch)
        if code != 0:
            die(1, why)
        base = said
    try:
        write_record(layout, clone, src, kind, base, session_id())
    except common.Refused as error:
        die(1, str(error))
    say(f'path: {shown} (already open)')


def note_output(script, args, cwd, timeout):
    """The stdout of bash script args (a note's script), or '' when it is missing, fails to start or times out; its
    exit code is not judged."""
    if not script or not os.path.isfile(script):
        return ''
    try:
        done = subprocess.run(['bash', script, *args], cwd=cwd, capture_output=True, text=True, timeout=timeout,
                              stdin=subprocess.DEVNULL, check=False)  # fmt: skip
    except (OSError, subprocess.SubprocessError):
        return ''
    return done.stdout


def state_note(layout, src):
    """The lines of the state of a repository of the projects folder before it is opened (the profile's
    project_state, --porcelain, its first line): a way down pending, no marker, an outdated marker, or the state.
    Never fails."""
    if (not layout.projects or not common.inside(src, layout.projects)
            or os.path.realpath(src) == os.path.realpath(layout.projects)):  # fmt: skip
        return []
    rel = os.path.relpath(src, layout.projects)
    shown = layout.rel(src)
    text = note_output(layout.scripts['project_state'], ['--porcelain', '--', rel], layout.root, STATE_TIMEOUT)
    fields = (text.splitlines() or [''])[0].split('\t') + [''] * 13
    kind, state, marker, version, pending, down = fields[0], fields[3], fields[4], fields[5], fields[6], fields[11]
    if kind != 'project':
        return []
    ask = f'Ask the person for authorization to run /normalize-projects {rel}; the work goes on either way'
    lines = []
    if down == 'yes':
        lines.append(f'attention: {shown} has a way down pending: a fix merged on main or qa is not in the branch '
                     f'below it yet (/bugfix takes it down); nothing is blocked')  # fmt: skip
    said = {
        'none': f'attention: {shown} has no AI-WORKSPACE-PROJECT marker: not a workspace project yet. {ask}',
        'outdated': f'attention: {shown} is on workspace version {marker}, the workspace on {version}, with '
        f'migrations {pending.replace(",", ", ")} pending. {ask}',
        'current': f'state: {shown} is up to date (marker {marker})',
        'newer': f'state: {shown} has marker {marker}, newer than the workspace ({version})',
        'workspace': f"state: {shown} is the workspace's own repository",
    }.get(state)
    return lines + ([said] if said else [])


def tag_note(layout, src):
    """The attention lines of a repository of an own folder (a POC or tool of its own) before it is opened: each
    published version with no tag (the profile's custom_repos, check). Never fails."""
    if not any(common.inside(src, os.path.join(layout.root, own)) for own in layout.own):
        return []
    text = note_output(layout.scripts['custom_repos'], ['check', layout.rel(src)], layout.root, TAGS_TIMEOUT)
    prefix = 'missing tag: '
    return [f'attention: {line[len(prefix) :]}, a published version with no tag; the work goes on'
            for line in text.splitlines() if line.startswith(prefix)]  # fmt: skip


def start_line(layout, repo, branch, result, versioned):
    """The line saying where a new branch starts (from git-flow.py start), or None."""
    origin, base = result.get('from') or '', result.get('base')
    if origin == 'pre-adoption':
        if repo.split('/')[0] == layout.data_rel:
            return None
        return (f'attention: {repo} has no developer (the git flow is not adopted there yet): {branch} starts from '
                f'main, its base until then')  # fmt: skip
    if origin.startswith('tag='):
        return f'start: {branch} starts from the last version of {base}, {origin[4:]} ({result["start"][:7]})'
    if versioned:
        return f'start: {branch} starts from the tip of {base}, which has no version tag yet ({result["start"][:7]})'
    return None


def work_of_branch(layout, branch, sources):
    """The work of an open given no <work>: the work folder of a clone of one of the sources open already on the
    branch, else <today>-<slug of the branch> (today the local date). Stops 2 when that is no work name."""
    real = {src for _, src, _, _ in sources}
    for folder in work_folders(layout):
        for clone in clones_of(folder):
            rec = read_record(clone) or {}
            source = rec.get('source') or old_key(clone, 'source')
            if rec.get('branch') == branch and source and os.path.realpath(source) in real:
                return os.path.basename(folder)
    work = f'{time.strftime("%Y-%m-%d")}-{branch.split("/", 1)[-1]}'
    if not WORK_RE.match(work):
        die(2, f'--branch gives no work name (<yyyy-mm-dd>-<kebab-slug>): {work}')
    return work


def start_before_open(layout, given, folder, branch, anyway=False):
    """The --request of open when the data root is inside the work repository, before any clone: a request in to-do
    starts first (start_request: the move on what the remote holds, pushed), so the new branch holds it; one in doing
    there is only linked. Refused before anything is created: a request merged or archived, one another work records,
    a work recording another. anyway: --start-anyway, given to the start. Returns ('doing', <name>, '-')."""
    after = 'nothing was created'
    name, _ = request_name(layout, given)
    require_index(layout)
    check_link(layout, folder, name)
    status, _ = remote_item(layout, f'request:{name}', after)
    if status == 'to-do':
        start_request(layout, name, branch, after, anyway, 'open')
    elif status in ('dev', 'qa', 'main'):
        die(1, f'request:{name} is in {status}: it was merged and does not run again; {after}')
    elif status != 'doing':
        die(1, f'request:{name} is {status}, in the archive: it does not run; {after}')
    return 'doing', name, '-'


def settle(layout, clone):
    """What every clone gets at open, new or reused: the preferred language of the root's settings (the profile's
    clone_settings, when given) and the execution record of its work branch (run-record.py init; one it has is
    kept). Never stops open: a failure is an attention: line."""
    if layout.clone_settings:
        line = settings.copy_language(layout.settings, clone, layout.clone_settings, label=layout.rel(layout.settings))
        if line:
            say(line)
    if os.path.isfile(layout.scripts['run_record']):
        base = (read_record(clone) or {}).get('base')
        sys.stdout.flush()
        run.start_record(layout.scripts['run_record'], layout.root, clone, base, stderr=sys.stdout)


def cmd_open(layout, args):
    """open [<work>] [<repo>...] [--branch <type>/<slug>] [--request <name> [--start-anyway]] [--resume]."""
    work, branch, request, resume, repos, anyway = None, None, None, False, [], False
    i = 0
    while i < len(args):
        word = args[i]
        if word == '--branch':
            if i + 1 >= len(args):
                die(2, '--branch needs a value')
            branch, i = args[i + 1], i + 1
        elif word == '--request':
            if i + 1 >= len(args) or not args[i + 1]:
                die(2, '--request needs a file')
            request, i = args[i + 1], i + 1
        elif word == '--resume':
            resume = True
        elif word == requests.ANYWAY:
            anyway = True
        elif word.startswith('-'):
            die(2, f'unknown option: {word}')
        elif work is None and not repos and WORK_RE.match(word):
            work = word
        else:
            repos.append(word)
        i += 1
    if anyway and not request:
        die(2, f"--start-anyway goes only with --request: the start of a request held by the {layout.person}'s "
               f'decision')  # fmt: skip
    if work is None and not branch:
        die(2, '<work> must be <yyyy-mm-dd>-<kebab-slug>, or --branch <type>/<slug> names it (usage: open [<work>] '
               '[<repo>...] --branch <type>/<slug> [--request <name>] [--resume])')  # fmt: skip
    if not repos and layout.single:
        repos = [str(layout.single)]
    if not repos:
        die(2, 'open needs at least one <repo>')
    branch = branch or f'feat/{work[11:]}'
    code, branch_type, why = flow_out(layout, 'type', branch)
    if code != 0:
        die(2, f'--branch: {why}')
    code, _, why = flow_out(layout, 'check-create', '--by', 'open', branch)
    if code != 0:
        die(2, f'--branch: {why}')
    require_type(layout, branch)
    code, base, why = flow_out(layout, 'base', branch)
    if code != 0:
        die(1, f'the git flow gave no base for {branch}')
    versioned = branch_type in VERSIONED
    kinds = {}
    for repo in repos:
        code, kind, why = flow_out(layout, 'kind', repo)
        kinds[repo] = kind
        code, _, why = flow_out(layout, 'check-create', '--by', 'open', '--kind', kind, branch)
        if code != 0:
            die(1, f'{repo}: {why}; nothing was created')
    sources = [(repo, *source_of(layout, repo)) for repo in repos]
    for repo, src, _, _ in sources if layout.data_in_work else []:
        if not common.out(src, 'remote', 'get-url', layout.remote, check=False):
            die(1, f'{repo} has no {layout.remote} remote: its work branches and the transitions of {layout.label()} '
                   f'live there; nothing was created')  # fmt: skip
    if work is None:
        work = work_of_branch(layout, branch, sources)
    folder = os.path.join(layout.works, work)
    state = None
    if request and layout.data_in_work:
        state = start_before_open(layout, request, folder, branch, anyway)
    elif request:
        state = resolve_request(layout, request, folder, anyway)
    if versioned:
        for repo, src, _, _ in sources:
            require_start_source(layout, repo, src, base, f'{branch.split("/")[0]}/')
    session = session_id()
    for repo, src, name, _ in sources:
        kind = kinds[repo]
        for line in state_note(layout, src) + tag_note(layout, src):
            say(line)
        clone = os.path.join(folder, name)
        last = os.path.join(folder, os.path.basename(src))
        if not os.path.exists(clone) and os.path.exists(last):
            old = (read_record(last) or {}).get('source') or old_key(last, 'source')
            if old and os.path.realpath(old) == src:
                clone, name = last, os.path.basename(src)
        if os.path.exists(clone):
            reopen(layout, clone, src, repo, branch, kind, work, name)
            settle(layout, clone)
            continue
        url = common.out(src, 'remote', 'get-url', layout.remote, check=False)
        if not url:
            say(f'attention: {repo} has no remote; the branch is pushed to {layout.rel(src)} itself, not off the '
                f'machine')  # fmt: skip
            url = src
        held = common.git(src, 'ls-remote', url, f'refs/heads/{branch}', check=False, timeout=120)
        on_remote = held.returncode == 0 and bool(held.stdout.strip())
        if on_remote and not resume:
            die(1, f'{branch} already exists on the remote of {repo}: choose another --branch (or --resume to go on '
                   f'with it)')  # fmt: skip
        if resume and held.returncode == 0 and not on_remote:
            say(f'attention: {branch} is not on the remote of {repo}: it starts from {base}')
        try:
            result = life.open(
                src, url, branch, clone, kind=kind, git_flow=layout.scripts['git_flow'],
                hook_command=layout.entry('hook'), remote=layout.remote, session=session, resume=on_remote,
                scanner=layout.entry('_scan-secrets'), env_files_from=src,
                index_driver=(layout.scripts['index_driver'], layout.scripts['index']), local_start=not versioned,
            )  # fmt: skip
        except (common.Refused, common.Usage) as error:
            die(1, f'{repo}: {error}')
        record.write(clone, source=src)
        line = start_line(layout, repo, branch, result, versioned)
        if line:
            say(line)
        for line in result['lines']:
            say(line)
        settle(layout, clone)
        say(f'path: {layout.rel(clone)}')
    if not request:
        return 0
    _, name, scan = state
    own = []
    if state[0] == 'doing':
        push_data(layout)
    else:
        after = (f'the clones stay open: run the same open again, or close them with {layout.command} close {work} '
                 f'--discard')  # fmt: skip
        require_index(layout)
        if scan != '-':
            commit_pending(layout, own, name, scan, f'written by hand, committed as it was by open --request for '
                           f'{layout.rel(folder)}', after)  # fmt: skip
        body = f'- in progress: {layout.rel(folder)}, branch {branch}, repos {" ".join(repos)}'
        move_request(layout, own, name, 'to-do', 'doing', f'chore(requests): start {name}', body, after, anyway)
        push_data(layout, own)
    rel = f'{layout.doing_prefix()}/{name}.md'
    link.record(folder, rel)
    say(f'request: {rel} (in progress in {layout.rel(folder)})')
    return 0


# run, status, push


def cmd_run(layout, args):
    """run <work>/<clone> [--level <n>] [--class <class>] -- <command>..."""
    usage = 'usage: run <work>/<clone> [--level 1|2|3|4|production] [--class <class>] -- <command>...'
    if not args:
        die(2, usage)
    target, rest = args[0], args[1:]
    level = klass = None
    while rest and rest[0] != '--':
        if rest[0] in ('--level', '--class') and len(rest) >= 2:
            if rest[0] == '--level':
                level = rest[1]
            else:
                klass = rest[1]
            rest = rest[2:]
        else:
            die(2, usage)
    if len(rest) < 2:
        die(2, usage)
    argv = rest[1:]
    clone = clone_path(layout, target)
    sys.stdout.flush()
    try:
        return run.run(
            clone, argv, session_id(), branch_paths(layout), layout.root, layout.scripts['run_record'],
            layout.scripts['git_flow'], layout.scripts['guard_bash'], level=level, klass=klass,
            index_py=layout.scripts['index'], index_driver_lib=layout.scripts['index_driver'],
        )  # fmt: skip
    except run.Asked as error:
        tell(str(error))
        return 1
    except common.Refused as error:
        tell(str(error))
        return 1


def clone_line(layout, clone):
    """The status line of one clone."""
    rec = read_record(clone)
    if rec is None:
        return f'{layout.rel(clone)}  branch=? base=? ahead=? not-pushed=? uncommitted=? owner=none'
    state = life.status(clone, layout.remote)
    ahead = '?' if state['ahead'] is None else state['ahead']
    owner = rec.get('session') or 'none'
    inside = 'yes' if state.get('in_base') else 'no'
    note = '' if state.get('fetched', True) else f'  ({layout.remote} not fetched: as of the last fetch)'
    return (f'{layout.rel(clone)}  branch={state["branch"]} base={state["base"] or "?"} ahead={ahead} '
            f'not-pushed={state["not_pushed"]} uncommitted={state["uncommitted"]} owner={owner} '
            f'in-{state["base"] or "base"}={inside}{note}')  # fmt: skip


def cmd_status(layout, args):
    """status [<work>]."""
    if len(args) > 1 or (args and not WORK_RE.match(args[0])):
        die(2, 'usage: status [<work>], <work> as <yyyy-mm-dd>-<kebab-slug>')
    folders = [os.path.join(layout.works, args[0])] if args else work_folders(layout)
    found, seen = False, {}
    for folder in folders:
        if not os.path.isdir(folder):
            continue
        rel = recorded_request(layout, folder)
        if rel:
            missing = '' if os.path.isfile(os.path.join(layout.root, rel)) else ' (missing)'
            say(f'{layout.rel(folder)}  request={rel}{missing}')
        for clone in clones_of(folder):
            found = True
            say(clone_line(layout, clone))
            lines = copies_status(layout, clone, seen)
            if layout.playgrounds:
                place = os.path.join(layout.playgrounds, os.path.basename(folder), os.path.basename(clone))
                lines += playground_status(layout, place, '  ')
            for line in lines:
                say(line)
    if not found:
        say(f'no clone under {layout.rel(layout.works)}/{args[0] if args else ""}')
    if args:
        return 0
    final = os.path.join(layout.playgrounds, 'final') if layout.playgrounds else None
    for name in sorted(os.listdir(final)) if final and os.path.isdir(final) else []:
        if os.path.isdir(os.path.join(final, name)):
            for line in playground_status(layout, os.path.join(final, name), ''):
                say(line)
    for rel in link.stale(layout.works, os.path.join(layout.data_root, 'requests', 'doing'), layout.doing_prefix()):
        say(f'stale: {rel} (no open work records it: {layout.run_command} {os.path.basename(rel)} resumes it or '
            f'starts over)')  # fmt: skip
    return 0


# The Docker copies and the playgrounds of a work: their scripts (agent-copy.py, playground.py) do the work and hold
# the safety; here only the glue that names what to give them.


def copy_override(clone):
    """The override file of a clone's Docker copy: agent-<clone>.compose.yaml beside it, in its work folder."""
    return os.path.join(os.path.dirname(clone), f'agent-{os.path.basename(clone)}.compose.yaml')


def override_group(file):
    """The copy group an override file records (its first line name: "agent_..."), or None."""
    try:
        with open(file, encoding='utf-8') as handle:
            for line in handle:
                found = OVERRIDE_GROUP.match(line.rstrip('\n'))
                if found:
                    return found.group(1)
    except OSError:
        return None
    return None


def docker_found():
    """Whether a docker command is on PATH."""
    return shutil.which('docker') is not None


def script_run(layout, key, args, capture=True):
    """Runs the profile's Python script of key (python3 -I) with args from the root; returns (exit code, stdout).
    Not captured: its output goes to this process's stdout, its stderr with it."""
    sys.stdout.flush()
    command = [sys.executable, '-I', layout.scripts[key], *args]
    if capture:
        done = subprocess.run(command, cwd=layout.root, capture_output=True, text=True, stdin=subprocess.DEVNULL,
                              check=False)  # fmt: skip
        return done.returncode, done.stdout
    done = subprocess.run(command, cwd=layout.root, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, check=False)
    return done.returncode, ''


def copies_status(layout, clone, seen):
    """The "copy:" lines of a clone (agent-copy.py list of its groups: under it, and its override file's). Docker not
    reachable: "Docker: not reachable", once per run (seen['down'] records it)."""
    if not layout.scripts['agent_copy'] or seen.get('down'):
        return []
    args = ['list', '--under', clone]
    group = override_group(copy_override(clone))
    if group:
        args += ['--group', group]
    code, out = script_run(layout, 'agent_copy', args) if docker_found() else (DOCKER_DOWN, '')
    if code == DOCKER_DOWN:
        seen['down'] = True
        return ['Docker: not reachable']
    if code != 0:
        return ['  copy: the groups could not be listed']
    lines = []
    for line in out.splitlines():
        group, state, ports = (line.split('\t', 2) + ['', ''])[:3]
        if group:
            lines.append(f'  copy: {group} {state} ports={ports}')
    return lines


def playground_status(layout, folder, indent):
    """The "playground:" line of a playground folder (playground.py status) after indent, when the folder has one."""
    if not layout.scripts['playground'] or not os.path.isfile(os.path.join(folder, 'playground.json')):
        return []
    code, out = script_run(layout, 'playground', ['status', '--root', layout.root, '--folder', folder])
    line = out.rstrip('\n') if code == 0 else f'playground: {layout.rel(folder)}: its state cannot be read'
    return [f'{indent}{line}']


def destroy_copies(layout, clones):
    """Destroys the copy groups of the clones (each override file's group and --under the clone) through agent-copy.py
    destroy, which touches only agent_ groups by their compose project label. Returns False when one could not be
    destroyed or Docker is not reachable."""
    if not layout.scripts['agent_copy']:
        return True
    args = []
    for clone in clones:
        group = override_group(copy_override(clone))
        args += [group] if group else []
        args += ['--under', clone]
    if not args:
        return True
    if not docker_found():
        say('Docker: not reachable: no copy destroyed')
        return False
    return script_run(layout, 'agent_copy', ['destroy', *args], capture=False)[0] == 0


def destroy_playgrounds(layout, work):
    """Stops and deletes the playgrounds of a work (<playgrounds>/<work>/<clone>/, playground.py stop --delete), then
    its folder when empty. Returns False when one could not be stopped or deleted."""
    if not layout.scripts['playground'] or not layout.playgrounds:
        return True
    base = os.path.join(layout.playgrounds, work)
    if not os.path.isdir(base):
        return True
    done = True
    for name in sorted(os.listdir(base)):
        folder = os.path.join(base, name)
        if os.path.isdir(folder):
            args = ['stop', '--root', layout.root, '--folder', folder, '--delete']
            done = script_run(layout, 'playground', args, capture=False)[0] == 0 and done
    try:
        os.rmdir(base)
    except OSError:
        pass
    return done


def cmd_push(layout, args):
    """push <work>/<clone>."""
    if len(args) != 1:
        die(2, 'usage: push <work>/<clone>')
    clone = clone_path(layout, args[0])
    try:
        sha = push.push(clone, layout.remote, layout.scripts['git_flow'])
    except common.Refused as error:
        tell(f'{layout.name}: {error}')
        return 1
    say(f'{layout.name}: pushed {record.branch_of(clone)} {common.out(clone, "rev-parse", "--short", sha)}')
    return 0


# close


def cmd_close(layout, args):
    """close <work> [--discard [--start-over]]."""
    usage = 'usage: close <work> [--discard [--start-over]]'
    work, discard, over = None, False, False
    for word in args:
        if word == '--discard':
            discard = True
        elif word == '--start-over':
            over = True
        elif work is None and not word.startswith('-'):
            work = word
        else:
            die(2, usage)
    if not work or not WORK_RE.match(work):
        die(2, usage)
    if over and not discard:
        die(2, '--start-over goes with --discard: close <work> --discard --start-over')
    folder = os.path.join(layout.works, work)
    shown = layout.rel(folder)
    left = life.pending_deletions(folder)
    if not os.path.isdir(folder):
        if not left:
            die(1, f'not found: {shown}')
        # An earlier close deleted the folder only in part, and it went since: what it left to delete on the remote.
        say(f'closed: {shown} (deleted already)')
        delete_pending(layout, folder, left)
        return 0
    problems, merged = [], []
    for entry in sorted(os.listdir(folder)):
        if any(fnmatch.fnmatchcase(entry, pattern) for pattern in layout.work_files):
            continue
        path = os.path.join(folder, entry)
        if not os.path.isdir(os.path.join(path, '.git')) or read_record(path) is None:
            problems.append(f'  {entry}: not a clone made by open')
            continue
        src = read_record(path).get('source') or old_key(path, 'source') or ''
        base_in = (src if src and os.path.isdir(src) else '', layout.rel(src) if src else '')
        if layout.repo_is_root and src and os.path.realpath(src) == layout.root:
            # The root itself, the shared repository: its base is judged where it moves, on the remote, after a fetch,
            # and its branch, once merged there, leaves the remote when the folder is gone (the gate of a repository
            # of its own deletes it at its phase 2 instead, and its close judges the local base, so leaves it).
            base_in = None
        if discard:
            continue
        judged = life.close(path, layout.remote, base_in=base_in)
        problems += [f'  {entry}: {reason}' for reason in judged['lose']]
        if base_in is None:
            merged += [(layout.root, url, branch, judged.get('sha')) for url, branch in judged['delete']]
    if problems and not discard:
        tell(f'refused: closing {shown} would lose:\n' + '\n'.join(problems))
        tell('run the gate, push, or close with --discard to delete it anyway (remote branches stay)')
        return 1
    rel = recorded_request(layout, folder)
    name = os.path.basename(rel)[:-3] if rel else None
    lab = layout.label()
    if rel and discard and layout.data_in_work:
        if not over:
            put_back_remote(layout, name, rel, shown)
            rel = None
    elif rel and discard:
        if os.path.isfile(os.path.join(layout.root, rel)):
            require_committed(layout, f'requests/doing/{name}.md')
            if not over:
                require_index(layout)
                if os.path.exists(os.path.join(layout.data_root, 'requests', 'to-do', f'{name}.md')):
                    die(1, f'refused: {lab}requests/to-do/{name}.md exists, so {rel} cannot go back there: rename one '
                           f'of them in {lab} first; nothing was deleted')  # fmt: skip
                status, _ = request_entry(layout, name, 'nothing was deleted')
                if status != 'doing':
                    die(1, f'refused: request:{name} is {status} in the index of {lab}, not doing, so it cannot go '
                           f'back to to-do: {layout.command} index check; nothing was deleted')  # fmt: skip
                require_clean(layout, 'requests/index.json')
        else:
            say(f'attention: {rel} is not in doing/ (moved or deleted): no request to move')
            rel = None
    clones = clones_of(folder)
    # The branches of the clones, read before anything is deleted: the next open of a start over names them.
    branches = sorted({(read_record(clone) or {}).get('branch') or '' for clone in clones} - {''})
    if over:
        failed = False
        for clone in clones:
            try:
                say(life.start_over(clone, layout.remote, layout.scripts['git_flow']))
            except common.Refused as error:
                tell(f'refused: {os.path.basename(clone)}: {error}')
                failed = True
        if failed:
            die(1, f'refused: a remote work branch of {shown} stays (above); the folder is kept')
    if clones and not destroy_copies(layout, clones):
        say(f'attention: a copy group of {shown} was not destroyed (above); the folder goes anyway')
    if not destroy_playgrounds(layout, work):
        say(f'attention: a playground of {layout.rel(os.path.join(layout.playgrounds, work))} was not destroyed '
            f'(above); the folder goes anyway')  # fmt: skip
    # The merged branches are kept beside the folder before it goes: a close that deletes it only in part, run again,
    # still deletes them on the remote, even when the records of its clones went with it.
    if merged:
        life.remember_deletions(folder, [(url, branch, sha) for _, url, branch, sha in merged])
    if not life.remove_folder(folder):
        die(1, f'{shown} could not be deleted in full; its merged branches stay on the remote until a close deletes '
               f'it: close it again')  # fmt: skip
    say(f'closed: {shown}')
    for source, url, branch, _ in merged:
        say(life.delete_remote_branch(source, url, branch, layout.scripts['git_flow'])[1])
    fresh = {(url, branch) for _, url, branch, _ in merged}
    delete_pending(layout, folder, [item for item in left if (item[0], item[1]) not in fresh])
    if not rel:
        return 0
    if not discard:
        if os.path.isfile(os.path.join(layout.root, rel)):
            say(f'attention: {rel} is still in doing/: /merge moves it to dev/ ({layout.command} merged); status lists '
                f'it as stale until then')  # fmt: skip
        return 0
    own = []
    if over and layout.data_in_work:
        say(f'request: {rel} stays in doing/; next: {layout.command} open --branch '
            f'{branches[0] if branches else "<type>/<slug>"} --request {name}')  # fmt: skip
        return 0
    if over:
        file = os.path.join(layout.root, rel)
        with open(file, encoding='utf-8') as handle:
            lines = handle.read().splitlines()
        stopped = max([i for i, line in enumerate(lines) if line.startswith('## Stopped')], default=-1)
        marked = max([i for i, line in enumerate(lines) if re.fullmatch(r'Discarded on [0-9-]+: started over\.', line)],
                     default=-1)  # fmt: skip
        if stopped > marked:
            today = subprocess.run(['date', '+%Y-%m-%d'], capture_output=True, text=True, check=False).stdout.strip()
            with open(file, 'a', encoding='utf-8') as handle:
                handle.write(f'\nDiscarded on {today}: started over.\n')
            title = f'chore(requests): start over {name}'
            message = f'{title}\n\n- {shown} discarded with its remote work branches; the request stays in doing/'
            message += f'\n\n{transition.MARKER}' if agent() else ''
            path = dpath(layout, f'requests/doing/{name}.md')
            if common.git(layout.data_repo, 'commit', '-q', '-m', message, '--', path, check=False).returncode != 0:
                die(1, f'the commit of {rel} failed: commit it by path in {lab}')
            own.append(common.out(layout.data_repo, 'rev-parse', 'HEAD'))
            say(f'committed in {lab}: {common.out(layout.data_repo, "rev-parse", "--short", "HEAD")} {title}')
            push_data(layout, own)
        say(f'request: {rel} stays in doing/: open the new clone with the same --branch and --request {name}')
        return 0
    after = (f'the work folder is deleted and the request stays in doing/: put it back with {layout.command} index '
             f'move {name} to-do, then commit requests/index.json and both paths of its file by path in '
             f'{lab}')  # fmt: skip
    move_request(layout, own, name, 'doing', 'to-do', f'chore(requests): put back {name}',
                 f'- {shown} discarded: the request is pending again', after)  # fmt: skip
    push_data(layout, own)
    say(f'request: {lab}requests/to-do/{name}.md (pending again)')
    return 0


def delete_pending(layout, folder, left):
    """Deletes on their remotes the merged branches an earlier close of the folder left ([(url, branch, sha)]), each
    with the lease of the tip judged merged then, from the root; then forgets them."""
    for url, branch, sha in left:
        say(life.delete_remote_branch(layout.root, url, branch, layout.scripts['git_flow'], sha=sha)[1])
    life.forget_deletions(folder)


def put_back_remote(layout, name, rel, shown):
    """The request of a work discarded goes back to to-do before anything is deleted, when the data root is inside
    the work repository: the transition commit "chore(requests): put back <name>" on what the remote holds, its check
    (in doing) read there, pushed at once. A request no longer in doing/ on the remote: an attention: line, nothing
    moved. Stops 1, nothing deleted, when refused."""
    where = remote_where(layout)
    try:
        transition.fetch(layout.data_repo, layout.data_remote)
    except common.Refused as error:
        die(1, f'{error}: {rel} was not put back; nothing was deleted')
    base = common.rev(layout.data_repo, f'refs/remotes/{where}')
    doing = dpath(layout, f'requests/doing/{name}.md')
    if base is None or common.git(layout.data_repo, 'cat-file', '-e', f'{base}:{doing}', check=False).returncode != 0:
        say(f'attention: {rel} is not on {where} (moved or put back already): no request to move')
        return
    index_py = layout.scripts['index']

    def checks(copy):
        """request:<name> in doing, in the remote's index."""
        return requests.put_back_problems(index_py, copy, name, where=where, index_args=layout.index_args)

    operation = requests.move_operation(index_py, layout.data_root, f'request:{name}', 'to-do', layout.index_args)
    try:
        transition_commit(layout, [], f'chore(requests): put back {name}',
                          f'- {shown} discarded: the request is in to-do again', operation, checks=checks)  # fmt: skip
    except common.Refused as error:
        tell(f'refused: {str(error).removeprefix("refused: ")}')
        die(1, f'{shown} was not deleted: fix what the lines above say and close again')
    say(f'request: {layout.label()}requests/to-do/{name}.md (to-do again)')


# merged


def cmd_merged(layout, args):
    """merged <work>/<clone> [--request <name>]."""
    usage = 'usage: merged <work>/<clone> [--request <name>]'
    target, spec = None, None
    i = 0
    while i < len(args):
        if args[i] == '--request':
            if i + 1 >= len(args) or not args[i + 1]:
                die(2, '--request needs a name')
            spec, i = args[i + 1], i + 1
        elif args[i].startswith('-') or target is not None:
            die(2, usage)
        else:
            target = args[i]
        i += 1
    if layout.data_in_work:
        return merged_in_work(layout, target, spec)
    if not target:
        die(2, usage)
    clone = clone_path(layout, target)
    folder = os.path.dirname(clone)
    work, cname = os.path.basename(folder), os.path.basename(clone)
    after = 'nothing was changed'
    lab = layout.label()
    rec = read_record(clone)
    if rec is None or not rec.get('source'):
        die(1, f'not a clone made by open: {work}/{cname}')
    src, base, branch = rec['source'], rec['base'], rec['branch']
    if not base:
        die(1, f'the clone records no base: {work}/{cname}')
    code, kind, _ = flow_out(layout, 'type', branch)
    if code == 0 and kind in FIX_KINDS:
        die(1, f'refused: {branch} is a fix of {base} or its way down: /bugfix records its request, never merged; '
               f'{after}')  # fmt: skip
    gate = layout.gate_record.replace('{clone}', cname)
    if not os.path.isfile(os.path.join(folder, gate)):
        gate += '.merged'
    if not os.path.isfile(os.path.join(folder, gate)):
        die(1, f'phase 1 of the gate has not passed for {work}/{cname} (no {layout.rel(folder)}/'
               f'{layout.gate_record.replace("{clone}", cname)}): nothing to record; {after}')  # fmt: skip
    with open(os.path.join(folder, gate), encoding='utf-8') as handle:
        sha = (handle.readline().split() or [''])[0]
    if not re.fullmatch(r'[0-9a-f]{40}', sha):
        die(1, f'{layout.rel(folder)}/{gate} records no sha; {after}')
    if not (common.is_ancestor(src, sha, f'refs/heads/{base}')
            or common.is_ancestor(src, sha, f'refs/remotes/{layout.remote}/{base}')):  # fmt: skip
        die(1, f'{base} of {layout.rel(src)} does not hold {sha} yet: run phase 2 first; {after}')
    projects = common.physical(layout.projects) if layout.projects else None
    repo = os.path.relpath(src, projects) if projects and common.inside(src, projects) else layout.rel(src)
    if spec:
        spec = spec.removeprefix('request:').removesuffix('.md')
    else:
        rel = recorded_request(layout, folder)
        if not rel:
            die(2, f'{layout.rel(folder)} records no request: give --request <name> (a request of to-do that never '
                   f'went through doing)')  # fmt: skip
        spec = os.path.basename(rel)[:-3]
    if not NAME_RE.match(spec):
        die(2, f'--request names one request of the index of {lab}: {spec}')
    require_index(layout)
    status, _ = request_entry(layout, spec, after)
    if status not in ('to-do', 'doing', 'dev'):
        die(1, f'refused: request:{spec} is {status}: merged records a request in to-do, doing or dev; {after}')
    source = f'requests/{status}/{spec}.md'
    if not os.path.isfile(os.path.join(layout.data_root, source)):
        die(1, f'{lab}{source} not found: {layout.command} index check; {after}')
    own = []
    known = common.git(layout.data_repo, 'cat-file', '-e', f'HEAD:{dpath(layout, source)}', check=False)
    if status == 'to-do' and known.returncode != 0:
        scan = pending_request(layout, spec, after)
        if scan != '-':
            commit_pending(layout, own, spec, scan, f'written by /merge for {layout.rel(clone)}', after)
    require_clean(layout, 'requests/index.json')
    if not tracked(layout, source):
        die(1, f'{lab}{source} is not committed in {lab}: commit it by path first; {after}')
    edited = not clean_file(layout, source)
    if edited:
        code, why = scan_files(layout, [source])
        if code == 1:
            die(1, f'{lab}{source} holds a secret (the scan above): take it out of the file, then run merged again; '
                   f'{after}')  # fmt: skip
        if code != 0:
            die(1, f'the secret scan of {lab}{source} did not run ({why}): its Execution block is committed only after '
                   f'the scan passes. Start Docker and run merged again; {after}')  # fmt: skip
    shown = index(layout, 'show', f'request:{spec}', '--json')
    try:
        item = json.loads(shown.stdout)['item']
    except (ValueError, KeyError, TypeError):
        die(1, f'the repos of request:{spec} could not be read; {after}')
    repos = [r for r in item.get('repos') or [] if isinstance(r, dict) and r.get('name') != repo]
    repos = json.dumps(sorted(repos + [{'name': repo, 'sha': sha}], key=lambda r: r['name']), separators=(',', ':'))
    paths = ['requests/index.json', f'requests/to-do/{spec}.md', f'requests/doing/{spec}.md', f'requests/dev/{spec}.md']
    title = f'chore(requests): merged {spec} into {base}'
    body = f'- {repo} at {sha[:12]}, the commit phase 1 judged'
    if edited:
        body += '\n- the Execution block of the merge'

    def operation(move):
        """index move <name> dev (unless in dev), then index set <name> repos=."""
        move.items = [f'request:{spec}']
        if status != 'dev':
            done = index(layout, 'move', f'request:{spec}', 'dev')
            if done.returncode != 0:
                said = (done.stdout + done.stderr).strip().removeprefix('refused: ')
                raise IndexRefused(f'index move {spec} dev refused: {said}', done.returncode)
        done = index(layout, 'set', f'request:{spec}', f'repos={repos}')
        if done.returncode != 0:
            said = (done.stdout + done.stderr).strip().removeprefix('refused: ')
            raise IndexRefused(f'index set {spec} repos= refused: {said}', done.returncode)
        move.shape = [f'request:{spec}', '--to', 'dev', '--set', 'repos', '--edited']
        move.nothing = not porcelain(layout, *paths, untracked=True)

    try:
        made = transition_commit(layout, own, title, body, operation, edited=[dpath(layout, source)])
    except common.Refused as error:
        tell(str(error))
        tell(f'nothing committed or pushed: the move written on disk was put back, {lab} is as it was')
        die(1, f'the commit of request:{spec} into dev was refused (above)')
    if made is None:
        say(f'already: request:{spec} is in dev with {repo} at {sha[:12]}: nothing to commit')
        push_data(layout, own)
        return 0
    push_data(layout, own)
    say(f'request: {lab}requests/dev/{spec}.md (dev; {repo} at {sha[:12]})')
    return 0


def merged_in_work(layout, target, spec):
    """merged when the data root is inside the work repository: the request of the work (the one it records, else
    --request) moves to dev in the work branch itself, before phase 1, with its Execution block and repos (the
    repository at the work branch's HEAD), in one commit checked by index.py shape before it is made (requests.
    merged_in_branch), pushed by the clone's hooks; the index.py of that checkout runs it. With no <work>: the root on
    its data branch, for a session with no clone (--request needed); the commit stays there for the merge's push."""
    after = 'nothing was changed'
    if target:
        path = clone_path(layout, target)
        folder = os.path.dirname(path)
        where = layout.rel(folder)
        rec = read_record(path)
        if rec is None or not rec.get('base'):
            die(1, f'not a clone made by open: {layout.rel(path)}')
        branch, base = rec['branch'], rec['base']
        code, kind, _ = flow_out(layout, 'type', branch)
        if code == 0 and kind in FIX_KINDS:
            die(1, f'refused: {branch} is a fix of {base} or its way down: /bugfix records its request, never merged; '
                   f'{after}')  # fmt: skip
    else:
        path, folder, where = layout.data_repo, None, 'the root'
        base = data_branch(layout)
        current = common.out(path, 'symbolic-ref', '-q', '--short', 'HEAD', check=False)
        if current != base:
            die(1, f'refused: merged with no <work> runs at the root on {base} only (a session with no clone); '
                   f'{after}')  # fmt: skip
    if spec:
        name, _ = request_name(layout, spec)
    else:
        if folder is None:
            die(2, 'merged with no <work> needs --request <name>')
        rel = recorded_request(layout, folder)
        if not rel:
            die(2, f'{where} records no request: give --request <name> (a request of to-do that never went through '
                   f'doing)')  # fmt: skip
        name = os.path.basename(rel)[:-3]
    index_py = os.path.join(path, layout.rel(layout.scripts['index']))
    if not os.path.isfile(index_py):
        die(1, f'{layout.rel(layout.scripts["index"])} not found in {where}; {after}')
    repo = layout.single_name or os.path.basename(layout.root)
    try:
        result = requests.merged_in_branch(path, data_rel(layout), index_py, name, repo, base,
                                           index_args=layout.index_args, agent_marker=agent())  # fmt: skip
    except common.Refused as error:
        die(1, str(error))
    if result['already']:
        say(f'already: request:{name} is in dev with {repo} at {result["sha"][:12]}: nothing to commit')
        return 0
    for line in result['output'].splitlines():
        say(line)
    say(f'committed: {common.out(path, "rev-parse", "--short", result["commit"])} chore(requests): merged {name} '
        f'into {base}')  # fmt: skip
    say(f'request: {result["to"]} (dev; {repo} at {result["sha"][:12]})')
    return 0


# index, drop, archive


def works_json(layout):
    """The open works as index status --works takes them (with the session names of session-rename.py works)."""
    works = []
    for folder in work_folders(layout):
        rel = recorded_request(layout, folder)
        if rel:
            works.append({'work': os.path.basename(folder), 'request': rel,
                          'clones': [os.path.basename(c) for c in clones_of(folder)]})  # fmt: skip
    text = json.dumps(works)
    done = subprocess.run(
        [sys.executable, '-I', '-B', layout.scripts['session_rename'], 'works', text],
        capture_output=True, text=True, check=False,
    )  # fmt: skip
    return done.stdout.strip() if done.returncode == 0 and done.stdout.strip() else text


def settings_language(layout):
    """The Claude Code setting "language" of the workspace's settings file, '' when it has none."""
    try:
        with open(layout.settings, encoding='utf-8') as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return ''
    value = data.get('language') if isinstance(data, dict) else None
    return value.strip() if isinstance(value, str) else ''


def step_record(layout, args):
    """index set <name> --step <id> <field>=<value>...: committed at once from HEAD (index_head_set) and pushed."""
    name = step = ''
    i = 1
    while i < len(args):
        word = args[i]
        if word == '--step':
            step = args[i + 1] if i + 1 < len(args) else ''
            i += 1
        elif word.startswith('--step='):
            step = word[len('--step=') :]
        elif not word.startswith('-') and '=' not in word and not name:
            name = word.removeprefix('request:')
        i += 1
    if not NAME_RE.match(name) or not NAME_RE.match(step):
        die(2, 'usage: index set <name> --step <id> <field>=<value>... (status=, effort=)')
    if common.rev(layout.data_repo, 'HEAD') is None or layout.data_in_work:
        # Inside the work repository the step record is written where the command runs and goes in with the work.
        return index_exec(layout, args)
    require_index(layout)
    title = f'chore(requests): step {step} of {name}'
    message = title + '\n' + ''.join(f'\n- {word}' for word in args[1:] if '=' in word and not word.startswith('-'))
    message += f'\n\n{transition.MARKER}' if agent() else ''
    code, out = driver(layout, 'index_head_set', layout.data_repo, layout.scripts['index'], layout.data_root, message,
                       f'request:{name} --step {step}', '--', *args)  # fmt: skip
    commit = ''
    for line in out.splitlines():
        if line.startswith('commit: '):
            commit = line[len('commit: ') :]
        elif line:
            say(line)
    if code == 3:
        return 0
    if code == 2:
        return 2
    if code != 0:
        die(1, f'the step record of request:{name} was not committed (above): nothing changed in {layout.label()}')
    say(f'committed in {layout.label()}: {common.out(layout.data_repo, "rev-parse", "--short", commit)} {title}')
    push_data(layout, [commit])
    return 0


def index_exec(layout, args):
    """Runs index.py on the data root with the profile's global options and the arguments as they are; its exit
    code."""
    sys.stdout.flush()
    return subprocess.run(
        [sys.executable, '-I', '-B', layout.scripts['index'], '--root', layout.data_root, *layout.index_args, *args],
        check=False,
    ).returncode


def cmd_index(layout, args):
    """index <command> [args]."""
    if args and args[0] == 'status':
        extra = list(args[1:])
        if not any(word == '--language' or word.startswith('--language=') for word in extra):
            language = settings_language(layout)
            extra = (['--language', language] if language else []) + extra
        sys.stdout.flush()
        return subprocess.run(
            [sys.executable, '-I', '-B', layout.scripts['index'], '--root', layout.data_root, *layout.index_args,
             '--run-command', layout.run_command, '--plan-command', layout.plan_command, '--works-source',
             layout.works_source, *(['--close-command', layout.close_command] if layout.close_command else []),
             'status', '--works', works_json(layout), *extra],
            check=False,
        ).returncode  # fmt: skip
    if args and args[0] == 'set' and any(word == '--step' or word.startswith('--step=') for word in args):
        return step_record(layout, args)
    return index_exec(layout, args)


def archive_readme(layout):
    """Writes <data root>/archive/README.md when missing; returns its path relative to the data root, or None."""
    path = os.path.join(layout.data_root, 'archive', 'README.md')
    if os.path.exists(path):
        return None
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write(ARCHIVE_README)
    return 'archive/README.md'


def refused_code(error):
    """The exit code of a refused transition: index.py's own when an operation's index command refused, else 1."""
    cause = error.__cause__
    return cause.code if isinstance(cause, IndexRefused) else 1


def cmd_drop(layout, args):
    """drop <name> [--reason <text>] [--by <name>]."""
    usage = 'usage: drop <name> [--reason <text>] [--by <name>]'
    spec, reason, by = None, None, None
    i = 0
    while i < len(args):
        word = args[i]
        if word in ('--reason', '--by'):
            if i + 1 >= len(args):
                die(2, f'{word} needs a {"text" if word == "--reason" else "name"}')
            if word == '--reason':
                reason = args[i + 1]
            else:
                by = args[i + 1]
            i += 1
        elif word.startswith('-') or spec is not None:
            die(2, usage)
        else:
            spec = word
        i += 1
    if not spec:
        die(2, usage)
    if layout.data_in_work:
        return drop_in_work(layout, spec, reason, by)
    require_clean(layout, 'requests/index.json', 'plans/index.json', 'archive/index.json')
    done = index(layout, 'show', spec, '--json')
    if done.returncode not in (0, 1):
        die(2, (done.stdout + done.stderr).strip().removeprefix('error: '))
    try:
        item = json.loads(done.stdout)['item']
        kind, name, status, path = item['kind'], item['name'], item['status'], item['path']
    except (ValueError, KeyError, TypeError):
        die(1, f'the index could not be read: {layout.command} index check')
    if kind == 'request':
        works = link.recording(layout.works, f'{layout.doing_prefix()}/{name}.md')
        if works:
            die(1, f'refused: request:{name} is in progress in {layout.rel(layout.works)}/{" ".join(works)} (its clone '
                   f'is open): a drop never deletes the work of another session; close it first ({layout.command} '
                   f'close {works[0]} --discard), then drop; nothing was changed')  # fmt: skip
    if kind == 'request' and status == 'doing':
        die(1, f'refused: request:{name} is in doing: only a request in to-do drops ({layout.run_command} {name} '
               f'resumes it or starts it over); nothing was changed')  # fmt: skip
    if kind == 'request' and status in ('dev', 'qa', 'main'):
        die(1, f'refused: request:{name} is in {status}: its code already entered {status}; nothing was changed')
    if kind == 'plan' and status == 'promoted':
        die(1, f'refused: plan:{name} is promoted (its request carries it): it goes to the archive by /archive; '
               f'nothing was changed')  # fmt: skip
    scope = 'requests' if kind == 'request' else 'plans'
    source = path.removeprefix(layout.label())
    if status != 'dropped':
        require_clean(layout, source)
    own = []
    lab = layout.label()

    def drop(move):
        """index drop <kind>:<name>."""
        move.items = [f'{kind}:{name}']
        found = index(layout, 'drop', f'{kind}:{name}')
        if found.stdout.strip():
            say(found.stdout.strip())
        if found.returncode != 0:
            raise IndexRefused(found.stderr.strip(), found.returncode)
        move.shape = [f'{kind}:{name}', '--to', 'dropped']
        move.nothing = found.stdout.startswith('already:')

    def details(move):
        """index set <kind>:<name> reason= by=, and the archive's README when missing."""
        move.items = [f'{kind}:{name}']
        fields = ([f'reason={json.dumps(reason)}'] if reason is not None else []) + (
            [f'by={by}'] if by is not None else []
        )
        if fields:
            found = index(layout, 'set', f'{kind}:{name}', *fields)
            if found.stdout.strip():
                say(found.stdout.strip())
            if found.returncode != 0:
                raise IndexRefused(found.stderr.strip(), found.returncode)
        readme = archive_readme(layout)
        lines = ([f'- reason: {reason}'] if reason is not None else []) + (
            [f'- by: {by}, the references to it moved there'] if by is not None else []
        ) + (['- the README of the archive'] if readme else [])  # fmt: skip
        move.body = '\n'.join(lines)
        move.shape = [f'{kind}:{name}', '--to', 'dropped', '--set', 'reason,by'] + (['--readme'] if readme else [])
        move.nothing = not porcelain(layout, 'archive', 'requests/index.json', 'plans/index.json', untracked=True)

    try:
        transition_commit(layout, own, f'chore({scope}): drop {name}', f'- {lab}{source} -> {lab}archive/dropped/'
                          f'{name}.md', drop)  # fmt: skip
        transition_commit(layout, own, f'chore({scope}): record the drop of {name}', '', details)
    except common.Refused as error:
        tell(str(error))
        return refused_code(error)
    push_data(layout, own)
    return 0


def drop_in_work(layout, spec, reason, by):
    """drop when the data root is inside the work repository: the transition commit holds the move alone, on what the
    remote holds (its checks read there: a request in to-do or a plan in planning), pushed at once; the reason and the
    substitute go in a work branch after it (index.py set <name> reason=<text> by=<name>), so --reason and --by are a
    usage error."""
    if reason is not None or by is not None:
        die(2, 'the reason and the substitute of a drop go in a work branch after it (index.py set <name> '
               'reason=<text> by=<name>), never in its transition commit: drop <name> alone')  # fmt: skip
    if not spec.startswith(('request:', 'plan:')):
        spec = spec.removesuffix('.md')
    if not NAME_RE.match(spec.split(':', 1)[-1]):
        die(2, f'<name> is a request or plan of the index of {layout.label()} (<name>, request:<name> or plan:<name>): '
               f'{spec}')  # fmt: skip
    require_index(layout)
    index_py, where = layout.scripts['index'], remote_where(layout)

    def checks(copy):
        """<spec> a request in to-do or a plan in planning, in the remote's index."""
        return requests.drop_problems(index_py, copy, spec, where=where, close_hint=f'{layout.command} close',
                                      archive_command=f'{layout.command} archive',
                                      index_args=layout.index_args)  # fmt: skip

    def operation(move):
        """index drop <kind>:<name>."""
        code, item, said = requests.show(index_py, layout.data_root, spec, layout.index_args)
        if code != 0:
            raise common.Refused(said)
        kind, name = item['kind'], item['name']
        move.items = [f'{kind}:{name}']
        done = index(layout, 'drop', f'{kind}:{name}')
        if done.stdout.strip():
            say(done.stdout.strip())
        if done.returncode != 0:
            raise IndexRefused(done.stderr.strip(), done.returncode)
        move.shape = [f'{kind}:{name}', '--to', 'dropped']
        move.title = f'chore({kind}s): drop {name}'
        move.body = (f'- {kind}:{name} -> {layout.data_rel}/archive/dropped/{name}.md; its reason and substitute, if '
                     f'any, go in a work branch')  # fmt: skip

    remote_transition(layout, f'chore(requests): drop {spec.split(":", 1)[-1]}', '', checks, operation)
    return 0


def cmd_archive(layout, args):
    """archive [--plans|--requests] [--days <n>]."""
    require_clean(layout, 'requests/index.json', 'plans/index.json', 'archive/index.json', 'requests/main',
                  'plans/promoted', 'archive')  # fmt: skip
    own = []

    def operation(move):
        """index archive <args>; the items and the title from what it archived."""
        done = index(layout, 'archive', *args)
        if done.returncode != 0:
            raise IndexRefused((done.stdout + done.stderr).strip(), done.returncode)
        out = done.stdout.strip()
        if out == 'nothing to archive':
            say('nothing to archive: nothing committed')
            move.nothing = True
            return
        say(out)
        counts, body = {'request': 0, 'plan': 0}, []
        for line in out.splitlines():
            parts = line.split()
            if len(parts) >= 3 and parts[0] == 'archived:':
                kind = parts[1].split(':')[0]
                counts[kind] = counts.get(kind, 0) + 1
                move.items.append(parts[1])
                body.append(f'- {parts[1]} -> {parts[2]}')
        readme = archive_readme(layout)
        if readme:
            body.append('- the README of the archive')
        move.title = f'chore(archive): archive {counts["request"]} requests and {counts["plan"]} plans'
        move.body = '\n'.join(body)
        move.shape = [*move.items, '--to', 'archived'] + (['--readme'] if readme else [])

    try:
        transition_commit(layout, own, 'chore(archive): archive', '', operation)
    except common.Refused as error:
        tell(str(error))
        return refused_code(error)
    push_data(layout, own)
    return 0


# hook, the scanner, the Stop check


def cmd_hook(layout, args):
    """hook <name> <path> [git arguments]: what a clone's hooks exec."""
    if len(args) < 2 or args[0] not in hooks.HOOKS:
        die(2, f'usage: hook <{"|".join(hooks.HOOKS)}> <path> [git arguments]')
    name, path, rest = args[0], args[1], args[2:]
    if os.path.isdir(layout.hooks_cwd):
        os.chdir(layout.hooks_cwd)
    git_flow = layout.scripts['git_flow']
    try:
        if name == 'pre-commit':
            hooks.pre_commit(path, git_flow, locks(layout))
        elif name == 'pre-push':
            remote = rest[0] if rest else layout.remote
            hooks.pre_push(path, remote, sys.stdin.read().splitlines(), git_flow, locks(layout), origin=layout.remote)
        else:
            said = hooks.post(path, layout.remote, git_flow, rest[0] if name == 'post-rewrite' and rest else None)
            if said:
                (say if said.startswith('pushed ') else tell)(f'{layout.name}: {said}')
    except common.Refused as error:
        tell(f'{layout.name}: refused: {str(error).removeprefix("refused: ")}')
        return 1
    return 0


def cmd_scan(layout, args):
    """_scan-secrets <path> <range>: the secret scan of what leaves (gitleaks as the product runs it; AIWP_SECRETS_CMD
    in tests). Exit 0 none, 1 a secret, 2 the scan did not run."""
    if len(args) != 2:
        die(2, 'usage: _scan-secrets <path> <range>')
    path, revs = args
    replaced = os.environ.get('AIWP_SECRETS_CMD')
    if replaced:
        return subprocess.run([replaced, path, revs], stdin=subprocess.DEVNULL, check=False).returncode
    docker = shutil.which('docker')
    if not docker:
        tell(f'{layout.name}: docker not found: the secret scan cannot run')
        return 2
    real = common.physical(path)
    if real is None or not common.inside(real, layout.root):
        tell(f'{layout.name}: {path} is outside the workspace: the secret scan cannot see it')
        return 2
    config = '/work/' + layout.rel(layout.scripts['gitleaks_config'])
    command = [docker, 'compose', '--progress', 'quiet', '-f', layout.scripts['compose'], 'run', '--rm', '-T',
               'gitleaks', 'git', f'/work/{layout.rel(real)}', f'--log-opts={revs}', '--no-banner', '--redact', '-v',
               '--config', config]  # fmt: skip
    try:
        done = subprocess.run(command, env=dict(os.environ, WORKSPACE_DIR=layout.root), stdin=subprocess.DEVNULL,
                              timeout=300, check=False)  # fmt: skip
    except subprocess.TimeoutExpired:
        return 2
    return done.returncode


def cmd_stop_check(layout):
    """_stop-check: the Claude Code Stop hook (its JSON on stdin)."""
    try:
        data = json.loads(sys.stdin.read() or '{}')
    except ValueError:
        data = {}
    data = data if isinstance(data, dict) else {}
    if data.get('stop_hook_active'):
        return 0
    sid = str(data.get('session_id') or '')
    session = sid if SESSION_RE.match(sid) else None
    own, orphan = [], []
    for clone in branch_paths(layout):
        rec = read_record(clone)
        if rec is None or not life.off_remote(clone, layout.remote):
            continue
        shown = os.path.relpath(clone, layout.works)
        if not rec.get('session'):
            orphan.append(shown)
        elif session and rec['session'] == session:
            own.append(shown)
    works = layout.rel(layout.works)
    if own:
        say(json.dumps({'decision': 'block', 'reason': (
            f'Commits not on the remote in {works}: {" ".join(own)}. Run {layout.command} push <work>/<clone> for '
            f'each; if the push cannot run, tell the human why and stop.')}))  # fmt: skip
    elif orphan:
        say(json.dumps({'systemMessage': (
            f'warning: commits not on the remote in {works} with no owning session: {" ".join(orphan)}. The session '
            f'that works there pushes them ({layout.command} push <work>/<clone>); opening the clone again makes a '
            f'session its owner.')}))  # fmt: skip
    return 0


COMMANDS = {
    'start': cmd_start,
    'open': cmd_open,
    'run': cmd_run,
    'status': cmd_status,
    'push': cmd_push,
    'close': cmd_close,
    'merged': cmd_merged,
    'index': cmd_index,
    'drop': cmd_drop,
    'archive': cmd_archive,
    'hook': cmd_hook,
    '_scan-secrets': cmd_scan,
}
OUT = ('up', 'down', 'deploy', 'rollback', 'playground', 'custom-main', 'gate', 'apply', 'developer', 'checkpoint',
       'bring', 'bring-branch', 'promote', 'bugfix', 'qa')  # fmt: skip


def main(argv=None):
    """Parses --root, --profile and the command, and runs it; returns the exit code."""
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ('--help', '-h', 'help'):
        (print if argv else tell)(USAGE.rstrip())
        return 0 if argv else 2
    root = profile = None
    while argv and argv[0] in ('--root', '--profile'):
        if len(argv) < 2:
            tell(f'error: {argv[0]} needs a value')
            return 2
        if argv[0] == '--root':
            root = argv[1]
        else:
            profile = argv[1]
        argv = argv[2:]
    if argv and argv[0] in ('--help', '-h', 'help'):
        print(USAGE.rstrip())
        return 0
    if root is None or profile is None:
        tell('error: --root <folder> and --profile <file> are required, before the command')
        return 2
    if not argv:
        tell(USAGE.rstrip())
        return 2
    command, args = argv[0], argv[1:]
    try:
        layout = Layout(root, profile)
        if command == '_stop-check':
            return cmd_stop_check(layout)
        if command in OUT:
            tell(f'error: {command} is not a command of work-branch.py: bash scripts/aiwp-cmds.sh {command}')
            return 2
        if command not in COMMANDS:
            tell(f'error: unknown command: {command}')
            tell(USAGE.rstrip())
            return 2
        return COMMANDS[command](layout, args)
    except Stop as stop:
        return stop.code
    except common.Usage as error:
        tell(f'error: {error}')
        return 2
    except common.Refused as error:
        tell(f'refused: {str(error).removeprefix("refused: ")}')
        return 1


if __name__ == '__main__':
    sys.exit(main())
```

## Apêndice D: as bibliotecas e os testes originais

As 12 bibliotecas de `workspace/scripts/workbranch/` e os testes de `workspace/scripts/tests/workbranch/`, na versão original da branch, em `3cf8a8b`. Foram copiadas para `components/scripts/workbranch/` e mudaram lá (as referências ao workspace saíram antes do primeiro commit daquele repositório), então esta é a única cópia da versão original.

### `workspace/scripts/tests/workbranch/helpers.py` (83 linhas)

```python
"""Fixtures of the work branch tests: the package imported from the copy test-workbranch.sh made outside the
workspace, and throwaway repositories with a bare origin. Invented data only (billing-api)."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

# The product's scripts the libraries are given as paths (never found by the libraries themselves).
SCRIPTS = os.environ.get('WORKBRANCH_SCRIPTS') or os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
LIB = os.environ.get('WORKBRANCH_LIB') or SCRIPTS
GIT_FLOW = os.path.join(SCRIPTS, 'git-flow.py')
GUARD_BASH = os.path.join(SCRIPTS, 'guard-bash.py')
RUN_RECORD = os.path.join(SCRIPTS, 'run-record.py')
INDEX_PY = os.path.join(SCRIPTS, 'index.py')
INDEX_DRIVER_LIB = os.path.join(SCRIPTS, 'lib', 'index-driver.sh')
if LIB not in sys.path:
    sys.path.insert(0, LIB)

ENV = {
    'GIT_AUTHOR_NAME': 'Test',
    'GIT_AUTHOR_EMAIL': 'test@example.com',
    'GIT_COMMITTER_NAME': 'Test',
    'GIT_COMMITTER_EMAIL': 'test@example.com',
    'GIT_CONFIG_GLOBAL': os.devnull,
    'GIT_CONFIG_NOSYSTEM': '1',
    'GIT_TERMINAL_PROMPT': '0',
}
os.environ.update(ENV)
for name in ('CLAUDECODE', 'CLAUDE_CODE_SESSION_ID', 'CLAUDE_PROJECT_DIR'):
    os.environ.pop(name, None)


def git(path, *args, check=True):
    """Runs git -C <path> <args> and returns its stdout, stripped; a failure raises with git's message."""
    done = subprocess.run(['git', '-C', path, *args], capture_output=True, text=True, check=False)
    if check and done.returncode != 0:
        raise AssertionError(f'git {" ".join(args)}: {done.stderr.strip()}')
    return done.stdout.strip()


class RepoCase(unittest.TestCase):
    """A test with a temporary folder: self.base, removed after the test. repo() builds a source repository and its
    bare origin with developer, qa and main."""

    def setUp(self):
        """Creates the temporary folder of the test."""
        self.base = os.path.realpath(tempfile.mkdtemp(prefix='workbranch-'))
        self.addCleanup(shutil.rmtree, self.base, True)

    def repo(self, name='billing-api', permanents=('developer', 'qa', 'main')):
        """A source repository <base>/<name> on developer with one commit, and its bare origin <base>/<name>.git
        holding the permanent branches given; returns (source, origin)."""
        origin = os.path.join(self.base, f'{name}.git')
        source = os.path.join(self.base, name)
        git(self.base, 'init', '-q', '--bare', '-b', 'main', origin)
        git(self.base, 'init', '-q', '-b', 'main', source)
        with open(os.path.join(source, 'README.md'), 'w', encoding='utf-8') as handle:
            handle.write('# billing-api\n')
        git(source, 'add', 'README.md')
        git(source, 'commit', '-q', '-m', 'chore: first commit')
        git(source, 'remote', 'add', 'origin', origin)
        for branch in permanents:
            if branch != 'main':
                git(source, 'branch', '-f', branch, 'main')
            git(source, 'push', '-q', 'origin', f'{branch}:refs/heads/{branch}')
        git(source, 'switch', '-q', 'developer')
        git(source, 'fetch', '-q', 'origin')
        return source, origin

    def commit(self, path, name, text, message=None):
        """Writes a file in path, commits it and returns the new sha."""
        full = os.path.join(path, name)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, 'w', encoding='utf-8') as handle:
            handle.write(text)
        git(path, 'add', '--', name)
        git(path, 'commit', '-q', '-m', message or f'feat: {name}')
        return git(path, 'rev-parse', 'HEAD')
```

### `workspace/scripts/tests/workbranch/test-workbranch.sh` (31 linhas)

```bash
#!/usr/bin/env bash
# Scenarios of the work branch libraries (scripts/workbranch/): the unit tests of each module, tests/workbranch/
# test_*.py, on throwaway repositories with a bare origin (helpers.py). The package is copied to a folder outside the
# workspace first and imported from there, so a library that finds a place from its own folder fails here.
# Run: bash scripts/tests/workbranch/test-workbranch.sh [--only <test name or module>]
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPTS="$(cd "$HERE/../.." && pwd)"
only=""
case "${1:-}" in
  "") ;;
  --only) [ $# -eq 2 ] || { echo "usage: test-workbranch.sh [--only <name>]" >&2; exit 2; }; only="$2" ;;
  --help | -h) sed -n '2,5p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
  *) echo "usage: test-workbranch.sh [--only <name>]" >&2; exit 2 ;;
esac

COPY="$(mktemp -d "${TMPDIR:-/tmp}/workbranch-lib.XXXXXX")"
trap 'rm -rf "$COPY"' EXIT
cp -R "$SCRIPTS/workbranch" "$COPY/workbranch"
# The product's scripts (the git flow, the command-line parser of the guard, the execution record, the index) are
# given to the libraries as paths like any other input: helpers.py reads them from WORKBRANCH_SCRIPTS.
export WORKBRANCH_LIB="$COPY"
export WORKBRANCH_SCRIPTS="$SCRIPTS"
export LC_ALL=C

cd "$HERE"
if [ -n "$only" ]; then
  exec python3 -I -B -m unittest discover -s "$HERE" -p 'test_*.py' -k "$only"
fi
exec python3 -I -B -m unittest discover -s "$HERE" -p 'test_*.py'
```

### `workspace/scripts/tests/workbranch/test_hooks.py` (177 linhas)

```python
"""Tests of workbranch.hooks: install, then real git commits and pushes in a work branch path firing the hooks, whose
command is the test entry calling the handlers with the locks given. Invented data only (billing-api)."""

import os
import subprocess

import helpers
from helpers import git
from test_life import BRANCH, WorkCase
from workbranch import common, hooks, record


def run(path, *args):
    """Runs git -C path args; returns (exit code, stdout and stderr)."""
    done = subprocess.run(['git', '-C', path, *args], capture_output=True, text=True, check=False)
    return done.returncode, done.stdout + done.stderr


class HooksTest(WorkCase):
    """The hooks of a path opened with the locks (a session) or without them (a terminal)."""

    def logged(self):
        """The lines the post hooks logged."""
        if not os.path.exists(self.log):
            return []
        with open(self.log, encoding='utf-8') as handle:
            return handle.read().splitlines()

    def quiet_commit(self, path, name, text, amend=False):
        """A commit made with git's plumbing, so no hook runs (amend: in place of HEAD); returns its sha."""
        with open(os.path.join(path, name), 'w', encoding='utf-8') as handle:
            handle.write(text)
        git(path, 'add', '--', name)
        parent = git(path, 'rev-parse', 'HEAD~1' if amend else 'HEAD')
        sha = git(path, 'commit-tree', git(path, 'write-tree'), '-p', parent, '-m', f'feat: {name}')
        git(path, 'update-ref', 'HEAD', sha)
        return sha

    def test_install_writes_the_hooks_and_the_hooks_path(self):
        """Five executable hooks exec'ing the command, quoted; core.hooksPath in the path's own config."""
        self.source, self.origin = self.repo()
        path = os.path.join(self.base, 'plain')
        git(self.base, 'clone', '-q', self.origin, path)
        folder = hooks.install(path, ['/opt/a folder/entry', 'x'])
        self.assertEqual(git(path, 'config', '--local', 'core.hooksPath'), folder)
        for name in hooks.HOOKS:
            with open(os.path.join(folder, name), encoding='utf-8') as handle:
                text = handle.read()
            self.assertIn(f'exec \'/opt/a folder/entry\' x {name} "$(git rev-parse --show-toplevel)" "$@"', text)
            self.assertTrue(os.access(os.path.join(folder, name), os.X_OK))
        with self.assertRaises(common.Usage):
            hooks.install(path, [])

    def test_a_commit_is_pushed_by_its_hook(self):
        """post-commit pushes; the commit passes the commit lock on its own branch."""
        path, _ = self.open_work()
        sha = self.commit(path, 'invoice.txt', 'total\n')
        self.assertEqual(self.on_remote(), sha)
        self.assertIn(f'post-commit: pushed {BRANCH} {sha[:12]}', self.logged())

    def test_the_commit_lock_in_a_session(self):
        """A detached HEAD and a second branch are refused with the locks; a terminal commits anyway."""
        path, _ = self.open_work()
        git(path, 'switch', '-q', '--detach')
        code, said = run(path, 'commit', '-q', '--allow-empty', '-m', 'chore: detached')
        self.assertEqual(code, 1, said)
        self.assertIn(f'goes only on {BRANCH}', said)
        git(path, 'switch', '-q', BRANCH)
        git(path, 'switch', '-q', '-c', 'feat/other')
        code, said = run(path, 'commit', '-q', '--allow-empty', '-m', 'chore: other')
        self.assertEqual(code, 1, said)
        terminal, _ = self.open_work(name='terminal', branch='feat/terminal-work', locks=False)
        git(terminal, 'switch', '-q', '--detach')
        self.assertEqual(run(terminal, 'commit', '-q', '--allow-empty', '-m', 'chore: detached')[0], 0)

    def test_the_commit_lock_asks_the_flow_on_the_recorded_base(self):
        """A base the flow does not give the branch: refused."""
        path, _ = self.open_work()
        record.write(path, base='qa')
        code, said = run(path, 'commit', '-q', '--allow-empty', '-m', 'chore: on qa')
        self.assertEqual(code, 1, said)
        self.assertIn('based on developer', said)

    def test_an_amend_of_a_pushed_commit_stays_local(self):
        """The commit succeeds; its push is refused as a force; the amend's post-rewrite skips."""
        path, _ = self.open_work()
        sha = self.commit(path, 'invoice.txt', 'total\n')
        code, said = run(path, 'commit', '-q', '--amend', '-m', 'feat: invoice total, amended')
        self.assertEqual(code, 0, said)
        self.assertEqual(self.on_remote(), sha)
        self.assertTrue(any('force push' in line for line in self.logged()) or 'force push' in said, said)
        self.assertNotIn('post-rewrite', ' '.join(self.logged()).replace('post-rewrite: None', ''))

    def test_a_rebase_pushes_once_at_its_end(self):
        """The commits inside the rebase skip; post-rewrite pushes the result."""
        path, _ = self.open_work()
        self.quiet_commit(path, 'a.txt', 'a\n')
        self.quiet_commit(path, 'b.txt', 'b\n')
        env = dict(os.environ, GIT_SEQUENCE_EDITOR='true')
        done = subprocess.run(['git', '-C', path, 'rebase', '-q', '--force-rebase', 'HEAD~2'], capture_output=True,
                              text=True, env=env, check=False)  # fmt: skip
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.on_remote(), git(path, 'rev-parse', 'HEAD'))
        self.assertIn('pushed', [line for line in self.logged() if line.startswith('post-rewrite:')][-1])

    def test_the_push_lock_in_a_session(self):
        """AC-4: another work branch, a permanent branch, a tag: refused with the locks."""
        path, _ = self.open_work()
        self.quiet_commit(path, 'invoice.txt', 'total\n')
        for target in ('refs/heads/feat/other', 'refs/heads/developer', 'refs/tags/v9.0.0'):
            code, said = run(path, 'push', '-q', 'origin', f'HEAD:{target}')
            self.assertEqual(code, 1, said)
            self.assertIn('refused:', said)
        self.assertEqual(self.on_remote('feat/other'), '')

    def test_a_scratch_destination_takes_any_branch_but_never_a_tag(self):
        """A throwaway repository inside the path's own tmp/: main passes in a session; a tag stays refused, and a
        folder outside tmp/ is judged as any remote (the own branch only)."""
        path, _ = self.open_work()
        scratch = os.path.join(path, 'tmp', 'throwaway.git')
        git(self.base, 'init', '-q', '--bare', scratch)
        self.quiet_commit(path, 'invoice.txt', 'total\n')
        code, said = run(path, 'push', '-q', scratch, 'HEAD:refs/heads/main')
        self.assertEqual(code, 0, said)
        self.assertEqual(git(scratch, 'rev-parse', 'main'), git(path, 'rev-parse', 'HEAD'))
        code, said = run(path, 'push', '-q', scratch, 'HEAD:refs/tags/v9.0.0')
        self.assertEqual(code, 1, said)
        self.assertIn('never pushes a tag', said)
        outside = os.path.join(self.base, 'outside.git')
        git(self.base, 'init', '-q', '--bare', outside)
        code, said = run(path, 'push', '-q', outside, 'HEAD:refs/heads/main')
        self.assertEqual(code, 1, said)

    def test_a_terminal_pushes_another_branch_but_never_a_force(self):
        """Without the locks another branch passes; a force is refused by the hook anyway."""
        path, _ = self.open_work(locks=False)
        code, said = run(path, 'push', '-q', 'origin', 'HEAD:refs/heads/feat/other')
        self.assertEqual(code, 0, said)
        sha = self.commit(path, 'invoice.txt', 'total\n')
        self.quiet_commit(path, 'invoice.txt', 'amended\n', amend=True)
        code, said = run(path, 'push', '-q', '--force', 'origin', f'HEAD:refs/heads/{BRANCH}')
        self.assertEqual(code, 1, said)
        self.assertIn('force push', said)
        self.assertEqual(self.on_remote(), sha)

    def test_what_leaves_is_judged_by_the_hook(self):
        """config/.env and a secret are refused by pre-push, with the locks and without."""
        for locks, name in ((True, 'session'), (False, 'terminal')):
            path, _ = self.open_work(locks=locks, name=name, branch=f'feat/{name}-work')
            self.quiet_commit(path, '.env', 'KEY=example\n')
            code, said = run(path, 'push', '-q', 'origin', f'HEAD:refs/heads/feat/{name}-work')
            self.assertEqual(code, 1, said)
            self.assertIn('.env', said)
        path, _ = self.open_work(name='secret', branch='feat/secret-work', scan=1)
        self.quiet_commit(path, 'invoice.txt', 'total\n')
        code, said = run(path, 'push', '-q', 'origin', 'HEAD:refs/heads/feat/secret-work')
        self.assertEqual(code, 1, said)
        self.assertIn('a secret', said)

    def test_the_own_branch_deletion_passes(self):
        """A deletion of the own branch sends nothing and is no force: allowed with the locks."""
        path, _ = self.open_work()
        code, said = run(path, 'push', '-q', 'origin', f':refs/heads/{BRANCH}')
        self.assertEqual(code, 0, said)
        self.assertEqual(self.on_remote(), '')

    def test_pre_push_handler_reads_every_line_first(self):
        """One bad line among good ones refuses the whole push, before any scan."""
        path, _ = self.open_work()
        head = git(path, 'rev-parse', 'HEAD')
        lines = [f'refs/heads/{BRANCH} {head} refs/heads/{BRANCH} {"0" * 40}',
                 f'refs/heads/{BRANCH} {head} refs/heads/main {"0" * 40}']  # fmt: skip
        with self.assertRaises(common.Refused):
            hooks.pre_push(path, 'origin', lines, helpers.GIT_FLOW, True)
        hooks.pre_push(path, 'origin', lines, helpers.GIT_FLOW, False)
        with self.assertRaises(common.Refused):
            hooks.pre_push(path, 'origin', ['not a ref line'], helpers.GIT_FLOW, False)
```

### `workspace/scripts/tests/workbranch/test_leave.py` (85 linhas)

```python
"""Tests of workbranch.leave: what may not leave in a push, read against what the remote has (git ls-remote), on a
plain clone of a throwaway repository. Invented data only (billing-api)."""

import os

from helpers import git
from test_life import WorkCase
from workbranch import common, leave


class LeaveTest(WorkCase):
    """check: the env files, the secret scan, what the remote has already, the refusals."""

    def setUp(self):
        """A plain clone of a fresh source's origin, on feat/invoice-total, with no hook."""
        super().setUp()
        self.source, self.origin = self.repo()
        self.path = os.path.join(self.base, 'work')
        git(self.base, 'clone', '-q', self.origin, self.path)
        git(self.path, 'switch', '-q', '-c', 'feat/invoice-total')

    def check(self, sha=None, checks=leave.CHECKS, scan=0):
        """leave.check of sha (HEAD) to origin with the fake scanner exiting scan."""
        return leave.check(self.path, 'origin', sha or git(self.path, 'rev-parse', 'HEAD'), checks, self.scanner(scan))

    def test_nothing_new_leaves_with_no_scan(self):
        """A sha the remote holds: no problem, the scanner never runs."""
        self.assertEqual(self.check(scan=1), [])
        self.assertEqual(self.scans(), [])

    def test_a_clean_commit_is_scanned_on_its_range(self):
        """The scanner gets the path and "<sha> --not <the remote's shas>"."""
        sha = self.commit(self.path, 'invoice.txt', 'total\n')
        self.assertEqual(self.check(), [])
        self.assertEqual(len(self.scans()), 1)
        self.assertTrue(self.scans()[0].startswith(f'scanned {sha} --not '), self.scans())

    def test_the_env_files_are_refused(self):
        """config/.env added, local.settings.json, a rename to .env; a deletion leaves."""
        self.commit(self.path, 'config/.env', 'KEY=example\n')
        problems = self.check(checks=('env-files',))
        self.assertEqual(len(problems), 1)
        self.assertIn('config/.env', problems[0])
        git(self.path, 'reset', '-q', '--hard', 'origin/developer')
        self.commit(self.path, 'app/example.txt', 'KEY=example\n')
        git(self.path, 'mv', 'app/example.txt', 'app/local.settings.json')
        git(self.path, 'commit', '-q', '-m', 'chore: rename')
        self.assertIn('app/local.settings.json', self.check(checks=('env-files',))[0])

    def test_an_env_file_brought_by_a_merge_is_refused(self):
        """A merge commit whose side carries .env: merges count."""
        base = git(self.path, 'rev-parse', 'HEAD')
        side = self.commit(self.path, '.env', 'KEY=example\n')
        git(self.path, 'reset', '-q', '--hard', base)
        self.commit(self.path, 'invoice.txt', 'total\n')
        git(self.path, 'merge', '-q', '--no-ff', '-m', 'merge side', side)
        self.assertIn('.env', self.check(checks=('env-files',))[0])

    def test_the_secret_scan_results(self):
        """Exit 1: a secret; any other exit: the scan did not run; no scanner: did not run."""
        self.commit(self.path, 'invoice.txt', 'total\n')
        self.assertIn('a secret', self.check(scan=1)[0])
        self.assertIn('did not run (exit 3)', self.check(scan=3)[0])
        head = git(self.path, 'rev-parse', 'HEAD')
        self.assertIn('no scanner', leave.check(self.path, 'origin', head, ('secrets',), None)[0])
        self.assertEqual(leave.check(self.path, 'origin', head, ('env-files',), None), [])

    def test_the_remote_is_read_not_the_tracking_refs(self):
        """A tracking ref claiming the commit is on the remote does not hide it."""
        sha = self.commit(self.path, 'invoice.txt', 'total\n')
        git(self.path, 'update-ref', 'refs/remotes/origin/feat/invoice-total', sha)
        self.check()
        self.assertEqual(len(self.scans()), 1)

    def test_an_unreadable_remote_and_an_unknown_check(self):
        """The remote cannot be read: a problem; a check of another name: a usage error."""
        self.commit(self.path, 'invoice.txt', 'total\n')
        git(self.path, 'remote', 'set-url', 'origin', os.path.join(self.base, 'nowhere.git'))
        self.assertIn('cannot be read', self.check()[0])
        with self.assertRaises(common.Usage):
            self.check(checks=('terms',))

    def test_a_deletion_sends_nothing(self):
        """The zero sha of a deletion leaves nothing to check."""
        self.assertEqual(self.check(sha='0' * 40, scan=1), [])
```

### `workspace/scripts/tests/workbranch/test_life.py` (355 linhas)

```python
"""Tests of workbranch.life: open (new and resumed), status, close, remove_folder, the remote deletions and the start
over, on throwaway repositories with a bare origin. Invented data only (billing-api)."""

import os
import sys

import helpers
from helpers import git
from workbranch import common, life, record

BRANCH = 'feat/invoice-total'
ENTRY = '''"""The hook entry of the tests: calls the handlers of workbranch.hooks with the locks given."""
import sys

lib, git_flow, remote, locks, log = sys.argv[1:6]
hook, path, *rest = sys.argv[6:]
sys.path.insert(0, lib)
from workbranch import common, hooks  # noqa: E402

try:
    if hook == 'pre-commit':
        hooks.pre_commit(path, git_flow, locks == '1')
    elif hook == 'pre-push':
        hooks.pre_push(path, rest[0], sys.stdin.read().splitlines(), git_flow, locks == '1')
    else:
        said = hooks.post(path, remote, git_flow, rest[0] if hook == 'post-rewrite' and rest else None)
        with open(log, 'a', encoding='utf-8') as handle:
            handle.write(f'{hook}: {said}\\n')
except common.Refused as error:
    print(f'refused: {error}', file=sys.stderr)
    sys.exit(1)
'''


class WorkCase(helpers.RepoCase):
    """Fixtures of the work branch tests: a fake secret scanner, the hook entry, and a work branch path opened by
    life.open with the locks given. No test of its own."""

    def scanner(self, code):
        """A fake secret scan in the temp folder that prints its range and exits code; returns its argv."""
        script = os.path.join(self.base, f'scan-{code}.sh')
        with open(script, 'w', encoding='utf-8') as handle:
            handle.write(f'#!/usr/bin/env bash\necho "scanned $2" >>"$(dirname "$0")/scans.log"\nexit {code}\n')
        os.chmod(script, 0o755)
        return [script]

    def hook_command(self, locks, remote='origin'):
        """The argv the hooks exec: the test entry, given the copied package, the git flow and the locks."""
        entry = os.path.join(self.base, 'hook-entry.py')
        with open(entry, 'w', encoding='utf-8') as handle:
            handle.write(ENTRY)
        self.log = os.path.join(self.base, 'hooks.log')
        return [sys.executable, '-I', '-B', entry, helpers.LIB, helpers.GIT_FLOW, remote, '1' if locks else '0',
                self.log]  # fmt: skip

    def scans(self):
        """The lines the fake scanner wrote."""
        file = os.path.join(self.base, 'scans.log')
        if not os.path.exists(file):
            return []
        with open(file, encoding='utf-8') as handle:
            return handle.read().splitlines()

    def open_work(self, branch=BRANCH, locks=True, scan=0, name='work', **options):
        """Opens branch in <base>/<name>/billing-api from a fresh source (self.source, self.origin); returns the
        path and the result of life.open."""
        if not hasattr(self, 'source'):
            self.source, self.origin = self.repo()
        path = os.path.join(self.base, name, 'billing-api')
        options.setdefault('scanner', self.scanner(scan))
        result = life.open(self.source, self.origin, branch, path, kind='project', git_flow=helpers.GIT_FLOW,
                           hook_command=self.hook_command(locks), **options)  # fmt: skip
        return path, result

    def on_remote(self, branch=BRANCH):
        """The sha the bare origin holds for the branch, or '' when none."""
        return git(self.origin, 'rev-parse', '-q', '--verify', f'refs/heads/{branch}', check=False)


class OpenTest(WorkCase):
    """open: the clone, its record, its hooks, the first push; the refusals and the cleanup."""

    def test_open_a_new_work_branch(self):
        """A clone of developer's tip on the branch alone, recorded, hooked and pushed."""
        path, result = self.open_work(session='s-1')
        self.assertEqual(result['branch'], BRANCH)
        self.assertEqual(result['base'], 'developer')
        self.assertEqual(result['from'], 'tip')
        self.assertFalse(result['resumed'])
        self.assertTrue(result['pushed'], result['lines'])
        self.assertIn(f'pushed: {BRANCH}', result['lines'])
        self.assertEqual(git(path, 'for-each-ref', '--format=%(refname:short)', 'refs/heads'), BRANCH)
        self.assertEqual(git(path, 'remote', 'get-url', 'origin'), self.origin)
        rec = record.read(path)
        self.assertEqual((rec['base'], rec['session'], rec['kind']), ('developer', 's-1', 'project'))
        self.assertEqual(rec['leave'], ['env-files', 'secrets'])
        self.assertEqual(rec['pushed'], git(path, 'rev-parse', 'HEAD'))
        self.assertEqual(self.on_remote(), rec['pushed'])
        gitdir = git(path, 'rev-parse', '--absolute-git-dir')
        self.assertEqual(git(path, 'config', '--local', 'core.hooksPath'), os.path.join(gitdir, 'hooks'))
        self.assertTrue(os.access(os.path.join(gitdir, 'hooks', 'pre-push'), os.X_OK))
        self.assertEqual(git(path, 'rev-parse', '--abbrev-ref', '@{upstream}'), f'origin/{BRANCH}')

    def test_the_tracking_refs_and_tags_are_the_remote_ones(self):
        """A tag and a branch only the source has do not reach the clone."""
        self.source, self.origin = self.repo()
        git(self.source, 'tag', 'v0.0.1-local')
        git(self.source, 'update-ref', 'refs/remotes/origin/feat/stale', 'HEAD')
        path, _ = self.open_work()
        self.assertEqual(git(path, 'tag', '--list'), '')
        self.assertEqual(git(path, 'rev-parse', '-q', '--verify', 'refs/remotes/origin/feat/stale', check=False), '')

    def test_the_flow_refuses_a_name(self):
        """A permanent branch and a name of no type are refused before anything is created."""
        for branch in ('developer', 'Feature/x'):
            with self.assertRaises(common.Refused):
                self.open_work(branch=branch)
            self.assertFalse(os.path.exists(os.path.join(self.base, 'work')))

    def test_a_tag_of_that_name_is_refused(self):
        """A tag named as the branch, in the source or on the remote; the path is removed."""
        self.source, self.origin = self.repo()
        git(self.source, 'tag', BRANCH)
        with self.assertRaises(common.Refused) as caught:
            self.open_work()
        self.assertIn('is the name of a tag', str(caught.exception))
        git(self.source, 'tag', '-d', BRANCH)
        git(self.source, 'push', '-q', 'origin', f'HEAD:refs/tags/{BRANCH}')
        with self.assertRaises(common.Refused) as caught:
            self.open_work()
        self.assertIn('nothing was created', str(caught.exception))
        self.assertFalse(os.path.exists(os.path.join(self.base, 'work')))

    def test_a_branch_on_the_remote_needs_resume(self):
        """Refused and cleaned without resume; with it, the path goes on from the remote's commit."""
        first, _ = self.open_work(name='first')
        sha = self.commit(first, 'invoice.txt', 'total\n')
        self.assertEqual(self.on_remote(), sha)
        with self.assertRaises(common.Refused) as caught:
            self.open_work(name='second')
        self.assertIn('is on origin already', str(caught.exception))
        self.assertFalse(os.path.exists(os.path.join(self.base, 'second')))
        path, result = self.open_work(name='second', resume=True)
        self.assertTrue(result['resumed'])
        self.assertEqual(git(path, 'rev-parse', 'HEAD'), sha)
        self.assertEqual(record.read(path)['pushed'], sha)

    def test_resume_of_a_branch_not_on_the_remote_starts_from_the_base(self):
        """An attention line, then a new branch."""
        _, result = self.open_work(resume=True)
        self.assertFalse(result['resumed'])
        self.assertTrue(any(line.startswith('attention:') for line in result['lines']))

    def test_an_existing_path_is_refused_and_kept(self):
        """open never writes into a path that exists."""
        path = os.path.join(self.base, 'work', 'billing-api')
        os.makedirs(path)
        with self.assertRaises(common.Refused):
            self.open_work()
        self.assertTrue(os.path.isdir(path))

    def test_an_unreadable_remote_removes_what_open_made(self):
        """A URL with no repository: the fetch fails, nothing stays."""
        self.source, self.origin = self.repo()
        self.origin = os.path.join(self.base, 'nowhere.git')
        with self.assertRaises(common.Refused) as caught:
            self.open_work()
        self.assertIn('could not fetch', str(caught.exception))
        self.assertFalse(os.path.exists(os.path.join(self.base, 'work')))

    def test_local_start_starts_from_the_local_base_when_the_remote_is_away(self):
        """local_start: the remote cannot be fetched, so the branch starts from developer of the source (a local
        commit nobody pushed included) with an attention line; the remote URL stays, the first push fails as an
        attention line."""
        self.source, self.origin = self.repo()
        local = self.commit(self.source, 'local.txt', 'local work\n')
        os.rename(self.origin, self.origin + '.away')
        path, result = self.open_work(local_start=True)
        self.assertEqual(git(path, 'rev-parse', 'HEAD'), local)
        self.assertEqual((result['base'], record.read(path)['base']), ('developer', 'developer'))
        self.assertIn('attention: could not fetch developer from origin; the branch starts from the local developer',
                      result['lines'])  # fmt: skip
        self.assertFalse(result['pushed'])
        self.assertTrue(result['lines'][-1].startswith('attention: the first push'), result['lines'])
        self.assertEqual(git(path, 'remote', 'get-url', 'origin'), self.origin)

    def test_a_failed_first_push_is_an_attention_line(self):
        """The remote refuses the push: the path stays, the branch is not on the remote."""
        self.source, self.origin = self.repo()
        hook = os.path.join(self.origin, 'hooks', 'pre-receive')
        with open(hook, 'w', encoding='utf-8') as handle:
            handle.write('#!/usr/bin/env bash\necho "closed for the test" >&2\nexit 1\n')
        os.chmod(hook, 0o755)
        path, result = self.open_work()
        self.assertFalse(result['pushed'])
        self.assertTrue(result['lines'][-1].startswith('attention: the first push'), result['lines'])
        self.assertTrue(os.path.isdir(path))
        self.assertEqual(self.on_remote(), '')

    def test_env_files_and_the_index_driver(self):
        """The env files of a folder are copied (not those of a nested repository); the merge driver is set."""
        env = os.path.join(self.base, 'env-source')
        os.makedirs(os.path.join(env, 'api'))
        os.makedirs(os.path.join(env, 'nested', '.git'))
        for rel in ('.env', 'api/local.settings.json', 'nested/.env', 'api/notes.txt'):
            with open(os.path.join(env, rel), 'w', encoding='utf-8') as handle:
                handle.write('KEY=example\n')
        path, result = self.open_work(env_files_from=env, index_driver=(helpers.INDEX_DRIVER_LIB, helpers.INDEX_PY))
        self.assertEqual(sorted(line for line in result['lines'] if line.startswith('copied:')),
                         ['copied: .env', 'copied: api/local.settings.json'])  # fmt: skip
        self.assertFalse(os.path.exists(os.path.join(path, 'nested', '.env')))
        self.assertIn('merge-driver', git(path, 'config', '--local', 'merge.aiwp-index.driver'))


class StatusCloseTest(WorkCase):
    """status, close, remove_folder, delete_remote_branch and start_over."""

    def test_status(self):
        """Ahead, not pushed, uncommitted, in the base."""
        path, _ = self.open_work()
        got = life.status(path, 'origin')
        self.assertEqual((got['branch'], got['base'], got['ahead'], got['not_pushed']), (BRANCH, 'developer', 0, 0))
        self.assertTrue(got['in_base'])
        self.assertTrue(got['fetched'])
        git(path, 'config', '--local', 'core.hooksPath', '/dev/null')
        self.commit(path, 'invoice.txt', 'total\n')
        with open(os.path.join(path, 'draft.txt'), 'w', encoding='utf-8') as handle:
            handle.write('draft\n')
        got = life.status(path, 'origin')
        self.assertEqual((got['ahead'], got['not_pushed'], got['uncommitted'], got['in_base']), (1, 1, 1, False))

    def test_close_lists_what_would_be_lost(self):
        """Uncommitted files, a stash, commits not on the remote, a branch not in its base."""
        path, _ = self.open_work()
        git(path, 'config', '--local', 'core.hooksPath', '/dev/null')
        self.commit(path, 'invoice.txt', 'total\n')
        with open(os.path.join(path, 'invoice.txt'), 'w', encoding='utf-8') as handle:
            handle.write('stashed\n')
        git(path, 'stash', '-q')
        with open(os.path.join(path, 'draft.txt'), 'w', encoding='utf-8') as handle:
            handle.write('draft\n')
        got = life.close(path, 'origin')
        self.assertEqual(got['lose'], ['files changed and not committed', 'a stash', 'commits not on the remote',
                                       f'{BRANCH} is not in origin/developer'])  # fmt: skip
        self.assertEqual(got['delete'], [])

    def test_close_of_a_merged_branch_deletes_it_on_the_remote(self):
        """In the base and on the remote: nothing lost, its branch to delete; the deletion is a plain push."""
        path, _ = self.open_work()
        sha = self.commit(path, 'invoice.txt', 'total\n')
        git(self.origin, 'update-ref', 'refs/heads/developer', sha)
        got = life.close(path, 'origin')
        self.assertEqual(got, {'lose': [], 'delete': [(self.origin, BRANCH)], 'sha': sha})
        self.assertTrue(life.remove_folder(os.path.dirname(path)))
        deleted, line = life.delete_remote_branch(self.source, self.origin, BRANCH, helpers.GIT_FLOW)
        self.assertTrue(deleted, line)
        self.assertEqual(self.on_remote(), '')

    def test_a_deletion_left_by_a_close_holds_the_lease_of_the_tip_judged_merged(self):
        """A close run again deletes the branch only while the remote still holds the tip judged merged."""
        path, _ = self.open_work()
        sha = self.commit(path, 'invoice.txt', 'total\n')
        git(self.origin, 'update-ref', 'refs/heads/developer', sha)
        folder = os.path.dirname(path)
        self.assertTrue(life.remember_deletions(folder, [(self.origin, BRANCH, sha)]))
        self.assertEqual(life.pending_deletions(folder), [(self.origin, BRANCH, sha)])
        moved = self.commit(path, 'invoice.txt', 'total and tax\n')
        deleted, line = life.delete_remote_branch(self.source, self.origin, BRANCH, helpers.GIT_FLOW, sha=sha)
        self.assertFalse(deleted, line)
        self.assertEqual(git(self.origin, 'rev-parse', f'refs/heads/{BRANCH}'), moved)
        deleted, line = life.delete_remote_branch(self.source, self.origin, BRANCH, helpers.GIT_FLOW, sha=moved)
        self.assertTrue(deleted, line)
        self.assertEqual(self.on_remote(), '')
        self.assertEqual(life.delete_remote_branch(self.source, self.origin, BRANCH, helpers.GIT_FLOW, sha=moved),
                         (True, f'not on the remote: {BRANCH}'))  # fmt: skip
        life.forget_deletions(folder)
        self.assertEqual(life.pending_deletions(folder), [])

    def test_delete_remote_branch_never_a_permanent_branch(self):
        """developer and a name of no type stay."""
        self.source, self.origin = self.repo()
        for branch in ('developer', 'main', 'v1.0.0'):
            deleted, _ = life.delete_remote_branch(self.source, self.origin, branch, helpers.GIT_FLOW)
            self.assertFalse(deleted)
        self.assertNotEqual(git(self.origin, 'rev-parse', 'refs/heads/developer'), '')

    def test_close_judged_in_the_local_base_of_the_source(self):
        """base_in: the branch is judged in the source's local developer, with no fetch, the line naming the label;
        once the source holds it, nothing is lost and its branch is to delete. No source given: in no base."""
        path, _ = self.open_work()
        self.commit(path, 'invoice.txt', 'total\n')
        git(self.origin, 'update-ref', 'refs/heads/developer', git(path, 'rev-parse', 'HEAD'))
        got = life.close(path, 'origin', base_in=(self.source, 'projects/billing-api'))
        self.assertEqual(got['lose'], [f'{BRANCH} is not in developer of projects/billing-api'])
        self.assertEqual(got['delete'], [])
        git(self.source, 'fetch', '-q', 'origin', BRANCH)
        git(self.source, 'merge', '-q', '--ff-only', 'FETCH_HEAD')
        os.rename(self.origin, self.origin + '.away')
        got = life.close(path, 'origin', base_in=(self.source, 'projects/billing-api'))
        self.assertEqual(got, {'lose': [], 'delete': [(self.origin, BRANCH)], 'sha': git(path, 'rev-parse', 'HEAD')})
        got = life.close(path, 'origin', base_in=('', ''))
        self.assertEqual(got['lose'], [f'{BRANCH} is not in developer of '])

    def test_close_of_no_work_branch_path(self):
        """A folder that is no repository: one reason, nothing to delete."""
        got = life.close(self.base, 'origin')
        self.assertEqual(len(got['lose']), 1)

    def test_remove_folder_read_only_and_links(self):
        """A read-only tree goes; a link inside it is not followed; a folder that is a link is only unlinked."""
        keep = os.path.join(self.base, 'keep')
        os.makedirs(keep)
        with open(os.path.join(keep, 'file.txt'), 'w', encoding='utf-8') as handle:
            handle.write('kept\n')
        os.chmod(os.path.join(keep, 'file.txt'), 0o444)
        tree = os.path.join(self.base, 'tree')
        os.makedirs(os.path.join(tree, 'core'))
        with open(os.path.join(tree, 'core', 'a.txt'), 'w', encoding='utf-8') as handle:
            handle.write('a\n')
        os.symlink(keep, os.path.join(tree, 'link'))
        os.chmod(os.path.join(tree, 'core', 'a.txt'), 0o444)
        os.chmod(os.path.join(tree, 'core'), 0o555)
        self.assertTrue(life.remove_folder(tree))
        self.assertEqual(os.stat(os.path.join(keep, 'file.txt')).st_mode & 0o777, 0o444)
        link = os.path.join(self.base, 'link-folder')
        os.symlink(keep, link)
        self.assertTrue(life.remove_folder(link))
        self.assertTrue(os.path.isdir(keep))
        os.chmod(os.path.join(keep, 'file.txt'), 0o644)

    def test_start_over_deletes_with_the_lease(self):
        """What this path pushed is deleted on the remote; a second call finds nothing."""
        path, _ = self.open_work()
        self.commit(path, 'invoice.txt', 'total\n')
        self.assertIn('start over', life.start_over(path, 'origin', helpers.GIT_FLOW))
        self.assertEqual(self.on_remote(), '')
        self.assertIn('not on the remote', life.start_over(path, 'origin', helpers.GIT_FLOW))

    def test_start_over_never_deletes_a_commit_pushed_from_elsewhere(self):
        """Another path pushed after this one: the lease fails, the branch stays."""
        path, _ = self.open_work()
        other, _ = self.open_work(name='other', resume=True)
        sha = self.commit(other, 'invoice.txt', 'from elsewhere\n')
        with self.assertRaises(common.Refused):
            life.start_over(path, 'origin', helpers.GIT_FLOW)
        self.assertEqual(self.on_remote(), sha)

    def test_start_over_with_no_recorded_push_is_refused(self):
        """No lease, no deletion."""
        path, _ = self.open_work()
        record.write(path, pushed=None)
        with self.assertRaises(common.Refused) as caught:
            life.start_over(path, 'origin', helpers.GIT_FLOW)
        self.assertIn('records no sha it pushed', str(caught.exception))
        self.assertNotEqual(self.on_remote(), '')
```

### `workspace/scripts/tests/workbranch/test_link.py` (80 linhas)

```python
"""Tests of workbranch.link: the request a work records in its .request. Invented data only (billing-api)."""

import os

import helpers
from workbranch import common, link

PREFIX = 'data/requests/doing'


class LinkTest(helpers.RepoCase):
    """recorded, recording, check, record and stale on a folder of works and a doing folder, both given."""

    def setUp(self):
        """A folder of works with the works alpha and beta, and a doing folder with two requests."""
        super().setUp()
        self.works = os.path.join(self.base, 'works')
        self.doing = os.path.join(self.base, 'data', 'requests', 'doing')
        for folder in (os.path.join(self.works, 'alpha'), os.path.join(self.works, 'beta'), self.doing):
            os.makedirs(folder)
        for name in ('invoice-total.md', 'billing-export.md', '.keep'):
            with open(os.path.join(self.doing, name), 'w', encoding='utf-8') as handle:
                handle.write('# billing-api\n')

    def work(self, name):
        """The path of a work of the folder of works."""
        return os.path.join(self.works, name)

    def test_record_then_recorded(self):
        """record writes the one line; recorded reads it back, with or without the prefix."""
        request = f'{PREFIX}/invoice-total.md'
        path = link.record(self.work('alpha'), request)
        self.assertEqual(path, os.path.join(self.work('alpha'), '.request'))
        with open(path, encoding='utf-8') as handle:
            self.assertEqual(handle.read(), f'{request}\n')
        self.assertEqual(link.recorded(self.work('alpha')), request)
        self.assertEqual(link.recorded(self.work('alpha'), PREFIX), request)

    def test_recorded_none(self):
        """No .request, an empty one, or a line outside the prefix or with a folder in its name: no record."""
        self.assertIsNone(link.recorded(self.work('alpha')))
        link.record(self.work('alpha'), '')
        self.assertIsNone(link.recorded(self.work('alpha')))
        link.record(self.work('alpha'), 'elsewhere/invoice-total.md')
        self.assertIsNone(link.recorded(self.work('alpha'), PREFIX))
        self.assertEqual(link.recorded(self.work('alpha')), 'elsewhere/invoice-total.md')
        link.record(self.work('alpha'), f'{PREFIX}/sub/invoice-total.md')
        self.assertIsNone(link.recorded(self.work('alpha'), PREFIX))

    def test_recording(self):
        """The works recording a request, sorted; none for a missing folder of works."""
        request = f'{PREFIX}/invoice-total.md'
        link.record(self.work('beta'), request)
        link.record(self.work('alpha'), request)
        self.assertEqual(link.recording(self.works, request), ['alpha', 'beta'])
        self.assertEqual(link.recording(self.works, f'{PREFIX}/billing-export.md'), [])
        self.assertEqual(link.recording(os.path.join(self.base, 'none'), request), [])

    def test_check(self):
        """Refused when another work records the request or this work records another; passes for its own."""
        request = f'{PREFIX}/invoice-total.md'
        link.check(self.work('alpha'), request, self.works, PREFIX)
        link.check(os.path.join(self.works, 'gamma'), request, self.works, PREFIX)
        link.record(self.work('alpha'), request)
        link.check(self.work('alpha'), request, self.works, PREFIX)
        with self.assertRaises(common.Refused) as caught:
            link.check(self.work('beta'), request, self.works, PREFIX)
        self.assertIn(f'{request} is in progress in {self.work("alpha")}', str(caught.exception))
        with self.assertRaises(common.Refused) as caught:
            link.check(self.work('alpha'), f'{PREFIX}/billing-export.md', self.works, PREFIX)
        self.assertIn('records another request', str(caught.exception))

    def test_stale(self):
        """The files of doing no work records, a dot file none; nothing for a missing doing folder."""
        self.assertEqual(
            link.stale(self.works, self.doing, PREFIX), [f'{PREFIX}/billing-export.md', f'{PREFIX}/invoice-total.md']
        )
        link.record(self.work('beta'), f'{PREFIX}/invoice-total.md')
        self.assertEqual(link.stale(self.works, self.doing, PREFIX + '/'), [f'{PREFIX}/billing-export.md'])
        self.assertEqual(link.stale(self.works, os.path.join(self.base, 'none'), PREFIX), [])
```

### `workspace/scripts/tests/workbranch/test_place.py` (180 linhas)

```python
"""Tests of workbranch.place: the judge of place, on work branch paths with their record. Invented data only."""

import os

import helpers
from helpers import git
from workbranch import place, record

SESSION = 'session-a'


class PlaceCase(helpers.RepoCase):
    """Work branch paths cloned from one source: the session's own (feat/invoice-total), another session's, one on
    developer, and one with no recorded session."""

    def setUp(self):
        """Builds the source and the paths."""
        super().setUp()
        self.source, _ = self.repo()
        self.clones = os.path.join(self.base, 'clones')
        self.own = self.work_path('own', 'feat/invoice-total', SESSION)
        self.other = self.work_path('other', 'feat/refund', 'session-b')
        self.permanent = self.work_path('permanent', 'developer', SESSION)
        self.loose = self.work_path('loose', 'feat/export', None)
        self.paths = [self.own, self.other, self.permanent, self.loose]
        for name in ('src/app.py', 'src/b.py', 'f'):
            full = os.path.join(self.own, name)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, 'w', encoding='utf-8') as handle:
                handle.write('x\n')
        os.makedirs(os.path.join(self.base, 'outside'))
        os.symlink(os.path.join(self.base, 'outside'), os.path.join(self.own, 'link'))

    def work_path(self, name, branch, session):
        """A clone of the source holding only the branch given, its record naming the session (None: none)."""
        path = os.path.join(self.clones, name, 'billing-api')
        git(self.base, 'clone', '-q', self.source, path)
        if branch != 'developer':
            git(path, 'switch', '-q', '-c', branch)
        for other in git(path, 'for-each-ref', '--format=%(refname:short)', 'refs/heads').splitlines():
            if other != branch:
                git(path, 'branch', '-q', '-D', other)
        record.write(path, base='developer', session=session)
        return path

    def judge(self, line, cwd=None, session=SESSION):
        """The verdict of a line run from cwd (the own path by default)."""
        return place.judge(line, cwd or self.own, None, self.paths, session, helpers.GIT_FLOW, helpers.GUARD_BASH)


class OwnerTest(PlaceCase):
    """owner_of and own_path_of."""

    def test_owner_of_maps_a_folder_to_its_path(self):
        """A folder inside a path belongs to it; one outside every path to none."""
        self.assertEqual(place.owner_of(os.path.join(self.own, 'src'), self.paths), self.own)
        self.assertIsNone(place.owner_of(self.clones, self.paths))
        self.assertIsNone(place.owner_of(None, self.paths))
        self.assertIsNone(place.owner_of('/x/$HOME', self.paths))

    def test_owner_of_takes_the_deepest_path(self):
        """A path nested in another belongs to the inner one."""
        inner = os.path.join(self.own, 'src')
        self.assertEqual(place.owner_of(os.path.join(inner, 'app.py'), [self.own, inner]), inner)

    def test_own_path_of_the_session(self):
        """The path whose record names the session; none for an unknown session or none given."""
        self.assertEqual(place.own_path_of(SESSION, [self.other, self.own]), self.own)
        self.assertIsNone(place.own_path_of('session-z', self.paths))
        self.assertIsNone(place.own_path_of(None, self.paths))


class RunTest(PlaceCase):
    """Lines that stay in the session's own path and reach no remote system run with no question."""

    def test_lines_that_stay_run(self):
        """The cases the Bash guard already allows in a clone run here too."""
        for line in (
            'pytest -x', 'npm test', "sed -i 's/a/b/' src/app.py", 'echo x > notes.txt',
            "cat <<'EOF' > src/new.py\nprint(1)\nEOF", 'npm install', 'pip install -r requirements.txt', 'uv sync',
            'go mod download', 'mvn -q package', 'dotnet restore', 'git add -A && git commit -m x',
            'git status 2>&1 | tail -3', 'make test > /dev/null 2>&1', 'rm -rf build', 'ls src/*.py',
            'cd src && pytest ../tests', 'python3 -m pytest -q --junitxml=reports/out.xml',
            'npx playwright test --base-url=http://localhost:3000', 'git log --oneline -5',
            'mkdir -p src/a && touch src/a/b.py', 'cp src/app.py src/c.py', 'rm -f ./*.pyc',
            'git commit -m "fix: read a/b paths, see docs"', 'npm test &', 'python3 -c "print(1)"',
            'perl -pi -e "s/a/b/" f', 'for n in 1 2; do npm test; done', 'git merge origin/developer',
        ):  # fmt: skip
            verdict = self.judge(line)
            self.assertEqual(verdict.outcome, place.RUN, (line, verdict.reason))
            self.assertEqual((verdict.place, verdict.branch), (self.own, 'feat/invoice-total'))
            self.assertEqual(verdict.warnings, ())

    def test_from_a_folder_inside_the_path(self):
        """A line from a subfolder belongs to the path holding it."""
        self.assertEqual(self.judge('pytest ../tests', os.path.join(self.own, 'src')).outcome, place.RUN)

    def test_no_recorded_session_runs_with_a_warning(self):
        """A path whose record names no session runs, with a warning naming it."""
        verdict = self.judge('npm test', self.loose)
        self.assertEqual(verdict.outcome, place.RUN, verdict.reason)
        self.assertEqual(len(verdict.warnings), 1)
        self.assertIn('records no session', verdict.warnings[0])

    def test_a_terminal_checks_no_owner(self):
        """With no session (a terminal), another session's path is not refused for its owner."""
        self.assertEqual(self.judge('npm test', self.other, session=None).outcome, place.RUN)


class DenyTest(PlaceCase):
    """The wrong place is denied, naming the path, its branch and where the session's own branch is."""

    def assert_denied(self, line, cwd=None, *words):
        """The line is denied, the reason holding each word and the MUST NOT line."""
        verdict = self.judge(line, cwd)
        self.assertEqual(verdict.outcome, place.DENY, (line, verdict.reason))
        self.assertIn('You MUST NOT run this command there.', verdict.reason)
        for word in words:
            self.assertIn(word, verdict.reason, line)
        return verdict

    def test_a_permanent_branch(self):
        """A path on developer is denied, saying where the session works."""
        verdict = self.assert_denied('npm test', self.permanent, 'on developer, a permanent branch')
        self.assertIn(f'This session works on feat/invoice-total at {self.own}.', verdict.reason)
        self.assertTrue(verdict.reason.startswith(f'denied: {self.permanent} is on developer'))

    def test_another_sessions_path(self):
        """A path whose record names another session is denied."""
        self.assert_denied('npm test', self.other, 'feat/refund, the work branch of another session')

    def test_no_work_branch_path(self):
        """A folder in no work branch path is denied."""
        self.assert_denied('npm test', self.clones, 'is in no work branch path')

    def test_a_path_with_two_recorded_branches(self):
        """A path of the list where two local branches record a base is no work branch path; a side branch with no
        record beside the work branch is allowed."""
        git(self.loose, 'branch', 'feat/side')
        self.assertEqual(self.judge('npm test', self.loose).outcome, place.RUN)
        git(self.loose, 'config', '--local', 'branch.feat/side.base', 'developer')
        self.assert_denied('npm test', self.loose, 'is no work branch path')

    def test_paths_outside_the_own_path(self):
        """A command that names, redirects to or moves to a path outside the own path is denied."""
        for line, word in (
            ('cat /etc/hosts', '/etc/hosts is outside the work branch path'), ('cd ../../other/billing-api && make',
            f'{self.other} is in {self.other}, on feat/refund, another work branch'),
            ('cd ../../permanent/billing-api && make', 'on developer, a permanent branch'),
            ('rm -rf ~/x', 'is outside'), ('cp f ../../other/billing-api/f', 'on feat/refund'),
            ('cat link/secret', 'outside'), ('echo x > link/y', 'outside'), ('make DESTDIR=/opt install', '/opt'),
            ('dd if=f of=/etc/x', '/etc/x'), ('tar xf a.tar -C ..', 'outside'), ('cd .. && ls', 'outside'),
            ('cd && ls', 'outside'), ('npm test; cd ../../other/billing-api && npm test', 'feat/refund'),
            ('env -C /etc ls', '/etc'), ('cat < /etc/passwd', '/etc/passwd'), ('make 2> ../log.txt', 'outside'),
            ('> /etc/x', '/etc/x'), ('exec 3>/etc/x', '/etc/x'),
            ('git -C ../../other/billing-api status', 'feat/refund'),
            ('sudo cat x; cat /etc/hosts', '/etc/hosts'),
        ):  # fmt: skip
            self.assert_denied(line, None, word, 'This session works on feat/invoice-total')


class AskTest(PlaceCase):
    """The right place, but a remote system or what the judge cannot tell: the permission mode judges it."""

    def test_remote_and_unclear_lines_ask(self):
        """A remote, a global install, a wrapper it cannot follow, a variable, code or a local secret file asks."""
        for line in (
            'npm publish', 'git push', 'git push origin HEAD', 'ssh host ls', 'scp f host:/x',
            'curl -s https://example.com', 'twine upload dist/x.whl', 'cargo publish', 'mvn deploy', 'gh pr list',
            'git remote add o x', 'git config core.hooksPath x', 'uv run aws s3 ls', 'docker ps', 'psql -c "select 1"',
            'npm install -g x', 'pip install --user x', 'go install x@latest', 'npm config set registry x',
            'cat $HOME/.ssh/id_rsa', 'cd "$X" && make', 'echo a | xargs rm', 'sudo make install', 'rm -rf .',
            'ln -s /etc x', 'cat {a,../../x}', 'ls .*', 'ls ../*', 'git clone file:///etc/r y',
            'python3 -c "import os; os.remove(\'/etc/x\')"', 'git commit -m "see ../../notes"', 'cat .env',
            'cat .git/config', 'gcc -o/etc/x a.c', 'bash -c "ls \'x"', 'cat "a\x00b"',
        ):  # fmt: skip
            verdict = self.judge(line)
            self.assertEqual(verdict.outcome, place.ASK, (line, verdict.reason))
            self.assertTrue(verdict.reason, line)
            self.assertEqual(verdict.place, self.own)
```

### `workspace/scripts/tests/workbranch/test_push.py` (89 linhas)

```python
"""Tests of workbranch.push: the push of the recorded branch only, never forced, after the checks of what leaves.
The hooks of the path are turned off here (test_hooks.py runs them). Invented data only (billing-api)."""

import os

import helpers
from helpers import git
from test_life import BRANCH, WorkCase
from workbranch import common, push, record


class PushTest(WorkCase):
    """push on a path opened by life.open, its hooks off."""

    def setUp(self):
        """A work branch path, pushed once, with its hooks pointed at nothing."""
        super().setUp()
        self.path, _ = self.open_work()
        git(self.path, 'config', '--local', 'core.hooksPath', os.devnull)

    def push(self):
        """push.push of the path to origin."""
        return push.push(self.path, 'origin', helpers.GIT_FLOW)

    def test_a_commit_is_pushed_and_recorded(self):
        """The remote and the record's pushed get the sha."""
        sha = self.commit(self.path, 'invoice.txt', 'total\n')
        self.assertEqual(self.push(), sha)
        self.assertEqual(self.on_remote(), sha)
        self.assertEqual(record.read(self.path)['pushed'], sha)

    def test_head_not_on_the_branch(self):
        """A detached HEAD pushes nothing."""
        git(self.path, 'switch', '-q', '--detach')
        with self.assertRaises(common.Refused) as caught:
            self.push()
        self.assertIn(f'HEAD is not on {BRANCH}', str(caught.exception))

    def test_an_env_file_is_refused_and_stays_local(self):
        """AC-4: config/.env in a commit: refused, the remote and the record unchanged."""
        before = self.on_remote()
        self.commit(self.path, 'config/.env', 'KEY=example\n')
        with self.assertRaises(common.Refused) as caught:
            self.push()
        self.assertIn('config/.env', str(caught.exception))
        self.assertIn('NOT pushed', str(caught.exception))
        self.assertEqual(self.on_remote(), before)
        self.assertEqual(record.read(self.path)['pushed'], before)

    def test_a_secret_or_a_scan_that_did_not_run_is_refused(self):
        """The recorded scanner exiting 1 or 3."""
        self.commit(self.path, 'invoice.txt', 'total\n')
        for code, said in ((1, 'a secret'), (3, 'did not run')):
            record.write(self.path, scanner=self.scanner(code))
            with self.assertRaises(common.Refused) as caught:
                self.push()
            self.assertIn(said, str(caught.exception))

    def test_a_rewrite_of_a_pushed_commit_is_never_forced(self):
        """An amend of a pushed commit: refused with how to keep it and the terminal commands; nothing moves."""
        sha = self.commit(self.path, 'invoice.txt', 'total\n')
        self.push()
        git(self.path, 'commit', '-q', '--amend', '-m', 'feat: invoice total, amended')
        with self.assertRaises(common.Refused) as caught:
            self.push()
        said = str(caught.exception)
        self.assertIn('force push', said)
        self.assertIn(f'reset --soft {sha}', said)
        self.assertIn(f'--force-with-lease=refs/heads/{BRANCH}:{sha}', said)
        self.assertIn('outside Claude Code', said)
        self.assertEqual(self.on_remote(), sha)

    def test_commits_the_path_lacks_are_fetched_first(self):
        """The remote moved from elsewhere: refused, with fetch and merge."""
        other, _ = self.open_work(name='other', resume=True)
        git(other, 'config', '--local', 'core.hooksPath', os.devnull)
        self.commit(other, 'other.txt', 'other\n')
        push.push(other, 'origin', helpers.GIT_FLOW)
        self.commit(self.path, 'invoice.txt', 'total\n')
        with self.assertRaises(common.Refused) as caught:
            self.push()
        self.assertIn('fetch', str(caught.exception))

    def test_a_branch_of_no_work_type_never_leaves(self):
        """The one local branch renamed to a permanent name: refused."""
        git(self.path, 'branch', '-m', 'developer')
        with self.assertRaises(common.Refused) as caught:
            self.push()
        self.assertIn('not a work branch', str(caught.exception))
```

### `workspace/scripts/tests/workbranch/test_record.py` (104 linhas)

```python
"""Tests of workbranch.record: the record of a work branch in its path's own git configuration."""

import os

import helpers
from helpers import git
from workbranch import common, record


class RecordTest(helpers.RepoCase):
    """branch_of, read and write on a work branch path (its one local branch, or the one recording a base among
    several), and the refusals."""

    def work_path(self):
        """A path holding only the work branch feat/invoice-total, cloned from a fresh source."""
        source, _ = self.repo()
        path = os.path.join(self.base, 'work')
        git(self.base, 'clone', '-q', source, path)
        git(path, 'switch', '-q', '-c', 'feat/invoice-total')
        for name in git(path, 'for-each-ref', '--format=%(refname:short)', 'refs/heads').splitlines():
            if name != 'feat/invoice-total':
                git(path, 'branch', '-q', '-D', name)
        return path

    def test_branch_of_one_local_branch(self):
        """The one local branch is the work branch."""
        self.assertEqual(record.branch_of(self.work_path()), 'feat/invoice-total')

    def test_branch_of_refuses_two_branches_with_no_record(self):
        """Two local branches, neither recording a base: no work branch path."""
        path = self.work_path()
        git(path, 'branch', 'feat/other')
        with self.assertRaises(record.NotAWorkBranch) as caught:
            record.branch_of(path)
        self.assertIn('no local branch records a base', str(caught.exception))

    def test_branch_of_the_recorded_branch_among_others(self):
        """Side branches made in the path (merged into the work) are allowed: the work branch is the one recording a
        base, whichever is checked out."""
        path = self.work_path()
        record.write(path, base='developer')
        git(path, 'switch', '-q', '-c', 'side')
        git(path, 'branch', 'feat/other.v2')
        self.assertEqual(record.branch_of(path), 'feat/invoice-total')
        self.assertEqual(record.read(path)['base'], 'developer')

    def test_branch_of_refuses_two_recorded_branches(self):
        """Two local branches recording a base: no work branch path, both named."""
        path = self.work_path()
        record.write(path, base='developer')
        git(path, 'switch', '-q', '-c', 'feat/other')
        git(path, 'config', '--local', 'branch.feat/other.base', 'developer')
        with self.assertRaises(record.NotAWorkBranch) as caught:
            record.branch_of(path)
        self.assertIn('feat/invoice-total, feat/other', str(caught.exception))

    def test_branch_of_ignores_the_record_of_a_branch_gone(self):
        """A record left by a deleted branch counts for nothing: the one local branch is the work branch."""
        path = self.work_path()
        git(path, 'config', '--local', 'branch.feat/gone.base', 'developer')
        self.assertEqual(record.branch_of(path), 'feat/invoice-total')

    def test_branch_of_refuses_a_folder_with_no_repository(self):
        """A plain folder is no work branch path."""
        with self.assertRaises(record.NotAWorkBranch):
            record.branch_of(self.base)

    def test_write_then_read(self):
        """Every key written is read back, the JSON ones decoded, in branch.<name>.* of the path's own config."""
        path = self.work_path()
        record.write(
            path,
            base='developer',
            pushed='abc123',
            session='s-1',
            leave=['env-files', 'secrets'],
            scanner=['scan'],
            source='/srv/acme/billing-api',
        )
        got = record.read(path)
        self.assertEqual(got['branch'], 'feat/invoice-total')
        self.assertEqual(got['base'], 'developer')
        self.assertEqual(got['pushed'], 'abc123')
        self.assertEqual(got['session'], 's-1')
        self.assertEqual(got['leave'], ['env-files', 'secrets'])
        self.assertEqual(got['scanner'], ['scan'])
        self.assertIsNone(got['kind'])
        self.assertEqual(got['source'], '/srv/acme/billing-api')
        self.assertEqual(
            git(path, 'config', '--local', '--get', 'branch.feat/invoice-total.source'), '/srv/acme/billing-api'
        )
        self.assertEqual(git(path, 'config', '--local', '--get', 'branch.feat/invoice-total.base'), 'developer')

    def test_write_none_removes_the_key(self):
        """A value None removes the key."""
        path = self.work_path()
        record.write(path, session='s-1')
        record.write(path, session=None)
        self.assertIsNone(record.read(path)['session'])

    def test_write_refuses_an_unknown_key(self):
        """Only the keys of the record are written."""
        with self.assertRaises(common.Usage):
            record.write(self.work_path(), color='blue')
```

### `workspace/scripts/tests/workbranch/test_run.py` (206 linhas)

```python
"""Tests of workbranch.run: a command run in a work branch path through the execution record. Invented data only."""

import glob
import json
import os
import tempfile

import helpers
from helpers import git
from workbranch import common, record, run

SESSION = 'session-a'


class RunCase(helpers.RepoCase):
    """A main root, the session's own work branch path (feat/invoice-total) and one on developer."""

    def setUp(self):
        """Builds the source, the main root and the paths."""
        super().setUp()
        self.source, _ = self.repo()
        self.main = os.path.join(self.base, 'main-root')
        os.makedirs(self.main)
        self.own = self.work_path('own', 'feat/invoice-total', SESSION)
        self.permanent = self.work_path('permanent', 'developer', SESSION)

    def work_path(self, name, branch, session):
        """A clone of the source holding only the branch given, its record naming the session and base developer."""
        path = os.path.join(self.base, 'clones', name, 'billing-api')
        git(self.base, 'clone', '-q', self.source, path)
        if branch != 'developer':
            git(path, 'switch', '-q', '-c', branch)
        for other in git(path, 'for-each-ref', '--format=%(refname:short)', 'refs/heads').splitlines():
            if other != branch:
                git(path, 'branch', '-q', '-D', other)
        record.write(path, base='developer', session=session)
        return path

    def output(self):
        """A temporary file to take the run's output, read back by read()."""
        handle = tempfile.TemporaryFile(mode='w+', dir=self.base)
        self.addCleanup(handle.close)
        return handle

    @staticmethod
    def read(handle):
        """The text written to a temporary file."""
        handle.flush()
        handle.seek(0)
        return handle.read()

    def run_in(self, path, argv, **kwargs):
        """Runs argv in the path through run.run with the product's scripts; returns (exit code, stdout, stderr)."""
        out, err = self.output(), self.output()
        kwargs.setdefault('session', SESSION)
        code = run.run(
            path, argv, branch_paths=[self.own, self.permanent], main_root=self.main, run_record=helpers.RUN_RECORD,
            git_flow=helpers.GIT_FLOW, guard_bash=helpers.GUARD_BASH, index_py=helpers.INDEX_PY,
            index_driver_lib=helpers.INDEX_DRIVER_LIB, stdout=out, stderr=err, **kwargs,
        )  # fmt: skip
        return code, self.read(out), self.read(err)

    def steps(self):
        """The steps of the execution records written under the main root."""
        found = []
        for name in glob.glob(os.path.join(self.main, '.work', 'logs', '*', 'request-steps.json')):
            with open(name, encoding='utf-8') as handle:
                found += json.load(handle)['steps']
        return found


class RunTest(RunCase):
    """The three outcomes of the judge, as run gives them."""

    def test_the_exit_code_and_output_pass_through_and_the_step_is_recorded(self):
        """A command that stays runs through the record: its output and exit code as they are, a step under the
        main root, the record started with the base of the work branch."""
        argv = ['python3', '-c', "print('billing-api ok'); raise SystemExit(3)"]
        code, out, _ = self.run_in(self.own, argv, level=1)
        self.assertEqual(code, 3)
        self.assertIn('billing-api ok', out)
        steps = self.steps()
        self.assertEqual(len(steps), 1)
        self.assertEqual((steps[0]['command'], steps[0]['exit_code'], steps[0]['level']), (argv, 3, 1))
        with open(os.path.join(self.own, '.work-branch-hash'), encoding='utf-8') as handle:
            self.assertIn('base: developer', handle.read())

    def test_a_permanent_branch_is_denied(self):
        """A path on developer is denied, nothing run nor recorded."""
        with self.assertRaises(run.Denied) as caught:
            self.run_in(self.permanent, ['touch', 'x'])
        self.assertIn('on developer, a permanent branch', str(caught.exception))
        self.assertIn(f'This session works on feat/invoice-total at {self.own}', str(caught.exception))
        self.assertFalse(os.path.exists(os.path.join(self.permanent, 'x')))
        self.assertEqual(self.steps(), [])

    def test_another_sessions_path_is_denied(self):
        """The own path seen from another session is denied."""
        with self.assertRaises(run.Denied):
            self.run_in(self.own, ['true'], session='session-b')

    def test_a_path_outside_is_denied(self):
        """A command naming a path outside the own path is denied."""
        with self.assertRaises(run.Denied) as caught:
            self.run_in(self.own, ['cat', '/etc/hosts'])
        self.assertIn('/etc/hosts is outside', str(caught.exception))

    def test_a_remote_is_refused_with_the_recorded_alternative(self):
        """npm publish asks: nothing run, the exact command through the execution record given."""
        with self.assertRaises(run.Asked) as caught:
            self.run_in(self.own, ['npm', 'publish'], level=2)
        main = os.path.realpath(self.main)
        want = ['python3', '-I', '-B', helpers.RUN_RECORD, 'run', '--root', main, '--clone', self.own]
        self.assertEqual(caught.exception.command, [*want, '--level', '2', '--', 'npm', 'publish'])
        self.assertIn('--clone', str(caught.exception))
        self.assertEqual(self.steps(), [])

    def test_no_recorded_session_runs_with_a_warning(self):
        """A path whose record names no session runs, warning about it."""
        record.write(self.own, session=None)
        code, out, err = self.run_in(self.own, ['echo', 'billing-api'])
        self.assertEqual((code, out.strip()), (0, 'billing-api'))
        self.assertIn('warning:', err)
        self.assertIn('records no session', err)

    def test_a_folder_inside_the_path_is_a_usage_error(self):
        """run takes the work branch path itself."""
        os.makedirs(os.path.join(self.own, 'src'))
        with self.assertRaises(common.Usage):
            self.run_in(os.path.join(self.own, 'src'), ['true'])

    def test_with_no_run_record_the_judge_decides_then_the_command_runs_as_it_is(self):
        """No run-record.py at the path given: the judge still denies and asks first; a command that stays runs as it
        is in the path, its output and exit code passed through, nothing recorded."""
        missing = os.path.join(self.base, 'no-run-record.py')

        def run_bare(path, argv):
            """run.run with no run-record.py; returns (exit code, stdout)."""
            out = self.output()
            code = run.run(path, argv, SESSION, [self.own, self.permanent], self.main, missing, helpers.GIT_FLOW,
                           helpers.GUARD_BASH, stdout=out, stderr=self.output())  # fmt: skip
            return code, self.read(out)

        with self.assertRaises(run.Denied):
            run_bare(self.permanent, ['touch', 'x'])
        self.assertFalse(os.path.exists(os.path.join(self.permanent, 'x')))
        with self.assertRaises(run.Asked) as caught:
            run_bare(self.own, ['npm', 'publish'])
        self.assertEqual(caught.exception.command, ['npm', 'publish'])
        self.assertIn(f'Run it yourself in {os.path.realpath(self.own)}', str(caught.exception))
        code, out = run_bare(self.own, ['python3', '-c', 'import os; print(os.getcwd()); raise SystemExit(4)'])
        self.assertEqual((code, out.strip()), (4, os.path.realpath(self.own)))
        self.assertEqual(self.steps(), [])
        self.assertFalse(os.path.exists(os.path.join(self.own, '.work-branch-hash')))


class MergeTest(RunCase):
    """A git merge keeps the protection of the index."""

    def setUp(self):
        """The source declares an index merged by the index's driver, then changes it on developer after the own
        path was cloned."""
        super().setUp()
        with open(os.path.join(self.own, '.gitattributes'), 'w', encoding='utf-8') as handle:
            handle.write('index.json merge=aiwp-index\ndata/requests/index.json merge=aiwp-index\n')
        self.commit(self.own, 'notes.md', 'billing-api\n')

    def change_developer(self, name, text):
        """Commits a file on developer of the source and fetches it into the own path."""
        git(self.source, 'switch', '-q', 'developer')
        self.commit(self.source, name, text)
        git(self.own, 'fetch', '-q', 'origin')

    def test_an_index_change_with_no_driver_is_refused(self):
        """An index.json changed on developer, no driver configured: refused before, nothing merged."""
        self.change_developer('index.json', '{}\n')
        head = git(self.own, 'rev-parse', 'HEAD')
        with self.assertRaises(common.Refused) as caught:
            self.run_in(self.own, ['git', 'merge', '--no-edit', 'origin/developer'])
        self.assertIn('merge.aiwp-index.driver is not configured', str(caught.exception))
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), head)

    def test_a_merge_with_the_driver_runs_and_checks_the_changed_index(self):
        """With the driver configured the merge runs; an index it brought that fails index.py check is refused
        after it, the merge standing."""
        git(self.own, 'config', 'merge.aiwp-index.driver', 'false')
        self.change_developer('data/requests/index.json', 'not json\n')
        head = git(self.own, 'rev-parse', 'HEAD')
        with self.assertRaises(common.Refused) as caught:
            self.run_in(self.own, ['git', 'merge', '--no-edit', '-m', 'merge developer', 'origin/developer'])
        self.assertIn('index check failed after the merge', str(caught.exception))
        self.assertNotEqual(git(self.own, 'rev-parse', 'HEAD'), head)

    def test_a_merge_with_no_index_change_runs(self):
        """A merge that brings no index runs through the record and returns its exit code."""
        self.change_developer('README.md', '# billing-api v2\n')
        code, _, _ = self.run_in(self.own, ['git', 'merge', '--no-edit', 'origin/developer'])
        self.assertEqual(code, 0)
        with open(os.path.join(self.own, 'README.md'), encoding='utf-8') as handle:
            self.assertEqual(handle.read(), '# billing-api v2\n')
        self.assertEqual(len(self.steps()), 1)

    def test_merge_revs(self):
        """The revisions of a merge leave out its options and the value of -m or --message."""
        self.assertEqual(run.merge_revs(['--no-edit', '-m', 'x', 'origin/developer']), ['origin/developer'])
        self.assertEqual(run.merge_revs(['--message', 'x', '-mfoo', 'a', 'b']), ['a', 'b'])
```

### `workspace/scripts/tests/workbranch/test_settings.py` (45 linhas)

```python
"""Tests of workbranch.settings: the language of a settings file carried into a path, judged by real git (the file
git-ignored there or not). Invented data only (billing-api)."""

import json
import os

import helpers
from helpers import git
from workbranch import settings

RELATIVE = '.claude/settings.local.json'


class CopyLanguageTest(helpers.RepoCase):
    """copy_language into a repository that ignores the file, and into one that does not."""

    def setUp(self):
        """A source settings file with a language and a repository."""
        super().setUp()
        self.source = os.path.join(self.base, 'root-settings.json')
        with open(self.source, 'w', encoding='utf-8') as handle:
            json.dump({'language': 'pt-BR', 'model': 'x'}, handle)
        self.path, _ = self.repo()
        # Only the repository's own rules judge the file: no excludes file of the machine's git.
        git(self.path, 'config', 'core.excludesFile', os.devnull)

    def test_into_a_path_that_ignores_the_file(self):
        """Written alone (the source's other keys stay there), kept with the path's own keys, never replaced."""
        with open(os.path.join(self.path, '.gitignore'), 'w', encoding='utf-8') as handle:
            handle.write(f'{RELATIVE}\n')
        line = settings.copy_language(self.source, self.path, RELATIVE, label='.claude/settings.local.json')
        self.assertEqual(line, 'language: pt-BR (from the root .claude/settings.local.json)')
        target = os.path.join(self.path, RELATIVE)
        self.assertEqual(settings.read_object(target), {'language': 'pt-BR'})
        self.assertEqual(git(self.path, 'status', '--porcelain'), '?? .gitignore')
        with open(target, 'w', encoding='utf-8') as handle:
            json.dump({'language': 'es', 'other': 1}, handle)
        self.assertIsNone(settings.copy_language(self.source, self.path, RELATIVE))
        self.assertEqual(settings.read_object(target), {'language': 'es', 'other': 1})

    def test_into_a_path_that_would_commit_it(self):
        """Not ignored there: nothing written, an attention line."""
        line = settings.copy_language(self.source, self.path, RELATIVE)
        self.assertIn('git does not ignore', line)
        self.assertFalse(os.path.exists(os.path.join(self.path, RELATIVE)))
```

### `workspace/scripts/tests/workbranch/test_transition.py` (531 linhas)

```python
"""Tests of workbranch.transition: the commit of a move of the index and its push, in both layouts: the data root a
folder of the repository (MaintenanceLayoutTest) and the data root the repository itself (ProductLayoutTest). The
cases are the transition scenarios of the base (tests/test-caw-work.sh: start, moved, rolled back). Invented data only
(billing-api)."""

import json
import os
import stat
import subprocess
import sys

import helpers
from helpers import git
from workbranch import common, transition

NOW = '2026-12-06T10:00:00Z'


class TransitionCases:
    """The scenarios, run by each layout; DATA is the data root relative to the repository."""

    DATA = None

    def setUp(self):
        """A repository on developer with a bare origin, whose data root holds the requests sample and other in
        to-do, committed and pushed."""
        super().setUp()
        self.src, self.origin = self.repo()
        self.data = self.src if self.DATA == '.' else os.path.join(self.src, self.DATA)
        self.prefix = '' if self.DATA == '.' else self.DATA + '/'
        for name in ('sample', 'other'):
            path = os.path.join(self.data, 'requests', 'to-do', f'{name}.md')
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8') as handle:
                handle.write(f'# {name} of billing-api\n')
            self.ix('add', 'request', name, f'summary=The {name} request', 'ready=true')
        git(self.src, 'add', '-A')
        git(self.src, 'commit', '-q', '-m', 'requests')
        git(self.src, 'push', '-q', 'origin', 'developer')
        self.said = []

    def ix(self, *args, root=None):
        """Runs index.py on the data root (or root) with a fixed clock; returns its CompletedProcess."""
        return subprocess.run(
            [sys.executable, '-I', '-B', helpers.INDEX_PY, '--root', root or self.data, *args],
            capture_output=True,
            text=True,
            check=False,
            env=dict(os.environ, AIWP_INDEX_NOW=NOW),
        )

    def status_of(self, root, name):
        """The status of request:name in the index of a data root."""
        done = self.ix('show', f'request:{name}', '--json', root=root)
        return json.loads(done.stdout)['item']['status']

    def remote_status(self, name):
        """The status of request:name in the index of origin's developer."""
        text = git(self.origin, 'show', f'developer:{self.prefix}requests/index.json')
        return next(i['status'] for i in json.loads(text)['items'] if i['name'] == name)

    def remote(self):
        """The sha of developer on origin."""
        return git(self.origin, 'rev-parse', 'developer')

    def start(self, name='sample'):
        """The operation of start: request:name moved to doing by index.py."""

        def operation(move):
            """Moves the request to doing and names the shape of its commit."""
            move.items = [f'request:{name}']
            done = self.ix('move', f'request:{name}', 'doing')
            if done.returncode != 0:
                raise common.Refused(done.stderr.strip())
            move.shape = [f'request:{name}', '--to', 'doing']

        return operation

    def in_to_do(self, name='sample'):
        """The checks of start: request:name in to-do in the remote's index."""

        def checks(copy):
            """The problems read on the copy of the remote's data root."""
            status = self.status_of(copy, name)
            return [] if status == 'to-do' else [f'request:{name} is in {status} on the remote']

        return checks

    def run_start(self, name='sample', **kwargs):
        """transition.commit of the start of request:name, the attention lines into self.said."""
        kwargs.setdefault('checks', self.in_to_do(name))
        return transition.commit(
            self.src,
            self.DATA,
            'developer',
            'origin',
            f'chore(requests): start {name}',
            self.start(name),
            helpers.INDEX_PY,
            say=self.said.append,
            **kwargs,
        )

    def hook_file(self, name, text):
        """Writes an executable git hook of the repository."""
        path = os.path.join(self.src, '.git', 'hooks', name)
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(text)
        os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR)

    def other_merge(self):
        """A merge commit on developer of the repository, not on origin, as another operation makes; nothing moves."""
        side = git(self.src, 'commit-tree', 'HEAD^{tree}', '-p', 'HEAD', '-m', 'feature of another session')
        return git(self.src, 'commit-tree', 'HEAD^{tree}', '-p', 'HEAD', '-p', side, '-m', 'Merge feature')

    def assert_unchanged(self, remote, head):
        """origin's developer and the repository's HEAD where they were, the request in to-do, the repository clean."""
        self.assertEqual(self.remote(), remote)
        self.assertEqual(git(self.src, 'rev-parse', 'HEAD'), head)
        self.assertEqual(self.remote_status('sample'), 'to-do')
        self.assertTrue(os.path.isfile(os.path.join(self.data, 'requests', 'to-do', 'sample.md')))
        self.assertFalse(os.path.exists(os.path.join(self.data, 'requests', 'doing')))

    def test_start_commits_the_move_and_pushes(self):
        """One commit on origin's developer: the rename and the index, the body and the marker; then a second start
        is refused by its checks."""
        before = self.remote()
        got = self.run_start(body='- in progress on the branch feat/invoice-total', agent_marker=True)
        self.assertEqual(got['sha'], self.remote())
        self.assertEqual(got['title'], 'chore(requests): start sample')
        self.assertFalse(got['redone'])
        self.assertEqual(git(self.origin, 'rev-parse', 'developer^'), before)
        changes = git(self.origin, 'diff', '--name-status', '-M100%', 'developer^', 'developer').splitlines()
        self.assertEqual(
            sorted(changes),
            [
                f'M\t{self.prefix}requests/index.json',
                f'R100\t{self.prefix}requests/to-do/sample.md\t{self.prefix}requests/doing/sample.md',
            ],
        )
        message = git(self.origin, 'log', '-1', '--format=%B', 'developer')
        self.assertTrue(message.startswith('chore(requests): start sample\n\n- in progress on the branch'))
        self.assertTrue(message.endswith('\n\n' + transition.MARKER))
        self.assertEqual(self.remote_status('sample'), 'doing')
        self.assertEqual(self.remote_status('other'), 'to-do')
        self.assertEqual(git(self.src, 'rev-parse', 'developer'), self.remote())
        self.assertEqual(git(self.src, 'status', '--porcelain'), '')
        with self.assertRaises(common.Refused) as caught:
            self.run_start()
        self.assertIn('request:sample is in doing on the remote', str(caught.exception))
        self.assertIn('nothing was committed or pushed', str(caught.exception))

    def test_no_marker_without_an_agent(self):
        """agent_marker false: the message is the title alone."""
        self.run_start()
        self.assertEqual(git(self.origin, 'log', '-1', '--format=%B', 'developer'), 'chore(requests): start sample')

    def test_nothing_to_move(self):
        """An operation that finds nothing to move: None, nothing committed or pushed."""
        before, head = self.remote(), git(self.src, 'rev-parse', 'HEAD')

        def nothing(move):
            """Finds nothing to move."""
            move.nothing = True

        got = transition.commit(
            self.src, self.DATA, 'developer', 'origin', 'chore(archive): archive', nothing, helpers.INDEX_PY
        )
        self.assertIsNone(got)
        self.assert_unchanged(before, head)

    def test_a_check_problem_refuses(self):
        """A problem of the caller's checks: refused with it, nothing changed."""
        before, head = self.remote(), git(self.src, 'rev-parse', 'HEAD')
        with self.assertRaises(common.Refused) as caught:
            self.run_start(checks=lambda copy: ['not eligible: request:sample'])
        self.assertIn('not eligible: request:sample', str(caught.exception))
        self.assert_unchanged(before, head)

    def test_the_repository_refused(self):
        """A file not committed (kept), a local commit, another branch: refused, nothing changed."""
        before, head = self.remote(), git(self.src, 'rev-parse', 'HEAD')
        loose = os.path.join(self.src, 'loose.txt')
        with open(loose, 'w', encoding='utf-8') as handle:
            handle.write('x\n')
        with self.assertRaises(common.Refused) as caught:
            self.run_start()
        self.assertIn('1 file(s) not committed in the repository', str(caught.exception))
        self.assertTrue(os.path.isfile(loose))
        self.assert_unchanged(before, head)
        os.remove(loose)
        head = self.commit(self.src, 'local.txt', 'x\n', 'chore: local')
        with self.assertRaises(common.Refused) as caught:
            self.run_start()
        self.assertIn('developer has 1 commit(s) not on origin/developer', str(caught.exception))
        self.assert_unchanged(before, head)
        git(self.src, 'switch', '-q', '-c', 'feat/elsewhere')
        with self.assertRaises(common.Refused) as caught:
            self.run_start()
        self.assertIn('the repository is on feat/elsewhere, not developer', str(caught.exception))

    def test_the_operation_refused(self):
        """The index script refuses the move: rolled back, nothing committed or pushed."""
        before, head = self.remote(), git(self.src, 'rev-parse', 'HEAD')
        with self.assertRaises(common.Refused) as caught:
            self.run_start('missing', checks=None)
        self.assertIn('was refused by the operation: rolled back', str(caught.exception))
        self.assert_unchanged(before, head)
        self.assertEqual(git(self.src, 'status', '--porcelain'), '')

    def test_a_commit_besides_the_move_is_rolled_back(self):
        """A pre-commit hook that slips another file in: refused by shape, rolled back, nothing pushed."""
        before, head = self.remote(), git(self.src, 'rev-parse', 'HEAD')
        self.hook_file('pre-commit', '#!/usr/bin/env bash\nprintf "extra\\n" >extra.txt\ngit add extra.txt\n')
        with self.assertRaises(common.Refused) as caught:
            self.run_start()
        message = str(caught.exception)
        self.assertIn('the commit is not only chore(requests): start sample: rolled back, nothing was pushed', message)
        self.assertIn('FAIL shape: extra.txt: changed by the commit, and not a file of this operation', message)
        self.assert_unchanged(before, head)
        self.assertEqual(git(self.src, 'status', '--porcelain'), '')
        self.assertFalse(os.path.exists(os.path.join(self.src, 'extra.txt')))

    def test_a_hook_that_changes_the_moved_file_is_rolled_back(self):
        """A pre-commit hook that changes and stages the file of the move: no longer a pure rename, refused by shape,
        and rolled back in the index too (the hook's bytes staged there are the operation's path): clean."""
        before, head = self.remote(), git(self.src, 'rev-parse', 'HEAD')
        moved = os.path.relpath(os.path.join(self.data, 'requests', 'doing', 'sample.md'), self.src)
        self.hook_file('pre-commit', f'#!/usr/bin/env bash\nprintf "changed\\n" >>{moved}\ngit add {moved}\n')
        with self.assertRaises(common.Refused) as caught:
            self.run_start()
        self.assertIn('is not a pure rename: its content changed', str(caught.exception))
        self.assert_unchanged(before, head)
        self.assertEqual(git(self.src, 'status', '--porcelain'), '')

    def pre_push_moving(self, always):
        """A pre-push hook that pushes another commit to origin's developer first: once, or every time."""
        other = os.path.join(self.base, 'other')
        git(self.base, 'clone', '-q', self.origin, other)
        git(other, 'switch', '-q', 'developer')
        flag = os.path.join(self.base, 'moved.flag')
        once = '' if always else f'[ -e "{flag}" ] && exit 0\n'
        self.hook_file(
            'pre-push',
            '#!/usr/bin/env bash\nunset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE\n'
            f'{once}touch "{flag}"\n'
            f'git -C "{other}" fetch -q origin\n'
            f'git -C "{other}" reset -q --hard origin/developer\n'
            f'git -C "{other}" commit -q --allow-empty -m "moved elsewhere"\n'
            f'git -C "{other}" push -q origin HEAD:refs/heads/developer\n',
        )

    def test_the_remote_moved_once_made_again(self):
        """origin's developer moved during the push: fast-forwarded, made again once, pushed on top."""
        self.pre_push_moving(always=False)
        got = self.run_start()
        self.assertTrue(got['redone'])
        self.assertIn(
            'origin/developer moved during the push: developer fast-forwarded to it; checking and committing again, '
            'once',
            self.said,
        )
        self.assertEqual(self.remote(), got['sha'])
        self.assertEqual(git(self.origin, 'log', '-1', '--format=%s', 'developer^'), 'moved elsewhere')
        self.assertEqual(self.remote_status('sample'), 'doing')
        self.assertEqual(git(self.src, 'rev-parse', 'developer'), self.remote())

    def test_the_remote_moved_twice_refused(self):
        """Moved again on the second push: refused, rolled back, nothing of the start anywhere."""
        self.pre_push_moving(always=True)
        with self.assertRaises(common.Refused) as caught:
            self.run_start()
        self.assertIn(
            'origin/developer moved again during the push: rolled back; nothing was pushed', str(caught.exception)
        )
        moved = self.remote()
        self.assertEqual(git(self.origin, 'log', '-1', '--format=%s', 'developer'), 'moved elsewhere')
        self.assertEqual(self.remote_status('sample'), 'to-do')
        self.assertEqual(git(self.src, 'rev-list', f'{moved}..HEAD'), '')
        self.assertTrue(os.path.isfile(os.path.join(self.data, 'requests', 'to-do', 'sample.md')))
        self.assertEqual(git(self.src, 'status', '--porcelain'), '')

    def test_moved_before_the_commit(self):
        """HEAD moved by another operation after the checks, or after the move was written: refused, the other
        commit kept, only the operation's files undone, a file it did not write named and kept."""
        before, dev = self.remote(), git(self.src, 'rev-parse', 'HEAD')
        x = self.other_merge()
        with self.assertRaises(common.Refused) as caught:
            self.run_start(hook=lambda m: m == 'AFTER_CHECKS' and git(self.src, 'merge', '-q', '--ff-only', x))
        self.assertIn('another operation is moving the repository', str(caught.exception))
        self.assertEqual(git(self.src, 'rev-parse', 'developer'), x)
        git(self.src, 'reset', '-q', '--hard', dev)
        notes = os.path.join(self.data, 'requests', 'to-do', 'notes-of-another.md')

        def moving(moment):
            """After the operation: developer fast-forwarded and a file of another written."""
            if moment == 'AFTER_OPERATION':
                git(self.src, 'merge', '-q', '--ff-only', x)
                with open(notes, 'w', encoding='utf-8') as handle:
                    handle.write('notes\n')

        with self.assertRaises(common.Refused) as caught:
            self.run_start(hook=moving)
        self.assertIn('rolled back; nothing was committed or pushed', str(caught.exception))
        self.assertEqual(self.remote(), before)
        self.assertEqual(git(self.src, 'rev-parse', 'developer'), x)
        self.assertTrue(any('only the files of this operation' in line for line in self.said))
        self.assertIn(f'  {self.prefix}requests/to-do/notes-of-another.md', self.said)
        self.assertTrue(os.path.isfile(os.path.join(self.data, 'requests', 'to-do', 'sample.md')))
        self.assertFalse(os.path.exists(os.path.join(self.data, 'requests', 'doing')))
        self.assertEqual(self.status_of(self.data, 'sample'), 'to-do')
        self.assertEqual(
            git(self.src, 'status', '--porcelain', '-uall'), f'?? {self.prefix}requests/to-do/notes-of-another.md'
        )

    def test_moved_at_the_commit_undoes_only_its_commit(self):
        """HEAD moved right before the commit: the commit made on the other is undone, the other kept."""
        before = self.remote()
        x = self.other_merge()
        with self.assertRaises(common.Refused) as caught:
            self.run_start(hook=lambda m: m == 'BEFORE_COMMIT' and git(self.src, 'merge', '-q', '--ff-only', x))
        message = str(caught.exception)
        self.assertIn('its commit was undone; nothing was pushed', message)
        self.assertIn(f'the commit was made on {x[:12]}, not on origin/developer', message)
        self.assertEqual(self.remote(), before)
        self.assertEqual(git(self.src, 'rev-parse', 'developer'), x)
        self.assertEqual(git(self.src, 'status', '--porcelain'), '')

    def test_the_push_sends_only_its_commit(self):
        """A commit landing on developer during the push: only the operation's commit is pushed, the other stays."""
        before = self.remote()

        def landing(moment):
            """At the push: another commit on top of developer."""
            if moment == 'AT_PUSH':
                top = git(self.src, 'commit-tree', 'HEAD^{tree}', '-p', 'HEAD', '-m', 'landed during the push')
                git(self.src, 'update-ref', 'refs/heads/developer', top)

        got = self.run_start(hook=landing)
        self.assertEqual(self.remote(), got['sha'])
        self.assertEqual(git(self.origin, 'rev-parse', 'developer^'), before)
        self.assertEqual(git(self.src, 'log', '-1', '--format=%s', 'developer'), 'landed during the push')
        self.assertTrue(any('moved during the push (another operation)' in line for line in self.said))

    def person_edits(self):
        """The person's uncommitted work, unrelated to the move: a rule file of the data root (committed and pushed
        first) and README.md edited, a new draft under the data root and a loose file outside it (beside it in the
        product layout) never added. Returns {path: bytes} of the four."""
        self.commit(self.src, f'{self.prefix}my-rules/billing.md', '# billing rules\n', 'chore: rules')
        git(self.src, 'push', '-q', 'origin', 'developer')
        edits = {
            f'{self.prefix}my-rules/billing.md': b'# billing rules\nedited by the person\n',
            'README.md': b'# billing-api\nedited by the person\n',
            f'{self.prefix}my-rules/draft.md': b'# a draft\n',
            'loose.txt': b'loose\n',
        }
        for path, text in edits.items():
            with open(os.path.join(self.src, path), 'wb') as handle:
                handle.write(text)
        return edits

    def assert_kept(self, edits):
        """Each of the person's files byte for byte as it was, still uncommitted: the edited ones modified and not
        staged, the new ones untracked."""
        status = transition.status_map(self.src)
        for path, text in edits.items():
            with open(os.path.join(self.src, path), 'rb') as handle:
                self.assertEqual(handle.read(), text, path)
            self.assertEqual(status.get(path), '??' if path.endswith(('draft.md', 'loose.txt')) else ' M', path)
        self.assertEqual(git(self.src, 'cat-file', '-p', f'HEAD:{self.prefix}my-rules/billing.md'), '# billing rules')

    def test_own_keeps_the_person_files_on_the_happy_path(self):
        """clean='own': the move is committed and pushed alone; the person's files stay as they were, uncommitted."""
        edits = self.person_edits()
        before = self.remote()
        got = self.run_start(clean='own')
        self.assertEqual(self.remote(), got['sha'])
        self.assertEqual(git(self.origin, 'rev-parse', 'developer^'), before)
        changes = git(self.origin, 'diff', '--name-status', '-M100%', 'developer^', 'developer').splitlines()
        self.assertEqual(
            sorted(changes),
            [
                f'M\t{self.prefix}requests/index.json',
                f'R100\t{self.prefix}requests/to-do/sample.md\t{self.prefix}requests/doing/sample.md',
            ],
        )
        self.assert_kept(edits)

    def test_own_keeps_the_person_files_on_a_refusal(self):
        """clean='own': a check refusal, the shape rollback and the moved-twice rollback leave the person's files."""
        edits = self.person_edits()
        before, head = self.remote(), git(self.src, 'rev-parse', 'HEAD')
        with self.assertRaises(common.Refused):
            self.run_start(clean='own', checks=lambda copy: ['not eligible: request:sample'])
        self.assert_unchanged(before, head)
        self.assert_kept(edits)
        self.hook_file('pre-commit', '#!/usr/bin/env bash\nprintf "extra\\n" >extra.txt\ngit add extra.txt\n')
        with self.assertRaises(common.Refused) as caught:
            self.run_start(clean='own')
        self.assertIn('FAIL shape: extra.txt', str(caught.exception))
        self.assert_unchanged(before, head)
        self.assert_kept(edits)
        self.assertFalse(os.path.exists(os.path.join(self.src, 'extra.txt')))
        os.remove(os.path.join(self.src, '.git', 'hooks', 'pre-commit'))
        self.pre_push_moving(always=True)
        with self.assertRaises(common.Refused) as caught:
            self.run_start(clean='own')
        self.assertIn('moved again during the push: rolled back', str(caught.exception))
        self.assertEqual(git(self.src, 'rev-list', f'{self.remote()}..HEAD'), '')
        self.assertEqual(self.remote_status('sample'), 'to-do')
        self.assertTrue(os.path.isfile(os.path.join(self.data, 'requests', 'to-do', 'sample.md')))
        self.assert_kept(edits)

    def test_own_refuses_a_dirty_index_and_keeps_it(self):
        """clean='own': an index.json edited by hand is refused before the operation, the edit kept."""
        before, head = self.remote(), git(self.src, 'rev-parse', 'HEAD')
        index = os.path.join(self.data, 'requests', 'index.json')
        with open(index, 'ab') as handle:
            handle.write(b'\n')
        with open(index, 'rb') as handle:
            edited = handle.read()
        with self.assertRaises(common.Refused) as caught:
            self.run_start(clean='own')
        self.assertIn(f'{self.prefix}requests/index.json has changes not committed', str(caught.exception))
        self.assert_unchanged(before, head)
        with open(index, 'rb') as handle:
            self.assertEqual(handle.read(), edited)

    def test_own_refuses_a_dirty_item_and_keeps_it(self):
        """clean='own': the request's own file edited by hand: refused after the operation, its move undone and the
        person's version back where it was, nothing committed."""
        before, head = self.remote(), git(self.src, 'rev-parse', 'HEAD')
        path = os.path.join(self.data, 'requests', 'to-do', 'sample.md')
        with open(path, 'ab') as handle:
            handle.write(b'edited by the person\n')
        with open(path, 'rb') as handle:
            edited = handle.read()
        with self.assertRaises(common.Refused) as caught:
            self.run_start(clean='own')
        self.assertIn('files of this move had changes not committed', str(caught.exception))
        self.assertIn(f'{self.prefix}requests/to-do/sample.md', str(caught.exception))
        self.assert_unchanged(before, head)
        with open(path, 'rb') as handle:
            self.assertEqual(handle.read(), edited)
        self.assertEqual(self.status_of(self.data, 'sample'), 'to-do')
        self.assertEqual(transition.status_map(self.src), {f'{self.prefix}requests/to-do/sample.md': ' M'})

    def test_repo_refuses_the_person_files(self):
        """clean='repo' (the default): the person's uncommitted files refuse it, and stay as they were."""
        edits = self.person_edits()
        before, head = self.remote(), git(self.src, 'rev-parse', 'HEAD')
        with self.assertRaises(common.Refused) as caught:
            self.run_start()
        self.assertIn('4 file(s) not committed in the repository', str(caught.exception))
        self.assert_unchanged(before, head)
        self.assert_kept(edits)
        with self.assertRaises(common.Usage):
            self.run_start(clean='none')

    def test_a_wrong_place_is_usage(self):
        """A data root outside the repository, or a repository that is no top: usage."""
        with self.assertRaises(common.Usage):
            transition.commit(self.src, self.base, 'developer', 'origin', 't', self.start(), helpers.INDEX_PY)
        os.makedirs(os.path.join(self.src, 'sub'), exist_ok=True)
        with self.assertRaises(common.Usage):
            transition.commit(
                os.path.join(self.src, 'sub'), '.', 'developer', 'origin', 't', self.start(), helpers.INDEX_PY
            )

    def test_on_head_commits_on_the_tip_and_never_pushes(self):
        """on='head': a local commit nobody pushed stays under the move, made on the tip of developer with no fetch;
        nothing reaches origin, and the caller gets pushed False."""
        before = self.remote()
        local = self.commit(self.src, 'notes/local.txt', 'local work\n', 'docs: local notes')
        got = self.run_start(on='head')
        self.assertFalse(got['pushed'])
        self.assertEqual(git(self.src, 'rev-parse', 'developer'), got['sha'])
        self.assertEqual(git(self.src, 'rev-parse', f'{got["sha"]}^'), local)
        self.assertEqual(self.remote(), before)
        self.assertEqual(self.remote_status('sample'), 'to-do')
        self.assertEqual(self.status_of(self.data, 'sample'), 'doing')
        with self.assertRaises(common.Usage):
            self.run_start(on='elsewhere')

    def test_edited_paths_belong_to_the_move(self):
        """edited: the request's own file changed before the move is committed with it (its shape --edited); without
        edited the same change is refused and kept."""
        path = os.path.join(self.data, 'requests', 'to-do', 'sample.md')
        with open(path, 'a', encoding='utf-8') as handle:
            handle.write('\n## Execution\n\n- merged\n')
        before, head = self.remote(), git(self.src, 'rev-parse', 'HEAD')

        def edited_start(move):
            """The start of request:sample, its shape allowing the content to change."""
            self.start()(move)
            move.shape.append('--edited')

        def run(**kwargs):
            """transition.commit of the edited start, clean='own'."""
            return transition.commit(self.src, self.DATA, 'developer', 'origin', 'chore(requests): start sample',
                                     edited_start, helpers.INDEX_PY, say=self.said.append, clean='own',
                                     **kwargs)  # fmt: skip

        with self.assertRaises(common.Refused) as caught:
            run()
        self.assertIn('files of this move had changes not committed', str(caught.exception))
        self.assertEqual((self.remote(), git(self.src, 'rev-parse', 'HEAD')), (before, head))
        got = run(edited=[f'{self.prefix}requests/to-do/sample.md'])
        self.assertEqual(self.remote(), got['sha'])
        text = git(self.origin, 'show', f'developer:{self.prefix}requests/doing/sample.md')
        self.assertTrue(text.endswith('- merged'), text)

    def test_shape_line_says_what_index_shape_printed(self):
        """shape_line: the line of index.py shape is said once the commit passed it; by default it is not."""
        got = self.run_start(shape_line=True)
        self.assertEqual(self.said, [f'shape: ok {got["sha"][:12]} (request:sample)'])
        self.said.clear()
        self.run_start('other')
        self.assertEqual(self.said, [])


class MaintenanceLayoutTest(TransitionCases, helpers.RepoCase):
    """The data root a folder of the repository it is committed in."""

    DATA = 'maintainers'


class ProductLayoutTest(TransitionCases, helpers.RepoCase):
    """The data root the repository itself."""

    DATA = '.'
```

### `workspace/scripts/workbranch/__init__.py` (17 linhas)

```python
"""The work branch: a branch of a repository checked out at a path, whose rules the git flow gives.

One module per responsibility, each taking what it works on as parameters (a path, a repository, a remote, a branch,
a file, a data root) and knowing no place: from its own folder it finds only its own code, so the package runs
copied anywhere, imported as `workbranch` once its parent folder is on sys.path.

- common: git calls, the errors and their exit codes.
- record: the record of a work branch in its path's own git configuration (branch.<name>.*).
- place: the judge of place: which work branch a path belongs to and whether a command line stays in it.
- life: open, resume, status, close, discard and start over.
- hooks: the git hooks of a work branch path and what each one does.
- leave: what may not leave the machine in a push.
- push: the push of a work branch, never forced.
- run: a command run in a work branch path through the execution record.
- link: the request a work records.
- transition: the commit of a move of the index in the repository that holds the data root.
"""
```

### `workspace/scripts/workbranch/common.py` (93 linhas)

```python
"""Git calls and the errors of the work branch libraries, shared by every module of the package."""

import os
import re
import subprocess
import sys

EXIT_OK, EXIT_REFUSED, EXIT_USAGE = 0, 1, 2
ZERO = re.compile(r'^0+$')
# A git call that would wait on a terminal (a credential, an editor) never does: it fails instead.
GIT_ENV = {'GIT_TERMINAL_PROMPT': '0', 'GIT_EDITOR': 'false', 'GIT_SEQUENCE_EDITOR': 'false'}


class Refused(Exception):
    """A check that failed: the operation stops, nothing more is done, exit 1."""


class Usage(Exception):
    """A call given the wrong arguments, exit 2."""


def git(path, *args, check=True, timeout=120, env=None, stdin=None):
    """Runs git -C <path> <args> and returns its CompletedProcess (text, stdout and stderr captured). check: a
    non-zero exit raises Refused with git's own message. timeout: seconds, a hung call raising Refused."""
    full = dict(os.environ, **GIT_ENV, **(env or {}))
    try:
        done = subprocess.run(
            ['git', '-C', path, *args],
            capture_output=True,
            text=True,
            timeout=timeout,
            env=full,
            input=stdin,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise Refused(f'git {" ".join(args)} did not end in {timeout}s') from exc
    if check and done.returncode != 0:
        message = (done.stderr or done.stdout).strip() or f'exit {done.returncode}'
        raise Refused(f'git {" ".join(args)}: {message}')
    return done


def out(path, *args, **kwargs):
    """The stdout of a git call, stripped."""
    return git(path, *args, **kwargs).stdout.strip()


def rev(path, ref):
    """The sha a ref names in the repository at path, or None when it names nothing."""
    done = git(path, 'rev-parse', '-q', '--verify', f'{ref}^{{commit}}', check=False)
    if done.returncode != 0:
        return None
    return done.stdout.strip() or None


def is_ancestor(path, older, newer):
    """Whether the commit older is reachable from newer (git merge-base --is-ancestor)."""
    return git(path, 'merge-base', '--is-ancestor', older, newer, check=False).returncode == 0


def physical(path):
    """The physical path of a folder (symlinks resolved), or None when it is no folder."""
    real = os.path.realpath(path)
    return real if os.path.isdir(real) else None


def inside(child, parent):
    """Whether the physical path child is parent itself or lies under it (both resolved, never by prefix only)."""
    child, parent = os.path.realpath(child), os.path.realpath(parent)
    return child == parent or child.startswith(parent.rstrip(os.sep) + os.sep)


def flow(git_flow, *args, timeout=120):
    """Asks the git flow (python3 -I -B <git_flow> <args>, git_flow the path of git-flow.py given by the caller).
    Returns (exit code, stdout stripped, the reason: stderr less its "refused: " or "error: " prefix); a flow that
    cannot run is exit 1 with the reason."""
    try:
        done = subprocess.run(
            [sys.executable, '-I', '-B', git_flow, *args],
            capture_output=True,
            text=True,
            timeout=timeout,
            stdin=subprocess.DEVNULL,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return EXIT_REFUSED, '', f'the git flow could not run: {error}'
    reason = done.stderr.strip()
    for prefix in ('refused: ', 'error: '):
        if reason.startswith(prefix):
            reason = reason[len(prefix) :]
    return done.returncode, done.stdout.strip(), reason or f'git-flow.py exit {done.returncode}'
```

### `workspace/scripts/workbranch/hooks.py` (155 linhas)

```python
"""The git hooks of a work branch path and what each one does.

install writes pre-commit, post-commit, post-merge, post-rewrite and pre-push into the path's own <git dir>/hooks as
one-line bash scripts that exec a command the caller gives (an argv) with the hook name, the path
($(git rev-parse --show-toplevel)) and git's own arguments, and points core.hooksPath of the path's own
configuration file there, so a hooks path set elsewhere is never used. That command calls the handlers below.

The handlers take locks as a parameter: whether the flow locks of a session apply is the caller's decision, never
tested here. The force refusal and the checks of what leaves hold with or without them.
"""

import os
import shlex

from . import common, leave, push, record

HOOKS = {
    'pre-commit': 'the commit lock of the git flow',
    'post-commit': 'pushes the work branch after each commit',
    'post-merge': 'pushes the work branch after a merge or a pull',
    'post-rewrite': 'pushes the work branch at the end of a rebase',
    'pre-push': 'refuses a force and, in a session, any ref but the own branch; checks what leaves',
}


def install(path, command):
    """Writes the hooks of the work branch path, each exec'ing command (an argv list) with the hook name, the path and
    git's arguments, and sets core.hooksPath of the path's own configuration file to that folder. Returns the folder.
    Raises common.Usage for an empty command, common.Refused when the path is no repository."""
    if not command or not all(isinstance(part, str) and part for part in command):
        raise common.Usage('the hook command is a non-empty argv list')
    gitdir = common.out(path, 'rev-parse', '--absolute-git-dir', check=False)
    if not gitdir or not os.path.isabs(gitdir):
        # Never a folder resolved against the current directory: the hooks go only inside the path's own git dir.
        raise common.Refused(f'{path} is no repository: no git dir for its hooks')
    folder = os.path.join(gitdir, 'hooks')
    os.makedirs(folder, exist_ok=True)
    quoted = ' '.join(shlex.quote(part) for part in command)
    for name, what in HOOKS.items():
        target = os.path.join(folder, name)
        with open(target, 'w', encoding='utf-8') as handle:
            handle.write(f'#!/usr/bin/env bash\n# Written by workbranch.hooks.install: {what}.\n'
                         f'exec {quoted} {name} "$(git rev-parse --show-toplevel)" "$@"\n')  # fmt: skip
        os.chmod(target, 0o755)
    # The path's own configuration file, by its path and from outside any repository (as lib/flow-hooks.sh does):
    # only ever the value <git dir>/hooks.
    config = os.path.join(gitdir, 'config')
    if common.out(os.sep, 'config', '--file', config, '--get-all', 'core.hooksPath', check=False) != folder:
        common.git(os.sep, 'config', '--file', config, '--replace-all', 'core.hooksPath', folder)
    return folder


def rebasing(path):
    """The branch a rebase in progress at path works on (refs/heads/<name>), or None when no rebase runs."""
    for name in ('rebase-merge/head-name', 'rebase-apply/head-name'):
        file = common.out(path, 'rev-parse', '--git-path', name)
        if not os.path.isabs(file):
            file = os.path.join(path, file)
        if os.path.isfile(file):
            with open(file, encoding='utf-8') as handle:
                return handle.readline().strip() or None
    return None


def pre_commit(path, git_flow, locks):
    """The pre-commit hook: with locks, a commit goes only on the path's own branch (a rebase of it, HEAD detached,
    included), and git-flow.py check-commit accepts that branch on the recorded base. Without locks it allows at once.
    Raises common.Refused with the reason."""
    if not locks:
        return
    rec = record.read(path)
    branch = rec['branch']
    if not rec['base']:
        raise common.Refused(f'{branch} records no base: commit in a work branch path made by open')
    current = common.git(path, 'symbolic-ref', '-q', 'HEAD', check=False).stdout.strip() or rebasing(path)
    if current != f'refs/heads/{branch}':
        shown = current[len('refs/heads/') :] if current and current.startswith('refs/heads/') else current
        raise common.Refused(
            f'a commit in this path goes only on {branch}, its own branch, never on {shown or "a detached HEAD"}: '
            f'git switch {branch}; other work is another work branch'
        )
    code, _, why = common.flow(git_flow, 'check-commit', '--repo', path, branch, rec['base'])
    if code != 0:
        raise common.Refused(why)


def post(path, remote, git_flow, rewrite=None):
    """The post-commit, post-merge and post-rewrite hooks (rewrite: post-rewrite's argument, amend or rebase): pushes
    the work branch, skipping the amend's post-rewrite (its post-commit pushed it) and the commits inside a rebase
    (its post-rewrite pushes at the end). Never fails the commit: returns the text of what happened, or None when it
    skipped."""
    if rewrite == 'amend':
        return None
    if common.git(path, 'symbolic-ref', '-q', 'HEAD', check=False).returncode != 0:
        return None
    if rewrite != 'rebase' and rebasing(path):
        return None
    try:
        sha = push.push(path, remote, git_flow)
    except common.Refused as error:
        return str(error)
    return f'pushed {record.branch_of(path)} {sha[:12]}'


def scratch(path, remote):
    """Whether the destination of a push, as git gives it to the pre-push hook, is a scratch destination of the work
    branch path: an absolute path (never a named remote of the path, never a URL) to a folder strictly inside the
    path's own tmp/, symbolic links resolved. A throwaway repository of a test lives there; nothing pushed there
    leaves the machine."""
    if not remote or not os.path.isabs(remote):
        return False
    if remote in common.out(path, 'remote', check=False).split():
        return False
    real = common.physical(remote)
    top = common.physical(path)
    if real is None or top is None:
        return False
    tmp = os.path.join(top, 'tmp')
    return real != tmp and common.inside(real, tmp)


def pre_push(path, remote, lines, git_flow, locks, origin=None):
    """The pre-push hook: lines are git's "<local ref> <local sha> <remote ref> <remote sha>", all read first. Each
    ref is asked to git-flow.py check-push (never a force; with locks, only the own branch), then what leaves is
    judged (leave.check, with the record's checks and scanner). To a scratch destination of the path (scratch) any
    branch passes, a permanent one included; with locks a tag and a ref outside refs/heads/ stay refused, a force is
    always refused, and what leaves is judged with the commits of origin (the path's own remote, when given) counted
    as sent. Raises common.Refused with the reason."""
    lines = [line.split() for line in lines if line.strip()]
    if any(len(parts) != 4 for parts in lines):
        raise common.Refused('a ref line of the push is not "<local ref> <local sha> <remote ref> <remote sha>"')
    try:
        rec = record.read(path)
    except common.Refused:
        if locks:
            raise
        rec = {'branch': '-', 'leave': None, 'scanner': None}
    to_scratch = scratch(path, remote)
    flags = ['--locks'] if locks and not to_scratch else []
    for _, local_sha, remote_ref, remote_sha in lines:
        if locks and to_scratch and not remote_ref.startswith('refs/heads/'):
            what = 'a tag' if remote_ref.startswith('refs/tags/') else 'a ref outside refs/heads/'
            raise common.Refused(f'a work branch path never pushes {what} ({remote_ref}), a scratch destination '
                                 f'included')  # fmt: skip
        code, _, why = common.flow(
            git_flow, 'check-push', '--repo', path, *flags, rec['branch'], remote_ref, remote_sha, local_sha
        )
        if code != 0:
            raise common.Refused(why)
    checks = rec['leave'] if isinstance(rec['leave'], list) else list(leave.CHECKS)
    also = origin if to_scratch and origin and origin != remote else None
    for _, local_sha, _, _ in lines:
        problems = leave.check(path, remote, local_sha, checks, rec['scanner'], also=also)
        if problems:
            raise common.Refused('\n'.join(problems))
```

### `workspace/scripts/workbranch/leave.py` (104 linhas)

```python
"""What may not leave the machine in a push from a work branch path.

What leaves is every commit of the sha pushed that the remote does not have, read with git ls-remote of that remote
(never the local tracking refs, which may be stale or copied from elsewhere). Two checks judge those commits:

- env-files  a commit that adds, changes or renames to a local env file (.env, local.settings.json), merges included.
- secrets    the secret scan: a command (argv) run with the path and the range "<sha> --not <sha>...": exit 0 none,
             1 a secret found, anything else (or no command) the scan did not run, so nothing leaves.
"""

import re
import subprocess

from . import common

CHECKS = ('env-files', 'secrets')
ENV_FILE = re.compile(r'(^|/)(\.env|local\.settings\.json)$')
SCAN_TIMEOUT = 300
LS_REMOTE_TIMEOUT = 60


def remote_known(path, remote):
    """The shas of the branches the remote holds that this path has as commits (git ls-remote <remote>). Raises
    common.Refused when the remote cannot be read."""
    done = common.git(path, 'ls-remote', remote, 'refs/heads/*', check=False, timeout=LS_REMOTE_TIMEOUT)
    if done.returncode != 0:
        raise common.Refused('the remote cannot be read to know what is already there')
    known = []
    for line in done.stdout.splitlines():
        sha = line.split('\t', 1)[0].strip()
        if sha and sha not in known and common.rev(path, sha):
            known.append(sha)
    return known


def env_files(path, revs):
    """The local env files the commits of revs add, change or rename to (merges against each parent), sorted."""
    names = common.out(path, '-c', 'core.quotePath=false', 'log', '--format=', '--name-only', '-m', '--no-renames',
                       '--diff-filter=d', *revs)  # fmt: skip
    return sorted({name for name in names.splitlines() if ENV_FILE.search(name)})


def scan(path, revs, scanner):
    """Runs the secret scan on the range; returns None when it found nothing, else the problem (a secret found, or the
    scan did not run), with what the scanner printed."""
    if not scanner:
        return 'the secret scan did not run: no scanner command was given'
    try:
        done = subprocess.run(
            [*scanner, path, ' '.join(revs)],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=SCAN_TIMEOUT,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return f'the secret scan did not run ({error})'
    said = (done.stdout + done.stderr).strip()
    said = f':\n{said}' if said else ''
    if done.returncode == 0:
        return None
    if done.returncode == 1:
        return f'a secret in the commits that would leave; rewrite the commits not pushed yet without it{said}'
    return f'the secret scan did not run (exit {done.returncode}){said}'


def check(path, remote, local_sha, checks=CHECKS, scanner=None, also=None):
    """Judges what pushing local_sha to remote sends from the work branch path. checks is a subset of CHECKS; scanner
    the argv of the secret scan; also: another remote whose commits count as sent too (they were judged when they
    left; a push to a scratch destination of the path), one that cannot be read only widening what is judged.
    Returns the problems, one text each: empty, it may leave. Raises common.Usage for a check that is not one of
    CHECKS."""
    unknown = [name for name in checks if name not in CHECKS]
    if unknown:
        raise common.Usage(f'not a check of what leaves: {", ".join(unknown)} (one of {", ".join(CHECKS)})')
    if not checks or common.ZERO.match(local_sha):
        return []
    try:
        known = remote_known(path, remote)
    except common.Refused as error:
        return [str(error)]
    if also:
        try:
            known += [sha for sha in remote_known(path, also) if sha not in known]
        except common.Refused:
            pass
    revs = [local_sha, *(['--not', *known] if known else [])]
    done = common.git(path, 'rev-list', '--count', *revs, check=False)
    if done.returncode != 0:
        return [f'the commits of {local_sha[:12]} cannot be read']
    if int(done.stdout.strip() or 0) == 0:
        return []
    problems = []
    if 'env-files' in checks:
        found = env_files(path, revs)
        if found:
            problems.append('these commits carry a local env file: ' + ', '.join(found) +
                            '; rewrite the commits not pushed yet without it')  # fmt: skip
    if 'secrets' in checks:
        problem = scan(path, revs, scanner)
        if problem:
            problems.append(problem)
    return problems
```

### `workspace/scripts/workbranch/life.py` (391 linhas)

```python
"""The life of a work branch path: open (new, or resumed from the remote), status, what closing would lose, the
deletion of its folder, of its merged branch on the remote, and the start over.

Everything it works on is given: the source repository, the remote URL and name, the branch, the path, the kind of
the repository in the git flow, the path of git-flow.py, the hook command, the folder of the env files, the index
merge driver. The type, base and start of a branch are the git flow's (git-flow.py check-create and start); the
naming of the work folder, the request and the transition commits are not here.
"""

import builtins
import json
import os
import shutil
import stat
import subprocess

from . import common, hooks, leave, push, record

FETCH_TIMEOUT = 120
ENV_NAMES = ('.env', 'local.settings.json')
ENV_PRUNE = ('.git', 'node_modules', '.terraform')
# Beside a work folder whose close has begun: the merged branches still to delete on their remotes.
PENDING = '.{name}.closing.json'


def fetch(path, remote):
    """Fetches the remote into the path, pruning the tracking refs of branches it no longer has, so "on the remote"
    means what it has now. Returns whether it worked."""
    return common.git(path, 'fetch', '-q', '--prune', remote, check=False, timeout=FETCH_TIMEOUT).returncode == 0


def off_remote(path, remote):
    """The commits of HEAD and of the local branches that no tracking ref of the remote has."""
    done = common.git(path, 'rev-list', 'HEAD', '--branches', '--not', f'--remotes={remote}', check=False)
    return done.stdout.split() if done.returncode == 0 else []


def copy_env_files(source, path):
    """Copies the local env files of the folder source (.env, local.settings.json: git-ignored, never in a clone) to
    the same relative paths in path, never over a file there, never one of a repository nested in source, never
    following a symbolic link. Returns the relative paths copied."""
    copied = []
    for folder, dirs, files in os.walk(source, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in ENV_PRUNE and not os.path.lexists(os.path.join(folder, d, '.git')))
        for name in sorted(files):
            full = os.path.join(folder, name)
            if name not in ENV_NAMES or os.path.islink(full) or not os.path.isfile(full):
                continue
            rel = os.path.relpath(full, source)
            target = os.path.join(path, rel)
            if os.path.lexists(target):
                continue
            os.makedirs(os.path.dirname(target), exist_ok=True)
            if not common.inside(os.path.dirname(target), path):
                continue
            shutil.copy2(full, target)
            copied.append(rel)
    return copied


def configure_index_driver(path, lib, index_py):
    """Configures the merge driver of the index in the path's own configuration through the product's shell function
    index_driver_configure of lib (lib/index-driver.sh, given), with index_py the path of index.py. Raises
    common.Refused when it fails."""
    script = '. "$1" && index_driver_configure "$2" "$3"'
    done = subprocess.run(
        ['bash', '-c', script, 'bash', lib, path, index_py],
        capture_output=True,
        text=True,
        timeout=60,
        stdin=subprocess.DEVNULL,
        check=False,
    )
    if done.returncode != 0:
        raise common.Refused(f'the merge driver of the index could not be configured: {done.stderr.strip()}')


def open(
    source,
    url,
    branch,
    path,
    *,
    kind,
    git_flow,
    hook_command,
    remote='origin',
    session=None,
    resume=False,
    checks=leave.CHECKS,
    scanner=None,
    env_files_from=None,
    index_driver=None,
    local_start=False,
):
    """Opens the work branch branch at path, a local clone of the repository source whose remote is url (named
    remote), as the git flow decides (git-flow.py check-create --by open and start --kind kind). resume: a branch the
    remote has already is gone on from there (without it, refused). Records base, session, kind, the checks of what
    leaves and the scanner; installs the hooks (hook_command, an argv); copies the env files of env_files_from (a
    folder) and configures the index merge driver (index_driver: (lib/index-driver.sh, index.py)) when given; then
    pushes the branch (a failed first push is an attention line). local_start: when the remote cannot be fetched, the
    branch starts from the local base of source (git-flow.py start --repo source with no remote), with an attention
    line, instead of a refusal; the caller gives it only for a branch that may start from a local branch, never one
    that starts from a version of the remote. Any failure before that push removes what it created and raises
    common.Refused. Returns {'branch', 'base', 'start', 'from', 'resumed', 'pushed', 'lines'}."""
    if os.path.lexists(path):
        raise common.Refused(f'{path} exists already: a work branch is opened in a new path')
    code, _, why = common.flow(git_flow, 'check-create', '--by', 'open', '--kind', kind, branch)
    if code != 0:
        raise (common.Usage if code == common.EXIT_USAGE else common.Refused)(why)
    if common.git(source, 'show-ref', '-q', '--verify', f'refs/tags/{branch}', check=False).returncode == 0:
        raise common.Refused(f'{branch} is the name of a tag')
    parent = os.path.dirname(os.path.abspath(path))
    made_parent = not os.path.isdir(parent)
    os.makedirs(parent, exist_ok=True)
    try:
        result = create(source, url, branch, path, kind, git_flow, hook_command, remote, session, resume, checks,
                        scanner, env_files_from, index_driver, local_start=local_start)  # fmt: skip
    except (common.Refused, common.Usage, OSError, subprocess.SubprocessError) as error:
        remove_folder(path)
        if made_parent:
            try:
                os.rmdir(parent)
            except OSError:
                pass
        raise common.Refused(f'{error}; nothing was created') from error
    result['lines'] += first_push(path, remote, git_flow, branch, result['resumed'])
    result['pushed'] = record.read(path)['pushed'] is not None
    return result


def create(source, url, branch, path, kind, git_flow, hook_command, remote, session, resume, checks, scanner,
           env_files_from, index_driver, *, local_start=False):  # fmt: skip
    """The steps of open before the first push (open removes the path when one fails); local_start: as open's."""
    lines = []
    common.git(os.path.dirname(os.path.abspath(path)), 'clone', '-q', '--local', '-o', remote,
               '-c', f'core.hooksPath={os.path.join(path, ".git", "hooks")}', source, path)  # fmt: skip
    common.git(path, 'remote', 'set-url', remote, url)
    # The tracking refs and tags of a local clone are the source's, not the remote's: dropped, so "on the remote"
    # means what the remote has, and the last version of a permanent branch is read from the remote's tags.
    refs = common.out(path, 'for-each-ref', '--format=%(refname)', f'refs/remotes/{remote}', 'refs/tags')
    if refs:
        common.git(
            path, 'update-ref', '--no-deref', '--stdin', stdin=''.join(f'delete {ref}\n' for ref in refs.splitlines())
        )
    fetched = fetch(path, remote) and common.git(path, 'fetch', '-q', '--tags', remote, check=False,
                                                 timeout=FETCH_TIMEOUT).returncode == 0  # fmt: skip
    if not fetched and not local_start:
        raise common.Refused(f'could not fetch {remote} ({url})')
    held = ''
    if fetched:
        done = common.git(path, 'ls-remote', remote, f'refs/tags/{branch}', f'refs/heads/{branch}', check=False,
                          timeout=60)  # fmt: skip
        if done.returncode != 0:
            raise common.Refused(f'could not read {remote}')
        held = done.stdout
    start_repo, start_remote = (path, remote) if fetched else (source, '')
    code, said, why = common.flow(git_flow, 'start', '--repo', start_repo, '--remote', start_remote, '--kind', kind,
                                  branch)  # fmt: skip
    if code != 0:
        raise common.Refused(why)
    base, start, origin = (said.split() + ['', '', ''])[:3]
    if not fetched:
        lines.append(f'attention: could not fetch {base} from {remote}; the branch starts from the local {base}')
    resumed = False
    if f'refs/tags/{branch}' in held:
        raise common.Refused(f'{branch} is the name of a tag on {remote}')
    if f'refs/heads/{branch}' in held:
        if not resume:
            raise common.Refused(f'{branch} is on {remote} already: choose another slug (or resume it)')
        start = common.rev(path, f'refs/remotes/{remote}/{branch}')
        if start is None:
            raise common.Refused(f'could not fetch {branch} from {remote}')
        resumed, origin = True, 'remote'
    elif resume:
        lines.append(f'attention: {branch} is not on {remote}: it starts from {base}')
    common.git(path, 'switch', '-q', '--no-track', '-c', branch, start)
    others = [n for n in common.out(path, 'for-each-ref', '--format=%(refname:short)', 'refs/heads').splitlines()]
    for name in others:
        if name != branch:
            common.git(path, 'branch', '-q', '-D', name)
    record.write(path, base=base, session=session, kind=kind, leave=list(checks), scanner=scanner, pushed=None)
    hooks.install(path, hook_command)
    if env_files_from:
        lines += [f'copied: {rel}' for rel in copy_env_files(env_files_from, path)]
    if index_driver:
        configure_index_driver(path, *index_driver)
    return {'branch': branch, 'base': base, 'start': start, 'from': origin, 'resumed': resumed, 'pushed': False,
            'lines': lines}  # fmt: skip


def first_push(path, remote, git_flow, branch, resumed):
    """After open: a resumed branch tracks the remote and records its sha as pushed; a new one is pushed. Returns the
    lines to show; a failed push is an attention line, never a failure."""
    if resumed:
        common.git(path, 'branch', '-q', f'--set-upstream-to={remote}/{branch}')
        sha = common.rev(path, 'HEAD')
        record.write(path, pushed=sha)
        return [f'resumed: {branch} from {remote} ({sha[:12]})']
    try:
        push.push(path, remote, git_flow)
    except common.Refused as error:
        return [str(error), f'attention: the first push of {branch} failed (above); the next commit pushes it again']
    if common.rev(path, f'refs/remotes/{remote}/{branch}'):
        common.git(path, 'branch', '-q', f'--set-upstream-to={remote}/{branch}', check=False)
    return [f'pushed: {branch}']


def status(path, remote):
    """The status of the work branch at path: {'branch', 'base', 'ahead' (commits not in <remote>/<base>, None when
    unknown), 'not_pushed', 'uncommitted', 'in_base', 'fetched' (False: as of the last fetch)}."""
    rec = record.read(path)
    branch, base = rec['branch'], rec['base']
    fetched = fetch(path, remote)
    done = common.git(path, 'rev-list', '--count', f'refs/remotes/{remote}/{base}..refs/heads/{branch}', check=False)
    ahead = int(done.stdout.strip()) if done.returncode == 0 and base else None
    dirty = common.git(path, 'status', '--porcelain', check=False).stdout
    in_base = bool(base) and common.is_ancestor(path, f'refs/heads/{branch}', f'refs/remotes/{remote}/{base}')
    return {
        'branch': branch,
        'base': base,
        'ahead': ahead,
        'not_pushed': len(off_remote(path, remote)),
        'uncommitted': len([line for line in dirty.splitlines() if line]),
        'in_base': in_base,
        'fetched': fetched,
    }


def close(path, remote, *, base_in=None):
    """What closing the work branch path would lose, and what to delete on the remote once its folder is gone:
    {'lose': [reason...], 'delete': [(url, branch)], 'sha': <the branch's tip, judged merged, or None>}. Empty lose:
    it may close. Its branch goes on the remote only
    when it is in <remote>/<base> and the remote has it. base_in: (repository, label): the branch is judged in the
    local <base> of that repository (the source it was cloned from; none given: it is in no base), with no fetch, the
    line naming the label; None judges it in <remote>/<base> after a fetch."""
    try:
        rec = record.read(path)
    except common.Refused as error:
        return {'lose': [str(error)], 'delete': [], 'sha': None}
    branch, base = rec['branch'], rec['base']
    if base_in is None and not fetch(path, remote):
        return {'lose': [f'{remote} could not be fetched: what the remote has is unknown'], 'delete': [], 'sha': None}
    lose = []
    if common.out(path, 'status', '--porcelain', check=False):
        lose.append('files changed and not committed')
    if common.out(path, 'stash', 'list', check=False):
        lose.append('a stash')
    if off_remote(path, remote):
        lose.append('commits not on the remote')
    delete = []
    if base_in is not None:
        repo, label = base_in
        sha = common.rev(path, f'refs/heads/{branch}')
        if not repo or not base or not sha or not common.is_ancestor(repo, sha, base):
            lose.append(f'{branch} is not in {base} of {label}')
        elif common.rev(path, f'refs/remotes/{remote}/{branch}'):
            delete.append((common.out(path, 'remote', 'get-url', remote, check=False), branch))
    elif not base or not common.is_ancestor(path, f'refs/heads/{branch}', f'refs/remotes/{remote}/{base}'):
        lose.append(f'{branch} is not in {remote}/{base}')
    elif common.rev(path, f'refs/remotes/{remote}/{branch}'):
        url = common.out(path, 'remote', 'get-url', remote, check=False)
        delete.append((url, branch))
    return {'lose': lose, 'delete': delete, 'sha': common.rev(path, f'refs/heads/{branch}') if delete else None}


def remove_folder(folder):
    """Deletes a folder: what it holds made writable for the owner first (a read-only tree), never following a
    symbolic link out of it (a folder that is itself a link is only unlinked). A folder whose parent cannot be written
    could never go: nothing of it is deleted. Returns whether it is all gone."""
    parent = os.path.dirname(os.path.abspath(folder))
    if os.path.lexists(folder) and not os.access(parent, os.W_OK):
        return False
    if os.path.islink(folder):
        os.unlink(folder)
        return not os.path.lexists(folder)
    if not os.path.lexists(folder):
        return True
    for current, dirs, files in os.walk(folder, followlinks=False):
        for name in [current, *(os.path.join(current, d) for d in dirs), *(os.path.join(current, f) for f in files)]:
            try:
                mode = os.lstat(name).st_mode
                if not stat.S_ISLNK(mode):
                    extra = stat.S_IRWXU if stat.S_ISDIR(mode) else stat.S_IRUSR | stat.S_IWUSR
                    os.chmod(name, stat.S_IMODE(mode) | extra)
            except OSError:
                pass
    shutil.rmtree(folder, ignore_errors=True)
    return not os.path.lexists(folder)


def is_work_branch(git_flow, branch):
    """Whether the git flow gives the name a work type (never permanent, never no type)."""
    return push.flow_type(git_flow, branch) not in (None, 'permanent')


def pending_file(folder):
    """The file beside a work folder that keeps the merged branches its close still has to delete on their remotes."""
    return os.path.join(os.path.dirname(folder), PENDING.format(name=os.path.basename(folder)))


def pending_deletions(folder):
    """The deletions an earlier close of the folder left to do: [(url, branch, sha)], sha the tip judged merged then;
    [] when there is none or it cannot be read."""
    try:
        with builtins.open(pending_file(folder), encoding='utf-8') as handle:  # life.open is the work branch's
            items = json.load(handle)
        return [(str(i['url']), str(i['branch']), str(i['sha'])) for i in items]
    except (OSError, ValueError, TypeError, KeyError):
        return []


def remember_deletions(folder, deletions):
    """Keeps, beside the folder, the merged branches to delete once it is gone ([(url, branch, sha)]), with those an
    earlier close left, so a close that deletes the folder only in part still deletes them when run again, even when
    the records of its clones went with it. Returns whether they were kept."""
    items = {(url, branch): sha for url, branch, sha in pending_deletions(folder)}
    items.update({(url, branch): sha for url, branch, sha in deletions if sha})
    data = [{'url': url, 'branch': branch, 'sha': sha} for (url, branch), sha in sorted(items.items())]
    try:
        with builtins.open(pending_file(folder), 'w', encoding='utf-8') as handle:
            json.dump(data, handle)
    except OSError:
        return False
    return True


def forget_deletions(folder):
    """Removes the file of the deletions left to do beside the folder (none: nothing)."""
    try:
        os.remove(pending_file(folder))
    except FileNotFoundError:
        pass


def delete_remote_branch(source, url, branch, git_flow, sha=None):
    """Deletes a merged work branch on the remote url, from the repository source (its path gone): a plain push
    --delete of refs/heads/<branch>, never forced, never a permanent branch or a tag. sha: the tip an earlier close
    judged merged; the deletion then holds a lease on it, so a commit pushed there since is never deleted. Returns
    (deleted, line)."""
    if not url or not is_work_branch(git_flow, branch):
        return (
            False,
            f'attention: {branch} was not deleted on the remote: not a work branch or no URL; delete it by hand',
        )
    if sha:
        held = common.git(source, 'ls-remote', url, f'refs/heads/{branch}', check=False, timeout=60)
        if held.returncode == 0 and not held.stdout.strip():
            return True, f'not on the remote: {branch}'
        if held.returncode == 0 and not held.stdout.startswith(sha):
            return False, (f'attention: {branch} moved on the remote since it was judged merged: it stays; check it '
                           f'and delete it by hand')  # fmt: skip
        lease = f'--force-with-lease=refs/heads/{branch}:{sha}'
        done = common.git(source, 'push', '-q', lease, url, f':refs/heads/{branch}', check=False, timeout=120)
    else:
        done = common.git(source, 'push', '-q', url, '--delete', f'refs/heads/{branch}', check=False, timeout=120)
    if done.returncode == 0:
        return True, f'deleted on the remote: {branch} (it is merged)'
    return False, f'attention: could not delete {branch} on the remote; it is merged, delete it by hand'


def start_over(path, remote, git_flow):
    """Deletes the work branch of path on the remote for a start over, with a lease on the sha this path pushed last
    (the record's pushed, only that: a commit pushed there from elsewhere is never deleted). Returns the line of what
    happened; raises common.Refused when the branch stays."""
    rec = record.read(path)
    branch = rec['branch']
    if not is_work_branch(git_flow, branch):
        raise common.Refused(f'{branch} is not a work branch: never deleted')
    url = common.out(path, 'remote', 'get-url', remote, check=False)
    if not url:
        raise common.Refused(f'{path} has no remote {remote}')
    done = common.git(path, 'ls-remote', url, f'refs/heads/{branch}', check=False, timeout=60)
    if done.returncode != 0:
        raise common.Refused(f'the remote cannot be read: {branch} stays')
    if not done.stdout.strip():
        return f'not on the remote: {branch}'
    if not rec['pushed']:
        raise common.Refused(
            f'{path} records no sha it pushed: {branch} stays on the remote, since what it holds may have been pushed '
            f'from elsewhere; a person checks it (git log {remote}/{branch}) and deletes it by hand (git push {remote} '
            f'--delete {branch}), then closes again; or the work goes on in this path'
        )
    lease = f'--force-with-lease=refs/heads/{branch}:{rec["pushed"]}'
    done = common.git(path, 'push', '-q', lease, url, f':refs/heads/{branch}', check=False, timeout=120)
    if done.returncode != 0:
        raise common.Refused(
            f'{branch} could not be deleted on the remote (a commit pushed there from elsewhere, or the remote '
            f'refused): it stays'
        )
    return f'deleted on the remote: {branch} (start over)'
```

### `workspace/scripts/workbranch/link.py` (90 linhas)

```python
"""The request a work records: the link between a work folder and the request it runs.

A work folder (the folder of one work, under the folder of the works) records the request it runs in its file
.request: one line, the request's path relative to the folder above the data root, as the caller gives it (for
example <data root>/requests/doing/<name>.md). One request is run by one work at a time, and a work runs one request.

Every place comes as a parameter: the work folder, the folder of the works, the doing folder of the requests and the
prefix its files are recorded with; nothing here names a folder of a workspace or of a maintenance.
"""

import os
import re

from . import common

RECORD = '.request'
# The name of a request file: one file, no folder.
NAME = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]*$')


def recorded(work_folder, prefix=None):
    """The request the work folder records (the first line of its .request), or None when it records none. With
    prefix (the folder its requests are recorded under, e.g. <data root>/requests/doing), a line that is not
    <prefix>/<a request file name> is no record either."""
    path = os.path.join(work_folder, RECORD)
    if not os.path.isfile(path):
        return None
    with open(path, encoding='utf-8', errors='replace') as handle:
        line = handle.readline().rstrip('\n')
    if not line:
        return None
    if prefix is not None:
        head = prefix.rstrip('/') + '/'
        name = line[len(head) :] if line.startswith(head) else ''
        if not NAME.fullmatch(name):
            return None
    return line


def recording(works_root, request):
    """The works of works_root (the names of its folders, sorted) whose .request records the request given."""
    if not os.path.isdir(works_root):
        return []
    found = []
    for name in sorted(os.listdir(works_root)):
        folder = os.path.join(works_root, name)
        if os.path.isdir(folder) and recorded(folder) == request:
            found.append(name)
    return found


def check(work_folder, request, works_root, prefix=None):
    """Raises common.Refused, before anything is created, when the work folder records another request (read with
    prefix, as recorded reads it) or another work of works_root records this one."""
    other = recorded(work_folder, prefix)
    if other is not None and other != request:
        raise common.Refused(
            f'{work_folder} records another request ({other}): use another branch; nothing was created'
        )
    own = os.path.realpath(work_folder)
    for name in recording(works_root, request):
        folder = os.path.join(works_root, name)
        if os.path.realpath(folder) != own:
            raise common.Refused(
                f'{request} is in progress in {folder}: resume it there, or start it over; nothing was created'
            )


def record(work_folder, request):
    """Records the request in the work folder's .request (written whole) and returns the path of that file."""
    path = os.path.join(work_folder, RECORD)
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write(f'{request}\n')
    return path


def stale(works_root, doing_folder, prefix):
    """The requests of doing_folder no work of works_root records, each as <prefix>/<its file name>, sorted (a file
    whose name starts with a dot is none)."""
    if not os.path.isdir(doing_folder):
        return []
    head = prefix.rstrip('/')
    found = []
    for name in sorted(os.listdir(doing_folder)):
        if name.startswith('.') or not os.path.isfile(os.path.join(doing_folder, name)):
            continue
        rel = f'{head}/{name}'
        if not recording(works_root, rel):
            found.append(rel)
    return found
```

### `workspace/scripts/workbranch/place.py` (287 linhas)

```python
"""The judge of place: which work branch path a folder belongs to, and whether a command line stays in it.

The shell is not parsed here: the command-line parser of the product's Bash guard (guard-bash.py, its path given) is
loaded as a module and its helpers reused (walk, reaches_out, word_stays, removes_git...). What this module adds is the
place itself, as parameters: the guard maps a folder to <root>/.work/clones/<work>/<clone>; here a folder belongs to
the work branch path of the list given that holds it (owner_of), whatever the layout.

A line gets one of three verdicts (judge):

- run: the line starts in a work branch path that is the session's, on a branch that is not permanent, and every
  command of it stays in that path (every folder, path, redirection), out of its .git, and reaches no remote system.
- deny: the wrong place, with no way around: the folder is in no work branch path, its branch is permanent, its
  record names another session, or a command of the line runs in or names a path outside it (another work branch
  path, the main checkout, /etc, ~). The reason names the path and its branch and says where the session's own
  branch is.
- ask: the right place, but a command reaches a remote system or acts outside the path by what it is (a push, a
  publish, ssh, a global install), or the judge cannot tell (an unreadable line, a variable, a wrapper it cannot
  follow, a local secret file). The permission mode judges it instead.

A path whose record names no session runs with a warning. A guard against mistakes, not against a hostile program:
text a shell builds at run time is not seen.
"""

import dataclasses
import importlib.util
import os
import subprocess

from . import common, record

RUN, DENY, ASK = 'run', 'deny', 'ask'
MUST_NOT = 'You MUST NOT run this command there.'
# What a word holds that the judge cannot read as one path: a variable, a substitution, code or a message.
NOT_A_PATH = ('$', '`')
WILDCARDS = '*?[{'
_GUARDS = {}


@dataclasses.dataclass(frozen=True)
class Verdict:
    """What the judge decided: outcome (RUN, DENY or ASK), its reason (empty for RUN), the warnings to show, and the
    work branch path the line starts in with its branch (None when there is none)."""

    outcome: str
    reason: str = ''
    warnings: tuple = ()
    place: str = None
    branch: str = None


def load_guard(guard_bash):
    """The Bash guard's module, loaded from the path given (once per path), as its own tests load it. Raises
    common.Usage when the file is missing."""
    real = os.path.realpath(guard_bash)
    if real not in _GUARDS:
        if not os.path.isfile(real):
            raise common.Usage(f'no Bash guard at {guard_bash}')
        spec = importlib.util.spec_from_file_location('workbranch_guard_bash', real)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _GUARDS[real] = module
    return _GUARDS[real]


def owner_of(folder, branch_paths):
    """The work branch path of the list that holds a folder (links resolved; the deepest one when paths nest), as a
    physical path; None when the folder is unknown, holds a variable or lies in none of them."""
    if not folder or '$' in folder:
        return None
    real = os.path.realpath(folder)
    best = None
    for path in branch_paths:
        top = os.path.realpath(path)
        if common.inside(real, top) and (best is None or len(top) > len(best)):
            best = top
    return best


def is_permanent(branch, git_flow):
    """Whether the git flow (the git-flow.py given) types the branch as permanent (developer, qa, main, master)."""
    try:
        done = subprocess.run(
            ['python3', '-I', '-B', git_flow, 'type', branch], capture_output=True, text=True, timeout=60, check=False
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise common.Refused(f'the git flow did not answer the type of {branch}: {exc}') from exc
    return done.returncode == 0 and done.stdout.strip() == 'permanent'


def read_or_none(path):
    """The record of the work branch at path, or None when the path is no work branch path."""
    try:
        return record.read(path)
    except common.Refused:
        return None


def own_path_of(session, branch_paths):
    """The first work branch path of the list whose record names the session, as a physical path; None with no
    session or no such path."""
    if not session:
        return None
    for path in branch_paths:
        found = read_or_none(path)
        if found and found.get('session') == session:
            return os.path.realpath(path)
    return None


class _Judge:
    """One judgement: the guard's module, the work branch paths, the session and the git flow, the place the line
    starts in once it is accepted, and the branches already typed by the git flow."""

    def __init__(self, guard, paths, session, git_flow):
        """Keeps what the judgement works on."""
        self.guard, self.paths, self.session, self.git_flow = guard, paths, session, git_flow
        self.place = self.branch = None
        self.permanents = {}

    def permanent(self, branch):
        """Whether the branch is permanent, asked to the git flow once per branch."""
        if branch not in self.permanents:
            self.permanents[branch] = is_permanent(branch, self.git_flow)
        return self.permanents[branch]

    def own_line(self, own):
        """The line that says where the session's own branch is (own: its path, or None)."""
        found = read_or_none(own) if own else None
        if not found:
            return 'This session has no work branch path among those given. ' + MUST_NOT
        return f'This session works on {found["branch"]} at {own}. ' + MUST_NOT

    def check_place(self, cwd):
        """Accepts the work branch path holding cwd as the place of the line: returns (None, warnings) and sets place
        and branch, or (the first line of a refusal, ()) for the wrong place."""
        place = owner_of(cwd, self.paths)
        if place is None:
            return f'denied: {cwd} is in no work branch path.', ()
        try:
            found = record.read(place)
        except common.Refused as exc:
            return f'denied: {place} is no work branch path ({exc}).', ()
        branch = found['branch']
        if self.permanent(branch):
            return f'denied: {place} is on {branch}, a permanent branch.', ()
        warnings = ()
        if self.session:
            if found.get('session') is None:
                warnings = (f'{place} (on {branch}) records no session: its owner is not checked',)
            elif found['session'] != self.session:
                return f'denied: {place} is on {branch}, the work branch of another session.', ()
        self.place, self.branch = place, branch
        return None, warnings

    def leaves(self, path):
        """The refusal of a path outside the place: names the work branch path holding it and its branch, or says it
        is outside; None when the path is in the place."""
        if common.inside(path, self.place):
            return None
        owner = owner_of(path, self.paths)
        found = read_or_none(owner) if owner else None
        if found:
            kind = 'a permanent branch' if self.permanent(found['branch']) else 'another work branch'
            where = f'{path} is in {owner}, on {found["branch"]}, {kind}'
        else:
            where = f'{path} is outside the work branch path {self.place} ({self.branch})'
        return DENY, f'denied: {where}.\nThis session works on {self.branch} at {self.place}. {MUST_NOT}'

    def outside(self, word, folder):
        """The path, links resolved, that a word read as one path names outside the place (the word, or its value
        after =); None when it names none or cannot be read as a path (a variable, code, a wildcard, a URL)."""
        guard = self.guard
        if any(mark in word for mark in NOT_A_PATH) or guard.TOKEN_SEPARATORS.search(word):
            return None
        candidates = [] if word.startswith('-') else [word]
        if '=' in word:
            candidates.append(word.partition('=')[2])
        for candidate in candidates:
            if not candidate or guard.URL.match(candidate) or any(char in candidate for char in WILDCARDS):
                continue
            path = os.path.realpath(os.path.join(folder, os.path.expanduser(candidate)))
            if not common.inside(path, self.place):
                return path
        return None

    def word(self, word, folder):
        """The verdict of one word or redirection target: None when every path it may name stays in the place, a
        DENY when it names one outside, an ASK when it cannot tell."""
        try:
            if self.guard.word_stays(word, folder, self.place):
                return None
            path = self.outside(word, folder)
        except (OSError, ValueError):
            path = None  # a path the system cannot resolve (a NUL byte, a name too long)
        if path:
            return self.leaves(path)
        return ASK, f'where {word!r} leads cannot be told, or it is a local secret file or the .git of the path'

    def entry(self, entry):
        """The verdict of one command of the line (a walk entry of the guard): None when it stays in the place, else
        (DENY or ASK, reason). A wrong folder or path wins over what asks."""
        guard = self.guard
        if 'reason' in entry:
            return ASK, entry['reason']
        if entry.get('bare') and not entry['redirects']:
            return None  # an assignment alone is no command
        if entry['remote']:
            return ASK, f'{os.path.basename(entry["argv"][0])} runs on another machine, container or user'
        argv, folder = entry['argv'], entry['folder']
        name, args = os.path.basename(argv[0]), argv[1:]
        if folder is None:
            return ASK, f'the folder {name} runs in cannot be told'
        found = self.leaves(os.path.realpath(folder))
        if found:
            return found
        unclear = entry['wrappers'] & guard.UNCLEAR_WRAPPERS
        if unclear:
            return ASK, f'{sorted(unclear)[0]} runs it as another user, under a lock or on arguments the line hides'
        values = list(entry['env'].values())
        if name in ('cd', 'pushd', 'popd'):
            target = None if name == 'popd' else guard.first_operand(args)
            if target not in (None, '-'):
                moved = None if '$' in target else guard.resolve_folder(folder, target, entry['vars'])
                if moved is None:
                    return ASK, f'where {name} {target} leads cannot be told'
                found = self.leaves(os.path.realpath(moved))
                if found:
                    return found
        else:
            if guard.reaches_out(argv):
                return ASK, f'{name} reaches a remote system or acts outside the work branch path by what it is'
            whole = name in guard.WHOLE_CLONE and any(
                os.path.realpath(os.path.join(folder, word)) == self.place for word in guard.plain_words(args)
            )
            if whole or guard.removes_git(entry, self.place):
                return ASK, f'{name} deletes or moves the .git of {self.place}, with its hooks'
            values += argv
        verdicts = []
        for operator, target in entry['redirects']:
            if target in guard.SAFE_TARGETS or (operator.endswith('&') and (target.isdigit() or target == '-')):
                continue
            verdicts.append(self.word(target, folder))
        verdicts += [self.word(word, folder) for word in values]
        return worst(verdicts)


def worst(verdicts):
    """The verdict that wins among (outcome, reason) pairs and Nones: the first DENY, else the first ASK, else None."""
    found = [item for item in verdicts if item]
    return next((item for item in found if item[0] == DENY), found[0] if found else None)


def judge(command_line, cwd, own_path, branch_paths, session, git_flow, guard_bash):
    """Judges a command line run from cwd: a Verdict RUN, DENY or ASK (module docstring). own_path: the session's own
    work branch path, named by a refusal of the place (None: the first path of the list whose record names the
    session). branch_paths: the work branch paths known (own_path counts among them). session: the session id
    (None or empty: a terminal, whose owner is not checked). git_flow and guard_bash: the paths of git-flow.py and
    guard-bash.py."""
    guard = load_guard(guard_bash)
    paths = [os.path.realpath(path) for path in list(branch_paths) + ([own_path] if own_path else [])]
    paths = list(dict.fromkeys(paths))
    real = os.path.realpath(cwd)
    judgement = _Judge(guard, paths, session, git_flow)
    refused, warnings = judgement.check_place(real)
    if refused:
        own = os.path.realpath(own_path) if own_path else own_path_of(session, paths)
        return Verdict(DENY, refused + '\n' + judgement.own_line(own))
    keep = {'warnings': warnings, 'place': judgement.place, 'branch': judgement.branch}
    shared = {'written': {}, 'texts': guard.MAX_TEXTS}
    try:
        entries = list(guard.walk(command_line, real, shared=shared))
    except ValueError:
        return Verdict(ASK, 'the line cannot be read in full', **keep)
    verdicts = []
    for entry in entries:
        try:
            verdicts.append(judgement.entry(entry))
        except (OSError, ValueError):
            verdicts.append((ASK, 'a path of the line cannot be resolved'))
    if shared.get('unread'):
        verdicts.append((ASK, 'a nested command of the line cannot be read'))
    if shared.get('loose'):
        verdicts.append((ASK, 'a redirection of the line carries no command'))
    found = worst(verdicts)
    if found:
        return Verdict(found[0], found[1], **keep)
    return Verdict(RUN, **keep)
```

### `workspace/scripts/workbranch/push.py` (98 linhas)

```python
"""The push of a work branch, never forced.

Only the recorded branch leaves, from a HEAD on it, to the same name on the remote. A rewrite of what the remote
holds (an amend or a rebase of pushed commits) is refused with the reason, how to keep the change, and, for a person
who really wants the rewrite, the exact commands to run in a terminal outside Claude Code: this library never runs
them. What leaves is judged first (leave.check, with the checks and the scanner the record holds); the pre-push hook
judges it again. On success the record keeps pushed=<sha>, the lease of a start over.
"""

import shlex

from . import common, leave, record

PUSH_TIMEOUT = 120


def flow_type(git_flow, branch):
    """The type the git flow gives a branch name (git-flow.py type), or None when it gives none."""
    code, said, _ = common.flow(git_flow, 'type', branch)
    return said if code == 0 and said else None


def work_branch_of(path, git_flow):
    """The record of the work branch at path, refused (common.Refused) when the git flow gives its branch no work
    type (a permanent branch, or a name of no type)."""
    rec = record.read(path)
    kind = flow_type(git_flow, rec['branch'])
    if kind in (None, 'permanent'):
        raise common.Refused(f'the recorded branch {rec["branch"]} is not a work branch of the flow: nothing leaves')
    return rec


def remote_sha(path, remote, branch):
    """The sha the remote holds for the branch (git ls-remote), or None when it has none. Raises common.Refused when
    the remote cannot be read."""
    done = common.git(path, 'ls-remote', remote, f'refs/heads/{branch}', check=False, timeout=60)
    if done.returncode != 0:
        raise common.Refused(f'the remote {remote} cannot be read: nothing pushed')
    for line in done.stdout.splitlines():
        sha, _, ref = line.partition('\t')
        if ref.strip() == f'refs/heads/{branch}':
            return sha.strip()
    return None


def force_refused(path, remote, branch, held):
    """The text of a refused rewrite: why, how to keep the change, and the commands a person runs in a terminal
    outside Claude Code to replace the remote branch anyway (a deletion with a lease, then a plain push, so the hooks
    still judge what leaves)."""
    short = held[:12]
    quoted = shlex.quote(path)
    return (
        f'refused: {branch} on the remote ({short}) is not in what this push sends: that is a force push (an amend or '
        f'a rebase of pushed commits), which a work branch never does.\n'
        f'To keep the change, commit it on top of what is pushed: git -C {quoted} reset --soft {held}, then git '
        f'commit.\n'
        f'To replace the remote branch anyway, a person runs these in a terminal outside Claude Code (never the '
        f'session):\n'
        f'  git -C {quoted} push --force-with-lease=refs/heads/{branch}:{held} {shlex.quote(remote)} '
        f':refs/heads/{branch}\n'
        f'  git -C {quoted} push {shlex.quote(remote)} HEAD:refs/heads/{branch}\n'
        f'NOT pushed: the commit stays only in this path'
    )


def push(path, remote, git_flow):
    """Pushes the work branch at path to the same name on remote, never forced. git_flow: the path of git-flow.py.
    Returns the sha pushed; raises common.Refused with the reason and what to do (the commit stays local)."""
    rec = work_branch_of(path, git_flow)
    branch = rec['branch']
    current = common.git(path, 'symbolic-ref', '-q', '--short', 'HEAD', check=False).stdout.strip()
    if current != branch:
        raise common.Refused(f'HEAD is not on {branch}: nothing pushed')
    sha = common.rev(path, 'HEAD')
    if sha is None:
        raise common.Refused(f'{branch} has no commit: nothing pushed')
    held = remote_sha(path, remote, branch)
    if held and held != sha:
        if not common.rev(path, held):
            raise common.Refused(
                f'refused: the remote holds commits of {branch} this path lacks ({held[:12]}): git -C '
                f'{shlex.quote(path)} fetch {shlex.quote(remote)}, merge them, then push; NOT pushed'
            )
        if not common.is_ancestor(path, held, sha):
            raise common.Refused(force_refused(path, remote, branch, held))
    checks = rec['leave'] if isinstance(rec['leave'], list) else list(leave.CHECKS)
    problems = leave.check(path, remote, sha, checks, rec['scanner'])
    if problems:
        raise common.Refused('refused: ' + '\n'.join(problems) + '\nNOT pushed: the commit stays only in this path')
    done = common.git(path, 'push', '-q', remote, f'HEAD:refs/heads/{branch}', check=False, timeout=PUSH_TIMEOUT)
    if done.returncode != 0:
        said = (done.stderr or done.stdout).strip()
        raise common.Refused(
            f'{said}\nNOT pushed: the commit stays only in this path; fix what the lines above say (an amend or a '
            f'rebase of commits not pushed yet is fine), then commit again or push'
        )
    record.write(path, pushed=sha)
    return sha
```

### `workspace/scripts/workbranch/record.py` (89 linhas)

```python
"""The record of a work branch, kept in its path's own git configuration file, in the branch's native section.

The work branch of a path is the one local branch whose record holds a base (open writes it, and deletes every other
local branch it found); other local branches made there later (side work merged into it) are allowed. A path with no
recorded branch and one local branch: that branch. Its record is branch.<name>.<key> of that path's .git/config (git
config --local), so whoever has the path reads it, with no prefix of a workspace or of a maintenance:

- base      the permanent branch it starts from and enters, as the git flow gave it at open.
- pushed    the sha this path pushed last: the lease of a start over.
- session   the Claude Code session that owns it (CLAUDE_CODE_SESSION_ID at open or resume).
- leave     the checks of what may not leave in a push (leave.CHECKS), as a JSON list.
- scanner   the command of the secret scan, as a JSON list (argv); leave runs it with the path and the range.
- kind      the kind of its repository in the git flow (project or custom).
- source    the repository it was cloned from, as the caller gave it (a path), when the caller records it.
"""

import json

from . import common

KEYS = ('base', 'pushed', 'session', 'leave', 'scanner', 'kind', 'source')
JSON_KEYS = ('leave', 'scanner')


class NotAWorkBranch(common.Refused):
    """A path that is no work branch path: no repository, two local branches recording a base, or none recording one
    among several local branches (or no local branch at all)."""


def recorded_branches(path, names):
    """The local branches among names whose record holds a base (branch.<name>.base of the path's own config)."""
    done = common.git(path, 'config', '--local', '--get-regexp', r'^branch\..*\.base$', check=False)
    keys = [line.split(' ', 1)[0] for line in done.stdout.splitlines() if line] if done.returncode == 0 else []
    found = {key[len('branch.') : -len('.base')] for key in keys}
    return [name for name in names if name in found]


def branch_of(path):
    """The work branch of a path: the one local branch whose record holds a base; with none recorded, its one local
    branch. Raises NotAWorkBranch for a folder that is no repository, two recorded branches, or none recorded among
    several local branches (or none at all)."""
    done = common.git(path, 'for-each-ref', '--format=%(refname:short)', 'refs/heads', check=False)
    if done.returncode != 0:
        raise NotAWorkBranch(f'not a repository: {path}')
    names = [line for line in done.stdout.splitlines() if line]
    held = recorded_branches(path, names)
    if len(held) == 1:
        return held[0]
    if len(held) > 1:
        raise NotAWorkBranch(f'not a work branch path (two local branches record a base: {", ".join(held)}): {path}')
    if len(names) != 1:
        found = ', '.join(names) or 'none'
        raise NotAWorkBranch(
            f'not a work branch path (no local branch records a base, and one local branch is expected, found: '
            f'{found}): {path}'
        )
    return names[0]


def read(path):
    """The record of the work branch at path: {'branch': <name>, <key>: <value or None>...}, the JSON keys decoded
    (an unreadable one is None)."""
    branch = branch_of(path)
    record = {'branch': branch}
    for key in KEYS:
        done = common.git(path, 'config', '--local', '--get', f'branch.{branch}.{key}', check=False)
        value = done.stdout.strip() if done.returncode == 0 else None
        if value is not None and key in JSON_KEYS:
            try:
                value = json.loads(value)
            except ValueError:
                value = None
        record[key] = value
    return record


def write(path, **fields):
    """Writes the given keys of the record of the work branch at path (a value None removes the key). Raises
    common.Usage for a key outside KEYS."""
    branch = branch_of(path)
    for key, value in fields.items():
        if key not in KEYS:
            raise common.Usage(f'not a key of the record: {key}')
        name = f'branch.{branch}.{key}'
        if value is None:
            common.git(path, 'config', '--local', '--unset-all', name, check=False)
            continue
        text = json.dumps(value) if key in JSON_KEYS else str(value)
        common.git(path, 'config', '--local', name, text)
```

### `workspace/scripts/workbranch/requests.py` (282 linhas)

```python
"""The moves of the requests and plans of a data root that sits inside the repository the work branches are cloned
from: the checks a transition commit reads on a copy of the remote's data root, the operations it runs, and the record
of a merge made in the work branch itself.

When the data root is a folder of the work repository (one repository, its branches the shared base and the work
branches), its index moves on the shared branch only by a transition commit that sits right on what the remote holds
(transition.commit with on='remote'): each check below reads the index of that remote copy, never the local one. The
record of a merge (merged_in_branch) is a commit of the work branch path, made before the merge, so the base gets the
move with the work it records.

Everything comes as a parameter: index.py's path and its global options, the data root (or its copy), the repository,
the names. Nothing here names a folder of a workspace or of a maintenance.
"""

import json
import os

from . import common, transition

MERGEABLE = ('to-do', 'doing', 'dev')
# index.py eligible's exit when only the person's decision holds a start (its order or its concurrency), and its line.
ASK = 3
ANYWAY = '--start-anyway'


def held_by_decision(name, said, *, person='person', run_command='/request', hint='start'):
    """The refusal of a start held only by the person's decision (index.py eligible exit 3), its reasons from the
    "ask: request:<name>: <reasons>" line eligible printed (said: its output)."""
    lines = [line for line in said.splitlines() if line.strip() and not line.startswith('warning: ')]
    reasons = (lines[-1] if lines else '').removeprefix(f'ask: request:{name}: ')
    return (f"request:{name} starts only with the {person}'s decision: {reasons}; {run_command} asks it ({hint} "
            f'{ANYWAY})')  # fmt: skip


def accepted_line(said):
    """The body line of a start by the person's decision, from the "accepted: <reasons>" line index.py move printed
    (said: its output); '' for a start that needed none."""
    for line in said.splitlines():
        if line.startswith('accepted: '):
            return f"- started by the person's decision, out of: {line.removeprefix('accepted: ')}"
    return ''


def with_line(body, line):
    """The commit body with one more line (none given: as it was)."""
    if not line:
        return body
    return f'{body}\n{line}' if body else line


def show(index_py, data, spec, index_args=()):
    """(exit code, the item of index.py show <spec> --json on the data root, or None; index.py's message less its
    "error: " or "refused: " prefix)."""
    done = transition.index_run(index_py, data, *index_args, 'show', spec, '--json')
    said = (done.stdout + done.stderr).strip()
    if done.returncode != 0:
        for prefix in ('error: ', 'refused: '):
            said = said.removeprefix(prefix)
        return done.returncode, None, said
    try:
        return 0, json.loads(done.stdout)['item'], ''
    except (ValueError, KeyError, TypeError):
        return 1, None, f'index.py show {spec} gave no item'


def not_on_remote(repo, data_rel, name, where):
    """Why request:<name> is not in the index of <where> (the remote branch), with how to take it there, read from the
    repository's own state of its file."""
    rel = f'{transition.prefix_of(data_rel)}requests/to-do/{name}.md'
    dirty = os.path.exists(os.path.join(repo, rel)) and common.out(
        repo, 'status', '--porcelain', '--', rel, check=False
    )
    if dirty:
        return (f'request:{name} is not on {where}, and {rel} is not committed: a request starts only from {where}. '
                f'Commit it on the branch that wrote it, take that branch into the base through the merge, then run '
                f'start again')  # fmt: skip
    if common.git(repo, 'cat-file', '-e', f'HEAD:{rel}', check=False).returncode == 0:
        return (f'request:{name} is not on {where}: committed here only; a request starts only from {where}. Take its '
                f'commit there through the merge, then run start again')  # fmt: skip
    return (
        f'request:{name} is not in the index of {where}: a request starts only from there. Written in a work '
        f'branch: commit it there and take that branch into the base through the merge, then run start again'
    )


def start_problems(
    index_py, copy, name, *, repo, data_rel, where, run_command, index_args=(), say=None, anyway=False,
    person='person', hint='start',
):  # fmt: skip
    """The checks of a start on the copy of the remote's data root: request:<name> in to-do and eligible (index.py
    eligible). A suggested predecessor out of order is a warning: line given to say, never a problem. One held only
    by the person's decision (eligible exit 3: its order or its concurrency) is a problem naming the reasons, unless
    anyway (--start-anyway: the person decided); a refusal of eligible (exit 1) always is one."""
    code, item, said = show(index_py, copy, f'request:{name}', index_args)
    if code == 2:
        return [not_on_remote(repo, data_rel, name, where)]
    if code != 0:
        return [f'the index of {where} cannot be read: {said}']
    status = item.get('status')
    if status == 'doing':
        return [f'request:{name} is in doing on {where} already: the request is in progress ({run_command} {name} '
                f'resumes it or starts over)']  # fmt: skip
    if status in ('dev', 'qa', 'main'):
        return [f'request:{name} is in {status} on {where}: it was merged and does not run again']
    if status != 'to-do':
        return [f'request:{name} is {status}, in the archive of {where}: it does not run']
    done = transition.index_run(index_py, copy, *index_args, 'eligible', f'request:{name}')
    lines = (done.stdout + done.stderr).splitlines()
    for line in lines:
        if line.startswith('warning: ') and say:
            say(line)
    if done.returncode == 0:
        return []
    if done.returncode == ASK:
        said = done.stdout + done.stderr
        return [] if anyway else [held_by_decision(name, said, person=person, run_command=run_command, hint=hint)]
    return [line for line in lines if line.strip() and not line.startswith('warning: ')] or ['not eligible']


def put_back_problems(index_py, copy, name, *, where, index_args=()):
    """The checks of a put back on the copy of the remote's data root: request:<name> in doing."""
    code, item, said = show(index_py, copy, f'request:{name}', index_args)
    if code != 0:
        return [f'request:{name} cannot be put back: {said}']
    if item.get('status') != 'doing':
        return [f'request:{name} is in {item.get("status")} on {where}, not doing: nothing to put back']
    return []


def drop_problems(index_py, copy, spec, *, where, close_hint, archive_command, index_args=()):
    """The checks of a drop on the copy of the remote's data root: <spec> a request in to-do or a plan in planning.
    close_hint: the command that discards a work; archive_command: the one that archives a promoted plan."""
    code, item, said = show(index_py, copy, spec, index_args)
    if code != 0:
        return [f'{spec} cannot be dropped: {said} (the index of {where})']
    kind, name, status = item.get('kind'), item.get('name'), item.get('status')
    if (kind, status) in (('request', 'to-do'), ('plan', 'planning')):
        return []
    if kind == 'request' and status == 'doing':
        return [f'request:{name} is in doing: only a request in to-do drops; a drop never deletes the work of a '
                f'session: close its work first ({close_hint} <work> --discard), then drop']  # fmt: skip
    if kind == 'request' and status in ('dev', 'qa', 'main'):
        return [f'request:{name} is in {status}: its code already entered {status}']
    if kind == 'plan' and status == 'promoted':
        return [f'plan:{name} is promoted (its request carries it): it goes to the archive by {archive_command}']
    return [f'{kind}:{name} is {status}, in the archive already']


def move_operation(index_py, data, spec, target, index_args=(), anyway=False):
    """The operation of a transition commit that moves one item to target (index.py move): its items, then the move,
    then its shape. anyway: a start by the person's decision (index.py move --start-anyway), whose accepted reasons
    become one more line of the commit body. Raises common.Refused with index.py's message when it refuses."""

    def operation(move):
        """index move <spec> <target> [--start-anyway]."""
        move.items = [spec]
        extra = [ANYWAY] if anyway else []
        done = transition.index_run(index_py, data, *index_args, 'move', spec, target, *extra)
        if done.returncode != 0:
            said = (done.stdout + done.stderr).strip().removeprefix('refused: ')
            raise common.Refused(f'index move {spec} {target} refused: {said}')
        move.body = with_line(move.body, accepted_line(done.stdout))
        move.shape = [spec, '--to', target]

    return operation


def repos_with(item, repo, sha):
    """The repos field of an item with repo at sha (the others kept), sorted by name, as compact JSON."""
    repos = [r for r in item.get('repos') or [] if isinstance(r, dict) and r.get('name') != repo]
    return json.dumps(sorted(repos + [{'name': repo, 'sha': sha}], key=lambda r: r['name']), separators=(',', ':'))


def recorded_sha(item, repo):
    """The sha the repos of an item record for repo, or ''."""
    return next((r.get('sha', '') for r in item.get('repos') or [] if isinstance(r, dict) and r.get('name') == repo),
                '')  # fmt: skip


def in_repo(data_rel, item_path):
    """The path of an item's file relative to the repository, from its index path (relative to the folder above the
    data root, data_rel the data root relative to the repository)."""
    parts = [part for part in str(item_path).split('/') if part]
    if data_rel == '.':
        return '/'.join(parts[1:])
    return '/'.join([part for part in os.path.dirname(data_rel).split('/') if part] + parts)


def merged_in_branch(path, data_rel, index_py, name, repo, base, *, index_args=(), agent_marker=False):
    """Records the merge of the work branch at path into base, in the work branch itself, before the merge: request
    <name> of the data root <path>/<data_rel> moves to dev (unless there) with repos <repo> at HEAD, in one commit
    "chore(requests): merged <name> into <base>", checked by index.py shape (that move and its file alone) on a probe
    before it is made. index_py: the index.py of that path (the code the merge judges). Returns {'already': True,
    'sha'} when it is recorded already, else {'already': False, 'commit', 'sha', 'to', 'output'} (output: what the
    commit and its hooks printed). Raises common.Refused with nothing changed (what it wrote put back), but for a
    commit git refused after the check (the move then stays written and staged, said)."""
    data = os.path.join(path, data_rel) if data_rel != '.' else path
    after = 'nothing was changed'
    if not os.path.isfile(os.path.join(data, 'requests', 'index.json')):
        raise common.Refused(f'{path} has no index of requests/ (requests/index.json): nothing to move; {after}')
    code, item, said = show(index_py, data, f'request:{name}', index_args)
    if code != 0:
        raise common.Refused(f'request:{name}: {said}; {after}')
    status, source = item.get('status'), in_repo(data_rel, item.get('path', ''))
    if status not in MERGEABLE:
        raise common.Refused(f'refused: request:{name} is {status}: merged records a request in to-do, doing or dev; '
                             f'{after}')  # fmt: skip
    target = f'{os.path.dirname(os.path.dirname(source))}/dev/{name}.md'.lstrip('/')
    if not os.path.isfile(os.path.join(path, source)):
        raise common.Refused(f'{source} not found (index.py check); {after}')
    porcelain = common.git(path, 'status', '--porcelain', '--untracked-files=all').stdout
    dirty = [line for line in porcelain.splitlines() if line.strip() and line[3:] != source]
    if dirty:
        raise common.Refused(f'refused: the work branch has changes not committed besides {source} '
                             f'({";".join(dirty)}): commit them, or put them away, first; {after}')  # fmt: skip
    if common.git(path, 'ls-files', '--error-unmatch', '--', source, check=False).returncode != 0:
        raise common.Refused(f'{source} is not committed: a request is recorded first (index.py add, committed with '
                             f'its file); {after}')  # fmt: skip
    sha = common.rev(path, 'HEAD')
    title = f'chore(requests): merged {name} into {base}'
    if (status == 'dev' and common.out(path, 'log', '-1', '--format=%s', 'HEAD') == title
            and recorded_sha(item, repo) == (common.rev(path, 'HEAD^') or '')
            and not common.out(path, 'status', '--porcelain', '--', source)):  # fmt: skip
        return {'already': True, 'sha': common.rev(path, 'HEAD^')}
    index_file = os.path.normpath(os.path.join(data_rel, 'requests', 'index.json')).replace(os.sep, '/')
    paths = [index_file, source] + ([target] if target != source else [])

    def undo():
        """Puts back what this run wrote and did not commit: the index as HEAD holds it, the file where it was."""
        common.git(path, 'reset', '-q', '--', *paths, check=False)
        common.git(path, 'checkout', '-q', 'HEAD', '--', index_file, check=False)
        moved = os.path.join(path, target)
        if target != source and os.path.isfile(moved) and not os.path.exists(os.path.join(path, source)):
            os.makedirs(os.path.dirname(os.path.join(path, source)), exist_ok=True)
            os.replace(moved, os.path.join(path, source))
            try:
                os.rmdir(os.path.dirname(moved))
            except OSError:
                pass

    if status != 'dev':
        done = transition.index_run(index_py, data, *index_args, 'move', f'request:{name}', 'dev')
        if done.returncode != 0:
            said = (done.stdout + done.stderr).strip().removeprefix('refused: ')
            raise common.Refused(f'index move request:{name} dev refused: {said}; {after}')
    done = transition.index_run(index_py, data, *index_args, 'set', f'request:{name}',
                                f'repos={repos_with(item, repo, sha)}')  # fmt: skip
    if done.returncode != 0:
        undo()
        said = (done.stdout + done.stderr).strip().removeprefix('refused: ')
        raise common.Refused(f'index set request:{name} repos= refused: {said}; {after}')
    try:
        common.git(path, 'add', '-A', '--', *paths)
        tree = common.out(path, 'write-tree')
    except common.Refused as error:
        undo()
        raise common.Refused(f'{error}; {after}') from error
    if tree == common.out(path, 'rev-parse', 'HEAD^{tree}'):
        return {'already': True, 'sha': sha}
    message = f'{title}\n\n- {repo} at {sha[:12]}, the commit phase 1 judges with this one on top'
    held = common.out(path, 'rev-parse', '-q', '--verify', f'HEAD:{target}', check=False)
    was = common.out(path, 'rev-parse', '-q', '--verify', f'HEAD:{source}', check=False)
    staged = common.out(path, 'rev-parse', '-q', '--verify', f':{target}', check=False)
    if staged not in (held, was):
        message += '\n- the Execution block of the merge'
    if agent_marker:
        message += f'\n\n{transition.MARKER}'
    shape = [f'request:{name}'] + ([] if status == 'dev' else ['--to', 'dev']) + ['--set', 'repos', '--edited']
    probe = common.git(path, 'commit-tree', tree, '-p', 'HEAD', stdin=message + '\n', check=False)
    checked = (transition.index_run(index_py, data, *index_args, 'shape', probe.stdout.strip(), *shape)
               if probe.returncode == 0 else None)  # fmt: skip
    if checked is None or checked.returncode != 0:
        undo()
        said = (checked.stdout + checked.stderr).strip() if checked is not None else probe.stderr.strip()
        raise common.Refused(f'{said}\nthe commit of request:{name} into dev is not that move alone (above): nothing '
                             f'was committed or pushed; the move written was put back')  # fmt: skip
    done = common.git(path, 'commit', '-q', '-m', message, check=False)
    output = (done.stdout + done.stderr).strip()
    if done.returncode != 0:
        raise common.Refused(f'{output}\nthe commit of request:{name} into dev failed (above): the move is written and '
                             f'staged, not committed')  # fmt: skip
    return {'already': False, 'commit': common.rev(path, 'HEAD'), 'sha': sha, 'to': target, 'output': output}
```

### `workspace/scripts/workbranch/run.py` (159 linhas)

```python
"""A command run in a work branch path through the execution record.

The command is judged first by the judge of place (place.judge), as one command line, from the work branch path:

- run: the execution record of the path is started when it has none (run-record.py init, with the base its record
  holds), then the command runs through run-record.py run in the path, its output and exit code passed through.
- deny: Denied, nothing run; the reason names the path, its branch and where the session's own branch is.
- ask: Asked, nothing run; the message gives the exact command that runs it through the execution record, for the
  caller to run itself so the permission mode judges it.

With no run-record.py at the path given, the judge still decides first, and the command runs (or is given) as it is,
in the path, with no record.

A git merge (not --abort) keeps the protection of the index: refused before it, merging nothing, when an index.json
merged by the index's merge driver changed on either side and the path has no driver configured; after a merge that
moved HEAD, the index check of the indexes it changed, a failure refused. Both are the shell functions of
lib/index-driver.sh (its path given), called through bash. Every script and folder comes as a parameter.
"""

import os
import shlex
import subprocess
import sys

from . import common, place, record

DRIVER_FIX = 'configure the merge driver of the index in this work branch path (opening it configures it)'


class Denied(common.Refused):
    """The wrong place: the command must not run there, by any way."""


class Asked(common.Refused):
    """The right place, but the line reaches a remote system or the judge cannot tell: the caller runs the command
    given (command, its argv) itself, through the execution record, and the permission mode judges it."""

    def __init__(self, message, command):
        """Keeps the message and the argv of the command to run instead."""
        super().__init__(message)
        self.command = command


def record_argv(run_record, main_root, path, argv, level=None, klass=None, script=None):
    """The argv of run-record.py run for a command in a path: the record kept under the main root."""
    command = ['python3', '-I', '-B', run_record, 'run', '--root', main_root, '--clone', path]
    if script:
        command += ['--script', script]
    if level is not None:
        command += ['--level', str(level)]
    if klass:
        command += ['--class', klass]
    return command + ['--', *argv]


def start_record(run_record, main_root, path, base, stderr=None):
    """Starts the execution record of a path that has none (no .work-branch-hash): run-record.py init with the base
    given. A failure only warns: the run records the step anyway."""
    if os.path.isfile(os.path.join(path, '.work-branch-hash')):
        return
    command = ['python3', '-I', '-B', run_record, 'init', '--root', main_root, '--clone', path, '--base', base or '']
    done = subprocess.run(command, capture_output=True, text=True, check=False)
    if done.returncode != 0:
        why = (done.stderr or done.stdout).strip()
        print(f'attention: the execution record of {path} was not started: {why}', file=stderr or sys.stderr)


def merge_revs(args):
    """The revisions a git merge names (its arguments after merge): the words that are no option nor the value of -m
    or --message (a group of short flags ending in m takes the next word)."""
    revs, skip = [], False
    for word in args:
        if skip:
            skip = False
        elif word == '--message':
            skip = True
        elif word.startswith('--'):
            continue
        elif word.startswith('-') and len(word) > 1:
            skip = 'm' in word[1:] and word[1:].index('m') == len(word) - 2
        else:
            revs.append(word)
    return revs


def index_lib(index_driver_lib, function, *args):
    """Calls a function of lib/index-driver.sh (its path given) through bash; returns (exit code, its stderr)."""
    script = 'source "$1" && shift && "$@"'
    done = subprocess.run(
        ['bash', '-c', script, 'index-driver', index_driver_lib, function, *args],
        capture_output=True,
        text=True,
        check=False,
    )
    return done.returncode, (done.stderr or done.stdout).strip()


def run_merge(path, argv, command, index_py, index_driver_lib, stdout=None, stderr=None):
    """Runs the git merge argv in the path through the execution record (command: its run-record.py argv), with the
    index's protection when the index scripts are given: the driver required before, the changed indexes checked
    after a merge that moved HEAD. Returns the merge's exit code; Refused before or after."""
    if '--abort' in argv[2:] or not index_driver_lib:
        return subprocess.run(command, cwd=path, stdout=stdout, stderr=stderr, check=False).returncode
    revs = merge_revs(argv[2:])
    if revs:
        code, message = index_lib(index_driver_lib, 'index_driver_require', path, DRIVER_FIX, *revs)
        if code != 0:
            raise common.Refused(message or 'refused before merging: the merge driver of the index is not configured')
    before = common.rev(path, 'HEAD')
    code = subprocess.run(command, cwd=path, stdout=stdout, stderr=stderr, check=False).returncode
    after = common.rev(path, 'HEAD')
    if code == 0 and before and after != before and index_py:
        failed, message = index_lib(index_driver_lib, 'index_check_changed', path, index_py, before, after)
        if failed:
            raise common.Refused(
                f'{message}\nthe index check failed after the merge (above); the merge stands: a person, never the '
                'model, fixes the index in the work branch path (index.py) and commits'
            )
    return code


def run(
    path, argv, session, branch_paths, main_root, run_record, git_flow, guard_bash, level=None, klass=None,
    index_py=None, index_driver_lib=None, own_path=None, stdout=None, stderr=None,
):  # fmt: skip
    """Runs argv in the work branch path through the execution record kept under main_root, once the judge of place
    says run (module docstring); returns its exit code. session: the session id (None: a terminal). branch_paths: the
    work branch paths known (path counts among them); own_path: the session's own path, for the refusals. run_record,
    git_flow, guard_bash, index_py, index_driver_lib: the paths of those scripts (the last two: the merge's index
    protection, skipped when not given). level, klass: --level and --class of the record. stdout, stderr: where the
    output goes (None: this process's). Raises Denied, Asked or common.Usage."""
    if not argv:
        raise common.Usage('run needs a command')
    real, main = common.physical(path), common.physical(main_root)
    if real is None or main is None:
        raise common.Usage(f'no such folder: {path if real is None else main_root}')
    top = common.git(real, 'rev-parse', '--show-toplevel', check=False).stdout.strip()
    if top and os.path.realpath(top) != real:
        raise common.Usage(f'give the work branch path itself, not a folder inside it: {top}')
    verdict = place.judge(shlex.join(argv), real, own_path, [*branch_paths, real], session, git_flow, guard_bash)
    for warning in verdict.warnings:
        print(f'warning: {warning}', file=stderr or sys.stderr)
    if verdict.outcome == place.DENY:
        raise Denied(verdict.reason)
    recorded = bool(run_record) and os.path.isfile(run_record)
    if recorded:
        start_record(run_record, main, real, record.read(real).get('base'), stderr)
    if verdict.outcome == place.ASK:
        command = record_argv(run_record, main, real, argv, level, klass) if recorded else list(argv)
        raise Asked(
            f'refused: {verdict.reason}. Nothing was run. Run it yourself '
            f'{"through the execution record" if recorded else f"in {real}"}, and the permission mode judges it:\n'
            f'{shlex.join(command)}',
            command,
        )
    command = record_argv(run_record, main, real, argv, level, klass, script=argv[0]) if recorded else list(argv)
    if argv[:2] == ['git', 'merge']:
        return run_merge(real, argv, command, index_py, index_driver_lib, stdout, stderr)
    return subprocess.run(command, cwd=real, stdout=stdout, stderr=stderr, check=False).returncode
```

### `workspace/scripts/workbranch/settings.py` (88 linhas)

```python
"""The Claude Code setting "language" carried from a settings file into a work branch path.

A person's preferred language lives in a settings file outside git (.claude/settings.local.json of a workspace or of a
repository). copy_language writes it into the same kind of file of a work branch path: keeping every other key there,
never replacing a language that file has, and only when git ignores that file in the path (a file git would commit is
never written). Every place comes as a parameter: the source file, the path and the file's place in it.
"""

import json
import os
import tempfile

from . import common

MAX_READ = 1_000_000


def read_object(path):
    """The JSON object of a file, or None when it cannot be read, is malformed or is not an object."""
    try:
        with open(path, encoding='utf-8') as handle:
            data = json.loads(handle.read(MAX_READ))
    except (OSError, ValueError, UnicodeDecodeError):
        return None
    return data if isinstance(data, dict) else None


def has_language(data):
    """Whether a settings object holds "language" as a non-empty string."""
    value = data.get('language') if isinstance(data, dict) else None
    return isinstance(value, str) and value.strip() != ''


def language_of(path):
    """The "language" of a settings file, stripped, or '' when it has none (or is no JSON object)."""
    data = read_object(path)
    return data['language'].strip() if has_language(data) else ''


def write_atomically(target, data):
    """Writes the settings object to target through a temporary file of the same folder and a rename."""
    folder = os.path.dirname(target)
    handle_fd, temp = tempfile.mkstemp(dir=folder, prefix='.' + os.path.basename(target) + '.')
    try:
        with os.fdopen(handle_fd, 'w', encoding='utf-8') as handle:
            handle.write(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, target)
    except BaseException:
        if os.path.exists(temp):
            os.unlink(temp)
        raise


def copy_language(source, path, rel, label=None):
    """Copies the "language" of the settings file source into <path>/<rel> (rel: the settings file's place in the
    path, e.g. .claude/settings.local.json). Returns the line to show, or None when there was nothing to do (source
    with no language, or the path's file has a language already). Never raises for a file it cannot use: the line
    says what was left as it was. label: how the line names source (default: its path)."""
    root_data = read_object(source)
    if not has_language(root_data):
        return None
    language = root_data['language']
    shown = ''.join(c if c.isprintable() else '?' for c in language)
    target = os.path.join(path, rel)
    folder = os.path.dirname(target)
    where = f'{rel} of the clone'
    ignored = common.git(path, 'check-ignore', '-q', '--', rel, check=False).returncode == 0
    if not ignored:
        return f'attention: the preferred language was not copied: git does not ignore the {where}'
    if os.path.islink(folder) or (os.path.exists(folder) and not os.path.isdir(folder)):
        shown_folder = os.path.dirname(rel) or '.'
        return f'attention: the preferred language was not copied: {shown_folder} of the clone is not a folder'
    data = {}
    if os.path.lexists(target):
        data = read_object(target) if os.path.isfile(target) and not os.path.islink(target) else None
        if data is None:
            return f'attention: the {where} is not a JSON object: left as it is, without the preferred language'
        if has_language(data):
            return None
    data['language'] = language
    try:
        os.makedirs(folder, exist_ok=True)
        write_atomically(target, data)
    except OSError as error:
        return f'attention: the preferred language was not copied into the clone ({error})'
    return f'language: {shown} (from the root {label or source})'
```

### `workspace/scripts/workbranch/transition.py` (624 linhas)

```python
"""The commit of a move of the index (a transition commit) in the repository that holds the data root, and its push.

A transition commit moves items of the index of a data root (index.py: start, put back, drop, archive...) in one
commit of the repository holding it, on <branch>, sitting right on <remote>/<branch> as a fetch just read it, and
pushes it by a plain fast-forward, never forced. The data root is a folder of the repository (data_root 'maintainers'
in it) or the repository itself (data_root '.'). Everything comes as a parameter: the repository, the data root, the
branch, the remote, the title and body, the checks, the operation and the path of index.py.

The order (commit): fetch; the checks of the repository (on <branch>, equal to <remote>/<branch>, an index there,
and nothing uncommitted: in the whole repository with clean='repo', in what the move writes with clean='own') and the
caller's checks, on a copy of the remote's data root; then the operation writes the move, and only the paths it wrote
(its own paths) are committed, HEAD checked before the commit, after it (one commit on the base) and before the push;
the commit checked by index.py shape (that move and nothing else); then the push of that commit by its sha. Anything
wrong: rolled back (only its own paths put back, never a commit it did not make, never git reset --hard) and refused.
<remote>/<branch> moved during the push and still holding the base: <branch> is fast-forwarded to it and everything is
made again, once. A file the person left uncommitted outside the own paths is never staged, committed or touched.

With on='head' (the product's custom/, a repository that may have no remote, or commits not pushed yet), the commit
sits on the tip of <branch> as the repository holds it, with no fetch, and is not pushed: the caller pushes it
with what it sits on. edited: paths whose changes not committed before the operation belong to the move (a request
file the caller edited, committed with its move), never refused as another session's, and put back as they were on a
refusal.

Test seam: the parameter hook of commit, a callable hook(moment) run at AFTER_CHECKS, AFTER_OPERATION, BEFORE_COMMIT,
BEFORE_PUSH and AT_PUSH (after the last check of HEAD, before git push), as another operation moving the repository
would; only tests pass it, and its result is ignored: the checks after it judge.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile

from . import common

MARKER = '[#automatic-agent-commit]'
MOMENTS = ('AFTER_CHECKS', 'AFTER_OPERATION', 'BEFORE_COMMIT', 'BEFORE_PUSH', 'AT_PUSH')
CLEAN = ('repo', 'own')
ON = ('remote', 'head')


class Move:
    """What an operation of a transition commit wrote, filled by the operation itself: items (the kind:name of the
    items it moves, set as soon as it knows them, before it writes, so a rollback finds their files), shape (the
    arguments of index.py shape after the commit: the items and options such as --to <status>), title and body (the
    caller's, which the operation may replace), and nothing (True when there is nothing to move: nothing is
    committed)."""

    def __init__(self, title, body=''):
        """A move with the caller's title and body, no items yet."""
        self.title = title
        self.body = body
        self.items = []
        self.shape = []
        self.nothing = False

    def message(self, agent_marker):
        """The commit message: the title, the body when there is one, and MARKER last when agent_marker."""
        msg = self.title
        if self.body:
            msg += '\n\n' + self.body
        if agent_marker:
            msg += '\n\n' + MARKER
        return msg


def index_run(index_py, data, *args):
    """Runs python3 -I -B <index_py> --root <data> <args> and returns its CompletedProcess (text, captured)."""
    python = sys.executable or 'python3'
    return subprocess.run(
        [python, '-I', '-B', index_py, '--root', data, *args],
        capture_output=True,
        text=True,
        check=False,
        timeout=300,
    )


def locate(repo, data_root):
    """(the repository's physical top, the data root's path relative to it, '.' for the top itself). data_root is
    absolute or relative to repo. Raises common.Usage for a repo that is not the top of a git work tree, or a data
    root outside it or missing."""
    top = common.physical(repo)
    if top is None:
        raise common.Usage(f'not a folder: {repo}')
    done = common.git(top, 'rev-parse', '--show-toplevel', check=False)
    if done.returncode != 0 or os.path.realpath(done.stdout.strip()) != top:
        raise common.Usage(f'not the top of a git work tree: {repo}')
    data = common.physical(data_root if os.path.isabs(data_root) else os.path.join(top, data_root))
    if data is None or not common.inside(data, top):
        raise common.Usage(f'the data root is no folder of {repo}: {data_root}')
    return top, os.path.relpath(data, top).replace(os.sep, '/')


def prefix_of(rel):
    """The prefix of the paths under a data root, relative to the repository: '' for '.', else '<rel>/'."""
    return '' if rel == '.' else rel + '/'


def tree_of(base, rel):
    """The tree-ish of the data root at the commit base."""
    return f'{base}^{{tree}}' if rel == '.' else f'{base}:{rel}'


def remote_copy(repo, base, rel, name):
    """Extracts the data root at the commit base into a new temporary folder: returns (the folder, the copy's data
    root <folder>/<name>, or None when base is None or holds no data root there). The caller removes the folder.
    Raises common.Refused when git cannot extract it (the folder removed)."""
    tmp = tempfile.mkdtemp(prefix='workbranch-index.')
    if base is None:
        return tmp, None
    tree = tree_of(base, rel)
    if common.out(repo, 'cat-file', '-t', tree, check=False) != 'tree':
        return tmp, None
    dest = os.path.join(tmp, name)
    env = {'GIT_INDEX_FILE': os.path.join(tmp, '.index')}
    try:
        common.git(repo, 'read-tree', tree, env=env)
        common.git(repo, 'checkout-index', '-a', f'--prefix={dest}/', env=env)
    except common.Refused:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    os.remove(env['GIT_INDEX_FILE'])
    os.makedirs(dest, exist_ok=True)
    return tmp, dest


def has_index(repo, base, rel):
    """Whether the data root at the commit base holds an index: a <collection>/index.json in a folder of it."""
    tree = tree_of(base, rel)
    done = common.git(repo, 'ls-tree', '-d', '--name-only', tree, check=False)
    if done.returncode != 0:
        return False
    for name in done.stdout.splitlines():
        if common.git(repo, 'cat-file', '-e', f'{base}:{prefix_of(rel)}{name}/index.json', check=False).returncode == 0:
            return True
    return False


def repo_problems(repo, rel, branch, remote, base, clean='repo', on='remote'):
    """Why the repository cannot make a transition commit on base (the sha of <remote>/<branch> read right after the
    fetch; with on='head', the tip of branch itself), one line each: HEAD not on branch, a file not committed (clean
    'repo': any in the repository; 'own': an index.json of the data root, the files of the items being judged after
    the operation), branch not equal to base, no index at base."""
    problems = []
    head = common.out(repo, 'symbolic-ref', '-q', '--short', 'HEAD', check=False) or 'a detached HEAD'
    if head != branch:
        problems.append(f'the repository is on {head}, not {branch}')
    if clean == 'repo':
        dirty = [line for line in common.git(repo, 'status', '--porcelain').stdout.splitlines() if line]
        if dirty:
            problems.append(
                f'{len(dirty)} file(s) not committed in the repository (git status): commit or remove them first'
            )
    else:
        for path in index_files(status_map(repo), rel):
            problems.append(f"{path} has changes not committed (another session's?): commit it by path first")
    where = f'{remote}/{branch}' if on == 'remote' else branch
    if base is None:
        problems.append(f'{remote} has no {branch}' if on == 'remote' else f'the repository has no commit on {branch}')
        return problems
    if common.rev(repo, f'refs/heads/{branch}') is None:
        problems.append(f'the repository has no {branch} branch')
    else:
        ahead = int(common.out(repo, 'rev-list', '--count', f'{base}..refs/heads/{branch}'))
        behind = int(common.out(repo, 'rev-list', '--count', f'refs/heads/{branch}..{base}'))
        if ahead:
            problems.append(f'{branch} has {ahead} commit(s) not on {remote}/{branch}: they are published first')
        if behind:
            problems.append(
                f'{branch} is {behind} commit(s) behind {remote}/{branch}: bring them first '
                f'(git merge --ff-only {remote}/{branch})'
            )
    if not has_index(repo, base, rel):
        place = 'the repository root' if rel == '.' else f'{rel}/'
        problems.append(
            f'{where} has no index at {place} (no <collection>/index.json): its items move only through the index'
        )
    return problems


def head_moved(repo, branch, want):
    """Why HEAD is not <branch> at want (another operation moved it meanwhile), or None when it is."""
    head = common.rev(repo, 'HEAD') or 'none'
    ref = common.out(repo, 'symbolic-ref', '-q', 'HEAD', check=False) or 'a detached HEAD'
    if head == want and ref == f'refs/heads/{branch}':
        return None
    on = ref[len('refs/heads/') :] if ref.startswith('refs/heads/') else ref
    return (
        f'{branch} moved during this operation (HEAD {head[:12]} on {on}, not {want[:12]} on {branch}): another '
        'operation is moving the repository; run it again once it ends'
    )


def own_paths(repo, rel, items, index_py, copy, index_args=()):
    """The files under the data root the operation wrote, relative to the repository, sorted: of each item, its file
    in the index of the copy of the remote (copy, may be None) and in the repository's, and the index.json of the
    collections of those files. index_args: the global options of index.py."""
    data = os.path.join(repo, rel) if rel != '.' else repo
    prefix = prefix_of(rel)
    paths = set()
    for spec in items:
        for root in (copy, data):
            if not root or not os.path.isdir(root):
                continue
            try:
                done = index_run(index_py, root, *index_args, 'show', spec, '--json')
                path = json.loads(done.stdout)['item']['path']
            except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError):
                continue
            parts = str(path).split('/')
            if len(parts) < 3:
                continue
            paths.add(prefix + '/'.join(parts[1:]))
            paths.add(f'{prefix}{parts[1]}/index.json')
    return sorted(paths)


def data_folders(data):
    """The folders under the data root (itself included), never inside a .git."""
    found = set()
    for path, dirs, _files in os.walk(data):
        dirs[:] = [d for d in dirs if d != '.git']
        found.add(path)
    return found


def status_map(repo):
    """{path: its two status letters} of every path git status shows (untracked files one by one, no renames: both
    paths of a rename), relative to the repository."""
    raw = common.git(repo, 'status', '--porcelain', '-z', '-uall', '--no-renames').stdout
    return {entry[3:]: entry[:2] for entry in raw.split('\0') if len(entry) > 3}


def under(path, rel):
    """Whether a path relative to the repository lies under the data root rel."""
    return rel == '.' or path.startswith(prefix_of(rel))


def index_files(status, rel):
    """The index.json files of the data root (<data root>/<collection>/index.json) among the paths of a status_map."""
    prefix = prefix_of(rel)
    return sorted(
        p for p in status if p.startswith(prefix) and p.endswith('/index.json') and '/' not in p[len(prefix) : -11]
    )


class Before:
    """The repository right before the operation: folders (data_folders), status (status_map) and saved (the bytes and
    mode of each file under the data root the status shows, None for one it shows deleted), so a rollback puts back
    exactly what the person had."""

    def __init__(self, repo, rel):
        """Reads the folders, the status and the files of the data root it shows."""
        self.folders = data_folders(os.path.join(repo, rel) if rel != '.' else repo)
        self.status = status_map(repo)
        self.saved = {}
        for path in self.status:
            if not under(path, rel):
                continue
            full = os.path.join(repo, path)
            if os.path.isfile(full) and not os.path.islink(full):
                with open(full, 'rb') as handle:
                    self.saved[path] = (handle.read(), os.stat(full).st_mode)
            elif not os.path.lexists(full):
                self.saved[path] = None

    def put_back(self, repo, path):
        """Writes the file at path as it was before the operation (removed when it was absent); False when it was
        neither a file nor absent (left as it is)."""
        if path not in self.saved:
            return False
        full = os.path.join(repo, path)
        kept = self.saved[path]
        if kept is None:
            if os.path.isfile(full) or os.path.islink(full):
                os.remove(full)
            return True
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, 'wb') as handle:
            handle.write(kept[0])
        os.chmod(full, kept[1] & 0o7777)
        return True


def written(repo, rel, before, items, index_py, base, name, index_args=()):
    """The own paths of the operation, relative to the repository, sorted: the files of its items and the index.json of
    their collections (own_paths, read on the remote's copy and in the repository), and every path under the data root
    whose status changed since before (a file the operation added, an archive README...)."""
    now = status_map(repo)
    changed = {p for p in set(now) | set(before.status) if under(p, rel) and now.get(p) != before.status.get(p)}
    return sorted(set(_own(repo, rel, base, name, items, index_py, index_args)) | changed)


def restore(repo, source, path):
    """Puts a path back, in the index and the working tree, as the commit source holds it: removed when it holds none
    (or source is None)."""
    if source and common.git(repo, 'cat-file', '-e', f'{source}:{path}', check=False).returncode == 0:
        common.git(repo, 'checkout', '-q', source, '--', path, check=False)
        return
    # Forced: the path is the operation's own, and a git hook may have staged other bytes of it during the commit.
    common.git(repo, 'rm', '-q', '-f', '--cached', '--ignore-unmatch', '--', path, check=False)
    full = os.path.join(repo, path)
    if os.path.isfile(full) or os.path.islink(full):
        os.remove(full)


def rollback(repo, rel, branch, base, before, made, own, say):
    """Takes the repository back to before the operation, undoing only what it wrote, never with git reset --hard.
    HEAD at made (the commit it made): branch goes back to its parent; nothing committed and HEAD still base: it stays
    on base (both a compare-and-swap of HEAD). Then each own path (and each path of made) is put back as that commit
    holds it, but a path the person had changed before the operation (before), which gets the person's bytes back.
    HEAD anywhere else (another operation moved branch): branch stays where that one put it; the own paths are put back
    as HEAD holds them, anything else changed under the data root since before is named through say, and it returns
    False. A folder under the data root not in before and left empty goes. Nothing outside those paths is touched.
    Returns True when the repository is back where it was."""
    data = os.path.join(repo, rel) if rel != '.' else repo
    head = common.rev(repo, 'HEAD')
    target = None
    if made and head == made:
        target = common.rev(repo, f'{made}^')
    elif head and head == base:
        target = base
    moved = (
        target is not None
        and common.git(
            repo, 'update-ref', '-m', 'workbranch: roll back a transition commit', 'HEAD', target, head, check=False
        ).returncode
        == 0
    )
    source = target if moved else head
    paths = set(own)
    if moved and made:
        names = common.git(repo, 'diff', '--name-only', '-z', '--no-renames', target, made, check=False).stdout
        paths |= {p for p in names.split('\0') if p}
    for path in sorted(paths):
        if path in before.status:
            if made:
                common.git(repo, 'reset', '-q', source or 'HEAD', '--', path, check=False)
            before.put_back(repo, path)
        else:
            restore(repo, source, path)
    if not moved:
        where = 'the repository' if rel == '.' else f'{rel}/'
        say(
            f'attention: {branch} was moved by another operation: it stays where that one put it; only the files of '
            f'this operation under {where} were undone'
        )
        now = status_map(repo)
        left = sorted(p for p in now if under(p, rel) and p not in paths and now.get(p) != before.status.get(p))
        if left:
            say(
                f'attention: these files under {where} were not written by this operation and stay as they are '
                '(something else wrote them):'
            )
            for path in left:
                say(f'  {path}')
    for folder in sorted(data_folders(data) - before.folders, key=lambda p: p.count(os.sep), reverse=True):
        try:
            os.rmdir(folder)
        except OSError:
            pass
    return moved


def refusal(title, problems):
    """A common.Refused of a title and its problems, one indented line each."""
    lines = [line for problem in problems for line in str(problem).splitlines() if line.strip()]
    return common.Refused('\n'.join([f'{title}:', *(f'  {line}' for line in lines)]))


def shape_problems(repo, rel, base, made, shape, index_py, index_args=()):
    """Why made is not exactly the move on base, one line each: one commit on base, and index.py shape made <shape>."""
    return _shape(repo, rel, base, made, shape, index_py, index_args)[0]


def _shape(repo, rel, base, made, shape, index_py, index_args=()):
    """shape_problems, with the line index.py shape printed when it passed: (problems, that line)."""
    problems = []
    if common.out(repo, 'rev-list', '--parents', '-n', '1', made) != f'{made} {base}':
        problems.append('the commit is not one commit on the remote branch')
    data = os.path.join(repo, rel) if rel != '.' else repo
    done = index_run(index_py, data, *index_args, 'shape', made, *shape)
    if done.returncode != 0:
        problems.extend((done.stdout + done.stderr).strip().splitlines() or [f'index.py shape: exit {done.returncode}'])
    return problems, done.stdout.strip()


def fetch(repo, remote):
    """Fetches the remote in the repository; raises common.Refused when it cannot."""
    try:
        common.git(repo, 'fetch', '-q', remote)
    except common.Refused as exc:
        raise common.Refused(f'could not fetch {remote} ({exc}): nothing was committed or pushed') from exc


def commit(
    repo,
    data_root,
    branch,
    remote,
    title,
    operation,
    index_py,
    body='',
    checks=None,
    agent_marker=False,
    say=None,
    hook=None,
    clean='repo',
    on='remote',
    edited=(),
    shape_line=False,
    index_args=(),
):
    """Makes one transition commit of the data root on branch of repo, on <remote>/<branch>, and pushes it (on='head':
    on the tip of branch, not pushed).

    repo: the top of the repository; data_root: the data root, relative to repo ('.' for the repository itself) or
    absolute; title, body: the commit message, ending with MARKER when agent_marker (the caller says whether a Claude
    Code session runs it); checks(data copy): the problems (strings) of the operation read on a copy of the remote's
    data root (removed after), called only when the remote has one; operation(move): writes the move and fills the
    Move given (items first, then shape; nothing=True for nothing to move), raising common.Refused when the index
    script refused; index_py: the path of index.py (shape and show); say(line): the attention and progress lines
    (default: stderr); hook: the test seam (module docstring); clean: 'repo' (nothing uncommitted in the whole
    repository) or 'own' (nothing uncommitted in what the move writes: the index.json files before the operation, the
    files of its items after it, a refusal then putting the person's version back). on: 'remote' (fetched, on
    <remote>/<branch>, pushed) or 'head' (on the tip of branch, no fetch, no push: the caller pushes; module
    docstring). edited: paths relative to repo whose changes not committed before the operation belong to the move.
    shape_line: say the line index.py shape prints when the commit passed it. index_args: the global options of
    index.py (--self-repo...), given before each of its commands.

    Returns None when there was nothing to move, else {'sha', 'title', 'items', 'redone'} ('pushed' False with
    on='head'). Raises common.Refused with every reason, the repository rolled back to where it was and nothing
    pushed; common.Usage for a wrong place."""
    say = say or (lambda line: print(line, file=sys.stderr))
    if clean not in CLEAN:
        raise common.Usage(f'clean is one of {", ".join(CLEAN)}: {clean}')
    if on not in ON:
        raise common.Usage(f'on is one of {", ".join(ON)}: {on}')
    edited = {str(path).replace(os.sep, '/') for path in edited}
    top, rel = locate(repo, data_root)
    data = os.path.join(top, rel) if rel != '.' else top
    name = os.path.basename(data)
    tracking = f'refs/remotes/{remote}/{branch}'
    for attempt in (1, 2):
        if on == 'remote':
            fetch(top, remote)
            base = common.rev(top, tracking)
        else:
            base = common.rev(top, f'refs/heads/{branch}')
        tmp, copy = remote_copy(top, base, rel, name)
        try:
            problems = repo_problems(top, rel, branch, remote, base, clean, on)
            if copy is not None and checks is not None:
                problems += list(checks(copy) or [])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        if problems:
            raise refusal(f'{title}: nothing was committed or pushed', problems)
        _hook(hook, 'AFTER_CHECKS')
        problem = head_moved(top, branch, base)
        if problem:
            raise refusal(f'{title}: nothing was committed or pushed', [problem])
        before = Before(top, rel)
        move = Move(title, body)
        try:
            operation(move)
        except common.Refused as exc:
            own = written(top, rel, before, move.items, index_py, base, name, index_args)
            rollback(top, rel, branch, base, before, None, own, say)
            raise refusal(
                f'{title} was refused by the operation: rolled back; nothing was committed or pushed', [exc]
            ) from exc
        if move.nothing:
            return None
        own = written(top, rel, before, move.items, index_py, base, name, index_args)
        if not move.shape:
            rollback(top, rel, branch, base, before, None, own, say)
            raise common.Refused(f'{move.title}: the operation named no shape: rolled back; nothing was committed')
        dirty = [p for p in own if p in before.status and p not in edited]
        if dirty:
            rollback(top, rel, branch, base, before, None, own, say)
            raise refusal(
                f"{move.title}: files of this move had changes not committed (another session's?), kept as they "
                'were; commit them by path first; nothing was committed or pushed',
                dirty,
            )
        _hook(hook, 'AFTER_OPERATION')
        problem = head_moved(top, branch, base)
        if problem:
            rollback(top, rel, branch, base, before, None, own, say)
            raise refusal(f'{move.title}: rolled back; nothing was committed or pushed', [problem])
        _hook(hook, 'BEFORE_COMMIT')
        made = _commit(top, own, move.message(agent_marker))
        if made is None:
            problem = head_moved(top, branch, base)
            rollback(top, rel, branch, base, before, None, own, say)
            if problem:
                raise refusal(
                    f'{move.title}: the commit failed; rolled back; nothing was committed or pushed', [problem]
                )
            raise common.Refused(f'the commit of {move.title} failed: rolled back; nothing was pushed')
        if common.out(top, 'rev-list', '--parents', '-n', '1', made) != f'{made} {base}':
            parent = common.rev(top, f'{made}^')
            problem = (
                f'the commit was made on {parent[:12] if parent else "no parent"}, not on {remote}/{branch} '
                f'{base[:12]}: {branch} moved during this operation; another operation is moving the repository; '
                'run it again once it ends'
            )
            rollback(top, rel, branch, base, before, made, own, say)
            raise refusal(f'{move.title}: its commit was undone; nothing was pushed', [problem])
        problems, said = _shape(top, rel, base, made, move.shape, index_py, index_args)
        if problems:
            rollback(top, rel, branch, base, before, made, own, say)
            if status_map(top) != before.status:
                say(
                    'attention: the repository holds files that were not there before (git status): something else '
                    'wrote them during the commit (a git hook?); nothing deletes them'
                )
            raise refusal(f'the commit is not only {move.title}: rolled back, nothing was pushed', problems)
        if shape_line and said:
            say(said)
        if on == 'head':
            return {'sha': made, 'title': move.title, 'items': list(move.items), 'redone': False, 'pushed': False}
        _hook(hook, 'BEFORE_PUSH')
        problem = head_moved(top, branch, made)
        if problem:
            rollback(top, rel, branch, base, before, made, own, say)
            raise refusal(f'{move.title}: its commit was undone; nothing was pushed', [problem])
        _hook(hook, 'AT_PUSH')
        pushed, why = _push(top, remote, made, branch)
        if pushed:
            if head_moved(top, branch, made):
                say(
                    f'attention: {branch} moved during the push (another operation): only {made[:12]} was pushed; '
                    f'{branch} stays where that one put it'
                )
            return {'sha': made, 'title': move.title, 'items': list(move.items), 'redone': attempt == 2}
        if not rollback(top, rel, branch, base, before, made, own, say):
            raise common.Refused(
                f'the push of {branch} failed and {branch} moved meanwhile: another operation is moving the '
                'repository; nothing was pushed; run it again once it ends'
            )
        try:
            fetch(top, remote)
        except common.Refused as exc:
            raise common.Refused(f'the push of {branch} failed and {remote} cannot be fetched: rolled back') from exc
        now = common.rev(top, tracking)
        if now == base:
            raise common.Refused(f'the push of {branch} was refused ({why}): rolled back; nothing was pushed')
        if attempt == 2:
            raise common.Refused(
                f'{remote}/{branch} moved again during the push: rolled back; nothing was pushed; run it again'
            )
        if now is None or not common.is_ancestor(top, base, now):
            raise common.Refused(
                f'{remote}/{branch} moved and no longer holds {branch}: rolled back; nothing was pushed'
            )
        if common.git(top, 'merge', '-q', '--ff-only', tracking, check=False).returncode != 0:
            raise common.Refused(
                f'{remote}/{branch} moved and {branch} could not be fast-forwarded to it: rolled back; nothing was '
                'pushed'
            )
        say(
            f'{remote}/{branch} moved during the push: {branch} fast-forwarded to it; checking and committing again, '
            'once'
        )
    return None


def _hook(hook, moment):
    """Runs the test seam at a moment (module docstring); its result and errors are ignored."""
    if hook is None:
        return
    try:
        hook(moment)
    except Exception:  # noqa: BLE001 - a seam of the tests never stops the operation: the checks after it judge
        pass


def _own(repo, rel, base, name, items, index_py, index_args=()):
    """own_paths of the items, read on a copy of the data root at base (removed after) and in the repository."""
    if not items:
        return []
    try:
        tmp, copy = remote_copy(repo, base, rel, name)
    except common.Refused:
        tmp, copy = None, None
    try:
        return own_paths(repo, rel, items, index_py, copy, index_args)
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)


def _commit(repo, own, message):
    """Stages the own paths and commits them alone (git commit --only), whatever else the index holds; the new HEAD,
    or None when git refused. A path neither on disk nor in HEAD is left out."""
    paths = [
        p
        for p in own
        if os.path.lexists(os.path.join(repo, p))
        or common.git(repo, 'cat-file', '-e', f'HEAD:{p}', check=False).returncode == 0
    ]
    if not paths or common.git(repo, 'add', '-A', '--', *paths, check=False).returncode != 0:
        return None
    if common.git(repo, 'commit', '-q', '-m', message, '--only', '--', *paths, check=False).returncode != 0:
        return None
    return common.rev(repo, 'HEAD')


def _push(repo, remote, made, branch):
    """Pushes the commit made, by its sha, to refs/heads/<branch> of the remote, never forced: (True, '') or (False,
    git's message)."""
    try:
        done = common.git(repo, 'push', '-q', remote, f'{made}:refs/heads/{branch}', check=False)
    except common.Refused as exc:
        return False, str(exc)
    if done.returncode == 0:
        return True, ''
    return False, (done.stderr or done.stdout).strip() or f'exit {done.returncode}'
```
