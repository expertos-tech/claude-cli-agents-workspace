# Plano: inventário e migração de um único aiwp-cmds.sh sobre os scripts independentes

Este plano é o do request `aiwp-cmds-unified` (BR-7): o inventário dos comportamentos dos dois lados (step1), conferido
de forma adversarial, e o plano de migração com a matriz de paridade (step2). Uma sessão nova o acha pelo índice
(`index show plan:aiwp-cmds-unified-inventory`).

Os dois lados comparados:

- O produto: `workspace/scripts/aiwp-cmds.sh`, `workspace/scripts/aiwp-flow.sh` e `workspace/scripts/lib/`; suíte de
  cenários `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh` (e as de `workspace/scripts/tests/` que exercitam
  esses scripts).
- A manutenção: `tests/caw-work.sh` e `tests/lib/flow.sh`; suíte de cenários `tests/test-caw-work.sh`.

## 1. Inventário dos comportamentos (agente 1)

Como foi lido: sete agentes de leitura (modelo opus, esforço alto), um por fatia, leram por inteiro os dois lados da sua
área e as funções de cenário das suítes que a tocam; o agente 1 juntou as fatias, renumerou as linhas e conferiu no
código os pontos em que as fatias se cruzavam ou traziam achados (abaixo). As fatias: A, despacho, globais, `open` e as
bibliotecas pequenas; B, `run`, `status`, `push`, `close`, `publish`, os hooks em execução, as varreduras e as travas;
C, o índice (`merged`, `index`, `step`, `drop`, `archive`, `start`, `repair`, os commits de transição,
`index-driver.sh`); D, Docker, playgrounds, stacks e as delegações; E1, `promote qa` e as bibliotecas comuns do fluxo;
E2, `promote main`, o fechamento do ciclo, a promoção direta e `qa`; F, `bugfix`, a descida e a migração. A lista de
permissões de `run` saiu em duas fatias; ficou uma cópia (13 linhas a menos).

Contagem: 1486 linhas (I-1451 a I-1486 na atualização do step4, 3.1); `igual` 228, `difere` 569, `só P` 462,
`só M` 227.

Legenda das fontes: `aiwp-cmds.sh`, `aiwp-flow.sh` = `workspace/scripts/<arquivo>`; `lib/<x>.sh`, `index-driver.sh`,
`flow-*.sh` e as abreviaturas `prod`, `cycle`, `direct`, `adopt` = `workspace/scripts/lib/flow-production.sh`,
`flow-cycle.sh`, `flow-direct.sh`, `flow-adopt.sh`; `caw-work.sh` = `tests/caw-work.sh`; `flow.sh` =
`tests/lib/flow.sh`; `terms.sh` = `tests/lib/terms.sh`. M carrega de P as bibliotecas `flow-merge.sh`, `flow-lock.sh`,
`flow-tag.sh`, `flow-commit.sh`, `flow-close.sh`, `flow-order.sh`, `flow-pr.sh` (`flow.sh:23-34`), `flow-hooks.sh`,
`flow-migration.sh` e `index-driver.sh` (`caw-work.sh:639-671`); uma linha `igual` numa função dessas bibliotecas quer
dizer o mesmo código chamado pelos dois lados.

Cenários: `(test-aiwp-cmds.sh)` e `(test-caw-work.sh)` são as duas suítes de cenários; os cenários de shell do fluxo de
P ficam em `workspace/scripts/tests/git-flow/groups/*.sh`, carregados por `test-git-flow.sh`, e são citados como
`(test-git-flow.sh)`. As suítes Python `workspace/scripts/tests/test_flow_*.py` exercitam só os helpers Python (em
processo ou por `subprocess` do próprio helper), nunca `aiwp-cmds.sh`, `aiwp-flow.sh`, `caw-work.sh` nem uma biblioteca
de `lib/`; a única exceção é `TestCommitLibrary.test_each_write_is_one_commit_of_its_files_alone`
(`test_flow_migration.py`), que roda `migration_write` e `migration_commit`. Por isso não são citadas linha a linha.
Algumas linhas citam suítes de P fora da lista do brief, onde é só lá que o comportamento é provado:
`test-playground.sh` (`playground`, `_destroy-copies`), `test-aiwp-gate.sh` (as mensagens da trava, o worktree que
altera arquivos rastreados), `test-custom-repos.sh` e `test-index.sh` (só nomes).

Achados da leitura, conferidos no código pelo agente 1 (cada um também é uma linha das tabelas):

- `lib/flow-order.sh:45` roda `<root>/scripts/git-flow.py session`; M passa como `<root>` a raiz das ordens
  (`order_root`, `flow.sh:47-49`), onde esse arquivo não existe (fica em `workspace/scripts/`): em M o teste de sessão
  da lib nunca dispensa a ordem; hoje só `flow_locks_apply` (`caw-work.sh:578`), chamada antes, decide.
- `flow_shown` (`lib/flow-merge.sh:26-28`) tira o prefixo `$root/`; em M o repositório é a própria raiz, e as linhas de
  `push_refs` e `flow_local_destination` mostram o caminho absoluto da raiz.
- Em `promote qa`, M marca a ordem do dono como gasta (`flow_order_note`, `flow.sh:1062-1064`) mesmo quando a
  verificação de fechamento falha; P só depois que ela passa (`aiwp-flow.sh:531-535`).
- As linhas `next:` e `is open already` de `promote --open` em M (`flow.sh:611`, `741`) mandam rodar `promote <target>
  <work>` sem o `<sha>` que `cmd_promote` exige (`flow.sh:592-594`, exit 2).
- `push` de P (`aiwp-cmds.sh:2698`) passa `"$(clone_path ...)"` como argumento: a falha de `clone_path` não para o
  script (`set -e` não vale ali) e `push_branch` segue com `git -C ""`, a pasta corrente.
- `down_plan` existe nos dois lados com sentidos diferentes (`lib/flow-down.sh:90`, `flow.sh:263`; a antiga de M agora é
  `down_plan_areas`, `flow.sh:232`): colidem se as duas
  bibliotecas forem carregadas juntas.
- `migration_driver_configure` (`lib/flow-migration.sh:56`) só é chamada por M (`caw-work.sh:659-660`);
  `flow_pr_leave_all` (`lib/flow-pr.sh`) também só por M (`flow.sh:1682`).
- O `close` simples de M apaga a branch remota já integrada (`caw-work.sh:2549-2551`); o de P só apaga branches remotas
  em `--discard --start-over` (`aiwp-cmds.sh:2056-2058`).
- Os hooks escritos por `open` são os mesmos cinco nos dois lados; só o `post-rewrite` de M repassa o tipo da reescrita
  (`"$1"`, `caw-work.sh:649`), e as chaves de config são `aiwp.*` em P e `caw.*` em M.

### 1.1 Despacho e ajuda

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-001 | Modo estrito do shell | `set -euo pipefail` (aiwp-cmds.sh:5) | `set -euo pipefail` (caw-work.sh:12) | igual | none | none |
| I-002 | Chamada sem argumentos | usage em stderr, exit 2 (aiwp-cmds.sh:2690) | usage em stderr, exit 2 (caw-work.sh:2896) | igual | test_usage (test-aiwp-cmds.sh) | test_usage (test-caw-work.sh) |
| I-003 | `--help`, `-h` ou `help` como comando | usage em stdout, exit 0 (aiwp-cmds.sh:2694) | usage em stdout, exit 0 (caw-work.sh:2900) | igual | test_usage (test-aiwp-cmds.sh) | test_usage (test-caw-work.sh) |
| I-004 | Comando desconhecido | `error: unknown command: <c>` + usage em stderr, exit 2 (aiwp-cmds.sh:2801) | idem (caw-work.sh:2968) | igual | test_usage (test-aiwp-cmds.sh) | test_usage (test-caw-work.sh) |
| I-005 | Primeira linha da usage | `Usage: scripts/aiwp-cmds.sh <command> [args] [--help]` (aiwp-cmds.sh:10) | `Usage: bash tests/caw-work.sh <command> [args] [--help]` (caw-work.sh:17) | difere: nome e forma de chamada | test_usage (test-aiwp-cmds.sh) | test_usage (test-caw-work.sh) |
| I-006 | Parágrafo de abertura da usage | clone local de um repo de `projects/` (ou POC/tool de `custom/`, ou `custom`), `<work>` = `<yyyy-mm-dd>-<kebab-slug>`, uma pasta por request (aiwp-cmds.sh:12-14) | clone local deste repositório em `.work/clones/<work>/claude-cli-agents-workspace/`; `<work>` = dia da abertura + slug do branch; escreve em `.work/clones/`, `.work/logs/` e commits de transição (caw-work.sh:19-26) | difere: um repo do workspace vs o próprio repositório | none | none |
| I-007 | Bloco da usage sobre commits de transição no `developer` | — | texto de start, put back, drop, archive, repair: base lida após o fetch, recusas, shape, push simples por sha, "pushed: developer <sha> <title>" (caw-work.sh:28-54; comportamento na fatia C) | só M | none | none |
| I-008 | Comandos públicos aceitos | open, run, status, push, close, up, down, deploy, rollback, playground, index, merged, step, drop, archive, custom-main, gate, apply, developer, checkpoint, bring, bring-branch, promote, bugfix, qa (aiwp-cmds.sh:2695-2774) | start, open, run, status, publish, close, drop, archive, merged, step, push, promote, bugfix, down, regularize, migration, index (caw-work.sh:2899-2969; `regularize` em `2936`) | difere: listas diferentes | test_usage (test-aiwp-cmds.sh) | test_usage (test-caw-work.sh) |
| I-009 | Comandos de cópia Docker e stack final | up, down, deploy, rollback, playground (aiwp-cmds.sh:2701-2705) | — (M tem `publish`, outra semântica) | só P | test_up_publishes_the_copy_in_its_own_group (test-aiwp-cmds.sh) | none |
| I-010 | Comando chamado `down` | para a cópia Docker de um clone (`cmd_down`, aiwp-cmds.sh:2702) | way down de um fix ou fechamento de ciclo (`cmd_down` de flow.sh, caw-work.sh:2935) | difere: mesmo nome, semânticas distintas | test_down_stops_the_group_and_keeps_volumes (test-aiwp-cmds.sh) | test_down_stops_on_a_conflict (test-caw-work.sh) |
| I-011 | `custom-main` | `exec bash scripts/custom-repos.sh main-copy "$@"` (aiwp-cmds.sh:2755) | — | só P | test_main_copy_is_a_read_only_copy_of_main (test-custom-repos.sh) | none |
| I-012 | Comandos do gate | gate, apply, developer, checkpoint, bring, bring-branch: `exec bash scripts/aiwp-gate.sh <command> "$@"` (aiwp-cmds.sh:2773) | — (o gate é `/caw-merge`) | só P | none | none |
| I-013 | `promote` e `bugfix` | `exec bash scripts/aiwp-flow.sh <command> "$@"`, outro processo (aiwp-cmds.sh:2774) | `cmd_promote`, `cmd_bugfix` de `tests/lib/flow.sh`, no mesmo processo (caw-work.sh:2933-2934) | difere: script separado vs funções carregadas | test_open_fix_main_records_its_migration (test-aiwp-cmds.sh); test_promote_qa_two_projects_and_an_unchanged_sdk (groups/promote.sh de test-git-flow.sh) | test_promote_qa (test-caw-work.sh) |
| I-014 | `qa` (adoção do flow) | `exec bash scripts/aiwp-flow.sh qa "$@"` (aiwp-cmds.sh:2774) | — | só P | test_adoption_creates_qa_at_main_once (groups/adoption.sh de test-git-flow.sh) | none |
| I-015 | Registros de migração como comando | sob `bugfix migration <work> ...` de aiwp-flow.sh (aiwp-flow.sh:574) | comando de topo `migration <work> ...` (caw-work.sh:2937) | difere: subcomando vs comando de topo | test_open_fix_main_records_its_migration (test-aiwp-cmds.sh) | test_migration_open_and_command (test-caw-work.sh) |
| I-016 | `start` e `publish` | — | `cmd_start` (fatia C), `cmd_publish` (caw-work.sh:2901, 2905) | só M | none | test_start_moves_the_request_and_pushes (test-caw-work.sh) |
| I-017 | Parsing de `push` no despacho | `push_branch "$(clone_path "${1:-}")"`; argumentos extras ignorados; o `die` de `clone_path` (sem argumento ou inválido) roda dentro de `$(...)` e não para o script: imprime o erro e `push_branch ""` segue com `git -C ""`, a pasta corrente (ver I-261) (aiwp-cmds.sh:2698) | aceita só `<work>[/<clone>]` e um `--accept-terms` opcional; qualquer outra forma: die 2 `usage: push <work>[/<clone>] [--accept-terms]` (caw-work.sh:2911-2920) | difere: M valida a forma e tem `--accept-terms`; P segue com caminho vazio | test_prepush_refuses_bases_env_files_and_secrets (test-aiwp-cmds.sh) | test_push_command (test-caw-work.sh) |
| I-018 | `_autopush` no despacho | sem checagem de argumento; HEAD destacado: exit 0; senão `push_branch "$1" \|\| true` (aiwp-cmds.sh:2779-2783) | sem argumento: die 2 `usage: _autopush <clone> [<post-rewrite kind>]`; senão `cmd_autopush "$@"` (caw-work.sh:2921-2924) | difere: M valida e recebe o tipo do post-rewrite | test_every_commit_is_pushed (test-aiwp-cmds.sh) | test_every_commit_is_pushed (test-caw-work.sh) |
| I-019 | `_prepush` no despacho | `cmd_prepush "$1" "${2:-origin}"`, sem checagem (aiwp-cmds.sh:2784) | sem argumento: die 2 `usage: _prepush <clone> <remote>`; senão idem (caw-work.sh:2925-2928) | difere: M valida o argumento | test_prepush_reads_every_ref_before_the_scanner (test-aiwp-cmds.sh) | test_protected_refs_are_refused (test-caw-work.sh) |
| I-020 | `_precommit` no despacho | `cmd_precommit "$1"`, sem checagem (aiwp-cmds.sh:2785) | sem argumento: die 2 `usage: _precommit <clone>` (caw-work.sh:2929-2932) | difere: M valida o argumento | test_open_repairs_the_hooks_of_an_old_clone (test-aiwp-cmds.sh) | test_open_takes_the_base_from_the_flow (test-caw-work.sh) |
| I-021 | `_state-note <repo>` | `state_note "${1:-}"`, nunca falha (aiwp-cmds.sh:2786); chamado pelo gate (aiwp-gate.sh:632) | — | só P | test_gate_shows_the_project_state_without_blocking (test-aiwp-gate.sh) | none |
| I-022 | `_custom-tag-note <custom/...>` | `custom_tag_note "${1:-}"`, nunca falha (aiwp-cmds.sh:2794); chamado pelo gate (aiwp-gate.sh:1160) | — | só P | test_gate_takes_a_tool_of_its_own_in (test-custom-repos.sh) | none |
| I-023 | `_scan-custom <paths>` | sem argumento: die 2 `usage: _scan-custom <path relative to custom/>...`; exit = código de `scan_custom_file` (0, 1, 2) (aiwp-cmds.sh:2787-2793); chamado por `bugfix migration record/outcome` (lib/flow-migration.sh:261, 265, 397) | — | só P | test_open_fix_main_records_its_migration (test-aiwp-cmds.sh) | none |
| I-024 | `_scan-range <clone> <sha> <base ref>` | `$#` diferente de 3: die 2 `usage: _scan-range <clone> <sha> <base ref>`; senão `check_commits "$1" "$2 --not $3"` (aiwp-cmds.sh:2795-2799); chamado pelo gate (aiwp-gate.sh:708) | — | só P | test_normalization_gate_blocks_a_new_secret (test-aiwp-gate.sh) | none |
| I-025 | `_stop-check` | `cmd_stop_check` (hook Stop) (aiwp-cmds.sh:2800) | — | só P | test_stop_check_blocks_once_while_a_commit_is_off_the_remote (test-aiwp-cmds.sh) | none |
| I-026 | `_destroy-copies <work>[/<clone>]` | `$#` diferente de 1: die 2 `usage: _destroy-copies <work>[/<clone>]`; com `/`: `clone_path`, playgrounds e cópias do clone; sem `/`: work inválido ou ausente: die 1 `not found: .work/clones/<w>`; cada pasta com `.git` (diretório); exit 0 ou 1 (aiwp-cmds.sh:2756-2772) | — | só P | test_the_gate_merge_destroys_the_playground_of_its_clone_only (test-playground.sh) | none |
| I-027 | `_open-way-down` | define `OPEN_BY=flow` e chama `cmd_open "$@"` (aiwp-cmds.sh:2775-2778); chamado por `lib/flow-down.sh:229` | — (M abre o clone do way down dentro de `down`, fatia F) | só P | test_bugfix_main_publishes_a_unit_and_takes_it_down (groups/bugfix.sh de test-git-flow.sh) | none |
| I-028 | Lista "Internal" da usage | `_autopush`, `_precommit`, `_prepush`, `_scan-range`, `_state-note`, `_custom-tag-note`, `_stop-check`, `_destroy-copies`, `_close-check <work>...` (só leitura, a checagem de close de cada work, tudo ou nada; `bugfix down` a roda nas works de um fix no `fix done`); não cita `_open-way-down` nem `_scan-custom` (aiwp-cmds.sh:378-387) | `_autopush <clone> [<post-rewrite kind>]`, `_prepush`, `_precommit` (caw-work.sh:488-489) | difere: conjuntos diferentes | none | none |
| I-029 | `index status` no despacho | `exec python3 -I -B scripts/index.py --root <custom> --run-command /request --plan-command /new-request --works-source 'aiwp-cmds.sh status' status --works <works_json> [--language <l>] "$@"` (aiwp-cmds.sh:2706-2717) | `exec python3 -I -B workspace/scripts/index.py --root <root>/maintainers --group-alias all=prod --self-repo claude-cli-agents-workspace --run-command /caw-request --plan-command /caw-new-request --works-source 'caw-work.sh status' --close-command 'bash tests/caw-work.sh close' status --works <works_json> [--language <l>] "$@"` (caw-work.sh:2939-2949) | difere: nomes de comando, `--group-alias`, `--self-repo`, `--close-command` | test_index_status_passes_the_names_and_the_works (test-aiwp-cmds.sh) | test_index_status_passes_the_names_and_the_works (test-caw-work.sh) |
| I-030 | `--language` de `index status` | sem `--language` ou `--language=` na chamada, passa `settings_language`; vazio: nada (aiwp-cmds.sh:2709-2713) | idem (caw-work.sh:2941-2945) | igual | test_index_status_passes_the_names_and_the_works (test-aiwp-cmds.sh) | test_index_status_passes_the_names_and_the_works (test-caw-work.sh) |
| I-031 | `index set ... --step` | desviado para `cmd_step_record`, depois exit 0 (aiwp-cmds.sh:2719-2726) | — (vai direto ao index.py; o step é registrado por `step`) | só P | test_a_step_record_is_committed_at_once (test-aiwp-cmds.sh) | none |
| I-032 | `index set ... steps=...` | desviado para `cmd_steps_record`, exit 0 (aiwp-cmds.sh:2727-2733) | — | só P | test_a_steps_change_is_committed_at_once (test-aiwp-cmds.sh) | none |
| I-033 | `index move ... --repair` | desviado para `cmd_repair`, exit 0 (aiwp-cmds.sh:2735-2742) | desviado para `cmd_repair`, exit 0 (caw-work.sh:2951-2958) | igual | test_a_repair_is_committed_at_once (test-aiwp-cmds.sh) | test_repair_is_a_transition_commit (test-caw-work.sh) |
| I-034 | `index steps-reset` | desviado para `cmd_steps_reset`, exit 0 (aiwp-cmds.sh:2744-2747) | — | só P | test_open_resets_the_steps_a_new_branch_lacks (test-aiwp-cmds.sh) | none |
| I-035 | `index repairs` | vai ao index.py sem opção extra; as linhas `repair:` saem com o padrão de `--index-command`, `bash scripts/aiwp-cmds.sh index` (aiwp-cmds.sh:2749; index.py:27) | `exec ... index.py ... --index-command "bash tests/caw-work.sh index" "$@"` (caw-work.sh:2959-2963) | difere: M passa `--index-command`, P usa o padrão do index.py | test_a_repair_is_committed_at_once (test-aiwp-cmds.sh) | test_repair_is_a_transition_commit (test-caw-work.sh) |
| I-036 | `index` demais subcomandos | `exec python3 -I -B scripts/index.py --root <custom> "$@"` (aiwp-cmds.sh:2749) | `exec python3 -I -B workspace/scripts/index.py --root <root>/maintainers --group-alias all=prod --self-repo claude-cli-agents-workspace "$@"` (caw-work.sh:2965-2966) | difere: raiz de dados, `--group-alias`, `--self-repo` | test_index_is_the_script_on_custom (test-aiwp-cmds.sh) | test_index_is_the_product_script_on_maintainers (test-caw-work.sh) |
| I-037 | Tabela de exit da usage | `0 ok; 1 refused or failed; 2 usage error; 3 blocked by the Docker network check` (aiwp-cmds.sh:397) | `0 ok; 1 refused or failed; 2 usage error.` (caw-work.sh:498), embora `step start` use exit 3 (caw-work.sh:262) | difere: M não lista o 3 | none | none |
| I-038 | Seção Environment da usage | `AIWP_SECRETS_CMD`, `AIWP_DOCKER`, `AIWP_VALIDATE`, `AIWP_CUSTOM_DIR` (aiwp-cmds.sh:394-396) | `AIWP_WORKSPACE`, `CAW_TEST_INSTALL`, `CLAUDE_CODE_SESSION_ID`, `CAW_TEST_HOOK_AFTER_CHECKS`/`_AFTER_OPERATION`/`_BEFORE_COMMIT`/`_BEFORE_PUSH`/`_AT_PUSH` (caw-work.sh:491-496) | difere: variáveis diferentes | none | none |
| I-039 | Seção Examples da usage | — | 30 exemplos (caw-work.sh:500-530), entre eles `bugfix <work> --version` sob `/caw-bugfix --merge` e `regularize qa developer` sob `/caw-bugfix` (`522-526`) | só M | none | none |
| I-040 | `die <code> <msg>` | `error: <msg>` em stderr, `exit <code>` (aiwp-cmds.sh:412-417) | idem (caw-work.sh:555-560) | igual | none | none |
| I-041 | Bibliotecas carregadas no início do script | nenhuma; cada uma é carregada sob demanda (projects.sh em open, flow-hooks.sh em write_hooks...) | `tests/lib/terms.sh` e `tests/lib/flow.sh` antes do despacho, até para `--help`; ausente: die 1 `tests/lib/terms.sh not found` / `tests/lib/flow.sh not found` (caw-work.sh:562-567) | só M | none | none |
| I-042 | `open --help` / `open -h` | cai em `-*`: die 2 `unknown option: --help` (aiwp-cmds.sh:1471) | imprime a usage inteira, exit 0 (caw-work.sh:1752) | difere: M tem ajuda no subcomando | none | none |
| I-043 | aiwp-flow.sh: carga de bibliotecas | no início carrega 15 libs (projects.sh, flow-merge.sh, flow-lock.sh, flow-close.sh, flow-tag.sh, flow-commit.sh, flow-pr.sh, flow-production.sh, flow-cycle.sh, flow-direct.sh, flow-order.sh, flow-bugfix.sh, flow-down.sh, flow-adopt.sh, index-driver.sh); ausente: `error: scripts/lib/<lib> not found`, exit 2 (aiwp-flow.sh:181-190) | `flow_libs` carrega 7 libs (flow-merge, flow-lock, flow-tag, flow-commit, flow-close, flow-order, flow-pr) uma vez, sob demanda; ausente: die 1 `workspace/scripts/lib/<lib> not found`; `trap flow_unlock EXIT` (flow.sh:23-33) | difere: conjunto, momento e exit (2 vs 1) | none | none |
| I-044 | aiwp-flow.sh: despacho próprio | `set -euo pipefail` (aiwp-flow.sh:12); as 15 libs são carregadas antes do despacho, até para `--help`; sem args: usage em stderr, exit 2; `--help\|-h\|help`: usage; `promote --help\|-h`: usage; `promote qa\|main --plan` (só com `--plan` como 2º argumento) → `cmd_plan`; `promote qa` com alvo de custom/: die 2 `a repository of custom/ has no qa: it goes from developer straight to main by /promote main (promote main <target>)`; `promote main` → `cmd_direct` (alvos de custom/) ou `cmd_main`; `LOG_NAME=promote-<alvo>`; `promote` outro: die 2 `usage: promote qa\|main --plan [<project>...] \| promote qa\|main <project>... (promote --help)`; `bugfix plan\|publish\|down\|analyze\|regularize\|migration`; `bugfix --help\|-h\|help` → `bugfix_usage`; outro: die 2 `usage: bugfix plan\|publish\|down\|analyze\|migration <work> ..., bugfix regularize <repo> <upper> <lower> (bugfix --help)`; `qa` → `cmd_qa`; desconhecido: error + usage, exit 2 (aiwp-flow.sh:532-581; bugfix `565-577`) | o parsing de promote, bugfix, down, regularize e migration fica nas funções de flow.sh (fatias E/F) | só P | test_custom_promote_refusals_and_the_listing (groups/custom.sh de test-git-flow.sh); test_promote_qa_two_projects_and_an_unchanged_sdk (groups/promote.sh de test-git-flow.sh) | none |
| I-045 | aiwp-flow.sh: `die` | `error: <msg>` em stderr, exit <code> (aiwp-flow.sh:208-213) | usa o `die` de caw-work.sh (caw-work.sh:555) | igual | none | none |

### 1.2 Globais e convenções

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-046 | Raiz (`root`) | `cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P`: o workspace, pai de `scripts/` (aiwp-cmds.sh:401) | mesma expressão: o repositório, pai de `tests/`; o produto fica em `workspace/` abaixo (caw-work.sh:534) | difere: mesmo mecanismo, layouts diferentes | none | none |
| I-047 | Caminho do script chamado pelos hooks | fixo `$root/scripts/aiwp-cmds.sh` (aiwp-cmds.sh:515) | `script="$root/tests/$(basename "${BASH_SOURCE[0]}")"`, o nome real do arquivo (caw-work.sh:535) | difere: nome fixo vs nome do arquivo em execução | none | test_open_pushes_a_branch_with_hooks (test-caw-work.sh) |
| I-048 | Pasta das works (`work_root`) | `$root/.work/clones` (aiwp-cmds.sh:402) | `$root/.work/clones` (caw-work.sh:536) | igual | none | none |
| I-049 | Padrão do nome de work | `work_re='^[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9]+(-[a-z0-9]+)*$'`, cópia local (aiwp-cmds.sh:403) | `is_work_name` → `flow_common work-name` → `python3 -I -B tests/lib/caw_common.py work-name` → `WORK_NAME` de guard-bash.py, mesmo padrão (caw-work.sh:550-552, flow.sh:41-43) | difere: cópia local vs padrão do produto lido por Python | test_open_refuses_bad_arguments (test-aiwp-cmds.sh) | none |
| I-050 | Ramos permanentes | `protected_re='^(developer\|qa\|main\|master)$'`, piso local para pushes e deleções (aiwp-cmds.sh:406) | `is_permanent`: `flow type <nome>` = `permanent` (caw-work.sh:586-588) | difere: regex local vs pergunta ao git-flow.py | none | none |
| I-051 | `branch_re` (qualquer work branch, inclusive way down) | — | `^(feat\|fix\|docs\|refactor\|test\|chore\|perf\|build\|ci\|style\|fix-qa\|fix-main\|fix-qa-[0-9a-f]{7,40}\|fix-main-[0-9a-f]{7,40})/[a-z0-9]+(-[a-z0-9]+)*$` (caw-work.sh:541); usado em start --branch, deleção remota, pre-push | só M | none | none |
| I-052 | `ordinary_re` (filtro de tipos de open) | — | `^(feat\|fix\|docs\|refactor\|test\|chore\|perf\|build\|ci\|style\|fix-qa\|fix-main)/[a-z0-9]+(-[a-z0-9]+)*$` (caw-work.sh:542) | só M | none | test_open_refuses_bad_names (test-caw-work.sh) |
| I-053 | `zero_re` (sha nulo) | — | `^0+$` (caw-work.sh:543); usado em close e pre-push | só M | none | none |
| I-054 | `request_re` (nome de arquivo de request) | `^[A-Za-z0-9][A-Za-z0-9._-]*$` (aiwp-cmds.sh:409) | idem (caw-work.sh:546) | igual | none | none |
| I-055 | Nome da pasta do clone | por repo, `clone_name` (aiwp-cmds.sh:483-509) | fixo `clone_dir=claude-cli-agents-workspace` (caw-work.sh:537) | difere: derivado vs fixo | test_open_names_a_nested_repo_after_its_path (test-aiwp-cmds.sh) | test_open_pushes_a_branch_with_hooks (test-caw-work.sh) |
| I-056 | Raiz dos dados de requests | `custom_root="$root/custom"`; requests em `custom/requests/` (aiwp-cmds.sh:407) | `requests=maintainers/requests` (caw-work.sh:544), `data_dir=maintainers` (caw-work.sh:792) | difere: `custom/` (repo próprio) vs `maintainers/` (no próprio repo) | none | none |
| I-057 | Nome do repo para `repos`/`--self-repo` | — | `maintenance_repo="$clone_dir"` (caw-work.sh:793) | só M | none | none |
| I-058 | Script do registro de execução | variável local `record="$root/scripts/run-record.py"` em `cmd_run` (aiwp-cmds.sh:1691) | global `record_py="$root/workspace/scripts/run-record.py"` (caw-work.sh:760) | difere: local de run vs global (open também usa) | none | none |
| I-059 | Wrapper `flow()` | `python3 -I "$root/scripts/git-flow.py" "$@"` (aiwp-cmds.sh:420-422) | `python3 -I "$root/workspace/scripts/git-flow.py" "$@"` (caw-work.sh:571-573) | difere: só o caminho do script | none | none |
| I-060 | `flow_locks_apply` (definição; comportamento na fatia B) | `CLAUDECODE` não vazio: 0; senão `flow session`, só exit 1 libera (aiwp-cmds.sh:431-436) | idem (caw-work.sh:578-583) | igual | none | test_flow_locks_step_aside_outside_a_session (test-caw-work.sh) |
| I-061 | Caminho físico | função `physical()`: `(cd "$1" && pwd -P)` (aiwp-cmds.sh:439-441) | inline em `clone_path` (caw-work.sh:630) | difere: função reutilizável vs inline | none | none |
| I-062 | `clone_path`: formas aceitas | caminho absoluto, `.work/clones/...` relativo à raiz, ou `<work>/<clone>` (aiwp-cmds.sh:444-450) | só `<work>[/<clone>]`; sem `/<clone>`: `clone_dir` (caw-work.sh:622-626) | difere: P aceita caminhos; M aceita work sozinho | test_run_and_status (test-aiwp-cmds.sh) | test_push_command (test-caw-work.sh) |
| I-063 | `clone_path`: validações e mensagens | não existe: die 1 `not found: <given>`; fora de `.work/clones/<work>/<clone>/`: die 1 `refused: <given> is not a clone under .work/clones/<work>/`; não é toplevel git: die 1 `not a clone: <given>` (aiwp-cmds.sh:451-456) | work inválido: die 2 `<work> must be <yyyy-mm-dd>-<kebab-slug>: <given>`; clone fora do padrão: die 2 `<clone> must be a folder name of .work/clones/<work>/: <given>`; não existe: die 1 `not found: .work/clones/<w>/<n>`; sem `caw.branch`: die 1 `not a clone made by open: .work/clones/<w>/<n>` (caw-work.sh:627-631) | difere: checagens e exits diferentes | none | test_push_command (test-caw-work.sh) |
| I-064 | Branch registrado de um clone | lido inline (`git config --get aiwp.branch`) | `clone_branch`: exige `.git` e `caw.branch` (caw-work.sh:615-618) | difere: função só em M | none | none |
| I-065 | Base registrada de um clone | lida inline (`git config --get aiwp.base`), vazia quando falta (ex.: aiwp-cmds.sh:1694) | `clone_base`: `caw.base`, senão `developer` (caw-work.sh:592-594) | difere: função com padrão `developer` só em M | none | none |
| I-066 | Timeout de comandos externos | `timeout <s>` direto (ex.: aiwp-cmds.sh:708, 731, 740, 1437, 1451, 1597): falha onde não há `timeout(1)` | `with_timeout`: usa `timeout` só quando existe, senão roda sem (caw-work.sh:597-601) | difere: M tolera ausência de `timeout` | none | none |
| I-067 | Commits fora do remoto | `off_remote`: `git rev-list HEAD --branches --not --remotes=origin` (aiwp-cmds.sh:1711-1714) | idem (caw-work.sh:610-612) | igual | none | none |
| I-068 | Dono do clone (`own_clone`) | `CLAUDE_CODE_SESSION_ID` casando `^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$` → `git config aiwp.session <id>`; senão nada (aiwp-cmds.sh:1703-1707) | idem com `caw.session` (caw-work.sh:777-781) | difere: chave git config (`aiwp.` vs `caw.`) | test_stop_check_asks_only_the_owner_of_the_clone (test-aiwp-cmds.sh) | test_open_records_the_session_as_owner (test-caw-work.sh); test_session_clones_lists_the_opened_clone (test-caw-work.sh) |
| I-069 | Namespace das chaves git config do clone | `aiwp.source`, `aiwp.branch`, `aiwp.base`, `aiwp.start`, `aiwp.session`, `aiwp.fix`, `aiwp.pushed` | `caw.branch`, `caw.base`, `caw.start`, `caw.session`, `caw.pushed`; nos clones do fluxo também `caw.flow`, `caw.tag`, `caw.rc`, `caw.proof` (flow.sh:187, 711-716, 1261-1265) | difere: prefixo e conjunto | test_open_creates_a_pushed_clone (test-aiwp-cmds.sh) | test_open_pushes_a_branch_with_hooks (test-caw-work.sh) |
| I-070 | `work_request` (request que a work registra) | 1ª linha de `.work/clones/<work>/.request`, só se começa com `custom/requests/doing/` e o resto casa `request_re` (aiwp-cmds.sh:760-767) | idem com prefixo `maintainers/requests/doing/`; `return 0` explícito (caw-work.sh:1697-1704) | difere: prefixo | test_status_names_the_request_and_flags_stale_doing_files (test-aiwp-cmds.sh) | test_status_names_the_request_and_the_stale_ones (test-caw-work.sh) |
| I-071 | `works_recording` (works que registram um request) | percorre `.work/clones/*/.request`, imprime as works cuja 1ª linha é igual (aiwp-cmds.sh:751-757) | idem, `return 0` explícito (caw-work.sh:1707-1714) | igual | test_open_request_refuses_before_anything_is_created (test-aiwp-cmds.sh) | test_open_request_refusals (test-caw-work.sh) |
| I-072 | `works_json` (works para `index status --works`) | clones = subpastas com `.git` diretório (`-d`); enriquece com `python3 -I -B scripts/session-rename.py works`; falha: JSON cru (aiwp-cmds.sh:2217-2235) | clones = subpastas com `.git` qualquer (`-e`); enriquece com `python3 -I -B tests/caw-session-name.py works` (caw-work.sh:799-817) | difere: teste de `.git` e script de sessões | test_index_status_passes_the_names_and_the_works (test-aiwp-cmds.sh) | test_index_status_passes_the_names_and_the_works (test-caw-work.sh) |
| I-073 | `settings_language` | `language` não vazio de `$root/.claude/settings.local.json` (objeto JSON), senão vazio (aiwp-cmds.sh:2239-2253) | idem (caw-work.sh:821-835) | igual | test_index_status_passes_the_names_and_the_works (test-aiwp-cmds.sh) | test_index_status_passes_the_names_and_the_works (test-caw-work.sh) |
| I-074 | `stale_requests` (usado por status) | por arquivo de `custom/requests/doing/` sem work: `stale: <rel> (no open work records it: /request <file> resumes it or starts over)` (aiwp-cmds.sh:1788-1796) | por arquivo de `maintainers/requests/doing/` na raiz: `stale: <rel> (no work here records it: /caw-request <file> resumes it or starts over)` (caw-work.sh:1735-1743) | difere: caminho e texto | test_status_names_the_request_and_flags_stale_doing_files (test-aiwp-cmds.sh) | test_status_names_the_request_and_the_stale_ones (test-caw-work.sh) |
| I-075 | Chamada do index.py | `index_cmd`: `python3 -I -B scripts/index.py --root <custom> "$@"` (aiwp-cmds.sh:2256) | `ix <data root>`: `python3 -I -B workspace/scripts/index.py --root <data> --self-repo claude-cli-agents-workspace "$@"` (caw-work.sh:838-842) | difere: raiz fixa vs dada, `--self-repo` | none | none |
| I-076 | Biblioteca do merge driver do índice | carregada inline: em `write_hooks` e `require_custom_index` (aiwp-cmds.sh:528-530, 814-816) | `index_lib`, uma vez; ausente: die 1 `workspace/scripts/lib/index-driver.sh not found` (caw-work.sh:666-671) | difere: função de carga única só em M | none | none |
| I-1401 | Nome de work em M depende de carregar o guard-bash.py | — (regex local, I-049) | `caw_common.py work-name` carrega `workspace/scripts/guard-bash.py` por importlib; se falhar: `error: workspace/scripts/guard-bash.py cannot be loaded (<Exc>)` e exit 1, e todo `<work>` é recusado pelo chamador (ex.: die 2 `<work> must be <yyyy-mm-dd>-<kebab-slug>: ...` de `clone_path`) (tests/lib/caw_common.py:44-51, 101-105; caw-work.sh:550-552, 627) | só M | none | none |

### 1.3 open

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-077 | Sintaxe | `open <work> <repo>... [--branch <branch>] [--request <name> [--start-anyway]] [--resume]` (aiwp-cmds.sh:17) | `open <type>/<slug> [--request <name>] [--resume]` (caw-work.sh:74) | difere: work e repos dados vs branch posicional | test_usage (test-aiwp-cmds.sh) | test_usage (test-caw-work.sh) |
| I-078 | Branch | opção `--branch <b>`; sem valor: die 2 `--branch needs a value` (aiwp-cmds.sh:1466) | posicional obrigatório; ausente: die 2 `usage: open <type>/<slug> [--request <name>] [--resume]` (caw-work.sh:1756, 1760) | difere: opção vs posicional | test_open_fix_main_refuses_a_repo_without_main_or_developer (test-aiwp-cmds.sh) | test_open_refuses_bad_names (test-caw-work.sh) |
| I-079 | Branch padrão | `feat/<slug>`, slug = `<work>` sem os 11 primeiros caracteres (aiwp-cmds.sh:1484-1485) | — (sempre dado) | só P | test_open_creates_a_pushed_clone (test-aiwp-cmds.sh) | none |
| I-080 | Segundo argumento posicional | mais um `<repo>` (vários repos por chamada) (aiwp-cmds.sh:1472) | die 2 com a linha de usage (caw-work.sh:1756) | difere: P multi-repo, M um só | test_open_fix_main_refuses_a_repo_without_main_or_developer (test-aiwp-cmds.sh) | none |
| I-081 | Nenhum `<repo>` | die 2 `open needs at least one <repo>` (aiwp-cmds.sh:1479) | — (o repo é a raiz) | só P | none | none |
| I-082 | Validação de `<work>` | não casa `work_re`: die 2 `<work> must be <yyyy-mm-dd>-<kebab-slug>: <work>` (aiwp-cmds.sh:1478) | — (derivado, ver I-083) | só P | test_open_refuses_bad_arguments (test-aiwp-cmds.sh) | none |
| I-083 | Nome da work | dado por quem chama | `$(date +%Y-%m-%d)-<slug do branch>` para um clone novo (caw-work.sh:1790) | difere: dado vs derivado da data | test_open_creates_a_pushed_clone (test-aiwp-cmds.sh) | test_open_pushes_a_branch_with_hooks (test-caw-work.sh) |
| I-084 | Opção desconhecida | die 2 `unknown option: <opt>` (aiwp-cmds.sh:1471) | die 2 com a linha de usage (caw-work.sh:1755) | difere: mensagem | test_open_fix_main_refuses_a_repo_without_main_or_developer (test-aiwp-cmds.sh); test_locks_open_refuses_way_down_and_unknown_names (test-git-flow.sh) | none |
| I-085 | `--request` sem valor ou vazio | die 2 `--request needs a file` (aiwp-cmds.sh:1468) | die 2 `--request needs a request name` (caw-work.sh:1753) | difere: texto | test_open_request_refuses_before_anything_is_created (test-aiwp-cmds.sh) | none |
| I-086 | `--request` repetido | vale o último (aiwp-cmds.sh:1468) | vale o último (caw-work.sh:1753) | igual | none | none |
| I-087 | `--branch` repetido / branch repetido | `--branch` repetido: vale o último (aiwp-cmds.sh:1466) | segundo branch posicional: die 2 usage (caw-work.sh:1756) | difere: aceita vs recusa | none | none |
| I-088 | `--resume` | flag, idempotente (aiwp-cmds.sh:1469) | flag, idempotente (caw-work.sh:1754) | igual | test_resume_opens_the_remote_branch_when_the_folder_is_gone (test-aiwp-cmds.sh) | test_open_resume (test-caw-work.sh) |
| I-089 | `--start-anyway` em open | aceito só com `--request`, senão die 2 `--start-anyway goes only with --request: the start of a request held by the person's decision`; em `_open-way-down`: die 2 `unknown option` (aiwp-cmds.sh:1470, 1476-1477) | não é opção de open: die 2 usage (caw-work.sh:1755); existe só em `start` | difere: em P é de open, em M de start | test_open_request_start_anyway (test-aiwp-cmds.sh) | test_start_anyway_by_the_owners_decision (test-caw-work.sh) |
| I-090 | `--fix <work>` | só sob `_open-way-down` (`OPEN_BY=flow`) com valor; senão die 2 `unknown option: --fix` (aiwp-cmds.sh:1467) | — | só P | test_bugfix_main_publishes_a_unit_and_takes_it_down (groups/bugfix.sh de test-git-flow.sh) | none |
| I-091 | Tipo do branch pelo flow | `flow type <b>`; falha: die 2 `--branch: <motivo>` (aiwp-cmds.sh:1487) | — (coberto por check-create) | só P | test_locks_open_refuses_way_down_and_unknown_names (test-git-flow.sh) | none |
| I-092 | Trava de criação do flow | `flow check-create --by <open\|flow> <b>`; falha: die 2 `--branch: <motivo sem "refused: ">` (aiwp-cmds.sh:1488) | `flow check-create --by open <b>`; falha: die 2 `refused: <motivo>` (caw-work.sh:1763) | difere: prefixo da mensagem; P usa `--by flow` no way down | test_open_refuses_bad_arguments (test-aiwp-cmds.sh); test_locks_open_refuses_way_down_and_unknown_names (test-git-flow.sh) | test_open_refuses_bad_names (test-caw-work.sh); test_open_takes_the_base_from_the_flow (test-caw-work.sh) |
| I-093 | Base pelo flow antes do clone | `flow base <b>`; falha: die 1 `the git flow gave no base for <b>` (aiwp-cmds.sh:1489) | — (a base vem só da saída de `flow start`) | só P | none | none |
| I-094 | Filtro de tipos da manutenção | — (qualquer tipo do flow, ex.: `poc/`) | não casa `ordinary_re`: die 2 `<type>/<slug> must be one of feat fix docs refactor test chore perf build ci style fix-qa fix-main, a / and a kebab-case slug: <b>` (caw-work.sh:1765-1766) | só M | test_open_custom_for_a_poc (test-aiwp-cmds.sh) | test_open_refuses_bad_names (test-caw-work.sh) |
| I-095 | Trava de criação por tipo de repo | para cada repo: `flow check-create --by <...> --kind "$(flow kind <repo>)" <b>`; falha: die 1 `<repo>: <motivo>; nothing was created` (aiwp-cmds.sh:1493-1495) | — | só P | none | none |
| I-096 | Detecção de branch de fix | `flow type` = `fix-qa`/`fix-main` → `versioned=1` (aiwp-cmds.sh:1490) | `case` no nome `fix-qa/*`, `fix-main/*` (caw-work.sh:1839, 1854) | difere: pelo flow vs pelo nome | test_open_fix_main_starts_from_the_remote_main (test-aiwp-cmds.sh) | test_open_takes_the_base_from_the_flow (test-caw-work.sh) |
| I-097 | Modo way down: tipo | `OPEN_BY=flow`: tipo `fix-qa-down` → upper `qa`; `fix-main-down` → upper `main`; outro: die 2 `_open-way-down opens only a way-down branch (fix-qa-<sha>/, fix-main-<sha>/), not <b>` (aiwp-cmds.sh:1496-1501) | — | só P | test_bugfix_main_publishes_a_unit_and_takes_it_down (groups/bugfix.sh de test-git-flow.sh) | none |
| I-098 | Modo way down: argumentos | sem `--fix` ou mais de um repo: die 2 `usage: _open-way-down <work> <repo> --branch <way-down branch> --fix <work of the fix> [--resume]` (aiwp-cmds.sh:1502) | — | só P | none | none |
| I-099 | Modo way down: ordem da pessoa | carrega `lib/flow-order.sh` (ausente: die 1 `scripts/lib/flow-order.sh not found`); `flow_order_require "$root" bugfix merge "$fix_work"` (aiwp-cmds.sh:1503-1506): só um `/bugfix --merge` da work do fix ou sem work (I-1477) | — | só P | test_bugfix_orders_never_mix (groups/bugfix.sh de test-git-flow.sh) | none |
| I-100 | Carga de projects.sh | antes de qualquer clone; ausente: die 1 `scripts/lib/projects.sh not found` (aiwp-cmds.sh:1481-1483) | — | só P | none | none |
| I-101 | Branch com nome de tag local | — | `git show-ref --verify refs/tags/<b>`: die 1 `refused: <b> is the name of a tag` (caw-work.sh:1773) | só M | none | test_open_refuses_bad_names (test-caw-work.sh) |
| I-102 | Branch com nome de tag no remoto | — | `ls-remote origin refs/tags/<b> refs/heads/<b>` (timeout 60); tag: abandon `refused: <b> is the name of a tag on origin` (caw-work.sh:1815-1822) | só M | none | test_open_refuses_bad_names (test-caw-work.sh) |
| I-103 | Busca de clone existente | só `.work/clones/<work>/<nome>` da própria chamada (aiwp-cmds.sh:1528, 1535) | qualquer `.work/clones/*/claude-cli-agents-workspace` com `caw.branch` igual ao branch, de qualquer dia (caw-work.sh:1774-1789) | difere: por work+repo vs por branch | test_open_creates_a_pushed_clone (test-aiwp-cmds.sh) | test_open_pushes_a_branch_with_hooks (test-caw-work.sh) |
| I-104 | Nome antigo do clone (antes de 0.2.0) | sem `<nome>` mas com pasta da última parte do caminho e `aiwp.source` = fonte: reusa sob esse nome (aiwp-cmds.sh:1523-1527) | — | só P | test_open_names_a_nested_repo_after_its_path (test-aiwp-cmds.sh) | none |
| I-105 | Pasta existente de outro repo | `aiwp.source` diferente: die 1 `.work/clones/<work>/<nome> exists and is not a clone of <repo>` (aiwp-cmds.sh:1536) | — | só P | test_open_names_a_nested_repo_after_its_path (test-aiwp-cmds.sh) | none |
| I-106 | Pasta existente de outro branch | die 1 `.work/clones/<work>/<nome> is open already on <branch\|another branch>, not <b>: use another <work>` (aiwp-cmds.sh:1537-1538) | clone novo cuja pasta existe: die 1 `.work/clones/<work>/claude-cli-agents-workspace is open already for <branch\|something else>, not <b>: choose another slug` (caw-work.sh:1792) | difere: texto e conselho | test_open_fix_main_starts_from_the_remote_main (test-aiwp-cmds.sh) | test_open_refuses_bad_names (test-caw-work.sh) |
| I-107 | Clone reaberto: ações | `write_hooks`, `own_clone`, imprime `path: .work/clones/<work>/<nome> (already open)`, segue para o próximo repo (aiwp-cmds.sh:1540-1544) | `check_request_record` (com `--request`), `copy_language`, `write_hooks`, `record_init`, `own_clone`, imprime `path: <rel> (already open)`, `record_request`, return 0 (caw-work.sh:1778-1787) | difere: M copia idioma e inicia o registro de execução | test_open_repairs_the_hooks_of_an_old_clone (test-aiwp-cmds.sh); test_open_creates_a_pushed_clone (test-aiwp-cmds.sh) | test_open_repairs_the_hooks_of_an_old_clone (test-caw-work.sh); test_open_merges_the_language_into_the_clone_file (test-caw-work.sh); test_open_and_run_keep_the_execution_record (test-caw-work.sh) |
| I-108 | Fonte `custom` | `$root/custom` (aiwp-cmds.sh:464-465) | — | só P | test_open_custom_for_a_poc (test-aiwp-cmds.sh) | none |
| I-109 | Fonte `custom/pocs\|tools/<nome>` | casa `^custom/(pocs\|tools)/[A-Za-z0-9][A-Za-z0-9._-]*$`; pasta ausente: die 1 `not found: <repo>`; sem `.git`: die 1 `<repo> is not a repository of its own yet: bash scripts/custom-repos.sh apply <repo> (migrations/0.2.0.md), or open custom` (aiwp-cmds.sh:466-469) | — | só P | test_open_a_poc_of_its_own (test-custom-repos.sh) | none |
| I-110 | Fonte em `projects/`: forma recusada | absoluta, com `..` ou vazia: die 2 `<repo> is a folder relative to projects/: <arg>` (aiwp-cmds.sh:471) | — | só P | test_open_refuses_bad_arguments (test-aiwp-cmds.sh) | none |
| I-111 | Fonte inexistente | `physical` falha: die 1 `repo not found: <arg>` (aiwp-cmds.sh:474) | — | só P | test_open_refuses_bad_arguments (test-aiwp-cmds.sh); test_open_fix_main_refuses_a_repo_without_main_or_developer (test-aiwp-cmds.sh) | none |
| I-112 | Fonte = a própria `projects/` | die 2 `<repo> is a folder relative to projects/: <arg>` (aiwp-cmds.sh:475) | — | só P | test_open_names_a_nested_repo_after_its_path (test-aiwp-cmds.sh) | none |
| I-113 | Fonte que não é raiz de repo git | die 1 `not the root of a git repo: <arg>` (aiwp-cmds.sh:476) | — | só P | none | none |
| I-114 | Nome do clone (`clone_name`) | `custom` → `custom`; `custom/...` → `/` vira `--`; repo de `projects/` → caminho relativo com `/` como `--`; link de `projects/` para fora → caminho dado normalizado (sem `./` nem `//`) (aiwp-cmds.sh:483-509) | — (fixo, I-055) | só P | test_open_names_a_nested_repo_after_its_path (test-aiwp-cmds.sh); test_open_a_poc_of_its_own (test-custom-repos.sh) | none |
| I-115 | Estado do projeto: chamada | por repo de `projects/`: `state_note <rel>` → `timeout 20 bash scripts/aiwp-project-state.sh --porcelain -- <rel>`, 1ª linha, campos por TAB; só `kind=project`; nunca falha (aiwp-cmds.sh:706-712, 1533) | — | só P | test_gate_shows_the_project_state_without_blocking (test-aiwp-gate.sh) | none |
| I-116 | Estado: way down pendente | campo 12 `down=yes`: `attention: projects/<rel> has a way down pending: a fix merged on main or qa is not in the branch below it yet (/bugfix takes it down); nothing is blocked` (aiwp-cmds.sh:713) | — | só P | none | none |
| I-117 | Estado: sem marcador | `attention: projects/<rel> has no AI-WORKSPACE-PROJECT marker: not a workspace project yet. Ask the person for authorization to run /normalize-projects <rel>; the work goes on either way` (aiwp-cmds.sh:715) | — | só P | test_gate_shows_the_project_state_without_blocking (test-aiwp-gate.sh) | none |
| I-118 | Estado: desatualizado | `attention: projects/<rel> is on workspace version <m>, the workspace on <v>, with migrations <p> pending. Ask the person ...` (aiwp-cmds.sh:716) | — | só P | none | none |
| I-119 | Estado: atual, mais novo, o próprio workspace | `state: projects/<rel> is up to date (marker <m>)`; `... has marker <m>, newer than the workspace (<v>)`; `... is the workspace's own repository` (aiwp-cmds.sh:717-719) | — | só P | none | none |
| I-120 | Versões sem tag de POC/tool | `custom/...`: `custom_tag_note` → `timeout 30 bash scripts/custom-repos.sh check <repo>`; cada `missing tag: X` vira `attention: X, a published version with no tag; the work goes on`; script ausente: nada; nunca falha (aiwp-cmds.sh:726-733, 1534) | — | só P | test_open_a_poc_of_its_own (test-custom-repos.sh) | none |
| I-121 | Fix: remoto ilegível antes de clonar | versioned, para cada repo antes de qualquer clone: `timeout 120 git ls-remote origin refs/heads/<base>` falha: die 1 `could not read the remote of <repo>: a <type>/ branch starts from the last version of <base> of the remote; nothing was created` (aiwp-cmds.sh:739-741, 1513-1519) | — (só a falha de `flow start`, I-138) | só P | none | none |
| I-122 | Fix: base ausente no remoto | die 1 `<repo> has no <base> on its remote: a <type>/ branch starts from the last version of <base>; nothing was created` (aiwp-cmds.sh:742-743) | — | só P | test_open_fix_main_refuses_a_repo_without_main_or_developer (test-aiwp-cmds.sh); test_locks_open_names_a_missing_permanent_and_the_pre_adoption_base (test-git-flow.sh) | none |
| I-123 | Fix: repo sem remoto e sem a base local | die 1 `<repo> has no <base>: a <type>/ branch starts from the last version of <base>; nothing was created` (aiwp-cmds.sh:744-746) | — | só P | test_open_fix_main_refuses_a_repo_without_main_or_developer (test-aiwp-cmds.sh) | none |
| I-124 | Remoto `origin` obrigatório | repo sem remoto segue: `attention: <repo> has no remote; the branch is pushed to projects/<repo> itself, not off the machine`; origin do clone = a fonte local (aiwp-cmds.sh:1548, 1573-1574) | sem origin: die 1 `this repository has no origin remote`, antes de criar a pasta (caw-work.sh:1794) | difere: P aceita, M recusa | test_open_custom_for_a_poc (test-aiwp-cmds.sh) | test_open_needs_an_origin (test-caw-work.sh) |
| I-125 | Pasta da work | `mkdir -p .work/clones/<work>` antes do clone (aiwp-cmds.sh:1546) | idem, após a checagem do origin (caw-work.sh:1795) | igual | none | none |
| I-126 | Comando de clone | `git clone -q --local --no-checkout <fonte> <clone>`; falha: aborta pelo `set -e`, sem limpeza (aiwp-cmds.sh:1547) | `git clone -q --local -c core.hooksPath=<clone>/.git/hooks <root> <clone>` (com checkout); falha: abandon `could not clone this repository` (caw-work.sh:1802) | difere: no-checkout, hooksPath na clonagem e tratamento da falha | none | none |
| I-127 | Limpeza numa falha após o clone | `drop_clone`: `rm -rf <clone>`, `rmdir` da work se vazia; depois die 1 com mensagem que termina em `nothing was created for <repo>` (aiwp-cmds.sh:1425-1429, 1566-1567, 1577-1578, 1594-1599) | `abandon`: `rm -rf <clone>`, `rmdir` da work, die 1 `<msg>; nothing was created` (caw-work.sh:1797-1801) | difere: fim da mensagem (`for <repo>`) | test_resume_opens_the_remote_branch_when_the_folder_is_gone (test-aiwp-cmds.sh) | test_open_request_refusals (test-caw-work.sh); test_open_refuses_bad_names (test-caw-work.sh) |
| I-128 | Origin do clone aponta para o remoto real | `remote set-url origin <url da fonte>` quando há url (aiwp-cmds.sh:1556-1557) | `remote set-url origin <url do origin da raiz>` (caw-work.sh:1803) | igual | test_open_creates_a_pushed_clone (test-aiwp-cmds.sh) | test_open_pushes_a_branch_with_hooks (test-caw-work.sh) |
| I-129 | Refs copiadas pela clonagem local | apaga `refs/remotes/origin/*` (só com remoto) (aiwp-cmds.sh:1560-1562) | apaga `refs/remotes/origin/*` e `refs/tags/*` sempre (caw-work.sh:1806-1808) | difere: M também apaga as tags sempre | none | none |
| I-130 | Fetch do clone novo | `fetch_start_refs`: `ls-remote` de base, `main` e upper (timeout 120); busca só os presentes `+refs/heads/X:refs/remotes/origin/X`, `--no-tags`; versioned: apaga as tags locais e busca `+refs/tags/*` (aiwp-cmds.sh:1435-1452, 1563) | `fetch_origin` (`fetch -q --prune origin`, timeout 120) e `fetch -q --tags origin` (timeout 120) (caw-work.sh:605-607, 1809) | difere: seletivo vs tudo | test_locks_open_starts_each_type_from_the_flow (test-git-flow.sh) | test_open_pushes_a_branch_with_hooks (test-caw-work.sh) |
| I-131 | Fetch falhou (branch comum) | `attention: could not fetch <base> from the remote of <repo>; the branch starts from the local <base>`; parte da fonte local (aiwp-cmds.sh:1569-1571) | abandon `could not fetch origin (<url>)` (caw-work.sh:1810) | difere: P segue do local, M recusa | test_prepush_scans_what_the_remote_lacks_not_the_local_tracking_refs (test-aiwp-cmds.sh) | none |
| I-132 | Fetch falhou (fix) | `drop_clone`, die 1 `could not fetch <base> from the remote of <repo>: a <type>/ branch starts from the last version of <base> of the remote; nothing was created for <repo>` (aiwp-cmds.sh:1564-1567) | abandon `could not fetch origin (<url>)` (caw-work.sh:1810) | difere: texto | none | none |
| I-133 | `developer` ausente no remoto | antes da adoção do flow: parte de `main` com `attention: <repo> has no developer (the git flow is not adopted there yet): <b> starts from main, its base until then` (sem a linha para `custom*`) (aiwp-cmds.sh:1587) | abandon `origin has no developer` (caw-work.sh:1811) | difere: P aceita pré-adoção, M recusa | test_locks_open_names_a_missing_permanent_and_the_pre_adoption_base (test-git-flow.sh); test_open_custom_for_a_poc (test-aiwp-cmds.sh) | none |
| I-134 | Início do branch pelo flow | `flow start --repo <clone\|fonte> --remote <origin\|""> --kind <kind> <b>` → `base start from`; falha: `drop_clone`, die 1 `<repo>: <motivo>; nothing was created for <repo>` (aiwp-cmds.sh:1576-1580) | `flow start --repo <clone> <b>` → `base start _`; falha: abandon `refused: <motivo>` (caw-work.sh:1819-1820) | difere: argumentos `--remote`/`--kind` e mensagem | test_locks_open_starts_each_type_from_the_flow (test-git-flow.sh) | test_open_takes_the_base_from_the_flow (test-caw-work.sh) |
| I-135 | Linha `start:` de um fix | origem `tag=<t>`: `start: <b> starts from the last version of <base>, <t> (<short>)`; versioned sem tag: `start: <b> starts from the tip of <base>, which has no version tag yet (<short>)` (aiwp-cmds.sh:1588-1589) | — | só P | test_open_fix_main_starts_from_the_remote_main (test-aiwp-cmds.sh); test_locks_open_starts_each_type_from_the_flow (test-git-flow.sh) | none |
| I-136 | Base de fix registrada | versioned: `aiwp.start` = commit de início do flow, mesmo com `--resume` (aiwp-cmds.sh:1583) | `fix-qa/*`/`fix-main/*` não retomado: `caw.start` = HEAD após o switch (caw-work.sh:1839) | difere: P grava também na retomada | test_open_fix_main_records_its_migration (test-aiwp-cmds.sh) | test_open_takes_the_base_from_the_flow (test-caw-work.sh); test_migration_open_and_command (test-caw-work.sh) |
| I-137 | Branch já no remoto: leitura | `git ls-remote --exit-code origin refs/heads/<b>` sem `timeout`; erro de leitura conta como ausente; sem remoto, `origin` é a fonte local e conta o branch local dela (aiwp-cmds.sh:1592) | ls-remote de I-102 (`with_timeout 60`); falha: abandon `could not read origin` (caw-work.sh:1815-1816) | difere: P sem timeout e trata erro como ausente | none | none |
| I-138 | Branch no remoto sem `--resume` | `drop_clone`, die 1 `<b> already exists on the remote of <repo>: choose another --branch (or --resume to go on with it)` (aiwp-cmds.sh:1593-1596) | abandon `<b> is on origin already with no clone here: choose another slug (or --resume to go on with it)` (caw-work.sh:1824) | difere: texto | test_resume_opens_the_remote_branch_when_the_folder_is_gone (test-aiwp-cmds.sh) | test_open_refuses_bad_names (test-caw-work.sh); test_open_resume (test-caw-work.sh) |
| I-139 | Branch no remoto com `--resume` | `timeout 120 git fetch -q origin +refs/heads/<b>:refs/remotes/origin/<b>`; falha: die 1 `could not fetch <b> from the remote of <repo>: nothing was created for <repo>`; início `origin/<b>` (aiwp-cmds.sh:1597-1602) | exige `refs/remotes/origin/<b>` do fetch anterior, senão abandon `could not fetch <b> from origin`; início `refs/remotes/origin/<b>` (caw-work.sh:1825-1827) | difere: P busca de novo, M usa o fetch geral | test_resume_opens_the_remote_branch_when_the_folder_is_gone (test-aiwp-cmds.sh) | test_open_resume (test-caw-work.sh) |
| I-140 | `--resume` sem o branch no remoto | `attention: <b> is not on the remote of <repo>: it starts from <base>` (aiwp-cmds.sh:1604) | `attention: <b> is not on origin: it starts from origin/<base>` (caw-work.sh:1829) | difere: texto | test_resume_opens_the_remote_branch_when_the_folder_is_gone (test-aiwp-cmds.sh) | test_open_resume (test-caw-work.sh) |
| I-141 | Criação do branch | `git checkout -q -b <b> <start>`, depois `git branch -q --unset-upstream` (aiwp-cmds.sh:1606, 1609) | `git switch -q --no-track -c <b> <start>` (caw-work.sh:1831) | igual | test_open_creates_a_pushed_clone (test-aiwp-cmds.sh) | test_open_pushes_a_branch_with_hooks (test-caw-work.sh) |
| I-142 | Upstream do branch | nunca: sem upstream (aiwp-cmds.sh:1609) | retomado: `--set-upstream-to=origin/<b>`; novo: `push -u` (caw-work.sh:1844, 1847) | difere: M configura upstream | none | test_open_pushes_a_branch_with_hooks (test-caw-work.sh); test_open_resume (test-caw-work.sh) |
| I-143 | Outros branches locais do clone | apagados só num fix (versioned) (aiwp-cmds.sh:1610-1616) | apagados sempre (caw-work.sh:1832-1834) | difere: sempre vs só fix | test_open_fix_main_starts_from_the_remote_main (test-aiwp-cmds.sh) | test_open_pushes_a_branch_with_hooks (test-caw-work.sh) |
| I-144 | Fonte registrada | `aiwp.source=<fonte>` (aiwp-cmds.sh:1549) | — | só P | test_open_names_a_nested_repo_after_its_path (test-aiwp-cmds.sh) | none |
| I-145 | Branch registrado | `aiwp.branch`, logo após o clone (aiwp-cmds.sh:1550) | `caw.branch`, após o switch (caw-work.sh:1835) | difere: chave e momento | none | test_open_pushes_a_branch_with_hooks (test-caw-work.sh) |
| I-146 | Base registrada | `aiwp.base` (de `flow start`) (aiwp-cmds.sh:1581) | `caw.base` (caw-work.sh:1836) | difere: chave | test_open_creates_a_pushed_clone (test-aiwp-cmds.sh) | test_open_takes_the_base_from_the_flow (test-caw-work.sh) |
| I-147 | Dono num clone novo | `own_clone` logo após o clone (aiwp-cmds.sh:1551) | `own_clone` após a base (caw-work.sh:1837) | igual | test_stop_check_asks_only_the_owner_of_the_clone (test-aiwp-cmds.sh) | test_open_records_the_session_as_owner (test-caw-work.sh) |
| I-148 | Work do fix num clone de way down | `aiwp.fix=<work do fix>` (aiwp-cmds.sh:1552) | — | só P | none | none |
| I-149 | Lease de um branch retomado | `aiwp.pushed` = HEAD (aiwp-cmds.sh:1608) | `caw.pushed` = HEAD (caw-work.sh:1845) | igual | test_resume_opens_the_remote_branch_when_the_folder_is_gone (test-aiwp-cmds.sh) | test_open_resume (test-caw-work.sh) |
| I-150 | Hooks e drivers no clone novo | `write_hooks` após o checkout (aiwp-cmds.sh:1617) | `write_hooks` após registrar dono e start (caw-work.sh:1840) | igual | test_open_creates_a_pushed_clone (test-aiwp-cmds.sh) | test_open_pushes_a_branch_with_hooks (test-caw-work.sh) |
| I-151 | `write_hooks`: pasta dos hooks | carrega `scripts/lib/flow-hooks.sh` (ausente: die 1 `scripts/lib/flow-hooks.sh not found`); `flow_hooks_dir`; falha: die 1 `the hooks of <clone> could not be written` (aiwp-cmds.sh:516-519) | idem com `workspace/scripts/lib/flow-hooks.sh` (ausente: die 1 `workspace/scripts/lib/flow-hooks.sh not found`) (caw-work.sh:641-645) | igual | test_open_repairs_the_hooks_of_an_old_clone (test-aiwp-cmds.sh) | test_open_repairs_the_hooks_of_an_old_clone (test-caw-work.sh) |
| I-152 | Hooks escritos | pre-commit, post-commit, post-merge, post-rewrite, pre-push, todos `chmod +x` (aiwp-cmds.sh:520-525) | os mesmos cinco, `chmod +x` (caw-work.sh:646-651) | igual | test_open_repairs_the_hooks_of_an_old_clone (test-aiwp-cmds.sh) | test_open_pushes_a_branch_with_hooks (test-caw-work.sh) |
| I-153 | post-commit | `# Written by scripts/aiwp-cmds.sh open: pushes the branch after each commit.` + `exec bash <script> _autopush "$(git rev-parse --show-toplevel)"` (aiwp-cmds.sh:520) | `# Written by tests/caw-work.sh open: pushes the branch after each commit.` + mesma linha (caw-work.sh:647) | igual | test_every_commit_is_pushed (test-aiwp-cmds.sh) | test_every_commit_is_pushed (test-caw-work.sh) |
| I-154 | post-merge | `... pushes the branch after a merge or a pull.` + `_autopush <toplevel>` (aiwp-cmds.sh:522) | idem (caw-work.sh:648) | igual | test_a_merge_is_pushed (test-aiwp-cmds.sh) | test_a_merge_is_pushed (test-caw-work.sh) |
| I-155 | post-rewrite | `... pushes the branch after a rebase or an amend.` + `_autopush <toplevel>` sem o tipo (aiwp-cmds.sh:521) | `... pushes the branch at the end of a rebase.` + `_autopush <toplevel> "$1"` (o tipo: amend ou rebase) (caw-work.sh:649) | difere: M passa o tipo do rewrite | test_every_commit_is_pushed (test-aiwp-cmds.sh) | test_rebase_pushes_at_the_end (test-caw-work.sh) |
| I-156 | pre-push | `# Written by scripts/aiwp-cmds.sh open: checks what leaves the machine.` + `exec bash <script> _prepush <toplevel> "$1"` (aiwp-cmds.sh:523) | `# Written by tests/caw-work.sh open: refuses developer, qa, main, tags and force; scans what leaves for company terms.` + mesma linha exec (caw-work.sh:650) | difere: só o comentário; a chamada é a mesma | test_prepush_refuses_bases_env_files_and_secrets (test-aiwp-cmds.sh) | test_protected_refs_are_refused (test-caw-work.sh) |
| I-157 | pre-commit | `# Written by scripts/aiwp-cmds.sh open: the commit lock of the git flow.` + `exec bash <script> _precommit <toplevel>` (aiwp-cmds.sh:524) | `# Written by tests/caw-work.sh open: the commit lock of the git flow in a session.` + mesma linha exec (caw-work.sh:646) | difere: só o comentário; a chamada é a mesma | test_open_repairs_the_hooks_of_an_old_clone (test-aiwp-cmds.sh) | test_open_takes_the_base_from_the_flow (test-caw-work.sh) |
| I-158 | Caminho do script nos hooks | `printf %q` de `$root/scripts/aiwp-cmds.sh` (aiwp-cmds.sh:515) | `printf %q` de `$script` (caw-work.sh:535) | difere: ver I-047 | none | test_open_pushes_a_branch_with_hooks (test-caw-work.sh) |
| I-159 | Merge driver do índice | carrega `scripts/lib/index-driver.sh` (ausente: die 1 `scripts/lib/index-driver.sh not found`); `index_driver_configure <clone> $root/scripts/index.py`; falha: die 1 `the merge driver of the index could not be configured in <clone>` (aiwp-cmds.sh:528-531) | `index_lib` + `index_driver_configure <clone> $root/workspace/scripts/index.py`, mesma mensagem de falha (caw-work.sh:654-655) | igual | test_open_creates_a_pushed_clone (test-aiwp-cmds.sh); test_open_custom_for_a_poc (test-aiwp-cmds.sh) | test_run_merges_an_index_only_with_its_driver (test-caw-work.sh) |
| I-160 | Merge driver dos registros de migração | — | com `workspace/scripts/lib/flow-migration.sh` legível: `migration_driver_configure <clone> $root/workspace/scripts/flow-migration.py`; falha: die 1 `the merge driver of the migration records could not be configured in <clone>`; lib ausente: pula (caw-work.sh:656-662) | só M | none | test_migration_an_adapted_step_merges_with_the_next_fix (test-caw-work.sh) |
| I-161 | Cópia dos arquivos de env | `copy_env_files`: `find` de `.env` e `local.settings.json` (pula `.git`, `node_modules`, `.terraform`), exclui os de repos aninhados (`projects_find_repos`), não sobrescreve, `mkdir -p` + `cp -p`, imprime `copied: <rel>` (aiwp-cmds.sh:536-552, 1618) | — | só P | test_open_creates_a_pushed_clone (test-aiwp-cmds.sh); test_open_a_poc_of_its_own (test-custom-repos.sh) | none |
| I-162 | Idioma: sem arquivo na raiz ou sem `language` válido | — | nada, em silêncio (caw-work.sh:679, 725-727) | só M | none | test_open_without_a_root_language_writes_nothing (test-caw-work.sh) |
| I-163 | Idioma: arquivo do clone não ignorado pelo git | — | `attention: the preferred language was not copied: git does not ignore the .claude/settings.local.json of the clone` (caw-work.sh:680, 733-735) | só M | none | test_open_copies_the_language_only_where_git_ignores_it (test-caw-work.sh) |
| I-164 | Idioma: `.claude` do clone não é pasta | — | `attention: the preferred language was not copied: .claude of the clone is not a folder` (caw-work.sh:736-738) | só M | none | none |
| I-165 | Idioma: arquivo do clone não é objeto JSON | — | `attention: the .claude/settings.local.json of the clone is not a JSON object: left as it is, without the preferred language` (caw-work.sh:740-744) | só M | none | test_open_merges_the_language_into_the_clone_file (test-caw-work.sh) |
| I-166 | Idioma: clone já tem `language` | — | mantém, em silêncio (caw-work.sh:745-746) | só M | none | test_open_merges_the_language_into_the_clone_file (test-caw-work.sh) |
| I-167 | Idioma: cópia | — | grava `language` mantendo as outras chaves, atômico (temp + `os.replace`), imprime `language: <l> (from the root .claude/settings.local.json)` (caracteres não imprimíveis como `?`) (caw-work.sh:747-750) | só M | none | test_open_copies_the_preferred_language (test-caw-work.sh) |
| I-168 | Idioma: falha do Python | — | `attention: the preferred language was not copied into the clone`; open segue (caw-work.sh:681) | só M | none | none |
| I-169 | Identidade do registro de execução | open não faz (run faz no 1º uso) | `record_init`: com run-record.py, `python3 -I -B run-record.py init --root <root> --clone <clone> --base <clone_base>`; falha: `attention: the execution record of the clone was not started: <why>`; open segue (caw-work.sh:764-770, 1842) | só M | none | test_open_and_run_keep_the_execution_record (test-caw-work.sh) |
| I-170 | Primeiro push | `push_branch` (lease do último sha empurrado); ok: `pushed: <b>`; falha: `attention: the first push of <b> failed; run: bash scripts/aiwp-cmds.sh push <work>/<nome>` (aiwp-cmds.sh:1621-1625) | `timeout 120 git push -q -u origin HEAD:refs/heads/<b>`, pelo hook pre-push; ok: `caw.pushed=HEAD`, `pushed: <b>`; falha: `attention: the first push of <b> failed (above); the next commit pushes it again` (caw-work.sh:1847-1852) | difere: mecanismo e mensagem de falha | test_open_creates_a_pushed_clone (test-aiwp-cmds.sh) | test_open_pushes_a_branch_with_hooks (test-caw-work.sh) |
| I-171 | Mensagem de retomada | `resumed: <b> from the remote (<short>)`, nada empurrado (aiwp-cmds.sh:1619-1620) | `resumed: <b> from origin (<short>)`, nada empurrado (caw-work.sh:1843-1846) | difere: texto | test_resume_opens_the_remote_branch_when_the_folder_is_gone (test-aiwp-cmds.sh) | test_open_resume (test-caw-work.sh) |
| I-172 | Linha final do clone | `path: .work/clones/<work>/<nome>` por repo (aiwp-cmds.sh:1626) | `path: .work/clones/<work>/claude-cli-agents-workspace` (caw-work.sh:1855) | igual | test_open_creates_a_pushed_clone (test-aiwp-cmds.sh) | test_open_pushes_a_branch_with_hooks (test-caw-work.sh) |
| I-173 | Migração de um fix: quando | uma vez, depois de todos os clones, se versioned, inclusive com todos reabertos (reabertura sem commit novo): `open_migration <work>` (aiwp-cmds.sh:1628) | por clone novo `fix-qa/*`/`fix-main/*`, depois do primeiro push ou da retomada (`--resume`, que não grava `caw.start`: a base vem do merge-base com `origin/<alvo>`, lib/flow-migration.sh:190-196); nunca num reaberto: `caw_migration_open <work> <clone>` (caw-work.sh:1854) | difere: P roda também na reabertura | test_open_fix_main_records_its_migration (test-aiwp-cmds.sh) | test_migration_open_and_command (test-caw-work.sh) |
| I-174 | Migração: onde se escreve | `migration_create "$root" "$root/scripts/flow-migration.py" "$custom_root" migration <work>`: entrada e guia em `custom/migration/`, commit em `custom/` (`chore(migration): create <work>`), `CUSTOM_OWN` + `push_custom` (aiwp-cmds.sh:1656-1664) | `caw_migration_lib`, `caw_migration_at <clone> <clone>`, `migration_create "$root" "$MIGRATION_WRITER" <clone> "$MIGRATION_DIR" <work>`: commit no próprio clone, empurrado pelos hooks (flow.sh:2002-2008) | difere: `custom/` + push próprio vs o clone | test_open_fix_main_records_its_migration (test-aiwp-cmds.sh) | test_migration_open_and_command (test-caw-work.sh); test_open_takes_the_base_from_the_flow (test-caw-work.sh) |
| I-175 | Migração: peças ausentes | `attention: migration: scripts/flow-migration.py or scripts/lib/flow-migration.sh not found: no migration record of <work>`; `custom/` não é repo: `attention: migration: custom/ is not a git repo: no migration record of <work>` (aiwp-cmds.sh:1647-1654) | `caw_migration_lib`: `attention: migration: workspace/scripts/flow-migration.py or workspace/scripts/lib/flow-migration.sh not found: the records of the fix are left aside`, return 1; `caw_migration_open` volta 0 (flow.sh:1902-1904, 2004) | difere: textos; o caso de `custom/` só em P | none | none |
| I-176 | Migração: escrita recusada | `attention: migration: the record of <work> was not written (above); the open stands` (aiwp-cmds.sh:1659-1662) | `attention: migration: the record of <work> was not written (above); the open stands` (flow.sh:2006-2007) | igual | none | none |
| I-177 | Migração: trailer do commit | `MIGRATION_TRAILER` vazio, ou `[#automatic-agent-commit]` com `CLAUDECODE` (aiwp-cmds.sh:1657-1658) | idem em `caw_migration_lib` (flow.sh:1921-1923) | igual | none | none |
| I-1402 | Open de vários repos que falha num repo depois do primeiro clone | sem fix, `source_repo` de cada repo só roda no laço; num fix, um erro de `fetch_start_refs`/`flow start`/branch no remoto: o `die` remove só aquele clone (`nothing was created for <repo>`); os clones anteriores ficam abertos e empurrados, sem `.request`, sem move da request e sem `open_migration` (aiwp-cmds.sh:1520-1627) | — (um repo só) | só P | none | none |

### 1.4 open --request e o início da request

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-178 | Quem move o request para `doing` | o próprio `open --request` (request em to-do), depois de todos os clones abertos: `request_to_doing` (aiwp-cmds.sh:1632) | `start <name>` na raiz, antes de open (fatia C); open nunca move | difere: no open vs comando separado antes | test_open_request_moves_it_to_doing_once (test-aiwp-cmds.sh) | test_open_request_refusals (test-caw-work.sh); test_start_moves_the_request_and_pushes (test-caw-work.sh) |
| I-179 | Request ainda não iniciado | — (open o inicia) | clone novo: `maintainers/requests/doing/<name>.md` ausente em `origin/developer` → abandon `maintainers/requests/doing/<name>.md is not on origin/developer: run bash tests/caw-work.sh start <name> first` (após clone e fetch; nada fica) (caw-work.sh:1812-1814) | só M | none | test_open_request_refusals (test-caw-work.sh) |
| I-180 | Checagem num clone reaberto | `resolve_request` roda sempre, antes de qualquer clone (aiwp-cmds.sh:1508-1512) | só `check_request_record`; a presença em `origin/developer` não é checada (caw-work.sh:1778) | difere: M checa menos na reabertura | test_open_request_moves_it_to_doing_once (test-aiwp-cmds.sh) | test_open_request_refusals (test-caw-work.sh) |
| I-181 | Formas do nome | `<name>`, `<name>.md`, `request:<name>`, ou `custom/requests/to-do\|doing/<name>.md` (prefixo `<root>/` e `./` aceitos) (aiwp-cmds.sh:982-996) | `request_name`: só `<name>` ou `<name>.md` (caw-work.sh:846-851, 1769-1772) | difere: P aceita `request:` e caminho | test_open_request_moves_it_to_doing_once (test-aiwp-cmds.sh) | test_open_request_refusals (test-caw-work.sh) |
| I-182 | Caminho fora de to-do/doing | die 2 `--request is a name of the index of custom/, or its file in custom/requests/to-do/ or custom/requests/doing/: <given>` (aiwp-cmds.sh:990) | qualquer `/` falha o padrão: die 2 `<name> is one request of the index of maintainers/ (its name, with or without .md; no folder, not README): <given>` (caw-work.sh:848-849) | difere: texto e formas | test_open_request_refuses_before_anything_is_created (test-aiwp-cmds.sh) | test_open_request_refusals (test-caw-work.sh) |
| I-183 | Nome fora do padrão | die 2 `--request names one request of the index of custom/: <given>` (aiwp-cmds.sh:997) | die 2 (mensagem de I-182); também recusa `README` (caw-work.sh:848) | difere: M recusa README | none | test_open_request_refusals (test-caw-work.sh) |
| I-184 | Pré-requisitos do índice | `require_custom_index`: `custom/` não é repo: die 1 `custom/ is not a git repo: the request cannot move (bash scripts/setup-claude.sh clones it); nothing was changed`; sem index.py: die 1 `scripts/index.py not found: the request cannot move; nothing was changed`; sem lib: die 1 `scripts/lib/index-driver.sh not found` (aiwp-cmds.sh:810-817, 998) | — | só P | none | none |
| I-185 | Entrada no índice | `request_entry`: `index show request:<name> --json`; exit 2: die 1 `request not found in the index of custom/: <name> (<msg>); nothing was created`; outro erro: die 1 `the index of custom/ cannot be read: <msg> (bash scripts/aiwp-cmds.sh index check); nothing was created`; sem entrada: die 1 `the index of custom/ gave no entry for request:<name>; ...` (aiwp-cmds.sh:821-830) | — | só P | test_open_request_refuses_before_anything_is_created (test-aiwp-cmds.sh) | none |
| I-186 | Pasta do caminho diferente do status | die 1 `request:<name> is <status> (<path>), not in <folder>/; nothing was created` (aiwp-cmds.sh:1001) | — | só P | test_open_request_refuses_before_anything_is_created (test-aiwp-cmds.sh) | none |
| I-187 | Em to-do com arquivo em doing/ | die 1 `custom/requests/doing/<name>.md exists: that request is in progress (/request <name> resumes it or starts over); nothing was created` (aiwp-cmds.sh:1004-1005) | — | só P | test_open_request_refuses_before_anything_is_created (test-aiwp-cmds.sh) | none |
| I-188 | Elegibilidade | `index eligible request:<name>`: 0 segue; 3 sem `--start-anyway`: die 1 `request:<name> starts only with the person's decision: <motivos>; /request asks it (open --start-anyway); nothing was created`; outro: die 1 `<última linha>; nothing was created` (aiwp-cmds.sh:1006-1014) | em `start` (fatia C); open não checa | difere: no open vs no start | test_open_request_refuses_before_anything_is_created (test-aiwp-cmds.sh); test_open_request_start_anyway (test-aiwp-cmds.sh) | test_start_checks_the_eligibility (test-caw-work.sh) |
| I-189 | Request escrito à mão: ignorado pelo git | `custom/<rel> is ignored by git in custom/: it cannot be committed; change custom/.gitignore or rename it; nothing was created` (aiwp-cmds.sh:852-853) | — | só P | test_open_request_refuses_when_the_scan_cannot_run (test-aiwp-cmds.sh) | none |
| I-190 | Request escrito à mão: varredura de segredos | `scan_custom_file` dos arquivos mudados (`AIWP_DOCKER`, `AIWP_VALIDATE`); segredo: die 1 `custom/<files> holds a secret (the scan above): take it out, then run it again; ...` (aiwp-cmds.sh:854-857) | — | só P | test_open_request_with_a_secret_is_refused_with_nothing_changed (test-aiwp-cmds.sh) | none |
| I-191 | Request escrito à mão: varredura não rodou | die 1 `the secret scan of custom/<rel> did not run (<why>): a request written by hand is committed only after the scan passes. Start Docker and run it again, or commit it and requests/index.json by path in custom/ yourself (guard-bash asks you to confirm), then run it again; ...` (aiwp-cmds.sh:858) | — | só P | test_open_request_refuses_when_the_scan_cannot_run (test-aiwp-cmds.sh) | none |
| I-192 | Request escrito à mão: commit de prova | `index_commit_object ... probe <shape> HEAD requests/index.json <rel>`; exit 1: die 1 `custom/<rel> and requests/index.json cannot be committed as request:<name> alone: <saída> commit the other changes of custom/requests/index.json first (another session's?); ...`; ok: imprime os blobs dos dois arquivos (aiwp-cmds.sh:860-865) | — | só P | test_open_request_commits_a_changed_request_then_moves_it (test-aiwp-cmds.sh) | none |
| I-193 | Request em doing: arquivo commitado | `require_committed_request`: não rastreado: die 1 `custom/<rel> is not committed in custom/: commit it by path first (git -C custom add, then commit); nothing was changed`; com mudanças: die 1 `custom/<rel> has changes not committed: commit them by path in custom/ first; nothing was changed` (aiwp-cmds.sh:771-779, 1017) | — (I-179 exige o arquivo em `origin/developer`) | só P | none | none |
| I-194 | Request em dev, qa ou main | die 1 `request:<name> is in <status>: it was merged and does not run again; nothing was created` (aiwp-cmds.sh:1018) | não checado pelo open | só P | test_open_request_refuses_before_anything_is_created (test-aiwp-cmds.sh) | none |
| I-195 | Request no arquivo morto | die 1 `request:<name> is <status>, in the archive: it does not run; nothing was created` (aiwp-cmds.sh:1019) | não checado pelo open | só P | none | none |
| I-196 | A work registra outro request | die 1 `.work/clones/<work> records another request (<other>): use another <work>; nothing was created` (aiwp-cmds.sh:1021-1023) | `check_request_record`: die 1 `.work/clones/<work> records another request (<other>): use another branch; nothing was created` (caw-work.sh:1719-1721) | difere: conselho (work vs branch) | test_open_request_refuses_before_anything_is_created (test-aiwp-cmds.sh) | test_open_request_refusals (test-caw-work.sh) |
| I-197 | Outra work registra o request | die 1 `custom/requests/doing/<name>.md is in progress in .work/clones/<other>: resume it there, or start over (bash scripts/aiwp-cmds.sh close <other> --discard --start-over); nothing was created` (aiwp-cmds.sh:1024-1027) | die 1 `maintainers/requests/doing/<name>.md is in progress in .work/clones/<other>: resume it there, or start over (bash tests/caw-work.sh close <other> --discard --start-over); nothing was created` (caw-work.sh:1722-1725) | difere: caminho e comando | test_open_request_refuses_before_anything_is_created (test-aiwp-cmds.sh) | test_open_request_refusals (test-caw-work.sh) |
| I-198 | Momento das checagens | todas antes do primeiro clone (aiwp-cmds.sh:1508-1512) | `check_request_record` antes de criar; a de `origin/developer` após clonar e buscar, com limpeza (caw-work.sh:1793, 1812) | difere: M clona antes de uma checagem | test_open_request_refuses_before_anything_is_created (test-aiwp-cmds.sh) | test_open_request_refusals (test-caw-work.sh) |
| I-199 | Commit do request escrito à mão | `commit_pending`: blobs mudaram desde a varredura: die 1 `custom/<rel> or requests/index.json changed after the secret scan: nothing committed in custom/; <after>`; commit `chore(requests): add <name>` com corpo `- written by hand, committed as it was by open --request for .work/clones/<work>`, shape `--add` ou `--edited`; recusado: die 1 `the commit of custom/<rel> and its entry was refused (above): nothing committed in custom/; <after>` (aiwp-cmds.sh:870-876, 1420-1421) | — | só P | test_open_request_commits_an_untracked_request_then_moves_it (test-aiwp-cmds.sh); test_open_request_commits_a_changed_request_then_moves_it (test-aiwp-cmds.sh) | none |
| I-200 | Commit de start | `commit_move` to-do → doing em `custom/`, depois dos clones: título `chore(requests): start <name>`, corpo `- in progress: .work/clones/<work>, branch <b>, repos <repos>`, shape `request:<name> --to doing`, push de `custom/` (aiwp-cmds.sh:1422, 908-929) | feito por `start` na raiz em `developer`, antes do open (fatia C) | difere: repo, momento e autor | test_open_request_moves_it_to_doing_once (test-aiwp-cmds.sh) | test_start_moves_the_request_and_pushes (test-caw-work.sh) |
| I-201 | Start pela decisão da pessoa | `--start-anyway` → `index move ... --start-anyway`; corpo ganha `- started by the person's decision, out of: <motivos>` (de `index history`) (aiwp-cmds.sh:1417, 918-921, 933-935) | em `start --start-anyway` (fatia C) | difere: no open vs no start | test_open_request_start_anyway (test-aiwp-cmds.sh) | test_start_anyway_by_the_owners_decision (test-caw-work.sh) |
| I-202 | Texto "depois" das recusas do start | `the clones stay open: run the same open again, or close them with bash scripts/aiwp-cmds.sh close <work> --discard` (aiwp-cmds.sh:1418) | — | só P | test_open_request_refuses_a_commit_that_is_not_the_move_alone (test-aiwp-cmds.sh) | none |
| I-203 | Trailer de agente nos commits de `custom/` | `[#automatic-agent-commit]` com `CLAUDECODE` (aiwp-cmds.sh:884) | ver fatia C (start) | só P | test_open_request_moves_it_to_doing_once (test-aiwp-cmds.sh) | none |
| I-204 | Request já em doing ao reabrir | `push_custom`: empurra só commits de transição deixados sem push por uma execução parada (aiwp-cmds.sh:1632) | nada empurrado (caw-work.sh:1786) | só P | test_a_request_commit_left_unpushed_is_pushed_by_the_rerun (test-aiwp-cmds.sh) | none |
| I-205 | Reset de steps feitos fora do branch | `open_steps_reset <name> <repo>=<clone>...`: só se algum step `done` tem `sha`; `head_record "chore(requests): steps of <name> reset" ... steps-reset request:<name> --at <at>`; falha: `attention: the steps of request:<name> could not be checked against the work branch (above): bash scripts/aiwp-cmds.sh index steps-reset <name> --at <at>` (aiwp-cmds.sh:1190-1203, 1529-1532, 1634) | — (os registros de step vivem no work branch) | só P | test_open_resets_the_steps_a_new_branch_lacks (test-aiwp-cmds.sh) | none |
| I-206 | Work diferente da do start | em doing: lê o corpo do último `chore(requests): start <name>` de `custom/`; work diferente: `attention: request:<name> started in .work/clones/<started>: its Docker copy keeps its group and ports only under that name (open <started> <repo>... --request <name> --resume)` (aiwp-cmds.sh:1208-1214, 1635) | — | só P | test_resume_opens_the_remote_branch_when_the_folder_is_gone (test-aiwp-cmds.sh) | none |
| I-207 | Registro `.request` da work | `custom/requests/doing/<name>.md` em `.work/clones/<work>/.request`, no fim (aiwp-cmds.sh:1636) | `record_request`: `maintainers/requests/doing/<name>.md`, no fim ou na reabertura (caw-work.sh:1730, 1786, 1856) | difere: prefixo | test_open_request_moves_it_to_doing_once (test-aiwp-cmds.sh) | test_open_request_refusals (test-caw-work.sh) |
| I-208 | Mensagem do request | `request: custom/requests/doing/<name>.md (in progress in .work/clones/<work>)` (aiwp-cmds.sh:1637) | `request: maintainers/requests/doing/<name>.md (in progress in .work/clones/<work>)` (caw-work.sh:1731) | difere: prefixo | test_open_request_moves_it_to_doing_once (test-aiwp-cmds.sh) | test_start_moves_the_request_and_pushes (test-caw-work.sh) |
| I-209 | Efeito de um open que falha | o request não vai para doing (a move é a última coisa) (aiwp-cmds.sh:1629-1632) | o request já está em doing (start antes); fica sem work, aparece como `stale:` | difere: ordem start/open | test_open_request_refuses_before_anything_is_created (test-aiwp-cmds.sh) | test_status_names_the_request_and_the_stale_ones (test-caw-work.sh) |

### 1.5 run

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-210 | Forma do comando e texto de uso | `run <work>/<clone> [--level 1\|2\|3\|4\|production] [--class <class>] -- <command>...` (`aiwp-cmds.sh:1672`, uso `aiwp-cmds.sh:102`) | `run <work>[/<clone>] [--level ...] [--class <class>] -- <command>...` (`caw-work.sh:2063`, uso `caw-work.sh:121`) | difere: M aceita `<work>` sem `/<clone>` (clone padrão `claude-cli-agents-workspace`) | test_run_goes_through_the_execution_record (test-aiwp-cmds.sh) | test_open_and_run_keep_the_execution_record (test-caw-work.sh); test_usage (test-caw-work.sh) |
| I-211 | Sem argumento algum: `die 2 "$usage"` | `aiwp-cmds.sh:1674` | `caw-work.sh:2064` | igual | none | none |
| I-212 | `--level`/`--class` sem valor (último argumento): exit 2 com o uso | `aiwp-cmds.sh:1679-1680` | `caw-work.sh:2069` | igual | none | none |
| I-213 | Opção desconhecida antes de `--`: exit 2 com o uso | `aiwp-cmds.sh:1684` | `caw-work.sh:2070` | igual | test_run_goes_through_the_execution_record (test-aiwp-cmds.sh) | test_open_and_run_keep_the_execution_record (test-caw-work.sh) |
| I-214 | Sem `--`, ou `--` sem comando: exit 2 com o uso | `aiwp-cmds.sh:1687` | `caw-work.sh:2073` | igual | test_run_and_status (test-aiwp-cmds.sh) | test_run_refuses_paths_outside_the_clone_and_its_git_dir (test-caw-work.sh) |
| I-215 | Opções repetidas: acumuladas na ordem e repassadas a `run-record.py`, que decide | `options+=(...)` `aiwp-cmds.sh:1681` | `record_opts+=(...)` `caw-work.sh:2069` | igual | none | none |
| I-216 | Valor de `--level`/`--class` fora da lista: não validado aqui; `run-record.py run` sai 2 sem rodar | `aiwp-cmds.sh:1697` | `caw-work.sh:2097-2098` | igual | test_run_goes_through_the_execution_record (test-aiwp-cmds.sh) | test_open_and_run_keep_the_execution_record (test-caw-work.sh) |
| I-217 | Resolução do alvo (`clone_path`) | aceita caminho absoluto, `.work/clones/...` relativo à raiz ou `<work>/<clone>`; resolve o caminho físico (`physical`, `aiwp-cmds.sh:439-441`); exige `.work/clones/<work>/<clone>/` e ser o toplevel git (`aiwp-cmds.sh:444-458`) | só `<work>[/<clone>]`; valida o nome da work (`is_work_name` → `flow_common work-name`, `caw-work.sh:550`), o nome do clone (regex), caminho físico igual ao esperado (sem symlink) e `caw.branch` presente (`caw-work.sh:622-634`) | difere: P aceita caminhos e não exige clone de open; M valida nomes e exige clone de open | test_run_and_status (test-aiwp-cmds.sh) | test_run_refuses_paths_outside_the_clone_and_its_git_dir (test-caw-work.sh) |
| I-218 | Mensagens e códigos da resolução | `not found: <given>` (1); `refused: <given> is not a clone under .work/clones/<work>/` (1); `not a clone: <given>` (1) (`aiwp-cmds.sh:451-456`) | `<work> must be <yyyy-mm-dd>-<kebab-slug>: <given>` (2); `<clone> must be a folder name of .work/clones/<work>/: <given>` (2); `not found: .work/clones/<work>/<name>` (1); `not a clone made by open: .work/clones/<work>/<name>` (1) (`caw-work.sh:627-631`) | difere: textos; nome malformado sai 2 só em M | test_run_and_status (test-aiwp-cmds.sh) | test_run_refuses_paths_outside_the_clone_and_its_git_dir (test-caw-work.sh) |
| I-219 | Lista de permissões do comando (`refused_args`, um `python3 -I -` embutido que recebe o clone, o git dir e os remotos): só git listado, script do clone por `bash`/`sh`/`python3`, ferramentas listadas | — (roda qualquer comando) | `caw-work.sh:1862-2053`, chamado em `caw-work.sh:2076` | só M | none | test_run_refuses_what_is_not_on_its_list (test-caw-work.sh); test_run_allows_its_list (test-caw-work.sh) |
| I-220 | git: subcomandos `add commit status diff log show restore switch checkout branch merge rebase reset stash mv rm rev-parse ls-files blame cherry-pick revert fetch grep config`, cada um com opções longas, longas com valor, flags curtas e curtas com valor casadas exatamente (sem abreviação; grupo de flags curtas letra a letra; `-<n>` em log/show); fora: `git <sub> <arg>: not on run's list of options for git <sub>` ou `git <sub> <arg>: -<l> is not on run's list of options for git <sub>` | — | `GIT_OPTIONS` `caw-work.sh:1881-1906`; `git_positionals` `caw-work.sh:1946-1973` | só M | none | test_run_refuses_abbreviated_and_grouped_options (test-caw-work.sh); test_run_allows_its_list (test-caw-work.sh) |
| I-221 | git sem subcomando listado (push, ls-remote, opção global como `--git-dir`): `git <x>: not on run's list: run it as a plain command (the permission mode decides)` | — | `caw-work.sh:1868`, `caw-work.sh:1978-1979` | só M | none | test_run_refuses_what_is_not_on_its_list (test-caw-work.sh) |
| I-222 | git fetch só de remoto nomeado do clone; rebase com no máximo um upstream; config só leitura: `git fetch: name a remote of the clone (<lista>), not a path or URL`; `git rebase: one upstream ref at most`; `git config: only --get, --get-all, --list or -l` | — | `caw-work.sh:1983-1988` | só M | none | test_run_refuses_abbreviated_and_grouped_options (test-caw-work.sh) |
| I-223 | `bash`/`sh`/`python3`: só um arquivo de script do clone; python3 aceita antes só `-I`, `-B`, `-IB`, `-BI`, e `-m pytest\|unittest`; mensagens `<name> runs a script file of the clone, with no option before it` / `... with only -I or -B before it`, `python3 -m: only pytest or unittest`, `<arg> is not a script file of the clone` | — | `script_reason` `caw-work.sh:1993-2008` | só M | none | test_run_refuses_what_is_not_on_its_list (test-caw-work.sh); test_run_allows_its_list (test-caw-work.sh) |
| I-224 | Ferramentas permitidas `shellcheck shfmt ruff markdownlint-cli2 sha256sum wc diff cat head tail ls grep find mkdir touch cp mv rm chmod`; outro programa (sed, perl, node, env, sort...): `<name>: not on run's list: ...` | — | `TOOLS` `caw-work.sh:1867-1870`; `caw-work.sh:2017-2018` | só M | none | test_run_refuses_what_is_not_on_its_list (test-caw-work.sh); test_run_refuses_abbreviated_and_grouped_options (test-caw-work.sh) |
| I-225 | `find` com `-exec -execdir -ok -okdir -delete -fprint -fprint0 -fprintf -fls`: `find <x> runs, deletes or writes: not on run's list...` | — | `caw-work.sh:1876`, `caw-work.sh:2019-2021` | só M | none | test_run_refuses_what_is_not_on_its_list (test-caw-work.sh) |
| I-226 | `rm`/`mv` (ou `chmod -R`) sobre o próprio clone: `<name> on the clone itself` | — | `caw-work.sh:2022-2028` | só M | none | test_run_refuses_paths_outside_the_clone_and_its_git_dir (test-caw-work.sh) |
| I-227 | Caminhos nos argumentos: cada argumento, o valor de `--opt=value` e cada valor colado de opção curta deve resolver (symlinks seguidos) dentro do clone e fora do git dir (comparação sem caixa; `.git` e o git dir real); `/dev/null` e vazio passam; `~` recusado. Mensagens `<arg>: a path outside the clone`, `a path under ~ is outside the clone`, `a path in the clone's git dir (.git, its hooks and config)` | — | `path_reason`/`candidates` `caw-work.sh:1919-1941`; laço `caw-work.sh:2043-2048` | só M | none | test_run_refuses_paths_outside_the_clone_and_its_git_dir (test-caw-work.sh) |
| I-228 | Um `--accept-terms` em qualquer lugar do comando: `--accept-terms: the owner confirms it: run it as a plain command (the settings ask the owner)` | — | `caw-work.sh:2040-2041` | só M | none | test_accept_terms_keeps_the_hard_refusals (test-caw-work.sh) |
| I-229 | Recusa da lista: `refused: nothing was run:` seguido dos motivos (stderr), exit 1; a checagem que não roda: `error: the argument check did not run`, exit 1 | — | `caw-work.sh:2076-2080` | só M | none | test_run_refuses_what_is_not_on_its_list (test-caw-work.sh) |
| I-230 | Exporta `AIWP_TERMS_FILE` com a lista de termos achada (`terms_list "$root"`) quando não está definido, para `tests/check.sh` no clone | — | `caw-work.sh:2081-2084` | só M | none | test_run_allows_its_list (test-caw-work.sh) |
| I-231 | Prova de um clone do fluxo: comando igual, palavra por palavra, a um do plano `caw.proof` (`proof_due`) roda por `proof_run`: `proof: <cmd>: failed (exit N) on <sha12>; nothing recorded`; `proof: <cmd>: passed on <sha12>, recorded for its publication` (grava no ledger de `workspace/scripts/check-ledger.sh`, `LEDGER_ROOT=<clone>`, chave por `ledger_hash` de `caw-proof`, sha e comando); ou `proof: <cmd>: passed, but not on <sha12> alone (...): nothing recorded; commit, then run it again`; sai com o código do comando, sem `run-record.py` | — | `caw-work.sh:2087-2090`; `flow.sh:281-330` | só M | none | test_promote_main_and_the_cycle_close (test-caw-work.sh); test_down_stops_on_a_conflict (test-caw-work.sh); test_bugfix_qa (test-caw-work.sh) |
| I-232 | `git merge` por run (`run_merge`): recusa antes de mesclar quando um caminho com `merge=aiwp-index` mudou e `merge.aiwp-index.driver` falta (`index_driver_require`, dica `bash tests/caw-work.sh open <branch> configures a clone open already`); `--abort` roda direto; depois de um merge que moveu HEAD, `index_check_changed` com `workspace/scripts/index.py`, falha → `error: the index check failed after the merge (above); the merge stands: a person, never the model, fixes the index in the clone (workspace/scripts/index.py) and commits` (exit 1); senão sai com o código do merge | — | `caw-work.sh:2092`, `caw-work.sh:2120-2156` | só M | none | test_run_merges_an_index_only_with_its_driver (test-caw-work.sh) |
| I-233 | Pasta corrente do comando: o clone (`cd "$clone"`) | `aiwp-cmds.sh:1690` (antes de qualquer outra checagem) | `caw-work.sh:2085` (depois da lista) | igual | test_run_and_status (test-aiwp-cmds.sh) | test_run_allows_its_list (test-caw-work.sh) |
| I-234 | Sem `run-record.py` na raiz: `exec "$@"` direto | procura `<root>/scripts/run-record.py` (`aiwp-cmds.sh:1691-1692`) | procura `<root>/workspace/scripts/run-record.py` (`record_py` `caw-work.sh:760`, `caw-work.sh:2095`) | difere: caminho do script (layout) | test_run_and_status (test-aiwp-cmds.sh) | test_run_allows_its_list (test-caw-work.sh) |
| I-235 | Clone sem `.work-branch-hash`: `run-record.py init --root <root> --clone <clone> --base <base>` antes, sem saída e sem parar | base = `aiwp.base --local` (vazio quando falta), falha ignorada (`aiwp-cmds.sh:1693-1696`) | base = `clone_base` (`caw.base` ou `developer`); `record_init` imprime `attention: the execution record of the clone was not started: ...`, descartado por `>/dev/null` (`caw-work.sh:2096`, `caw-work.sh:764-770`) | difere: base padrão `developer` só em M | test_run_goes_through_the_execution_record (test-aiwp-cmds.sh) | test_open_and_run_keep_the_execution_record (test-caw-work.sh) |
| I-236 | Execução pelo registro: `exec python3 -I -B <run-record.py> run --root <root> --clone <clone> --script "$1" <opções> -- <comando>`; saída e código do comando como são | `aiwp-cmds.sh:1697` | `caw-work.sh:2097-2098` | igual | test_run_goes_through_the_execution_record (test-aiwp-cmds.sh) | test_open_and_run_keep_the_execution_record (test-caw-work.sh) |
| I-237 | `run_recorded`: o mesmo registro sem `exec`, devolvendo o código (usado pelo merge) | — | `caw-work.sh:2103-2114` | só M | none | test_run_merges_an_index_only_with_its_driver (test-caw-work.sh) |
| I-1403 | `--level`/`--class` seguido direto de `--`: o `--` vira o valor da opção, e a primeira palavra do comando é lida como opção desconhecida (exit 2 com o uso, nada roda) | `aiwp-cmds.sh:1678-1684` | `caw-work.sh:2067-2070` | igual | test_run_goes_through_the_execution_record (test-aiwp-cmds.sh) | none |

### 1.6 status

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-238 | Argumento `<work>` | sem validação: `works=("$work_root/$1")`; nome inválido ou ausente dá `no clone under .work/clones/<arg>`, exit 0; argumentos extras ignorados (`aiwp-cmds.sh:1802`) | `is_work_name` ou `die 2 "usage: status [<work>]"` (`caw-work.sh:2329-2332`) | difere: M valida o nome (exit 2) | none | test_status (test-caw-work.sh) |
| I-239 | `status --help`/`-h` mostra o uso, exit 0 | — (tratado como nome de work, `aiwp-cmds.sh:1802`) | `caw-work.sh:2328` | só M | none | none |
| I-240 | Linha do request de cada work: `.work/clones/<work>  request=<rel>`, com `(missing)` quando o arquivo não existe na raiz; `work_request` lê a 1ª linha de `.work/clones/<work>/.request` e exige `<pasta doing>/<nome>` | `custom/requests/doing/` (`aiwp-cmds.sh:1805-1812`, `aiwp-cmds.sh:760-767`) | `maintainers/requests/doing/` (`caw-work.sh:2337-2344`, `caw-work.sh:1697-1704`) | igual | test_status_names_the_request_and_flags_stale_doing_files (test-aiwp-cmds.sh) | test_status_names_the_request_and_the_stale_ones (test-caw-work.sh) |
| I-241 | Quais entradas da work são clones | `[ -d "$clone/.git" ]` (`aiwp-cmds.sh:1814`) | `[ -e "${clone}.git" ]` (`caw-work.sh:2346`) | difere: M aceita `.git` arquivo | none | none |
| I-242 | Fetch antes da linha do clone: `git fetch -q --prune origin` (timeout 120 quando há `timeout`); falha → sufixo `(origin not fetched: as of the last fetch)` | — (não busca) | `fetch_origin` `caw-work.sh:605-607`, `caw-work.sh:2162` | só M | none | none |
| I-243 | Linha de um clone de trabalho | `<rel>  branch=<b> base=<base> ahead=<n> not-pushed=<n> uncommitted=<n> owner=<sessão>` (`aiwp-cmds.sh:1717-1726`) | `<rel>  branch=<b> ahead=<n> not-pushed=<n> uncommitted=<n> in-<base>=yes\|no<nota>` (`caw-work.sh:2176-2179`) | difere: P mostra `base=` e `owner=`; M mostra `in-<base>` e a nota do fetch | test_run_and_status (test-aiwp-cmds.sh); test_stop_check_asks_only_the_owner_of_the_clone (test-aiwp-cmds.sh) | test_status (test-caw-work.sh) |
| I-244 | `ahead`: commits da branch fora da base no remoto; `?` quando falha | `origin/<base>..refs/heads/<b>`, base de `aiwp.base` ou `?` (`aiwp-cmds.sh:1720-1721`) | `refs/remotes/origin/<base>..refs/heads/<b>`, base de `caw.base` ou `developer` (`caw-work.sh:2163`, `caw-work.sh:2174`) | difere: base padrão | test_run_and_status (test-aiwp-cmds.sh) | test_status (test-caw-work.sh) |
| I-245 | `not-pushed`: número de commits de `off_remote` (`git rev-list HEAD --branches --not --remotes=origin`, HEAD destacado incluso) | `aiwp-cmds.sh:1722`, `aiwp-cmds.sh:1711-1714` | `caw-work.sh:2175`, `caw-work.sh:610-612` | igual | test_prepush_refuses_bases_env_files_and_secrets (test-aiwp-cmds.sh) | test_status (test-caw-work.sh) |
| I-246 | `uncommitted`: linhas de `git status --porcelain` | `wc -l` (`aiwp-cmds.sh:1723`) | `grep -c .` (`caw-work.sh:2164`) | igual | test_run_and_status (test-aiwp-cmds.sh) | test_status (test-caw-work.sh) |
| I-247 | `owner=`: `aiwp.session --local`, `none` quando falta | `aiwp-cmds.sh:1724` | — | só P | test_stop_check_asks_only_the_owner_of_the_clone (test-aiwp-cmds.sh) | none |
| I-248 | Pasta com `.git` mas sem branch registrada | linha com `branch=? base=?` (`aiwp-cmds.sh:1719-1720`) | `<rel>  not a clone made by open` (`caw-work.sh:2161`) | difere: texto | none | none |
| I-249 | Clone de promoção (`caw.flow`): `<rel>  flow=<kind> tag=<tags separadas por ,> head=<sha curto> uncommitted=<n> in-<base>=yes\|no<nota>`, HEAD em `refs/remotes/origin/<base>`; sem linhas `copy:` | — | `caw-work.sh:2165-2173` | só M | none | test_promote_qa (test-caw-work.sh) |
| I-250 | Linhas `copy:` dos grupos Docker (`copies_status`: `agent-copy.py list --under <clone> [--group ...]`): `copy: <group> <state> ports=<ports>`; `Docker: not reachable` uma vez por execução; `copy: the groups could not be listed` | grupo do override do próprio clone (`.work/clones/<work>/agent-<clone>.compose.yaml`); inalcançável sem `docker` ou sem `python3` (`aiwp-cmds.sh:1769-1785`, chamada `aiwp-cmds.sh:1817`) | grupos de todos os `agent-*.compose.yaml` da work (`work_groups` `caw-work.sh:2189-2195`); inalcançável sem `docker` ou sem `workspace/scripts/agent-copy.py` (`caw-work.sh:2199-2214`, chamada `caw-work.sh:2180`) | difere: grupos lidos (clone vs work) e condição de inalcançável | test_status_lists_the_groups_of_each_clone (test-aiwp-cmds.sh) | test_status_and_close_with_copy_groups (test-caw-work.sh) |
| I-251 | Linha de playground por clone (`playground_status .work/playgrounds/<work>/<clone> "  "`) | `aiwp-cmds.sh:1818` | — | só P | test_a_copy_runs_without_docker_and_close_destroys_it (test-playground.sh) | none |
| I-252 | Nenhum clone achado: `no clone under .work/clones/<arg>` (stdout, exit 0) | `aiwp-cmds.sh:1821` | `caw-work.sh:2351` | igual | test_status_names_the_request_and_flags_stale_doing_files (test-aiwp-cmds.sh) | test_status (test-caw-work.sh) |
| I-253 | Sem `<work>`: playgrounds finais `.work/playgrounds/final/*/` antes dos stale | `aiwp-cmds.sh:1823` | — | só P | test_the_final_stack_stop_status_and_destroy (test-playground.sh) | none |
| I-254 | Sem `<work>`, por último: uma linha `stale:` por arquivo de doing/ que nenhuma work registra | `stale: custom/requests/doing/<f> (no open work records it: /request <f> resumes it or starts over)` (`aiwp-cmds.sh:1788-1796`, `works_recording` `aiwp-cmds.sh:751-757`) | `stale: maintainers/requests/doing/<f> (no work here records it: /caw-request <f> resumes it or starts over)` (`caw-work.sh:1735-1743`, `works_recording` `caw-work.sh:1707-1714`) | difere: texto e comando | test_status_names_the_request_and_flags_stale_doing_files (test-aiwp-cmds.sh) | test_status_names_the_request_and_the_stale_ones (test-caw-work.sh) |
| I-255 | Com `<work>`: nenhuma linha stale nem playground final | `aiwp-cmds.sh:1822` | `caw-work.sh:2352` | igual | test_status_names_the_request_and_flags_stale_doing_files (test-aiwp-cmds.sh) | test_status_names_the_request_and_the_stale_ones (test-caw-work.sh) |
| I-256 | Código de saída: 0 sempre (fora do erro de uso) | `aiwp-cmds.sh:1800-1825` | `caw-work.sh:2326-2353` | igual | test_status_lists_the_groups_of_each_clone (test-aiwp-cmds.sh) | test_status_and_close_with_copy_groups (test-caw-work.sh) |
| I-257 | `works_json` (para `index status --works`): por work que registra request, `{work, request, clones}` em JSON (`python3 -I -c`), enriquecido pela sessão de cada request; falha → o JSON simples | detecção `-d "${clone}.git"`; `python3 -I -B scripts/session-rename.py works` (`aiwp-cmds.sh:2217-2235`) | detecção `-e "${clone}.git"`; `python3 -I -B tests/caw-session-name.py works` (`caw-work.sh:799-817`) | difere: script de sessão e detecção do clone | test_index_status_passes_the_names_and_the_works (test-aiwp-cmds.sh) | test_index_status_passes_the_names_and_the_works (test-caw-work.sh) |
| I-258 | `settings_language`: `language` de `<root>/.claude/settings.local.json` (objeto JSON, texto não vazio), vazio senão | `aiwp-cmds.sh:2239-2253` | `caw-work.sh:821-835` | igual | test_index_status_passes_the_names_and_the_works (test-aiwp-cmds.sh) | test_index_status_passes_the_names_and_the_works (test-caw-work.sh) |

### 1.7 push

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-259 | Forma do comando | `push <work>/<clone>` (`aiwp-cmds.sh:2698`, uso `aiwp-cmds.sh:123`) | `push <work>[/<clone>] [--accept-terms]` (`caw-work.sh:2911-2920`, uso `caw-work.sh:165`) | difere: M tem `--accept-terms` e clone padrão | none | test_usage (test-caw-work.sh) |
| I-260 | Validação dos argumentos | só `$1`; extras ignorados; sem argumento segue com `clone_path ""` (`aiwp-cmds.sh:2698`) | exatamente `<alvo>` ou `<alvo> --accept-terms`; outra forma (`--accept`, extra, opção primeiro, nenhum) → `die 2 "usage: push <work>[/<clone>] [--accept-terms]"` (`caw-work.sh:2913-2917`) | difere: M recusa forma errada com exit 2 | none | test_accept_terms_keeps_the_hard_refusals (test-caw-work.sh); test_push_command (test-caw-work.sh) |
| I-261 | Falha da resolução do clone | `push_branch "$(clone_path ...)"`: o `die` dentro de `$(...)` num argumento não para o script (`set -e` não vale ali); `push_branch ""` roda com `git -C ""` = pasta atual (`aiwp-cmds.sh:2698`) | `clone="$(clone_path "$1")"` sai com o código do `die` (`caw-work.sh:2918`) | difere: P segue com caminho vazio | none | test_push_command (test-caw-work.sh) |
| I-262 | Clone sem branch registrada: `<pfx>: not a clone made by open: <clone>`, retorno 1 | `aiwp.branch` (`aiwp-cmds.sh:557`) | `caw.branch` via `clone_branch` (`caw-work.sh:2594`) | igual | none | none |
| I-263 | Branch registrada inaceitável | regex de bases `^(developer\|qa\|main\|master)$` → `aiwp: refused to push <b>` (`aiwp-cmds.sh:563`, `aiwp-cmds.sh:406`) | fora de `branch_re` (tipos de work) → `caw-work: refused: the recorded branch <b> is not a work branch` (`caw-work.sh:2595`, `caw-work.sh:541`) | difere: lista negra de bases vs lista de tipos de work | none | test_a_missing_pre_push_still_blocks_a_term (test-caw-work.sh) |
| I-264 | HEAD fora da branch: `<pfx>: HEAD is not on <b>: nothing pushed`, retorno 1 | `aiwp-cmds.sh:558-562` | `caw-work.sh:2596-2600` | igual | none | test_push_command (test-caw-work.sh) |
| I-265 | Reescrita de commits já enviados | permitida: `--force-with-lease=refs/heads/<b>:<aiwp.pushed>` (sem `aiwp.pushed`: exige que a branch não exista no remoto) (`aiwp-cmds.sh:566-567`) | recusada antes do push quando o tracking ref não é ancestral de HEAD: `force_refused` + `caw-work: NOT pushed: the commit stays only in this clone` (`caw-work.sh:2602-2607`) | difere: P força com lease; M nunca força | test_every_commit_is_pushed (test-aiwp-cmds.sh) | test_rewriting_pushed_commits_is_refused (test-caw-work.sh); test_accept_terms_keeps_the_hard_refusals (test-caw-work.sh) |
| I-266 | Texto de `force_refused`: `caw-work: refused: <ref> on the remote (<sha12>) is not in what this push sends: that is a force push, which a work clone never does (an amend or a rebase of pushed commits).` e `caw-work: to keep the change, commit it on top of what is pushed: git reset --soft <sha12>, then git commit` | — | `caw-work.sh:2584-2587` | só M | none | test_rewriting_pushed_commits_is_refused (test-caw-work.sh) |
| I-267 | Varredura no próprio comando antes do `git push` (vale mesmo sem pre-push): `scan_leaving <clone> origin <HEAD> <accept>` | — (só o hook pre-push) | `caw-work.sh:2610` | só M | none | test_a_missing_pre_push_still_blocks_a_term (test-caw-work.sh) |
| I-268 | Resultado da varredura do comando: 3 → `caw-work: NOT pushed, waiting for the owner (a warning, not an error): the commit stays only in this clone`; outro → `caw-work: NOT pushed: the commit stays only in this clone; fix what the lines above say, then commit again or push: bash tests/caw-work.sh push <work>/<clone>`; retorno 1 | — | `caw-work.sh:2611-2621` | só M | none | test_a_term_in_a_file_is_not_pushed (test-caw-work.sh) |
| I-269 | `--accept-terms`: `scan_leaving` com accept 1 grava os termos que casam como aceitos e o push segue | — | `caw-work.sh:2915`, `caw-work.sh:2610` | só M | none | test_accept_terms_keeps_a_term_and_pushes (test-caw-work.sh) |
| I-270 | O `git push` | `timeout 120 git -C <clone> push -q --force-with-lease=... origin HEAD:refs/heads/<b>` com `2>&1` (`aiwp-cmds.sh:567`) | `with_timeout 120 git -C <clone> push -q origin HEAD:refs/heads/<b>` (sem força; sem `timeout` no sistema roda sem limite, `caw-work.sh:597-602`) (`caw-work.sh:2623`) | difere: lease vs sem força; `timeout` obrigatório vs opcional | test_every_commit_is_pushed (test-aiwp-cmds.sh) | test_every_commit_is_pushed (test-caw-work.sh) |
| I-271 | O push passa pelo pre-push do clone (a varredura do hook roda de novo) | `aiwp-cmds.sh:567` | `caw-work.sh:2623` | igual | test_prepush_scans_what_the_remote_lacks_not_the_local_tracking_refs (test-aiwp-cmds.sh) | test_push_command (test-caw-work.sh) |
| I-272 | Depois do push: estado gravado | `git config aiwp.pushed <HEAD>` e `git update-ref refs/remotes/origin/<b> HEAD` (`aiwp-cmds.sh:568-569`) | `git config caw.pushed <sha>` (o tracking ref fica com o git) (`caw-work.sh:2625`) | difere: chave; update-ref explícito só em P | test_every_commit_is_pushed (test-aiwp-cmds.sh) | test_every_commit_is_pushed (test-caw-work.sh) |
| I-273 | Sucesso: `<pfx>: pushed <b> <sha curto>` (stdout), retorno 0 | `aiwp-cmds.sh:570` | `caw-work.sh:2626-2627` | igual | test_every_commit_is_pushed (test-aiwp-cmds.sh); test_prepush_refuses_bases_env_files_and_secrets (test-aiwp-cmds.sh) | test_every_commit_is_pushed (test-caw-work.sh); test_push_command (test-caw-work.sh) |
| I-274 | Falha do push | `aiwp: NOT pushed: <b> stays only in this clone; run: bash scripts/aiwp-cmds.sh push <work>/<clone>` (`aiwp-cmds.sh:572`) | `caw-work: NOT pushed: the commit stays only in this clone. Fix what the lines above say (an amend or a rebase of commits not on the remote is fine), then commit again, or push: bash tests/caw-work.sh push <work>/<clone>` (`caw-work.sh:2629`) | difere: texto | test_prepush_refuses_bases_env_files_and_secrets (test-aiwp-cmds.sh) | test_a_term_in_a_message_is_not_pushed (test-caw-work.sh) |
| I-275 | Código de saída de `push`: 0 enviado, 1 não enviado | `aiwp-cmds.sh:2698` | `caw-work.sh:2919` | igual | test_prepush_refuses_bases_env_files_and_secrets (test-aiwp-cmds.sh) | test_push_command (test-caw-work.sh) |

### 1.8 close

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-276 | Forma e parsing: `close <work> [--discard [--start-over]]`; segundo posicional ou opção desconhecida → `die 2 "usage: close <work> [--discard [--start-over]]"`; repetir `--discard`/`--start-over` não é erro | `aiwp-cmds.sh:2014-2021`, uso `aiwp-cmds.sh:125` | `caw-work.sh:2473-2482`, uso `caw-work.sh:202` | igual | test_close_discard_puts_the_request_back_in_to_do (test-aiwp-cmds.sh) | test_close_refuses_what_would_be_lost (test-caw-work.sh) |
| I-277 | `close --help`/`-h` mostra o uso, exit 0 | — (opção desconhecida: exit 2) | `caw-work.sh:2475` | só M | none | none |
| I-278 | Nome da work | regex `work_re` (`aiwp-cmds.sh:2022`, `aiwp-cmds.sh:403`) | `is_work_name` (`flow_common work-name`, padrão de `guard-bash.py`) (`caw-work.sh:2483`) | difere: fonte do padrão | none | test_close_refuses_what_would_be_lost (test-caw-work.sh) |
| I-279 | `--start-over` sem `--discard`: `die 2 "--start-over goes with --discard: close <work> --discard --start-over"` | `aiwp-cmds.sh:2023` | `caw-work.sh:2484` | igual | test_close_discard_puts_the_request_back_in_to_do (test-aiwp-cmds.sh) | test_close_start_over (test-caw-work.sh) |
| I-280 | Work inexistente: `die 1 "not found: .work/clones/<work>"` | `aiwp-cmds.sh:2024` | `caw-work.sh:2485` | igual | none | test_close_refuses_what_would_be_lost (test-caw-work.sh) |
| I-281 | Quando as checagens do que se perde rodam | sempre; com `--discard` só não recusam (`aiwp-cmds.sh:2025-2030`, as checagens em `close_losses`, `aiwp-cmds.sh:1960-1983`) | só sem `--discard` (`caw-work.sh:2486-2489`, as checagens em `close_losses`, `caw-work.sh:2399-2441`) | difere: P checa também com `--discard` | test_close_keeps_what_would_be_lost (test-aiwp-cmds.sh) | test_close_discard (test-caw-work.sh) |
| I-282 | Arquivos da work que não são problema | `gate-*.md`, `.gate-*`, `.request`, `attempts.json`, `agent-*.compose.yaml`, `agent-*.ports.env` (`aiwp-cmds.sh:1964`) | `agent-*.compose.yaml`, `agent-*.ports.env`, `agent-test-install.log`, `.request`, `attempts.json` (`caw-work.sh:2406`) | difere: P aceita arquivos do gate; M aceita o log da instalação de teste | test_close_keeps_what_would_be_lost (test-aiwp-cmds.sh) | test_close_refuses_what_would_be_lost (test-caw-work.sh); test_close_after_the_merge_deletes_the_remote_branch (test-caw-work.sh) |
| I-283 | Entrada que não é clone de open: `<name>: not a clone made by open` | `-d <entry>/.git` e `aiwp.branch` (`aiwp-cmds.sh:1965-1968`) | `clone_branch`: `-e <entry>/.git` e `caw.branch` (`caw-work.sh:2407`, `caw-work.sh:615-618`) | difere: P exige `.git` diretório (`-d`), M aceita um arquivo `.git` (`-e`): um clone com gitfile é recusado por P e aceito por M | test_close_keeps_what_would_be_lost (test-aiwp-cmds.sh); test_close_and_stop_look_at_branches_stashes_and_extra_files (test-aiwp-cmds.sh) | test_close_refuses_what_would_be_lost (test-caw-work.sh) |
| I-284 | Fetch de origin por clone antes das checagens (`fetch_origin`: `git fetch -q --prune origin`, timeout 120); se falha: `<name>: origin could not be fetched: what the remote has is unknown`, e as outras checagens desse clone (mudanças, stash, commits fora do remoto, branch integrada) são puladas (`continue`) | — | `caw-work.sh:2408-2411` | só M | none | none |
| I-285 | Mudanças não commitadas: `<name>: files changed and not committed` | `aiwp-cmds.sh:1973` | `caw-work.sh:2412` | igual | test_close_keeps_what_would_be_lost (test-aiwp-cmds.sh) | test_close_refuses_what_would_be_lost (test-caw-work.sh) |
| I-286 | Stash: `<name>: a stash` | `aiwp-cmds.sh:1974` | `caw-work.sh:2413` | igual | test_close_and_stop_look_at_branches_stashes_and_extra_files (test-aiwp-cmds.sh) | test_close_refuses_what_would_be_lost (test-caw-work.sh) |
| I-287 | Commits fora do remoto (`off_remote`, HEAD destacado incluso): `<name>: commits not on the remote` | `aiwp-cmds.sh:1975` | `caw-work.sh:2429-2434` (com `caw.held` válido: `rev-list HEAD --branches --not --remotes=origin <caw.heldfrom>`, I-1452) | igual | test_close_and_stop_look_at_branches_stashes_and_extra_files (test-aiwp-cmds.sh); test_a_commit_on_a_detached_head_is_not_lost (test-aiwp-cmds.sh) | test_close_refuses_what_would_be_lost (test-caw-work.sh) |
| I-288 | Branch integrada na base | no repositório fonte local (`aiwp.source`): `git -C <src> merge-base --is-ancestor <sha da branch> <base>`; sem fonte ou sem branch local é problema: `<name>: <b> is not in <base> of <src rel>`; base `aiwp.base` ou `developer`; um `aiwp.held` na base passa (I-1452) (`aiwp-cmds.sh:1970-1981`) | no clone, após o fetch: `refs/heads/<b>` em `refs/remotes/origin/<base>`: `<name>: <b> is not in origin/<base>`; base `caw.base` ou `developer`; um `caw.held` válido passa (I-1452) (`caw-work.sh:2414`, `caw-work.sh:2435-2436`) | difere: repositório local vs base no remoto | test_close_keeps_what_would_be_lost (test-aiwp-cmds.sh) | test_close_refuses_what_would_be_lost (test-caw-work.sh) |
| I-289 | Clone de promoção (`caw.flow`): depois do fetch e das checagens de mudanças não commitadas e de stash, que valem para ele também, troca a checagem de commits fora do remoto e a da branch integrada por uma única: HEAD em `refs/remotes/origin/<base>`, senão `<name>: its version commit is not in origin/<base>`; nunca entra na lista das branches remotas a apagar | — | `caw-work.sh:2408-2420` | só M | none | test_promote_qa (test-caw-work.sh) |
| I-290 | Recusa: `refused: closing .work/clones/<work> would lose:` + lista (stderr), uma dica, exit 1, nada apagado | dica `run the gate, push, or close with --discard to delete it anyway (remote branches stay)` (`aiwp-cmds.sh:2026-2030`) | dica `commit, push or merge it first, or close with --discard to delete it anyway (the remote branch stays)` (`caw-work.sh:2490-2493`) | difere: texto da dica | test_close_keeps_what_would_be_lost (test-aiwp-cmds.sh) | test_close_refuses_what_would_be_lost (test-caw-work.sh) |
| I-291 | Request da work com `--discard` (sem `--start-over`): momento e mecanismo da volta a to-do | checa antes de apagar (`require_committed_request`, `require_custom_index`, to-do livre, entrada em doing por `request_entry`, `require_clean_custom requests/index.json`) e faz o commit em `custom/` DEPOIS de apagar a pasta (`commit_move`) (`aiwp-cmds.sh:2032-2051`, `aiwp-cmds.sh:2079-2082`) | `fetch_root`; se o arquivo está em `origin/developer`, transition commit ANTES de apagar (`transition_commit ... put_back_problems put_back_move`, slice C) (`caw-work.sh:2503-2518`) | difere: ordem (P apaga e depois commita) e repositório (`custom/` vs developer da raiz) | test_close_discard_puts_the_request_back_in_to_do (test-aiwp-cmds.sh) | test_close_discard_puts_the_request_back (test-caw-work.sh) |
| I-292 | Recusas do put back em P, nada apagado: `refused: custom/requests/to-do/<name>.md exists, so <rel> cannot go back there: rename one of them in custom/ first; nothing was deleted`; `refused: request:<name> is <status> in the index of custom/, not doing, so it cannot go back to to-do: bash scripts/aiwp-cmds.sh index check; nothing was deleted`; as de `require_committed_request`, `require_custom_index`, `request_entry`, `require_clean_custom` (slice C) | `aiwp-cmds.sh:2037-2045` | — | só P | test_close_discard_puts_the_request_back_in_to_do (test-aiwp-cmds.sh) | none |
| I-293 | Recusas do put back em M, nada apagado: `error: could not fetch origin at the root: <rel> was not put back; nothing was deleted`; `error: .work/clones/<work> was not deleted: fix what the lines above say and close again` (os motivos vêm da transition commit, slice C) | — | `caw-work.sh:2508`, `caw-work.sh:2514` | só M | none | test_close_discard_refused_keeps_the_work (test-caw-work.sh) |
| I-294 | Request que não está mais em doing | arquivo local ausente: `attention: <rel> is not in doing/ (moved or deleted): no request to move` (`aiwp-cmds.sh:2048-2049`) | ausente em `origin/developer`: `attention: <rel> is not on origin/developer (moved or put back already): no request to move` (`caw-work.sh:2517`) | difere: local vs remoto, texto | none | test_close_discard_refused_keeps_the_work (test-caw-work.sh) |
| I-295 | Commit do put back | `chore(requests): put back <name>` com corpo `- .work/clones/<work> discarded: the request is pending again` em `custom/`, por `commit_move` (texto de socorro se falhar) (`aiwp-cmds.sh:2080-2081`) | `chore(requests): put back <name>` com corpo `- .work/clones/<work> discarded: the request is in to-do again`, transition commit em developer, empurrada (`caw-work.sh:2510-2514`) | difere: corpo e destino | test_close_discard_puts_the_request_back_in_to_do (test-aiwp-cmds.sh); test_close_discard_refuses_a_commit_that_is_not_the_move_alone (test-aiwp-cmds.sh) | test_close_discard_puts_the_request_back (test-caw-work.sh) |
| I-296 | Linha final do put back | `request: custom/requests/to-do/<name>.md (pending again)` depois de `closed:` (`aiwp-cmds.sh:2082`) | `request: maintainers/requests/to-do/<name>.md (to-do again)` antes de apagar (`caw-work.sh:2515`) | difere: texto e ordem | test_close_discard_puts_the_request_back_in_to_do (test-aiwp-cmds.sh) | test_close_discard_puts_the_request_back (test-caw-work.sh) |
| I-297 | `--start-over` com request: exigências | `require_committed_request` vale também (`aiwp-cmds.sh:2036-2037`) | nenhuma checagem nem commit do request (`caw-work.sh:2506`) | difere: P exige o arquivo commitado sem mudança | test_start_over_deletes_the_work_and_its_remote_branch (test-aiwp-cmds.sh) | test_close_start_over (test-caw-work.sh) |
| I-298 | `--start-over`: apaga primeiro a branch remota de cada clone; uma que fica impede apagar a pasta (exit 1); as já apagadas ficam apagadas | `refused: a remote work branch of .work/clones/<work> stays (above); the folder is kept` (`aiwp-cmds.sh:2056-2060`) | `refused: a remote work branch of .work/clones/<work> stays (above); nothing else was deleted` (`caw-work.sh:2520-2527`) | difere: texto | test_start_over_deletes_the_work_and_its_remote_branch (test-aiwp-cmds.sh) | test_close_start_over_keeps_a_branch_pushed_from_elsewhere (test-caw-work.sh) |
| I-299 | Deleção do start-over: clone sem branch registrada: `refused: <clone> is not a clone made by open`, retorno 1 | `<clone>` = nome da pasta (`${clone##*/}`, `aiwp-cmds.sh:1932`) | `<clone>` = caminho relativo à raiz (`${clone#"$root"/}`, `caw-work.sh:2361`) | difere: texto (nome da pasta vs caminho relativo) | none | none |
| I-300 | Deleção do start-over: proteção da base | regex de bases na branch e no slug: `refused: <clone>: <b> is a base and is never deleted` (`aiwp-cmds.sh:1933-1936`) | `branch_re`: `refused: <b> is not a work branch: never deleted`; `is_permanent` do slug: `refused: <b> reads as a base: never deleted` (`caw-work.sh:2362-2366`) | difere: lista negra vs lista de tipos de work | none | none |
| I-301 | Deleção do start-over: leitura do remoto | `timeout 60 git -C <clone> ls-remote --exit-code origin refs/heads/<b>`: 2 → `not on the remote: <b> (<clone>)` e segue; outro → `refused: <clone>: the remote cannot be read; <b> stays` (`aiwp-cmds.sh:1937-1942`) | URL de origin do clone (sem ela: `refused: <clone> has no origin`); `with_timeout 60 git -C <root> ls-remote <url> refs/heads/<b>`: falha → `refused: origin cannot be read: <b> stays`; vazio → `not on origin: <b>` (`caw-work.sh:2367-2373`) | difere: de onde lê e textos | none | none |
| I-302 | Deleção do start-over: o lease | `--force-with-lease=refs/heads/<b>:<aiwp.pushed>` (vazio = só apaga se não existir, logo recusa), push do clone para origin (`aiwp-cmds.sh:1943-1944`) | exige `caw.pushed`; sem ele: `refused: <clone> records no sha it pushed (caw.pushed): <b> stays on origin, ...; the owner checks it (git log origin/<b>) and deletes it by hand at the root (git push origin --delete <b>), then closes again; or the work goes on in this clone instead`; push da raiz para a URL com o lease (`caw-work.sh:2375-2380`) | difere: M recusa com instrução quando falta o sha | none | test_close_start_over_refuses_without_caw_pushed (test-caw-work.sh) |
| I-303 | Deleção do start-over: sucesso | `deleted on the remote: <b> (<clone>)` e `git update-ref -d refs/remotes/origin/<b>` (`aiwp-cmds.sh:1945-1946`) | `deleted on origin: <b> (start over)` (`caw-work.sh:2381`) | difere: texto e update-ref | test_start_over_deletes_the_work_and_its_remote_branch (test-aiwp-cmds.sh) | test_close_start_over (test-caw-work.sh) |
| I-304 | Deleção do start-over: recusa do remoto | `refused: <clone>: <b> could not be deleted on the remote (a commit pushed there from elsewhere, or the remote refused); it stays` (`aiwp-cmds.sh:1948`) | `refused: <b> could not be deleted on origin (a commit pushed there from elsewhere, or origin refused): it stays` (`caw-work.sh:2384`) | difere: texto | test_start_over_deletes_the_work_and_its_remote_branch (test-aiwp-cmds.sh) | test_close_start_over_keeps_a_branch_pushed_from_elsewhere (test-caw-work.sh) |
| I-305 | Destruição dos grupos Docker antes de apagar a pasta; falha não impede | `destroy_copies` dos clones (override de cada clone + `--under`): `attention: a copy group of .work/clones/<work> was not destroyed (above); the folder goes anyway` (`aiwp-cmds.sh:2061`, `aiwp-cmds.sh:1830-1840`) | `destroy_copies` da pasta (todos os `agent-*.compose.yaml` + `--under` por clone): `attention: a Docker copy group of .work/clones/<work> was not destroyed (above); the folder goes anyway` (`caw-work.sh:2529`, `caw-work.sh:2218-2226`) | difere: grupos considerados e texto | test_close_destroys_only_the_copy_groups_by_label (test-aiwp-cmds.sh) | test_status_and_close_with_copy_groups (test-caw-work.sh) |
| I-306 | Nada para destruir os grupos: `Docker: not reachable: no copy destroyed`, retorno 1 (só quando há grupo ou clone a considerar) | sem `docker` no PATH (`aiwp-cmds.sh:1838`); sem `scripts/agent-copy.py`, o `python3` falha e o close cai no `attention:` de I-305 | sem `docker` ou sem `workspace/scripts/agent-copy.py` (`caw-work.sh:2223-2224`) | difere: em M essa linha também sai quando falta `agent-copy.py` | none | none |
| I-307 | Playgrounds da work destruídos antes de apagar a pasta; uma falha só avisa: `attention: a playground of .work/playgrounds/<work> was not destroyed (above); the folder goes anyway` | `destroy_playgrounds` (`aiwp-cmds.sh:2062`) | — | só P | test_a_copy_runs_without_docker_and_close_destroys_it (test-playground.sh) | none |
| I-308 | Remoção da pasta | `rm -rf` sem verificação (`aiwp-cmds.sh:2063`) | `remove_folder`: `chmod -R u+rwX` sem seguir symlink (pasta-symlink só desligada), `rm -rf`, confere que sumiu; falha → `error: could not delete .work/clones/<work> completely (above)`, até 5 `left: <rel>`, `the remote branch stays: <b> (deleted only once the folder is gone)` (sem discard), `make what is left deletable and close again (--discard once it is no longer a clone)`, exit 1 (`caw-work.sh:2530-2542`, `caw-work.sh:2561-2566`) | difere: M trata árvore somente leitura e confere | none | test_close_after_a_test_installation_in_the_clone (test-caw-work.sh); test_close_discard_with_a_read_only_tree (test-caw-work.sh); test_close_failed_delete_keeps_the_remote_branch (test-caw-work.sh) |
| I-309 | Linha de fechamento | sempre `closed: .work/clones/<work>` (`aiwp-cmds.sh:2064`) | `closed: .work/clones/<work>`; `discarded: .work/clones/<work> (the remote branch stays)` com `--discard`; `discarded: .work/clones/<work> (started over: its remote work branch is deleted)` com `--start-over` (`caw-work.sh:2543-2548`) | difere: texto por modo | test_close_keeps_what_would_be_lost (test-aiwp-cmds.sh) | test_close_discard (test-caw-work.sh); test_close_start_over (test-caw-work.sh) |
| I-310 | Fechamento simples apaga a branch remota já integrada: para cada clone com a branch em `origin/<base>` e tracking ref presente, lidos antes (branch e URL), depois da pasta sumir: `with_timeout 120 git -C <root> push -q <url> --delete refs/heads/<b>` (só nome em `branch_re`), e então `git -C <root> update-ref -d refs/remotes/origin/<b>` (a tracking ref da raiz); `deleted on origin: <b> (it is merged)`, ou `attention: <b> was not deleted on origin: not a work branch or no origin URL; delete it by hand`, ou `attention: could not delete <b> on origin; it is merged, delete it by hand` | — (a branch remota fica) | `caw-work.sh:2435-2439`, `caw-work.sh:2495-2501`, `caw-work.sh:2549-2551`, `caw-work.sh:2570-2581` (tracking ref: 2576) | só M | none | test_close_after_the_merge_deletes_the_remote_branch (test-caw-work.sh); test_close_after_a_test_installation_in_the_clone (test-caw-work.sh); test_bugfix_main_and_its_way_down (test-caw-work.sh) |
| I-311 | `--discard` mantém a branch remota | `aiwp-cmds.sh:2056-2063` | `caw-work.sh:2486`, `caw-work.sh:2548` | igual | test_close_keeps_what_would_be_lost (test-aiwp-cmds.sh); test_close_discard_puts_the_request_back_in_to_do (test-aiwp-cmds.sh) | test_close_discard (test-caw-work.sh); test_close_discard_puts_the_request_back (test-caw-work.sh) |
| I-312 | `--start-over` com request que tem `## Stopped` sem marca depois: acrescenta `Discarded on <yyyy-mm-dd>: started over.` ao arquivo em doing/ e commita em `custom/` `chore(requests): start over <name>` com corpo `- .work/clones/<work> discarded with its remote work branches; the request stays in doing/`; falha → `die 1 "the commit of <rel> failed: commit it by path in custom/"`; já marcado: nada | `aiwp-cmds.sh:2069-2077` | — (nada é commitado) | só P | test_start_over_deletes_the_work_and_its_remote_branch (test-aiwp-cmds.sh) | test_close_start_over (test-caw-work.sh) |
| I-313 | `--start-over`: linha do request | `request: <rel> stays in doing/: open the new clone with the same --branch and --request <name>` (`aiwp-cmds.sh:2078`) | `request: <rel> stays in doing/; next: bash tests/caw-work.sh open <branch do 1º clone, ou <type>/<slug>> --request <name>` (`caw-work.sh:2545`) | difere: texto e comando pronto | test_start_over_deletes_the_work_and_its_remote_branch (test-aiwp-cmds.sh) | test_close_start_over (test-caw-work.sh) |
| I-314 | Fechamento simples com request ainda em doing | `attention: <rel> is still in doing/: /merge moves it to dev/ (bash scripts/aiwp-cmds.sh merged); status lists it as stale until then` (`aiwp-cmds.sh:2067-2068`) | `attention: <rel> is still in doing/ at the root: /caw-merge moves it to dev (bash tests/caw-work.sh merged); status lists it as stale until then` (`caw-work.sh:2552-2554`) | difere: texto e comando | test_status_names_the_request_and_flags_stale_doing_files (test-aiwp-cmds.sh) | test_close_after_the_merge_with_a_request (test-caw-work.sh) |
| I-315 | Códigos de saída: 0 fechado; 1 recusa ou falha; 2 uso | `aiwp-cmds.sh:2010-2084` (checagens em `aiwp-cmds.sh:1960-1983`) | `caw-work.sh:2467-2556` (checagens em `caw-work.sh:2399-2441`) | igual | test_close_keeps_what_would_be_lost (test-aiwp-cmds.sh) | test_close_refuses_what_would_be_lost (test-caw-work.sh) |
| I-1451 | Checagem do close de várias works, tudo ou nada, sem fechar (o fechamento das works de um fix): cada work passa, uma linha `close: <work>` cada e exit 0; alguma perderia algo: `refused: closing .work/clones/<work> would lose:` com as linhas do close embaixo, para cada uma, e exit 1; a mesma `close_losses` do `close` | comando interno `_close-check <work>...` (`aiwp-cmds.sh:1985-2008`, despacho `2700`, usage interno `385-387`): sem argumento ou nome inválido `die 2 "usage: _close-check <work>..."`; uma work ausente: `die 1 "not found: .work/clones/<work>"` antes de checar qualquer uma; sem fetch | função interna `close_check_works` (`caw-work.sh:2443-2465`), chamada só pela descida (`down_close_works`); uma work ausente vira a linha `<work>: not found` (recuada) e as outras seguem; com o fetch de cada clone (I-284) | difere: P é um comando e recusa uma work ausente antes de tudo; M é uma função e lista a ausente como perda | test_bugfix_fix_done_lists_the_works_to_close_all_or_none (test-git-flow.sh) | test_bugfix_main_and_its_way_down (test-caw-work.sh) |
| I-1452 | Clone de descida cujo passo a base tomou por squash: o commit da base que guarda o passo (gravado pela descida a partir da tag de descida, nunca pelo conteúdo) conta como a branch na base | `aiwp.held` (gravado por `down_mark_held`, `lib/flow-down.sh:300`): com a branch fora da base, passa quando `aiwp.held` está na base do fonte (`aiwp-cmds.sh:1976-1981`) | `caw.held` e `caw.heldfrom` (gravados em `flow.sh:1735-1738`): valem só com a branch ainda em `caw.heldfrom` e `caw.held` em `origin/<base>` (`caw-work.sh:2421-2428`); então os commits fora do remoto não contam os de `caw.heldfrom` (2429-2434) e a branch fora da base não é perda (2435-2436) | difere: M confere que a branch não andou desde a retenção e dispensa também os commits fora do remoto; P só a branch na base | test_bugfix_way_down_accepts_a_squash_merge (test-git-flow.sh) | test_bugfix_main_protected_qa_squash_leaves_the_descent_tag (test-caw-work.sh) |

### 1.9 up

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-316 | Comando que publica a cópia de uma task no Docker local | `up <work>/<clone> [-- <docker compose options>...]`, dispatch `aiwp-cmds.sh:2701`, `cmd_up` `aiwp-cmds.sh:2492`; usage `aiwp-cmds.sh:144-184` | `publish <work>[/<clone>]` publica só uma tool alterada (`workspace/tools/<tool>/`), dispatch `caw-work.sh:2905`, `cmd_publish` `caw-work.sh:2290`, `publish_tool` `caw-work.sh:2234`; usage `caw-work.sh:184-201` | difere: M não tem `up`; a cópia vem de `publish`, escolhida pelo diff, e cobre só tools | test_up_publishes_the_copy_in_its_own_group (test-aiwp-cmds.sh); test_real_docker_copy_beside_the_final_stack (test-aiwp-cmds.sh) | test_publish_routes_by_what_changed (test-caw-work.sh); test_real_docker_publish_of_a_tool (test-caw-work.sh) |
| I-317 | Sem argumento | `die 2 "usage: up <work>/<clone> [-- <docker compose options>...]"` `aiwp-cmds.sh:2493` | `publish` com `$# != 1`: `die 2 "usage: publish <work>[/<clone>]"` `caw-work.sh:2291` | difere: texto e aridade (M exige exatamente 1) | none | test_publish_routes_by_what_changed (test-caw-work.sh) |
| I-318 | `--help`/`-h` no subcomando | — (vira alvo inválido: `is_clone_arg` falha, exit 1) | `publish --help` imprime o usage, exit 0 `caw-work.sh:2293` | só M | none | none |
| I-319 | Alvo que não é clone (um repo de `projects/`) recusado | `die 1 "refused: up publishes a task's copy (<work>/<clone>); the final stack of projects/$1 changes only by the person's /docker-deploy (bash scripts/aiwp-cmds.sh deploy $1 [developer\|main])"` `aiwp-cmds.sh:2494` | — (`clone_path` de M recusa outro formato com exit 2 `caw-work.sh:627-628`) | só P | test_up_refuses_what_it_cannot_isolate_and_the_final_stack (test-aiwp-cmds.sh) | none |
| I-320 | Formas aceitas do alvo clone | `is_clone_arg`: `<work>/<clone>`, `.work/clones/<work>/<clone>` ou caminho absoluto sob `.work/clones/`; o primeiro segmento casa `work_re` e há `/` `aiwp-cmds.sh:2393-2397` | `publish` aceita `<work>` sozinho (clone `claude-cli-agents-workspace`) ou `<work>/<clone>`, nome do clone validado, via `clone_path` `caw-work.sh:622-633` | difere: M aceita também a work sozinha, mas não aceita o prefixo `.work/clones/` nem caminho absoluto; P exige `<work>/<clone>` e aceita os dois | test_up_refuses_what_it_cannot_isolate_and_the_final_stack (test-aiwp-cmds.sh) | test_publish_routes_by_what_changed (test-caw-work.sh) |
| I-321 | Resolução do clone | `clone_path "$1"`: `die 1 "not found: <given>"`, `die 1 "refused: <given> is not a clone under .work/clones/<work>/"`, `die 1 "not a clone: <given>"` `aiwp-cmds.sh:2496`, `444-458` | `clone_path`: `die 2 "<work> must be ..."`, `die 2 "<clone> must be a folder name ..."`, `die 1 "not found: .work/clones/<work>/<name>"`, `die 1 "not a clone made by open: ..."` `caw-work.sh:2294`, `622-633` | difere: mensagens e códigos (M valida o nome com exit 2) | none | test_publish_routes_by_what_changed (test-caw-work.sh) |
| I-322 | Separador `--` e opções de compose repassadas | `--` opcional removido; todo argumento restante (mesmo sem `--`) vai ao `docker compose` via `agent-copy.py up ... -- "$@"` `aiwp-cmds.sh:2498`, `2510` | — (`publish` não aceita opções de compose) | só P | test_up_refuses_what_it_cannot_isolate_and_the_final_stack (test-aiwp-cmds.sh) | none |
| I-323 | `-p`/`--project-name` nas opções recusado | via `agent-copy.py` ("drop -p/--project-name"), exit 1 `aiwp-cmds.sh:2510` | — | só P | test_up_refuses_what_it_cannot_isolate_and_the_final_stack (test-aiwp-cmds.sh) | none |
| I-324 | `docker` ausente do PATH | `die 1 "docker not found"` `aiwp-cmds.sh:2499` | — (`publish_tool` chama `agent-copy.py` sem checar) | só P | none | none |
| I-325 | `python3` ausente | `die 1 "python3 not found"` `aiwp-cmds.sh:2500` | — | só P | none | none |
| I-326 | Checagem de rede Docker antes de publicar | `network_guard up` `aiwp-cmds.sh:2501` (detalhe em "Rede e imagens") | — (`publish_tool` não roda `docker-network.py`) | só P | test_publications_are_blocked_by_a_network_conflict (test-aiwp-cmds.sh) | none |
| I-327 | Nome do grupo da cópia | `copy_group`: grupo do override do clone, senão `agent_<MMDD>-<slug>` da work, senão `<base>--<clone>` `aiwp-cmds.sh:2502`, `1748-1764` | sempre `agent_<MMDD>-<slug>--<tool>` (`work_group` + `--$tool`) `caw-work.sh:2246`, `2250`, `2229-2231` | difere: P parte do nome da work e só sufixa em colisão; M sempre sufixa a tool | test_up_publishes_the_copy_in_its_own_group (test-aiwp-cmds.sh); test_a_second_clone_or_another_folder_gets_its_own_group (test-aiwp-cmds.sh) | test_publish_routes_by_what_changed (test-caw-work.sh) |
| I-328 | Grupo reserva (`--fallback`) quando o grupo da work pertence a outra pasta | grupo = base: `--fallback "<base>--<clone em minúsculas, fora de [a-z0-9-] vira ->"` (hífen inicial removido) `aiwp-cmds.sh:2505-2509` | — | só P | test_a_second_clone_or_another_folder_gets_its_own_group (test-aiwp-cmds.sh) | none |
| I-329 | Pasta de origem da cópia | a raiz do clone `aiwp-cmds.sh:2510` | `<clone>/workspace/tools/<tool>` `caw-work.sh:2236` | difere: clone inteiro vs pasta da tool | test_up_publishes_the_copy_in_its_own_group (test-aiwp-cmds.sh) | test_publish_routes_by_what_changed (test-caw-work.sh) |
| I-330 | Arquivo de override (fora do clone, nunca commitado) | `.work/clones/<work>/agent-<clone>.compose.yaml` (`copy_override`) `aiwp-cmds.sh:1734-1737` | `.work/clones/<work>/agent-<tool>.compose.yaml` `caw-work.sh:2246`, `2250` | difere: nome pelo clone vs pela tool | test_up_publishes_the_copy_in_its_own_group (test-aiwp-cmds.sh) | test_publish_routes_by_what_changed (test-caw-work.sh) |
| I-331 | Chamada de `agent-copy.py up` | `agent_copy up <group> <clone> <override> [--fallback <g>] --custom-root <root>/custom -- <opts>` `aiwp-cmds.sh:2510` | com `custom/` instalado: `AIWP_CUSTOM_DIR=<ws>/custom agent_copy up <group> <tool dir> <override> [--env-file <ws>/custom/env/<tool>.env] --custom-root <clone>/workspace/custom --allow-root <clone> --allow-root <ws>/custom` `caw-work.sh:2246-2247` | difere: M passa `--env-file`, `--allow-root` e `AIWP_CUSTOM_DIR`; P passa `--fallback` e opções de compose | test_up_publishes_the_copy_in_its_own_group (test-aiwp-cmds.sh) | test_publish_routes_by_what_changed (test-caw-work.sh) |
| I-332 | `custom/` do workspace instalado ausente | — | `"attention: <ws>/custom not found (AIWP_WORKSPACE): the copy runs without the installed configuration"`, depois `agent_copy up <group> <tool dir> <override> --allow-root <clone>` `caw-work.sh:2248-2250` | só M | none | none |
| I-333 | Workspace instalado de onde vem a configuração | — (usa `custom/` do próprio workspace: `--custom-root $root/custom`) | `AIWP_WORKSPACE`, padrão `$HOME/Development/ai-workspace` `caw-work.sh:2241-2242` | só M | none | test_publish_routes_by_what_changed (test-caw-work.sh) |
| I-334 | Arquivo `.env` da tool | — | `--env-file <ws>/custom/env/<tool>.env` quando existe `caw-work.sh:2243` | só M | none | test_publish_routes_by_what_changed (test-caw-work.sh) |
| I-335 | `AIWP_CUSTOM_DIR` para o `agent-copy.py` | herdado do ambiente da pessoa (binds de `custom/` lidos dessa pasta), usage `aiwp-cmds.sh:395` | definido pelo script como `<ws>/custom` `caw-work.sh:2246` | difere: P herda, M define | none | test_real_docker_publish_of_a_tool (test-caw-work.sh) |
| I-336 | Linha antes da cópia | — | `"copy: workspace/tools/<tool>"` `caw-work.sh:2244` | só M | none | test_publish_routes_by_what_changed (test-caw-work.sh) |
| I-337 | Tool sem `compose.yaml` | — | `"nothing to publish for workspace/tools/<tool>: it has no compose.yaml"`, retorno 0 `caw-work.sh:2237-2239` | só M | none | test_publish_routes_by_what_changed (test-caw-work.sh) |
| I-338 | Seleção do que publicar | o alvo dado | diff do clone contra `origin/developer` + não rastreados; tools fora de `*.md` e `docs/`; área installer → instalação de teste; senão `"nothing to publish: no tool and no path of the area installer (tests/proofs.json) changed"` `caw-work.sh:2296-2320` | só M | none | test_publish_routes_by_what_changed (test-caw-work.sh) |
| I-339 | Saídas do `agent-copy.py up` (`group:`, `network:`, `port: ...`, `WARNING: service ...`, `published: <g>`), isolamento e recusas da allowlist | via `agent-copy.py` `aiwp-cmds.sh:2510`; descritas no usage `aiwp-cmds.sh:144-179` | via `agent-copy.py` `caw-work.sh:2246`; usage `caw-work.sh:187-191` ("as aiwp-cmds.sh up") | igual | test_up_publishes_the_copy_in_its_own_group (test-aiwp-cmds.sh); test_up_refuses_what_it_cannot_isolate_and_the_final_stack (test-aiwp-cmds.sh); test_up_starts_a_service_off_the_safe_list_with_a_warning (test-aiwp-cmds.sh) | test_publish_routes_by_what_changed (test-caw-work.sh); test_real_docker_publish_of_a_tool (test-caw-work.sh) |
| I-340 | Docker instalado mas sem resposta | `agent-copy.py` imprime `"Docker: not reachable"`, exit 1 `aiwp-cmds.sh:2510` | o mesmo helper `caw-work.sh:2246` | igual | test_up_refuses_what_it_cannot_isolate_and_the_final_stack (test-aiwp-cmds.sh) | none |
| I-341 | Arquivo de portas da cópia (gravado pelo helper) | `.work/clones/<work>/agent-<clone>.ports.env` (usage `aiwp-cmds.sh:178-180`) | `.work/clones/<work>/agent-<tool>.ports.env` (reconhecido no close `caw-work.sh:2406`) | difere: nome pelo clone vs pela tool | test_up_publishes_the_copy_in_its_own_group (test-aiwp-cmds.sh) | none |
| I-342 | Grupo efetivo relido após o up | `override_group` do override (pode ser o `--fallback`) `aiwp-cmds.sh:2512` | — | só P | test_a_second_clone_or_another_folder_gets_its_own_group (test-aiwp-cmds.sh) | none |
| I-343 | Checagem de rede depois do up | `network_recheck up <group> agent_copy destroy <group>`; colisão → `exit 3` `aiwp-cmds.sh:2513-2515` | — | só P | test_a_publication_whose_network_collides_goes_down_at_once (test-aiwp-cmds.sh) | none |
| I-344 | Código de saída | o de `agent-copy.py up` (`return "$rc"`) `aiwp-cmds.sh:2516`; 3 após recheck | `publish_tool` devolve o rc; `cmd_publish` reduz a 1 se alguma falhou `caw-work.sh:2252`, `2318`, `2321` | difere: P propaga o código; M normaliza para 1 | test_up_publishes_the_copy_in_its_own_group (test-aiwp-cmds.sh) | test_publish_routes_by_what_changed (test-caw-work.sh) |
| I-345 | Permissão automática do comando | `setup-claude.sh:85` permite `Bash(bash scripts/aiwp-cmds.sh up *)` na instalação | `.claude/settings.json:111` permite `Bash(bash tests/caw-work.sh *)`, que cobre `publish` | difere: P tem regra própria por comando, gerada na instalação; M tem um curinga para todo o script no settings do repositório | test_core_allow_rules_added_once_to_an_empty_source (test-setup-claude.sh) | none |
| I-1404 | Checagem de rede depois de um `up` que falhou | o grupo é relido do override depois do helper, seja qual for o rc. Se o helper recusou antes de regravar o override e há um override de um `up` anterior, `network_recheck` roda sobre o grupo antigo; em colisão, destrói esse grupo (`agent_copy destroy`) e sai com 3 no lugar do rc `aiwp-cmds.sh:2510-2516`; o helper só grava o override depois das recusas `agent-copy.py:837-838` | — | só P | none | none |

### 1.10 down (stack Docker)

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-346 | Comando `down` | para a cópia: `down <work>/<clone>`, dispatch `aiwp-cmds.sh:2702`, `cmd_down` `aiwp-cmds.sh:2520`; usage `aiwp-cmds.sh:185-186` | `down <work> [--accept-terms]` é a way down do fluxo git (`cmd_down` de `tests/lib/flow.sh:1347`), dispatch `caw-work.sh:2935`; usage `caw-work.sh:371` | difere: mesmo nome, comando diferente (homônimo) | test_down_stops_the_group_and_keeps_volumes (test-aiwp-cmds.sh) | test_down_stops_on_a_conflict (test-caw-work.sh) |
| I-347 | Aridade diferente de 1 | `die 2 "usage: down <work>/<clone>"` `aiwp-cmds.sh:2521` | — | só P | none | none |
| I-348 | Alvo que não é clone | `die 2 "usage: down <work>/<clone> (a task's copy; the final stack is never stopped here)"` `aiwp-cmds.sh:2522` | — | só P | test_down_stops_the_group_and_keeps_volumes (test-aiwp-cmds.sh) | none |
| I-349 | Resolução do clone | `clone_path "$1"` `aiwp-cmds.sh:2524` | — | só P | none | none |
| I-350 | `docker` ausente | `die 1 "docker not found"` `aiwp-cmds.sh:2525` | — | só P | none | none |
| I-351 | Grupo a parar | `override_group` do override do clone, senão `copy_group` `aiwp-cmds.sh:2526-2527` | — | só P | test_down_stops_the_group_and_keeps_volumes (test-aiwp-cmds.sh) | none |
| I-352 | Parada do grupo | `agent_copy down <group>`: `docker compose -p <g> down` sem `-v`, imprime `"down: <g> (volumes and images kept)"`; exit do helper; sem checagem de rede `aiwp-cmds.sh:2528` | — | só P | test_down_stops_the_group_and_keeps_volumes (test-aiwp-cmds.sh) | none |
| I-353 | Permissão automática do comando na instalação | `setup-claude.sh:86` permite `Bash(bash scripts/aiwp-cmds.sh down *)` | — | só P | test_core_allow_rules_added_once_to_an_empty_source (test-setup-claude.sh) | none |

### 1.11 deploy

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-354 | Comando que atualiza a stack final de `projects/<repo>` | `deploy <repo> [developer\|main] [-- <docker compose options>...]`, dispatch `aiwp-cmds.sh:2703`, `cmd_deploy` `aiwp-cmds.sh:2545`; usage `aiwp-cmds.sh:187-206` | — | só P | test_deploy_developer_tags_the_last_publication_first (test-aiwp-cmds.sh) | none |
| I-355 | Sem argumento | `die 2 "usage: deploy <repo> [developer\|main] [-- <docker compose options>...]"` `aiwp-cmds.sh:2546` | — | só P | test_deploy_refuses_a_moved_checkout_a_copy_and_a_clone (test-aiwp-cmds.sh) | none |
| I-356 | Branch posicional opcional | `developer` (padrão) ou `main` logo após `<repo>` `aiwp-cmds.sh:2547`, `2550` | — | só P | test_deploy_main_builds_a_checkout_of_main_under_the_final_name (test-aiwp-cmds.sh) | none |
| I-357 | Separador `--` e opções de compose | `--` opcional é removido e o resto vai ao `docker compose`. Um segundo argumento que não é `developer`, `main` nem `--` também vai ao compose como opção, sem recusa, e a branch fica `developer` `aiwp-cmds.sh:2550-2551`, `2568`, `2589` | — | só P | none | none |
| I-358 | Pasta da stack final | `final_folder "$repo"` (recusa clone e `custom`) `aiwp-cmds.sh:2552` | — | só P | test_deploy_refuses_a_moved_checkout_a_copy_and_a_clone (test-aiwp-cmds.sh) | none |
| I-359 | Biblioteca exigida | `scripts/lib/projects.sh` legível, senão `die 1 "scripts/lib/projects.sh not found"`; carregada com `.` `aiwp-cmds.sh:2553-2555` | — | só P | none | none |
| I-360 | `docker` ausente | `die 1 "docker not found"` `aiwp-cmds.sh:2556` | — | só P | none | none |
| I-361 | Checagem de rede antes | `network_guard deploy` `aiwp-cmds.sh:2557` | — | só P | test_publications_are_blocked_by_a_network_conflict (test-aiwp-cmds.sh) | none |
| I-362 | Nome do projeto compose | `docker compose <opts> config --format json` em `projects/<repo>`, campo `name` lido por `python3 -I -c`; falha → `die 1 "docker compose config failed in projects/$repo"` `aiwp-cmds.sh:2558-2559` | — | só P | test_deploy_developer_tags_the_last_publication_first (test-aiwp-cmds.sh) | none |
| I-363 | Nome vazio | `die 1 "no compose project in projects/$repo"` `aiwp-cmds.sh:2560` | — | só P | none | none |
| I-364 | Projeto `agent_*` recusado | `die 1 "refused: $project is a task's copy group, not a final stack"` `aiwp-cmds.sh:2561` | — | só P | test_deploy_refuses_a_moved_checkout_a_copy_and_a_clone (test-aiwp-cmds.sh) | none |
| I-365 | developer: checkout em `developer` | `git symbolic-ref -q --short HEAD` (ou `detached`); outro → `die 1 "projects/$repo is on $current, not developer: the final stack deploys developer as it is checked out"` `aiwp-cmds.sh:2563-2564` | — | só P | test_deploy_refuses_a_moved_checkout_a_copy_and_a_clone (test-aiwp-cmds.sh) | none |
| I-366 | developer: checkout limpo | `projects_changes` (`lib/projects.sh`); falha → `die 1 "git status failed in projects/$repo"`; mudanças → `die 1 "projects/$repo has changes in its checkout: nothing deployed"` `aiwp-cmds.sh:2565-2566` | — | só P | test_deploy_refuses_a_moved_checkout_a_copy_and_a_clone (test-aiwp-cmds.sh) | none |
| I-367 | developer: pasta e opções | publica de `projects/<repo>` com as opções dadas `aiwp-cmds.sh:2567-2568` | — | só P | test_deploy_developer_tags_the_last_publication_first (test-aiwp-cmds.sh) | none |
| I-368 | main: pasta do checkout e override de binds | `.work/deploy/<clone_name>-main` e `<pasta>.binds.compose.yaml` `aiwp-cmds.sh:2570-2571` | — | só P | test_deploy_main_builds_a_checkout_of_main_under_the_final_name (test-aiwp-cmds.sh) | none |
| I-369 | main: checkout antigo ainda montado | `require_unbound <pasta>` antes de apagar `aiwp-cmds.sh:2572` | — | só P | test_deploy_main_binds_the_data_of_projects_and_never_deletes_a_bound_checkout (test-aiwp-cmds.sh) | none |
| I-370 | main: limpeza e pasta-mãe | `rm -rf` da pasta e do override; `mkdir -p` de `.work/deploy/` `aiwp-cmds.sh:2573-2574` | — | só P | none | none |
| I-371 | main: clone local | `git clone -q --local --no-checkout <src> <pasta>`; falha → `die 1 "could not make the checkout of main"` `aiwp-cmds.sh:2575` | — | só P | test_deploy_main_builds_a_checkout_of_main_under_the_final_name (test-aiwp-cmds.sh) | none |
| I-372 | main: main do remoto | URL de `origin` de `projects/<repo>`; `timeout 120 git fetch -q <url> main` → `FETCH_HEAD` `aiwp-cmds.sh:2576-2579` | — | só P | test_deploy_main_builds_a_checkout_of_main_under_the_final_name (test-aiwp-cmds.sh) | none |
| I-373 | main: fetch falhou | com URL: `"attention: could not fetch main from the remote of $repo; deploying the local main"`; usa `refs/heads/main` local `aiwp-cmds.sh:2580-2582` | — | só P | none | none |
| I-374 | main: sem main | apaga a pasta, `die 1 "$repo has no main to deploy"` `aiwp-cmds.sh:2584` | — | só P | none | none |
| I-375 | main: checkout destacado | `git checkout -q --detach <start>` `aiwp-cmds.sh:2585` | — | só P | test_deploy_main_builds_a_checkout_of_main_under_the_final_name (test-aiwp-cmds.sh) | none |
| I-376 | main: cópia dos `.env` e `local.settings.json` | `copy_env_files <src> <pasta>`: pula repos aninhados, `.git`, `node_modules`, `.terraform`, arquivo já existente; imprime `"copied: <rel>"` `aiwp-cmds.sh:2586`, `536-552` | — | só P | test_deploy_main_builds_a_checkout_of_main_under_the_final_name (test-aiwp-cmds.sh) | none |
| I-377 | main: binds montados de `projects/<repo>` | `agent_copy deploy-binds <project> <pasta> <src> <override> <root> -- <opts>`; cada linha impressa vira opção de compose; falha → apaga pasta e override, `die 1 "nothing deployed (above)"` `aiwp-cmds.sh:2589-2591` | — | só P | test_deploy_main_binds_the_data_of_projects_and_never_deletes_a_bound_checkout (test-aiwp-cmds.sh) | none |
| I-378 | sha e carimbo | `git rev-parse --short HEAD` da pasta (ou `nogit`); `date +%Y%m%d-%H%M%S` `aiwp-cmds.sh:2593-2594` | — | só P | test_deploy_developer_tags_the_last_publication_first (test-aiwp-cmds.sh) | none |
| I-379 | `-p` forçado ao nome da stack final | `args=(-p <project> <opções>)` `aiwp-cmds.sh:2595` | — | só P | test_deploy_main_builds_a_checkout_of_main_under_the_final_name (test-aiwp-cmds.sh) | none |
| I-380 | Linha de início | `"deploy: $project from projects/$repo $branch at $sha"` `aiwp-cmds.sh:2596` | — | só P | none | none |
| I-381 | Tags de rollback antes do build | `tag_rollback <pasta> <stamp> <args>` `aiwp-cmds.sh:2597` | — | só P | test_deploy_developer_tags_the_last_publication_first (test-aiwp-cmds.sh) | none |
| I-382 | Build e subida | `docker compose <args> up -d --build` na pasta; rc guardado; nunca `down -v` `aiwp-cmds.sh:2598` | — | só P | test_deploy_developer_tags_the_last_publication_first (test-aiwp-cmds.sh) | none |
| I-383 | Checagem de rede depois | `network_recheck deploy <project> compose_down <pasta> <args>`; colisão → bloqueado (3) `aiwp-cmds.sh:2599` | — | só P | test_a_publication_whose_network_collides_goes_down_at_once (test-aiwp-cmds.sh) | none |
| I-384 | Tag `published-` só com sucesso | `tag_published` só se rc 0 e não bloqueado `aiwp-cmds.sh:2600` | — | só P | test_deploy_developer_tags_the_last_publication_first (test-aiwp-cmds.sh); test_a_publication_whose_network_collides_goes_down_at_once (test-aiwp-cmds.sh) | none |
| I-385 | main: remoção do checkout | `agent_copy bound-under <pasta>` sucesso → `"kept: <rel> (a container binds a path inside it)"`; senão `rm -rf` da pasta e do override `aiwp-cmds.sh:2601-2607` | — | só P | test_deploy_main_builds_a_checkout_of_main_under_the_final_name (test-aiwp-cmds.sh) | none |
| I-386 | Bloqueado pela rede | `exit 3` (depois da limpeza do checkout) `aiwp-cmds.sh:2608` | — | só P | test_a_publication_whose_network_collides_goes_down_at_once (test-aiwp-cmds.sh) | none |
| I-387 | `compose up` falhou | `die 1 "docker compose up failed (exit $rc); the images before it are <name>:rollback-latest: bash scripts/aiwp-cmds.sh rollback $repo"` `aiwp-cmds.sh:2609` | — | só P | none | none |
| I-388 | Sucesso | `"deployed: $project from projects/$repo $branch at $sha (rollback: bash scripts/aiwp-cmds.sh rollback $repo)"`, exit 0 `aiwp-cmds.sh:2610` | — | só P | test_deploy_developer_tags_the_last_publication_first (test-aiwp-cmds.sh); test_deploy_main_builds_a_checkout_of_main_under_the_final_name (test-aiwp-cmds.sh) | none |
| I-1405 | `--help`/`-h` em `deploy` e `rollback` | sem ajuda própria: `--help` vira `<repo>` e cai em `final_folder`, depois em `source_repo`: `die 1 "repo not found: --help"` `aiwp-cmds.sh:2552`, `2617`, `474` | — | só P | none | none |
| I-1406 | Aviso do guard-bash na sessão | `aiwp_verdict` devolve `warn` para `deploy` (fora `--help`): `systemMessage` "WARNING: aiwp-cmds.sh deploy — it updates the final stack of a project, the one the person uses, from a branch — ...", sem decisão de permissão. Ao lado de um comando que pede confirmação, a recusa "Run it alone" mostra o aviso `guard-bash.py:1059-1065`, `1564-1567` | — (`caw-work.sh` fora de `AIWP_SCRIPTS`, `guard-bash.py:852`) | só P | test_aiwp_warnings (test-guard-bash.sh); test_protected_folders (test-guard-bash.sh) | none |

### 1.12 rollback

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-389 | Comando que volta a stack final às tags `rollback-latest` | `rollback <repo> [-- <docker compose options>...]`, dispatch `aiwp-cmds.sh:2704`, `cmd_rollback` `aiwp-cmds.sh:2614`; usage `aiwp-cmds.sh:207-209` | — | só P | test_rollback_points_the_final_stack_back_and_never_builds (test-aiwp-cmds.sh) | none |
| I-390 | Sem argumento | `die 2 "usage: rollback <repo> [-- <docker compose options>...]"` `aiwp-cmds.sh:2615` | — | só P | none | none |
| I-391 | Pasta da stack; clone recusado | `final_folder "$1"` (`"refused: ... is a clone: its copy has no rollback tags ..."`) `aiwp-cmds.sh:2617` | — | só P | test_rollback_points_the_final_stack_back_and_never_builds (test-aiwp-cmds.sh) | none |
| I-392 | Separador `--` e opções | `--` opcional; o resto vai ao compose (sem `-p` forçado) `aiwp-cmds.sh:2619` | — | só P | none | none |
| I-393 | `docker` ausente | `die 1 "docker not found"` `aiwp-cmds.sh:2620` | — | só P | none | none |
| I-394 | Checagem de rede antes | `network_guard rollback` `aiwp-cmds.sh:2621` | — | só P | test_publications_are_blocked_by_a_network_conflict (test-aiwp-cmds.sh) | none |
| I-395 | Retag de cada imagem | para cada imagem de `docker compose <opts> config --images` com `<name>:rollback-latest` (`docker image inspect`): `docker tag <name>:rollback-latest <ref>`, imprime `"rolled back: $ref <- $name:rollback-latest"` `aiwp-cmds.sh:2622-2631` | — | só P | test_rollback_points_the_final_stack_back_and_never_builds (test-aiwp-cmds.sh) | none |
| I-396 | Nenhuma tag de rollback | `die 1 "no rollback-latest tag for the images of this stack"` `aiwp-cmds.sh:2632` | — | só P | test_rollback_points_the_final_stack_back_and_never_builds (test-aiwp-cmds.sh) | none |
| I-397 | Subida sem build | `docker compose <opts> up -d --no-build`; volumes nunca tocados `aiwp-cmds.sh:2633` | — | só P | test_rollback_points_the_final_stack_back_and_never_builds (test-aiwp-cmds.sh) | none |
| I-398 | Checagem de rede depois | nome do projeto via `config --format json` (vazio: pula); `network_recheck rollback <project> compose_down <pasta> <opts> \|\| exit 3` `aiwp-cmds.sh:2634-2637` | — | só P | none | none |
| I-399 | Código de saída | o de `compose up` `aiwp-cmds.sh:2638` | — | só P | test_rollback_points_the_final_stack_back_and_never_builds (test-aiwp-cmds.sh) | none |

### 1.13 playground

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-400 | Comando que roda o projeto sem Docker | `playground <work>/<clone> \| <repo> [-- ...] \| --stop <t> \| --destroy <t> \| --status [<t>]`, dispatch `aiwp-cmds.sh:2705`, `cmd_playground` `aiwp-cmds.sh:1888`; usage `aiwp-cmds.sh:210-227` | — | só P | test_usage (test-aiwp-cmds.sh); test_usage_and_refusals (test-playground.sh) | none |
| I-401 | `python3` ausente | `die 1 "python3 not found"` `aiwp-cmds.sh:1891` | — | só P | none | none |
| I-402 | Texto de usage nos erros | `"usage: playground <work>/<clone> \| <repo> [-- <docker compose options>...] \| --stop <target> \| --destroy <target> \| --status [<target>]"`, exit 2 `aiwp-cmds.sh:1889` | — | só P | test_usage_and_refusals (test-playground.sh) | none |
| I-403 | `--stop`/`--destroy` sem exatamente um alvo | `die 2 "$usage"` `aiwp-cmds.sh:1894` | — | só P | test_usage_and_refusals (test-playground.sh) | none |
| I-404 | `--stop <alvo>` | `playground.py stop --root <root> --folder <pasta>` (pasta e logs ficam; imprime `"stopped: ..."`) `aiwp-cmds.sh:1895-1897` | — | só P | test_the_final_stack_stop_status_and_destroy (test-playground.sh) | none |
| I-405 | `--destroy <alvo>` | `playground.py stop --root <root> --folder <pasta> --delete` (`"deleted: ..."`; sem playground: `"no playground: ..."`, exit 0) `aiwp-cmds.sh:1898-1899` | — | só P | test_the_final_stack_stop_status_and_destroy (test-playground.sh) | none |
| I-406 | `--status` com mais de um alvo | `die 2 "$usage"` `aiwp-cmds.sh:1903` | — | só P | test_usage_and_refusals (test-playground.sh) | none |
| I-407 | `--status <alvo>` | `playground.py status --root <root> --folder <pasta> --detail` `aiwp-cmds.sh:1904-1905` | — | só P | test_the_final_stack_stop_status_and_destroy (test-playground.sh) | none |
| I-408 | `--status` sozinho | `playground.py status --root <root>` (todos; nenhum: `"no playground"`) `aiwp-cmds.sh:1906-1907` | — | só P | test_the_final_stack_stop_status_and_destroy (test-playground.sh) | none |
| I-409 | Sem argumento ou outra opção `-*` | `die 2 "$usage"` `aiwp-cmds.sh:1910` | — | só P | test_usage_and_refusals (test-playground.sh) | none |
| I-410 | Início: argumento extra sem `--` | barra final removida do alvo; segundo argumento diferente de `--` → `die 2 "$usage"` `aiwp-cmds.sh:1912-1915` | — | só P | test_usage_and_refusals (test-playground.sh) | none |
| I-411 | Início: origem | clone → `clone_path` (`"not found: ..."`, exit 1); senão `final_folder` (repo de `projects/`; `custom` exit 2; `"repo not found: ..."` exit 1) `aiwp-cmds.sh:1916-1920` | — | só P | test_usage_and_refusals (test-playground.sh) | none |
| I-412 | Início: execução | `exec python3 -I scripts/playground.py start --root <root> --source <src> --folder <pasta> --target <alvo> -- <opts>`; exit do helper (0, ou 1 quando um serviço falhou) `aiwp-cmds.sh:1921-1923` | — | só P | test_a_copy_runs_without_docker_and_close_destroys_it (test-playground.sh); test_the_final_stack_stop_status_and_destroy (test-playground.sh) | none |
| I-413 | Pasta de um clone | `playground_folder`: tira prefixo absoluto ou `.work/clones/`; nome do clone deve casar `^[A-Za-z0-9_-][A-Za-z0-9._-]*$`, senão `die 2 "not a clone of .work/clones/<work>/: $1"`; → `.work/playgrounds/<work>/<clone>` `aiwp-cmds.sh:1872-1880` | — | só P | test_usage_and_refusals (test-playground.sh); test_the_gate_merge_destroys_the_playground_of_its_clone_only (test-playground.sh) | none |
| I-414 | Pasta de um repo | recusa `/*`, `*..*`, vazio, `custom`, `-*` com `die 2 "the playground runs <work>/<clone> or a repo of projects/: $1"`; tira `./`; → `.work/playgrounds/final/<repo com / como -->` `aiwp-cmds.sh:1882-1884` | — | só P | test_usage_and_refusals (test-playground.sh); test_the_final_stack_stop_status_and_destroy (test-playground.sh) | none |
| I-415 | Destruição dos playgrounds de uma work ou de um clone | `destroy_playgrounds <work> [<clone>]`: sem `.work/playgrounds/<work>` retorna 0; cada subpasta (filtrada pelo clone) → `playground.py stop --root --folder --delete`; falha → rc 1; sem clone, `rmdir` da pasta da work `aiwp-cmds.sh:1849-1860` | — | só P | test_a_copy_runs_without_docker_and_close_destroys_it (test-playground.sh); test_the_gate_merge_destroys_the_playground_of_its_clone_only (test-playground.sh) | none |
| I-416 | Linha de estado de um playground | `playground_status <pasta> <indent>`: só com `playground.json`; `playground.py status --root --folder`; falha → `"playground: <rel>: its state cannot be read"` `aiwp-cmds.sh:1863-1868` | — | só P | test_a_copy_runs_without_docker_and_close_destroys_it (test-playground.sh) | none |
| I-417 | `status` mostra playgrounds | por clone, com recuo de 2 espaços `aiwp-cmds.sh:1818`; sem `<work>`, cada `.work/playgrounds/final/*` sem recuo `aiwp-cmds.sh:1823` | — (status de M não tem playground) | só P | test_a_copy_runs_without_docker_and_close_destroys_it (test-playground.sh); test_the_final_stack_stop_status_and_destroy (test-playground.sh) | none |
| I-418 | `close` destrói os playgrounds da work | `destroy_playgrounds "$work" \|\| echo "attention: a playground of .work/playgrounds/$work was not destroyed (above); the folder goes anyway"` `aiwp-cmds.sh:2062` | — | só P | test_a_copy_runs_without_docker_and_close_destroys_it (test-playground.sh) | none |
| I-1407 | `--status <alvo>` com alvo inválido | `playground_folder` roda num `$(...)` usado como argumento. O `die 2` imprime o erro, mas `set -e` não vale ali. Então `playground.py status --root <root> --folder "" --detail` roda com a pasta vazia, que o helper aceita, e lista todos os playgrounds, com exit 0 `aiwp-cmds.sh:1905`, `1878`, `1882`; `playground.py:2270-2281`, `2325` | — | só P | none | none |

### 1.14 Grupos de cópia Docker

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-419 | Chamada do helper `agent-copy.py` | `python3 -I $root/scripts/agent-copy.py "$@"` `aiwp-cmds.sh:1729-1731` | `python3 -I $root/workspace/scripts/agent-copy.py "$@"` `caw-work.sh:2184-2186` | difere: caminho (`scripts/` instalado vs `workspace/scripts/` do repositório) | test_close_destroys_only_the_copy_groups_by_label (test-aiwp-cmds.sh) | test_status_and_close_with_copy_groups (test-caw-work.sh) |
| I-420 | Caminho do override de um clone | função `copy_override`: `<pasta da work>/agent-<clone>.compose.yaml` `aiwp-cmds.sh:1734-1737` | sem função; montado em `publish_tool` como `agent-<tool>.compose.yaml` `caw-work.sh:2246` | difere: função por clone vs caminho inline por tool | test_up_publishes_the_copy_in_its_own_group (test-aiwp-cmds.sh) | test_publish_routes_by_what_changed (test-caw-work.sh) |
| I-421 | Leitura do grupo gravado no override | `override_group <arquivo>`: arquivo ausente → nada; primeira linha `name: "agent_[0-9a-z_-]*"` (sed + head) `aiwp-cmds.sh:1740-1743` | `work_groups <pasta da work>`: o mesmo sed para cada `agent-*.compose.yaml` da work; sempre retorna 0 `caw-work.sh:2189-2195` | difere: P lê um arquivo (o do clone); M lê todos da work | test_status_lists_the_groups_of_each_clone (test-aiwp-cmds.sh) | test_status_and_close_with_copy_groups (test-caw-work.sh) |
| I-422 | Grupo de uma work | dentro de `copy_group`: `agent_${work:5:2}${work:8:2}-${work:11}` `aiwp-cmds.sh:1754`, também `aiwp-cmds.sh:2504` | `work_group`: a mesma fórmula `caw-work.sh:2229-2231` | igual | test_up_publishes_the_copy_in_its_own_group (test-aiwp-cmds.sh) | test_publish_routes_by_what_changed (test-caw-work.sh) |
| I-423 | Grupo de um clone com colisão | `copy_group`: grupo do override; senão base; se outro `agent-*.compose.yaml` da work grava a base → `<base>--<clone em minúsculas, fora de [a-z0-9-] vira ->` (hífen inicial removido) `aiwp-cmds.sh:1748-1764` | — (sempre `--<tool>`, sem checar colisão) | só P | test_a_second_clone_or_another_folder_gets_its_own_group (test-aiwp-cmds.sh) | none |
| I-424 | "Docker: not reachable" uma vez por execução | variável `docker_down=0` `aiwp-cmds.sh:1768`; `copies_status` sai cedo se 1 `aiwp-cmds.sh:1771` | `docker_down=0` `caw-work.sh:2198`; saída cedo `caw-work.sh:2201` | igual | test_status_lists_the_groups_of_each_clone (test-aiwp-cmds.sh) | test_status_and_close_with_copy_groups (test-caw-work.sh) |
| I-425 | Argumentos de `agent-copy.py list` | `--under <clone>` + `--group <grupo do override do clone>` `aiwp-cmds.sh:1772-1774` | `--under <clone>` + `--group` para cada grupo de todos os overrides da work `caw-work.sh:2202-2203` | difere: M lista também os grupos dos outros overrides da work em cada clone | test_status_lists_the_groups_of_each_clone (test-aiwp-cmds.sh) | test_status_and_close_with_copy_groups (test-caw-work.sh) |
| I-426 | Condição de Docker alcançável em `copies_status` | `docker` e `python3` no PATH, senão rc 3 `aiwp-cmds.sh:1775` | `docker` no PATH e `workspace/scripts/agent-copy.py` existe, senão rc 3 `caw-work.sh:2204` | difere: P checa `python3`; M checa o arquivo do helper | test_status_lists_the_groups_of_each_clone (test-aiwp-cmds.sh) | test_status_and_close_with_copy_groups (test-caw-work.sh) |
| I-427 | Listagem | `agent_copy list <args> 2>/dev/null` `aiwp-cmds.sh:1776` | o mesmo `caw-work.sh:2205` | igual | test_status_lists_the_groups_of_each_clone (test-aiwp-cmds.sh) | test_status_and_close_with_copy_groups (test-caw-work.sh) |
| I-428 | Docker fora (rc 3) | `docker_down=1; echo "Docker: not reachable"`, retorno 0 `aiwp-cmds.sh:1779` | o mesmo `caw-work.sh:2208` | igual | test_status_lists_the_groups_of_each_clone (test-aiwp-cmds.sh) | test_status_and_close_with_copy_groups (test-caw-work.sh) |
| I-429 | Outra falha da listagem | `"  copy: the groups could not be listed"`, retorno 0 `aiwp-cmds.sh:1780` | o mesmo `caw-work.sh:2209` | igual | none | none |
| I-430 | Linha por grupo | cada linha `grupo<TAB>estado<TAB>portas` → `"  copy: $group $state ports=$ports"` `aiwp-cmds.sh:1782-1784` | o mesmo `caw-work.sh:2211-2213` | igual | test_status_lists_the_groups_of_each_clone (test-aiwp-cmds.sh); test_real_docker_copy_beside_the_final_stack (test-aiwp-cmds.sh) | test_status_and_close_with_copy_groups (test-caw-work.sh); test_real_docker_publish_of_a_tool (test-caw-work.sh) |
| I-431 | Quem chama `copies_status` (status) | `cmd_status`, para todo clone com `.git`, depois de `clone_status` `aiwp-cmds.sh:1817` | no fim de `clone_status`, só para clone de work; clone não feito por `open` e clone de promoção (`caw.flow`) retornam antes, sem linhas `copy:` `caw-work.sh:2161`, `2166-2173`, `2180` | difere: M omite as cópias de clones de promoção e de pastas que não são clones de open | test_status_lists_the_groups_of_each_clone (test-aiwp-cmds.sh) | test_status_and_close_with_copy_groups (test-caw-work.sh) |
| I-432 | Argumentos de `destroy_copies` | lista de clones: para cada um, grupo do seu override + `--under <clone>` `aiwp-cmds.sh:1830-1836` | uma pasta de work: grupos de todos os overrides + `--under` para cada subpasta com `.git` `caw-work.sh:2218-2221` | difere: P recebe clones; M recebe a pasta da work | test_close_destroys_only_the_copy_groups_by_label (test-aiwp-cmds.sh) | test_status_and_close_with_copy_groups (test-caw-work.sh) |
| I-433 | Nada a destruir | sem argumentos montados → retorno 0 `aiwp-cmds.sh:1837` | o mesmo `caw-work.sh:2222` | igual | none | none |
| I-434 | Docker fora ao destruir | só `command -v docker`; senão `"Docker: not reachable: no copy destroyed"`, retorno 1 `aiwp-cmds.sh:1838` | `docker` no PATH e `workspace/scripts/agent-copy.py` existe; mesma mensagem, retorno 1 `caw-work.sh:2223-2224` | difere: M checa também o arquivo do helper | none | none |
| I-435 | Destruição por label e nome `agent_` | `agent_copy destroy <args> 2>&1` (`"destroyed: <g> (n containers, n networks, n volumes, n images)"`, `"kept: <p> (not a copy group)"`, `"nothing to destroy: <g>"`; nome fora de `^agent_[0-9]{4}-[a-z0-9][a-z0-9-]*$` recusado) `aiwp-cmds.sh:1839`; usage `aiwp-cmds.sh:389-392` | o mesmo helper `caw-work.sh:2225`; usage `caw-work.sh:211-213` | igual | test_close_destroys_only_the_copy_groups_by_label (test-aiwp-cmds.sh); test_a_name_that_is_not_a_copy_group_is_never_destroyed (test-aiwp-cmds.sh) | test_status_and_close_with_copy_groups (test-caw-work.sh); test_real_docker_publish_of_a_tool (test-caw-work.sh) |
| I-436 | `close` destrói as cópias da work | só se há clones: `destroy_copies <clones> \|\| echo "attention: a copy group of .work/clones/$work was not destroyed (above); the folder goes anyway"` `aiwp-cmds.sh:2061` | sempre: `destroy_copies <pasta da work> \|\| echo "attention: a Docker copy group of .work/clones/$work was not destroyed (above); the folder goes anyway"` `caw-work.sh:2529` | difere: texto ("a copy group" vs "a Docker copy group") e M roda mesmo sem clone | test_close_destroys_only_the_copy_groups_by_label (test-aiwp-cmds.sh) | test_status_and_close_with_copy_groups (test-caw-work.sh) |
| I-437 | `close` recusado não destrói nada | a recusa sai antes de `aiwp-cmds.sh:2061` | a recusa sai em `caw-work.sh:2490-2494`, antes de `caw-work.sh:2529` | igual | test_up_publishes_the_copy_in_its_own_group (test-aiwp-cmds.sh) | test_status_and_close_with_copy_groups (test-caw-work.sh) |
| I-438 | Arquivos de cópia aceitos na pasta da work pelo `close` | `gate-*.md`, `.gate-*`, `.request`, `attempts.json`, `agent-*.compose.yaml`, `agent-*.ports.env` `aiwp-cmds.sh:1964` | `agent-*.compose.yaml`, `agent-*.ports.env`, `agent-test-install.log`, `.request`, `attempts.json` `caw-work.sh:2406` | difere: P aceita os arquivos do gate; M aceita o log da instalação de teste | test_up_publishes_the_copy_in_its_own_group (test-aiwp-cmds.sh) | test_status_and_close_with_copy_groups (test-caw-work.sh) |
| I-439 | Comando interno `_destroy-copies` | dispatch `aiwp-cmds.sh:2756-2772`; usage `aiwp-cmds.sh:380-381` | — | só P | test_the_gate_merge_destroys_the_playground_of_its_clone_only (test-playground.sh) | none |
| I-440 | `_destroy-copies`: aridade | `$# != 1` → `die 2 "usage: _destroy-copies <work>[/<clone>]"` `aiwp-cmds.sh:2758` | — | só P | none | none |
| I-441 | `_destroy-copies <work>/<clone>` | `clone_path`; `destroy_playgrounds <work> <clone>` e `destroy_copies <clone>`, cada falha → rc 1 `aiwp-cmds.sh:2760-2763` | — | só P | test_the_gate_merge_destroys_the_playground_of_its_clone_only (test-playground.sh) | none |
| I-442 | `_destroy-copies <work>` | `work_re` e pasta existente, senão `die 1 "not found: .work/clones/$1"`; `destroy_playgrounds <work>`; `destroy_copies` das subpastas com `.git` `aiwp-cmds.sh:2764-2770` | — | só P | test_the_gate_merge_destroys_the_playground_of_its_clone_only (test-playground.sh) | none |
| I-443 | `_destroy-copies`: saída | `exit "$rc"` (0 ou 1) `aiwp-cmds.sh:2771` | — | só P | none | none |
| I-444 | O gate destrói a cópia do clone após o merge | `aiwp-gate.sh:1139`: `bash <aiwp-cmds.sh> _destroy-copies "<work>/<clone>"`; falha → `"attention: a Docker copy group of <work>/<clone> was not destroyed (above); the merge stands; bash scripts/aiwp-cmds.sh close <work> destroys it"` | — (`/caw-merge` não destrói cópias; só `close`) | só P | test_the_gate_merge_destroys_the_playground_of_its_clone_only (test-playground.sh) | none |

### 1.15 Rede e imagens

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-445 | Teste "o argumento é um clone" | `is_clone_arg`: tira `.work/clones/` ou `$work_root/`; primeiro segmento casa `work_re` e contém `/` `aiwp-cmds.sh:2393-2397`; usado por `up`, `down`, `final_folder`, `playground_folder`, `cmd_playground` | — | só P | test_up_refuses_what_it_cannot_isolate_and_the_final_stack (test-aiwp-cmds.sh); test_deploy_refuses_a_moved_checkout_a_copy_and_a_clone (test-aiwp-cmds.sh) | none |
| I-446 | Checagem de rede antes de publicar | `network_guard <point>`: `CLAUDE_PROJECT_DIR=$root python3 -I scripts/docker-network.py guard --point <up\|deploy\|rollback>` `aiwp-cmds.sh:2401-2403` | — | só P | test_publications_are_blocked_by_a_network_conflict (test-aiwp-cmds.sh) | none |
| I-447 | Rede em colisão (rc 3) | box C pelo helper; stderr `"blocked: nothing published (the Docker network check fails)"`; `exit 3` `aiwp-cmds.sh:2406` | — | só P | test_publications_are_blocked_by_a_network_conflict (test-aiwp-cmds.sh) | none |
| I-448 | Checagem não pôde rodar | `die 1 "the Docker network check could not run (exit $rc): nothing published"` `aiwp-cmds.sh:2407` | — | só P | test_publications_are_blocked_by_a_network_conflict (test-aiwp-cmds.sh) | none |
| I-449 | Checagem depois de publicar | `network_recheck <point> <project> <comando...>`: `docker-network.py guard --point <p> --project <project>`; rc diferente de 3 → retorno 0 `aiwp-cmds.sh:2413-2417` | — | só P | test_a_publication_whose_network_collides_goes_down_at_once (test-aiwp-cmds.sh) | none |
| I-450 | Colisão depois de publicar | stderr `"blocked: a network of $project collides with a network of this machine: $project goes down now"`; roda o comando dado (destroy do grupo ou `compose_down`); retorno 3 `aiwp-cmds.sh:2418-2420` | — | só P | test_a_publication_whose_network_collides_goes_down_at_once (test-aiwp-cmds.sh) | none |
| I-451 | Derrubada falhou | stderr `"attention: $project could not be taken down: stop it by hand (docker compose -p $project down) before anything else"` `aiwp-cmds.sh:2419` | — | só P | none | none |
| I-452 | Pasta da stack final: clone recusado | `final_folder`: `die 1 "refused: $1 is a clone: its copy has no rollback tags and is not a final stack (publish it again with up)"` `aiwp-cmds.sh:2425` | — | só P | test_deploy_refuses_a_moved_checkout_a_copy_and_a_clone (test-aiwp-cmds.sh); test_rollback_points_the_final_stack_back_and_never_builds (test-aiwp-cmds.sh) | none |
| I-453 | Pasta da stack final: `custom` recusado | `custom` ou `custom/*` → `die 2 "<repo> is a repo of projects/ with a compose stack: $1"` `aiwp-cmds.sh:2426` | — | só P | test_usage_and_refusals (test-playground.sh) | none |
| I-454 | Pasta da stack final: repo de `projects/` | `source_repo`: `die 2 "<repo> is a folder relative to projects/: $1"` (absoluto, `..`, vazio, a própria `projects/`), `die 1 "repo not found: $1"`, `die 1 "not the root of a git repo: $1"` `aiwp-cmds.sh:2427`, `462-478` | — | só P | test_usage_and_refusals (test-playground.sh) | none |
| I-455 | Imagens dos containers da stack | `stack_images`: `docker compose <opts> ps -aq` na pasta; `docker inspect -f '{{.Config.Image}} {{.Image}}'` de cada; `sort -u` `aiwp-cmds.sh:2431-2437` | — | só P | test_deploy_developer_tags_the_last_publication_first (test-aiwp-cmds.sh) | none |
| I-456 | Poda de tags | `prune_tags <name> <prefix>`: tags `^<prefix>-YYYYMMDD-HHMMSS` de `docker image ls`, mantém as 3 mais novas; `docker image rm <name>:<tag>` → `"untagged: <name>:<tag>"` ou `"attention: kept <name>:<tag> (in use)"` `aiwp-cmds.sh:2440-2446` | — | só P | test_deploy_developer_tags_the_last_publication_first (test-aiwp-cmds.sh) | none |
| I-457 | Tag de rollback das imagens em uso | `tag_rollback`: nome = ref sem `:tag`; `docker tag <id> <name>:rollback-latest` e `<name>:rollback-<stamp>`; `"rollback: $name:rollback-latest ($id)"`; poda `rollback` `aiwp-cmds.sh:2450-2462` | — | só P | test_deploy_developer_tags_the_last_publication_first (test-aiwp-cmds.sh) | none |
| I-458 | Tag de rollback de imagem sem container | imagens de `docker compose <opts> config --images` não cobertas: a tag `published-*` mais nova vira `rollback-latest` e `rollback-<stamp>`, `"rollback: $name:rollback-latest ($last)"`; sem nenhuma: `"first publication of $name: no checkpoint yet"` `aiwp-cmds.sh:2463-2475` | — | só P | test_deploy_developer_tags_the_last_publication_first (test-aiwp-cmds.sh) | none |
| I-459 | Tag de publicação | `tag_published`: `docker tag <id> <name>:published-<stamp>-<sha>`; poda `published`; sem mensagem `aiwp-cmds.sh:2479-2489` | — | só P | test_deploy_developer_tags_the_last_publication_first (test-aiwp-cmds.sh) | none |
| I-460 | Pasta montada por um container | `require_unbound <pasta>`: pasta ausente → ok; `agent_copy bound-under <pasta>` rc 1 → ok; rc 0 → `die 1 "refused: a container binds <rel>, which is never deleted while in use; nothing deployed: $out"`; outro → `die 1 "Docker not reachable: <rel> is kept; nothing deployed"` `aiwp-cmds.sh:2532-2541` | — | só P | test_deploy_main_binds_the_data_of_projects_and_never_deletes_a_bound_checkout (test-aiwp-cmds.sh) | none |
| I-461 | Derrubada da stack final | `compose_down <pasta> <opts>`: `docker compose <opts> down`, nunca `-v` `aiwp-cmds.sh:2643-2647` | — | só P | test_a_publication_whose_network_collides_goes_down_at_once (test-aiwp-cmds.sh) | none |
| I-462 | Código de saída 3 | documentado: `"3 blocked by the Docker network check (up, deploy, rollback: box C)"` `aiwp-cmds.sh:397` | códigos 0, 1, 2 apenas `caw-work.sh:498` | só P | test_publications_are_blocked_by_a_network_conflict (test-aiwp-cmds.sh) | none |

### 1.16 merged

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-463 | Sintaxe | `merged <work>/<clone> [--request <name>]`, alvo obrigatório (aiwp-cmds.sh:2092-2100; usage 228) | `merged [<work>] [--request <name>]`, work opcional (caw-work.sh:1570-1578; usage 236) | difere: P exige `<work>/<clone>`; M aceita nada (raiz) ou `<work>[/<clone>]` | test_merged_from_to_do_and_refusals (test-aiwp-cmds.sh) | test_merged_at_the_root (test-caw-work.sh) |
| I-464 | `--help` | — (`-*` cai no usage, exit 2) (aiwp-cmds.sh:2095) | `--help`/`-h` imprime o usage, exit 0 (caw-work.sh:1572) | só M | none | none |
| I-465 | `--request` sem valor (ou vazio) | die 2 "--request needs a name" (aiwp-cmds.sh:2094) | die 2 "--request needs a request name" (caw-work.sh:1573) | difere: texto | none | none |
| I-466 | Opção desconhecida ou segundo posicional | die 2 "usage: merged <work>/<clone> [--request <name>]" (aiwp-cmds.sh:2095-2096) | die 2 "usage: merged [<work>] [--request <name>]" (caw-work.sh:1574-1575) | difere: texto do usage | none | none |
| I-467 | Sem alvo | die 2 com o usage (aiwp-cmds.sh:2100) | roda na raiz; sem `--request`: die 2 "merged with no <work> needs --request <name>" (caw-work.sh:1599) | difere: P recusa, M usa a raiz | none | test_merged_at_the_root (test-caw-work.sh) |
| I-468 | Resolução do clone | clone_path: absoluto, `.work/clones/...` ou relativo a `.work/clones/`; "not found: <given>" exit 1; "refused: <given> is not a clone under .work/clones/<work>/" exit 1; "not a clone: <given>" exit 1 (aiwp-cmds.sh:444-458, 2101) | clone_path: `<work>` validado por `flow_common work-name` (exit 2 "<work> must be <yyyy-mm-dd>-<kebab-slug>: ..."), clone padrão `claude-cli-agents-workspace`, "not found: .work/clones/<work>/<name>" exit 1, "not a clone made by open: ..." exit 1 (caw-work.sh:622-634, 1580) | difere: formas aceitas e textos | none | none |
| I-469 | Configuração lida do clone | `aiwp.source`, `aiwp.base`, `aiwp.branch`; falhas die 1 "not a clone made by open: <work>/<clone>", "the clone records no base: ...", "the clone records no branch: ..." (aiwp-cmds.sh:2104-2106) | `caw.branch` (clone_branch); nenhuma base lida (caw-work.sh:1584, 615-618) | difere: chaves aiwp.* com base e branch obrigatórias vs só caw.branch | none | none |
| I-470 | Clone de promoção | — | `caw.flow` setado: die 1 "refused: <where> is a promotion clone: /caw-promote moves its requests; nothing was changed" (caw-work.sh:1582-1583) | só M | none | none |
| I-471 | Fix ou way down recusado | `flow type` em fix-qa, fix-main, fix-qa-down, fix-main-down: die 1 "refused: <branch> is a fix of <base> or its way down: /bugfix records its request, never merged; nothing was changed" (aiwp-cmds.sh:2107-2111) | mesmo teste: die 1 "refused: <branch> is a fix of qa or main or its way down: /caw-bugfix records its request, never merged; nothing was changed" (caw-work.sh:1585-1589) | difere: texto (base vs "qa or main", /bugfix vs /caw-bugfix) | test_merged_from_to_do_and_refusals (test-aiwp-cmds.sh) | none |
| I-472 | Modo raiz (sem clone) | — | target = raiz; HEAD deve estar em developer, senão die 1 "refused: merged with no <work> runs at the root on developer only (a session with no clone); nothing was changed"; o commit fica na raiz, sem push (caw-work.sh:1590-1595) | só M | none | test_merged_at_the_root (test-caw-work.sh) |
| I-473 | Nome da request | `--request` sem `request:` e `.md`; senão a do `.request` da work; sem nenhuma: die 2 ".work/clones/<work> records no request: give --request <name> (a request of to-do that never went through doing)"; regex falho: die 2 "--request names one request of the index of custom/: <spec>" (aiwp-cmds.sh:2137-2146) | request_name: tira só `.md`, regex e não README, senão exit 2 "<name> is one request of the index of maintainers/ (its name, with or without .md; no folder, not README): ..."; work sem request: mesma mensagem de P (caw-work.sh:1596-1603, 846-851) | difere: M não aceita `request:<name>`; textos | test_merged_from_to_do_and_refusals (test-aiwp-cmds.sh) | test_merged_at_the_root (test-caw-work.sh) |
| I-474 | Steps restantes (index_steps_done) | antes do registro do gate, no índice de custom/, comando `/request`; só quando o nome resolve pela regex (aiwp-cmds.sh:2112-2122) | depois de ler a entrada, no índice da work branch (index.py do alvo), comando `/caw-request` (caw-work.sh:1613-1614) | difere: índice lido, comando nomeado, ordem | test_merged_refuses_a_request_with_steps_left (test-aiwp-cmds.sh) | test_steps_of_a_request_in_the_maintenance (test-caw-work.sh) |
| I-475 | Registro da fase 1 do gate exigido | `.work/clones/<work>/.gate-<clone>`, senão `.gate-<clone>.merged`; nenhum: die 1 "phase 1 of the gate has not passed for <work>/<clone> (no .work/clones/<work>/.gate-<clone>): nothing to record; nothing was changed" (aiwp-cmds.sh:2123-2127) | — (merged roda antes da fase 1) | só P | test_merged_moves_the_request_to_dev_with_the_judged_sha (test-aiwp-cmds.sh) | none |
| I-476 | Sha registrado em repos | primeira palavra do registro do gate, 40 hex, senão die 1 ".work/clones/<work>/<registro> records no sha; nothing was changed" (aiwp-cmds.sh:2128-2129) | HEAD do alvo (caw-work.sh:1630) | difere: sha do registro do gate vs HEAD do alvo | test_merged_moves_the_request_to_dev_with_the_judged_sha (test-aiwp-cmds.sh) | test_merged_moves_the_request_to_dev_in_the_branch (test-caw-work.sh) |
| I-477 | Sha já na base da fonte | `merge-base --is-ancestor` em refs/heads/<base> ou refs/remotes/origin/<base> da fonte; senão die 1 "<base> of <src> does not hold <sha> yet: run phase 2 first (bash scripts/aiwp-cmds.sh gate --merge <work>/<clone> <sha>); nothing was changed" (aiwp-cmds.sh:2130-2132) | — | só P | test_merged_moves_the_request_to_dev_with_the_judged_sha (test-aiwp-cmds.sh) | none |
| I-478 | Nome do repo em repos | caminho da fonte relativo a projects/, ou à raiz (custom, custom/pocs/..., custom/tools/...) (aiwp-cmds.sh:2133-2136) | constante `claude-cli-agents-workspace` (maintenance_repo) (caw-work.sh:793) | difere: derivado da fonte vs constante | test_merged_moves_the_request_to_dev_with_the_judged_sha (test-aiwp-cmds.sh) | test_merged_moves_the_request_to_dev_in_the_branch (test-caw-work.sh) |
| I-479 | Índice e script usados | require_custom_index; `scripts/index.py` da raiz sobre custom/ (request_entry) (aiwp-cmds.sh:2147-2149) | `workspace/scripts/index.py` do alvo (clone ou raiz) sobre `<alvo>/maintainers`; "workspace/scripts/index.py not found in <where>; nothing was changed"; "<where> has no index of maintainers/requests/ (requests/index.json): nothing to move; nothing was changed" (caw-work.sh:1604-1607) | difere: index.py da raiz sobre custom/ vs index.py do próprio alvo, com mensagens próprias | none | none |
| I-480 | Entrada não encontrada ou ilegível | request_entry: rc 2 do show: die 1 "request not found in the index of custom/: <name> (...); nothing was changed"; outro rc: die 1 "the index of custom/ cannot be read: ... (bash scripts/aiwp-cmds.sh index check); nothing was changed"; JSON sem entrada: "the index of custom/ gave no entry for request:<name>; ..." (aiwp-cmds.sh:821-830) | uma mensagem: die 1 "request:<name> in <where>: <erro>; nothing was changed" (caw-work.sh:1608-1609) | difere: textos | none | test_merged_at_the_root (test-caw-work.sh) |
| I-481 | Status aceitos | to-do, doing, dev; outro: die 1 "refused: request:<name> is <status>: merged records a request in to-do, doing or dev; nothing was changed" (aiwp-cmds.sh:2150-2153) | idem (caw-work.sh:1619-1622) | igual | test_merged_moves_the_request_to_dev_with_the_judged_sha (test-aiwp-cmds.sh) | none |
| I-482 | Arquivo do item ausente | die 1 "custom/<from> not found: bash scripts/aiwp-cmds.sh index check; nothing was changed" (aiwp-cmds.sh:2154-2155) | die 1 "<from> not found in <where> (index.py check); nothing was changed" (caw-work.sh:1623-1624) | difere: texto | none | none |
| I-483 | Request de to-do que o /merge escreveu, sem commit | pending_request + commit_pending: commit "chore(requests): add <name>" com corpo "- written by /merge for .work/clones/<work>/<clone>" (aiwp-cmds.sh:2156-2160) | recusa: die 1 "<from> is not committed in <where>: a request is recorded first (index.py add, committed with its file); nothing was changed" (caw-work.sh:1628-1629) | difere: P commita, M recusa | test_merged_from_to_do_and_refusals (test-aiwp-cmds.sh) | none |
| I-484 | Mudanças não commitadas | require_clean_custom requests/index.json: die 1 "custom/ has changes not committed in what this commit would hold (another session's?): <caminhos>; commit them by path first; nothing was changed" (aiwp-cmds.sh:2161, 2260-2267) | qualquer mudança no alvo além de `<from>`: die 1 "refused: <where> has changes not committed besides <from> (<lista>): commit them, or put them away, first; nothing was changed" (caw-work.sh:1625-1627) | difere: escopo (index.json vs árvore toda) e texto | test_merged_moves_the_request_to_dev_with_the_judged_sha (test-aiwp-cmds.sh) | test_merged_moves_the_request_to_dev_in_the_branch (test-caw-work.sh) |
| I-485 | Arquivo da request não rastreado | die 1 "custom/<from> is not committed in custom/: commit it by path first; nothing was changed" (aiwp-cmds.sh:2162-2163) | ver I-483 (caw-work.sh:1628-1629) | difere: texto | none | none |
| I-486 | Varredura de segredos do Execution block | arquivo mudado: scan_custom_file (Docker + validate.sh); "custom/<from> holds a secret (the scan above): take it out of the file, then run merged again; ..." ou "the secret scan of custom/<from> did not run (<por quê>): its Execution block is committed only after the scan passes. Start Docker and run merged again; ..." (aiwp-cmds.sh:2164-2169) | — (a varredura de termos fica com o hook de push do clone) | só P | test_merged_moves_the_request_to_dev_with_the_judged_sha (test-aiwp-cmds.sh) | none |
| I-487 | Atalho "already" após o próprio commit | — (P detecta pelo rc 3, I-494) | status dev, assunto do HEAD "chore(requests): merged <name> into developer", sha de repos = HEAD^ e arquivo limpo: "already: request:<name> is in dev with claude-cli-agents-workspace at <HEAD^ 12>: nothing to commit", exit 0 (caw-work.sh:1631-1641) | só M | none | test_merged_moves_the_request_to_dev_in_the_branch (test-caw-work.sh) |
| I-488 | Cálculo de repos | python: remove o repo, adiciona {name, sha}, ordena por name, JSON compacto; falha: die 1 "the repos of request:<name> could not be read; nothing was changed" (aiwp-cmds.sh:2172-2178) | idem (caw-work.sh:1642-1648) | igual | test_merged_moves_the_request_to_dev_with_the_judged_sha (test-aiwp-cmds.sh) | test_merged_moves_the_request_to_dev_in_the_branch (test-caw-work.sh) |
| I-489 | index move para dev | só se status ≠ dev; recusa: die 1 "index move <name> dev refused: <msg>; nothing was changed" (aiwp-cmds.sh:2179-2181) | idem; "index move request:<name> dev refused: <msg>; nothing was changed" (caw-work.sh:1664-1667) | difere: texto (prefixo request:) | none | none |
| I-490 | index set repos= | recusa: put_back_move (se moveu) e die 1 "index set <name> repos= refused: <msg>" (aiwp-cmds.sh:2182-2185) | recusa: merged_undo (unstage, checkout de index.json, arquivo de volta) e die 1 "index set request:<name> repos= refused: <msg>; nothing was changed" (caw-work.sh:1656-1671) | difere: desfazer e texto | none | none |
| I-491 | Mensagem do commit | "chore(requests): merged <name> into <base>" + "- <repo> at <sha12>, the commit phase 1 judged" + "- the Execution block of the merge" quando o arquivo difere de HEAD:<from> (aiwp-cmds.sh:2187-2189) | "chore(requests): merged <name> into developer" + "- claude-cli-agents-workspace at <sha12>, the commit phase 1 judges with this one on top" + linha do Execution block quando o blob difere de HEAD:<to> e de HEAD:<from> (caw-work.sh:1678-1681) | difere: base fixa em M e texto | test_merged_moves_the_request_to_dev_with_the_judged_sha (test-aiwp-cmds.sh) | test_merged_moves_the_request_to_dev_in_the_branch (test-caw-work.sh) |
| I-492 | Trailer de agente | via commit_index com CLAUDECODE (aiwp-cmds.sh:884) | com CLAUDECODE (caw-work.sh:1682) | igual | none | none |
| I-493 | Construção e checagem do commit | commit_index: índice temporário a partir do HEAD de custom/ (index_commit, CAS), shape "request:<n> --to dev --set repos --edited", caminhos requests/index.json, to-do/, doing/, dev/<n>.md (aiwp-cmds.sh:2171, 2190) | git add -A dos caminhos, write-tree, commit-tree probe, `index.py shape <probe> request:<n> [--to dev] --set repos --edited`, depois `git commit -q -m` no índice real (caw-work.sh:1649-1653, 1672-1690) | difere: mecanismo; M omite `--to dev` quando já em dev | test_merged_moves_the_request_to_dev_with_the_judged_sha (test-aiwp-cmds.sh) | test_merged_moves_the_request_to_dev_in_the_branch (test-caw-work.sh) |
| I-494 | Nada novo para commitar | rc 3: "already: request:<name> is in dev with <repo> at <sha12>: nothing to commit", push_custom (empurra os deixados) (aiwp-cmds.sh:2193-2196) | árvore igual ao HEAD: "already: request:<name> is in dev with claude-cli-agents-workspace at <sha12>: nothing to commit", sem push (caw-work.sh:1674-1677) | difere: P empurra pendentes | test_merged_moves_the_request_to_dev_with_the_judged_sha (test-aiwp-cmds.sh); test_a_request_commit_left_unpushed_is_pushed_by_the_rerun (test-aiwp-cmds.sh) | none |
| I-495 | Shape recusado | put_back_move (status ≠ dev), ou checkout de index.json com "nothing committed or pushed: requests/index.json was put back, custom/ is as it was" / "nothing committed or pushed: custom/requests/index.json holds the new repos, not committed"; die 1 "the commit of request:<name> into dev was refused (above)" (aiwp-cmds.sh:2198-2208) | merged_undo, saída do shape em stderr, die 1 "the commit of request:<name> into dev is not that move alone (above): nothing was committed or pushed; the move written was put back" (caw-work.sh:1685-1689) | difere: textos e desfazer | test_merged_from_to_do_and_refusals (test-aiwp-cmds.sh) | none |
| I-496 | Falha de write-tree, commit-tree, git add ou git commit | — (dentro de index_commit) | "git add failed in <where>; nothing was changed"; "the tree could not be written in <where>; ..."; "the commit could not be built in <where>; ..."; commit falho: die 1 "the commit of request:<name> into dev failed (above): the move is written and staged in <where>, not committed" (caw-work.sh:1672-1691) | só M | none | none |
| I-497 | Saída de sucesso | "committed in custom/: <short> <title>" (aiwp-cmds.sh:888), push, "request: custom/requests/dev/<name>.md (dev; <repo> at <sha12>)" (aiwp-cmds.sh:2210) | "committed: <short> chore(requests): merged <name> into developer" e "request: maintainers/requests/dev/<name>.md (dev; claude-cli-agents-workspace at <sha12>)" (caw-work.sh:1692-1693) | difere: prefixo e caminho | test_merged_moves_the_request_to_dev_with_the_judged_sha (test-aiwp-cmds.sh) | test_merged_moves_the_request_to_dev_in_the_branch (test-caw-work.sh); test_merged_at_the_root (test-caw-work.sh) |
| I-498 | Push e repositório do commit | repositório custom/, após a fase 2 do gate; push_custom ("pushed: custom/ <branch>") (aiwp-cmds.sh:2192) | work branch do clone, antes da fase 1, empurrada pelos hooks do clone; na raiz o commit fica sem push (caw-work.sh:1562-1566) | difere: commit em custom/ após a fase 2 vs work branch antes da fase 1 | test_merged_moves_the_request_to_dev_with_the_judged_sha (test-aiwp-cmds.sh) | test_merged_moves_the_request_to_dev_in_the_branch (test-caw-work.sh); test_merged_at_the_root (test-caw-work.sh) |
| I-499 | Rodado de novo após push falho | "already" + "  with a commit an earlier run left unpushed: <h> chore(requests): merged <name> into <base>" (index_push) | — | só P | test_a_request_commit_left_unpushed_is_pushed_by_the_rerun (test-aiwp-cmds.sh) | none |

### 1.17 index

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-500 | Passagem simples ao index.py | `exec python3 -I -B scripts/index.py --root custom <args>` (aiwp-cmds.sh:2749) | `exec python3 -I -B workspace/scripts/index.py --root maintainers --group-alias all=prod --self-repo claude-cli-agents-workspace <args>` (caw-work.sh:2965-2966) | difere: M acrescenta `--group-alias all=prod` e `--self-repo` | test_index_is_the_script_on_custom (test-aiwp-cmds.sh) | test_index_is_the_product_script_on_maintainers (test-caw-work.sh) |
| I-501 | Códigos de saída e `--root` repetido | os do index.py; `index --root /tmp list` dá exit 2 "--root given twice" | os do index.py (mesmo comportamento) | igual | test_index_is_the_script_on_custom (test-aiwp-cmds.sh) | none |
| I-502 | `index status`: flags fixas | `--root custom --run-command /request --plan-command /new-request --works-source 'aiwp-cmds.sh status' status --works <works_json>` (aiwp-cmds.sh:2707-2716) | `--root maintainers --group-alias all=prod --self-repo claude-cli-agents-workspace --run-command /caw-request --plan-command /caw-new-request --works-source 'caw-work.sh status' --close-command 'bash tests/caw-work.sh close' status --works <works_json>` (caw-work.sh:2939-2948) | difere: nomes de comando; M acrescenta `--close-command`, `--group-alias`, `--self-repo` | test_index_status_passes_the_names_and_the_works (test-aiwp-cmds.sh) | test_index_status_passes_the_names_and_the_works (test-caw-work.sh) |
| I-503 | `index status`: `--language` | sem `--language` na chamada (" --language " ou "--language="): settings_language; vazio omite a flag (aiwp-cmds.sh:2709-2713) | idem (caw-work.sh:2941-2945) | igual | test_index_status_passes_the_names_and_the_works (test-aiwp-cmds.sh) | test_index_status_passes_the_names_and_the_works (test-caw-work.sh) |
| I-504 | settings_language | lê "language" de `.claude/settings.local.json` da raiz; string não vazia; erro silencioso (aiwp-cmds.sh:2239-2253) | idem (caw-work.sh:821-835) | igual | test_index_status_passes_the_names_and_the_works (test-aiwp-cmds.sh) | test_index_status_passes_the_names_and_the_works (test-caw-work.sh) |
| I-505 | works_json | por work com `.request` válido: {work, request, clones}, clones com `.git` diretório (`-d`); enriquecido por `scripts/session-rename.py works`, falha: JSON puro (aiwp-cmds.sh:2217-2235) | idem com `.git` arquivo ou diretório (`-e`) e `tests/caw-session-name.py works` (caw-work.sh:799-817) | difere: script de sessão; `-d` vs `-e` | test_index_status_passes_the_names_and_the_works (test-aiwp-cmds.sh) | test_index_status_passes_the_names_and_the_works (test-caw-work.sh) |
| I-506 | `status --works` repetido, `status --doing --done` | recusas do index.py ("one view at a time", exit 2) | recusas do index.py ("--works given twice", exit 2) | igual | test_index_status_passes_the_names_and_the_works (test-aiwp-cmds.sh) | test_index_status_passes_the_names_and_the_works (test-caw-work.sh) |
| I-507 | `index set ... --step` | qualquer argumento `--step`/`--step=*`: cmd_step_record, commit imediato em custom/ e push (aiwp-cmds.sh:2719-2726) | passa direto ao index.py: grava em maintainers/ da raiz, sem commit (caw-work.sh:2965) | difere: P commita e empurra em custom/; M só grava em disco (os registros de step de M vêm de step start/done, na work branch) | test_a_step_record_is_committed_at_once (test-aiwp-cmds.sh); test_gate_of_custom_passes_while_another_request_records_a_step (test-aiwp-gate.sh) | none |
| I-508 | cmd_step_record: parsing | name = primeiro posicional (sem `request:`), step de `--step <v>` ou `--step=v`; regex falho: die 2 "usage: index set <name> --step <id> <field>=<value>... (status=, effort=, base=, sha=)" (aiwp-cmds.sh:1036-1050) | — | só P | test_a_step_record_is_committed_at_once (test-aiwp-cmds.sh) | none |
| I-509 | cmd_step_record: custom/ sem commit | `exec index.py` (registro só em disco) (aiwp-cmds.sh:1051-1053) | — | só P | none | none |
| I-510 | cmd_step_record: commit | require_custom_index; mensagem "chore(requests): step <id> of <name>" + "- <campo>=<valor>" por argumento com `=`; head_record com shape "request:<n> --step <id>" (aiwp-cmds.sh:1054-1059) | — (M faz o mesmo título na work branch, I-551) | só P | test_a_step_record_is_committed_at_once (test-aiwp-cmds.sh) | none |
| I-511 | head_record | index_head_set em custom/ com trailer; imprime a saída sem a linha `commit:`; rc 3: return 0; rc 2: exit 2; outro: die 1 "<what> was not committed (above): nothing changed in custom/"; sucesso: "committed in custom/: <short> <title>" e push_custom (aiwp-cmds.sh:1066-1086) | — (equivalente só em step_record, I-551) | só P | test_a_step_record_is_committed_at_once (test-aiwp-cmds.sh) | none |
| I-512 | `index set ... steps=` | argumento `steps=*`: cmd_steps_record, commit imediato em custom/ e push (aiwp-cmds.sh:2727-2733) | passa direto ao index.py: grava em maintainers/ da raiz, sem commit (caw-work.sh:2965) | difere: P commita e empurra em custom/; M passa direto ao index.py, sem commit | test_a_steps_change_is_committed_at_once (test-aiwp-cmds.sh) | none |
| I-513 | cmd_steps_record: request fora de doing | status lido por `show --json`; não doing (ou custom/ sem HEAD): `exec index.py` (aiwp-cmds.sh:1153-1159) | — | só P | none | none |
| I-514 | cmd_steps_record: checagens | index.json sujo: die 1 "custom/requests/index.json has changes not committed (another session's?): commit them by path first; nothing committed in custom/"; arquivo mudado: scan de segredos, "custom/<rel> holds a secret (the scan above): take it out, then run it again; ..." ou "the secret scan of custom/<rel> did not run (<por quê>): start Docker and run it again; ..." (aiwp-cmds.sh:1160-1169) | — | só P | test_a_steps_change_is_committed_at_once (test-aiwp-cmds.sh) | none |
| I-515 | cmd_steps_record: commit | roda `index <args>` (saída impressa; rc ≠ 0 sai com ele); commit_index "chore(requests): steps of <name>" shape "request:<n> --steps", caminhos index.json e doing/<n>.md; rc 3: return 0; recusa: checkout de index.json se ainda é o escrito, die 1 "the steps change of request:<name> was refused (above): requests/index.json is as it was, custom/<rel> keeps its edit; nothing committed in custom/" (aiwp-cmds.sh:1170-1184) | — | só P | test_a_steps_change_is_committed_at_once (test-aiwp-cmds.sh) | none |
| I-516 | `index move ... --repair` (despacho; o efeito está em repair) | algum argumento igual a `--repair`: cmd_repair (aiwp-cmds.sh:2735-2742) | idem (caw-work.sh:2951-2957) | igual | test_a_repair_is_committed_at_once (test-aiwp-cmds.sh) | test_repair_is_a_transition_commit (test-caw-work.sh) |
| I-517 | `index steps-reset` | cmd_steps_reset: nome por index_request_name; sem nome ou custom/ sem HEAD: `exec index.py`; senão head_record "chore(requests): steps of <name> reset" shape "request:<n> --reset" (aiwp-cmds.sh:2744-2746, 1114-1121) | passa direto ao index.py (sem commit) (caw-work.sh:2965) | difere: P commita e empurra em custom/; M só grava em disco | none | none |
| I-518 | index_request_name | primeiro argumento que não é opção nem campo=valor, pulando o valor de `--at`, `--reason`, `--step`; tira `request:` e `.md`; regex (aiwp-cmds.sh:1090-1109) | — (cmd_repair normaliza por conta própria) | só P | test_a_repair_is_committed_at_once (test-aiwp-cmds.sh); test_a_steps_change_is_committed_at_once (test-aiwp-cmds.sh) | none |
| I-519 | `index repairs` | passa direto ao index.py; as linhas dizem "repair: bash scripts/aiwp-cmds.sh index move <n> doing --repair --reason \"<why>\"" (aiwp-cmds.sh:2749) | `exec` com `--index-command "bash tests/caw-work.sh index"` (caw-work.sh:2959-2962) | difere: M injeta `--index-command` | test_a_repair_is_committed_at_once (test-aiwp-cmds.sh) | test_repair_is_a_transition_commit (test-caw-work.sh) |
| I-520 | `index eligible` (passagem simples) | saída e exit do index.py | idem, byte a byte ("ask: request:a: required b is doing", exit 3) | igual | none | test_start_anyway_by_the_owners_decision (test-caw-work.sh) |
| I-521 | Helper interno do índice | index_cmd: `index.py --root custom` (aiwp-cmds.sh:2256) | ix <data> <cmd>: `index.py --root <data> --self-repo claude-cli-agents-workspace` (caw-work.sh:838-842) | difere: M recebe a raiz de dados e acrescenta `--self-repo` | none | none |

### 1.18 step start / done / range

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-522 | Subcomando inválido | die 2 "usage: step start <work> [--request <name>] \| step done <work> [--request <name>] [--at <repo>=<sha>,...] \| step range <work>/<clone> [--request <name>] [--json]" (aiwp-cmds.sh:1217-1226) | die 2 "usage: step start <work> [--request <name>] \| step done <work> [--request <name>] [--at <sha>] \| step range <work> [--request <name>] [--json]" (caw-work.sh:1443-1453) | difere: texto | test_the_step_commands_refuse_what_is_not_a_step (test-aiwp-cmds.sh) | test_step_usage_and_one_step (test-caw-work.sh) |
| I-523 | `step --help` | — | imprime o usage (caw-work.sh:1450) | só M | none | none |
| I-524 | Parsing de start | `--request` vazio: die 2 "--request needs a name"; `-*`: usage de start; segundo posicional: usage (aiwp-cmds.sh:1292-1299) | idem (caw-work.sh:1460-1467) | igual | none | test_step_usage_and_one_step (test-caw-work.sh) |
| I-525 | start/done sem `<work>` | work vazio falha work_re: die 1 "not found: .work/clones/" (aiwp-cmds.sh:1300, 1356) | die 2 com o usage (caw-work.sh:1468, 1513) | difere: exit 1 vs 2 | none | test_step_usage_and_one_step (test-caw-work.sh) |
| I-526 | Alvo de start/done | `<work>` (work_re e pasta existente, senão die 1 "not found: .work/clones/<work>"); todos os clones da work (subpastas com `.git`), nenhum: die 1 "no clone in .work/clones/<work>" (aiwp-cmds.sh:1300, 1311-1312, 1248-1254) | step_target: clone_path(`<work>[/<clone>]`), um clone, padrão `claude-cli-agents-workspace` (caw-work.sh:1371-1374) | difere: P vários clones, M um | test_the_step_commands_refuse_what_is_not_a_step (test-aiwp-cmds.sh) | none |
| I-527 | Clone de promoção ou fix | — | `caw.flow`: die 1 "refused: .work/clones/<w> is a promotion clone: it runs no step; nothing was changed"; fix-qa, fix-main ou down: die 1 "refused: .work/clones/<w> is a fix of qa or main or its way down: it runs no step; nothing was changed" (caw-work.sh:1375-1381) | só M | none | none |
| I-528 | Request da step | step_request: `--request` sem `request:` e `.md`, regex senão die 2 "--request names one request of the index of custom/: <spec>"; senão a do `.request`; nenhuma: die 2 ".work/clones/<work> records no request: give --request <name>" (aiwp-cmds.sh:1229-1240) | request_name (exit 2 "<name> is one request of the index of maintainers/ ..."); `request:` retirado antes; work sem request: mesma mensagem de P (caw-work.sh:1382-1388) | difere: texto da recusa de nome | none | none |
| I-529 | Índice onde as steps vivem | `scripts/index.py` da raiz sobre custom/ (require_custom_index; step_state) (aiwp-cmds.sh:1244-1246, 1302, 1358) | `workspace/scripts/index.py` do clone sobre `<clone>/maintainers`; ausente: die 1 ".work/clones/<w> has no index of maintainers/requests/ or no workspace/scripts/index.py; nothing was changed"; index_lib (caw-work.sh:1389-1393) | difere: custom/ vs work branch | test_a_step_starts_from_the_current_developer_and_ends_on_its_reviewed_commit (test-aiwp-cmds.sh) | test_steps_of_a_request_in_the_maintenance (test-caw-work.sh) |
| I-530 | Leitura do estado da step | index_step_state; falha: die 1 "request:<n>: the index could not be read" (aiwp-cmds.sh:1303, 1359) | index_step_state; falha: die 1 "request:<n>: the index of the work branch could not be read" (caw-work.sh:1470, 1521) | difere: texto | none | none |
| I-531 | start de request com uma step ou nenhuma | die 1 "request:<n> has one step or none: it runs as one wave, with no step start (rules/git.md \"Waves\")" (aiwp-cmds.sh:1304-1305) | die 1 "request:<n> has one step or none: it runs as one stage, with no step start (.claude/rules/process.md step 4)" (caw-work.sh:1472-1473) | difere: texto | test_the_step_commands_refuse_what_is_not_a_step (test-aiwp-cmds.sh) | test_step_usage_and_one_step (test-caw-work.sh) |
| I-532 | Toda step feita (start e done) | die 1 "every step of request:<n> is done: /merge takes it" (aiwp-cmds.sh:1306, 1362) | die 1 "every step of request:<n> is done: /caw-merge takes it" (caw-work.sh:1474, 1525) | difere: comando | none | test_steps_of_a_request_in_the_maintenance (test-caw-work.sh) |
| I-533 | start já iniciado | "already: request:<n> <step> started (its base is recorded)", exit 0 (aiwp-cmds.sh:1307-1310) | idem (caw-work.sh:1475-1478) | igual | test_a_step_starts_from_the_current_developer_and_ends_on_its_reviewed_commit (test-aiwp-cmds.sh) | test_steps_of_a_request_in_the_maintenance (test-caw-work.sh) |
| I-534 | Clone limpo (antes e depois do merge; e no done) | step_clean_clone: `aiwp.branch` (senão "not a clone made by open: <clone>"); "<clone> is not on <b>: git switch <b>, then step start again"; "<clone> has changes not committed (a merge to finish, a change to commit): commit them in the clone, then ... again"; commits fora do remoto: push_branch, senão "<clone> has commits not on the remote: bash scripts/aiwp-cmds.sh push <work>/<clone>, then ... again" (aiwp-cmds.sh:1269-1278) | step_clean: `caw.branch`; "the clone of <w> is not on <b>: git switch <b>, then step <what> again"; "the clone of <w> has changes not committed (...): commit them in the clone, then step <what> again"; "the clone of <w> has commits not on the remote: bash tests/caw-work.sh push <w>, then step <what> again" (caw-work.sh:1398-1407) | difere: textos e chave de config | test_a_step_start_stops_at_a_conflict_and_its_resolution_is_reviewed (test-aiwp-cmds.sh); test_the_step_commands_refuse_what_is_not_a_step (test-aiwp-cmds.sh) | test_step_start_with_a_conflict (test-caw-work.sh) |
| I-535 | Base do clone | `aiwp.base` obrigatório: die 1 "<clone> records no base: open it again" (aiwp-cmds.sh:1317) | clone_base: `caw.base`, padrão developer (caw-work.sh:592-594, 1480) | difere: aiwp.base obrigatório vs caw.base com padrão developer | none | none |
| I-536 | Fetch da base | `git fetch -q origin +refs/heads/<base>:refs/remotes/origin/<base>`, timeout 120; falha: die 1 "could not fetch <base> from the remote of <clone>: nothing was recorded" (aiwp-cmds.sh:1318-1319) | idem; "could not fetch <base> from the remote of the clone: nothing was recorded" (caw-work.sh:1482-1483) | difere: texto | none | none |
| I-537 | Base sem nada novo | "up to date: <clone>: <base> has nothing new", sem merge (aiwp-cmds.sh:1320-1321) | "up to date: <base> has nothing new" (caw-work.sh:1484-1485) | difere: P nomeia o clone | test_a_step_starts_from_the_current_developer_and_ends_on_its_reviewed_commit (test-aiwp-cmds.sh) | test_steps_of_a_request_in_the_maintenance (test-caw-work.sh) |
| I-538 | Merge da base | `git merge --no-ff -q -m "Merge origin/<base> into <branch>"`; "merged: <clone>: origin/<base> into <branch> (<short>)" (aiwp-cmds.sh:1322-1323) | idem; "merged: origin/<base> into <branch> (<short>)" (caw-work.sh:1486-1487) | difere: P nomeia o clone | test_a_step_starts_from_the_current_developer_and_ends_on_its_reviewed_commit (test-aiwp-cmds.sh) | test_steps_of_a_request_in_the_maintenance (test-caw-work.sh) |
| I-539 | Conflito no merge | conta conflitos em todos os clones: "conflict: <clone>: <arquivos>"; ao fim "resolve each conflict in its clone and commit it (git commit --no-edit; its hook pushes it), then run step start again: <step> is recorded then, and its review covers the resolution", exit 3 (aiwp-cmds.sh:1324-1334) | "conflict: <arquivos>" e "resolve each conflict in the clone and commit it (...), then run step start again: ...", exit 3 imediato (caw-work.sh:1488-1491) | difere: texto e multi-clone | test_a_step_start_stops_at_a_conflict_and_its_resolution_is_reviewed (test-aiwp-cmds.sh) | test_step_start_with_a_conflict (test-caw-work.sh) |
| I-540 | Merge falho sem conflito | die 1 "the merge of origin/<base> into <clone> failed: <última linha>" (aiwp-cmds.sh:1328) | die 1 "the merge of origin/<base> into <branch> failed: <última linha>" (caw-work.sh:1493) | difere: clone vs branch | none | none |
| I-541 | Registro do start | pares `<repo>=<HEAD>` por clone (clone_repo, de `aiwp.source`); cmd_step_record set <n> --step <id> status=doing base=<JSON compacto de repo_shas_json> (aiwp-cmds.sh:1335-1339, 1258-1265, 1281-1284) | step_record <id> status=doing base=[{"name": "claude-cli-agents-workspace", "sha": "<HEAD>"}] (caw-work.sh:1495-1496) | difere: nome do repo, formato e onde grava | test_a_step_starts_from_the_current_developer_and_ends_on_its_reviewed_commit (test-aiwp-cmds.sh) | test_steps_of_a_request_in_the_maintenance (test-caw-work.sh) |
| I-542 | done: `--at` sem valor | die 2 "--at needs <repo>=<sha>,..." (aiwp-cmds.sh:1350) | die 2 "--at needs a sha" (caw-work.sh:1507) | difere: texto | none | none |
| I-543 | done: forma do `--at` | lista separada por vírgula; cada par `?*=?*` senão die 2 "--at needs <repo>=<sha>,...: <par>"; repo de um clone da work senão die 2 "--at: no clone of .work/clones/<w> is <repo>" (aiwp-cmds.sh:1365-1373) | `<sha>` ou `<repo>=<sha>` com repo = claude-cli-agents-workspace, senão die 2 "--at: no clone of the work is <repo>" (caw-work.sh:1514-1519) | difere: M aceita sha puro; P aceita lista | test_the_step_commands_refuse_what_is_not_a_step (test-aiwp-cmds.sh) | test_step_usage_and_one_step (test-caw-work.sh) |
| I-544 | done de request com uma step ou nenhuma | die 1 "request:<n> has one step or none: its end is bash scripts/aiwp-cmds.sh index set <n> --step <id> status=done" (aiwp-cmds.sh:1360-1361) | die 1 "... its end is index set <n> --step <id> status=done, in the work branch" (caw-work.sh:1523-1524) | difere: texto | test_the_step_commands_refuse_what_is_not_a_step (test-aiwp-cmds.sh) | test_step_usage_and_one_step (test-caw-work.sh) |
| I-545 | done sem start | die 1 "request:<n> <step> is <status> with no base: bash scripts/aiwp-cmds.sh step start <work> first" (aiwp-cmds.sh:1363-1364) | die 1 "... bash tests/caw-work.sh step start <w> first" (caw-work.sh:1526-1527) | difere: comando | test_the_step_commands_refuse_what_is_not_a_step (test-aiwp-cmds.sh) | none |
| I-546 | done: sha aprovado | por clone, HEAD ou o do `--at`; sem commit: die 1 "--at: <repo> has no commit <named>"; não ancestral de HEAD: die 1 "--at: <repo> <named> is not in the work branch" (aiwp-cmds.sh:1374-1382) | `${at:-HEAD}`; die 1 "--at: the work branch has no commit <at>"; die 1 "--at: <at> is not in the work branch" (caw-work.sh:1529-1530) | difere: texto | test_the_step_commands_refuse_what_is_not_a_step (test-aiwp-cmds.sh) | none |
| I-547 | Registro do done | cmd_step_record set <n> --step <id> status=done sha=<JSON> (aiwp-cmds.sh:1383) | step_record <id> status=done sha=[{...}] (caw-work.sh:1531) | difere: onde grava | test_a_step_starts_from_the_current_developer_and_ends_on_its_reviewed_commit (test-aiwp-cmds.sh) | test_steps_of_a_request_in_the_maintenance (test-caw-work.sh) |
| I-548 | Seção "## Stopped" exigida | recusa do index.py set, envelope "... was not committed (above): nothing changed in custom/" | recusa do index.py set, envelope "... was not committed (above): nothing changed in the work branch" | difere: texto do envelope | test_a_step_starts_from_the_current_developer_and_ends_on_its_reviewed_commit (test-aiwp-cmds.sh) | test_steps_of_a_request_in_the_maintenance (test-caw-work.sh) |
| I-549 | Onde o registro de step é commitado | custom/, por head_record (index_head_set) e push_custom ("pushed: custom/ <branch>") | work branch do clone, por step_record (index_head_set) e push_branch | difere: custom/ vs work branch do clone | test_a_step_record_is_committed_at_once (test-aiwp-cmds.sh) | test_steps_of_a_request_in_the_maintenance (test-caw-work.sh) |
| I-550 | Mensagem do registro de step | "chore(requests): step <id> of <name>" + "- campo=valor" + trailer (aiwp-cmds.sh:1055-1058, 1069) | idem (caw-work.sh:1416-1420) | igual | test_a_step_record_is_committed_at_once (test-aiwp-cmds.sh) | test_steps_of_a_request_in_the_maintenance (test-caw-work.sh) |
| I-551 | step_record (M) | ver head_record (I-511) | index_head_set no clone, shape "request:<n> --step <id>", args `set request:<n> --step <id> <campos>`; rc 3: 0; rc 2: exit 2; outro: die 1 "the step record of request:<n> was not committed (above): nothing changed in the work branch"; "committed: <short> <title>"; push_branch, falha: "attention: the step record is committed in the clone, not pushed (above): bash tests/caw-work.sh push <w>" (caw-work.sh:1413-1438) | difere: repositório, prefixo da saída, push | test_a_step_record_is_committed_at_once (test-aiwp-cmds.sh) | test_steps_of_a_request_in_the_maintenance (test-caw-work.sh) |
| I-552 | Parsing de range | `--request`, `--json`; `-*` ou segundo posicional: die 2 com usage de range; alvo deve ser `<work>/<clone>` (is_clone_arg) senão usage, exit 2 (aiwp-cmds.sh:1390-1399, 2393-2397) | `--request`, `--json`; sem `<work>`: usage, exit 2; aceita `<work>` ou `<work>/<clone>` (caw-work.sh:1538-1549) | difere: alvo | test_the_step_commands_refuse_what_is_not_a_step (test-aiwp-cmds.sh) | none |
| I-553 | range: base | `aiwp.base` obrigatório, "<clone> records no base: open it again" (aiwp-cmds.sh:1404) | clone_base, padrão developer (caw-work.sh:1551) | difere: aiwp.base obrigatório vs caw.base com padrão developer | none | none |
| I-554 | range: step-range.py ausente | — | die 1 "workspace/scripts/step-range.py not found" (caw-work.sh:1550) | só M | none | none |
| I-555 | range: fetch | falha: die 1 "could not fetch <base> from the remote of <clone>" (aiwp-cmds.sh:1406-1407) | die 1 "could not fetch <base> from the remote of the clone" (caw-work.sh:1552-1553) | difere: texto | none | none |
| I-556 | range: chamada | `index show request:<n> --json \| scripts/step-range.py --clone <c> --base origin/<base> --request-json - --repo <repo> [--json]` (aiwp-cmds.sh:1408-1409) | caminho da request por show (falha: die 1 "request:<n>: the index of the work branch could not be read"), depois `show \| workspace/scripts/step-range.py` da raiz `--clone <c> --base origin/<base> --request-json - --repo claude-cli-agents-workspace --exclude maintainers/requests/index.json --exclude <caminho> [--json]` (caw-work.sh:1554-1559) | difere: M exclui os registros de step; repo fixo | test_a_step_starts_from_the_current_developer_and_ends_on_its_reviewed_commit (test-aiwp-cmds.sh); test_a_step_start_stops_at_a_conflict_and_its_resolution_is_reviewed (test-aiwp-cmds.sh) | test_steps_of_a_request_in_the_maintenance (test-caw-work.sh); test_step_start_with_a_conflict (test-caw-work.sh) |
| I-557 | Biblioteca exigida | require_custom_index: custom/ repo git ("custom/ is not a git repo: the request cannot move (bash scripts/setup-claude.sh clones it); nothing was changed"), `scripts/index.py`, `scripts/lib/index-driver.sh` (aiwp-cmds.sh:810-817) | index_lib: "workspace/scripts/lib/index-driver.sh not found" (caw-work.sh:666-671) | difere: exige custom/ git, index.py e index-driver.sh vs só index-driver.sh | none | none |
| I-1408 | done: `--at <repo>=` com sha vazio | die 2 "--at needs <repo>=<sha>,...: <par>" (o par não casa `?*=?*`) (aiwp-cmds.sh:1369) | aceito: tira `<repo>=` e o sha vazio vira HEAD (`${at:-HEAD}`) (caw-work.sh:1514-1518, 1529) | difere: P recusa, M grava HEAD | none | none |

### 1.19 drop

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-558 | Sintaxe | `drop <name> [--reason <text>] [--by <name>]` (aiwp-cmds.sh:2293-2302; usage 294) | `drop <name>` (caw-work.sh:1305-1317; usage 225) | difere: P aceita --reason e --by | test_drop_moves_then_records_in_a_second_commit (test-aiwp-cmds.sh) | test_drop_is_a_transition_commit (test-caw-work.sh) |
| I-559 | `--help` | — | usage, exit 0 (caw-work.sh:1307) | só M | none | none |
| I-560 | `--reason` e `--by` | aceitos; sem valor: die 2 "--reason needs a text" / "--by needs a name" (aiwp-cmds.sh:2295-2296) | presentes: die 2 "the reason and the substitute of a drop go in a work branch after it (index.py set <name> reason=<text> by=<name>), never in its transition commit: drop <name> alone" (caw-work.sh:1308-1309) | difere: P grava, M recusa | test_drop_moves_then_records_in_a_second_commit (test-aiwp-cmds.sh) | test_drop_is_a_transition_commit (test-caw-work.sh) |
| I-561 | Opção desconhecida, extra ou nenhum nome | die 2 "usage: drop <name> [--reason <text>] [--by <name>]" (aiwp-cmds.sh:2297-2302) | die 2 "usage: drop <name>"; `--start-anyway` também exit 2 (caw-work.sh:1308-1312) | difere: texto | test_drop_refuses_and_changes_nothing (test-aiwp-cmds.sh) | test_start_anyway_by_the_owners_decision (test-caw-work.sh) |
| I-562 | Normalização do nome | passado como veio ao `index show` (aceita kind:name) (aiwp-cmds.sh:2304) | `request:`/`plan:` mantidos, senão tira `.md`; regex da parte após `:` senão die 2 "<name> is a request or plan of the index of maintainers/ (<name>, request:<name> or plan:<name>): <arg>" (caw-work.sh:1313-1315) | difere: nome repassado cru vs normalizado e validado (exit 2) | test_drop_moves_then_records_in_a_second_commit (test-aiwp-cmds.sh) | test_drop_is_a_transition_commit (test-caw-work.sh) |
| I-563 | Índices sujos antes de tudo | require_clean_custom requests/, plans/, archive/index.json (aiwp-cmds.sh:2303) | root_problems (raiz inteira limpa, I-1368) | difere: escopo | test_drop_refuses_and_changes_nothing (test-aiwp-cmds.sh) | none |
| I-564 | Nome desconhecido | show rc ≠ 0 e ≠ 1: die 2 com o erro do index.py; JSON ilegível: die 1 "the index could not be read: bash scripts/aiwp-cmds.sh index check" (aiwp-cmds.sh:2304-2308) | drop_problems: "<spec> cannot be dropped: <erro> (the index of origin/developer)", exit 1 (caw-work.sh:969-971) | difere: exit 2 vs 1 | test_drop_refuses_and_changes_nothing (test-aiwp-cmds.sh) | test_drop_is_a_transition_commit (test-caw-work.sh) |
| I-565 | Work aberta registra a request | works_recording: die 1 "refused: request:<n> is in progress in .work/clones/<w> (its clone is open): a drop never deletes the work of another session; close it first (bash scripts/aiwp-cmds.sh close <w> --discard), then drop; nothing was changed" (aiwp-cmds.sh:2309-2313) | — (só o status doing de origin/developer) | só P | test_drop_refuses_and_changes_nothing (test-aiwp-cmds.sh) | none |
| I-566 | Request em doing | die 1 "refused: request:<n> is in doing: only a request in to-do drops (/request <n> resumes it or starts it over); nothing was changed" (aiwp-cmds.sh:2315-2316) | "request:<n> is in doing: only a request in to-do drops; a drop never deletes the work of a session: close its work first (bash tests/caw-work.sh close <work> --discard), then drop" (caw-work.sh:975) | difere: texto | test_drop_refuses_and_changes_nothing (test-aiwp-cmds.sh) | test_drop_is_a_transition_commit (test-caw-work.sh) |
| I-567 | Request em dev, qa ou main | "refused: request:<n> is in <s>: its code already entered <s>; nothing was changed" (aiwp-cmds.sh:2317-2318) | "request:<n> is in <s>: its code already entered <s>" na lista da recusa (caw-work.sh:976) | difere: envelope | test_drop_refuses_and_changes_nothing (test-aiwp-cmds.sh) | none |
| I-568 | Plan promoted | "refused: plan:<n> is promoted (its request carries it): it goes to the archive by /archive; nothing was changed" (aiwp-cmds.sh:2319-2320) | "plan:<n> is promoted (its request carries it): it goes to the archive by /caw-archive" (caw-work.sh:977) | difere: comando | test_drop_refuses_and_changes_nothing (test-aiwp-cmds.sh) | none |
| I-569 | Item já no arquivo | status dropped aceito: index.py drop diz "already: ... dropped", nada a commitar, push_custom dos deixados (aiwp-cmds.sh:2327-2333, 2351) | recusa "<kind>:<n> is <status>, in the archive already" (caw-work.sh:978) | difere: P idempotente, M recusa | test_a_drop_or_archive_left_unpushed_is_pushed_by_the_rerun (test-aiwp-cmds.sh) | none |
| I-570 | Arquivo do item sujo | require_clean_custom <source> (se não dropped) (aiwp-cmds.sh:2327) | root_problems | difere: require_clean_custom do arquivo vs root_problems da raiz | none | none |
| I-571 | Move | `index drop <kind>:<n>` (saída "dropped: ..."); recusa sai com o rc (aiwp-cmds.sh:2328) | drop_move: item_entry na raiz e `ix drop <kind>:<n>` (caw-work.sh:1032-1040) | igual | test_drop_moves_then_records_in_a_second_commit (test-aiwp-cmds.sh) | test_drop_is_a_transition_commit (test-caw-work.sh) |
| I-572 | Commit do drop | git add -A de `<scope>/index.json`, archive/index.json, fonte, alvo; commit_custom_only "chore(<requests\|plans>): drop <n>" corpo "- custom/<fonte> -> custom/<alvo>"; falhas: "git add failed in custom/: the drop is written, not committed; commit <paths> by path in custom/", "the commit of the drop failed: ..." (aiwp-cmds.sh:2322-2333) | transition_commit "chore(requests): drop <n>" (também para plan), corpo "- <kind>:<n> -> maintainers/archive/dropped/<n>.md; its reason and substitute, if any, go in a work branch" (caw-work.sh:1316, 1039) | difere: escopo `plans` e corpo | test_drop_moves_then_records_in_a_second_commit (test-aiwp-cmds.sh) | test_drop_is_a_transition_commit (test-caw-work.sh) |
| I-573 | Segundo commit: reason, by e referências | `index set <k>:<n> reason=<json> by=<n>` (move after/notWith ao substituto); falha: die 1 "the reason or the substitute of <k>:<n> was not recorded (above): the drop is committed; run bash scripts/aiwp-cmds.sh index set ..., then commit by path in custom/"; falha do git add: die 1 "git add failed in custom/: commit <paths> by path in custom/" (aiwp-cmds.sh:2342); commit "chore(<scope>): record the drop of <n>" corpo "- reason: <r>", "- by: <n>, the references to it moved there", "- the README of the archive"; falha "the second commit of the drop failed: ..." (aiwp-cmds.sh:2334-2350) | — | só P | test_drop_moves_then_records_in_a_second_commit (test-aiwp-cmds.sh) | none |
| I-574 | README do arquivo | archive_readme escreve custom/archive/README.md se falta (texto fixo "# Archive ...") e o põe no segundo commit (aiwp-cmds.sh:2270-2284, 2338-2346) | — | só P | test_drop_moves_then_records_in_a_second_commit (test-aiwp-cmds.sh) | none |
| I-575 | Push | push_custom uma vez (aiwp-cmds.sh:2351) | push de developer na transição (I-1380) | difere: push de custom/ vs push de developer | test_drop_moves_then_records_in_a_second_commit (test-aiwp-cmds.sh) | test_drop_is_a_transition_commit (test-caw-work.sh) |
| I-576 | Fonte do índice das checagens | índice local de custom/ | índice extraído de origin/developer (transition_commit) | difere: índice local de custom/ vs índice de origin/developer | none | test_drop_is_a_transition_commit (test-caw-work.sh) |
| I-1409 | Forma (shape) conferida no commit de drop e de archive | nenhuma ao commitar: commit_custom_only por caminho (aiwp-cmds.sh:2331, 2348, 2387); a forma só é conferida por index_transition_check quando um rerun empurra um commit deixado ("<kind>:<n> --to dropped", "--to dropped --set reason,by[ --readme]", "<itens> --to archived[ --readme]") (index-driver.sh:507-522) | antes do push, por transition_problems: `index.py shape <commit> <kind>:<n> --to dropped` e `<itens> --to archived`, recusa com rollback (caw-work.sh:1038, 1062, 1159-1164, 1243-1250) | difere: P não confere a forma do próprio commit de drop ou archive; M confere antes do push | test_a_drop_or_archive_left_unpushed_is_pushed_by_the_rerun (test-aiwp-cmds.sh) | test_drop_is_a_transition_commit (test-caw-work.sh); test_archive_is_a_transition_commit (test-caw-work.sh) |
| I-1410 | custom/ que não é repo git em drop e archive | require_clean_custom, primeira checagem: die 1 "custom/ is not a git repo (bash scripts/setup-claude.sh clones it); nothing was changed" (aiwp-cmds.sh:2262-2263, 2303, 2359) | — (a raiz é sempre o repositório) | só P | none | none |
| I-1411 | drop de item arquivado que não é dropped (archived) | não há caso próprio: segue até `index drop`, cuja recusa "<kind>:<n> is <status> in the archive" sai com o rc do index.py (1) (aiwp-cmds.sh:2314-2328) | drop_problems: "<kind>:<n> is <status>, in the archive already" (caw-work.sh:978) | difere: texto e quem recusa | none | none |

### 1.20 archive

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-577 | Parsing | argumentos crus ao `index archive`; erros de uso são do index.py (`--plans --requests` exit 2) (aiwp-cmds.sh:2361) | `--plans`\|`--requests`, `--days <n>` (só dígitos, senão die 2 "--days needs a number of days"), outro: die 2 "usage: archive [--plans\|--requests] [--days <n>]", `--help` (caw-work.sh:1320-1331) | difere: parsing delegado ao index.py vs parsing próprio com mensagens | test_archive_lists_and_commits_once_or_not_at_all (test-aiwp-cmds.sh) | test_archive_is_a_transition_commit (test-caw-work.sh); test_start_anyway_by_the_owners_decision (test-caw-work.sh) |
| I-578 | Checagens prévias | require_clean_custom requests/index.json plans/index.json archive/index.json requests/main plans/promoted archive (aiwp-cmds.sh:2359) | root_problems; archive_problems vazio (caw-work.sh:982-985) | difere: limpeza de caminhos de custom/ vs root_problems | none | none |
| I-579 | Falha do index.py archive | saída em stderr e exit com o rc dele (aiwp-cmds.sh:2362) | saída em stderr; rollback e die 1 "chore(archive): archive was refused by the index script (above): rolled back; nothing was committed or pushed" (caw-work.sh:1044, 1209-1213) | difere: só repassa o rc vs rollback e die 1 | none | none |
| I-580 | Nada a arquivar | "nothing to archive: nothing committed"; push_custom dos deixados (aiwp-cmds.sh:2363-2367) | "nothing to archive: nothing committed"; TRANSITION_NONE, nada empurrado (caw-work.sh:1045-1049, 1214) | difere: P empurra pendentes | test_archive_lists_and_commits_once_or_not_at_all (test-aiwp-cmds.sh); test_a_drop_or_archive_left_unpushed_is_pushed_by_the_rerun (test-aiwp-cmds.sh) | test_archive_is_a_transition_commit (test-caw-work.sh) |
| I-581 | Listagem | imprime a saída do index.py (linhas "archived: <kind>:<n> <path>") (aiwp-cmds.sh:2368) | idem (caw-work.sh:1050) | igual | test_archive_lists_and_commits_once_or_not_at_all (test-aiwp-cmds.sh) | test_archive_is_a_transition_commit (test-caw-work.sh) |
| I-582 | Corpo e contagem | conta requests e plans; corpo "- <kind>:<n> -> custom/<rel>"; caminhos requests/main/<n>.md ou plans/promoted/<n>.md e o destino (aiwp-cmds.sh:2369-2381) | corpo "- <item> -> <rel>" (rel em maintainers/...); sem linhas archived: die "index.py archive named nothing it archived" (caw-work.sh:1051-1064) | difere: prefixo e checagem | test_archive_lists_and_commits_once_or_not_at_all (test-aiwp-cmds.sh) | test_archive_is_a_transition_commit (test-caw-work.sh) |
| I-583 | Título | "chore(archive): archive <r> requests and <p> plans" (aiwp-cmds.sh:2387) | idem (caw-work.sh:1063) | igual | test_archive_lists_and_commits_once_or_not_at_all (test-aiwp-cmds.sh) | test_archive_is_a_transition_commit (test-caw-work.sh) |
| I-584 | README do arquivo | archive_readme + linha "- the README of the archive" (aiwp-cmds.sh:2383-2384) | — | só P | test_archive_lists_and_commits_once_or_not_at_all (test-aiwp-cmds.sh) | none |
| I-585 | Commit e push | git add -A dos caminhos e índices existentes, commit_custom_only por caminho; falhas "git add failed in custom/: the archive is written, not committed; ..." e "the commit of the archive failed: ..."; push_custom (aiwp-cmds.sh:2382-2389) | transition_commit: add -A maintainers, commit, push de developer | difere: commit por caminho em custom/ vs transition_commit em developer | test_archive_lists_and_commits_once_or_not_at_all (test-aiwp-cmds.sh) | test_archive_is_a_transition_commit (test-caw-work.sh) |

### 1.21 custom-main

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-586 | Cópia somente leitura do main de `custom/` | `custom-main [--refresh]` → `exec bash $root/scripts/custom-repos.sh main-copy "$@"` (argumentos repassados sem checagem) `aiwp-cmds.sh:2755`; usage `aiwp-cmds.sh:311-318` (`"path: .work/custom-main"`, `"main: <sha>"`) | — | só P | test_main_copy_is_a_read_only_copy_of_main (test-custom-repos.sh) | none |

### 1.22 Comandos delegados ao gate

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-587 | Usage da família do gate | `"gate, apply, developer, checkpoint, bring, bring-branch"`, "The only ways into projects/ besides promote, bugfix and qa: scripts/aiwp-gate.sh --help" `aiwp-cmds.sh:319-322` | — (a entrada em `developer` é a skill `/caw-merge`, sem comando no script) | só P | test_usage (test-aiwp-cmds.sh) | none |
| I-588 | `gate` | `exec bash $root/scripts/aiwp-gate.sh gate "$@"` `aiwp-cmds.sh:2773` | — | só P | test_gate_takes_a_tool_of_its_own_in (test-custom-repos.sh) | none |
| I-589 | `apply` | `exec bash $root/scripts/aiwp-gate.sh apply "$@"` `aiwp-cmds.sh:2773` | — | só P | none | none |
| I-590 | `developer` | `exec bash $root/scripts/aiwp-gate.sh developer "$@"` `aiwp-cmds.sh:2773` | — | só P | none | none |
| I-591 | `checkpoint` | `exec bash $root/scripts/aiwp-gate.sh checkpoint "$@"` `aiwp-cmds.sh:2773` | — | só P | none | none |
| I-592 | `bring` | `exec bash $root/scripts/aiwp-gate.sh bring "$@"` `aiwp-cmds.sh:2773` | — | só P | none | none |
| I-593 | `bring-branch` | `exec bash $root/scripts/aiwp-gate.sh bring-branch "$@"` `aiwp-cmds.sh:2773` | — | só P | none | none |
| I-1412 | Avisos do guard-bash na família do gate | `checkpoint`, `gate ... --untested` e `developer ... --create` devolvem `warn`, com `systemMessage` "WARNING: aiwp-cmds.sh checkpoint", "WARNING: aiwp-cmds.sh gate --untested" e "WARNING: aiwp-cmds.sh developer --create", sem decisão de permissão `guard-bash.py:1066-1084` | — | só P | test_aiwp_warnings (test-guard-bash.sh) | none |
| I-1413 | `apply --apply` pede confirmação | guard-bash devolve `ask`, "aiwp-cmds.sh apply --apply applies the Terraform plan to the cloud; check the plan shown" `guard-bash.py:1091-1092` | — | só P | test_apply_and_discard_ask (test_guard_bash.py) | none |

### 1.23 Delegação ao aiwp-flow.sh

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-594 | `promote` | `exec bash $root/scripts/aiwp-flow.sh promote "$@"` `aiwp-cmds.sh:2774` | `cmd_promote "$@"` de `tests/lib/flow.sh:581`, carregado em `caw-work.sh:565-567`; dispatch `caw-work.sh:2933` | difere: P delega a outro script por `exec`; M chama função de biblioteca carregada | test_promote_qa_two_projects_and_an_unchanged_sdk (test-git-flow.sh) | test_promote_qa (test-caw-work.sh) |
| I-595 | `bugfix` | `exec bash $root/scripts/aiwp-flow.sh bugfix "$@"` (inclui `bugfix down` e `bugfix migration`) `aiwp-cmds.sh:2774` | `cmd_bugfix "$@"` de `tests/lib/flow.sh:1074`; dispatch `caw-work.sh:2934` | difere: P delega por `exec`; M chama função carregada; way down e migração são comandos próprios em M | test_open_fix_main_records_its_migration (test-aiwp-cmds.sh); test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh) | test_bugfix_qa (test-caw-work.sh) |
| I-596 | `qa` (adoção do fluxo por um repo) | `exec bash $root/scripts/aiwp-flow.sh qa "$@"` `aiwp-cmds.sh:2774` | — | só P | test_adoption_creates_qa_at_main_once (test-git-flow.sh) | none |
| I-597 | way down como comando de topo | — (`bugfix down <work>` via `aiwp-flow.sh`) | `down` → `cmd_down` de `tests/lib/flow.sh:1347`; dispatch `caw-work.sh:2935` | só M | none | test_down_stops_on_a_conflict (test-caw-work.sh) |
| I-598 | migração como comando de topo | — (`bugfix migration <work> ...` via `aiwp-flow.sh`) | `migration` → `cmd_migration` de `tests/lib/flow.sh:1985`; dispatch `caw-work.sh:2937` | só M | none | test_migration_open_and_command (test-caw-work.sh) |
| I-1414 | Aviso do guard-bash em `qa --create` | `warn`, `systemMessage` "WARNING: aiwp-cmds.sh qa --create — it creates the qa branch on the remote of the project ...", sem decisão de permissão; `promote` e `bugfix` não pedem nada `guard-bash.py:1085-1090`, `1052-1056` | — | só P | test_aiwp_warnings (test-guard-bash.sh) | none |

### 1.24 promote qa

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-599 | Despacho do comando `promote` | `aiwp-cmds.sh:2774` faz `exec bash $root/scripts/aiwp-flow.sh promote ...` | `caw-work.sh:2933` chama `cmd_promote "$@"` (`flow.sh:581`), função carregada por source | difere: P executa outro script, M chama uma função carregada | test_promote_qa_two_projects_and_an_unchanged_sdk (test-git-flow.sh) | test_promote_qa (test-caw-work.sh) |
| I-600 | Linha de uso de promote na ajuda geral | `aiwp-cmds.sh:323-337`: três formas (qa, main com projetos, main com alvo de custom/), remete a `scripts/aiwp-flow.sh --help` | `caw-work.sh:293-338`: `promote qa\|main --open` e `promote qa\|main <work> <sha> [--accept-terms]`, com o texto inteiro da publicação | difere: formas e texto diferentes | test_usage (test-aiwp-cmds.sh) | none |
| I-601 | `promote --help` / `-h` | `aiwp-flow.sh:561` imprime o uso de aiwp-flow.sh (15-179), saída 0; `--help`, `-h`, `help` como comando também (545) | `flow.sh:584` chama `usage` de caw-work.sh (a ajuda inteira), retorna 0 | difere: P imprime só a ajuda do flow, M a ajuda inteira de caw-work.sh | none | none |
| I-602 | Alvo de promote inválido | `aiwp-flow.sh:562` die 2 `usage: promote qa\|main --plan [<project>...] \| promote qa\|main <project>... (promote --help)` | `flow.sh:586` die 2 `usage: promote qa\|main --open \| promote qa\|main <work> <sha> [--accept-terms]` | difere: texto | none | none |
| I-603 | aiwp-flow.sh sem argumento ou com comando desconhecido | `aiwp-flow.sh:538-541` uso no stderr, saída 2; `580-584` `error: unknown command: <c>` + uso, saída 2 | — | só P | none | none |
| I-604 | `promote qa --plan [<project>...]` (só leitura) | `aiwp-flow.sh:549` → `cmd_plan` (369-390); sem ordem, sem trava | — (o equivalente mais próximo é `promote qa --open`, que cria o clone) | só P | test_promote_qa_two_projects_and_an_unchanged_sdk (test-git-flow.sh); test_promote_qa_stops_on_pending_work (test-git-flow.sh) | none |
| I-605 | `--plan` sem projeto | `aiwp-flow.sh:372-378`: `fetch_repo` de cada repo de `projects_repos`, depois `flow-projects.py --to qa`; para qa não lista os alvos de custom/ | — | só P | test_promote_qa_two_projects_and_an_unchanged_sdk (test-git-flow.sh) | none |
| I-606 | `--plan` com alvo de custom/ para qa | `aiwp-flow.sh:380-381` die 2 `a repository of custom/ has no qa: it goes from developer straight to main, promote main --plan <args>` | — | só P | none | none |
| I-607 | `--plan` com projetos | `aiwp-flow.sh:385-389`: `flow-promote.py repos <args>` (falha: saída 1), `fetch_repo` de cada repo, `flow-promote.py plan <args>`; saída = a do plano (1 quando para) | — | só P | test_promote_qa_stops_on_pending_work (test-git-flow.sh); test_promote_qa_an_empty_unreleased_is_promoted_as_a_patch (test-git-flow.sh) | none |
| I-608 | Posição de `--plan` | só como 2º argumento (`aiwp-flow.sh:549`); em outra posição cai em opção desconhecida (441), saída 2 | — | só P | none | none |
| I-609 | Forma da promoção | `promote qa <project>...` num só passo: plano, commit de versão, build, push, requests, fechamento (`cmd_promote`, 419-536) | dois passos: `promote qa --open` (`promote_open`, `flow.sh:605-743`) e, depois do commit e da prova da sessão, `promote qa <work> <sha>` (`promote_publish`, 995-1070) | difere: P um passo sobre os repos de origem, M abrir clone e publicar | test_promote_qa_two_projects_and_an_unchanged_sdk (test-git-flow.sh) | test_promote_qa (test-caw-work.sh) |
| I-610 | Validação da forma dos argumentos de M | — | `flow.sh:588-594`: aceita só `<t> --open` (sem `--accept-terms`) ou `<t> <work> <sha>` com `<work>` diferente de `--open`/`--accept-terms` e `<sha>` não vazio; o resto: die 2 `usage: promote <t> --open \| promote <t> <work> <sha> [--accept-terms] (<sha>: the commit the proof judged)` | só M | none | test_promote_qa (test-caw-work.sh); test_promote_main_and_the_cycle_close (test-caw-work.sh) |
| I-611 | `--test <repo>=<command>` | `aiwp-flow.sh:426-430`: exige valor no formato `?*=?*`, senão die 2 `--test needs <repo>=<command>`; repetível (acumula em TESTS); `<repo>` com ou sem `projects/` (repo_key) | — | só P | test_promote_qa_two_projects_and_an_unchanged_sdk (test-git-flow.sh) | none |
| I-612 | `--untested <repo>` | `aiwp-flow.sh:431-435`: sem valor die 2 `--untested needs a repo`; repetível | — | só P | test_promote_qa_untested_is_never_passed_on_a_rerun (test-git-flow.sh) | none |
| I-613 | `--major <repo>` | `aiwp-flow.sh:436-440`: sem valor die 2 `--major needs a repo`; repetível; vai ao plano (463) e ao commit de versão (485) | — (o nível da versão vem só do changelog) | só P | none | none |
| I-614 | Opção desconhecida | `aiwp-flow.sh:441` die 2 `unknown option: <opt>` | qualquer forma fora de I-610 cai no uso, die 2 (`flow.sh:592-594`) | difere: mensagem | none | none |
| I-615 | Nenhum projeto / sem `<sha>` | `aiwp-flow.sh:446` die 2 `usage: promote qa <project>... (bash scripts/aiwp-cmds.sh promote qa --plan lists them)` | `promote qa <work>` sem sha: die 2 de I-610 | difere: o que falta é outro | none | test_promote_qa (test-caw-work.sh) |
| I-616 | Alvo de custom/ em `promote qa` | `aiwp-flow.sh:553` die 2 `a repository of custom/ has no qa: it goes from developer straight to main by /promote main (promote main <target>)` | — | só P | test_custom_promote_refusals_and_the_listing (test-git-flow.sh) | none |
| I-617 | `--accept-terms` | — | `flow.sh:588-591`: só como 4º argumento; põe FLOW_ACCEPT_TERMS=1; recusado com `--open` ou em outra posição (592-594) | só M | none | test_promote_stops_on_a_term (test-caw-work.sh) |
| I-618 | Comando a repetir nos avisos | — | `flow.sh:597` FLOW_COMMAND=`promote <t> <work> <sha>`, usado em flow_scan_say e flow_scan | só M | none | test_promote_stops_on_a_term (test-caw-work.sh) |
| I-619 | Momento da exigência da ordem | logo após o parse, antes de trava e fetch (`aiwp-flow.sh:447`) | só na publicação (`flow.sh:1000`); `--open` roda sem ordem | difere: P exige já no início, M só ao publicar | test_promote_qa_needs_the_promote_order (test-git-flow.sh) | test_promote_qa (test-caw-work.sh) |
| I-620 | Momento da trava | antes do fetch, uma por repo (`aiwp-flow.sh:452-457`) | só na publicação, uma da raiz (`flow.sh:1001`); `--open` sem trava | difere: P trava o processo inteiro, M só a publicação | test_promote_qa_two_projects_and_an_unchanged_sdk (test-git-flow.sh) | none |
| I-621 | Repos envolvidos | `flow-promote.py repos <projects>` (`aiwp-flow.sh:450`), falha: saída 1; os projetos das dependências entram pelo grafo | um só: a raiz deste repositório (`flow.sh:10`) | difere: P vários repos por grafo, M um | test_promote_qa_two_projects_and_an_unchanged_sdk (test-git-flow.sh) | test_promote_qa (test-caw-work.sh) |
| I-622 | Fetch antes de decidir | `fetch_repo` (`aiwp-flow.sh:260-265`, 458-460): sem remote nada; `timeout 120 git fetch -q --tags origin`; falha: die 1 `could not fetch the branches and tags of <path>: <1ª linha>; nothing changed` | qa: `fetch_root` (`caw-work.sh:854-856`, `git fetch -q origin` com timeout 120); falha: die 1 `could not fetch origin at the root; nothing was created` (`flow.sh:613`); depois o fetch do clone (flow_clone) | difere: P fetch com tags em cada repo de origem, M fetch da raiz e do clone novo | none | none |
| I-623 | Plano em TSV | `flow-promote.py plan --tsv --date <data UTC> [--major <k>]... <projects>` (`aiwp-flow.sh:461-464`); colunas path, project, -, action, tag, label, sha, components, why; falha: die 1 `the promotion stops before anything changes (above); settle it and run /promote qa again` (465) | — (as decisões vêm das funções de versão, seção Versões e grupos) | só P | test_promote_qa_stops_on_pending_work (test-git-flow.sh); test_promote_qa_resumes_after_each_step (test-git-flow.sh) | none |
| I-624 | Data da versão | `date -u +%Y-%m-%d` (`aiwp-flow.sh:461`) | `date +%Y-%m-%d` (`flow.sh:608`), também no nome do work | difere: P em UTC, M na hora local | none | none |
| I-625 | Clone da promoção | — (P trabalha por plumbing nos repos de projects/, sem clone) | `.work/clones/<hoje>-promote-<t>/claude-cli-agents-workspace` (`flow.sh:609-610`), com a data local; já existe: die 1 `.work/clones/<work> is open already: publish it (promote <t> <work>) or close it (close <work> --discard)` (611); só o nome de hoje é conferido: um clone de promoção aberto em outro dia não impede um novo `--open` (o mais velho depois é recusado na publicação por `developer moved`, I-640) | só M | none | test_promote_qa (test-caw-work.sh) |
| I-626 | Criação do clone (flow_clone) | — | `flow.sh:70-88`: sem origin die 1 `this repository has no origin remote`; `git clone -q --local -c core.hooksPath=<clone>/.git/hooks`; falha: remove e die 1 `could not clone this repository`; `remote set-url origin` à URL da raiz; apaga `refs/remotes/origin/*` e `refs/tags/*`; `fetch --prune` e `fetch --tags`; falha: remove e die 1 `could not fetch origin (<url>)` | só M | none | test_promote_qa (test-caw-work.sh) |
| I-627 | Abandono do clone em recusa | — | `flow_abandon` (`flow.sh:91-95`): `rm -rf` do clone, `rmdir` do work, die 1 `<motivo>; nothing was created` | só M | none | none |
| I-628 | origin sem qa | decidido dentro de `flow-promote.py plan` (STOP do plano, `aiwp-flow.sh:464-465`) | abandona `origin has no qa: this repository has not adopted the git flow yet (docs/releases.md, "Adoption")` (`flow.sh:617-618`) | difere: P pelo helper Python, M pelo shell | none | none |
| I-629 | qa com commit que developer não tem | STOP do plano, `qa is not in developer: qa cannot fast-forward` + die 1 de I-623 | abandona `qa holds a fix developer lacks: its way down is pending (bash tests/caw-work.sh down <its work>)` (`flow.sh:621-622`) | difere: texto e origem da decisão | test_promote_qa_resumes_after_each_step (test-git-flow.sh) | none |
| I-630 | Nada a promover | ação `reuse` do plano: nada se move, linha `<path>: reused <tag> at <sha> (<why>)` (`aiwp-flow.sh:518`), saída 0 | abandona `nothing to promote: qa is developer` (`flow.sh:623`), saída 1 | difere: P reusa com saída 0, M recusa com saída 1 | test_promote_qa_an_empty_unreleased_is_promoted_as_a_patch (test-git-flow.sh); test_promote_qa_two_projects_and_an_unchanged_sdk (test-git-flow.sh); test_production_then_promote_qa_reuses_the_final_release (test-git-flow.sh) | none |
| I-631 | Unreleased vazio | o plano promove assim mesmo: uma entrada `### Changed` por assunto de commit, versão patch (flow-promote.py) | produto mudou e workspace/CHANGELOG.md sem nada: abandona `the product changed since qa (workspace/, install.sh), but workspace/CHANGELOG.md has nothing to release (<why>): /caw-merge writes its entries` (`flow.sh:624-626`); CHANGELOG.md raiz sem nada: abandona `nothing to promote: CHANGELOG.md has nothing to release (<why>)` (668-669) | difere: P gera entradas, M recusa | test_promote_qa_an_empty_unreleased_is_promoted_as_a_patch (test-git-flow.sh) | none |
| I-632 | Migrations com versão sem grupo | — | abandona `<arquivos> named for a version no group of this publication gets (workspace/CHANGELOG.md: <versões>): name each migration for the version of its group`; leitura falha: `the files of workspace/migrations/ could not be read` (`flow.sh:630-636`) | só M | none | none |
| I-633 | HEAD do clone | — | `git switch -q --detach <start>` e apaga todas as branches locais (`flow.sh:655-658`) | só M | none | test_promote_qa (test-caw-work.sh) |
| I-634 | Reescrita do changelog do produto para o candidato | por plumbing, no commit de versão: `flow-promote.py changelog --repo --rev --label --date [--major] [--components]` (`aiwp-flow.sh:280-286`) | no arquivo do clone: `flow_rewrite workspace/CHANGELOG.md to-rc --label <X.Y.Z-rc.N> --date <hoje> --prefix v` (`flow.sh:662-665`); falha: abandona `workspace/CHANGELOG.md could not take <label>` | difere: helpers diferentes, P no tree e M no working tree | test_promote_qa_twice_in_one_cycle (test-git-flow.sh) | test_promote_qa (test-caw-work.sh) |
| I-635 | Changelog raiz: candidato da manutenção e registro do produto | — | `flow.sh:667-686`: com grupos, `to-rc --prefix vm` e depois `entry --category Product --section <label> --text <product_entry>`; sem grupos, `entry` primeiro e depois `to-rc`; falhas abandonam `CHANGELOG.md could not take <label>` / `CHANGELOG.md could not record <ptag>` | só M | none | test_promote_qa (test-caw-work.sh); test_promote_the_maintenance_alone (test-caw-work.sh) |
| I-636 | Config git gravada no clone | — | `caw.branch promote-qa`, `caw.flow promote-qa`, `caw.base qa`, `caw.start <sha>`, `caw.tag "<ptag> <mtag>"` (`flow.sh:710-716`); `caw.rc` só em main | só M | none | test_promote_qa (test-caw-work.sh) |
| I-637 | Hooks e idioma no clone | — | `write_hooks` e `copy_language` (`flow.sh:717-718`; `caw-work.sh:639-663`, 677) | só M | none | none |
| I-638 | Linhas `version:` | `version: <path>: <tag>, commit <sha12> on developer <sha12> (<why>)` (`aiwp-flow.sh:490`) | `version: <ptag>, the product's candidate (workspace/CHANGELOG.md released as ...; CHANGELOG.md records it)`, ou `version: no product version: workspace/ and install.sh unchanged since qa`, e `version: <mtag>, the maintenance's candidate of developer at <sha12> (CHANGELOG.md released as ...)` (`flow.sh:720-725`) | difere: texto e conteúdo | test_promote_qa_resumes_after_each_step (test-git-flow.sh) | test_promote_qa (test-caw-work.sh); test_promote_the_maintenance_alone (test-caw-work.sh) |
| I-639 | Linhas finais do `--open` | — | `next: the rest of the version commit in the clone, then one commit "chore(release): <tags>"; then bash tests/caw-work.sh promote <t> <work>` e `path: .work/clones/<work>/claude-cli-agents-workspace` (`flow.sh:741-742`); obs.: o `next:` (e a recusa de 611) omite o `<sha>` que a publicação exige (592-594) | só M | none | none |
| I-640 | Verificações de qa na publicação | — (o plano decide antes do commit) | `flow.sh:1015-1024`: developer no início do clone ou já no commit de versão (uma publicação parada no meio, I-1479), senão `developer moved since the promotion opened: close it (close <work> --discard) and open it again; nothing moved`; `the version commit is not on developer <sha12>; nothing moved`; `qa is not in the candidate (no fast-forward): its way down is pending; nothing moved`; specs developer e qa | só M | none | test_publish_is_atomic_or_nothing (test-caw-work.sh) |
| I-641 | Fetch do clone na publicação | — | `fetch_origin` do clone (`flow.sh:1014`; `caw-work.sh:605-607`, `fetch -q --prune` timeout 120); falha: die 1 `could not fetch origin; nothing moved` | só M | none | none |
| I-642 | Ordem de construir e publicar vários repos | todo repo com versão é construído antes de qualquer push (`aiwp-flow.sh:466-502`); depois um push por repo, na ordem do plano (504-521) | um repositório, um push | difere: P em lote ordenado, M único | test_promote_qa_two_projects_and_an_unchanged_sdk (test-git-flow.sh) | test_promote_qa (test-caw-work.sh) |
| I-1415 | Tag do candidato já existente em outro commit, vista antes de mudar algo | o plano para: `<tag> exists on another commit (<sha12>): a tag is never moved` (`flow-promote.py:334`), depois o die 1 de I-623 (`aiwp-flow.sh:464-465`); nada é construído nem enviado | no `--open` o candidato sai das tags do remote (`next_candidate`, `flow.sh:352-359`), então nunca é uma tag já existente; uma tag com esse nome criada depois só é recusada na publicação, por `flow_tags_set` → `tag_check` (`flow.sh:808`) | difere: P recusa no plano, antes do commit de versão e do build; M só na publicação | test_promote_qa_refuses_a_tag_on_another_commit (test-git-flow.sh) | none |
| I-1416 | `promote qa` sem nada a promover (todo repo `reuse`) | saída 0: nenhuma verificação de fechamento roda (BUILT vazio), mas imprime `closing check: passed`, `promotion done` e as linhas `reused`, e gasta a ordem (`record_promoted qa`) (`aiwp-flow.sh:518`, 526-535) | recusa no `--open`, antes de qualquer ordem: `nothing to promote: qa is developer`, saída 1 (`flow.sh:623`); a ordem não é gasta | difere: P sai 0, diz que o fechamento passou sem rodá-lo e gasta a ordem; M sai 1 e não toca a ordem | test_promote_qa_an_empty_unreleased_is_promoted_as_a_patch (test-git-flow.sh) | none |
| I-1417 | Exemplo de publicação na ajuda de M | — | `caw-work.sh:520`: `bash tests/caw-work.sh promote qa 2026-12-06-promote-qa`, sem o `<sha>` que `cmd_promote` exige; copiado como está, dá die 2 `usage: promote qa --open \| promote qa <work> <sha> ...` (`flow.sh:592-594`) | só M | none | none |

### 1.25 promote (comum a qa e main)

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-643 | Carga das bibliotecas | `aiwp-flow.sh:182-190`: 15 libs de `$root/scripts/lib/`, todas no início; falta uma: `error: scripts/lib/<lib> not found`, saída 2 | `flow_libs` (`flow.sh:23-33`): 7 libs de `workspace/scripts/lib/` (merge, lock, tag, commit, close, order, pr), uma vez, só ao rodar promote/bugfix/down; falta: die 1 `workspace/scripts/lib/<lib> not found` | difere: conjunto, momento e código de saída (2 em P, 1 em M) | none | none |
| I-644 | `die` | `aiwp-flow.sh:208-213`: `error: <msg>` no stderr, sai com o código | `caw-work.sh:555-560`: idêntico | igual | test_promote_qa_refuses_a_tag_on_another_commit (test-git-flow.sh) | test_promote_qa (test-caw-work.sh) |
| I-645 | Limpeza na saída | `cleanup` (`aiwp-flow.sh:216-224`, trap EXIT em 448): remove o worktree, `rm -rf` de SCRATCH, solta cada trava de LOCKS | `trap 'flow_unlock' EXIT` (`flow.sh:32`): solta a única trava; o clone fica até `close <work>` | difere: P limpa worktree, pasta temporária e várias travas | test_promote_qa_two_projects_and_an_unchanged_sdk (test-git-flow.sh) | none |
| I-646 | Pasta temporária | `mktemp -d ${TMPDIR:-/tmp}/aiwp-flow.XXXXXX` (`aiwp-flow.sh:449`): `version/` (283) e o índice temporário `index` (`lib/flow-commit.sh:57`) | `mktemp` avulso em flow_rewrite (`flow.sh:102`) e `mktemp -d ${TMPDIR:-/tmp}/caw-version.XXXXXX` em version_requests_problems (543), cada um removido pela própria função | difere: P uma pasta da execução, M temporários por função | none | none |
| I-647 | Executor dos helpers Python | `flow_py` (`aiwp-flow.sh:227-231`): `python3 -I $root/scripts/<script>` | `flow_version` (`flow.sh:36-38`): `python3 -I workspace/scripts/flow-version.py`; `flow_common` (41-43): `python3 -I -B tests/lib/caw_common.py` | difere: helpers diferentes e `-B` em M | none | none |
| I-648 | Resolver o repo de origem | `repo_src` (`aiwp-flow.sh:246-248`): caminho físico de `$root/<path>`; falha: die 1 `repo not found: <path>` | — | só P | none | none |
| I-649 | Normalizar o nome do repo nas opções | `repo_key` (`aiwp-flow.sh:251-256`): prefixa `projects/` quando falta | — | só P | test_promote_qa_two_projects_and_an_unchanged_sdk (test-git-flow.sh) | none |
| I-650 | Resolver o work na publicação | — | `clone_path` (`caw-work.sh:622-633`): die 2 `<work> must be <yyyy-mm-dd>-<kebab-slug>: <arg>`; die 2 `<clone> must be a folder name of .work/clones/<work>/: <arg>`; die 1 `not found: .work/clones/<work>/<name>`; die 1 `not a clone made by open: ...` | só M | none | none |
| I-651 | O clone é de promoção para esse destino | — | `flow.sh:998-999`: `caw.flow` diferente de `promote-<t>`: die 1 `.work/clones/<work> is no promotion to <t> (bash tests/caw-work.sh promote <t> --open makes one)` | só M | none | none |
| I-652 | Arquivos não commitados no clone | — | `flow.sh:1004-1005` die 1 `the promotion clone has files not committed: commit them in "chore(release): <tag>" first; nothing moved` | só M | none | test_promote_qa (test-caw-work.sh) |
| I-653 | HEAD é o commit de versão | P faz o commit (I-1180), não verifica assunto | `flow.sh:1006-1008`: assunto de HEAD diferente de `chore(release): <tags>`: die 1 `HEAD of the promotion clone is not the version commit "chore(release): <tag>"; nothing moved` | só M | none | none |
| I-654 | O sha julgado é HEAD | — | `flow.sh:1009-1010`: `<sha>` é qualquer revisão que o clone resolva (`rev-parse -q --verify <sha>^{commit}`: sha curto, `HEAD`, nome de ref) e precisa dar o HEAD; senão die 1 `HEAD of the promotion clone is <sha12>, not <judged12>, the commit the checks judged: run them again on HEAD; nothing moved` | só M | none | test_promote_main_and_the_cycle_close (test-caw-work.sh) |
| I-655 | Momento e lugar da movimentação dos requests | depois da publicação, num commit próprio de custom/ (`promote_requests`, `aiwp-flow.sh:340-364`, chamado em 524) | no `--open`, dentro do commit de versão (`promote_requests`, `flow.sh:486-511`, chamado em 709), conferido na publicação (1042-1046) | difere: P commit separado de custom/ depois do push, M dentro do commit de versão antes | test_promote_qa_moves_the_requests_whose_every_repo_is_in_qa (test-git-flow.sh) | test_promote_moves_the_requests_in_the_version_commit (test-caw-work.sh) |
| I-656 | Sem repo ou sem índice de requests | custom/ não é repo git: `attention: custom/ is no git repository: no request moves to qa` (`aiwp-flow.sh:342-345`); sem `requests/index.json` em HEAD: nada (346) | sem `maintainers/requests/index.json` no clone: nada (`flow.sh:488`); sem `workspace/scripts/index.py` na raiz: stderr `workspace/scripts/index.py not found at the root`, retorna 1 (489), o que abandona o clone | difere: condições e textos | test_promote_qa_two_projects_and_an_unchanged_sdk (test-git-flow.sh) | test_promote_qa (test-caw-work.sh) |
| I-657 | Chamada que move os requests | `index_promote_commit <custom> $root/scripts/index.py <custom> qa $root <trailer>` (`aiwp-flow.sh:348`, lib/index-driver.sh); trailer `[#automatic-agent-commit]` só com CLAUDECODE (347) | `index.py --root <clone>/maintainers --self-repo claude-cli-agents-workspace reached qa --workspace <pasta do work> --at claude-cli-agents-workspace=<start>` (`flow.sh:470-471`), depois `index.py --root <data> move request:<name> qa` por request (504) e `git add -A -- maintainers/requests` (509) | difere: P commit por compare-and-swap em custom/, M move e stage no clone | test_promote_qa_moves_the_requests_whose_every_repo_is_in_qa (test-git-flow.sh) | test_promote_moves_the_requests_in_the_version_commit (test-caw-work.sh) |
| I-658 | Mensagem de requests movidos | `requests to qa: committed in custom/ <short> chore(requests): promote <n> requests to qa` e uma linha `request:<name>...` por request (`aiwp-flow.sh:358-362`) | `requests: <n> moved from dev to qa in the version commit: <nomes>` (`flow.sh:510`) | difere: texto | test_promote_qa_resumes_after_each_step (test-git-flow.sh) | test_promote_moves_the_requests_in_the_version_commit (test-caw-work.sh) |
| I-659 | Nenhum request alcançou | rc 3: `requests to qa: none reached (each one in dev waits for a repository: bash scripts/aiwp-cmds.sh index reached qa)` (`aiwp-flow.sh:351-354`) | `requests: none of dev reached qa` (`flow.sh:499-501`) | difere: texto | test_promote_qa_moves_its_requests_when_run_again (test-git-flow.sh) | none |
| I-660 | Request que fica | via `index show` / `index reached` (não impresso pela promoção) | `requests: request:<name> stays in dev: <why>` (`flow.sh:495`), lido de `promotion_reached` | difere: M imprime cada um, P não | test_promote_qa_moves_the_requests_whose_every_repo_is_in_qa (test-git-flow.sh) | test_promote_moves_the_requests_in_the_version_commit (test-caw-work.sh) |
| I-661 | Falha ao mover requests | die 1 `the promotion stands, but its requests could not move to qa in custom/ (above): nothing committed there; /promote qa again moves them (it goes on from where it stopped)` (`aiwp-flow.sh:356`) | stderr `index.py reached qa failed: <out>` (`flow.sh:472`) ou `index.py move request:<name> qa refused: <out>` (505); abandona `the requests that reached qa could not be moved (above)` (709) | difere: P depois da publicação (que fica), M antes (nada criado) | test_promote_qa_moves_its_requests_when_run_again (test-git-flow.sh) | none |
| I-662 | Push de custom/ | `index_push <custom> <index.py> <custom> custom/ [<commit>]` (`aiwp-flow.sh:353`, 363), inclusive de um commit de movimentação deixado sem push | — (os moves vão no push do commit de versão) | só P | test_promote_qa_pushes_a_move_left_unpushed (test-git-flow.sh) | none |
| I-663 | Conferência dos moves na publicação | — (o formato é checado por `index.py shape` dentro de index_promote_commit, fora da fatia) | `version_requests_problems` (`flow.sh:1042-1046`): cada problema indentado no stderr e die 1 `the version commit moves its requests otherwise than the promotion does (above): make it again (close <work> --discard, then promote <t> --open); nothing moved` | só M | none | test_promote_refuses_a_version_commit_beyond_its_moves (test-caw-work.sh) |
| I-664 | Linhas de log da promoção | `.work/merges/<chave>/promote-qa.log`: `version` (`aiwp-flow.sh:489`), `tested` (497), `untested` (500), `pushed` (314), `tagged` (320), `close passed\|failed` (410, 414) | `.work/merges/<pasta da raiz>/promote-qa.log`: só `promoted done tag=<tags com ,> sha=<sha>` (`flow.sh:1059`) | difere: P uma linha por passo, M uma linha no fim | test_promote_qa_two_projects_and_an_unchanged_sdk (test-git-flow.sh) | none |
| I-665 | Retomada de uma promoção parada | o plano devolve `push`, `tag` ou `done` (`aiwp-flow.sh:469`, 511-513); usa o sha existente (479); pula testes já registrados (471, 491-493); nada é refeito; num remoto sem push atômico, as refs já no remoto são puladas (I-1479) | sem retomada passo a passo: depois de sucesso a ordem fica gasta (`already ended`); com developer movido, recusa (I-640); só o push uma ref por vez parado no meio se retoma: o mesmo comando aceita o developer no commit de versão (`flow.sh:1016-1020`) e `push_refs` pula as refs já no remoto (I-1479) | difere: P retoma passo a passo, M só retoma o push parado no meio | test_promote_qa_resumes_after_each_step (test-git-flow.sh); test_promote_qa_no_atomic_push_one_ref_at_a_time (test-git-flow.sh) | test_promote_qa (test-caw-work.sh); test_publish_is_atomic_or_nothing (test-caw-work.sh) |
| I-666 | Mensagem final de sucesso | `closing check: passed`, `promotion done` e as linhas do relatório (`<path>: <tag> at <sha>`, `reused`, `left out (<why>)`) (`aiwp-flow.sh:515-534`) | `promotion done: <tags> at <sha12> (<branches movidas>)` (`flow.sh:1060`), depois as linhas de flow_closing | difere: ordem e texto | test_promote_qa_two_projects_and_an_unchanged_sdk (test-git-flow.sh) | test_promote_qa (test-caw-work.sh) |
| I-667 | Repo deixado de fora | `<path>: left out (<why>)` (`aiwp-flow.sh:519`) | — | só P | none | none |
| I-668 | Códigos de saída | 0 feito; 1 recusado, parado ou fechamento falho; 2 uso (`aiwp-flow.sh:172`) | 0 ok; 1 recusado ou falho; 2 uso (`caw-work.sh:497`); a publicação devolve o código de flow_closing (`flow.sh:1069`) | igual | test_promote_qa_refuses_a_tag_on_another_commit (test-git-flow.sh) | test_promote_qa (test-caw-work.sh) |
| I-669 | Nunca apaga branch nem tag; nunca faz deploy | declarado e cumprido em promote qa (`aiwp-flow.sh:76`) | nenhum delete em promote qa (`flow.sh:995-1070`) | igual | none | none |

### 1.26 promote main

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-670 | Despacho de `promote main` | `aiwp-cmds.sh:2774` faz `exec bash aiwp-flow.sh promote ...`; `aiwp-flow.sh:548-558`: `--plan` como 2º argumento → `cmd_plan`; senão `LOG_NAME=promote-main`, e `direct_targets` decide `cmd_direct` ou `cmd_main` | `caw-work.sh:2933` → `cmd_promote` (`flow.sh:581-599`): `main --open` → `promote_open main`; `main <work> <sha>` → `promote_publish main` | difere: P um comando faz tudo; M duas fases (abrir clone, publicar) | test_production_promotes_the_homologated_candidate (test-git-flow.sh) | test_promote_main_and_the_cycle_close (test-caw-work.sh) |
| I-671 | Formas aceitas dos argumentos | `promote main <project>... [--rc <repo>=<tag>]... [--test <repo>=<command>]... [--untested <repo>]... [--lock <repo>=<command>]...` (`prod:359-376`) | exatamente `main --open` ou `main <work> <sha> [--accept-terms]`; outra forma: die 2 "usage: promote main --open \| promote main <work> <sha> [--accept-terms] (<sha>: the commit the proof judged)" (`flow.sh:592-594`) | difere: P projetos e opções; M posições fixas | none | test_promote_main_and_the_cycle_close (test-caw-work.sh) |
| I-672 | Sem projeto / sem `<sha>` | die 2 "usage: promote main <project>... (bash scripts/aiwp-cmds.sh promote main --plan lists them)" (`prod:377`) | die 2 com a usage acima (`flow.sh:594`) | difere: textos | none | test_promote_main_and_the_cycle_close (test-caw-work.sh) |
| I-673 | `--accept-terms` (manter termo da empresa) | — | só como 4º argumento da publicação: `FLOW_ACCEPT_TERMS=1` (`flow.sh:588-591`); `--open --accept-terms` → usage 2 (`flow.sh:592`) | só M | none | none |
| I-674 | `--test`, `--lock`, `--rc`: valor `<repo>=<value>` | exige 2º argumento casando `?*=?*`, senão die 2 "$1 needs <repo>=<value>" (`prod:361-364`) | — | só P | none | none |
| I-675 | `--untested` sem valor | die 2 "--untested needs a repo" (`prod:366-369`) | — | só P | none | none |
| I-676 | `--major` em produção | die 2 "promote main takes no --major: the version of production is the one homologated in qa" (`prod:371`) | sem opção; qualquer extra cai na usage (`flow.sh:592-594`) | difere: P mensagem própria; M usage genérica | test_production_needs_the_main_order (test-git-flow.sh) | none |
| I-677 | Opção desconhecida | die 2 "unknown option: $1" (`prod:372`) | usage, exit 2 (`flow.sh:594`) | difere: texto | none | none |
| I-678 | Opções repetidas | `--test`/`--lock` acumulam; vale a primeira de cada repo (`test_of` `aiwp-flow.sh:393-401`, `lock_of` `prod:24-32`); `--rc` repassado ao Python; `--untested` acumula (`prod:368`) | não se aplica (posições fixas) | só P | none | none |
| I-679 | Normalização do repo das opções | `repo_key`: prefixa `projects/` quando falta (`aiwp-flow.sh:251-256`) | — (um repositório: a raiz) | só P | none | none |
| I-680 | Ordem da pessoa para main | `require_promote_order main` → `flow_order_require "$root" promote main` logo após o parse, antes do lock (`prod:378`, `aiwp-flow.sh:236-238`) | só na publicação: `flow_require_order promote main` (`flow.sh:1000`, `56-66`), raiz das ordens por `caw_common.py main-root` (`flow.sh:47-49`), mensagens reescritas por `product-commands` (`/caw-promote`); `--open` não exige ordem | difere: M exige só na publicação, com raiz das ordens e textos próprios | test_production_needs_the_main_order (test-git-flow.sh) | none |
| I-681 | Fora de uma sessão do Claude Code roda sem ordem | via `flow_order_require` (lib) | `flow_locks_apply \|\| return 0` (`flow.sh:59`) | igual | test_production_needs_the_main_order (test-git-flow.sh) | none |
| I-682 | Bibliotecas carregadas | carrega `flow-production.sh`, `flow-cycle.sh`, `flow-direct.sh`, `flow-adopt.sh` e outras; falta: "error: scripts/lib/<lib> not found" exit 2 (`aiwp-flow.sh:182-190`) | carrega só 7 libs (merge, lock, tag, commit, close, order, pr); falta: die 1 "workspace/scripts/lib/<lib> not found" (`flow.sh:23-33`); não usa as de produção/ciclo/direta/adoção | difere: M não carrega as libs da produção | none | none |
| I-683 | Pasta temporária da execução | `SCRATCH=mktemp -d ${TMPDIR:-/tmp}/aiwp-flow.XXXXXX`, `trap cleanup EXIT` (remove worktree, SCRATCH, locks) (`prod:379-380`, `aiwp-flow.sh:216-224`) | — (trabalha num clone persistente; `trap flow_unlock EXIT` em `flow.sh:32`) | difere: P scratch temporário; M clone | none | none |
| I-684 | Identificador da execução | `RUN_ID=<UTC %Y%m%dT%H%M%SZ>-<pid>` (`prod:381`) | — | só P | none | none |
| I-685 | Repositórios da produção | `flow-promote.py repos <projects>`; falha → exit 1 (`prod:383`) | um repositório, a raiz (clone de `.work/clones/<today>-promote-main/`) | só P | none | none |
| I-686 | Lock | por repo: `flow_lock "$root" <src> "promote main" promote-main`, falha exit 1 (`prod:385-390`) | só na publicação: `flow_lock "$root" "$root" promote-main promote-main`, falha exit 1 (`flow.sh:1001`) | difere: M não trava no `--open` | none | none |
| I-687 | Fetch | `fetch_repo` por repo: `timeout 120 git fetch -q --tags origin`; erro: die 1 "could not fetch the branches and tags of <repo>: <1ª linha>; nothing changed" (`aiwp-flow.sh:260-265`, `prod:391-393`) | `--open`: clone novo (`flow_clone`), sem `fetch_root` para main (`flow.sh:612-616`); publicação: `fetch_origin` (die "could not fetch origin; nothing moved") e `fetch --tags` (die "could not fetch the tags of origin; nothing moved") (`flow.sh:1014`, `1027`) | difere: momentos e textos | none | none |
| I-688 | Pendências antes de produzir | o plano Python para em trabalho pendente em qa ou developer (usage `aiwp-flow.sh:93-94`) | `root_pending_refuse` só para qa (`flow.sh:612-615`); main não verifica a raiz | difere: M main não checa pendências da raiz | none | none |
| I-689 | Plano da produção | `flow-production.py plan --tsv --date <UTC> [--rc ...] <projects>`; falha: die 1 "the promotion stops before anything changes (above); settle it and run /promote main again" (`prod:394-397`) | decisões no shell em `promote_open` (`flow.sh:638-654`) | difere: P Python; M shell | test_production_resumes_after_each_step (test-git-flow.sh); test_production_refuses_a_tag_on_another_commit (test-git-flow.sh) | test_promote_main_and_the_cycle_close (test-caw-work.sh) |
| I-690 | Candidato escolhido | a tag rc mais nova que qa tem, por repo (Python; usage `aiwp-flow.sh:82-83`) | `mrc=series_tag origin/qa vm rc` (`flow.sh:639`); nenhuma: abandona "qa holds no candidate (vmX.Y.Z-rc.N): /caw-promote qa first" (`flow.sh:640`) | difere: M pela série da manutenção | test_production_promotes_the_homologated_candidate (test-git-flow.sh) | test_promote_the_maintenance_alone (test-caw-work.sh) |
| I-691 | `--rc <repo>=<tag>` confirma o candidato | repassado ao plano (`prod:363`, `395`); outro mais novo para (Python) | — | só P | test_production_refuses_a_tag_on_another_commit (test-git-flow.sh) | none |
| I-692 | Final já existe | plano dá `reuse`, `done` ou `tag` (Python) | abandona "<mtag> exists already: <mrc> is in production" (`flow.sh:643`) | difere: P retoma; M recusa | test_production_promotes_the_homologated_candidate (test-git-flow.sh) | none |
| I-693 | Candidato do produto (série `v`) | — (uma série por repo) | `prc` mais novo de qa cujo final falta: precisa estar em `mrc`, senão abandona "<prc> is not in <mrc>, the newest candidate of qa: a state no step matches; tell the owner"; `ptag` = final (`flow.sh:644-649`) | só M | none | test_promote_main_of_a_product_change (test-caw-work.sh) |
| I-694 | main com commits nunca homologados | ação `join`: commit com a árvore do candidato, pais main e candidato (`prod:140-146`) | abandona "main holds commits <mrc> lacks (code never homologated, git-flow BR-31): tell the owner; nothing moves" (`flow.sh:650-651`) | difere: P junta; M recusa | test_production_joins_a_main_ahead_of_the_candidate (test-git-flow.sh) | none |
| I-695 | Commits de qa após o candidato ficam fora | dito pelo plano Python ("qa holds N commit(s) after <rc>: they stay out") | "attention: N commit(s) of qa after <mrc> stay out of this production" (`flow.sh:652-653`) | difere: textos | test_production_promotes_the_homologated_candidate (test-git-flow.sh) | none |
| I-696 | Data da versão | `DATE=date -u +%Y-%m-%d` (`prod:394`) | `today=date +%Y-%m-%d`, hora local (`flow.sh:608`) | difere: UTC vs local | none | none |
| I-697 | Clone da produção e sua configuração | — | `.work/clones/<today>-promote-main/<clone_dir>`; `git config caw.branch/caw.flow promote-main`, `caw.base main`, `caw.start`, `caw.tag "<ptag> <mtag>"`, `caw.rc <mrc>` (só main) (`flow.sh:609-610`, `710-716`) | só M | none | test_promote_main_and_the_cycle_close (test-caw-work.sh) |
| I-698 | CHANGELOG do repo final | `flow_commit ... final <label>` → `flow-production.py files --root --repo --rev --mode final --version --date --out [--map]` (`prod:104-127`, `147`); os candidatos substituídos entram no to-final (I-1453) | `flow-version.py to-final --version <X.Y.Z> --date --prefix v [--replaces <labels>]` em `workspace/CHANGELOG.md`, e `workspace/VERSION`; falha: abandona "workspace/CHANGELOG.md could not make <prc> final" (`flow.sh:691-698`) | difere: P helper de arquivos; M transformação do changelog | test_production_promotes_the_homologated_candidate (test-git-flow.sh) | test_promote_main_and_the_cycle_close (test-caw-work.sh); test_promote_main_names_the_candidates_a_fix_replaced (test-caw-work.sh) |
| I-699 | `workspace/VERSION` | — | escreve `<X.Y.Z>` do produto quando há `ptag` (`flow.sh:697`) | só M | none | test_promote_main_and_the_cycle_close (test-caw-work.sh); test_promote_the_maintenance_alone (test-caw-work.sh) |
| I-700 | CHANGELOG da raiz final e registro do produto | — | `to-final --prefix vm` (die "CHANGELOG.md could not make <mrc> final"); com `ptag`: `entry --category Product --section <X.Y.Z> --text "Product <tag> released: see [workspace/CHANGELOG.md](workspace/CHANGELOG.md)."` (`flow.sh:701-707`, `343-348`) | só M | none | test_promote_main_of_a_product_change (test-caw-work.sh) |
| I-1453 | Candidatos substituídos na versão final: os candidatos abaixo do X.Y.Z da versão, guardados pelo início e por nenhuma tag final (um fix de main tomou a versão deles), são nomeados na seção final do changelog | `flow-production.py files --mode final`: `replaced_of` e `to_final(..., replaces)` (`flow-production.py:551-555`, `573-574`), só no changelog | `replaced_candidates` (`flow.sh:449-455`, `flow-version.py replaced`) por série, `to-final --replaces <labels>` nos dois changelogs (`flow.sh:691-703`); abandona com "the candidates <tag> replaces could not be told (above)"; imprime `version: <tag> replaces the candidates never released: <labels>` (`flow.sh:735-736`) | difere: M também imprime as linhas `version:` e abandona a promoção se não consegue dizer os candidatos | none | test_promote_main_names_the_candidates_a_fix_replaced (test-caw-work.sh) |
| I-701 | Tabelas Components e "Production versions" do repo raiz | pelo helper `files` (usage `aiwp-flow.sh:96-97`) | — | só P | test_production_promotes_the_homologated_candidate (test-git-flow.sh) | none |
| I-702 | Referências a candidatos de dependências feitas finais | `--map <maps>` no `files` (`prod:113`; usage `aiwp-flow.sh:97-99`) | — | só P | test_production_promotes_the_homologated_candidate (test-git-flow.sh) | none |
| I-703 | Lockfiles a regenerar sem `--lock` | die 2 "lockfiles to regenerate, by the command of each repo: --lock <path>=<command> (<files>) ...; nothing changed" (`prod:399-402`) | — | só P | test_production_promotes_the_homologated_candidate (test-git-flow.sh) | none |
| I-704 | Regeneração dos lockfiles | commit temporário "lockfiles", worktree dele, "lockfiles: <path>: <command>" (stderr), comando por `bash -c 'bash -c "$1"'` num shell próprio, stdin `/dev/null` (`prod:59-73`) | — | só P | test_production_promotes_the_homologated_candidate (test-git-flow.sh) | none |
| I-705 | Comando de lockfile falha | "error: the lockfile command of <path> failed (exit N); nothing moved" (`prod:74-78`) | — | só P | none | none |
| I-706 | Comando de lockfile muda outro arquivo | "error: the lockfile command of <path> changed <f>, which is no lockfile to regenerate; nothing moved" (`prod:79-87`) | — | só P | none | none |
| I-707 | Verificação dos lockfiles | `flow-production.py lockcheck --root --dir [--map] <locks>`; falha: "error: a lockfile of <path> cannot be updated by its command (above); nothing moved"; árvore por `git add -u` + `write-tree` (`prod:88-97`) | — | só P | none | none |
| I-708 | Commit de versão | feito pelo script: `commit-tree` com "chore(release): <tag>" e "[#automatic-agent-commit]", pai o candidato (ou o join) (`prod:126`, `147`) | feito pela sessão no clone; a publicação exige `HEAD^ = caw.start` e um único commit, senão die 1 "the production is <rc> plus its one version commit, nothing else; nothing moved" (`flow.sh:1030-1031`) | difere: quem faz o commit | test_production_promotes_the_homologated_candidate (test-git-flow.sh) | test_promote_moves_the_requests_in_the_version_commit (test-caw-work.sh) |
| I-709 | Commit de versão retomado do log | `logged_sha version tag= base= main=`: "version: <path>: <tag>, commit X made before this run (its log)" (stderr) (`prod:42-54`, `133-138`) | — (o commit fica no clone) | só P | test_production_promotes_the_homologated_candidate (test-git-flow.sh) | none |
| I-710 | Commit de join | "chore(release): join main to <rc>" + corpo "The first production of a main that holds commits never homologated: ..." + trailer; árvore conferida igual à do candidato (falha → return 1); "first production: <path>: main X joined to <rc> by Y, its tree equal to <rc>'s (<tree>)" (stderr) (`prod:140-146`) | — | só P | test_production_joins_a_main_ahead_of_the_candidate (test-git-flow.sh) | none |
| I-711 | Log e linha do commit de versão | `flow_log version done "tag= base= main= sha="`; "version: <path>: <tag>, commit X on <rc> (Y)" (stderr) (`prod:148-149`); falha: die 1 "the version commit of <tag> could not be made in <path> (above); nothing moved" (`prod:411-412`) | — | só P | test_production_promotes_the_homologated_candidate (test-git-flow.sh) | none |
| I-712 | Linhas `version:` ao abrir | — | "version: <ptag>, the production of <prc> (workspace/CHANGELOG.md made final, ... workspace/VERSION X.Y.Z; CHANGELOG.md records it)" ou "version: no product version: qa holds no product candidate not in production"; "version: <mtag>, the production of <mrc> at <sha12> (CHANGELOG.md made final, ...)" (`flow.sh:729-734`) | só M | none | test_promote_the_maintenance_alone (test-caw-work.sh); test_promote_main_of_a_product_change (test-caw-work.sh) |
| I-713 | Prova: suíte completa obrigatória | repos com `proof=yes` sem `--test` nem `--untested`: die 2 "the full suite of each repo the production changes or affects: --test <repo>=<command> (or --untested <repo> when it has none) for: ...; nothing changed" (`prod:416-420`) | sem suíte: o plano da prova são as validações (`proof_plan`, `flow.sh:164-193`) | difere: P suítes; M validações gravadas | test_production_promotes_the_homologated_candidate (test-git-flow.sh) | test_proof_plan_is_the_validations (test-caw-work.sh) |
| I-714 | Execução das suítes | `production_proof` → `worktree_run` no commit exato que main recebe (`.work/release-tests/<repo>/`); "proof: <path> at X: <command>"; todas rodam, uma falha não para as outras (`prod:34-40`, `302-339`) | — | só P | test_production_promotes_the_homologated_candidate (test-git-flow.sh); test_production_never_reuses_evidence_of_another_cycle (test-git-flow.sh) | none |
| I-715 | Repo `--untested` | "proof: <path> at X: untested, not run (--untested: the repo has no suite)"; nunca registrado como passado (`prod:314-318`) | — | só P | test_production_promotes_the_homologated_candidate (test-git-flow.sh) | none |
| I-716 | Reuso de evidência de suíte | chave `git hash-object` de repo, "suite <command>" e composição (`prod:207-224`); "proof: <path> at X: passed, reused from run R of this promotion (the same code, dependencies, command and composition)"; "proof: N of them reused from an earlier run of this promotion (above)" (`prod:319-326`, `344`) | — | só P | test_production_never_reuses_evidence_of_another_cycle (test-git-flow.sh); test_production_protected_main_goes_through_a_pull_request (test-git-flow.sh) | none |
| I-717 | Evidência esquecida | linha "production done" ou registro falho posterior zera (`evidence_run`, `prod:229-239`) | — | só P | test_production_cycle_end_forgets_evidence_of_the_same_key (test-git-flow.sh) | none |
| I-718 | Resultado consolidado | "proof: P passed, F failed, U untested[ (not run: ...)]" (`prod:340-343`) | — | só P | test_production_promotes_the_homologated_candidate (test-git-flow.sh) | none |
| I-719 | Log da prova | `proved done\|failed "key= result= run= tree= sha="` (`prod:333`, `337`) | — | só P | test_production_cycle_end_forgets_evidence_of_the_same_key (test-git-flow.sh) | none |
| I-720 | Falha de suíte para tudo | die 1 "the full suites of <repos> failed[; the documents of ...] (above); nothing moved on main and nothing is tagged: fix it by /bugfix qa (a new candidate of qa), then /promote main again, on that candidate" (`prod:346-349`) | — | só P | test_production_promotes_the_homologated_candidate (test-git-flow.sh) | none |
| I-721 | Plano da prova de main | — | comando `bash tests/check.sh --validations --base <última final vm de main, senão v, senão origin/main>` em `git config caw.proof`; linhas "proof: the product changed\|unchanged since <base or the first commit>", "proof: the maintenance ...", "proof: the documents from main <sha12>, the root CHANGELOG.md among them: the publication proves them (workspace/scripts/flow-docs.py check)" (`flow.sh:164-193`, `737-740`) | só M | none | test_promote_the_maintenance_alone (test-caw-work.sh); test_promote_main_of_a_product_change (test-caw-work.sh); test_proof_plan_is_the_validations (test-caw-work.sh) |
| I-722 | Candidato mudou desde a abertura | plano Python com `--rc` ("the newest candidate of qa is X, not Y") | die 1 "the newest candidate of qa is <now or none>, not <rc>: open the production again; nothing moved" (`flow.sh:1026-1029`) | difere: P pelo `--rc`; M pelo `caw.rc` | test_production_refuses_a_tag_on_another_commit (test-git-flow.sh) | none |
| I-723 | main fora do candidato na publicação | o plano para ("main holds commits developer lacks") | sem PR fundido: die 1 "main is not in the candidate (no fast-forward); tell the owner; nothing moved" (`flow.sh:1036-1037`) | difere: textos e lugar | test_production_resumes_after_each_step (test-git-flow.sh) | none |
| I-724 | qa movido junto com main | não: só main; qa no fechamento do ciclo (`prod:158-195`) | quando `origin/qa` = `caw.start`, `qa` entra no mesmo push (`flow.sh:1039`) | difere: M pode mover qa na publicação | test_production_promotes_the_homologated_candidate (test-git-flow.sh) | test_promote_main_of_a_product_change (test-caw-work.sh); test_promote_main_and_the_cycle_close (test-caw-work.sh) |
| I-725 | Verificação da tag antes do push | `tag_check <src> <tag> <sha> "nothing moved" \|\| exit 1` (`prod:160`) | `flow_tags_set` → `tag_check "$root"` por tag (`flow.sh:806-833`) | igual | test_production_promotes_the_homologated_candidate (test-git-flow.sh) | test_promote_main_and_the_cycle_close (test-caw-work.sh) |
| I-726 | Tags da produção | uma tag final por repo, no formato do repo (Python) | duas séries `v`/`vm` de `caw.tag`, num só push atômico (`flow.sh:710`, `850-908`) | difere: séries | test_production_promotes_the_homologated_candidate (test-git-flow.sh) | test_promote_main_of_a_product_change (test-caw-work.sh) |
| I-727 | Objeto da tag anotada | reusa a local ou `tag_object`; falha: die 1 "the tag object of <tag> could not be made in <path>; nothing moved" (`prod:161-165`) | igual, die 1 "the tag object of <tag> could not be made; nothing moved" (`flow.sh:810-815`) | difere: texto sem o repo | none | none |
| I-728 | Push de main ou PR | `flow_push_or_pr <src> main <sha> <tagspec\|-> promote-main/<tag> "Release <tag>" "The production of <tag> (<sha12>), proven by /promote main, opened because the remote refused the direct push of main. The tag goes on main after the merge, on this tree."` (`prod:166-170`) | `flow_publish_or_pr` da raiz → `flow_push_or_pr "$root" main ...` com 1ª tag como spec, as demais e `qa` como specs extras; corpo "Release <tags> (<sha12>), judged by the checks of the maintenance, opened because the remote refused the direct push of main. Nothing is tagged before its merge, on this tree." (`flow.sh:875-888`, `1053`) | difere: M empurra da raiz, com qa e duas tags; corpo do PR | test_production_protected_main_goes_through_a_pull_request (test-git-flow.sh) | test_promote_main_protected_goes_through_a_pull_request (test-caw-work.sh) |
| I-729 | Branch do PR | `flow_pr_branch promote-main <tag>` (`prod:167`) | `flow_pr_branch promote-main <1ª tag de caw.tag>` (`flow.sh:1034`) | difere: M usa a 1ª tag (a do produto, quando há) | test_production_protected_main_goes_through_a_pull_request (test-git-flow.sh) | test_promote_main_protected_goes_through_a_pull_request (test-caw-work.sh) |
| I-730 | PR aberto (rc 3) | "pull request: <URL>"; die 1 "the remote of <path> refused the push of main (a protected main): pull request <URL> opened from <branch>; nothing is tagged. Once the person merges it, the same /promote main again tags main (on that tree) and closes the cycle" (`prod:175-178`) | "pull request: <URL>"; die 1 "the remote refused the push of main (a protected main): pull request <URL> opened from <branch>; nothing is tagged. Once the owner merges it, the same command goes on from there" (`flow.sh:891-894`) | difere: textos | test_production_protected_main_goes_through_a_pull_request (test-git-flow.sh) | test_promote_main_protected_goes_through_a_pull_request (test-caw-work.sh) |
| I-731 | PR aguardando merge (rc 5) | die 1 "<path>: the pull request of <tag> (<branch> -> main) waits for its merge (above); nothing is tagged" (`prod:179`) | antes: `flow_pr_merged_tip` waiting → die 1 "the pull request of <sha12> (<branch> -> main) waits for its merge: once the owner merges it, the same command goes on; nothing moved" (`flow.sh:919`); rc 5 → die 1 "... waits for its merge (above): once the owner merges it, the same command goes on" (`flow.sh:895`) | difere: textos; M verifica antes | test_production_protected_main_goes_through_a_pull_request (test-git-flow.sh) | test_promote_main_protected_goes_through_a_pull_request (test-caw-work.sh) |
| I-732 | Remoto recusa main e o branch do PR (rc 1) | die 1 "the remote of <path> refused main, and the branch of its pull request too (above); nothing is tagged: tell the human" (`prod:173`) | die 1 "the remote refused main and the branch of its pull request (above): nothing moved and nothing is tagged; tell the owner" (`flow.sh:896`) | difere: textos | none | none |
| I-733 | Branch empurrado, PR não aberto (rc 2) | die 1 "the remote of <path> refused main; <branch> is pushed, but the pull request could not be opened: open it on the git server (<branch> -> main); nothing is tagged" (`prod:174`) | die 1 "the remote refused main; <branch> is pushed, but its pull request could not be opened: open it on the git server (<branch> -> main); nothing is tagged" (`flow.sh:897`) | difere: textos | none | test_publish_is_atomic_or_nothing (test-caw-work.sh) |
| I-734 | Remoto sem push atômico (rc 6) | o push vai uma ref por vez (I-1479); parado no meio: die 1 "the remote of <path> takes no atomic push, and the push one ref at a time stopped halfway (above: what is on the remote already); tell the human: /promote main again pushes the rest" (`prod:180`) | die 1 "the remote takes no atomic push, and the push one ref at a time stopped halfway (above: what is on the remote already); tell the owner: the same command again pushes the rest" (`flow.sh:898`) | difere: textos | test_production_resumes_after_each_step (test-git-flow.sh) | test_publish_is_atomic_or_nothing (test-caw-work.sh) |
| I-735 | Tag recusada com main já no commit (rc 4/outro) | die 1 "the remote of <path> refused the tag <tag> (above) with main at <sha12>: nothing is tagged; tell the human; the same /promote main again tags it" (`prod:181`) | die 1 "the remote refused the tags of main at <sha12> (above): none is pushed; tell the owner, then run this again" (`flow.sh:899`) | difere: textos | none | test_publish_is_atomic_or_nothing (test-caw-work.sh) |
| I-736 | Depois do merge do PR | o plano Python dá ação `tag` com `sha` = main; prova reutilizada pela chave (`prod:199-205`) | `flow_pr_merged_tip`: tag no topo fundido, sem verificar ancestral, sem prova de documentos, sem qa (`flow.sh:1035-1039`, `1053-1054`); remoto ilegível: die 1 "the remote cannot be read: main is unknown there; nothing moved"; main mudou sem a árvore: die 1 "main of the remote moved since the pull request of <sha12> (<branch>) and does not hold its tree: tell the owner; nothing moved" (`flow.sh:913-922`) | difere: P pelo plano; M pelo log do PR | test_production_protected_main_goes_through_a_pull_request (test-git-flow.sh) | test_promote_main_protected_goes_through_a_pull_request (test-caw-work.sh); test_publish_is_atomic_or_nothing (test-caw-work.sh) |
| I-737 | Repo sem remoto | só refs locais: `flow_local_destination main`; falha: die 1 "main of <path> could not move (above); nothing moved" (`prod:183-185`) | impossível: `flow_clone` exige origin ("this repository has no origin remote", `flow.sh:72`) | só P | none | none |
| I-738 | Refs locais seguem o remoto | main local; tag local por `update-ref`, senão "attention: <tag> is on the remote, but the local tag of <path> could not be made: git -C <path> fetch --tags origin" (`prod:187-190`) | main local, qa se o remoto está no sha; `flow_local_tags`: "attention: <tag> is on the remote, but the local tag could not be made: git fetch --tags origin" (`flow.sh:836-844`, `901-907`) | difere: textos | none | none |
| I-739 | Log da publicação | `pushed done`, `tagged done "tag= sha="` (`prod:186`, `191`) | `promoted done "tag=<a,b> sha="` (`flow.sh:1059`) | difere: etapas do log | none | none |
| I-740 | Linha da publicação | "in production: <path>: main at <sha12>, tagged <tag>" (`prod:192`) | "promotion done: <tags> at <sha12> (main[ qa])" (`flow.sh:1054-1060`) | difere: textos | none | test_promote_main_and_the_cycle_close (test-caw-work.sh); test_promote_main_of_a_product_change (test-caw-work.sh) |
| I-741 | Branch do PR sai do remoto depois do merge | `flow_pr_leave <src> promote-main/<tag> main` (`prod:194`) | `flow_pr_leave "$root" <pr> main` (`flow.sh:1057`) | igual | test_production_protected_main_goes_through_a_pull_request (test-git-flow.sh) | test_promote_main_protected_goes_through_a_pull_request (test-caw-work.sh) |
| I-742 | Ação `done` (main já taggeada, fechamento pendente) | main local segue o remoto (`flow_permanent_sha`), depois `cycle_close` (`prod:431`, `434`) | — (o fechamento é `down <work>`) | só P | test_production_resumes_after_each_step (test-git-flow.sh) | none |
| I-743 | Ações `reuse` e `skip` | linhas "  <path>: reused <tag> at <sha> (<why>)" e "  <path>: left out (<why>)" (`prod:435-436`) | — | só P | test_production_promotes_the_homologated_candidate (test-git-flow.sh) | none |
| I-744 | Pedidos que chegaram a main | depois da publicação: `promote_requests qa later` e `promote_requests main` → commit em `custom/` "chore(requests): promote <n> requests to main", empurrado; "requests to main: committed in custom/ <sha> ..." e "  request:<name>"; nenhum: "requests to main: none reached (...)"; falha: die 1 "the promotion stands, but its requests could not move to main in custom/ (above): ..." (`prod:448-449`, `aiwp-flow.sh:340-364`) | no `--open`: `index.py reached main --at` e `index.py move`, staged no commit de versão; "requests: <n> moved from qa to main in the version commit: <names>", "requests: none of qa reached main", "requests: request:<n> stays in qa: <why>"; falha: abandona "the requests that reached main could not be moved (above)" (`flow.sh:457-511`, `709`) | difere: P commit próprio em custom/; M dentro do commit de versão | test_production_moves_the_requests_to_main_and_pushes_them (test-git-flow.sh) | test_promote_moves_the_requests_in_the_version_commit (test-caw-work.sh) |
| I-745 | Pedidos de uma promoção a qa interrompida | `promote_requests qa later` primeiro, sem push quando nada move (`prod:448`, `aiwp-flow.sh:338-354`) | — | só P | test_production_moves_the_requests_to_main_and_pushes_them (test-git-flow.sh) | none |
| I-746 | Verificação de fechamento da publicação | `cycle_check` de cada repo (Fechamento do ciclo), com `--branch promote-main/<tag>` quando houve PR; falha: die 1 "the production stands, but the closing check found what is pending (above) in <repos>: settle it, and /promote main again goes on from where it stopped"; "closing check: passed" (`prod:451-457`, `cycle:88`) | `flow_closing <sha> <tags> main`: `flow_close_check "$root" main <sha> --tag <t>=<sha>...`, sem `--branch` do PR; linhas "pending: ", "closing check: passed\|failed", retorna 1 sem die (`flow.sh:926-936`, `1066`) | difere: M só main, sem die e sem conferir que o branch do PR saiu do remoto | test_production_promotes_the_homologated_candidate (test-git-flow.sh) | test_promote_main_and_the_cycle_close (test-caw-work.sh) |
| I-747 | Fim do ciclo de produção no log | `production done run=<RUN_ID>` no log de cada repo do plano (`prod:458-461`) | — | só P | test_production_never_reuses_evidence_of_another_cycle (test-git-flow.sh) | none |
| I-748 | Relatório final | "promotion done"; "  untested, not run (--untested: no suite), never counted passed: ..."; linhas do REPORT ("  <path>: <tag> at <final>") (`prod:462-464`, `cycle:52`) | "next: the cycle close, qa and developer take <tags>: bash tests/caw-work.sh down <work>" (`flow.sh:1067`) | difere: P termina; M aponta o próximo comando | test_production_promotes_the_homologated_candidate (test-git-flow.sh); test_production_needs_the_main_order (test-git-flow.sh) | test_promote_main_and_the_cycle_close (test-caw-work.sh) |
| I-749 | Ordem gasta | `record_promoted main` → `flow_order_note promoted main` ao fim (`prod:465`, `aiwp-flow.sh:241-243`) | não na publicação; ao fim do `down` da produção: `flow_order_note promoted cycle-closed` (`flow.sh:1373`) | difere: M gasta só no fechamento do ciclo | none | test_promote_main_and_the_cycle_close (test-caw-work.sh) |
| I-750 | Código de saída | 0 feito; 1 recusado/parado/fechamento falho; 2 uso (usage `aiwp-flow.sh:172`) | publicação retorna o status de `flow_closing` (0/1); uso 2 (`flow.sh:1061-1069`) | igual | none | none |
| I-751 | Texto de ajuda de main | `aiwp-flow.sh:20-21`, `79-135`; `aiwp-cmds.sh:328-333` | `caw-work.sh:290-335` (partes de main) | difere: conteúdos dos dois fluxos | test_usage (test-aiwp-cmds.sh) | none |
| I-752 | `promote main --plan` sem projeto | fetch de todo repo de `projects/` (`projects_repos`), `flow-projects.py --to main`; com rc 0, `direct_plan` lista os alvos de custom/ depois (`aiwp-flow.sh:372-378`) | — (não há plano só leitura; `--open` cria o clone) | só P | test_custom_promote_refusals_and_the_listing (test-git-flow.sh) | none |
| I-753 | `promote main --plan <projects>` | `flow-promote.py repos` (exit 1), fetch de cada, `flow-production.py plan <args>` (`aiwp-flow.sh:385-389`); exit 1 quando para (usage `aiwp-flow.sh:88`) | — | só P | test_production_promotes_the_homologated_candidate (test-git-flow.sh); test_production_joins_a_main_ahead_of_the_candidate (test-git-flow.sh); test_production_proves_the_documents (test-git-flow.sh) | none |
| I-754 | Posição de `--plan` | só reconhecido como 2º argumento (`aiwp-flow.sh:549`); em outra posição vira "unknown option: --plan" (`prod:372`) | — | só P | none | none |
| I-1418 | Nova execução depois de uma verificação de fechamento que falhou | o repo já fechado volta do plano como `reuse` (`flow-production.py:198-199`), que não entra em `TAGGED`: `cycle_check` não roda de novo para ele; a execução sai "closing check: passed", grava `production done` e gasta a ordem (`prod:433-437`, `452-465`) | `promote main <work> <sha>` de novo: não há nada a empurrar (main e tags já no remoto, `flow_push_or_pr` volta 0) e `flow_closing <sha> <tags> main` roda outra vez (`flow.sh:1053`, `1066`) | difere: P não confere de novo o que falhou; M confere | none | none |
| I-1419 | Resultado de cada suíte | depois de todas as suítes, uma linha por repo: "proof: <path> at <sha12>: passed" ou "proof: <path> at <sha12>: FAILED (exit N)" (`prod:331`, `335`, `340`) | — | só P | test_production_promotes_the_homologated_candidate (test-git-flow.sh) | none |

### 1.27 Fechamento do ciclo

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-755 | Quando roda | automático na mesma `promote main`, por repo de `TAGGED`, depois de todas as publicações (`prod:439-444`) | comando separado `down <work>` sobre o clone da produção (`flow.sh:1347-1417`), indicado pela linha "next:" (`flow.sh:1067`) | difere: P no mesmo comando; M em outro | test_production_promotes_the_homologated_candidate (test-git-flow.sh) | test_promote_main_and_the_cycle_close (test-caw-work.sh) |
| I-756 | Ordem do fechamento | sob a mesma ordem de `/promote main` | `flow_require_order promote main` para `caw.flow=promote-main` (`flow.sh:1361-1362`) | difere: M pede a ordem de novo | none | test_promote_main_and_the_cycle_close (test-caw-work.sh) |
| I-757 | Argumentos de `down` | — | `down <work> [--accept-terms]`; `--help`; `caw_common.py work-name`; outro: die 2 "usage: down <work> [--accept-terms]" (`flow.sh:1348-1355`) | só M | none | none |
| I-758 | Origem reconhecida | — | `.work/clones/<work>/<clone_dir>` inexistente: die 1 "not found: .work/clones/<work>/<clone_dir> (the fix or the production the way down comes from)"; tipo por `caw.flow` (ou `git-flow.py type` do branch); outro: die 1 ".work/clones/<work> is no fix of qa or main nor a production: nothing goes down from it" (`flow.sh:1358-1365`) | só M | none | none |
| I-759 | Lock do fechamento | o lock da produção (`promote-main`), tomado no início de `promote main` (`prod:385-390`) | o mesmo lock do repositório (`.work/merges/<chave da raiz>/.lock`) tomado de novo por `down`: `flow_lock "$root" "$root" down down-<work>`, log `down-<work>.log` (`flow.sh:1366`) | difere: M toma o lock de novo em outro comando, com log próprio | test_production_promotes_the_homologated_candidate (test-git-flow.sh) | test_promote_main_and_the_cycle_close (test-caw-work.sh) |
| I-760 | Leitura do remoto | `flow_permanent_sha` de qa e developer; falha: die 1 "the remote of <path> cannot be read: the cycle close of <tag> waits; /promote main again goes on from here" (`cycle:27-29`) | `fetch_root` (die "could not fetch origin at the root"); `way_down_pending` (die "the remote cannot be read: whether a way down is pending is unknown") (`flow.sh:1368-1370`) | difere: textos e mecanismo | none | none |
| I-761 | Commit final de referência | `refs/tags/<tag>^{commit}` (`cycle:25`) | pares pendentes de `way_down_pending`, main primeiro (`flow.sh:1382-1384`) | difere: P pela tag; M pelos ramos | none | none |
| I-762 | Ramo que já contém o commit | mantido como está (`close_branch`, `cycle:62-63`) | par não pendente: nada (`flow.sh:1371`) | igual | test_production_cycle_close_keeps_a_branch_already_closed (test-git-flow.sh) | test_promote_main_and_the_cycle_close (test-caw-work.sh) |
| I-763 | Avanço rápido | ramo contido no commit: vai a ele (`cycle:64-65`), mas o developer só quando o topo está também no qa de antes (`kept`, o 10º argumento de `close_branch`, `cycle:32`, `61`); qa e developer no mesmo push | `down_publish <up> <lower> fix-<upper>-<sha12>/<slug>`; log `down done "upper= lower= sha="`; "way down: <lower> fast-forwarded to <upper> (<sha12>)" (`flow.sh:1392-1406`) | difere: M um push por passo; P não avança o developer que o qa de antes não guarda | test_production_promotes_the_homologated_candidate (test-git-flow.sh) | test_promote_moves_the_requests_in_the_version_commit (test-caw-work.sh) |
| I-764 | Ramo divergente | commit de fechamento por plumbing "chore(release): close <tag>" + trailer, pais o topo e o commit, árvore do próprio topo com `flow-production.py files --mode close --published <final> [--map]` (e lockfiles); stderr "cycle close: <path>: <branch> gets a close commit of <tag> (it holds commits <short> lacks)", ou, num developer de join, "cycle close: <path>: <branch> gets a close commit of <tag> (a join holds its commits without their code)" (`cycle:66-73`, `prod:104-127`) | clone de descida `.work/clones/<work>-to-<lower>/` no branch `fix-<upper>-<sha12>/<slug>`, `git merge --no-ff -m "Merge <upper> <sha12> into <lower>: the way down"` (`flow.sh:1795-1827`) | difere: P sem merge de três vias; M merge real | test_production_promotes_the_homologated_candidate (test-git-flow.sh) | test_promote_main_and_the_cycle_close (test-caw-work.sh) |
| I-765 | Seções do changelog no fechamento | seções candidatas viram [X.Y.Z] com exatamente as entradas publicadas, as posteriores voltam a Unreleased; referências finais; tabela de versões do repo raiz (Python, `cycle:7-16`) | resultado do merge; conflito adaptado pela sessão (`flow.sh:1820-1825`) | difere: P determinístico; M pelo merge | test_production_promotes_the_homologated_candidate (test-git-flow.sh) | test_down_stops_on_a_conflict (test-caw-work.sh) |
| I-766 | Conflito | impossível (plumbing) | "conflict: <files>" e "next: adapt each file in .work/clones/<dwork>/<clone_dir> keeping the fix and the newer work of <lower> ..."; retorno 11 → exit 1 (`flow.sh:1820-1826`, `1411-1415`) | só M | none | test_down_stops_on_a_conflict (test-caw-work.sh) |
| I-767 | Merge limpo | — | "merged: <upper> <sha12> into <dbranch>, pushed by the clone's hooks"; numa produção "next: bash tests/caw-work.sh down <work> publishes it: a clean merge carries commits already proven, no proof"; retorno 10 → exit 0 (`flow.sh:1827`, `1833-1834`, `1839`, `1413`) | só M | none | test_promote_main_and_the_cycle_close (test-caw-work.sh) |
| I-768 | Verificação do índice após o merge | — | `index_check_changed` falha: "next: the index check failed after the merge (above): a person, never the model, fixes the index ..." retorno 11 (`flow.sh:1829-1832`) | só M | none | none |
| I-769 | Publicação do clone de descida | — | checa nada pendente, branch empurrado, contém o topo, commits próprios, `lower` contido, índice; prova (`down_prove`), varredura de termos, traz à raiz, `down_publish`, apaga o branch remoto; "way down: <lower> at <sha12> (merged <upper> <up12>); close it once it is done: ..." (`flow.sh:1767-1793`) | só M | none | test_promote_main_and_the_cycle_close (test-caw-work.sh); test_down_stops_on_a_conflict (test-caw-work.sh) |
| I-770 | Prova da descida | — | limpo: "proof: a clean merge of <lower> and <sha12>: commits already proven, no proof" (remove `caw.proof`); adaptado: plano validações + áreas, gravado em `caw.proof`, exige passe registrado (`flow.sh:1848-1885`) | só M | none | test_promote_main_and_the_cycle_close (test-caw-work.sh); test_down_stops_on_a_conflict (test-caw-work.sh) |
| I-771 | Push do fechamento | um push atômico de qa e developer (`cycle:34-43`) | por passo: developer por `flow_publish`; qa por `flow_publish_or_pr` com PR `bugfix-qa/<step>` "Way down: <step> into qa" (`flow.sh:1459-1679`) | difere: atômico único vs passos | test_production_resumes_after_each_step (test-git-flow.sh) | test_promote_main_and_the_cycle_close (test-caw-work.sh) |
| I-772 | Remoto sem push atômico no fechamento | o fechamento vai uma ref por vez (I-1479); parado no meio: die 1 "the remote of <path> takes no atomic push, and the cycle close of <tag> one ref at a time stopped halfway (above: what is on the remote already); main stands; tell the human, then /promote main again pushes the rest" (`cycle:40`) | via `flow_publish`/`flow_publish_or_pr` (textos de I-734) | difere: textos | none | none |
| I-773 | qa ou developer protegidos | die 1 "the remote of <path> refused the cycle close of <tag> (<refs>; a protected qa or developer?): main stands; tell the human, then /promote main again goes on from here" (`cycle:41`) | qa: PR `bugfix-qa/<step>`; developer: recusa de `flow_publish` | difere: M abre PR para qa | test_production_resumes_after_each_step (test-git-flow.sh); test_production_cycle_close_keeps_a_branch_already_closed (test-git-flow.sh) | none |
| I-774 | Commit de fechamento não feito | die 1 "the cycle close of <tag> in qa\|developer of <path> could not be made (above); main stands: settle it, then /promote main again" (`cycle:30-33`) | — | só P | none | none |
| I-775 | Refs locais seguem | `flow_local_destination` de qa e developer (`cycle:44-45`) | `flow_publish`/`flow_publish_or_pr` movem os locais (`flow.sh:865-868`, `901-906`) | igual | none | none |
| I-776 | Mensagens do fechamento | "cycle closed: <path>: <tag> (already closed, nothing changed)" ou "cycle closed: <path>: <tag>: qa at X, developer at Y" + log `cycle done "tag= qa= developer="` (`cycle:46-51`) | "cycle closed" ao terminar (`flow.sh:1373`) | difere: P por repo; M uma linha | none | test_promote_main_and_the_cycle_close (test-caw-work.sh) |
| I-777 | Registro interno | `REPORT` e `CLOSED` (`<path>\|<tag>\|<final>\|<qa>\|<dev>`) (`cycle:52-53`) | — | só P | none | none |
| I-778 | Verificação de fechamento do ciclo | `cycle_check`: main no final com `--tag <tag>=<final>` (e `--branch promote-main/<tag>` quando houve PR), qa, developer `--down`; "pending: <path>: ..."; log `close passed\|failed` (`cycle:80-97`) | `flow_close_check "$root" developer <origin/developer> --down \|\| return 1` (`flow.sh:1372`) | difere: M só developer | test_production_promotes_the_homologated_candidate (test-git-flow.sh) | test_promote_main_and_the_cycle_close (test-caw-work.sh) |
| I-779 | Segunda execução não muda nada | sim (plano `reuse`; nenhum ref nem arquivo muda) | sim, com nova ordem: "cycle closed", developer igual; sem nova ordem recusa ("already ended") | igual | test_production_promotes_the_homologated_candidate (test-git-flow.sh) | test_promote_main_and_the_cycle_close (test-caw-work.sh) |
| I-780 | Slug dos branches de descida da produção | — | `close-<1ª tag de caw.tag com . → ->`, removendo todo `v` (`flow.sh:1443-1449`); só `vm` vira `close-m0-2-0` | só M | none | none |
| I-781 | Registros de migração | — | pulados para `promote-main` (`flow.sh:1771`, `1818`, `1828`) | só M | none | none |
| I-782 | Branches de descida já fundidos saem do remoto | — | `down_leave_merged`: `flow_pr_leave_all` e o branch de cada clone `<work>-to-<lower>` já contido (`flow.sh:1684-1696`) | só M | none | none |
| I-1420 | `down` de uma produção ainda não publicada | impossível: o fechamento só roda depois da publicação, no mesmo `promote main` (`prod:439-444`) | `down <work>` lê só `caw.flow=promote-main` do clone (`flow.sh:1360-1362`) e não confere que main tem as tags de `caw.tag`; sem par pendente (o estado normal logo depois de `promote main --open`), sai "cycle closed" e grava `promoted cycle-closed` na ordem (`flow.sh:1371-1373`); depois disso a publicação `promote main <work> <sha>` é recusada com "the last /promote already ended in a promotion" (`lib/flow-order.sh:73`) | só M | none | none |
| I-1421 | Fechamento que precisa regenerar lockfiles sem `--lock` | o commit de fechamento passa por `flow_commit` no modo close, que chama `regenerate_locks` quando `files` lista lockfiles (`prod:122-124`); sem `--lock` do repo: "error: <path> has lockfiles to regenerate (<files>): --lock <path>=<command>; nothing moved" e depois die 1 "the cycle close of <tag> in qa\|developer of <path> could not be made (above); main stands: settle it, then /promote main again" (`prod:62-65`, `cycle:30-33`); a checagem prévia de `--lock` (`prod:399-402`) só olha a coluna `lock` do plano, que só se preenche para `promote`/`join` (`flow-production.py:301-302`), e nunca para `done` ou `tag` | — | só P | none | none |
| I-1422 | Fechamento num repo sem remoto | sem push: só `flow_local_destination` de qa e developer; mensagem "cycle closed" e log `cycle done` como com remoto (`cycle:36`, `44-51`) | — (a raiz exige origin, `flow.sh:72`) | só P | none | none |

### 1.28 Prova de documentos e revisão final

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-783 | Quando roda | em `prove_all`, depois das suítes, para cada repo `promote\|join` (`prod:251-253`, `345`) | na publicação, antes do push, só sem PR fundido (`flow.sh:1038`) | difere: momento | test_production_proves_the_documents (test-git-flow.sh) | test_promote_main_of_a_product_change (test-caw-work.sh) |
| I-784 | Início do intervalo | `main` da linha do plano; `--from` omitido quando `-` (`prod:263-264`) | `refs/remotes/origin/main` do clone (`flow.sh:946`) | difere: fonte do início | none | none |
| I-785 | Linha de abertura | "documents: <path> at <sha12>: their place and references, scripts/flow-docs.py check" (`prod:266`) | "documents: main <from12> to <sha12>: their place and references (workspace/scripts/flow-docs.py check)" (`flow.sh:947`) | difere: textos | test_production_proves_the_documents (test-git-flow.sh) | test_promote_the_maintenance_alone (test-caw-work.sh) |
| I-786 | Lugar e referências | `flow-docs.py check --repo --to [--from]`; saída sem linhas `document:`, recuo de 2 espaços (`prod:267-268`) | `flow-docs.py check --repo <clone> --from --to`, mesmo filtro e recuo (`flow.sh:948-949`) | igual | test_production_proves_the_documents (test-git-flow.sh) | test_promote_main_of_a_product_change (test-caw-work.sh) |
| I-787 | Lista dos documentos | `flow-docs.py list`; falha conta como achado (`prod:269`) | igual (`flow.sh:950`) | igual | test_production_proves_the_documents (test-git-flow.sh) | test_promote_main_proves_the_standard_of_root_documents (test-caw-work.sh) |
| I-788 | Onde o padrão é julgado | worktree do commit de versão (`.work/release-tests/<repo>/`), lista em `$SCRATCH/documents.list`, `scripts/validate.sh --path <rel> --only markdown --files <list> --verbose`; vale a config markdownlint do repo (`prod:270-277`) | cópia de cada documento por `git show` em `$root/workspace/tmp/caw-documents.XXXXXX/`, `workspace/scripts/validate.sh --path tmp/<dir> --only markdown --files <dir>.list --verbose` (`flow.sh:964-982`) | difere: worktree vs cópia sob workspace/tmp | test_production_proves_the_documents (test-git-flow.sh) | test_promote_main_proves_the_standard_of_root_documents (test-caw-work.sh) |
| I-789 | Linha do padrão | "documents: <path>: their standard, scripts/validate.sh --only markdown on N file(s) (the repo's own markdownlint config when it has one)" (`prod:275`) | "documents: their standard, workspace/scripts/validate.sh --only markdown on N file(s)" (`flow.sh:952`) | difere: textos | none | test_promote_main_proves_the_standard_of_root_documents (test-caw-work.sh) |
| I-790 | Padrão aprovado | "  standard: passed" (`prod:279`) | "  standard: passed" (`flow.sh:983`) | igual | none | none |
| I-791 | Padrão reprovado | `flow-docs.py standard --repo --to [--from] --at <rel> --output <lint>`, linhas recuadas (`prod:280-283`) | `flow-docs.py standard --repo --from --to --at --output`, com o prefixo `<at>/` removido e recuo (`flow.sh:984-988`) | difere: M remove o prefixo da cópia | test_production_proves_the_documents (test-git-flow.sh); test_production_documents_judge_only_what_the_promotion_wrote (test-git-flow.sh) | test_promote_main_proves_the_standard_of_root_documents (test-caw-work.sh) |
| I-792 | Só bloqueia o que a promoção escreveu | dívida antiga dita como "pre-existing", não julgada (Python) | igual (mesmo Python) | igual | test_production_documents_judge_only_what_the_promotion_wrote (test-git-flow.sh) | test_promote_main_proves_the_standard_of_root_documents (test-caw-work.sh) |
| I-793 | Worktree não criada | die 1 "the worktree of <path> for the standard of its documents could not be made; nothing moved" (`prod:271`) | — | só P | none | none |
| I-794 | Cópia não criada ou documento ilegível | — | "  the copy of the documents under workspace/tmp/ could not be made"; "  <p> could not be read at <sha12>" (`flow.sh:966-978`) | só M | none | none |
| I-795 | Limpeza | `remove_worktree` (`prod:284`) | `rm -rf` da pasta, da lista e do lint (`flow.sh:990`) | difere: o que se remove | test_production_proves_the_documents (test-git-flow.sh) | test_promote_main_proves_the_standard_of_root_documents (test-caw-work.sh) |
| I-796 | Resultado por repo e log | "documents: <path> at <sha12>: passed\|FAILED (above)"; log `documents done\|failed "key= result= run= sha="`; `DOCS_FAILED` (`prod:286-293`) | — | só P | test_production_proves_the_documents (test-git-flow.sh) | none |
| I-797 | Reuso da prova de documentos | chave repo + "documents from=<main>" + composição: "documents: <path> at <sha12>: passed, reused from run R of this promotion (the same documents, start and composition)" (`prod:257-262`) | — | só P | test_production_promotes_the_homologated_candidate (test-git-flow.sh); test_production_never_reuses_evidence_of_another_cycle (test-git-flow.sh) | none |
| I-798 | Parada por achado | die 1 "the documents of <repos> have findings (above); nothing moved on main and nothing is tagged: fix it by /bugfix qa (a new candidate of qa), then /promote main again, on that candidate" (junto com suítes, `prod:346-349`) | die 1 "the documents of the production have findings (above); nothing moved on main and nothing is tagged: fix it by /caw-bugfix qa (a new candidate of qa), then /caw-promote main again, on that candidate" (`flow.sh:955`) | difere: textos e comandos | test_production_proves_the_documents (test-git-flow.sh) | test_promote_main_of_a_product_change (test-caw-work.sh); test_promote_main_proves_the_standard_of_root_documents (test-caw-work.sh) |
| I-799 | Revisão final da produção | não executada pelo script (fica com a skill `/promote main`) | não executada pelo script (fica com a skill `/caw-promote main`) | igual | none | none |

### 1.29 Promoção direta (custom/)

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-800 | Classificação dos alvos | `direct_targets`: cada argumento não opção por `git-flow.py kind` (`flow_cli`), pulando o valor de `--test/--lock/--rc/--untested/--major` (`direct:19-36`, `flow-merge.sh:11-13`) | — | só P | test_custom_promote_refusals_and_the_listing (test-git-flow.sh) | none |
| I-801 | Projeto e alvo de custom/ juntos | die 2 "promote main takes the projects of projects/ or the repositories of custom/ (custom, custom/pocs/<name>, custom/tools/<name>), never both in one call: ..." (`direct:32-34`) | — | só P | test_custom_promote_refusals_and_the_listing (test-git-flow.sh) | none |
| I-802 | `promote qa <alvo>` | die 2 "a repository of custom/ has no qa: it goes from developer straight to main by /promote main (promote main <target>)" (`aiwp-flow.sh:553`) | — | só P | test_custom_promote_refusals_and_the_listing (test-git-flow.sh) | none |
| I-803 | `promote qa --plan <alvo>` | die 2 "a repository of custom/ has no qa: it goes from developer straight to main, promote main --plan <args>" (`aiwp-flow.sh:380-381`) | — | só P | none | none |
| I-804 | `promote main --plan <alvos>` | `direct_plan`: `flow-direct.py targets` (exit com o código dele), fetch de cada, `flow-direct.py plan <alvos>` (`direct:203-214`) | — | só P | test_custom_promote_main_custom_gives_a_final_tag_and_no_rc (test-git-flow.sh) | none |
| I-805 | Listagem sem alvo | depois dos projetos: `flow-direct.py plan --all`; nada sem alvos (`direct:209-211`, `aiwp-flow.sh:377`) | — | só P | test_custom_promote_refusals_and_the_listing (test-git-flow.sh) | none |
| I-806 | `--major <alvo>` | aceito, repassado como `--major <alvo>`; sem valor: die 2 "--major needs a target" (`direct:110-114`) | — | só P | none | none |
| I-807 | Opções de projeto num alvo | `--test/--lock/--rc/--untested`: die 2 "$1: a repository of custom/ is promoted from developer straight to main, with no candidate and no suite of a project: promote main <target> [--major <target>]" (`direct:115`) | — | só P | test_custom_promote_refusals_and_the_listing (test-git-flow.sh) | none |
| I-808 | Opção desconhecida | die 2 "unknown option: $1" (`direct:116`) | — | só P | none | none |
| I-809 | Ordem de main | `require_promote_order main` (`direct:121`) | — | só P | test_custom_promote_main_custom_gives_a_final_tag_and_no_rc (test-git-flow.sh) | none |
| I-810 | Preparação | `trap cleanup EXIT`, SCRATCH, `DATE` UTC, `flow-direct.py targets <alvos>` (exit com o código dele) (`direct:122-125`) | — | só P | none | none |
| I-811 | Lock e fetch | `flow_lock ... "promote main" promote-main` por alvo (exit 1), `fetch_repo` (`direct:127-135`) | — | só P | none | none |
| I-812 | Plano | `flow-direct.py plan --tsv --date [--major ...] <alvos>`; falha: die 1 "the promotion stops before anything changes (above); settle it and run /promote main again" (`direct:136-138`) | — | só P | test_custom_promote_refusals_and_the_listing (test-git-flow.sh) | none |
| I-813 | Commit de versão do alvo | `flow-direct.py changelog --repo --rev --version --date` → CHANGELOG.md; `commit-tree -p <developer>` "chore(release): <tag>" + trailer; log `version done`; "version: <path>: <tag>, commit X on developer Y" (stderr) (`direct:40-57`) | — | só P | test_custom_promote_main_custom_gives_a_final_tag_and_no_rc (test-git-flow.sh); test_custom_promote_main_a_poc_resumes_after_a_refused_push (test-git-flow.sh) | none |
| I-814 | Retomada do commit de versão | `logged_sha`: "version: <path>: <tag>, commit X made before this run (its log)" (`direct:42-47`) | — | só P | test_custom_promote_main_a_poc_resumes_after_a_refused_push (test-git-flow.sh) | none |
| I-815 | Commit de versão não feito | die 1 "the version commit of <tag> could not be made in <path> (above); nothing moved" (`direct:148-149`) | — | só P | none | none |
| I-816 | Verificação da tag | `tag_check ... "nothing moved" \|\| exit 1`; objeto da tag ou die 1 "the tag object of <tag> could not be made in <path>; nothing moved" (`direct:64-69`) | — | só P | none | none |
| I-817 | Refs empurrados | `promote`: developer e depois main; `push`: main; tag quando o remoto não tem; um push atômico, ou uma ref por vez sem ele (`direct:70-78`) | — | só P | test_custom_promote_main_custom_gives_a_final_tag_and_no_rc (test-git-flow.sh); test_custom_promote_main_no_atomic_push_resumes_halfway (test-git-flow.sh) | none |
| I-818 | Push recusado | rc 3: die 1 "the remote of <path> takes no atomic push, and the push one ref at a time stopped halfway (above: what is on the remote already); tell the human: /promote main again pushes the rest"; outro: die 1 "the remote of <path> refused the push of <refs> (a protected main or developer?): nothing moved and nothing is tagged; tell the human (...)"; sem rota de PR (`direct:79-83`) | — | só P | test_custom_promote_main_a_poc_resumes_after_a_refused_push (test-git-flow.sh); test_custom_promote_main_no_atomic_push_resumes_halfway (test-git-flow.sh) | none |
| I-819 | Sem remoto | main e developer locais; falha: die 1 "main of <path> could not move (above)" / "developer of <path> could not move (above)" (`direct:87-90`) | — | só P | none | none |
| I-820 | Refs locais, tag e log | developer e main locais seguem; log `pushed`, `tagged`; tag local ou "attention: <tag> is on the remote, but the local tag of <path> could not be made: ..." (`direct:85-95`) | — | só P | test_custom_promote_main_custom_gives_a_final_tag_and_no_rc (test-git-flow.sh) | none |
| I-821 | Linha da publicação | `done`: "already in production: <path>: main and developer at X, tagged T; nothing pushed"; senão "in production: <path>: main and developer at X, tagged T" (`direct:96-100`) | — | só P | test_custom_promote_main_custom_gives_a_final_tag_and_no_rc (test-git-flow.sh) | none |
| I-822 | Alvo deixado de fora | "  <path>: left out (<why>)" (`direct:165`) | — | só P | none | none |
| I-823 | Cópia de main de custom/ | `bash scripts/custom-repos.sh _main-copy <sha>`; falha: "attention: the copy of main of custom/ the stacks start from still holds the old main: bash scripts/aiwp-cmds.sh custom-main --refresh" (`direct:171-176`) | — | só P | test_custom_promote_main_custom_gives_a_final_tag_and_no_rc (test-git-flow.sh) | none |
| I-824 | Pedidos dev → main | `promote_requests main` (pedidos só de custom/) (`direct:181`) | — | só P | test_custom_promote_main_a_poc_moves_its_requests_to_main (test-git-flow.sh) | none |
| I-825 | Verificação de fechamento e fim | main e developer no commit, `--tag <tag>=<sha>`; "pending: <path>: ..."; log `close`; die 1 "the promotion stands, but the closing check found ..."; "closing check: passed", "promotion done", REPORT, `record_promoted main` (`direct:182-198`) | — | só P | test_custom_promote_main_custom_gives_a_final_tag_and_no_rc (test-git-flow.sh); test_custom_promote_main_a_poc_moves_its_requests_to_main (test-git-flow.sh) | none |
| I-826 | Texto de ajuda da promoção direta | `aiwp-flow.sh:22`, `136-170`; `aiwp-cmds.sh:334-337` | — | só P | none | none |
| I-1423 | Alvo com barra final | aceito: `git-flow.py kind` e `flow-direct.py targets` tiram a `/` final (`git-flow.py:248`, `flow-direct.py:114`) | — | só P | test_custom_promote_main_a_poc_resumes_after_a_refused_push (test-git-flow.sh) | none |

### 1.30 bugfix

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-827 | Despacho do comando | `aiwp-cmds.sh:2774` faz `exec bash scripts/aiwp-flow.sh bugfix ...`; `aiwp-flow.sh:565-577` despacha `plan`, `publish`, `down`, `analyze`, `regularize`, `migration`, `--help\|-h\|help` | `caw-work.sh:2934` chama `cmd_bugfix` (`flow.sh:1074`): forma `bugfix <work> --version` ou `bugfix <work> <tags>...`; `regularize` é comando de topo (`caw-work.sh:2936`, `cmd_regularize`, `flow.sh:1623`) | difere: P por subcomandos; M por forma do 2º argumento e `regularize` de topo | test_usage (test-aiwp-cmds.sh) | test_bugfix_qa (test-caw-work.sh) |
| I-828 | Carga das bibliotecas do fluxo | `aiwp-flow.sh:181-190`: 15 libs de `scripts/lib/` (inclui `flow-bugfix.sh`, `flow-down.sh`); falta: `error: scripts/lib/<lib> not found`, exit 2; `flow-migration.sh` carregada sob demanda | `flow_libs` `flow.sh:23-33`: 7 libs do produto (merge, lock, tag, commit, close, order, pr), sem `flow-bugfix.sh`/`flow-down.sh`; falta: `die 1 "workspace/scripts/lib/<lib> not found"`; `trap flow_unlock EXIT` | difere: M não carrega flow-bugfix/flow-down; código de saída 2 vs 1 | none | none |
| I-829 | Sem subcomando ou subcomando desconhecido | `aiwp-flow.sh:576`: `die 2 "usage: bugfix plan\|publish\|down\|analyze\|migration <work> ..., bugfix regularize <repo> <upper> <lower> (bugfix --help)"` | `flow.sh:1080`: menos de 2 args, `die 2 "usage: bugfix <work> --version \| bugfix <work> <tag>... [--accept-terms]"` | difere: texto e forma | none | none |
| I-830 | Ajuda do comando | `bugfix --help\|-h\|help` imprime `bugfix_usage` (`lib/flow-bugfix.sh:22-167`), exit 0 | `bugfix --help\|-h` imprime o usage inteiro de caw-work (`flow.sh:1075`; texto do bugfix `caw-work.sh:339-370`) | difere: P ajuda própria do bugfix; M usage geral | none | none |
| I-831 | Linhas do bugfix no usage geral | `aiwp-cmds.sh:338-349`: `plan`, `publish`, `down`, `analyze`, `regularize`; sob `/bugfix --merge` da pessoa, depois da fase 1 do gate e de uma revisão de todos os clones; o próximo patch (`X.Y.(Z+1)-rc.1` em qa, `X.Y.(Z+1)` em main); a descida com nova candidata em qa e `down/<tag>` em developer, sem revisão; as works a fechar no `fix done` (`close: <work>`, `_close-check`); `migration` | `caw-work.sh:339-370` (`--version` sob `/caw-bugfix --merge [<work>]`, `<tags> [--accept-terms]`) | difere: comandos diferentes | test_usage (test-aiwp-cmds.sh) | none |
| I-832 | Validação de `<work>` | `fix_read` `lib/flow-bugfix.sh:207`: regex local `^[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9]+(-[a-z0-9]+)*$`, `die 2 "<work> must be <yyyy-mm-dd>-<kebab-slug>: $work"` | `clone_path` `caw-work.sh:622-633`: `is_work_name` (regra do produto via `caw_common.py work-name`), mesmo texto, exit 2; aceita `<work>/<clone>` (`<clone> must be a folder name...`, exit 2); `not found: .work/clones/<work>/<name>` e `not a clone made by open: ...`, exit 1 | difere: M aceita `<work>/<clone>` e pede a regra ao produto | none | none |
| I-833 | Leitura do fix de um work | `fix_read` `lib/flow-bugfix.sh:200-235`: registro `.work/merges/.fixes/<work>` (se existir) + cada `.work/clones/<work>/*/` com `.git`, `aiwp.branch`, tipo por `flow_cli type`, destino por `flow_cli destination` (I-1454), `aiwp.source`; um repo aberto depois no mesmo work, no mesmo branch, entra no fix | um clone fixo `.work/clones/<work>/claude-cli-agents-workspace`, `caw.branch` (`clone_branch`), tipo por `flow type` e destino por `flow destination` (`flow.sh:1085-1091`, I-1454) | difere: P vários repos e registro; M um repo | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh); test_bugfix_two_repos_joined_later_complete_on_a_rerun (test-git-flow.sh) | test_bugfix_qa (test-caw-work.sh) |
| I-1454 | Destino do fix lido da tabela do fluxo | `fix_read` `lib/flow-bugfix.sh:220-223`: `fix-qa`/`fix-main` → `flow_cli destination <branch>` (`git-flow.py destination`); falha: `die 1 "the destination of $branch could not be read (python3 -I scripts/git-flow.py destination)"` | `cmd_bugfix` (`flow.sh:1089`): `flow destination <branch>`; falha: `die 1 "the destination of $branch could not be read (python3 -I workspace/scripts/git-flow.py destination)"` | difere: só o caminho do programa na mensagem | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh) | test_bugfix_qa (test-caw-work.sh); test_bugfix_main_and_its_way_down (test-caw-work.sh) |
| I-834 | Recusa de clone que não é fix de qa/main | `lib/flow-bugfix.sh:224`: `die 1 ".work/clones/$work/<clone> is on $branch, not on a fix of qa or main (fix-qa/<slug>, fix-main/<slug>): /bugfix publishes only those"` | `flow.sh:1090`: `die 1 "$branch is no fix of qa or main (fix-qa/<slug>, fix-main/<slug>): /caw-merge takes it"` | difere: texto | none | none |
| I-835 | Recusa de repo fora de `projects/` | `lib/flow-bugfix.sh:227-230`: `die 1 "... is a clone of <nome>, outside projects/: /bugfix fixes repos of projects/ only"` | — | só P | none | none |
| I-836 | Um único branch de fix por work | `fix_add` `lib/flow-bugfix.sh:187-189`: `die 1 "the fix of $FIX_WORK is $FIX_BRANCH, and $path is on $branch: one fix per work, on one branch"` | — (um clone) | só P | none | none |
| I-837 | Work sem clone de fix | `lib/flow-bugfix.sh:233-234`: `die 1 "no fix in .work/clones/$work: open its clones first (bash scripts/aiwp-cmds.sh open $work <repo>... --branch fix-qa/<slug> or fix-main/<slug>)"` | `clone_path`: `die 1 "not found: .work/clones/<work>/claude-cli-agents-workspace"` (`caw-work.sh:630`) | difere: texto | none | none |
| I-838 | Ordem de publicação por dependência | `fix_order_read`/`fix_order` (`lib/flow-bugfix.sh:477-488`, `239-249`): `python3 -I scripts/flow-bugfix.py order --root <root> <paths>...`; falha: exit 1 | — (um repo) | só P | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh) | none |
| I-839 | Registro do fix `.work/merges/.fixes/<work>` | `fix_order` `lib/flow-bugfix.sh:250-254`: escrito uma vez, `<projects/path>\t<branch>\t<qa\|main>` por repo; `die 1 "could not create ..."` / `"could not write ..."` | — (estado no clone: `caw.tag`, `caw.proof`) | só P | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh) | none |
| I-840 | `bugfix plan <work>`: argumentos | `cmd_bugfix_plan` `lib/flow-bugfix.sh:425`: `$# -ne 1`, `die 2 "usage: bugfix plan <work>"` | — (não há plan; o mais próximo é `bugfix <work> --version`) | só P | none | none |
| I-841 | plan: só leitura, sem ordem e sem trava | `lib/flow-bugfix.sh:423-453`: nenhuma chamada a `flow_order_require` nem `flow_lock` | — | só P | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh) | none |
| I-842 | plan: lacunas da migração antes | `lib/flow-bugfix.sh:428`: `fix_migration_lib` e `migration_gaps "$root" "$FIX_WORK"` | — | só P | test_bugfix_migration_gaps_never_block_the_publication (test-git-flow.sh); test_bugfix_migration_no_record_goes_down_by_the_code (test-git-flow.sh) | none |
| I-843 | plan: fetch de cada repo | `fetch_repo` (`aiwp-flow.sh:260-265`): `timeout 120 git fetch -q --tags origin`; falha: `die 1 "could not fetch the branches and tags of <repo>: <err>; nothing changed"`; sem remoto: nada | — | só P | none | none |
| I-844 | plan: repo já publicado | `lib/flow-bugfix.sh:434-438`: `"<path>: published <tag> at <sha12> on <target>"` e `down_plan` (`lib/flow-down.sh:90-99`): `"  way down: done"` ou `"  way down: next <upper> -> <lower>, <branch> carrying <sha12>"` | — | só P | test_adoption_main_ahead_of_developer_is_a_pending_way_down (test-git-flow.sh) | none |
| I-845 | plan: gate fase 1 ainda não passou | `lib/flow-bugfix.sh:440-443`: sem `.gate-<clone>`: `"<path>: to publish on <target> after the gate's phase 1 (not passed yet)"` | — | só P | none | none |
| I-846 | plan: versão prevista ou STOP | `lib/flow-bugfix.sh:446-451`: `python3 -I scripts/flow-bugfix.py version --repo <src> --rev <sha> --target <qa\|main>`; recusa: `"<path>: STOP: <motivo>"`; ok: `"<path>: publish <tag> on <target> from <sha12> (<mensagem da tag>); then its way down"`, a mensagem `"<tag>: a patch of <versão anterior>"` (ex.: `publish v1.1.1-rc.1 on qa ... (v1.1.1-rc.1: a patch of v1.1.0-rc.1)`) | — | só P | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh); test_bugfix_migration_gaps_never_block_the_publication (test-git-flow.sh); test_bugfix_qa_fix_numbers_each_repo_from_its_qa (test-git-flow.sh) | none |
| I-847 | Opção `--test <repo>=<command>` | `cmd_bugfix_publish` `lib/flow-bugfix.sh:496-499`: exige `?*=?*`, senão `die 2 "--test needs <repo>=<command>"`; repetível; `test_of` (`aiwp-flow.sh:393-401`) usa a primeira do repo, chave `projects/<path>` (`repo_key`) | — (a prova é o razão de `run`, `proof_require`) | só P | test_bugfix_qa_makes_a_new_candidate_and_goes_down (test-git-flow.sh); test_bugfix_resumes_after_each_step (test-git-flow.sh) | none |
| I-848 | Opção `--untested <repo>` | `lib/flow-bugfix.sh:501-504`: sem valor `die 2 "--untested needs a repo"`; repetível, acumula | — | só P | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh) | none |
| I-849 | Opção desconhecida | `lib/flow-bugfix.sh:506`: `die 2 "unknown option: $1"` | não há: todo argumento após `<work>` que não seja `--version` é tag (validada em I-853) | difere: M não recusa opção, recusa o formato da tag | none | none |
| I-850 | `<work>` repetido ou ausente | `lib/flow-bugfix.sh:508`: `die 2 "bugfix publish takes one <work>"`; `:514`: `die 2 "usage: bugfix publish <work> [--test <repo>=<command>]... [--untested <repo>]..."` | `<work>` é sempre o 1º argumento; tags são `$*` do resto | difere: forma | none | none |
| I-851 | `--accept-terms` | — | `flow.sh:1076-1079`: só como último argumento com `$# >= 3`; `FLOW_ACCEPT_TERMS=1` (os termos que casam ficam aceitos, I-875) | só M | none | test_bugfix_and_down_take_accept_terms (test-caw-work.sh) |
| I-852 | `--version` com argumento a mais (ou com `--accept-terms`) | — | `flow.sh:1081-1082`: `die 2 "usage: bugfix <work> --version \| bugfix <work> <tag>... [--accept-terms]"` | só M | none | test_bugfix_and_down_take_accept_terms (test-caw-work.sh) |
| I-853 | Formato das tags da publicação | — (a tag é calculada) | `flow.sh:1289-1295`: qa aceita `v*-rc.*`/`vm*-rc.*`, main `vX.Y.Z`/`vmX.Y.Z` sem `-rc`; `die 2 "a fix of <dest> publishes candidates vX.Y.Z-rc.N, vmX.Y.Z-rc.N\|finals vX.Y.Z, vmX.Y.Z, not <t>"` | só M | none | test_bugfix_main_and_its_way_down (test-caw-work.sh) |
| I-854 | Tags iguais às do `--version` | — | `flow.sh:1296-1297`: compara com `git config caw.tag`; `die 2 "the tags of this fix are the ones bugfix $work --version printed (<caw.tag> \| none yet), not $tag"` | só M | none | test_bugfix_qa (test-caw-work.sh) |
| I-855 | Ordem do dono para publicar | `lib/flow-bugfix.sh:516`: `flow_order_require "$root" bugfix merge "$FIX_WORK"` (`lib/flow-order.sh:37-84`, ordens em `.history/merge-orders/bugfix/<sessão>`, linha `order<TAB><hora><TAB>merge[<TAB><work>]`), antes da trava; a última `/bugfix qa\|main`: `refused: ... the last /bugfix was for <qa\|main>, which only opens and works the fix; its publication, its way down and its close need the person's /bugfix --merge <work>`; uma `--merge` de outra work: `... the last /bugfix --merge named <outra>, not <work>` | `flow_require_order bugfix merge "$work"` (`flow.sh:1298`, `56-67`): a mesma `flow_order_require` com alvo `merge` e o work; só em sessão (`flow_locks_apply`), raiz das ordens = raiz principal (`caw_common.py main-root`), texto reescrito por `caw_common.py product-commands` (`/caw-bugfix --merge <work>`), exit 1 | difere: raiz das ordens e nomes dos comandos (a mesma regra: a `--merge` da work) | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh); test_bugfix_orders_never_mix (test-git-flow.sh); test_bugfix_qa_fix_numbers_each_repo_from_its_qa (test-git-flow.sh) | test_bugfix_main_and_its_way_down (test-caw-work.sh); test_bugfix_qa (test-caw-work.sh) |
| I-856 | Limpeza e pasta temporária | `lib/flow-bugfix.sh:517-518`: `trap cleanup EXIT` (`aiwp-flow.sh:216-224`: worktree, SCRATCH, travas); `SCRATCH=mktemp -d ${TMPDIR:-/tmp}/aiwp-flow.XXXXXX` | `trap flow_unlock EXIT` (`flow.sh:32`); sem SCRATCH | difere: trap cleanup com SCRATCH vs trap flow_unlock sem SCRATCH | none | none |
| I-857 | Lacunas da migração na publicação | `lib/flow-bugfix.sh:520`: `migration_gaps "$root" "$FIX_WORK"` sobre `custom/migration/` | `flow.sh:1305-1308`: `caw_migration_lib`, `caw_migration_at <clone> <clone>`, `migration_gaps` sobre `<clone>/migration/` | difere: local dos registros | test_bugfix_migration_gaps_never_block_the_publication (test-git-flow.sh); test_bugfix_migration_complete_record_prints_no_gap (test-git-flow.sh) | test_migration_fix_of_qa_mixed_way_down (test-caw-work.sh) |
| I-858 | Trava da operação | `lib/flow-bugfix.sh:522-526`: `flow_lock "$root" <src> "bugfix <target>" "$FIX_BRANCH"` por repo (`.work/merges/<repo>/`), guardadas em LOCKS | `flow.sh:1299`: `flow_lock "$root" "$root" "bugfix-$dest" "$branch"` | difere: rótulo; um repo | test_bugfix_way_down_and_merge_lock_are_the_flows (test-git-flow.sh) | none |
| I-859 | Fetch antes de julgar | `lib/flow-bugfix.sh:527`: `fetch_repo` de cada repo (branches e tags) | `flow.sh:1312`: `fetch_origin <clone>` (`git fetch -q --prune origin`); `die 1 "could not fetch origin; nothing moved"` | difere: fetch_repo de cada repo vs fetch_origin do clone | none | none |
| I-860 | Retomada: já publicado pelo log | `fix_state` `lib/flow-bugfix.sh:283-286`: `log_value published sha "destination=<target>"`: estado `published` | — | só P | test_bugfix_resumes_after_each_step (test-git-flow.sh) | none |
| I-861 | Clone do fix ausente antes de publicar | `lib/flow-bugfix.sh:288`: `die 1 "$path: the fix is not published and its clone is gone: open it again (bash scripts/aiwp-cmds.sh open $FIX_WORK <repo> --branch $FIX_BRANCH --resume) and run the gate"` | `clone_path`: `die 1 "not found: ..."` | difere: texto | none | none |
| I-862 | Prova exigida antes de publicar | `lib/flow-bugfix.sh:290-292`: arquivo `.work/clones/<work>/.gate-<clone>` (fase 1 do gate, `<sha> <base>`); senão `die 1 "$path: the gate's phase 1 did not pass for ...: bash scripts/aiwp-cmds.sh gate <work>/<clone> --test \"<the build and the tests: bash scripts/execute-before-commit.sh .work/clones/<work>/<clone> <branch> origin/<qa\|main> names>\" first"` | `proof_require <clone> <work> <sha> <dest>` (`flow.sh:1311`, `269-276`): cada comando de `caw.proof` sem passe no razão do clone vira `"  bash tests/caw-work.sh run <work> -- <cmd>"` (stderr) e `die 1 "no recorded passing proof of <sha12> for the command(s) of its plan above: run each, then this again; nothing moved on <dest>"` | difere: P registro do gate; M razão de provas | test_merge_a_fix_of_qa_or_main_never_enters_through_the_gate (test-git-flow.sh) | test_bugfix_qa (test-caw-work.sh); test_bugfix_main_and_its_way_down (test-caw-work.sh) |
| I-863 | Plano de prova ausente é gravado na publicação | — | `flow.sh:1310`: sem `caw.proof`, grava `fix_plan <dest>` | só M | none | test_bugfix_main_and_its_way_down (test-caw-work.sh) |
| I-864 | Clone limpo e no commit julgado | `lib/flow-bugfix.sh:316-317`: HEAD = sha julgado e `status --porcelain --untracked-files=no` vazio; senão `die 1 "$path: the clone moved or changed after the gate's phase 1: run the gate again; nothing changed"` | `flow.sh:1300`: `status --porcelain` vazio (inclui não rastreados); senão `die 1 "the fix clone has files not committed; nothing moved"` | difere: M conta não rastreados; texto | none | none |
| I-865 | HEAD é o commit de versão | — (P faz o commit de versão, I-872) | `flow.sh:1302-1303`: assunto de HEAD = `chore(release): <tags>`; senão `die 1 "HEAD of the fix is not its version commit \"chore(release): $tag\" (bugfix $work --version); nothing moved"` | só M | none | none |
| I-866 | Destino protegido: estado do pull request | `fix_state` `lib/flow-bugfix.sh:297-308`: `flow_pr_branch bugfix-<target> <tag>`, `flow_pr_sha`, `flow_pr_state`: merged = estado `merged` (tag vai na ponta); waiting: `die 1 "$path: the pull request of $tag ($pr -> <target>) waits for its merge: once the person merges it, the same command tags <target> (on that tree) and goes on; nothing changed"`; outro: `die 1 "... moved since the pull request of $tag ($pr) and does not hold its tree: tell the human; nothing changed"` | `flow_pr_merged_tip` (`flow.sh:1317-1318`, `913-922`): branch do PR pela 1ª tag (`${tag%% *}`); textos com "owner"; `die 1 "the remote cannot be read: $dest is unknown there; nothing moved"` | difere: textos; M nomeia o PR pela primeira tag | test_bugfix_protected_main_and_qa_go_through_pull_requests (test-git-flow.sh) | test_bugfix_main_protected_goes_through_pull_requests (test-caw-work.sh) |
| I-867 | Destino moveu desde o início | `lib/flow-bugfix.sh:309-315`: `flow_merge_state <src> <target> <v ou sha> <base do gate>`; `merged` com versão = estado `pushed`; não `pending`: `die 1 "$path: <target> moved after the gate's phase 1 (it is not at <base12> any more): run the gate again on ...; nothing changed"` | `flow.sh:1321-1322` (sem PR mergeado): `origin/<dest>` tem de ser ancestral do sha; senão `die 1 "$dest moved since the fix started: merge origin/$dest into the clone, then its proof and this again; nothing moved"` | difere: P exige destino parado na base do gate; M aceita destino já mergeado no clone | none | none |
| I-868 | Branch remoto igual ao commit julgado | `lib/flow-bugfix.sh:318-321`: `ls-remote origin refs/heads/<branch>`; diferente: `die 1 "$path: $FIX_BRANCH of the remote is not <sha12>, the commit the gate judged: push it and run the gate again; nothing changed"` | `flow.sh:1313-1314`: `refs/remotes/origin/<branch>` = sha; senão `die 1 "the fix is not pushed as it is here: bash tests/caw-work.sh push $work, then this again; nothing moved"` | difere: texto e fonte (ls-remote vs ref após fetch) | none | test_bugfix_and_down_take_accept_terms (test-caw-work.sh) |
| I-869 | Trava de merge: só commits próprios | `lib/flow-bugfix.sh:322`: `flow_require_own_commits <src> <clone> <branch> <target>` (`lib/flow-merge.sh:94`), exit 1 | `flow.sh:1320`: mesma função, `<root> <clone> <branch> <dest>`, só sem PR mergeado | igual | test_bugfix_way_down_and_merge_lock_are_the_flows (test-git-flow.sh) | none |
| I-870 | Descida de fix anterior pendente | `lib/flow-bugfix.sh:323-325`: `way_down_pending <src>`; pendente: `die 1 "$path: an earlier fix has not gone down yet (<pares>): a fix ends only when its last step is merged; end it first (bash scripts/aiwp-cmds.sh bugfix down <its work>); nothing changed"` | — (a publicação não verifica) | só P | none | none |
| I-871 | Build obrigatório por repo a publicar | `lib/flow-bugfix.sh:528-536`: sem `--test` nem `--untested`: `die 2 "the build of each repo to publish: --test <repo>=<command> (or --untested <repo> when it has none) for: ...; nothing changed"` | — | só P | none | none |
| I-872 | Commit de versão | `fix_version_commit` `lib/flow-bugfix.sh:331-350`: `flow-bugfix.py version --repo --rev --target` (`<tag> <label> <candidate\|final> <mensagem>`; `die 1 "$path: no version for the fix (above); nothing moved"`), `flow-bugfix.py changelog --repo --rev --target --label --date` em `SCRATCH/version/CHANGELOG.md`, `tree_with`, `git commit-tree -p <sha> -m "chore(release): <tag>" -m "[#automatic-agent-commit]"` sem tocar checkout; `tag_object <src> <tag> <commit> <mensagem>` escrito sem ref (`345-346`); `flow_log version done "tag= label= sha= base= tagobj="`; stderr `"version: <path>: <tag>, commit <12> on <12> (<mensagem>)"` | feito pela sessão no clone após `bugfix <work> --version` (texto `flow.sh:1283`); a publicação só confere o assunto (I-865) | difere: P o script faz o commit; M a sessão | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh); test_bugfix_resumes_after_each_step (test-git-flow.sh) | test_bugfix_qa (test-caw-work.sh) |
| I-873 | Cálculo da versão do fix | `flow-bugfix.py version` (chamado por `fix_version_commit`, `lib/flow-bugfix.sh:333`, e pelo plan, `446`): o próximo patch da versão mais nova que `<target>` tem (qa: `X.Y.(Z+1)-rc.1`, acima de toda candidata dessa versão; main: `X.Y.(Z+1)`), nunca major; uma versão que uma tag final já usou passa à seguinte; uma candidata nunca bloqueia uma final; recusa sem versão no destino | `fix_version` (`flow.sh:1150-1166`): `flow-bugfix.py version --repo <clone> --rev <sonda> --target <dest> --remote origin --prefix <v\|vm>`, a sonda um commit sem ref cuja árvore é o changelog da série como o clone o tem (`flow_probe`, `1139-1144`; `series_changelog`, `1111-1113`); séries `v` e `vm` (`bugfix_version`, `1236-1256`); a da manutenção em main sem tag final cai em `fix_version_from_changelog` (`1171-1182`, I-903) | difere: M por série com `--prefix`, sobre o changelog do clone, e o recuo A-1 | test_bugfix_qa_makes_a_new_candidate_and_goes_down (test-git-flow.sh); test_bugfix_qa_fix_numbers_each_repo_from_its_qa (test-git-flow.sh); test_bugfix_main_fix_gives_qa_a_new_candidate_and_developer_its_descent (test-git-flow.sh) | test_bugfix_qa (test-caw-work.sh); test_bugfix_main_and_its_way_down (test-caw-work.sh); test_bugfix_main_with_a_candidate_in_qa (test-caw-work.sh); test_promote_main_names_the_candidates_a_fix_replaced (test-caw-work.sh) |
| I-874 | Data da versão | `lib/flow-bugfix.sh:539`: `date -u +%Y-%m-%d` (UTC) | `flow.sh:1227`: `date +%Y-%m-%d` (hora local) | difere: UTC vs local | none | none |
| I-875 | Testes do commit de versão | `lib/flow-bugfix.sh:551-561`: `flow_logged tested sha=<v>`: `"tests: <path> at <12>: passed before this run (its log)"`; com `--test`: `run_tests` (`aiwp-flow.sh:268-274`: `"tests: <path> at <12>: <cmd>"`, `"tests passed: ..."`, falha `die 1 "the build of <path> failed on <12> (exit rc); nothing moved on qa and nothing is tagged: fix it in the clone, run the gate again, then the same command"`, mesmo para main); `--untested`: `"tests: <path>: none (--untested: the repo has no build nor unit tests)"`; `flow_log tested\|untested` | — (nenhuma suíte na publicação) | só P | test_bugfix_resumes_after_each_step (test-git-flow.sh) | none |
| I-876 | Varredura de termos da empresa do que sai | — | `flow_scan <clone> <sha>` (`flow.sh:1324`, `791-800`): linhas `WARNING: company term at <lugar> — ... — keep it: bash tests/caw-work.sh <cmd> --accept-terms ...`; exit 3: `die 1 "NOT moved, waiting for the owner (a warning, not an error): ..."`; outro: `die 1 "NOT moved: the terms scan refused (above)"`; com `--accept-terms`: `"company term at <lugar>: kept by the owner (--accept-terms)"` | só M | none | test_bugfix_and_down_take_accept_terms (test-caw-work.sh) |
| I-877 | Commit levado à raiz para o push | — (o commit de versão nasce em `projects/<repo>`) | `flow_take_to_root` (`flow.sh:1325`, `747-751`): `git -C <root> fetch -q --no-tags <clone> HEAD`; `die 1 "could not bring <12> to the root; nothing moved"` / `"the root does not hold <12>; nothing moved"` | só M | none | none |
| I-878 | Verificação e objeto da tag | `fix_publish_repo` `lib/flow-bugfix.sh:373-378`: `tag_check <src> <tag> <v> "nothing moved"` (exit 1), reusa a tag local ou `fix_tag_object` (I-1455; `die 1 "the tag object of $tag could not be made in $path; nothing moved"`) | `flow_tags_set` (`flow.sh:823-833`, `806-821`): mesmas `tag_check`/`tag_object` por tag, na raiz, a mensagem de `FLOW_TAG_MESSAGES` (I-1455); `TAG_REMOTE` = já no remoto | difere: M 1 ou 2 tags (`v` e `vm`) no mesmo push | test_bugfix_resumes_after_each_step (test-git-flow.sh) | test_bugfix_qa (test-caw-work.sh) |
| I-1455 | Mensagem da tag anotada de um fix | a mensagem vem de `flow-bugfix.py version` (`"<tag>: a patch of <versão que corrige>"`, ex. `v1.1.1-rc.1: a patch of v1.1.0-rc.1`); o objeto anotado é feito no commit de versão e gravado no log (`tagobj=`, I-872); na publicação `fix_tag_object` (`lib/flow-bugfix.sh:355-365`) reusa o objeto gravado quando é essa tag nesse commit, senão faz outro com a mensagem gravada (um PR de destino protegido mergeado noutro commit) ou com o nome da tag (log de um fluxo antigo) | `bugfix_version` grava `caw.tagmessage` `"<tag> <mensagem>"` por série (`flow.sh:1262-1264`), a mensagem do mesmo programa (`"vm0.1.1: a patch of vm0.1.0"`; no recuo A-1, `"vm0.1.1: a patch of 0.1.0 (CHANGELOG.md)"`, `1180-1181`); `bugfix_publish` a carrega em `FLOW_TAG_MESSAGES` (`1326-1329`, `flow_tag_message_add` `1211-1213`), que `flow_tag_set` dá a `tag_object` (`806-821`; sem mensagem: o nome da tag) | difere: P a guarda no objeto e no log do commit de versão; M na config do clone até a publicação | test_bugfix_qa_makes_a_new_candidate_and_goes_down (test-git-flow.sh); test_bugfix_qa_fix_numbers_each_repo_from_its_qa (test-git-flow.sh); test_bugfix_main_fix_gives_qa_a_new_candidate_and_developer_its_descent (test-git-flow.sh) | test_bugfix_qa (test-caw-work.sh); test_bugfix_main_and_its_way_down (test-caw-work.sh); test_bugfix_main_with_a_candidate_in_qa (test-caw-work.sh) |
| I-879 | Push atômico de destino e tag | `lib/flow-bugfix.sh:379-383`: `flow_push_or_pr <src> <target> <v> <tagspec> bugfix-<target>/<tag> "Fix $tag" "<corpo P>"`; num remoto sem push atômico, um ref por vez, o destino antes da tag, cada um conferido no remoto; um ref já no objeto é pulado numa nova rodada | `flow_publish_or_pr` (`flow.sh:1330`, `875-888`): `flow_push_or_pr <root> <dest> <sha> <1ª tagspec> <branch> "Fix $tag" "<corpo M>" <demais tags>`; o mesmo um ref por vez | difere: corpo do PR; M tags extras | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh); test_bugfix_no_atomic_push_one_ref_at_a_time (test-git-flow.sh); test_bugfix_two_repos_joined_later_complete_on_a_rerun (test-git-flow.sh) | test_bugfix_qa (test-caw-work.sh) |
| I-880 | Remoto sem push atômico: uma ref por vez, parada no meio (rc 6) | `lib/flow-bugfix.sh:393`: `die 1 "the remote of $path takes no atomic push, and the push one ref at a time stopped halfway (above: what is on the remote already); tell the human: the same command (bugfix publish $FIX_WORK) pushes the rest"` | `flow.sh:898`: `die 1 "the remote takes no atomic push, and the push one ref at a time stopped halfway (above: what is on the remote already); tell the owner: the same command again pushes the rest"`; o mesmo `push_refs` de P por `flow_push_or_pr` | difere: texto | test_bugfix_no_atomic_push_one_ref_at_a_time (test-git-flow.sh); test_bugfix_push_refs_one_by_one_stops_before_moving (test-git-flow.sh) | none |
| I-881 | Remoto recusa destino e branch do PR (rc 1) | `lib/flow-bugfix.sh:386`: `die 1 "the remote of $path refused <target>, and the branch of its pull request too (above): nothing moved and nothing is tagged; tell the human"` | `flow.sh:896`: `die 1 "the remote refused $dest and the branch of its pull request (above): nothing moved and nothing is tagged; tell the owner"` | difere: texto | test_bugfix_resumes_after_each_step (test-git-flow.sh) | none |
| I-882 | PR não pôde ser aberto (rc 2) | `lib/flow-bugfix.sh:387`: `die 1 "the remote of $path refused <target>; $branch is pushed, but the pull request could not be opened: open it on the git server ($branch -> <target>); nothing is tagged"` | `flow.sh:897`: mesmo sentido, sem `of $path` | difere: texto | none | none |
| I-883 | PR aberto (rc 3) | `lib/flow-bugfix.sh:388-391`: `"pull request: <url>"` e `die 1 "the remote of $path refused the push of <target> (a protected <target>): pull request <url> opened from $branch; nothing is tagged. Once the person merges it, the same command (bugfix publish <work>) tags <target> on that tree and goes on with the way down"` | `flow.sh:891-893`: `"pull request: <url>"` e `die 1 "the remote refused the push of $dest (a protected $dest): pull request <url> opened from $branch; nothing is tagged. Once the owner merges it, the same command goes on from there"` | difere: texto | test_bugfix_protected_main_and_qa_go_through_pull_requests (test-git-flow.sh) | test_bugfix_main_protected_goes_through_pull_requests (test-caw-work.sh) |
| I-884 | PR aguardando merge (rc 5) | `lib/flow-bugfix.sh:392`: `die 1 "$path: the pull request of $tag ($branch -> <target>) waits for its merge (above); nothing is tagged"` | `flow.sh:895`: `die 1 "the pull request of <sha12> ($branch -> $dest) waits for its merge (above): once the owner merges it, the same command goes on"` | difere: texto | test_bugfix_protected_main_and_qa_go_through_pull_requests (test-git-flow.sh) | test_bugfix_main_protected_goes_through_pull_requests (test-caw-work.sh) |
| I-885 | Remoto recusa só a tag (outro rc) | `lib/flow-bugfix.sh:394`: `die 1 "the remote of $path refused the tag $tag (above) with <target> at <12>: nothing is tagged; tell the human; the same command again tags it"` | `flow.sh:899`: `die 1 "the remote refused the tags of $dest at <12> (above): none is pushed; tell the owner, then run this again"` | difere: texto | none | none |
| I-886 | Repo sem remoto | `lib/flow-bugfix.sh:396-398`: só refs locais, `flow_local_destination` (`die 1 "<target> of $path could not move (above); nothing moved"`) | — (a raiz exige origin) | só P | none | none |
| I-887 | Log da publicação | `lib/flow-bugfix.sh:399`: `flow_log published done "tag= sha= destination= before="` no log `.work/merges/<repo>/<branch com />_>.log` | `flow.sh:1332`: `flow_log published done "tag=<tags com ,> sha="` no log da trava (`<branch>`) | difere: campos | test_bugfix_resumes_after_each_step (test-git-flow.sh) | none |
| I-888 | Refs locais seguem o remoto | `lib/flow-bugfix.sh:400-403`: `flow_local_destination`; tag local por `update-ref`; falha: `"attention: $tag is on the remote, but the local tag of $path could not be made: git -C $path fetch --tags origin"` | `flow.sh:901-907`, `836-844`: `flow_local_destination` na raiz e `flow_local_tags`: `"attention: $tag is on the remote, but the local tag could not be made: git fetch --tags origin"` | difere: texto | none | none |
| I-889 | Mensagem de publicado | `lib/flow-bugfix.sh:404`: `"published: <path>: <target> at <v12>, tagged <tag>"` | `flow.sh:1336`: `"published: <dest> at <sha12>, tagged <tags>"` | difere: texto | test_bugfix_protected_main_and_qa_go_through_pull_requests (test-git-flow.sh) | test_bugfix_qa (test-caw-work.sh) |
| I-890 | Saída do branch de fix do remoto | `fix_leave_branch` `lib/flow-bugfix.sh:410-420`: `flow_pr_leave` (com remoto); `flow_log recorded done "branch= tip= destination= before="` antes; `flow_delete_work_branch` (`lib/flow-merge.sh:170`: `git push origin --delete`, a ref de rastreio sai com ele); sem registro: `"attention: the shas of the fix could not be recorded under .work/merges/: $FIX_BRANCH stays on the remote"` | `flow.sh:1333-1335`: `delete_remote_branch <url> <branch>` (`caw-work.sh:2570-2582`: `git push --delete` para a URL, só nomes de `branch_re`, e então `update-ref -d refs/remotes/origin/<b>` na raiz, `2575-2576`; `"deleted on origin: <b> (it is merged)"`, ou `attention: ... was not deleted on origin ...`/`attention: could not delete ...`), depois `flow_pr_leave <root> <pr> <dest>` | difere: função de remoção e textos; M sem registro do sha | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh); test_bugfix_protected_main_and_qa_go_through_pull_requests (test-git-flow.sh) | test_bugfix_main_and_its_way_down (test-caw-work.sh); test_bugfix_main_protected_goes_through_pull_requests (test-caw-work.sh) |
| I-891 | Remove o registro do gate | `lib/flow-bugfix.sh:419`: `rm -f .work/clones/<work>/.gate-<clone>` | — | só P | none | none |
| I-892 | Verificação de fechamento da publicação | `lib/flow-bugfix.sh:573-588`: `flow_close_check <src> <target> <v> --branch <fix> --tag <tag>=<v>`; pendências `"pending: <path>: ..."`; falha: `die 1 "the publication stands, but its closing check found what is pending (above) in ...: settle it, and the same command goes on from where it stopped"`; ok: `"publication: passed"` e `"  <path>: <tag> at <v>"` | `flow_closing <sha> <tags> <dest>` (`flow.sh:1337`, `926-936`): `flow_close_check <root> <dest> <sha> --tag ...` (sem `--branch`); `"closing check: passed"` ou `"closing check: failed"`, devolve 1 sem morrer | difere: M não confere o branch de fix sumido; textos; M não morre | test_bugfix_migration_gaps_never_block_the_publication (test-git-flow.sh) | none |
| I-893 | Status `published` do registro de migração | `lib/flow-bugfix.sh:589`: após a publicação, `migration_status "$root" <work> published` (commit em `custom/`, push) | `bugfix_version` `flow.sh:1270-1276`: no `--version`, com `MIGRATION_COMMITTER=""`: escrito e não commitado, sobe dentro do commit de versão | difere: momento e commit | test_bugfix_migration_gaps_never_block_the_publication (test-git-flow.sh); test_bugfix_migration_complete_record_prints_no_gap (test-git-flow.sh) | test_migration_fix_of_qa_mixed_way_down (test-caw-work.sh) |
| I-894 | Depois de publicar | `lib/flow-bugfix.sh:590`: `fix_down` na mesma execução (primeiro passo da descida) | `flow.sh:1338`: `"next: the way down: bash tests/caw-work.sh down $work"`; descida é outro comando | difere: descida na mesma execução vs comando down separado | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh) | test_bugfix_qa (test-caw-work.sh) |
| I-895 | Retomada sem refazer nada | estado pelo log do branch: versão (`log_value version ... base=<sha>`), testes, publicado, recorded (`lib/flow-bugfix.sh:293-295`, `413`, `551`) | sem log de retomada; estado em `caw.tag`/`caw.proof` e no remoto | difere: retomada pelo log do branch vs config caw.* e remoto | test_bugfix_resumes_after_each_step (test-git-flow.sh) | none |
| I-896 | Códigos de saída | `bugfix_usage`: 0 feito; 1 recusado/parado; 2 uso | `caw-work.sh:498`: 0 ok; 1 recusado/falhou; 2 uso; `bugfix_publish` devolve o rc do fechamento | igual | none | none |
| I-897 | `--version`: fetch | — | `flow.sh:1228-1229`: `fetch -q --tags origin` (`die 1 "could not fetch the tags of origin"`), `fetch_origin` (`die 1 "could not fetch origin"`) | só M | none | test_bugfix_qa (test-caw-work.sh) |
| I-898 | `--version`: base do fix | — | `flow.sh:1230`: `merge-base refs/remotes/origin/<dest> HEAD`; `die 1 "the fix does not share history with $dest"` | só M | none | none |
| I-899 | `--version`: o fix mexe no produto? | — | `flow.sh:1232-1235`: commits desde a base ou mudança não commitada em `workspace` ou `install.sh` (`PRODUCT_PATHS`) | só M | none | test_bugfix_main_and_its_way_down (test-caw-work.sh) |
| I-900 | `--version`: versão do produto (qa e main) | o mesmo cálculo e o mesmo changelog, por repo, em `fix_version_commit` (`lib/flow-bugfix.sh:333-340`: `flow-bugfix.py version`, `flow-bugfix.py changelog`), no commit de versão (I-872) | `flow.sh:1236-1244`, só quando o fix muda `workspace/` ou `install.sh`: `fix_version <clone> <dest> v` (`die 1 "no product version for the fix: <motivo> (its entry goes under ## [Unreleased], ### Fixed of workspace/CHANGELOG.md)"`); tag existente `die 1 "$ptag exists already: tell the owner"`; `fix_release <clone> <dest> workspace/CHANGELOG.md <label> <data>` (`1187-1197`: `flow-bugfix.py changelog`, Unreleased como seção do fix; forma de grupos: uma seção com o título do grupo mais novo; `die 1 "workspace/CHANGELOG.md could not take <label> (above)"`); main: `workspace/VERSION` | difere: P no commit de versão, um changelog por repo; M por série no clone, antes do commit da sessão | test_bugfix_qa_makes_a_new_candidate_and_goes_down (test-git-flow.sh); test_bugfix_qa_fix_numbers_each_repo_from_its_qa (test-git-flow.sh) | test_bugfix_qa (test-caw-work.sh); test_bugfix_main_and_its_way_down (test-caw-work.sh); test_bugfix_main_with_a_candidate_in_qa (test-caw-work.sh) |
| I-901 | `--version`: versão da manutenção (qa e main) | — (uma série por repo; I-900) | `flow.sh:1252-1256`, sempre: `fix_version <clone> <dest> vm` (`die 1 "no version for the fix: <motivo> (its entry goes under ## [Unreleased], ### Fixed of CHANGELOG.md)"`); tag existente `die 1 "$mtag exists already: tell the owner"`; `fix_release <clone> <dest> CHANGELOG.md <label> <data>` (`die 1 "CHANGELOG.md could not take <label> (above)"`) | só M | none | test_bugfix_qa (test-caw-work.sh); test_bugfix_main_and_its_way_down (test-caw-work.sh); test_regularize_a_way_down_taken_by_another_route (test-caw-work.sh) |
| I-1456 | Registro da versão do produto no `CHANGELOG.md` raiz de um fix | — (um changelog por repo) | `flow.sh:1245-1251`, `1257-1260`: com tag do produto, `product_entry` em `### Product`: no Unreleased antes de lançar quando o Unreleased raiz não tem entrada própria da manutenção (`own_unreleased`, `1201-1203`: `own_entries` por `flow-version.py next`), lançado junto; senão na seção lançada (`entry --section <label>`); falha `die 1 "CHANGELOG.md could not record $ptag"` | só M | none | test_bugfix_qa (test-caw-work.sh); test_bugfix_main_and_its_way_down (test-caw-work.sh) |
| I-902 | `--version` main: patch do produto | o mesmo programa (`lib/flow-bugfix.sh:333`) | `flow.sh:1237`, `1243`: `fix_version <clone> main v`, o patch da versão de main (`flow-bugfix.py version`: tag final já usada passa à seguinte; um candidato de qa nunca bloqueia); escreve `workspace/VERSION`; o recuo antigo `"main holds no final product version: nothing to fix there"` e o `to-rc` + `to-final` saíram | difere: P no commit de versão; M no clone | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh) | test_bugfix_main_and_its_way_down (test-caw-work.sh); test_bugfix_main_with_a_candidate_in_qa (test-caw-work.sh) |
| I-903 | `--version` main: patch da manutenção | — | `fix_version <clone> main vm` (`flow.sh:1252`, `1150-1166`); o programa recusa e não há tag final `vm` em `origin/main`: `fix_version_from_changelog` (`1160-1163`, `1171-1182`): a seção final mais nova do `CHANGELOG.md` (`flow-version.py parse --json`) mais um patch, pulando um número que uma tag final da série já tem (um candidato nunca bloqueia); linha `"<tag>\t<label>\tfinal\t<tag>: a patch of <versão> (CHANGELOG.md)"`; sem seção final: a última linha do programa e `die 1 "no version for the fix: ..."` | só M | none | test_bugfix_main_and_its_way_down (test-caw-work.sh); test_promote_main_names_the_candidates_a_fix_replaced (test-caw-work.sh) |
| I-904 | `--version`: chaves git gravadas | — | `flow.sh:1261-1265`: `git config caw.tag "<ptag> <mtag>"`, `caw.tagmessage` (`--unset-all`, depois um `"<tag> <mensagem>"` por série, I-1455), `git config caw.proof "<fix_plan>"` (qa: `bash tests/check.sh --merge --base origin/qa --i18n-pending`; main: `bash tests/check.sh --merge --base origin/main`, `flow.sh:199-205`) | só M | none | test_bugfix_qa (test-caw-work.sh) |
| I-905 | `--version`: linhas impressas | — | `flow.sh:1277-1283`: `"version: <ptag>, the product's (<mensagem>)"` ou `"version: no product version: the fix leaves workspace/ and install.sh as they are"`; `"version: <mtag>, the maintenance's (<mensagem>)"`; `"proof: no suite because it exists and no whole area proof because the fix touches the area: the validations of the fix and its tests"`; `"proof: run in the clone: <plan>"`; a linha de `fix_tests` (I-1482, nível 3); `"next: the version commit \"chore(release): <tags>\" in the clone ...; then bash tests/caw-work.sh bugfix <work> <tags>"` | só M | none | test_bugfix_qa (test-caw-work.sh); test_bugfix_main_and_its_way_down (test-caw-work.sh) |
| I-906 | `--version`: lacunas da migração | — | `flow.sh:1270-1272`: `caw_migration_at`, `migration_gaps` com o work tirado da pasta do clone | só M | none | test_migration_fix_of_qa_mixed_way_down (test-caw-work.sh); test_migration_no_record_goes_down_by_the_code (test-caw-work.sh) |
| I-907 | open recusa nome de branch de descida | `cmd_open` `aiwp-cmds.sh:1487-1488`: `flow type` e `flow check-create --by open`; `die 2 "--branch: <motivo>"` (git-flow.py: `created only by the way down of /bugfix ... never by open`) | `cmd_open` `caw-work.sh:1763-1766`: `flow check-create --by open`, `die 2 "refused: <motivo>"`; depois `ordinary_re` | difere: prefixo da mensagem; M filtro de tipos extra | test_locks_open_refuses_way_down_and_unknown_names (test-git-flow.sh); test_bugfix_way_down_and_merge_lock_are_the_flows (test-git-flow.sh) | test_open_refuses_bad_names (test-caw-work.sh); test_open_takes_the_base_from_the_flow (test-caw-work.sh) |
| I-908 | open de fix: tipo de repo sem qa recusado | `aiwp-cmds.sh:1493-1495`: `flow check-create --by open --kind <kind> <branch>`; `die 1 "<repo>: <motivo>; nothing was created"` | — (um repo, do tipo do fluxo) | só P | test_custom_no_fix_branches_and_the_pre_adoption_base (test-git-flow.sh) | none |
| I-909 | open de fix: branch permanente existe antes de clonar | `require_start_source` (`aiwp-cmds.sh:737-748`, chamada `1513-1519`): `"could not read the remote of <repo>: a <type>/ branch starts from the last version of <base> of the remote; nothing was created"`, `"<repo> has no <base> on its remote: ..."`, `"<repo> has no <base>: ..."`, exit 1 | `flow start` recusa: `abandon "refused: <motivo>"` (`caw-work.sh:1819`) | difere: require_start_source vs recusa do flow start | test_open_fix_main_refuses_a_repo_without_main_or_developer (test-aiwp-cmds.sh) | none |
| I-910 | open de fix: tags do remoto substituem as locais | `fetch_start_refs` com `versioned=1` (`aiwp-cmds.sh:1444-1450`): apaga `refs/tags` e busca `+refs/tags/*` do remoto | `caw-work.sh:1806-1810`: apaga `refs/remotes/origin` e `refs/tags` e busca `--tags` em todo open | difere: M para todo tipo de branch | test_open_fix_main_starts_from_the_remote_main (test-aiwp-cmds.sh) | test_bugfix_main_and_its_way_down (test-caw-work.sh) |
| I-911 | open de fix: fetch falhou | `aiwp-cmds.sh:1563-1568`: `drop_clone` e `die 1 "could not fetch <base> from the remote of <repo>: a <type>/ branch starts from the last version of <base> of the remote; nothing was created for <repo>"` | `caw-work.sh:1809-1810`: `abandon "could not fetch origin (<url>)"` para todo branch | difere: texto | none | none |
| I-912 | open de fix: linha `start:` | `aiwp-cmds.sh:1588-1589`: `"start: <branch> starts from the last version of <base>, <tag> (<sha>)"` ou `"start: ... starts from the tip of <base>, which has no version tag yet (<sha>)"` | — | só P | test_open_fix_main_starts_from_the_remote_main (test-aiwp-cmds.sh) | none |
| I-913 | open de fix: base do fix gravada | `aiwp-cmds.sh:1583`: `git config aiwp.start <commit de início do fluxo>`, também quando retomado | `caw-work.sh:1839`: `git config caw.start <HEAD>` só quando não retomado | difere: chave e caso retomado | test_open_fix_main_records_its_migration (test-aiwp-cmds.sh) | test_migration_open_and_command (test-caw-work.sh) |
| I-914 | open de fix: só o branch do fix fica local | `aiwp-cmds.sh:1610-1616`: apaga os demais heads locais (só fix) | `caw-work.sh:1832-1834`: apaga os demais heads em todo open | difere: M para todo tipo | test_open_fix_main_starts_from_the_remote_main (test-aiwp-cmds.sh) | none |
| I-915 | open de fix: registro de migração criado | `aiwp-cmds.sh:1628`: `open_migration <work>` após todos os clones, também quando já abertos | `caw-work.sh:1854`: `caw_migration_open <work> <clone>` após o primeiro push, só em clone novo (reabertura sai antes, `1774-1788`) | difere: momento e reabertura | test_open_fix_main_records_its_migration (test-aiwp-cmds.sh) | test_migration_open_and_command (test-caw-work.sh) |
| I-1424 | Retomada com o commit de versão já no log e sem `--test` | a exigência de `--test`/`--untested` vale só para o repo sem commit de versão (`v` = `-`, `lib/flow-bugfix.sh:532-534`); numa nova execução depois de o commit de versão ser gravado (por exemplo, testes que falharam), sem `--test` o repo cai no ramo `"tests: <path>: none (--untested: the repo has no build nor unit tests)"` e grava `untested` sem que `--untested` tenha sido dado (`551-561`) | — (nenhuma suíte na publicação) | só P | none | none |
| I-1425 | Publicação repetida depois de publicada | estado `published` pelo log (`lib/flow-bugfix.sh:283-286`): pula versão, testes e push, refaz `fix_leave_branch`, a verificação de fechamento, o status da migração e segue com a descida (`564-590`), exit 0 | a ordem não foi gasta (M só a gasta no `fix done`), a prova passa, mas `fetch_origin` (`--prune`, `caw-work.sh:606`) remove `origin/<branch>`, que `delete_remote_branch` apagou na primeira vez (`flow.sh:1334`): `die 1 "the fix is not pushed as it is here: bash tests/caw-work.sh push <work>, then this again; nothing moved"` (`flow.sh:1312-1314`) | difere: P retoma e segue; M recusa, mandando empurrar de novo um branch já publicado | test_bugfix_resumes_after_each_step (test-git-flow.sh) | none |
| I-1426 | Fases da publicação de vários repos | `cmd_bugfix_publish`: 1) trava, fetch e `fix_state` de todos os repos, e a checagem de `--test`, antes de qualquer mudança (`lib/flow-bugfix.sh:521-536`); 2) commit de versão e testes de todos, antes de qualquer push (`538-562`); 3) push, registro e saída do branch de cada um, na ordem de dependência (`563-571`); parada no meio: a mesma publicação pula os repos já publicados (estado `published` pelo log) e segue | — (um repo, um push) | só P | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh); test_bugfix_two_repos_joined_later_complete_on_a_rerun (test-git-flow.sh) | none |
| I-1427 | `--version` sob a ordem do dono, sem trava | — (o `plan` é só leitura; o commit de versão é feito sob ordem e trava, I-855, I-858) | `cmd_bugfix` (`flow.sh:1093-1096`): `flow_require_order bugfix merge "$work"` antes de `bugfix_version` (`1225-1284`), que reescreve `CHANGELOG.md`, `workspace/CHANGELOG.md`, `workspace/VERSION` e `migration/index.json` no clone e grava `caw.tag`/`caw.tagmessage`/`caw.proof`, sem `flow_lock` (só a publicação, `1299`, a toma); sob `/caw-bugfix qa\|main`, ou um `--merge` de outro work, recusa exit 1 sem nada gravado | só M | none | test_bugfix_main_and_its_way_down (test-caw-work.sh) |
| I-1428 | Falhas internas do commit de versão | `fix_version_commit`: `die 1 "<path>: the CHANGELOG.md of <tag> could not be made; nothing moved"` (`lib/flow-bugfix.sh:340`), `die 1 "<path>: the version commit of <tag> could not be made; nothing moved"` (`341`, `343`), `die 1 "<path>: the tag object of <tag> could not be made; nothing moved"` (`345-346`); sem linha de volta: `exit 1` (`546-547`) | — (o commit de versão é da sessão) | só P | none | none |
| I-1450 | open de `fix-main/` sem `main` local em `projects/<repo>` | o clone apaga os refs de rastreio copiados da fonte e `fetch_start_refs` busca `main` do remoto para `refs/remotes/origin/main` do clone; o início vem do remoto e `projects/<repo>` continua sem `main` local (aiwp-cmds.sh:1560-1563, 1435-1452) | — (o clone de M vem da raiz e busca origin inteiro, I-130) | só P | test_open_fix_main_without_a_local_main (test-aiwp-cmds.sh) | none |

### 1.31 down (caminho de descida)

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-916 | Despacho | `aiwp-flow.sh:571`: `bugfix down` chama `cmd_bugfix_down` (`lib/flow-down.sh:369-381`) | `caw-work.sh:2935`: `down` chama `cmd_down` (`flow.sh:1347-1419`), que também fecha o ciclo de uma produção | difere: P subcomando de bugfix; M comando próprio, dois usos | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh) | test_bugfix_main_and_its_way_down (test-caw-work.sh) |
| I-917 | Ajuda | — (`bugfix down --help` é tratado como `<work>`: `no fix of --help published`) | `flow.sh:1348`: `down --help\|-h` imprime o usage | só M | none | none |
| I-918 | Argumentos | `lib/flow-down.sh:371`: `$# -ne 1`, `die 2 "usage: bugfix down <work>"`; o nome é validado depois em `fix_read` | `flow.sh:1349-1354`: `--accept-terms` como 2º argumento; `$# -ne 1` ou nome inválido (`caw_common.py work-name`): `die 2 "usage: down <work> [--accept-terms]"` | difere: M `--accept-terms` | none | test_bugfix_and_down_take_accept_terms (test-caw-work.sh) |
| I-919 | Pré-condição de existência | `lib/flow-down.sh:372-373`: `.work/merges/.fixes/<work>` existe; senão `die 1 "no fix of $1 published: bash scripts/aiwp-cmds.sh bugfix publish $1 first"` | `flow.sh:1358-1359`: `.work/clones/<work>/claude-cli-agents-workspace/.git`; senão `die 1 "not found: .work/clones/$work/<clone> (the fix or the production the way down comes from)"` | difere: exige registro do fix publicado vs exige o clone do fix | none | none |
| I-920 | Tipo da origem da descida | alvo do fix por `fix_read` | `flow.sh:1360-1365`: `caw.flow` ou `flow type <branch>`; `promote-main`, `fix-qa`, `fix-main`; outro: `die 1 ".work/clones/$work is no fix of qa or main nor a production: nothing goes down from it"` | difere: M aceita produção | none | test_promote_main_and_the_cycle_close (test-caw-work.sh) |
| I-921 | Ordem do dono | `lib/flow-down.sh:375`: `flow_order_require "$root" bugfix merge "$FIX_WORK"` | `flow.sh:1362-1363`: produção: `flow_require_order promote main`; fix: `flow_require_order bugfix merge "$work"` (a mesma função, raiz e textos de M, I-855); um `/caw-bugfix qa` recusa, nomeando `/caw-bugfix --merge <work>` | difere: raiz das ordens e nomes dos comandos (a mesma regra: a `--merge` da work); M também a da produção | test_bugfix_orders_never_mix (test-git-flow.sh); test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh) | test_bugfix_main_and_its_way_down (test-caw-work.sh); test_bugfix_qa (test-caw-work.sh); test_regularize_a_way_down_taken_by_another_route (test-caw-work.sh) |
| I-922 | Trava | — (`bugfix down` não trava) | `flow.sh:1366`: `flow_lock "$root" "$root" down "down-<work>"` | só M | none | none |
| I-923 | Pasta temporária | `lib/flow-down.sh:376-377`: `trap cleanup EXIT`, `SCRATCH=mktemp -d ${TMPDIR:-/tmp}/aiwp-flow.XXXXXX` | — | só P | none | none |
| I-924 | Leitura do remoto | `cmd_bugfix_down` `lib/flow-down.sh:378-379`: `fetch_repo` de cada repo (`aiwp-flow.sh:260-265`: branches e tags, timeout 120; falha `die 1 "could not fetch the branches and tags of <repo>: <err>; nothing changed"`); depois `flow_permanent_sha` (`lib/flow-close.sh:50-63`) para cada branch lido; sem remoto, o branch local; falha: `die 1 "could not read <lower> of the remote of <repo>"` (`lib/flow-down.sh:78`) ou `"could not read <target> of the remote of <path>"` (`lib/flow-down.sh:215`) | `fetch_root` a cada volta (`flow.sh:1369`, `caw-work.sh:854-856`); `die 1 "could not fetch origin at the root"`; `way_down_pending <root>` (`die 1 "the remote cannot be read: whether a way down is pending is unknown"`) | difere: P busca cada repo uma vez no início, com tags; M busca tudo na raiz a cada volta | none | none |
| I-925 | Cadeia de passos | `down_chain` (`lib/flow-down.sh:21-23`): fix de main `main qa` e `qa developer`; fix de qa `qa developer`; por repo | `flow.sh:1370-1382`: pares pendentes de `way_down_pending`; o par `main ...` primeiro | difere: P pela cadeia do fix; M por qualquer par pendente do remoto | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh) | test_bugfix_main_and_its_way_down (test-caw-work.sh) |
| I-926 | Commit carregado em cada passo | `down_pending_step`/`down_next_sha` (`lib/flow-down.sh:33-39`, `74-87`): 1º passo o commit publicado; o seguinte, o `tip=` gravado pelo gate (`recorded done branch=<b> tip=`) no log `.work/merges/<key>/<branch com />_>.log`, senão o carregado | `flow.sh:1383`: a ponta de `origin/<upper>` | difere: P leva só o fix; M a ponta do branch de cima | test_bugfix_way_down_carries_the_fix_not_the_upper_tip (test-git-flow.sh) | none |
| I-927 | Passo dado (inclusive squash) | `down_held` (`lib/flow-down.sh:60-69`): o carregado é ancestral de `<lower>`, ou `<lower>` tem a tag de descida (`git-flow.py descent`) da versão que o passo carrega (I-1458), e o passo vale pelo commit dela; nunca pelo conteúdo (o squash do PR do passo conta só pela tag que o gate deixa, I-1465) | `way_down_pending` (`lib/flow-close.sh:76-86`) por par: `<upper>` ancestral de `<lower>` ou `flow_descent_done` (`lib/flow-close.sh:41-46`, `git-flow.py way-down`: a tag de descida da última versão de `<upper>`); um squash feito fora do fluxo fica pendente até `regularize` (I-1470) | difere: P por commit carregado; M por par de branches; os dois pela tag de descida, nunca pelo conteúdo | test_bugfix_way_down_accepts_a_squash_merge (test-git-flow.sh); test_bugfix_squash_by_hand_stays_pending_until_regularized (test-git-flow.sh) | test_bugfix_main_protected_qa_squash_leaves_the_descent_tag (test-caw-work.sh); test_regularize_a_way_down_taken_by_another_route (test-caw-work.sh) |
| I-928 | Fix não publicado | `down_repo` `lib/flow-down.sh:211`: `die 1 "$path: the fix of $FIX_WORK is not published yet: bash scripts/aiwp-cmds.sh bugfix publish $FIX_WORK first"` | — | só P | none | none |
| I-929 | Descida sem tag de versão (adoção) | `lib/flow-down.sh:213-214`: tag vazia ou `-` vira `"<target> at <v12>"`; `271`: fechamento sem `--tag` | — | só P | none | none |
| I-930 | Destino não contém mais o publicado | `lib/flow-down.sh:215-218`: `die 1 "could not read <target> of the remote of $path"`; `die 1 "$path: <target> of the remote no longer holds <v12>, the published $tag: a state no step matches; tell the human"` | — | só P | test_bugfix_resumes_after_each_step (test-git-flow.sh) | none |
| I-931 | Nome do branch de descida | `down_branch` (`lib/flow-down.sh:26-28`): `fix-<upper>-<12 hex>/<slug do fix>` | `flow.sh:1403`, `1709`, `1796`: `fix-<upper>-<up12>/<down_slug>`; `down_slug` (`1443-1453`): slug do fix, ou `close-<versão sem v, . vira ->` para o fechamento do ciclo | difere: M também `close-<versão>` | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh) | test_bugfix_main_protected_goes_through_pull_requests (test-caw-work.sh) |
| I-932 | Clone de descida: local e busca | `.work/clones/<work>-to-<lower>/<clone>` (`lib/flow-down.sh:224`); `down_clone` (`102-112`) acha por `aiwp.source` + `aiwp.branch` | `.work/clones/<work>-to-<lower>/claude-cli-agents-workspace` (`flow.sh:1764-1765`), nome fixo | difere: busca por aiwp.source e aiwp.branch vs nome fixo | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh) | test_migration_fix_of_qa_mixed_way_down (test-caw-work.sh) |
| I-933 | Abertura do clone de descida | `lib/flow-down.sh:228-234`: `bash scripts/aiwp-cmds.sh _open-way-down <dwork> <repo> --branch <b> --fix <work>` (+ `--resume` se `ls-remote --exit-code` acha o branch, timeout 60); `die 1 "$path: the way-down clone of $branch could not be opened (above)"`; `die 1 "... is not in .work/clones/<dwork>"` | `down_step` `flow.sh:1795-1809`: `flow check-create --by flow` (`die 1 "refused: ..."`), `flow_clone` (`70-88`), `flow start`, `switch --no-track -c`, apaga outros heads, `caw.branch`, `caw.base`, `write_hooks`, `copy_language`; `"path: .work/clones/<dwork>/<clone> (<b>, from <lower> at <start12>)"` | difere: P por `aiwp-cmds.sh open` interno; M inline | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh) | test_bugfix_main_and_its_way_down (test-caw-work.sh) |
| I-934 | Retomar branch de descida do remoto | `--resume` em `_open-way-down`: `"resumed: <b> from the remote (<sha>)"` (`aiwp-cmds.sh:1592-1620`) | — (sempre parte da ponta de `<lower>`) | só P | test_bugfix_resumes_after_each_step (test-git-flow.sh) | none |
| I-935 | `_open-way-down`: opções | `aiwp-cmds.sh:1466-1470`: `--fix` só com `OPEN_BY=flow` (senão `unknown option: --fix`, exit 2); `--start-anyway` recusado (exit 2) | — | só P | none | none |
| I-936 | `_open-way-down`: tipo e uso | `aiwp-cmds.sh:1496-1502`: tipo `fix-qa-down`/`fix-main-down` (upper qa/main), senão `die 2 "_open-way-down opens only a way-down branch (fix-qa-<sha>/, fix-main-<sha>/), not $branch"`; `--fix` e um repo, senão `die 2 "usage: _open-way-down <work> <repo> --branch <way-down branch> --fix <work of the fix> [--resume]"` | — | só P | none | none |
| I-937 | `_open-way-down`: ordem e marca do fix | `aiwp-cmds.sh:1503-1506`: `flow-order.sh` exigido (`die 1`), `flow_order_require "$root" bugfix merge "$fix_work"` (a última `/bugfix qa\|main`: `... which only opens and works the fix ...`); `1552`: `git config aiwp.fix <work do fix>`; `1563`: `fetch_start_refs` busca também `<upper>` | ordem checada no início de `cmd_down` (I-921) | difere: ordem e aiwp.fix no open vs ordem no início de cmd_down | test_bugfix_way_down_and_merge_lock_are_the_flows (test-git-flow.sh) | none |
| I-938 | Passo em que o branch de baixo está atrás | `down_merge` `lib/flow-down.sh:153-157`: com a versão de baixo inalterada (I-1459), no clone, `merge --ff-only`: `"way down: <rel> fast-forwarded to <12>"`; resultados `merged` (`down_outcomes`); uma nova candidata ou um título movido faz um merge commit (I-940) | `flow.sh:1391-1407`: sem registro `published` da migração, publica da raiz sem clone: `down_tags_set` (`1402`; developer: a tag de descida, I-1457; qa: nenhuma) e `down_publish <up> <lower> <passo> <tags>` (`1403`), `flow_log down` com `tag=` (`1404`), `"way down: <lower> fast-forwarded to <upper> (<12>)"`; com registro, passa pelo clone com merge `--no-ff` | difere: ff no clone vs publicação direta da raiz sem registro | test_bugfix_migration_fast_forward_step_records_merged (test-git-flow.sh); test_bugfix_closed_cycle_squash_keeps_the_descent_tag_below (test-git-flow.sh) | test_migration_no_record_fast_forward_says_so (test-caw-work.sh); test_migration_fix_of_main_fast_forward (test-caw-work.sh); test_migration_a_way_down_of_fast_forwards_ends_done (test-caw-work.sh); test_migration_a_record_left_open_is_named_at_fix_done (test-caw-work.sh) |
| I-1457 | Tags de um passo da descida: a nova candidata de qa e a tag de descida em developer | o gate, do arquivo de versão do passo (I-1460; `aiwp-gate.sh:906-968`): a nova candidata de qa (anotada, a mensagem de down-version; recusa sem a seção `[<label>]` no `CHANGELOG.md` do sha); no branch permanente mais baixo da tabela (`flow_lowest_permanent`, developer) a tag de descida `down/<a tag que o passo carrega>` (`git-flow.py descent`), anotada `"<descent>: the way down of <tag> into <lower>"`, uma por fix, nunca uma versão; cada tag por `tag_check` antes de tudo; uma nova rodada pula a que já está no commit; sem tag carregada: `"attention: the step carries no version tag: no descent tag on <lower>; bash scripts/aiwp-cmds.sh bugfix regularize ends its way down afterwards"` | `down_tags_set` (`flow.sh:1478-1507`): em developer a tag de descida da série `vm` (`series_carried`, `"down/<vm>: the way down of <vm> into developer"`), em qa as candidatas de `caw.downtag`; sem `vm` carregado: `"attention: <12> holds no vmX.Y.Z: developer gets no descent tag"` | difere: P o gate lê o arquivo do passo, uma série; M na raiz, a série `vm` para a descida e as duas para a candidata | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh); test_bugfix_qa_makes_a_new_candidate_and_goes_down (test-git-flow.sh); test_bugfix_main_fix_gives_qa_a_new_candidate_and_developer_its_descent (test-git-flow.sh); test_bugfix_descent_tag_resumes_after_a_push_one_ref_at_a_time (test-git-flow.sh); test_bugfix_closed_cycle_squash_keeps_the_descent_tag_below (test-git-flow.sh) | test_bugfix_qa (test-caw-work.sh); test_bugfix_main_and_its_way_down (test-caw-work.sh); test_bugfix_main_with_a_candidate_in_qa (test-caw-work.sh); test_bugfix_main_protected_qa_squash_leaves_the_descent_tag (test-caw-work.sh) |
| I-1458 | Versão que um passo da descida carrega | `down_carries` (`lib/flow-down.sh:50-54`): o 1º passo, a tag do fix; um passo seguinte, a candidata que o passo de cima fez (log do fix `down ... lower=<upper> action=tag tag=<t>`), senão a tag do fix (o passo de cima a levou por fast-forward); nada sem tag de versão (descida da adoção) | `series_carried` (`flow.sh:1120-1134`): `git describe --tags --abbrev=0` com as tags de versão da série e as de descida (`git-flow.py descent "<série>[0-9]*"`); uma tag de descida é lida como a versão que nomeia (`descent --parse`), uma tag de versão da série no mesmo commit vence; assim o squash de um passo (I-1465) carrega a versão da sua tag de descida, nunca a mais velha que o `describe` alcançaria | difere: P pelo log do fix; M pelas tags do commit de cima | test_bugfix_main_fix_gives_qa_a_new_candidate_and_developer_its_descent (test-git-flow.sh); test_bugfix_closed_cycle_squash_keeps_the_descent_tag_below (test-git-flow.sh) | test_bugfix_main_with_a_candidate_in_qa (test-caw-work.sh); test_bugfix_main_protected_qa_squash_leaves_the_descent_tag (test-caw-work.sh) |
| I-939 | Linha sem registro num passo direto | `migration_guide` imprime `"migration: no record of <work>: the way down goes on by the code"` (`lib/flow-migration.sh:502-504`), via `down_repo` | `flow.sh:1396-1401`: mesma linha só quando o status no commit de cima é vazio | difere: M cala quando o status é `open` ou `done` | test_bugfix_migration_no_record_goes_down_by_the_code (test-git-flow.sh) | test_migration_no_record_fast_forward_says_so (test-caw-work.sh) |
| I-940 | Merge não fast-forward | `lib/flow-down.sh:159-161`: `merge -q --no-ff --no-commit <carregado>`; sem `MERGE_HEAD`: `die 1 "the merge of <12> into <rel> did not start (git merge failed): tell the human"` | fix: `caw_migration_merge` `flow.sh:2050-2052`, mesmo merge, `die 1 "... did not start (git merge failed): tell the owner"`; produção: `merge -q --no-ff --no-edit -m "Merge <upper> <12> into <lower>: the way down"` (`1820`) | difere: texto | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh) | test_bugfix_main_and_its_way_down (test-caw-work.sh) |
| I-1459 | O que o branch de baixo vira na descida de um fix | `down_merge` `lib/flow-down.sh:138-152`: com a tag que o passo carrega, `flow-bugfix.py down-version --repo --lower --fix <tag> --remote <origin\|''> [--changelog <o de HEAD>]` decide: `tag` (qa ganha a próxima candidata livre, ex. main `v1.0.1` com qa em `v1.0.1-rc.3`: `v1.0.2-rc.1`, mensagem `"<tag>: includes the fix <tag do fix>"`), `fast-forward` (ciclo fechado: qa leva a própria tag do fix), `title` (o título `## [X.Y.Z] - Unreleased` de developer passa da versão do fix), `unchanged`, `done`; imprime `"version: the way down into <lower>: <ação> (<mensagem>)"`; falha `die 1 "the version of <lower> on the way down of <tag> could not be decided (above); nothing merged in <rel>: tell the human"`; grava `flow_log down done "lower= action= tag= label= carried="` | `down_versions` (`flow.sh:1515-1553`), ao abrir o clone de descida quando `<lower>` não está em `<up>` (`1810-1815`): por série das tags do fix (`caw.tag`), `flow-bugfix.py down-version ... --fix <série_carried> --prefix <série> --changelog -` (o changelog de `origin/<lower>`); `tag`: `caw.downtag "<tag> <mensagem>"` e `"version: <lower> takes <tag> (<mensagem>)"`; `title`: `"version: <lower>'s top title becomes <label> in <file> (<mensagem>)"`; senão `"version: <lower> <ação> (<mensagem>)"`; as opções de `down-changelog` em `caw.downchangelog` (o changelog de uma série sem tag do fix também passa pelo programa); falha: `flow_abandon <clone> "what $lower becomes on the way down could not be told (above)"` | difere: M uma decisão por série; P uma por repo | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh); test_bugfix_main_fix_gives_qa_a_new_candidate_and_developer_its_descent (test-git-flow.sh); test_bugfix_closed_cycle_squash_keeps_the_descent_tag_below (test-git-flow.sh) | test_bugfix_main_with_a_candidate_in_qa (test-caw-work.sh); test_migration_fix_of_qa_mixed_way_down (test-caw-work.sh); test_promote_main_names_the_candidates_a_fix_replaced (test-caw-work.sh) |
| I-1460 | Arquivo de versão do passo | `down_merge` grava `"<carrega>\t<ação>\t<tag>\t<label>\t<mensagem>"` em `tag_down_file` (`.work/merges/<repo>/<branch do passo, / como _>.version`, `lib/flow-tag.sh:79-81`; `lib/flow-down.sh:146-147`, falha `die 1 "could not write <arquivo>; nothing merged in <rel>"`); um passo aberto por um fluxo antigo, sem o arquivo, ganha só o que carrega (`255-257`; falha: `"attention: could not write <arquivo>: the gate's merge of the step leaves no tag"`); o gate o lê no merge do passo (`aiwp-gate.sh:906-968`) e o arquivo sobrevive ao clone | — (M decide e publica o passo no mesmo `down`; as tags ficam em `caw.downtag` do clone de descida, I-1459) | só P | test_bugfix_main_fix_gives_qa_a_new_candidate_and_developer_its_descent (test-git-flow.sh); test_bugfix_resumes_after_each_step (test-git-flow.sh) | none |
| I-941 | Changelog refeito na descida | `lib/flow-down.sh:162-172`: `flow-bugfix.py down-changelog [--fix <label do fix, do log da versão>] [--top <label> [--date <hoje UTC>]] <ours> <theirs> > CHANGELOG.md`, `git add`: as seções do fix em ordem de versão abaixo das mais novas, as entradas do fix em Fixed da versão do topo, a nova candidata ou o título no topo, o Unreleased e as seções novas mantidos; falha: `die 1 "the CHANGELOG.md of the way down could not be made in $rel (above): the merge is left there; tell the human"` | fix: `caw_migration_merge` (`flow.sh:2053-2055`) chama `down_changelogs` (`1572-1588`): para cada linha de `caw.downchangelog` (`down_versions`, I-1459; `CHANGELOG.md` e `workspace/CHANGELOG.md`), `flow-bugfix.py down-changelog <opções> <ours> <theirs>` (`down_changelog_text`, `1557-1567`), escrito e `git add`; `"changelog: <file> of the way down written by flow-bugfix.py down-changelog <opções>"`; falha `die 1 "the changelogs of the way down could not be made in .work/clones/<dwork>/<clone> (above): the merge is left there; tell the owner"`; o fechamento do ciclo continua com o merge do git | difere: M dois changelogs (um por série) e só na descida de um fix | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh); test_bugfix_qa_makes_a_new_candidate_and_goes_down (test-git-flow.sh); test_bugfix_way_down_conflict_is_adapted_in_the_destination (test-git-flow.sh) | test_bugfix_qa (test-caw-work.sh); test_bugfix_main_with_a_candidate_in_qa (test-caw-work.sh); test_migration_fix_of_qa_mixed_way_down (test-caw-work.sh) |
| I-942 | Merge pelas situações das correções | `lib/flow-down.sh:175-180`: `already-fixed\|mixed` chamam `migration_merge_keep`; falha vira modo `code` | `flow.sh:2062`: mesma função | igual | test_bugfix_migration_already_fixed_synchronizes (test-git-flow.sh); test_bugfix_migration_mixed_keeps_the_lower_files (test-git-flow.sh) | test_migration_fix_of_qa_mixed_way_down (test-caw-work.sh); test_migration_a_synchronized_step_names_a_file_it_changes (test-caw-work.sh) |
| I-943 | Conflito no merge do passo | `lib/flow-down.sh:181-188`: `"conflict: the way down of $tag into $lower, in $rel: <arquivos>"`; `"next: adapt each file in the clone (the fix kept, the newer work of $lower kept, a version never lowered; the analysis package of the step: bash scripts/aiwp-cmds.sh bugfix analyze <work>), git add, git commit; then the gate (bash scripts/aiwp-cmds.sh gate <dwork>/<clone> --test \"<the build and the tests bash scripts/execute-before-commit.sh <rel> <its branch> origin/<lower> names>\"), gate --merge (no review: a way down has none), and bugfix down <work> again"`; `DOWN_CONFLICT=1` | `flow.sh:2064-2070` (fix) e `1821-1825` (produção): `"conflict: <arquivos>"`; `"next: adapt each file in .work/clones/<dwork>/<clone> keeping the fix and the newer work of $lower (...), the analysis package in .work/way-down/<work>/<lower>/, git add, git commit; then bash tests/caw-work.sh down $work names the proof of what the adaptation touches"`; devolve 11 | difere: textos e próximo passo; P nomeia o comando do pacote, M o escreve | test_bugfix_way_down_conflict_is_adapted_in_the_destination (test-git-flow.sh); test_bugfix_analyze_writes_the_way_down_package (test-git-flow.sh) | test_down_stops_on_a_conflict (test-caw-work.sh); test_migration_a_missing_outcome_is_named_at_the_step_and_fix_done (test-caw-work.sh) |
| I-1461 | Pacote de análise de uma descida em conflito | `cmd_bugfix_analyze` (`lib/flow-down.sh:392-414`), por repo: `fetch_repo`; não publicado: `"<path>: not published yet: no way down to analyze"`; descida feita: `"<path>: way down done: nothing to analyze"`; senão o passo pendente (`down_pending_step`) e `flow-bugfix.py package --repo --upper <carregado> --lower <ponta de baixo> --out .work/way-down/<work>/<chave do repo>/<lower>/` (feito de novo a cada vez: `index.txt`, `upper-tree.txt`, `base-tree.txt`, `fix.diff`, `lower.diff`, `conflicts.txt`), `"<path>: the way down <upper> -> <lower>, <12> into <12>: <pasta>/"` e um arquivo por linha; falha `die 1 "<path>: the package of the way down into <lower> could not be written (above)"` | automático no conflito: `down_package` (`flow.sh:1607-1616`, chamado em `1823` e `2067`): `flow-bugfix.py package --repo <clone> --upper <up> --lower refs/remotes/origin/<lower> --out .work/way-down/<work>/<lower>/` da raiz, refeito; o caminho entra na linha `next:` (I-943); falha: `"attention: the analysis package of the way down into <lower> could not be made (above)"` no stderr | difere: P por comando próprio; M escrito no conflito | test_bugfix_analyze_writes_the_way_down_package (test-git-flow.sh) | test_down_stops_on_a_conflict (test-caw-work.sh) |
| I-944 | Linha de migração após conflito | `lib/flow-down.sh:185`: `migration_conflict_line`, que agora nomeia também o pacote de análise do passo, `bash scripts/aiwp-cmds.sh bugfix analyze <work>` | `flow.sh:2069`: mesma função, com o comando do produto no texto (M não tem `bugfix analyze`; o pacote dele está na linha `next:`, I-943) | igual | test_bugfix_migration_main_fix_goes_to_developer_by_the_code (test-git-flow.sh) | none |
| I-945 | Correção a adaptar que o git mergeou limpo | `lib/flow-down.sh:189-193`: `migration_adapt_line <carregado> <upper> <rel> <work>`; `"next: apply the instructions of the guide in the clone, git add, git commit; then record each outcome (bash scripts/aiwp-cmds.sh bugfix migration <work> outcome --id <C-n> --step <lower> merged\|synchronized\|adapted; ...); then the gate (... --test \"<the build and the tests bash scripts/execute-before-commit.sh <rel> <its branch> origin/<lower> names>\"), gate --merge (no review: a way down has none), and bugfix down <work> again"`; sai 0 | `flow.sh:2072-2075`: mesma linha e `"next: apply the instructions of the guide in .work/clones/... ; then record each outcome (bash tests/caw-work.sh migration ...); then bash tests/caw-work.sh down $work names the proof ..."`; devolve 11, sai 1 | difere: exit 0 vs 1; textos | test_bugfix_migration_adapt_leaves_the_merge_to_the_session (test-git-flow.sh) | test_migration_adapt_is_left_to_the_session (test-caw-work.sh) |
| I-946 | Commit do merge do passo | `lib/flow-down.sh:194-200`: `-m "chore(release): take $tag down to $lower" -m "Merges $upper at <12> into $lower: the way down of $FIX_BRANCH.[ By its migration record and version, <nota>.]" -m "[#automatic-agent-commit]"`, a nota com a da migração e `"<lower> becomes <tag>"` (ação `tag`) ou `"the version being built on <lower> becomes <label>"` (ação `title`); falha `die 1 "... could not be made in $rel (above): tell the human"`; `"way down: merged <12> of $upper into $rel"` | `flow.sh:2077-2080`: `-m "Merge $upper <12> into $lower: the way down"` [+ `-m "By its migration record, <note>."`], sem marcador; falha `die 1 "... tell the owner"`; `1827`: `"merged: $upper <12> into $dbranch, pushed by the clone's hooks"` | difere: mensagem do commit e marcador | test_bugfix_migration_merge_steps_record_merged (test-git-flow.sh) | test_migration_fix_of_qa_mixed_way_down (test-caw-work.sh) |
| I-947 | Resultados do passo gravados pelo script | `down_outcomes` (`lib/flow-down.sh:116-119`, `156`, `201`): `migration_step_outcomes`; commits em `custom/`, push por `index_push` | `caw_migration_outcomes` (`flow.sh:1828`, `2086-2091`): mesma função; commits no clone de descida, push pelos hooks | difere: onde o commit nasce | test_bugfix_migration_merge_steps_record_merged (test-git-flow.sh) | test_migration_fix_of_qa_mixed_way_down (test-caw-work.sh) |
| I-948 | Guia do passo impresso | `lib/flow-down.sh:238-245`: uma vez por `<lower>` por execução (`DOWN_GUIDED`), só se o carregado não está no clone e a lib carregou | `flow.sh:2059`: a cada `caw_migration_merge` | difere: uma vez por destino por execução vs a cada merge | test_bugfix_migration_merge_steps_record_merged (test-git-flow.sh) | test_migration_fix_of_qa_mixed_way_down (test-caw-work.sh) |
| I-949 | Merge do passo ainda não commitado | `lib/flow-down.sh:246-251`: `"conflict: the way down of $tag into $lower, in <rel>, is not committed yet: <arquivos>"`; `"next: adapt each file, git add, git commit in the clone (the analysis package of the step: bash scripts/aiwp-cmds.sh bugfix analyze <work>); then the gate, gate --merge (no review: a way down has none), and bugfix down <work> again"`; `DOWN_CONFLICT=1` | `flow.sh:1769`: `die 1 ".work/clones/$dwork has files not committed (a conflict not committed?); nothing moved"` | difere: texto | test_bugfix_way_down_conflict_is_adapted_in_the_destination (test-git-flow.sh) | test_down_stops_on_a_conflict (test-caw-work.sh) |
| I-950 | Próximo passo dito à sessão | `lib/flow-down.sh:258`: `"next: the way down of $tag into $lower is in <rel> (<b>): bash scripts/aiwp-cmds.sh gate <dwork>/<clone> --test \"<the build and the tests bash scripts/execute-before-commit.sh <rel> <b> origin/<lower> names>\", with no review (a way down has none), bash scripts/aiwp-cmds.sh gate --merge <dwork>/<clone> <sha> (under the same /bugfix --merge), then bash scripts/aiwp-cmds.sh bugfix down <work>"` | `flow.sh:1833-1839`: produção `"next: bash tests/caw-work.sh down $work publishes it: a clean merge carries commits already proven, no proof"`; fix: a linha de `fix_tests` (`<clone> <branch> origin/<lower> 1`, I-1482) e `"next: those tests, then bash tests/caw-work.sh down $work publishes it: a clean merge records no plan"`; devolve 10 | difere: manda ao gate vs manda rodar down de novo; os dois nomeiam os testes de `execute-before-commit.sh` | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh) | test_migration_fix_of_qa_mixed_way_down (test-caw-work.sh) |
| I-951 | Quem publica o passo | o gate: `gate` + `gate --merge` (`aiwp-gate.sh`), fora deste comando | `down_step` (`flow.sh:1767-1793`), na próxima execução de `down` | difere: o gate vs o próprio down | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh) | test_bugfix_main_and_its_way_down (test-caw-work.sh) |
| I-1462 | Um passo da descida não tem revisão | dito nas linhas `next:` (`lib/flow-down.sh:184`, `191`, `248`, `258`: `"no review: a way down has none"`) | só na usage (`caw-work.sh:388`: `"A step has no review, adapted or not (bugfix-flow BR-15): only those tests"`); nenhuma linha de `down` fala de revisão | difere: P diz na linha `next:`; M só na usage | test_bugfix_way_down_conflict_is_adapted_in_the_destination (test-git-flow.sh) | test_migration_an_adapted_step_merges_with_the_next_fix (test-caw-work.sh) |
| I-952 | Clone de descida feito pelo script | (gate) | `flow.sh:1768`: `clone_branch` ou `die 1 ".work/clones/$dwork/<clone> is not a clone made by this script"` | só M | none | none |
| I-953 | Passo enviado como está | (gate) | `flow.sh:1773-1775`: `fetch_origin` (`die 1 "could not fetch origin; nothing moved"`); `origin/<b>` = HEAD, senão `die 1 "the way down is not pushed as it is here: bash tests/caw-work.sh push $dwork, then this again; nothing moved"` | só M | none | none |
| I-954 | Passo contém o commit de cima | (gate) | `flow.sh:1776-1777`: `die 1 ".work/clones/$dwork does not hold $upper at <12> ($upper moved since it opened): close it (close $dwork --discard) and run this again; nothing moved"` | só M | none | none |
| I-955 | Trava de merge no passo | (gate) | `flow.sh:1778`: `flow_require_own_commits <root> <dclone> <b> <lower>` | só M | none | none |
| I-956 | Branch de baixo dentro do passo | (gate) | `flow.sh:1779-1780`: `die 1 "$lower moved since the way down opened: merge origin/$lower into .work/clones/$dwork, then this again; nothing moved"` | só M | none | none |
| I-957 | Verificação do índice de `maintainers/` | — | `index_check_changed` (`flow.sh:1781-1782`): `die 1 "the index check fails in .work/clones/$dwork (above): a person, never the model, fixes the index there ...; nothing moved"`; após o merge (`1829-1832`): `"next: the index check failed after the merge (above): ..."`, devolve 11 | só M | none | none |
| I-958 | Prova: o passo foi adaptado? | (o gate roda `--test`) | `down_adapted` (`flow.sh:219-224`): `git merge-tree --write-tree --no-messages <lower> <up>` comparado com HEAD, exclui `migration/`; falha: `die 1 "the adaptation of .work/clones/$dwork could not be judged (git merge-tree --write-tree, git 2.38 or later); nothing moved"` (`1850-1851`) | só M | none | test_down_stops_on_a_conflict (test-caw-work.sh) |
| I-959 | Prova: arquivos sincronizados não contam | — | `caw_migration_synced` (`flow.sh:1853-1857`, `2116-2138`): `"proof: kept as $lower has them, by the corrections synchronized on the step: <arquivos>"` | só M | none | test_migration_fix_of_qa_mixed_way_down (test-caw-work.sh) |
| I-960 | Prova: merge limpo | — | `flow.sh:1863-1870`: `git config --unset caw.proof`; produção `"proof: a clean merge of $lower and <12>: commits already proven, no proof"`; fix `"proof: a clean merge of $lower and <12>: no plan to record; its tests were named when it merged"` | só M | none | test_migration_fix_of_qa_mixed_way_down (test-caw-work.sh); test_bugfix_main_with_a_candidate_in_qa (test-caw-work.sh) |
| I-1463 | Changelog escrito pelo fluxo não pede prova | — (o gate prova o passo pelos testes dados) | `down_changelogs_kept` (`flow.sh:1592-1602`), em `down_prove` (`1858-1862`): cada changelog de HEAD igual ao texto que `down-changelog` faz de novo sobre `origin/<lower>` sai dos arquivos adaptados | só M | none | test_bugfix_main_with_a_candidate_in_qa (test-caw-work.sh) |
| I-961 | Prova: plano do passo adaptado | — | fix: `down_plan <lower>` (`flow.sh:263-265`): só `bash tests/check.sh --validations --base origin/<lower> --i18n-pending`; `"proof: the adaptation touches <arquivos>: the validations and its tests, never a whole area proof"`, `"proof: run in the clone: <plano>"` e a linha de `fix_tests` (nível 1) (`1877-1883`); produção: `down_plan_areas` (`232-258`) com as provas das áreas (`python3 -I -B tests/proofs.py --root <clone> list --json` e `areas`; stderr `"the areas of tests/proofs.json could not be read in the way-down clone"`; `die 1 "the plan of the proof of ... could not be made (above); nothing moved"`), `"proof: the adaptation touches <arquivos>: the validations and the proofs of their areas (tests/proofs.json)"` (`1872-1876`); `git config caw.proof <plano>`; `proof_require` (`1884`) | só M | none | test_down_stops_on_a_conflict (test-caw-work.sh); test_migration_a_missing_outcome_is_named_at_the_step_and_fix_done (test-caw-work.sh); test_migration_an_adapted_step_merges_with_the_next_fix (test-caw-work.sh) |
| I-962 | Termos e commit levado à raiz no passo | — | `flow.sh:1784-1785`: `flow_scan` (I-876) e `flow_take_to_root` (I-877) | só M | none | test_bugfix_and_down_take_accept_terms (test-caw-work.sh) |
| I-963 | Push do passo | gate `--merge` (usage `lib/flow-bugfix.sh:96-103`; `aiwp-gate.sh:906-968` `down_tags`, `973-` `move_with_tags`): o branch de baixo e as tags do passo (I-1457) num push (atômico, ou um ref por vez, o branch primeiro); qa protegido: PR de `bugfix-qa/<branch do passo com / -> ->` | `down_publish <sha> <lower> <passo> <tags>` (`flow.sh:1459-1466`): developer `flow_publish <sha> <tags> <sha>:refs/heads/developer` (atômico, ou uma ref por vez; textos `862-863`); qa: `flow_publish_or_pr <sha> <tags> qa <flow_pr_branch bugfix-qa <passo>> "Way down: <passo> into qa"`, nada marcado antes do merge do PR | difere: quem publica; textos | test_bugfix_protected_main_and_qa_go_through_pull_requests (test-git-flow.sh); test_bugfix_main_fix_gives_qa_a_new_candidate_and_developer_its_descent (test-git-flow.sh) | test_bugfix_main_protected_goes_through_pull_requests (test-caw-work.sh); test_bugfix_main_with_a_candidate_in_qa (test-caw-work.sh) |
| I-964 | Log do passo | (log do gate: `recorded ... tip=`) | `flow.sh:1404`, `1741`, `1788`: `flow_log down done "upper= lower= sha=[ squash=<sha>][ tag=<tags com ,>]"` | só M | none | none |
| I-965 | Branch do passo sai e mensagem final do passo | (gate) | `flow.sh:1789-1792`: `delete_remote_branch` (I-890); `"way down: $lower at <12> (merged $upper <12>)[, tagged <tags>]; <nota>"`, a nota de `down_close_note` (`1421-1425`): fix `"its close comes at fix done"`, produção `"close it once it is done: bash tests/caw-work.sh close $dwork"`; então `down_homologation` (I-1464) | só M | none | test_bugfix_main_and_its_way_down (test-caw-work.sh); test_bugfix_main_with_a_candidate_in_qa (test-caw-work.sh) |
| I-1464 | Linha da homologação que recomeça | o gate, depois do merge de um passo que fez candidato (`aiwp-gate.sh:1124-1125`): `"homologation: restarts on $DOWN_CANDIDATE"` | `down_homologation` (`flow.sh:1751-1757`), depois de cada passo publicado (`1792`, `1746`): `"homologation: restarts on <tags de versão de DOWN_TAGS>"`, as de descida de fora | difere: P pelo gate; M pelo `down` | test_bugfix_main_fix_gives_qa_a_new_candidate_and_developer_its_descent (test-git-flow.sh) | test_bugfix_main_with_a_candidate_in_qa (test-caw-work.sh); test_bugfix_main_protected_qa_squash_leaves_the_descent_tag (test-caw-work.sh) |
| I-966 | Limpeza de PRs e branches de passo mergeados | `fix_leave_branch` (publicação) e o gate (passos) | `down_leave_merged` (`flow.sh:1369`, `1684-1696`): `flow_pr_leave_all <root>`; para `qa` e `developer`, apaga o branch do clone `<work>-to-<lower>` cujo HEAD já está em `origin/<lower>` e ainda existe no remoto | difere: fix_leave_branch e o gate vs down_leave_merged | test_bugfix_protected_main_and_qa_go_through_pull_requests (test-git-flow.sh) | test_bugfix_main_protected_goes_through_pull_requests (test-caw-work.sh) |
| I-1465 | Passo num branch protegido mergeado por squash | o gate (`aiwp-gate.sh:935-942`, `1068`): o PR do passo mergeado por squash (o branch de baixo tem a árvore, não o commit) recebe a tag de descida da versão que o passo carrega no commit que o branch tomou, `"<descent>: the way down of <tag> into <lower>, its pull request merged by a squash"`; daí em diante a descida é lida da tag (I-927) | `down_squashed` (`flow.sh:1704-1747`, chamado em `1387`): para `<lower>` não developer, o PR do passo (`flow_pr_sha`) mergeado numa ponta que não contém seu commit (`flow_pr_merged_tip`): as tags do passo (`down_tags_set`), `down/<vm carregada>` e, se `<up>` tem tag `v`, `down/<v>`, mensagem `"<descent>: the way down of <tag> into <lower>, its pull request merged by a squash"`, num push (`flow_publish`); `caw.held`/`caw.heldfrom` no clone de descida (lidos por `close_losses`); `flow_log down` com `squash=`; o branch do passo sai do remoto; `"way down: <lower> took <12> by a squash at <12>[, tagged <tags>]; <nota de fechamento>"`; sem `vm`: `"attention: <12> holds no vmX.Y.Z: <lower> gets no descent tag; bash tests/caw-work.sh regularize <upper> <lower> ends its way down afterwards"` | difere: P pelo gate e o held no fim; M pelo `down` no passo seguinte | test_bugfix_way_down_accepts_a_squash_merge (test-git-flow.sh); test_bugfix_closed_cycle_squash_keeps_the_descent_tag_below (test-git-flow.sh) | test_bugfix_main_protected_qa_squash_leaves_the_descent_tag (test-caw-work.sh) |
| I-1466 | Tag de descida mantida | o gate (`aiwp-gate.sh:945-953`): uma tag de descida que um commit que o sha tem já carrega (o squash do passo de cima, marcado então, a mesma versão levada adiante) é a do passo: mantida onde está, nunca feita de novo; `"kept: <descent> on <12>, which <lower> holds now (the squash of the step above, tagged then): the way down of <tag> is recorded there"` | `down_tags_set` (`flow.sh:1489-1494`): a mesma regra; `"kept: <descent> on <12>, which developer gets with <12> (the squash of the step above, tagged then)"` | difere: texto | test_bugfix_closed_cycle_squash_keeps_the_descent_tag_below (test-git-flow.sh) | test_bugfix_main_protected_qa_squash_leaves_the_descent_tag (test-caw-work.sh) |
| I-967 | Passos por execução e saída com passos restantes | `fix_down` (`lib/flow-down.sh:345-353`): um passo por repo; `"fix not done: <n> way-down step(s) left; it ends when the last one is merged"`, exit 0; com conflito: `die 1 "stopped: a conflict of the way down to adapt in its clone (above)"` | `cmd_down` `flow.sh:1367-1416`: laço; um passo tomado por squash (`down_squashed`, `1387`, I-1465) segue; publicado (0) segue; merge feito (10) segue só se veio de um passo direto, senão sai 0; outro: sai 1 | difere: um passo por repo e sai 0 vs laço com códigos 0/10/1 | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh); test_bugfix_way_down_conflict_is_adapted_in_the_destination (test-git-flow.sh) | test_bugfix_main_and_its_way_down (test-caw-work.sh); test_bugfix_main_protected_qa_squash_leaves_the_descent_tag (test-caw-work.sh) |
| I-968 | Verificação de fechamento do fix | `down_close_repo` (`lib/flow-down.sh:264-294`): `flow_close_check <src> <target> <v> --branch <fix> [--tag] --down` + cada `<lower>` (o commit, ou abaixo de um squash o da tag de descida da versão que o passo carrega, `280`); `"pending: <path>: ..."`; `flow_log close passed\|failed`; falha `die 1 "the fix stands, but its closing check found what is pending (above) in ...: settle it, and bugfix down <work> again ends it"` (`356`); ok `"closing check: passed"` (`357`) | `flow.sh:1372`: `flow_close_check <root> developer <origin/developer> --down \|\| return 1` (o `--down` pela tag de descida também), sem mensagem própria | difere: P confere tag, branch e cada degrau; M só developer | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh); test_bugfix_way_down_accepts_a_squash_merge (test-git-flow.sh) | test_bugfix_qa (test-caw-work.sh) |
| I-1467 | Commit da base que tem o passo, gravado no clone de descida | `down_mark_held` (`lib/flow-down.sh:300-323`), chamado no `fix done` (`332`): em cada clone de descida cujo branch a base não tem por ancestralidade, grava `aiwp.held <commit da base>` dado pela tag de descida da versão que o passo carrega (`down_held`), nunca pelo conteúdo; falha: `"attention: could not record aiwp.held in <clone>: its close names its branch"`; `close_losses` o lê como o branch na base (`aiwp-cmds.sh:1960-1982`) | `down_squashed` grava `caw.held` e `caw.heldfrom` no momento do squash (`flow.sh:1735-1738`); `close_losses` de M os lê (`caw-work.sh:2421-2422`) | difere: momento (fix done vs squash) e chaves | test_bugfix_way_down_accepts_a_squash_merge (test-git-flow.sh) | test_bugfix_main_protected_qa_squash_leaves_the_descent_tag (test-caw-work.sh) |
| I-969 | Registros de migração no fim do fix | `lib/flow-down.sh:358-361`: `migration_missing` por `<lower>` e `migration_status ... done` (em `custom/`) | `caw_migration_publish` (`flow.sh:1771`, `2098-2111`) na publicação do último passo (developer): `migration_step_check`, `migration_missing` (qa só para fix de main; developer), `migration_status done` commitado no clone de descida; em `fix done`, `caw_migration_left` (`2033-2038`): `"migration: the record of <work> ends <status> on developer: the outcomes it lacks were not recorded (bash tests/caw-work.sh migration <work> show, from a clone of it)"` | difere: momento, local e linha extra do M | test_bugfix_migration_fix_done_names_a_missing_outcome (test-git-flow.sh) | test_migration_a_missing_outcome_is_named_at_the_step_and_fix_done (test-caw-work.sh); test_migration_a_record_left_open_is_named_at_fix_done (test-caw-work.sh) |
| I-1468 | Fechamento das works do fix no `fix done`, tudo ou nada | `down_close_works` (`lib/flow-down.sh:330-341`), em `fix_down` depois da verificação e da migração (`362-363`): a work do fix e cada `<work>-to-<lower>` ainda em `.work/clones/`, por `bash scripts/aiwp-cmds.sh _close-check` (só leitura, tudo ou nada): passou, uma linha `"close: <work>"` cada, e a sessão roda o rodapé e `close <work>` de cada uma; alguma perderia algo: as linhas de close (`"refused: closing .work/clones/<work> would lose:"` e uma por clone), nada fechado em nenhuma e `die 1 "the fix stands (published and taken down), but closing its works would lose what is above: nothing is closed in any of them; commit or push it there (or settle it), then bugfix down <work> again lists the works to close"`, a ordem não gasta | `down_close_works` (`flow.sh:1433-1440`), em `cmd_down` (`1375-1376`), antes de `"fix done"`: `close_check_works` (`caw-work.sh:2447-2465`) com `close_losses` (`2399-2441`) sobre `<work>`, `<work>-to-qa` e `<work>-to-developer` presentes, só leitura; passa: `"close: <work>"` por work; senão `"refused: closing .work/clones/<work> would lose:"` com as linhas do close e `die 1 "the fix stands (published and taken down), but closing its works would lose what is above: nothing is closed in any of them; commit or push it there (or settle it), then bash tests/caw-work.sh down $work again lists the works to close"`, a ordem não gasta; o `caw.held` vem do passo (I-1465), não do fim | difere: P marca o held no fim; textos | test_bugfix_fix_done_lists_the_works_to_close_all_or_none (test-git-flow.sh) | test_bugfix_main_and_its_way_down (test-caw-work.sh); test_bugfix_qa (test-caw-work.sh); test_bugfix_main_protected_goes_through_pull_requests (test-caw-work.sh); test_bugfix_main_protected_qa_squash_leaves_the_descent_tag (test-caw-work.sh); test_migration_an_adapted_step_merges_with_the_next_fix (test-caw-work.sh) |
| I-970 | Mensagem de fim | `lib/flow-down.sh:364`: `"fix done: $FIX_BRANCH on <paths>"`, depois de `down_close_works` passar (`362-363`) | `flow.sh:1377`: `"fix done"`, depois de `down_close_works` (I-1468) | difere: texto | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh); test_bugfix_fix_done_lists_the_works_to_close_all_or_none (test-git-flow.sh) | test_bugfix_qa (test-caw-work.sh); test_bugfix_main_and_its_way_down (test-caw-work.sh) |
| I-971 | Ordem gasta | `lib/flow-down.sh:365`: `flow_order_note fixed <work>`, só depois de `down_close_works` passar | `flow.sh:1378`: `flow_order_note fixed <work>`, depois de `"fix done"`; um check de works que falha não gasta a ordem | igual | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh); test_bugfix_fix_done_lists_the_works_to_close_all_or_none (test-git-flow.sh) | test_bugfix_main_and_its_way_down (test-caw-work.sh) |
| I-972 | Fechamento do ciclo de uma produção | (em `promote main`, `lib/flow-cycle.sh`, outro escopo) | `flow.sh:1373`: `flow_order_note promoted cycle-closed`; `"cycle closed"` | só M | none | test_promote_main_and_the_cycle_close (test-caw-work.sh); test_down_stops_on_a_conflict (test-caw-work.sh) |
| I-973 | Checagem de migração na publicação de um passo | `gate_migration_step` (`aiwp-gate.sh:1172-1184`): `migration_step_check` com chave `projects/<path>` e carregado tirado do nome do branch | `caw_migration_publish` (`flow.sh:2101-2104`): `fetch_origin` (`"attention: migration: origin could not be fetched into .work/clones/<work>-to-<lower>: the record is not checked"`) e `migration_step_check` com chave `claude-cli-agents-workspace` | difere: quem chama | test_bugfix_migration_fast_forward_step_recorded_by_the_gate (test-git-flow.sh); test_bugfix_migration_adapt_leaves_the_merge_to_the_session (test-git-flow.sh) | test_migration_a_synchronized_step_names_a_file_it_changes (test-caw-work.sh) |
| I-974 | `--accept-terms` na descida | — | `flow.sh:1349-1352`: `FLOW_ACCEPT_TERMS=1`, usado em `flow_scan` do passo | só M | none | test_bugfix_and_down_take_accept_terms (test-caw-work.sh) |
| I-1429 | Resultados de um passo que pode ser fast-forward, com registro | `down_merge` faz `merge --ff-only` antes de olhar o modo quando a versão de baixo não muda e grava `merged` para todas as correções (`down_outcomes "$lower" merge`), qualquer que seja a situação (adapt, already-fixed) (`lib/flow-down.sh:153-157`; `lib/flow-migration.sh:654`) | com registro `published`, o passo passa por `caw_migration_merge` com `merge --no-ff --no-commit` e aplica o modo: `adapt` fica para a sessão (11), `already-fixed`/`mixed` mantêm os arquivos de baixo e gravam `synchronized` (`flow.sh:1393-1395`, `1410`, `2050-2076`, `2086-2090`) | difere: P ignora as situações num ff; M as aplica | test_bugfix_migration_fast_forward_step_records_merged (test-git-flow.sh) | test_migration_fix_of_main_fast_forward (test-caw-work.sh) |
| I-1430 | Cópia do registro lida no passo da descida | `down_repo` lê o registro único e vivo de `custom/migration/` (`migration_repo`, `lib/flow-migration.sh:50`, `303`) antes do merge, só se o clone ainda não tem o commit carregado (`lib/flow-down.sh:237-244`); todos os passos escrevem no mesmo arquivo | `caw_migration_merge` lê `migration/` do clone de descida depois do `merge --no-commit`: a cópia que o branch de cima trouxe, unida à de baixo pelo driver de merge (`flow.sh:2045`, `2050-2061`); cada branch guarda só os resultados dos próprios passos | difere: cópia única em `custom/` vs cópia por branch lida no merge | test_bugfix_migration_merge_steps_record_merged (test-git-flow.sh) | test_migration_an_adapted_step_merges_with_the_next_fix (test-caw-work.sh) |
| I-1431 | Dono e primeiro push do clone de descida | `_open-way-down` passa por `cmd_open`: `aiwp.session` (`own_clone`, `aiwp-cmds.sh:1551`), `.env` copiados (`1618`) e push do branch de descida na abertura, `pushed: <b>` (`1621-1622`), antes do merge | `down_step` (`flow.sh:1798-1809`): sem `own_clone` (nenhum `caw.session`) e sem push na abertura; o branch só sobe pelos hooks depois do commit de merge (`1827`); num conflito ou adapt (11), nada fica no remoto | difere: P registra o dono e empurra na abertura; M não | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh) | none |
| I-1432 | Colisão do nome da função `cmd_down` | `cmd_down` de `aiwp-cmds.sh:2520` (parar a cópia Docker) | `cmd_down` de `flow.sh:1347` (descida do fix e fechamento do ciclo), carregada em `caw-work.sh` | difere: mesma função com outro sentido; colide numa união dos scripts (como `down_plan`) | none | none |
| I-1433 | Falha do fast-forward no clone de descida | `down_merge`: `die 1 "the fast-forward of <rel> to <12> failed"` (`lib/flow-down.sh:154`) | — (M nunca faz ff no clone de descida) | só P | none | none |
| I-1469 | `bugfix analyze`: argumentos e pré-condição | `cmd_bugfix_analyze` (`lib/flow-down.sh:386-391`): `$# -ne 1`: `die 2 "usage: bugfix analyze <work>"`; sem `.work/merges/.fixes/<work>`: `die 1 "no fix of <work> published: nothing goes down yet (bash scripts/aiwp-cmds.sh bugfix publish <work> first)"`; `fix_read`; sem ordem nem trava (só leitura, fora o pacote) | — (M não tem comando: o pacote é escrito no conflito, I-1461) | só P | test_bugfix_analyze_writes_the_way_down_package (test-git-flow.sh) | none |
| I-1470 | `regularize`: despacho, usage e ajuda | `aiwp-flow.sh:573`: `bugfix regularize <repo> <upper> <lower>` chama `cmd_bugfix_regularize` (`lib/flow-down.sh:422`); usage `aiwp-flow.sh:24` e `aiwp-cmds.sh:339`, `346`; sem `--help` próprio | `caw-work.sh:2936`: `regularize` chama `cmd_regularize` (`flow.sh:1623`); `regularize --help\|-h` imprime a usage (`1624`); usage `caw-work.sh:419-425`, o parágrafo de abertura (`26`) e o exemplo (`526`) | difere: P subcomando de bugfix com `<repo>`; M comando de topo, um repo | none | test_usage (test-caw-work.sh) |
| I-1471 | `regularize`: argumentos e o par da descida | `lib/flow-down.sh:424-426`: `$# -ne 3`: `die 2 "usage: bugfix regularize <repo> <upper> <lower>"`; par fora de `flow_down_pairs`: `die 2 "<upper> <lower> is a step of the way down of the table (main -> qa, qa -> developer), not <u> -> <l>"` | `flow.sh:1625-1632`: `$# -ne 2`: `die 2 "usage: regularize <upper> <lower> (a pair of the way down: main qa, qa developer)"`; par fora de `flow_down_pairs`: `die 2 "usage: regularize <upper> <lower>: a pair of the way down (main qa, qa developer), not <u> <l>"` | difere: `<repo>` e textos | test_bugfix_squash_by_hand_stays_pending_until_regularized (test-git-flow.sh) | test_regularize_a_way_down_taken_by_another_route (test-caw-work.sh) |
| I-1472 | `regularize`: ordem do dono e trava | `lib/flow-down.sh:429-434`: `flow_order_require "$root" bugfix any` (um `/bugfix` de qa, main ou `--merge`); `flow_lock "$root" <src> "bugfix regularize <u> <l>" "regularize-<u>-<l>"` | `flow.sh:1634-1635`: `flow_require_order bugfix any` (só em sessão, textos de M, I-855); `flow_lock "$root" "$root" regularize "regularize-<u>-<l>"` | difere: raiz das ordens, rótulo da trava | test_bugfix_squash_by_hand_stays_pending_until_regularized (test-git-flow.sh) | test_regularize_a_way_down_taken_by_another_route (test-caw-work.sh) |
| I-1473 | `regularize`: nada a fazer | `lib/flow-down.sh:435-444`: `fetch_repo`; sem `<upper>` ou `<lower>`: `die 1 "<path> has no <u> or no <l>: no way down to regularize; nothing moved"`; `git-flow.py way-down` diz feito (ancestral ou tag de descida): `"regularized already: <path>: <saída>; nothing moved"`, exit 0 | `flow.sh:1636-1643`: `fetch_root` e `fetch --tags` (falhas `die 1 "... ; nothing moved"`); `origin has no <b>; nothing moved`; `<upper>` ancestral de `<lower>`: `"regularize: <lower> holds <upper> (<12>): no way down pending, nothing to regularize"`, exit 0; a tag de descida já no remoto: segue (I-1476), `"regularize: <descent> is on the remote already, on <lower> <12>"`, exit 0 | difere: textos; M confere o conteúdo de novo na retomada | test_bugfix_squash_by_hand_stays_pending_until_regularized (test-git-flow.sh) | test_regularize_a_way_down_taken_by_another_route (test-caw-work.sh) |
| I-1474 | `regularize`: qual tag de descida | `lib/flow-down.sh:445-450`: a primeira tag que `git-flow.py way-down` nomeia em `"there is no ..."`; sem nenhuma: `die 1 "<path>: <u> has no version to take down to <l> (...): nothing to regularize; nothing moved"`; versão por `descent --parse` | `flow.sh:1647-1659`: a de `git-flow.py way-down`, a da série `vm` entre as que nomeia (`"done: ... exists"`: a que existe); sem nenhuma: `die 1 "<upper> (<12>) holds no version of the maintenance (vmX.Y.Z) to take down to <lower> (...): no descent tag to make; nothing moved"`; versão por `descent --parse` | difere: M escolhe a série `vm`; textos | test_bugfix_squash_by_hand_stays_pending_until_regularized (test-git-flow.sh) | test_regularize_a_way_down_taken_by_another_route (test-caw-work.sh) |
| I-1475 | `regularize`: recusa quando o branch de baixo não tem o conteúdo | `lib/flow-down.sh:451-456`: `git merge-tree --write-tree <low> <up>` diferente da árvore de `<low>` (ou conflito): `die 1 "refused: <path>: <l> does not hold the changes of <u>: merging <u> into <l> would change <até 10 arquivos\|it (a conflict)>; take it down by the flow (bugfix down) instead; nothing moved"` | `flow.sh:1660-1666`: conflito: `die 1 "merging <u> (<12>) into <l> (<12>) conflicts: <l> does not hold its content; the way down is due (bash tests/caw-work.sh down <the work of the fix>), not a regularization; nothing moved"`; árvore diferente: `die 1 "merging ... changes <n> file(s) of <l>: ..."` | difere: textos; P nomeia os arquivos, M conta | test_bugfix_squash_by_hand_stays_pending_until_regularized (test-git-flow.sh) | test_regularize_a_way_down_taken_by_another_route (test-caw-work.sh) |
| I-1476 | `regularize`: a tag de descida feita e enviada sozinha | `lib/flow-down.sh:457-473`: `tag_check`; reusa a do remoto ou a local, senão `tag_object` com `"<descent>: the way down of <versão> into <l>, regularized (made outside the flow; its changes already in <l>)"`; `push_refs` só da tag (`die 1 "the remote of <path> refused <descent> (above); nothing moved"`); tag local; `flow_local_destination`; `"regularized: <path>: <descent> on <l> at <12>: the way down <u> -> <l> is done"`; sem log | `flow.sh:1667-1678`: mensagem `"<descent>: <l> <12> holds the content of <u> <12> (<versão>), regularized"`, `flow_tags_set <low> <descent>` (`tag_check`/`tag_object`); `push_refs` só da tag (`die 1 "the remote refused <descent> (above): nothing moved; tell the owner"`); `"regularized: <descent> on <l> at <12> (merging <u> <12> changes nothing of it)"`; `flow_local_tags`; `flow_log regularized done "upper= lower= tag= sha="`; por fim `"way down: <u> -> <l> <saída de git-flow.py way-down>"` | difere: mensagem da tag, textos, log e a linha final de M | test_bugfix_squash_by_hand_stays_pending_until_regularized (test-git-flow.sh) | test_regularize_a_way_down_taken_by_another_route (test-caw-work.sh) |

### 1.32 migration

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-975 | Despacho | `bugfix migration <work> ...`: `cmd_bugfix_migration` (`lib/flow-bugfix.sh:457-462`) carrega a lib (`die 1 "scripts/lib/flow-migration.sh not found"`) e chama `migration_bugfix "$root" "$@"` | `migration <work> ...`: `cmd_migration` (`flow.sh:1985-1998`), `caw-work.sh:2937` | difere: caminho de comando | test_open_fix_main_records_its_migration (test-aiwp-cmds.sh) | test_migration_open_and_command (test-caw-work.sh) |
| I-976 | Ajuda | `bugfix migration --help` cai em `$# < 3`: `error: usage: bugfix migration <work> create\|suggest\|record\|outcome\|status\|check\|show\|corrections [args] (bugfix --help)`, exit 2 | `flow.sh:1986`: `migration --help\|-h` imprime o usage | difere: --help vira erro de uso exit 2 vs imprime o usage | none | none |
| I-977 | Faltando subcomando | `migration_bugfix` `lib/flow-migration.sh:230-231`: stderr `"error: <usage>"`, devolve 2 | `flow.sh:1987-1988`: `die 2 "usage: migration <work> create\|suggest\|record\|outcome\|status\|check\|show\|corrections [args]"` | difere: texto | none | test_migration_open_and_command (test-caw-work.sh) |
| I-978 | Validação de `<work>` | `lib/flow-migration.sh:233-234`: regex local; `"error: <work> must be <yyyy-mm-dd>-<kebab-slug>: $work"`, devolve 2 | `flow.sh:1989`: `is_work_name` (regra do produto), mesmo texto, exit 2 (antes e de novo dentro de `migration_bugfix`) | difere: fonte da regra | none | none |
| I-979 | Subcomando desconhecido | `lib/flow-migration.sh:268`: depois de ler os clones; `"error: <usage>"`, devolve 2 | `flow.sh:1990`: antes de tudo, `die 2 "<usage_line>"` | difere: momento e texto | test_open_fix_main_records_its_migration (test-aiwp-cmds.sh) | test_migration_open_and_command (test-caw-work.sh) |
| I-980 | Escritor ou biblioteca ausentes | `lib/flow-migration.sh:238`: `"error: scripts/flow-migration.py not found"`, devolve 1 | `caw_migration_lib` `flow.sh:1901-1905`: `"attention: migration: workspace/scripts/flow-migration.py or workspace/scripts/lib/flow-migration.sh not found: the records of the fix are left aside"`, e `cmd_migration` sai 1 | difere: texto | none | none |
| I-981 | Repositório da pasta de migração | `migration_repo` = `<root>/custom` (`lib/flow-migration.sh:50`); precisa ser topo git: `"error: custom/ is not a git repo: the migration records live in custom/migration/"`, devolve 1 (`239-240`) | `caw_migration_clone` (`flow.sh:1955-1975`) + `caw_migration_at` (`1928-1934`): create/suggest/record no clone do fix; `outcome --step <x>` primeiro o clone `<work>-to-<x>`; o resto, o mais novo entre `-to-developer`, `-to-qa` e o do fix; nenhum: `die 1 "no clone of the fix of <work>: .work/clones/<work> (open fix-qa/<slug> or fix-main/<slug>), nor a way-down clone of it"` | difere: custom/ vs clone do fix ou de descida | test_open_fix_main_records_its_migration (test-aiwp-cmds.sh) | test_migration_open_and_command (test-caw-work.sh); test_migration_adapt_is_left_to_the_session (test-caw-work.sh) |
| I-982 | Formato da pasta | `custom/migration/index.json` + `custom/migration/<projeto>/<work>.md` (`MIGRATION_FLAT=0`) | `<clone>/migration/index.json` + `migration/<work>.md` (`MIGRATION_FLAT=1`, `create --flat`; `flow.sh:1911-1913`) | difere: por projeto vs plano (flat) | test_open_fix_main_records_its_migration (test-aiwp-cmds.sh) | test_migration_open_and_command (test-caw-work.sh) |
| I-983 | Clones do fix passados ao escritor | `migration_repos` (`lib/flow-migration.sh:165-185`): `.work/clones/<work>/*/` em `fix-qa/`/`fix-main/` (`aiwp.branch`), chave = caminho sob `projects/`, `custom` ou `custom/...` (`aiwp.source`); `--clone <key>=<clone>` | `MIGRATION_CLONES` = `"claude-cli-agents-workspace\t<clone do fix>\t<branch>"` quando o clone do fix está aberto (`caw_migration_fix`, `flow.sh:1978-1981`) | difere: chave e descoberta | none | test_migration_open_and_command (test-caw-work.sh) |
| I-984 | Fetch do branch de baixo para suggest e record | `lib/flow-migration.sh:246-251`: fix de main `qa`, senão `developer`; `fetch -q origin +refs/heads/<lower>:refs/remotes/origin/<lower>` (timeout 120); falha: `"attention: migration: <lower> could not be fetched into .work/clones/<work>/<clone>: its last known state is read"` | mesma função | igual | test_bugfix_migration_suggest_reads_the_lower_branch_of_now (test-git-flow.sh) | test_migration_open_and_command (test-caw-work.sh) |
| I-985 | create sem clone de fix | `lib/flow-migration.sh:256-257`: `"error: no fix clone in .work/clones/$work (fix-qa/<slug>, fix-main/<slug>): open them first"`, devolve 1 | sem clone em `.work/clones/<work>/`: `caw_migration_clone` falha antes, `die 1 "no clone of the fix of <work>: .work/clones/<work> (open fix-qa/<slug> or fix-main/<slug>), nor a way-down clone of it"` (`flow.sh:1963`, `1993-1994`); a linha da lib só aparece quando o clone existe num branch que não é fix (`caw_migration_fix` vazio, `flow.sh:1978-1981`) | difere: sem clone, M recusa antes e com outra mensagem | none | none |
| I-986 | Argumentos dados ao escritor por subcomando | `lib/flow-migration.sh:260-267`: suggest/record/check levam os `--clone`; outcome/status/show/corrections não | mesma função | igual | test_open_fix_main_records_its_migration (test-aiwp-cmds.sh) | test_migration_open_and_command (test-caw-work.sh) |
| I-987 | Varredura de segredos antes do commit (record, outcome) | `MIGRATION_CUSTOM=1`: `MIGRATION_SCAN=(bash scripts/aiwp-cmds.sh _scan-custom)` (`lib/flow-migration.sh:261`, `265`, `397`) | `MIGRATION_CUSTOM=0` (`flow.sh:1915`): sem varredura na lib; os hooks do clone varrem termos da empresa no push | difere: varredura de segredos vs nenhuma na lib (termos nos hooks) | test_open_fix_main_records_its_migration (test-aiwp-cmds.sh) | none |
| I-988 | `_scan-custom` | `aiwp-cmds.sh:2787-2793`: sem caminhos `die 2 "usage: _scan-custom <path relative to custom/>..."`; `scan_custom_file` (`785-801`): `docker info` (timeout 15, `AIWP_DOCKER`), senão `"Docker did not respond"` (2); `validate.sh --only secrets --path custom --files <lista>` (`AIWP_VALIDATE`, timeout 180); 0 limpo, 1 segredo (últimas 30 linhas no stderr), 2 não rodou (`"scripts/validate.sh exit <rc> with no finding"`) | — | só P | test_open_fix_main_records_its_migration (test-aiwp-cmds.sh) | none |
| I-989 | Varredura não passou | `migration_write` (`lib/flow-migration.sh:143-146`): `"attention: migration: <why>: <files> stay written in <repo>, not committed; the next write of the records commits them"`, devolve 0 | — (nunca há `MIGRATION_SCAN` com CUSTOM=0) | só P | none | none |
| I-990 | Execução do escritor | `migration_write` (`lib/flow-migration.sh:127-139`): `python3 -I <writer> <cmd> --dir <repo>/<dir> --work <work> <args>`; tira as linhas `file:` e `event:`; devolve o código do escritor | mesma função | igual | TestCommitLibrary.test_each_write_is_one_commit_of_its_files_alone (test_flow_migration.py) | test_migration_open_and_command (test-caw-work.sh) |
| I-991 | Título e marcador do commit de cada escrita | `chore(migration): <event ou comando> <work>`; com `CLAUDECODE`: parágrafo `[#automatic-agent-commit]` (`lib/flow-migration.sh:142`, `147-148`, `241`) | mesmo título; marcador por `caw_migration_lib` (`flow.sh:1923`) e `migration_bugfix` | igual | TestCommitLibrary.test_each_write_is_one_commit_of_its_files_alone (test_flow_migration.py); test_open_fix_main_records_its_migration (test-aiwp-cmds.sh) | test_migration_open_and_command (test-caw-work.sh) |
| I-992 | Como o commit é feito | `migration_commit` (`lib/flow-migration.sh:74-118`): índice git temporário lido de HEAD, troca de HEAD por compare-and-swap (2 tentativas: `"HEAD of <repo> moved while the commit was made: made again on the new HEAD"`, `"HEAD of <repo> moved twice ...: nothing committed"`), link recusado (`"<p> is a link: ..."`), `reset` dos caminhos no índice real (`attention: the index file of <repo> could not be set ...`); 3 = nada novo | `caw_migration_commit` (`flow.sh:1940-1950`): `git add -A -- <paths>`, `diff --cached --quiet` = 3, `git commit -q -m <msg> -- <paths>` (hooks: trava de commit, push após termos); saída dos hooks no stderr só se o branch não subiu | difere: índice temporário com compare-and-swap vs git add e commit no clone | TestCommitLibrary.test_each_write_is_one_commit_of_its_files_alone (test_flow_migration.py) | test_migration_open_and_command (test-caw-work.sh) |
| I-993 | Linhas após o commit | `migration_write` (`lib/flow-migration.sh:150-157`): `"committed: <short> <title>"`, `"committed: nothing new (<title>)"`, `"attention: migration: the commit of <files> failed (above): they stay written in <repo>, not committed; ..."` | mesma função | igual | test_open_fix_main_records_its_migration (test-aiwp-cmds.sh) | test_migration_open_and_command (test-caw-work.sh) |
| I-994 | Push após a escrita | `lib/flow-migration.sh:270-272`: `MIGRATION_CUSTOM=1` e commit feito e `index_push` declarada: `index_push <root>/custom <root>/scripts/index.py <root>/custom custom/ <commit>` | os hooks do clone empurram o branch | difere: index_push de custom/ vs hooks do clone | test_open_fix_main_records_its_migration (test-aiwp-cmds.sh) | test_migration_open_and_command (test-caw-work.sh) |
| I-995 | Código de saída | o do escritor (check: 1 para lacuna) | o do escritor (`flow.sh:1996-1997`) | igual | test_open_fix_main_records_its_migration (test-aiwp-cmds.sh) | test_migration_open_and_command (test-caw-work.sh) |
| I-996 | Driver de merge de `migration/index.json` | função existe (`migration_driver_configure`, `lib/flow-migration.sh:56-67`) e nenhum chamador (custom/ não mergeia branches) | `write_hooks` (`caw-work.sh:656-662`) em todo clone: `merge.aiwp-migration.name` e `.driver` = `python3 -I '<root>/workspace/scripts/flow-migration.py' merge-driver %O %A %B %P` no `.git/config` do clone, só quando difere; falha `die 1 "the merge driver of the migration records could not be configured in $clone"`; `.gitattributes`: `/migration/index.json merge=aiwp-migration` | só M | none | test_migration_an_adapted_step_merges_with_the_next_fix (test-caw-work.sh) |
| I-997 | Registro criado na abertura: mensagens | `open_migration` (`aiwp-cmds.sh:1645-1665`): sem escritor/lib `"attention: migration: scripts/flow-migration.py or scripts/lib/flow-migration.sh not found: no migration record of $work"`; custom/ não git `"attention: migration: custom/ is not a git repo: no migration record of $work"`; `migration_create <root> <writer> <custom> migration <work>`; erro `"attention: migration: the record of $work was not written (above); the open stands"`; commit vai a `CUSTOM_OWN` e `push_custom` | `caw_migration_open` (`flow.sh:2002-2008`): `caw_migration_lib` (texto de I-980), `caw_migration_at <clone> <clone>`, `migration_create <root> <writer> <clone> migration <work>` (flat); mesma linha de erro | difere: textos e push | test_open_fix_main_records_its_migration (test-aiwp-cmds.sh) | test_migration_open_and_command (test-caw-work.sh) |
| I-998 | Base de cada repo no create | `migration_base` (`lib/flow-migration.sh:190-197`): `git config aiwp.start`, senão `merge-base HEAD origin/<target>`; sem base: `"attention: migration: the fix base of $key is unknown (no aiwp.start in its clone): left out of the record"` | mesma função com `MIGRATION_START_KEY=caw.start` (`flow.sh:1920`); o texto ainda diz `aiwp.start` | difere: chave de config | test_open_fix_main_records_its_migration (test-aiwp-cmds.sh) | test_migration_open_and_command (test-caw-work.sh) |
| I-999 | Status do registro numa revisão | — | `caw_migration_status` (`flow.sh:2012-2022`): `git show <rev>:migration/index.json` para pasta temporária (`${TMPDIR:-/tmp}/caw-migration.XXXXXX`) e `flow-migration.py corrections`; `caw_migration_recorded` (`2027-2029`) = `published` | só M | none | test_migration_fix_of_main_fast_forward (test-caw-work.sh) |
| I-1000 | Lacunas do registro (`migration_gaps`) | `lib/flow-migration.sh:470-492`: sem escritor `"attention: migration: scripts/flow-migration.py not found: the record of $work is not checked"`; sem index `"migration: no record of $work in <pasta>/index.json"`; saída do `check` com o caminho da raiz removido; falha `"attention: migration: the record of $work could not be checked: <1ª linha>"` | mesma função; caminho dito `.work/clones/<work>/claude-cli-agents-workspace/migration/index.json` | igual | test_bugfix_migration_no_record_goes_down_by_the_code (test-git-flow.sh); test_bugfix_migration_an_invalid_index_never_stops_the_flow (test-git-flow.sh) | test_migration_no_record_goes_down_by_the_code (test-caw-work.sh) |
| I-1001 | Leitura do registro (`migration_read`) | `lib/flow-migration.sh:299-336`: `flow-migration.py corrections --dir --work [--key] [--step]`; falha `"attention: migration: the record of $work could not be read: <1ª linha>"`; sem index: `none` | mesma função, chave `claude-cli-agents-workspace` | igual | test_bugfix_migration_an_invalid_index_never_stops_the_flow (test-git-flow.sh) | test_migration_fix_of_qa_mixed_way_down (test-caw-work.sh) |
| I-1002 | Guia do passo (`migration_guide`) | `lib/flow-migration.sh:497-516`: `"migration guide of the step into <step> (bash scripts/aiwp-cmds.sh bugfix migration <work> show):"` + guia recuado; falha `"attention: migration: the guide of $work could not be read: ..."` | mesma função; comando citado `bash tests/caw-work.sh migration` (`MIGRATION_CMD`, `flow.sh:1918`) | difere: comando citado | test_bugfix_migration_merge_steps_record_merged (test-git-flow.sh) | test_migration_fix_of_qa_mixed_way_down (test-caw-work.sh) |
| I-1003 | Modo do passo (`migration_mode`) | `lib/flow-migration.sh:367-387`: `code` (sem registro, sem correção, passo abaixo do lower), `merge`, `already-fixed`, `mixed`, `adapt` | mesma função | igual | test_bugfix_migration_main_fix_goes_to_developer_by_the_code (test-git-flow.sh) | test_migration_fix_of_qa_mixed_way_down (test-caw-work.sh) |
| I-1004 | Mantém a versão de baixo (`migration_merge_keep`) | `lib/flow-migration.sh:606-627`: `"migration: the way down into <lower>, <nota> (<n> file(s))"`; falha `"attention: migration: the lower version of ... could not be kept in <rel>: the merge stays as git made it"` | mesma função | igual | test_bugfix_migration_already_fixed_synchronizes (test-git-flow.sh); test_bugfix_migration_mixed_keeps_the_lower_files (test-git-flow.sh) | test_migration_fix_of_qa_mixed_way_down (test-caw-work.sh); test_migration_a_synchronized_step_names_a_file_it_changes (test-caw-work.sh) |
| I-1005 | A pasta de migração não é código do passo | `migration_code_paths` (`lib/flow-migration.sh:545-549`): com `MIGRATION_REPO` vazio nunca exclui a pasta | `MIGRATION_REPO` = o clone: exclui `migration/`; `down_adapted` também (`flow.sh:223`) | difere: nunca exclui a pasta vs exclui migration/ | none | test_migration_fix_of_qa_mixed_way_down (test-caw-work.sh) |
| I-1006 | Linhas da checagem de um passo (`migration_step_check`) | `lib/flow-migration.sh:557-592`: fast-forward `"migration: the step into <step> is a fast-forward: merged recorded for <ids>"`; `"migration: <id> (<situation>) has no outcome on <step>: <CMD> <work> outcome --id <id> --step <step> merged\|synchronized\|adapted"`; `"migration: <id> synchronized on <step>, but <f> differs from <step> at <12>: ..."` | mesma função, chamada em I-973 | igual | test_bugfix_migration_fast_forward_step_recorded_by_the_gate (test-git-flow.sh); test_bugfix_migration_adapt_leaves_the_merge_to_the_session (test-git-flow.sh) | test_migration_a_synchronized_step_names_a_file_it_changes (test-caw-work.sh); test_migration_a_missing_outcome_is_named_at_the_step_and_fix_done (test-caw-work.sh) |
| I-1007 | Resultado faltando no fim (`migration_missing`) | `lib/flow-migration.sh:457-464`: `"migration: <id> has no outcome on <step> (<CMD> <work> outcome --id <id> --step <step> ...)"` | mesma função | igual | test_bugfix_migration_fix_done_names_a_missing_outcome (test-git-flow.sh) | test_migration_a_missing_outcome_is_named_at_the_step_and_fix_done (test-caw-work.sh) |
| I-1008 | Escrita feita pelo fluxo (`migration_flow_write`) | `lib/flow-migration.sh:393-409`: outcome varrido só com CUSTOM=1; linhas `"attention: migration: <linha sem refused: >"`; `"attention: migration: <cmd> <args> of <work> was not recorded (above); the flow goes on"`; guarda o commit em `MIGRATION_OWN` | mesma função (sem varredura) | igual | test_bugfix_migration_fast_forward_step_recorded_by_the_gate (test-git-flow.sh) | none |
| I-1009 | Push das escritas do fluxo (`migration_flow_push`) | `lib/flow-migration.sh:413-432`: `index_push` de custom/ (carrega `scripts/lib/index-driver.sh` se preciso; ausente: `"attention: migration: scripts/lib/index-driver.sh not found: the records stay committed in custom/, not pushed"`) | `MIGRATION_CUSTOM=0`: só esquece a lista (os hooks já empurraram) | difere: index_push de custom/ vs nada (hooks já empurraram) | test_bugfix_migration_complete_record_prints_no_gap (test-git-flow.sh) | none |
| I-1010 | Globais de configuração lidas do ambiente | `lib/flow-migration.sh:35-46`: `MIGRATION_TRAILER`, `WRITER`, `REPO`, `DIR`, `FLAT`, `COMMITTER`, `CUSTOM`, `CMD`, `START_KEY` tomam o valor do ambiente se houver (o produto não define nenhuma) | `caw_migration_lib` (`flow.sh:1901-1924`) sobrescreve todas, menos `MIGRATION_REPO`/`MIGRATION_CLONES` (`caw_migration_at`) | difere: valores do ambiente vs sobrescritos por caw_migration_lib | none | none |
| I-1434 | Paridade dos registros de um fix de main (AC-13) | `test_bugfix_migration_parity_fix_of_main` (`groups/bugfix.sh:1552`) roda o cenário de `migration-parity.sh` (três correções: merge, already-fixed, adapt; passo para qa adaptado, para developer limpo) e compara `parity_normal` de `custom/migration` com `migration-parity.expected` | `step_fix_main` de `tests/flow-lab.sh:2627-2692` roda o mesmo cenário por `caw-work.sh migration`, `bugfix` e `down` e compara com o mesmo `migration-parity.expected` | igual | test_bugfix_migration_parity_fix_of_main (test-git-flow.sh) | step_fix_main (flow-lab.sh) |

### 1.33 qa (adoção)

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-1011 | Comando `qa` | `aiwp-cmds.sh:2774` → `aiwp-flow.sh:579` `cmd_qa` (`adopt:88-145`) | sem comando | só P | test_adoption_creates_qa_at_main_once (test-git-flow.sh) | none |
| I-1012 | Ajuda | `--help`/`-h` em qualquer posição: `adopt_usage`, exit 0 (`adopt:11-42`, `93`); `aiwp-cmds.sh:351-355`; `aiwp-flow.sh:25` | — | só P | none | none |
| I-1013 | `--create` | marca criação (`adopt:94`) | — | só P | test_adoption_creates_qa_at_main_once (test-git-flow.sh) | none |
| I-1014 | `--at` sem valor ou vazio | die 2 "--at needs a revision" (`adopt:95`) | — | só P | none | none |
| I-1015 | Opção desconhecida | die 2 "unknown option: $1" (`adopt:96`) | — | só P | none | none |
| I-1016 | Segundo repo | die 2 "qa takes one <repo>" (`adopt:97`) | — | só P | none | none |
| I-1017 | Sem repo | die 2 "usage: qa <repo> [--at <revision>] [--create] (qa --help)" (`adopt:101`) | — | só P | none | none |
| I-1018 | Caminho do repo | `projects/<repo sem prefixo projects/>`; `repo_src`: die 1 "repo not found: <path>" (`adopt:102-103`, `aiwp-flow.sh:246-248`) | — | só P | none | none |
| I-1019 | Não é repositório | die 1 "<path> is not a repository" (`adopt:104`) | — | só P | none | none |
| I-1020 | Sem origin | die 1 "<path> has no remote: qa is adopted on the remote; create the repository on the git server, add it as origin, and run again" (`adopt:105-106`) | — | só P | none | none |
| I-1021 | Sem ordem da pessoa | `cmd_qa` não chama `require_promote_order` | — | só P | test_adoption_creates_qa_at_main_once (test-git-flow.sh) | none |
| I-1022 | Lock só com `--create` | `trap cleanup EXIT`; `flow_lock "$root" <src> "adopt qa" adopt-qa` (exit 1) (`adopt:109-113`) | — | só P | none | none |
| I-1023 | Fetch | `timeout 120 git fetch -q --prune origin` e `fetch -q --tags origin`; falha: die 1 "could not fetch the branches and tags of <path>; nothing changed" (`adopt:115-117`) | — | só P | none | none |
| I-1024 | Plano somente leitura | "<path>:"; `flow-adopt.py plan --repo <src> [--at <rev>]` recuado; falha: die 1 "the adoption of <path> stops before anything changes (above)"; sem `--create` sai 0 (`adopt:118-120`) | — | só P | test_adoption_creates_qa_at_main_once (test-git-flow.sh); test_adoption_creates_qa_at_a_published_candidate (test-git-flow.sh); test_adoption_at_and_its_refusals (test-git-flow.sh) | none |
| I-1025 | Replanejamento em TSV | `flow-adopt.py plan ... --tsv` → action, qa, source, evidence, down, down_sha, down_tag, main, developer (`adopt:121-123`) | — | só P | none | none |
| I-1026 | Criação de qa no remoto | ação `create`: `timeout 120 git push -q origin <qa>:refs/heads/qa`; recusa: die 1 "the remote of <path> refused the creation of qa (above): nothing moved; tell the human"; log `created done "sha= source= evidence="`; "created on the remote: qa at <sha12> (<source>[ <evidence>])" (`adopt:125-130`) | — | só P | test_adoption_creates_qa_at_main_once (test-git-flow.sh); test_adoption_creates_qa_at_a_published_candidate (test-git-flow.sh); test_adoption_at_and_its_refusals (test-git-flow.sh) | none |
| I-1027 | qa já presente | nunca movido; só conferido (plano `present`) | — | só P | test_adoption_creates_qa_at_main_once (test-git-flow.sh) | none |
| I-1028 | qa conferido no remoto | `flow_permanent_sha qa`; falha: die 1 "could not read qa of the remote of <path>"; outro sha: die 1 "qa of the remote of <path> is at X, not Y: someone moved it meanwhile; nothing else changed; tell the human" (`adopt:131-132`) | — | só P | none | none |
| I-1029 | qa local segue | `flow_local_destination <src> qa <qa>` (`adopt:133`) | — | só P | test_adoption_creates_qa_at_main_once (test-git-flow.sh) | none |
| I-1030 | Descida pendente registrada | uma vez como fix publicado: registro `.work/merges/.fixes/<UTC yyyy-mm-dd>-adopt-<kebab do caminho>[-n]` com `<path>\tfix-<target>/adoption\t<target>`; log do branch `published done "tag=<tag ou -> sha= destination="` (`adopt:44-85`, `135-137`) | — | só P | test_adoption_main_ahead_of_developer_is_a_pending_way_down (test-git-flow.sh) | none |
| I-1031 | Registro anterior reusado | `adopt_record_of` acha `fix-main/adoption` ou `fix-qa/adoption` do caminho; alvo inválido: die 1 "the record .work/merges/.fixes/<work> names no target (main or qa): tell the human" (`adopt:52-60`, `66-69`) | — | só P | test_adoption_main_ahead_of_developer_is_a_pending_way_down (test-git-flow.sh) | none |
| I-1032 | Falhas de escrita do registro | die 1 "could not create .work/merges/.fixes", "could not write .work/merges/.fixes/<work>", "could not open the log of <path>", "could not write the log of <path>" (`adopt:78-83`) | — | só P | none | none |
| I-1033 | Linha da descida pendente | "way down pending: recorded as the fix <work>: under the person's /bugfix --merge <work>, bash scripts/aiwp-cmds.sh bugfix down <work> takes it down (bash scripts/aiwp-cmds.sh bugfix --help)" (`adopt:138`) | — | só P | test_adoption_main_ahead_of_developer_is_a_pending_way_down (test-git-flow.sh) | none |
| I-1034 | Verificação de fechamento da adoção | main do remoto lido (die 1 "could not read main of the remote of <path>"); movido: die 1 "main of the remote of <path> moved during the adoption (X -> Y): not by this command; tell the human"; "closing check: passed (qa at X, main at Y not moved, developer at Z)"; "adoption done: <path>" (`adopt:141-144`) | — | só P | test_adoption_creates_qa_at_main_once (test-git-flow.sh) | none |
| I-1035 | Equivalente da manutenção | — | adoção manual no terminal (`docs/releases.md` "Adoption": `git push origin refs/remotes/origin/main:refs/heads/qa`); `promote_open` recusa sem `origin/qa`: "origin has no qa: this repository has not adopted the git flow yet (docs/releases.md, \"Adoption\")" (`flow.sh:617-618`) | só M | none | none |

### 1.34 Hooks do clone em execução

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-1036 | `_autopush` sem argumento | `"$1"` com `set -u`: erro do bash (variável não definida) (`aiwp-cmds.sh:2781`) | `die 2 "usage: _autopush <clone> [<post-rewrite kind>]"` (`caw-work.sh:2922`) | difere: M valida | none | none |
| I-1037 | Tipo do post-rewrite (`amend`/`rebase`) | não recebido (o hook de `aiwp-cmds.sh:521` não passa `$1`); um amend é enviado no post-commit e de novo no post-rewrite (`aiwp-cmds.sh:2779-2783`) | recebido como 2º argumento (hook `caw-work.sh:649`); `amend` sai sem enviar, o post-commit já enviou (`caw-work.sh:2637`) | difere: P envia duas vezes no amend | test_every_commit_is_pushed (test-aiwp-cmds.sh) | test_a_term_in_a_message_is_not_pushed (test-caw-work.sh) |
| I-1038 | HEAD destacado (cada commit de um rebase): sai 0 sem enviar; o post-rewrite envia no fim | `aiwp-cmds.sh:2781` | `caw-work.sh:2639` | igual | test_every_commit_is_pushed (test-aiwp-cmds.sh) | test_rebase_pushes_at_the_end (test-caw-work.sh) |
| I-1039 | Clone de promoção (`caw.flow --local`): não envia | — | `caw-work.sh:2641` | só M | none | none |
| I-1040 | Rebase em curso (`rebase-merge`/`rebase-apply` no git dir) com HEAD simbólico e tipo diferente de `rebase`: não envia | — | `caw-work.sh:2642-2643` | só M | none | none |
| I-1041 | Envio por `push_branch`; nunca falha o commit (`\|\| true`, exit 0) | `aiwp-cmds.sh:2782` | `caw-work.sh:2644` | igual | test_every_commit_is_pushed (test-aiwp-cmds.sh); test_a_merge_is_pushed (test-aiwp-cmds.sh) | test_every_commit_is_pushed (test-caw-work.sh); test_a_merge_is_pushed (test-caw-work.sh) |
| I-1042 | `git commit --no-verify` ainda envia (o post-commit roda) | `aiwp-cmds.sh:2779-2783` | `caw-work.sh:2634-2645` | igual | test_every_commit_is_pushed (test-aiwp-cmds.sh) | none |
| I-1043 | `_precommit` sem argumento | erro do bash (variável não definida) (`aiwp-cmds.sh:2785`) | `die 2 "usage: _precommit <clone>"` (`caw-work.sh:2930`) | difere: M valida | none | none |
| I-1044 | pre-commit fora de sessão (`flow_locks_apply` falso): retorna 0 sem checar | `aiwp-cmds.sh:676` | `caw-work.sh:2653` | igual | test_locks_commit_lock (test-git-flow.sh) | none |
| I-1045 | pre-commit num clone de promoção: commit permitido no HEAD destacado | — | `caw-work.sh:2654` | só M | none | test_promote_qa (test-caw-work.sh) |
| I-1046 | pre-commit sem branch registrada (`--local`): `<pfx>: refused: not a clone made by open: commit in a clone of <cmd> open` | `aiwp.branch`, `bash scripts/aiwp-cmds.sh open` (`aiwp-cmds.sh:677-680`) | `caw.branch`, `bash tests/caw-work.sh open` (`caw-work.sh:2655-2658`) | igual | none | none |
| I-1047 | pre-commit sem base registrada | recusa: `aiwp: refused: the clone records no base: open it again (bash scripts/aiwp-cmds.sh open)` (`aiwp-cmds.sh:681-684`) | assume `developer` (`caw-work.sh:2659`) | difere: P recusa | none | none |
| I-1048 | pre-commit: branch atual pelo `symbolic-ref`, ou, com HEAD destacado, pelo `head-name` de `rebase-merge`/`rebase-apply` (caminho por `rev-parse --git-path`) | `aiwp-cmds.sh:685-693` | `caw-work.sh:2660-2667` | igual | none | none |
| I-1049 | pre-commit fora da branch própria: `<pfx>: refused: a commit in this clone goes only on <b>, its own branch, never on <atual ou a detached HEAD>: git switch <b>; other work is another clone (<cmd> open)` | `aiwp-cmds.sh:694-697` | `caw-work.sh:2668-2672` | igual | test_locks_commit_lock (test-git-flow.sh) | test_open_takes_the_base_from_the_flow (test-caw-work.sh); test_open_repairs_the_hooks_of_an_old_clone (test-caw-work.sh) |
| I-1050 | pre-commit: `flow check-commit --repo <clone> <b> <base>`; recusa `<pfx>: refused: <motivo sem "refused: ">` | `aiwp-cmds.sh:698-701` | `caw-work.sh:2673-2676` | igual | test_locks_commit_lock (test-git-flow.sh) | test_open_takes_the_base_from_the_flow (test-caw-work.sh) |
| I-1051 | `_prepush` sem argumento | erro do bash (variável não definida) (`aiwp-cmds.sh:2784`) | `die 2 "usage: _prepush <clone> <remote>"` (`caw-work.sh:2926`) | difere: M valida | none | none |
| I-1052 | Remoto padrão `origin` quando o hook não passa o 2º argumento | `aiwp-cmds.sh:2784` | `caw-work.sh:2927` | igual | none | none |
| I-1053 | Lê todas as linhas de ref do stdin antes de julgar (o scanner não consome as linhas) | guarda também linhas vazias (`aiwp-cmds.sh:617`) | descarta linhas vazias (`caw-work.sh:2845`) | difere: linhas vazias do stdin guardadas em P, descartadas em M | test_prepush_reads_every_ref_before_the_scanner (test-aiwp-cmds.sh) | none |
| I-1054 | Destino descartável (`scratch_destination`): caminho absoluto, não um remoto nomeado nem URL, resolvido (links) estritamente dentro de `<clone>/tmp/`. Em sessão qualquer branch passa (developer, main), mas tag e ref fora de `refs/heads/` seguem recusadas; fora de sessão nenhuma ref é travada, como em qualquer destino (I-1060). A força segue recusada sempre, e a varredura conta como enviado o que origin já tem | — | `caw-work.sh:2829-2837`, `caw-work.sh:2846`, `caw-work.sh:2856-2873`, `caw-work.sh:2877-2881`, `caw-work.sh:2887-2888` | só M | none | test_scratch_destination_in_tmp_takes_the_test_installation (test-caw-work.sh); test_scratch_destination_skips_what_origin_has (test-caw-work.sh); test_scratch_destination_is_only_the_clones_tmp (test-caw-work.sh) |
| I-1055 | Em sessão, clone de promoção com alguma linha: `caw-work: refused: a promotion clone pushes nothing: its publication does (bash tests/caw-work.sh promote qa\|main <work> <sha>)` | — | `caw-work.sh:2848-2851` | só M | none | none |
| I-1056 | Em sessão, julgamento de cada ref | `flow check-ref <ref> <remote sha> <local sha>` decide base, tag, tag publicada movida ou apagada: `aiwp: refused: a clone never pushes to <b>: <motivo>` (refs/heads) ou `aiwp: refused: <motivo>` (`aiwp-cmds.sh:618-623`, `aiwp-cmds.sh:647-653`) | regras locais: base (`is_permanent`, fora do destino descartável) `caw-work: refused: a work clone never pushes <b>; /caw-merge, /caw-promote and /caw-bugfix move it`; tag `caw-work: refused: a work clone never pushes a tag (<ref>); tags come only from /caw-promote and /caw-bugfix`; outra ref `caw-work: refused: a work clone pushes branches only, not <ref>` (`caw-work.sh:2853-2872`) | difere: P pergunta a `git-flow.py check-ref`; M decide no shell com textos próprios | test_prepush_refuses_bases_env_files_and_secrets (test-aiwp-cmds.sh); test_locks_push_lock_in_a_session (test-git-flow.sh) | test_protected_refs_are_refused (test-caw-work.sh) |
| I-1057 | Em sessão, só a branch própria sai | `aiwp.branch --local`; ausente: `aiwp: refused: not a clone made by open, so it has no branch of its own to push`; `flow type` vazio ou `permanent`: `aiwp: refused: the clone's own branch (<b>) is no work branch of the flow, so nothing leaves; open a clone with bash scripts/aiwp-cmds.sh open`; outra ref: `aiwp: refused: a clone pushes only its own branch <b>, never <ref>; another branch is another clone (bash scripts/aiwp-cmds.sh open)` (`aiwp-cmds.sh:654-667`) | outra branch de trabalho passa (`caw-work.sh:2858-2862`) | difere: M deixa sair qualquer branch não permanente | test_locks_push_lock_in_a_session (test-git-flow.sh) | test_protected_refs_are_refused (test-caw-work.sh) |
| I-1058 | Deleção de branch remota pelo push | em sessão só da própria (`aiwp-cmds.sh:665`) | de outra branch de trabalho passa; de base é recusada em sessão (`caw-work.sh:2858-2862`) | difere: alcance | test_locks_push_lock_in_a_session (test-git-flow.sh) | test_protected_refs_are_refused (test-caw-work.sh) |
| I-1059 | Uma ref recusada recusa o push inteiro, antes de qualquer varredura | `aiwp-cmds.sh:618-623` | `caw-work.sh:2853-2882` | igual | test_locks_push_lock_in_a_session (test-git-flow.sh); test_prepush_reads_every_ref_before_the_scanner (test-aiwp-cmds.sh) | test_protected_refs_are_refused (test-caw-work.sh) |
| I-1060 | Fora de sessão: travas de ref puladas, varreduras mantidas | `aiwp-cmds.sh:618` | `caw-work.sh:2847`, `caw-work.sh:2856` | igual | test_locks_outside_a_session_only_the_scans_hold (test-git-flow.sh) | test_flow_locks_step_aside_outside_a_session (test-caw-work.sh) |
| I-1061 | Push que não é fast-forward (força): sha remoto ausente localmente ou não ancestral do local → `force_refused`, retorno 1; vale sempre, em sessão ou não, destino descartável incluso | — (força com lease é o modo normal) | `caw-work.sh:2877-2881` | só M | none | test_rewriting_pushed_commits_is_refused (test-caw-work.sh); test_scratch_destination_in_tmp_takes_the_test_installation (test-caw-work.sh) |
| I-1062 | Só deleções (nada enviado) | ainda lê o remoto (falha recusa); as linhas de deleção não são varridas (`aiwp-cmds.sh:624-633`) | retorna 0 sem ler o remoto (`caw-work.sh:2883`) | difere: P exige o remoto legível | none | test_protected_refs_are_refused (test-caw-work.sh) |
| I-1063 | Leitura do que o remoto já tem: `ls-remote <remote> 'refs/heads/*'` (timeout 60); falha → `<pfx>: refused: the remote cannot be read to know what is already there` | sempre, no pre-push (`aiwp-cmds.sh:624-627`) | só quando há termos ativos, dentro de `scan_leaving` (`caw-work.sh:2783-2786`) | difere: M não lê sem lista de termos | none | test_accept_terms_keeps_the_hard_refusals (test-caw-work.sh) |
| I-1064 | Commits a julgar: `<sha local> --not <shas do remoto presentes localmente>` (nunca os tracking refs locais), por linha não-deleção | `aiwp-cmds.sh:628-637` | `caw-work.sh:2794-2797` | igual | test_prepush_scans_what_the_remote_lacks_not_the_local_tracking_refs (test-aiwp-cmds.sh); test_prepush_scans_against_the_remote_being_pushed_to (test-aiwp-cmds.sh) | test_scratch_destination_skips_what_origin_has (test-caw-work.sh) |
| I-1065 | O que julga cada linha | `check_commits` (arquivos de env e segredos) (`aiwp-cmds.sh:635`) | `scan_leaving` (termos da empresa) (`caw-work.sh:2885-2891`) | difere: segredos/env vs termos | test_prepush_refuses_bases_env_files_and_secrets (test-aiwp-cmds.sh) | test_a_term_in_a_file_is_not_pushed (test-caw-work.sh) |
| I-1066 | Código de saída do pre-push: 0 passa, 1 recusa (o git não envia nada) | `aiwp-cmds.sh:615-640` | `caw-work.sh:2843-2894` | igual | test_prepush_refuses_bases_env_files_and_secrets (test-aiwp-cmds.sh) | test_protected_refs_are_refused (test-caw-work.sh) |
| I-1435 | Commit de merge sem conflito (`git merge`, `git pull`): o git roda o hook `pre-merge-commit`, não o `pre-commit`, e open não escreve `pre-merge-commit`. A trava de commit (branch própria, `check-commit` sobre a base) não vale para esse commit; depois, só o envio é barrado (`push_branch` fora da branch, as travas do pre-push em sessão) | hooks de `aiwp-cmds.sh:520-524`; `cmd_precommit` `aiwp-cmds.sh:675` | hooks de `caw-work.sh:646-650`; `cmd_precommit` `caw-work.sh:2651` | igual | none | none |

### 1.35 Varredura de segredos e de termos

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-1067 | Faixa sem commits, ou faixa que o `git rev-list --count` não resolve (sha ou base inexistente): passa sem varrer; quando a faixa não resolve, a única saída é o erro do `[` (`integer expression expected`) no stderr, e o retorno é 0 (falha aberta de `_scan-range`) | `aiwp-cmds.sh:595` | — | só P | none | none |
| I-1068 | Arquivo de env local: commits (merges com `-m`, `--no-renames`, `--diff-filter=d`) que adicionam ou renomeiam para `.env` ou `local.settings.json` em qualquer pasta: `aiwp: refused: these commits carry a local env file:` + lista + `rewrite the branch in the clone without it (git rebase -i is fine here)` | `aiwp-cmds.sh:596-602` | — | só P | test_prepush_refuses_bases_env_files_and_secrets (test-aiwp-cmds.sh); test_every_kind_of_env_file_commit_is_refused (test-aiwp-cmds.sh) | none |
| I-1069 | Segredos com gitleaks: `AIWP_SECRETS_CMD <clone> <faixa> </dev/null` quando definido; sem `docker`: `aiwp: docker not found: the secret scan cannot run` (2); senão `WORKSPACE_DIR=<root> timeout 300 docker compose --progress quiet -f <root>/docker/compose.yaml run --rm -T gitleaks git /work/<clone rel> --log-opts=<faixa> --no-banner --redact -v --config /work/docker/config/gitleaks-history.toml </dev/null`; saída para stderr | `aiwp-cmds.sh:579-589`, `aiwp-cmds.sh:603` | — | só P | test_prepush_refuses_bases_env_files_and_secrets (test-aiwp-cmds.sh) | none |
| I-1070 | Resultado de gitleaks: 1 → `aiwp: refused: a secret in the commits above; rewrite the branch in the clone without it`; outro não-zero → `aiwp: refused: the secret scan did not run (exit N)`; retorno 1 | `aiwp-cmds.sh:604-608` | — | só P | test_prepush_refuses_bases_env_files_and_secrets (test-aiwp-cmds.sh); test_prepush_scans_against_the_remote_being_pushed_to (test-aiwp-cmds.sh) | none |
| I-1071 | `_scan-range <clone> <sha> <base ref>`: exatamente 3 argumentos, senão `die 2 "usage: _scan-range <clone> <sha> <base ref>"`; `check_commits <clone> "<sha> --not <base>"`, sem olhar remoto; chamado por `aiwp-gate.sh:708` | `aiwp-cmds.sh:2795-2799` | — | só P | test_gate_refuses_secrets_that_never_reached_the_remote (test-aiwp-gate.sh) | none |
| I-1072 | `_scan-custom <path>...`: ao menos um argumento, senão `die 2 "usage: _scan-custom <path relative to custom/>..."`; sai com o código de `scan_custom_file` (0 limpo, 1 segredo, 2 não rodou); chamado por `lib/flow-migration.sh:261`, `:265`, `:397` | `aiwp-cmds.sh:2787-2793` | — | só P | test_open_fix_main_records_its_migration (test-aiwp-cmds.sh) | none |
| I-1073 | `scan_custom_file`: `${AIWP_DOCKER:-docker}` presente e `timeout 15 docker info`, senão stdout `Docker did not respond` (2); lista `mktemp ${TMPDIR:-/tmp}/aiwp-request-scan.XXXXXX` (falha: `no temporary file for the list`, 2) com `custom/<path>`; `cd <root>; timeout 180 bash ${AIWP_VALIDATE:-<root>/scripts/validate.sh} --only secrets --path custom --files <lista> </dev/null`; apaga a lista; tira ANSI; falha: últimas 30 linhas no stderr; 1 com `leaks found\|RuleID\|Finding:\|tracked by git` → 1; senão `scripts/validate.sh exit N with no finding` (2) | `aiwp-cmds.sh:785-801` | — | só P | test_open_request_with_a_secret_is_refused_with_nothing_changed (test-aiwp-cmds.sh); test_open_request_refuses_when_the_scan_cannot_run (test-aiwp-cmds.sh) | none |
| I-1074 | Lista de termos (`terms_list`): `AIWP_TERMS_FILE` (definido e sem arquivo → retorno 1), senão `${AIWP_WORKSPACE:-$HOME/Development/ai-workspace}/custom/core-terms.txt`, senão `<root>/workspace/custom/core-terms.txt`, senão nada | — | `terms.sh:11-21`, usado em `caw-work.sh:2769` e `caw-work.sh:2082` | só M | none | test_no_terms_list_skips_the_scan (test-caw-work.sh); test_run_allows_its_list (test-caw-work.sh) |
| I-1075 | `AIWP_TERMS_FILE` sem arquivo: `caw-work: refused: AIWP_TERMS_FILE names no file: <valor>`, retorno 1 | — | `caw-work.sh:2769-2772` | só M | none | test_rebase_pushes_at_the_end (test-caw-work.sh); test_accept_terms_keeps_the_hard_refusals (test-caw-work.sh) |
| I-1076 | Sem lista: `SKIP terms scan: no terms list` (stderr) e passa; lista sem termo: `SKIP terms scan: the terms list holds no term` e passa | — | `caw-work.sh:2773-2780` | só M | none | test_no_terms_list_skips_the_scan (test-caw-work.sh) |
| I-1077 | Padrões ativos: `terms_patterns` (tira BOM, apara, ignora `#` e vazias) menos `terms_accepted` (linhas de `<lista>.accepted` que ainda são da lista), por `terms_active`; todos aceitos → passa sem ler o remoto | — | `caw-work.sh:2781-2782`; `terms.sh:25-48` | só M | none | test_accept_terms_keeps_a_term_and_pushes (test-caw-work.sh) |
| I-1078 | `scan_commits`: cada blob adicionado ou mudado (`git -c core.quotePath=false log --format='commit %H' --raw --no-abbrev --no-renames -m`, sem submódulo 160000, cada blob uma vez) rotulado `<commit12>:<path>`; os caminhos (rótulo `path`); autor e committer, nome e e-mail (`identity`); as mensagens (`<commit12>:message`); cada um por `terms_scan` (`grep -n -I -i -E -f`); retorno 0 nada, 1 achou, 2 falhou | — | `caw-work.sh:2684-2716`; `terms.sh:51-62` | só M | none | test_a_term_in_a_file_is_not_pushed (test-caw-work.sh); test_a_term_in_a_message_is_not_pushed (test-caw-work.sh); test_terms_in_paths_and_identities_are_not_pushed (test-caw-work.sh) |
| I-1079 | Falha da varredura de termos: `caw-work: refused: the terms scan failed`, retorno 1 | — | `caw-work.sh:2798-2804`, `caw-work.sh:2816-2819` | só M | none | none |
| I-1080 | Com destino descartável, lê também `ls-remote origin`; ilegível → `caw-work: origin cannot be read: the terms scan covers every commit this push sends` (só amplia) | — | `caw-work.sh:2787-2793` | só M | none | test_scratch_destination_skips_what_origin_has (test-caw-work.sh) |
| I-1081 | Termo achado sem aceite: linhas `<commit>:<path>:<linha>:<texto>` no stderr e `WARNING: a company term in what this push would send (...; never paste them into an issue, a commit or a pull request) — this repository is public: once pushed, anyone can read it — keep it: bash tests/caw-work.sh push <work>/<clone> --accept-terms (the owner confirms; that term is not asked again), or rewrite the commits not on the remote without it (git commit --amend, or git reset --soft to the pushed commit and commit again)`, retorno 3 | — | `caw-work.sh:2806-2808` | só M | none | test_a_term_in_a_file_is_not_pushed (test-caw-work.sh); test_scratch_destination_in_tmp_takes_the_test_installation (test-caw-work.sh) |
| I-1082 | Aceite: cada padrão ativo varrido sozinho; os que casam vão para `accept_terms` (só um termo visto é aceito) | — | `caw-work.sh:2810-2823` | só M | none | test_accept_terms_keeps_a_term_and_pushes (test-caw-work.sh) |
| I-1083 | `accept_terms`: arquivo `<lista>.accepted` (`terms_accepted_file`); pasta ilegível: `caw-work: refused: the folder of the terms list cannot be read`; dentro do repositório e não ignorado pelo git: `caw-work: refused: the accepted terms would be written inside this repository, in a file git does not ignore (<rel>); keep the terms list outside it (AIWP_TERMS_FILE)`; symlink ou não regular: `... <file> is not a regular file`; criado com `umask 077` e cabeçalho de 2 linhas `# Company terms the owner kept ...`; `chmod 600`; só padrões novos; nunca impressos; `caw-work: accepted by the owner: <n> company term(s) of the lines above, recorded in <file> (not printed); no scan reports them again` (stderr); falha: `caw-work: refused: <motivo>`, retorno 1 | — | `caw-work.sh:2722-2760`; `terms.sh:30-33` | só M | none | test_accept_terms_keeps_a_term_and_pushes (test-caw-work.sh); test_accept_terms_keeps_the_hard_refusals (test-caw-work.sh) |
| I-1084 | Os termos aceitos valem também para `tests/check.sh` repo-terms | — | `terms.sh:36-48` (biblioteca compartilhada) | só M | none | test_check_repo_terms_skips_accepted_terms (test-caw-work.sh) |

### 1.36 Travas do fluxo

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-1085 | `flow_locks_apply`: `CLAUDECODE` não vazio → valem; senão `flow session` (saída descartada): só exit 1 (nenhuma sessão) as libera, qualquer outro resultado as mantém | `aiwp-cmds.sh:431-436` | `caw-work.sh:578-583` | igual | test_locks_outside_a_session_only_the_scans_hold (test-git-flow.sh); test_locks_push_lock_in_a_session (test-git-flow.sh) | test_flow_locks_step_aside_outside_a_session (test-caw-work.sh) |
| I-1086 | `flow`: `python3 -I <git-flow.py> "$@"` | `<root>/scripts/git-flow.py` (`aiwp-cmds.sh:420-422`) | `<root>/workspace/scripts/git-flow.py` (`caw-work.sh:571-573`) | difere: caminho (layout) | none | none |
| I-1087 | Onde as travas agem: pre-commit (commit na branch própria sobre a base) e pre-push (refs) | `aiwp-cmds.sh:618`, `aiwp-cmds.sh:676` | `caw-work.sh:2847`, `caw-work.sh:2653` | igual | test_locks_commit_lock (test-git-flow.sh); test_locks_push_lock_in_a_session (test-git-flow.sh) | test_protected_refs_are_refused (test-caw-work.sh); test_open_takes_the_base_from_the_flow (test-caw-work.sh) |
| I-1088 | Piso de bases que vale sem python | `protected_re='^(developer\|qa\|main\|master)$'` no push e na deleção (`aiwp-cmds.sh:406`) | nenhum piso fixo: `branch_re` lista os tipos de work (`caw-work.sh:541`); bases por `flow type` (`is_permanent`, `caw-work.sh:586-588`) | difere: M depende do python para reconhecer a base | none | none |
| I-1089 | Dono do clone (`own_clone`): `CLAUDE_CODE_SESSION_ID` que casa `^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$` é gravado na config do clone; sem id válido nada muda | chave `aiwp.session` (`aiwp-cmds.sh:1703-1707`) | chave `caw.session` (`caw-work.sh:777-781`) | difere: chave de config | test_stop_check_asks_only_the_owner_of_the_clone (test-aiwp-cmds.sh) | test_open_records_the_session_as_owner (test-caw-work.sh); test_session_clones_lists_the_opened_clone (test-caw-work.sh) |
| I-1090 | Quem lê o dono | `status` (`owner=`), o Stop hook (`aiwp-cmds.sh:1724`, `aiwp-cmds.sh:2673`) e a ordem de `/merge`: o hook UserPromptSubmit (`session-title.py` `cover_lines`, `CLONE_NAMESPACE = 'aiwp'`, `session-title.py:142`, `:497-510`) grava as linhas `cover` dos clones da sessão por `session-clones.py --namespace aiwp` (`aiwp.session` e um commit além de `origin/<aiwp.base>`), e o gate recusa um clone fora delas: `... is not covered by the last /merge ...` (`aiwp-gate.sh:767`, `aiwp-gate.sh:822`) | só `workspace/scripts/session-clones.py --namespace caw` (uso `caw-work.sh:93`); nem status, nem hook, nem a ordem de `/caw-merge` (sem linhas `cover` em `tests/caw-session-name.py`) | difere: em P o dono também decide o que um `/merge` cobre; M não usa o dono | test_stop_check_asks_only_the_owner_of_the_clone (test-aiwp-cmds.sh) | test_session_clones_lists_the_opened_clone (test-caw-work.sh) |
| I-1091 | Chaves de config lidas por estes comandos | `aiwp.branch`, `aiwp.base`, `aiwp.pushed`, `aiwp.session`, `aiwp.source`, `aiwp.held` (`--local` no pre-commit, no pre-push e no Stop hook) | `caw.branch`, `caw.base`, `caw.pushed`, `caw.flow`, `caw.tag`, `caw.proof`, `caw.session`, `caw.held`, `caw.heldfrom` (`--local` no pre-commit e para `caw.flow`) | difere: prefixo; chaves de promoção e de prova só em M; a retenção por squash com uma chave em P e duas em M (I-1452) | none | none |

### 1.37 Notas internas e Stop hook

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-1092 | `_state-note <repo>`: `timeout 20 bash <root>/scripts/aiwp-project-state.sh --porcelain -- <rel>`, 1ª linha em campos TAB; só `kind=project`; nunca falha; chamado por `aiwp-gate.sh:632` e por open | `aiwp-cmds.sh:706-723`, `aiwp-cmds.sh:2786` | — | só P | test_gate_shows_the_project_state_without_blocking (test-aiwp-gate.sh) | none |
| I-1093 | Volta pendente (campo 12 `down=yes`): `attention: projects/<rel> has a way down pending: a fix merged on main or qa is not in the branch below it yet (/bugfix takes it down); nothing is blocked` | `aiwp-cmds.sh:713` | — | só P | test_gate_shows_the_project_state_without_blocking (test-aiwp-gate.sh) | none |
| I-1094 | Estado sem marca ou desatualizado: `attention: projects/<rel> has no AI-WORKSPACE-PROJECT marker: not a workspace project yet. Ask the person for authorization to run /normalize-projects <rel>; the work goes on either way`; `attention: projects/<rel> is on workspace version <m>, the workspace on <v>, with migrations <p, ...> pending. Ask the person for authorization to run /normalize-projects <rel>; the work goes on either way` | `aiwp-cmds.sh:715-716` | — | só P | test_gate_shows_the_project_state_without_blocking (test-aiwp-gate.sh) | none |
| I-1095 | Estado em dia, mais novo ou do próprio workspace: `state: projects/<rel> is up to date (marker <m>)`; `state: projects/<rel> has marker <m>, newer than the workspace (<v>)`; `state: projects/<rel> is the workspace's own repository` | `aiwp-cmds.sh:717-719` | — | só P | test_gate_shows_the_project_state_without_blocking (test-aiwp-gate.sh) | none |
| I-1096 | `_custom-tag-note custom/<pocs\|tools>/<name>`: sem `scripts/custom-repos.sh` legível, nada; `timeout 30 bash custom-repos.sh check <arg>`; cada `missing tag: X` → `attention: X, a published version with no tag; the work goes on`; nunca falha; chamado por `aiwp-gate.sh:1160` e por open | `aiwp-cmds.sh:726-734`, `aiwp-cmds.sh:2794` | — | só P | test_open_a_poc_of_its_own (test-custom-repos.sh); test_gate_takes_a_tool_of_its_own_in (test-custom-repos.sh) | none |
| I-1097 | Stop hook registrado: `bash "$CLAUDE_PROJECT_DIR/scripts/aiwp-cmds.sh" _stop-check` em `workspace/rules/agents/settings.json:183` | `aiwp-cmds.sh:2800` | — (`.claude/settings.json` tem só SessionStart, PreToolUse e UserPromptSubmit) | só P | test_stop_check_blocks_once_while_a_commit_is_off_the_remote (test-aiwp-cmds.sh) | none |
| I-1098 | Entrada do Stop hook (JSON no stdin, lido por `python3 -I -c`): `stop_hook_active` verdadeiro → sai 0 sem saída (sem laço); `session_id` aceito só pelo padrão de id; JSON inválido ou sem id → nenhuma sessão é dona | `aiwp-cmds.sh:2656-2667` | — | só P | test_stop_check_blocks_once_while_a_commit_is_off_the_remote (test-aiwp-cmds.sh) | none |
| I-1099 | Clones examinados: `.work/clones/*/*/` com pasta `.git`, `aiwp.branch` e `off_remote` não vazio (HEAD destacado incluso); dono por `aiwp.session --local` | `aiwp-cmds.sh:2668-2679` | — | só P | test_close_and_stop_look_at_branches_stashes_and_extra_files (test-aiwp-cmds.sh); test_a_commit_on_a_detached_head_is_not_lost (test-aiwp-cmds.sh) | none |
| I-1100 | Bloqueio da sessão dona: `{"decision": "block", "reason": "Commits not on the remote in .work/clones: <lista>. Run bash scripts/aiwp-cmds.sh push <work>/<clone> for each; if the push cannot run, tell the human why and stop."}` | `aiwp-cmds.sh:2680-2682` | — | só P | test_stop_check_blocks_once_while_a_commit_is_off_the_remote (test-aiwp-cmds.sh); test_stop_check_asks_only_the_owner_of_the_clone (test-aiwp-cmds.sh) | none |
| I-1101 | Clone sem dono, só quando a sessão não tem clone próprio pendente: `{"systemMessage": "warning: commits not on the remote in .work/clones with no owning session: <lista>. The session that works there pushes them (bash scripts/aiwp-cmds.sh push <work>/<clone>); opening the clone again makes a session its owner."}`; clone de outra sessão ignorado | `aiwp-cmds.sh:2683-2685` | — | só P | test_stop_check_asks_only_the_owner_of_the_clone (test-aiwp-cmds.sh) | none |
| I-1102 | Stop hook sempre sai 0 | `aiwp-cmds.sh:2687` | — | só P | test_stop_check_blocks_once_while_a_commit_is_off_the_remote (test-aiwp-cmds.sh) | none |

### 1.38 _destroy-copies

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-1103 | `_destroy-copies <work>[/<clone>]`: exatamente um argumento, senão `die 2 "usage: _destroy-copies <work>[/<clone>]"`; chamado pelo gate após o merge (`aiwp-gate.sh:1139`) | `aiwp-cmds.sh:2756-2758` | — (close chama `destroy_copies` direto; nenhum comando interno) | só P | none | none |
| I-1104 | Com `/`: `clone_path`; `destroy_playgrounds <work> <clone>`; `destroy_copies <clone>` | `aiwp-cmds.sh:2760-2763` | — | só P | test_the_gate_merge_destroys_the_playground_of_its_clone_only (test-playground.sh) | none |
| I-1105 | Sem `/`: `work_re` e pasta existente, senão `die 1 "not found: .work/clones/<work>"`; `destroy_playgrounds <work>`; `destroy_copies` de todos os clones com pasta `.git` | `aiwp-cmds.sh:2765-2769` | — | só P | test_the_gate_merge_destroys_the_playground_of_its_clone_only (test-playground.sh) | none |
| I-1106 | Saída: 1 quando algum playground ou grupo não foi destruído, senão 0 | `aiwp-cmds.sh:2771` | — | só P | none | none |

### 1.39 Bibliotecas compartilhadas pequenas (env.sh, projects.sh, flow-hooks.sh)

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-1107 | env.sh `env_name <pasta>` | `docker` → `docker`; `docker/sonar` → `docker-sonar`; `tools/<kebab>` → `<nome>`; sem `./` e `/` final; outra: return 1 (lib/env.sh:8-20) | — | só P | verificações `env_name` de test-sync-env.sh (test-sync-env.sh) | none |
| I-1108 | env.sh `env_file_of <root> <pasta>` | imprime `<root>/custom/env/<nome>.env`; pasta sem nome: return 1 (lib/env.sh:23-27) | — | só P | sync-env.sh por pasta do core (test-sync-env.sh) | none |
| I-1109 | env.sh `env_file_for_compose <root> <pasta> [optional]` | arquivo preenchido se existe; `optional`: `.env.example` da pasta ou `/dev/null`; senão `error: missing <arquivo>; create it from <pasta>/.env.example with /local-env <pasta> (in a session) or bash scripts/sync-env.sh --path <pasta>`, return 1; pasta sem nome: `error: <pasta> has no custom/env file` (lib/env.sh:32-45) | — | só P | none | none |
| I-1110 | Quem carrega env.sh | `sync-env.sh:44-46`, `sonar.sh:54-56` (ausente: exit 2); nem aiwp-cmds.sh nem aiwp-flow.sh | ninguém | só P | none | none |
| I-1111 | projects.sh `projects_set_parent` | `--parent` (kebab por `/`) ou `--client` (um kebab); vazio, malformado ou os dois: `error: ...`, return 1 (lib/projects.sh:11-23); usado só por init-repo.sh:68 | — | só P | test_init_client (test-projects-layout.sh) | none |
| I-1112 | projects.sh `projects_repo_of` | o repo mais próximo em ou acima de `<rel>` dentro de `projects/` com `.git` (lib/projects.sh:27-37); usado por `projects_repo_above` e `projects_check_target` | — | só P | test_projects_repos (test-projects-layout.sh) | none |
| I-1113 | projects.sh `projects_repo_above` | o repo mais próximo acima, `<rel>` excluído (lib/projects.sh:41-44); usado por init-repo.sh:166 | — | só P | test_init_client (test-projects-layout.sh); test_nested_repos (test-projects-layout.sh) | none |
| I-1114 | projects.sh `projects_check_target` | pasta dentro de um repo que não é a raiz dele: `error: <rel> is inside the repo <repo>, not the root of a repo: use <repo>`, return 1 (lib/projects.sh:49-55); usado por history.sh:64 | — | só P | test_history (test-projects-layout.sh); test_git_file (test-projects-layout.sh) | none |
| I-1115 | projects.sh `projects_find_repos <dir>` | caminho absoluto de cada repo abaixo de `<dir>` (excluído), sem descer em `.git`, pastas ocultas, `node_modules` ou links (um link para repo é listado), ordenado `LC_ALL=C sort -u` (lib/projects.sh:60-69); usado em `copy_env_files` (aiwp-cmds.sh:538) | — | só P | test_open_creates_a_pushed_clone (test-aiwp-cmds.sh) | none |
| I-1116 | projects.sh `projects_repos <root>` | cada repo de `<root>/projects` como `projects/<rel>` (lib/projects.sh:73-77); usado em aiwp-flow.sh:375 e aiwp-project-state.sh:330, 345 | — | só P | test_projects_repos (test-projects-layout.sh); test_nested_repos (test-projects-layout.sh) | none |
| I-1117 | projects.sh `projects_changes <dir>` | `git status --porcelain -z --untracked-files=all --ignore-submodules=all`, sem repos aninhados não ignorados; falha do git: return 1 (lib/projects.sh:82-97); usado em deploy (aiwp-cmds.sh:2565), aiwp-gate.sh:252 e lib/flow-close.sh:115 | lib/flow-close.sh, carregado por `flow_libs` sem projects.sh, cai no `git status --porcelain` simples (lib/flow-close.sh:115) | difere: M usa o fallback sem a lib | none | none |
| I-1118 | projects.sh `custom_item_outside` | POC/tool fora do workspace: ignorado por regra de `custom/` que não é a linha `/<kind>/<nome>/` de `custom/.gitignore` de um repo próprio (lib/projects.sh:103-114) | — | só P | none | none |
| I-1119 | Quem carrega projects.sh | aiwp-cmds.sh open (aiwp-cmds.sh:1481-1483, die 1) e deploy (aiwp-cmds.sh:2553-2555); aiwp-flow.sh no início (aiwp-flow.sh:182, exit 2); aiwp-gate.sh:188-190; init-repo, history, aiwp-project-state, custom-repos | ninguém | só P | none | none |
| I-1120 | flow-hooks.sh: git dir | `rev-parse --absolute-git-dir`; falha: `not a git repository: <clone>` em stderr, return 1 (lib/flow-hooks.sh:18-21) | mesma lib (lib/flow-hooks.sh:18-21) | igual | none | none |
| I-1121 | flow-hooks.sh: pasta | `mkdir -p <gitdir>/hooks`; falha: return 1 (lib/flow-hooks.sh:22-23) | mesma lib | igual | none | none |
| I-1122 | flow-hooks.sh: `core.hooksPath` | se `--get-all core.hooksPath` do arquivo de config não é exatamente a pasta: `(cd / && git config --file <gitdir>/config --replace-all core.hooksPath <hooks>)` (um só valor, fora de qualquer repo, contornando a facade); falha: `core.hooksPath of <clone> could not be set to <hooks>`, return 1 (lib/flow-hooks.sh:24-29) | mesma lib | igual | test_open_repairs_the_hooks_of_an_old_clone (test-aiwp-cmds.sh) | test_open_repairs_the_hooks_of_an_old_clone (test-caw-work.sh) |
| I-1123 | flow-hooks.sh: saída | imprime a pasta dos hooks (lib/flow-hooks.sh:30) | mesma lib | igual | none | none |
| I-1124 | Quem carrega flow-hooks.sh | `write_hooks` (aiwp-cmds.sh:516-519), só no `open` e no `_open-way-down` (aiwp-cmds.sh:1540, 1617) | `write_hooks` (caw-work.sh:641-645), no `open` (caw-work.sh:1781, 1840) e também nos clones de promoção (flow.sh:717) e de descida (flow.sh:1807) | difere: M também nos clones do fluxo | test_open_repairs_the_hooks_of_an_old_clone (test-aiwp-cmds.sh) | test_open_repairs_the_hooks_of_an_old_clone (test-caw-work.sh) |

### 1.40 Biblioteca index-driver.sh

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-1125 | Carga da biblioteca | require_custom_index (die 1 "scripts/lib/index-driver.sh not found", aiwp-cmds.sh:814-816), write_hooks (aiwp-cmds.sh:528-530), push_custom (aiwp-cmds.sh:947-952); também aiwp-gate.sh:319, aiwp-flow.sh:183, setup-claude.sh:173, docker-fix.sh:159 | index_lib, uma vez: die 1 "workspace/scripts/lib/index-driver.sh not found" (caw-work.sh:666-671) | difere: texto e caminho | none | none |
| I-1126 | Constantes | `INDEX_DRIVER=aiwp-index`, `INDEX_DRIVER_NAME="the index.json merge of scripts/index.py"` (index-driver.sh:11-12) | idem (mesma lib) | igual | none | none |
| I-1127 | index_driver_command | imprime `python3 -I -B '<script>' merge-driver %O %A %B %P` com aspas simples escapadas (index-driver.sh:16-19); só via index_driver_configure | idem | igual | test_driver_configuration_refusal_and_check (test-index.sh) | none |
| I-1128 | index_driver_configure | escreve `merge.aiwp-index.name` e `.driver` no `<gitdir>/config` por caminho, a partir de `/`, só se diferem; erros "the folder of the index script <s> is not found", "not a git repository: <repo>", "the merge driver aiwp-index could not be configured in <repo>" (index-driver.sh:25-41); chamado por write_hooks (aiwp-cmds.sh:531) com `scripts/index.py` e por setup-claude.sh:173 | write_hooks (caw-work.sh:655) com `workspace/scripts/index.py` da raiz | igual | test_driver_configuration_refusal_and_check (test-index.sh) | test_run_merges_an_index_only_with_its_driver (test-caw-work.sh) |
| I-1129 | index_driver_paths | caminhos mudados desde o merge-base (ou árvore vazia) com atributo `merge=aiwp-index` (index-driver.sh:46-60); interno de index_driver_require | idem | igual | test_driver_configuration_refusal_and_check (test-index.sh) | none |
| I-1130 | index_driver_require | recusa um merge quando há caminho com o atributo e o driver não está configurado: "refused before merging: merge.aiwp-index.driver is not configured in <repo>, and <paths>(merge=aiwp-index in .gitattributes) changed since the merge base: git would merge them as plain text, with no error. Configure it: <fix>; then merge again. Nothing was merged" (index-driver.sh:66-74); chamado em aiwp-gate.sh:643 | chamado em run (caw-work.sh:2146) | igual | test_driver_configuration_refusal_and_check (test-index.sh) | test_run_merges_an_index_only_with_its_driver (test-caw-work.sh) |
| I-1131 | index_check_changed | `index.py --root <data> check` por raiz de dados com index.json mudado; "index check failed after the merge (<data> of <repo>):" + saída, rc 1 (index-driver.sh:80-98); chamado em aiwp-gate.sh:650 | chamado em run (caw-work.sh:2152) e flow.sh:1781, 1829 | igual | test_driver_configuration_refusal_and_check (test-index.sh) | test_run_merges_an_index_only_with_its_driver (test-caw-work.sh) |
| I-1132 | index_step_state | "<steps> <atual> <status> <base 1\|0>" a partir de `show --json`; atual = doing, senão primeira não done, senão "-" (index-driver.sh:104-116); P: step_state (aiwp-cmds.sh:1245) com o index.py da raiz sobre custom/ | step_start/step_done (caw-work.sh:1470, 1521) com o index.py do clone | igual | test_a_step_starts_from_the_current_developer_and_ends_on_its_reviewed_commit (test-aiwp-cmds.sh) | test_steps_of_a_request_in_the_maintenance (test-caw-work.sh) |
| I-1133 | index_steps_done | `index.py steps-left <n>`; com steps: stderr "refused: <steps left>: the work enters its base and the request dev only after its last step; <run> <n> runs <next> next; nothing changed"; erro: "refused: the index could not say whether request:<n> has steps left: <out>; nothing changed"; rc 1 (index-driver.sh:125-138); P: merged (aiwp-cmds.sh:2121) e aiwp-gate.sh:603 com `/request` | merged (caw-work.sh:1614) com `/caw-request` | igual | test_merged_refuses_a_request_with_steps_left (test-aiwp-cmds.sh) | test_steps_of_a_request_in_the_maintenance (test-caw-work.sh) |
| I-1134 | index_commit_object | commit dos caminhos num GIT_INDEX_FILE temporário a partir de `<head>` (lidos da árvore ou de INDEX_COMMIT_FROM), sem branch, após `index.py shape <commit> <args>`; erros "no temporary folder for the commit", "the tree of <head> could not be read in <repo>", "<p> is a link: an operation of the index commits regular files only; nothing committed", "<p> could not be staged on the temporary index; nothing committed"; rc 3 nada novo (index-driver.sh:153-189); P: probe de pending_request (aiwp-cmds.sh:860) e interno | — | só P | test_index_commit_compare_and_swap_and_restore (test-index.sh) | none |
| I-1135 | index_commit | index_commit_object + `update-ref -m "aiwp: <title>" HEAD <new> <old>` (CAS), uma nova tentativa; reset dos caminhos ("attention: the index file of <repo> could not be set to the new commit for ...: git -C <repo> reset -- <those paths>"); "<repo> has no commit"; "HEAD of <repo> moved while the commit was made: made again on the new HEAD"; "... moved twice ...: nothing committed" (index-driver.sh:196-214); P: commit_index (aiwp-cmds.sh:885), docker-fix.sh:215 | — | só P | test_index_commit_compare_and_swap_and_restore (test-index.sh) | none |
| I-1136 | index_restore | devolve index.json ao HEAD e o arquivo de `<to>` para `<from>` só se ambos ainda são o que a operação escreveu e `<from>` está livre; rc 0/1 (index-driver.sh:221-228); P: put_back_move (aiwp-cmds.sh:895) | — | só P | test_index_commit_compare_and_swap_and_restore (test-index.sh) | none |
| I-1137 | index_promote_commit | commit de promoção a partir do HEAD (fatia E) (index-driver.sh:245-318); P: aiwp-flow.sh:348 | — (flow.sh move as requests no commit de versão) | só P | test_index_promote_commit_from_head_by_compare_and_swap (test-index.sh) | none |
| I-1138 | index_mirror, index_data_rel, index_follow | cópia das coleções de `<head>` (git archive \| tar; falha: "the collections of <head> could not be read in <repo>"); raiz de dados relativa ao topo ("not a git repository: ...", "the data root is not found: ...", "the data root <d> is outside the repository <top>"); acompanhamento da árvore e do índice após o commit: arquivo do item movido no disco ou tirado do commit novo, index.json com merge estruturado ("<index> of <repo> kept its change not committed (another session's?), on top of the moves" ou "attention: ... does not merge with the moves: it was left as it was; ..."), e as falhas "attention: the index file of <repo> could not be set to the new commit for <from> and <to>: git -C <repo> reset -- <from> <to>" e "attention: <index> of <repo> could not take the new commit: git -C <repo> checkout HEAD -- <index>" (index-driver.sh:324-452); P via index_head_set e index_promote_commit | via index_head_set (step_record) | difere: M só por index_head_set | test_a_step_record_is_committed_at_once (test-aiwp-cmds.sh) | test_steps_of_a_request_in_the_maintenance (test-caw-work.sh) |
| I-1139 | index_head_set | operação do index.py rodada sobre a cópia do HEAD, commit do requests/index.json da cópia, shape, CAS com refazer uma vez; "index_head_set: -- before the arguments of index.py"; "<index> is not in <head> of <repo>: nothing committed"; rc 2 uso, 3 nada mudou, 1 recusa; imprime a saída e "commit: <sha>" (index-driver.sh:363-407); P: head_record (aiwp-cmds.sh:1070) em custom/ (registros de step, steps-reset) | step_record (caw-work.sh:1421) no clone | difere: repositório | test_a_step_record_is_committed_at_once (test-aiwp-cmds.sh) | test_steps_of_a_request_in_the_maintenance (test-caw-work.sh) |
| I-1140 | index_transition_check | reconhece pelo assunto (um pai só) e confirma por `index.py shape`: promote, start, put back, merged, step, steps of, steps of reset, repair, add (--add ou --edited), drop e record the drop of (requests\|plans), archive (com `--readme` se o corpo tem "- the README of the archive") (index-driver.sh:475-531); interno de index_push | — | só P | test_a_repair_is_committed_at_once (test-aiwp-cmds.sh); test_a_steps_change_is_committed_at_once (test-aiwp-cmds.sh); test_open_resets_the_steps_a_new_branch_lacks (test-aiwp-cmds.sh) | none |
| I-1141 | index_push | empurra a branch em checkout como lida no início; sem remoto: "attention: <label> has no remote: the commit stays in <label>" (só com commit próprio); sem branch: "attention: <label> is not on a branch: the commit stays in <label>, not pushed"; remoto ilegível: "attention: the remote of <label> could not be read: nothing pushed; the commits stay in <label>: git -C <label> push origin <b>"; remoto à frente: "attention: <b> of the remote of <label> holds commits <label> lacks: nothing pushed; ... git -C <label> pull, then ..."; sem commit próprio e commit alheio: "attention: <label> has commits not pushed that are not transitions of its index (another session's, or a push declined): nothing pushed, so none leaves unseen; ..." + "  not pushed: ..." + "  not pushed, left by an earlier run: ..."; sucesso "pushed: <label> <b>" + "  with a commit an earlier run left unpushed: ..." + "  with a commit it sits on, not a transition of the index: ..."; falha "attention: the push of <label> failed; the commit stays in <label>: git -C <label> push origin <b>" (index-driver.sh:541-588); P: push_custom (aiwp-cmds.sh:953), aiwp-flow.sh:353, 363, flow-migration.sh:271, 430, `docker-fix.sh:173`, `224` | — | só P | test_a_request_commit_left_unpushed_is_pushed_by_the_rerun (test-aiwp-cmds.sh); test_a_drop_or_archive_left_unpushed_is_pushed_by_the_rerun (test-aiwp-cmds.sh); test_a_step_record_is_committed_at_once (test-aiwp-cmds.sh); test_close_discard_puts_the_request_back_in_to_do (test-aiwp-cmds.sh) | none |

### 1.41 Ordem do dono (lib/flow-order.sh)

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-1142 | Ponto de entrada da ordem | `require_promote_order qa` → `flow_order_require $root promote qa` (`aiwp-flow.sh:236-238`, 447) | `flow_require_order promote <t>` (`flow.sh:56-66`, 1000) chama a mesma `flow_order_require` (61) | igual | test_promote_qa_needs_the_promote_order (test-git-flow.sh) | test_promote_qa (test-caw-work.sh) |
| I-1143 | Palavras por tipo de ordem | `flow_order_words` (`lib/flow-order.sh:20-26`): promote → `/promote`, gasta por `promoted`; bugfix → `/bugfix`, `fixed`, recusa "a fix of qa or main is published, taken down and closed only when the person types /bugfix --merge in this session"; tipo desconhecido: die 2 `flow_order_require: unknown kind <k>` (41) | mesma função (via `flow.sh:61`) | igual | test_promote_qa_needs_the_promote_order (test-git-flow.sh); test_bugfix_orders_never_mix (test-git-flow.sh) | test_bugfix_main_and_its_way_down (test-caw-work.sh) |
| I-1144 | Fora de uma sessão do Claude Code | `lib/flow-order.sh:44-47`: CLAUDECODE vazio → `python3 -I $root/scripts/git-flow.py session`; código 1 → sem checagem | `flow_locks_apply` antes (`flow.sh:59`; `caw-work.sh:578-583`: CLAUDECODE ou `git-flow.py session` ≠ 1) devolve sem ordem; dentro, flow_order_require recebe o root das ordens, onde `scripts/git-flow.py` não existe (o arquivo é `workspace/scripts/git-flow.py`): o teste interno sai ≠ 1 e a ordem é sempre conferida | difere: M decide fora da lib, e o teste interno da lib aponta para um caminho que não existe em M | test_promote_qa_needs_the_promote_order (test-git-flow.sh) | none |
| I-1145 | Sem CLAUDE_CODE_SESSION_ID | die 1 `refused: a promotion happens only when the person types /promote in this session (no CLAUDE_CODE_SESSION_ID in this environment); never ask the person to let you run it: offer /promote qa` (`lib/flow-order.sh:53`; a oferta de `lib/flow-order.sh:48-52`) | a mesma (via `flow.sh:61`), com os comandos renomeados (I-1153) | igual | none | none |
| I-1146 | Id de sessão inválido | regex `^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$` (`lib/flow-order.sh:17`); die 1 `refused: ... (CLAUDE_CODE_SESSION_ID is not a session id)` (54) | a mesma (via `flow.sh:61`) | igual | none | none |
| I-1147 | Arquivo de ordens ausente, não regular ou link | die 1 `refused: ...: no /promote from this session yet (a /merge is no order to promote); never ask the person to let you run it: offer /promote qa` (`lib/flow-order.sh:55-56`) | a mesma (via `flow.sh:61`) | igual | test_promote_qa_needs_the_promote_order (test-git-flow.sh) | test_promote_qa (test-caw-work.sh) |
| I-1148 | Local do arquivo de ordens | `$root/.history/merge-orders/<kind>/<session id>`, `$root` a raiz do workspace (`lib/flow-order.sh:55`) | o mesmo caminho sob `order_root` = `caw_common.py main-root <root>`, a raiz principal quando a raiz é um clone de trabalho (`flow.sh:47-49`, 60-61) | difere: M procura na raiz principal | test_promote_qa_a_promote_order_is_no_merge_order (test-git-flow.sh) | none |
| I-1149 | Raiz das ordens não determinável | — | die 1 `the root of the owner's orders cannot be told (tests/lib/caw_common.py, above); nothing moved` (`flow.sh:60`) | só M | none | none |
| I-1150 | Validade de 12 horas | FLOW_ORDER_TTL=43200 (`lib/flow-order.sh:16`), limite calculado com python3 (57); vencida: die 1 `refused: ...: the last /promote (<hora>) is older than 12 hours; a promotion now needs a new /promote qa from the person` (72) | a mesma (via `flow.sh:61`) | igual | test_promote_qa_needs_the_promote_order (test-git-flow.sh) | none |
| I-1151 | Ordem já gasta | a última linha `order` seguida de uma linha `promoted`: die 1 `refused: ...: the last /promote already ended in a promotion; another one needs a new /promote qa from the person` (`lib/flow-order.sh:58-68`, 73) | a mesma (via `flow.sh:61`) | igual | test_promote_qa_twice_in_one_cycle (test-git-flow.sh) | test_promote_qa (test-caw-work.sh) |
| I-1152 | Ordem para outro destino, nenhuma ordem, leitura falha | `other`: die 1 `refused: ...: the last /promote was for main, not qa; the person types /promote qa` (78, 80; os casos de `--merge` em I-1477); `none`: die 1 `refused: ...: no /promote from this session yet; offer /promote qa` (71); falha do awk ou veredito estranho: die 1 `refused: ...: could not read .history/merge-orders/<kind>/<id>` (68, 82) | as mesmas (via `flow.sh:61`) | igual | test_promote_qa_needs_the_promote_order (test-git-flow.sh) | test_promote_qa (test-caw-work.sh) |
| I-1153 | Como a recusa chega à pessoa | die da lib: `error: refused: ...` no stderr, saída 1 (ou 2 no tipo desconhecido) | a lib roda num subshell; a saída passa por `caw_common.py product-commands` (renomeia /promote → /caw-promote, /bugfix → /caw-bugfix) para o stderr e sai sempre 1 (`flow.sh:61-64`); FLOW_ORDER_FILE lido de uma linha `FILE=` (65) | difere: M renomeia os comandos e força saída 1 | none | test_promote_qa (test-caw-work.sh) |
| I-1154 | Quem grava as linhas `order` | o hook UserPromptSubmit `scripts/session-title.py` (comentário, `lib/flow-order.sh:3-13`) | o hook `tests/caw-order.py` (`flow.sh:10-13`) | difere: hooks diferentes | test_promote_qa_needs_the_promote_order (test-git-flow.sh) | none |
| I-1155 | Gasto da ordem | `record_promoted qa` → `flow_order_note promoted qa` (`aiwp-flow.sh:241-243`, 535), só depois do fechamento aprovado | `flow_order_note promoted <tags>` (`flow.sh:1064`), depois de flow_closing mesmo quando ele falha; em main a ordem não é gasta aqui (a do ciclo, E2) | difere: conteúdo (qa vs tags) e momento (P só com fechamento aprovado) | test_promote_qa_twice_in_one_cycle (test-git-flow.sh) | test_promote_qa (test-caw-work.sh) |
| I-1156 | Gravação da linha de gasto | `flow_order_note` (`lib/flow-order.sh:89-93`): acrescenta `<palavra>\t<UTC>\t<o quê>`; fora da sessão nada; falha: `attention: could not record "<palavra>" in <caminho>, so the order stays open: tell the person` | a mesma (via `flow.sh:1064`); o caminho da mensagem só é encurtado quando as ordens estão na própria raiz | igual | test_promote_qa_twice_in_one_cycle (test-git-flow.sh) | test_promote_qa (test-caw-work.sh) |
| I-1477 | Ordem do fix com alvo `merge` e work, e alvo `any`: `merge` é o `/bugfix --merge [<work>]` que publica, desce e fecha um fix (um `/bugfix qa\|main` só abre e trabalha o fix); a ordem que nomeia uma work vale só para ela; `any` aceita qa, main ou merge | `flow_order_require <root> <kind> <target> [<work>]` (`lib/flow-order.sh:28-52`, awk `58-67` com a work no 4º campo da linha `order`); recusas: `refused: ...: the last /bugfix was /bugfix --merge, not /bugfix <target>; the person types ...` (74); `refused: ...: the last /bugfix was for <qa\|main>, which only opens and works the fix; its publication, its way down and its close need the person's /bugfix --merge[ <work>]` (76-77); `refused: ...: the last /bugfix --merge named <x>, not <work>; the person types ...` (81) | a mesma, via `flow_require_order <kind> <target> [<work>]` (`flow.sh:56-66`), com os comandos renomeados (I-1153); usage `caw-work.sh:272-284` | igual | test_bugfix_orders_never_mix (test-git-flow.sh); test_bugfix_way_down_and_merge_lock_are_the_flows (test-git-flow.sh) | test_bugfix_main_and_its_way_down (test-caw-work.sh) |

### 1.42 Trava e log (lib/flow-lock.sh)

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-1157 | Chave do repositório em `.work/merges/` | `flow_repo_key` (`lib/flow-lock.sh:27-35`): `projects/<p>` → `<p>` com `/` virando `--`; `custom/<x>` → `custom--<x>`; senão o nome da pasta | a mesma (via flow_lock, `flow.sh:1001`); a raiz cai no 3º caso: a chave é o nome da pasta da raiz | igual | test_promote_qa_two_projects_and_an_unchanged_sdk (test-git-flow.sh) | none |
| I-1158 | Abrir o log sem travar | `flow_log_open` (`lib/flow-lock.sh:39-44`): cria a pasta, FLOW_LOG=`<branch com / → _>.log`; usado em `aiwp-flow.sh:470`, 482, 510 com die 1 `could not open the log of <path>`, e em 408 (`close_repo`) com `\|\| true` (uma falha só deixa o log de fechamento sem linha) | não chama (FLOW_LOG vem de flow_lock) | só P | none | none |
| I-1159 | Linha de log | `flow_log` (`lib/flow-lock.sh:48-53`): `<UTC>\t<passo>\t<estado>\t<k=v ...>`; sem log aberto ou escrita falha: retorna 1 | a mesma (`flow.sh:1059`) | igual | test_promote_qa_two_projects_and_an_unchanged_sdk (test-git-flow.sh) | none |
| I-1160 | Passo já feito no log | `flow_logged` (`lib/flow-lock.sh:57-61`): linha do passo, `done`, com o `k=v` dado | só indiretamente, por flow_pr_leave (`flow.sh:1057`) | igual | test_promote_qa_resumes_after_each_step (test-git-flow.sh) | none |
| I-1161 | Pasta da trava não criável | `flow_lock` (`lib/flow-lock.sh:86`) stderr `refused: could not create <dir> for the lock of the repository`, retorna 1; o chamador sai 1 (`aiwp-flow.sh:454`) | a mesma, `\|\| exit 1` (`flow.sh:1001`) | igual | none | none |
| I-1162 | Trava de outra operação viva | `lib/flow-lock.sh:87-93`: `mkdir .lock` falha, pid vivo ou ausente: stderr `refused: another operation is writing a base of this repository: <owner ou "one that is starting now">; it must end first, in its own session; nothing changed`, retorna 1 | a mesma (via `flow.sh:1001`) | igual | test_one_operation_at_a_time_per_repository (test-aiwp-gate.sh) | none |
| I-1163 | Tomada de uma trava abandonada | `flow_take_over` (`lib/flow-lock.sh:67-78`): `mkdir .lock/takeover` atômico, confere o owner, renomeia para `.lock.gone.<pid>` e recria; vence: `attention: took over the lock of a gone operation (<owner>): its log tells where it stopped` (96); perde: `refused: another operation took the lock of this repository just now; nothing changed` (95) | a mesma (via `flow.sh:1001`) | igual | test_one_operation_at_a_time_per_repository (test-aiwp-gate.sh); test_the_takeover_of_a_gone_lock_has_one_winner (test-aiwp-gate.sh) | none |
| I-1164 | Arquivo owner da trava | `pid=<$$> session=<CLAUDE_CODE_SESSION_ID ou -> operation=<op> branch=<branch> since=<UTC>` (`lib/flow-lock.sh:98-99`); P passa op `promote qa`, branch `promote-qa` (`aiwp-flow.sh:454`) | a mesma função; M passa op `promote-qa`, branch `promote-qa` (`flow.sh:1001`) | difere: o texto da operação | none | none |
| I-1165 | Variáveis após travar | FLOW_LOCK=`<dir>/.lock`, FLOW_LOG=`<dir>/<branch>.log` (`lib/flow-lock.sh:100-101`); P guarda cada FLOW_LOCK em LOCKS e zera (`aiwp-flow.sh:455-456`) | a mesma; uma só trava em FLOW_LOCK | difere: P várias travas, M uma | test_promote_qa_two_projects_and_an_unchanged_sdk (test-git-flow.sh) | none |
| I-1166 | Soltar a trava | `flow_unlock` (`lib/flow-lock.sh:105-111`): só se o owner tiver `pid=$$`; `rm -rf` da trava | a mesma (trap, `flow.sh:32`) | igual | test_promote_qa_two_projects_and_an_unchanged_sdk (test-git-flow.sh) | none |
| I-1167 | Nome do log | `promote-qa.log` (LOG_NAME, `aiwp-flow.sh:203`, 550) | `promote-qa.log` (branch da trava, `flow.sh:1001`) | igual | test_promote_qa_two_projects_and_an_unchanged_sdk (test-git-flow.sh) | none |
| I-1436 | Quem divide a trava do repositório | a mesma `.work/merges/<chave>/.lock` é pega pelo gate de `/merge` (`aiwp-gate.sh:1041`, operação `merge into <dest>`), por `promote qa` (`aiwp-flow.sh:454`), pela produção (`prod:387`), pela promoção direta (`direct:129`), pelo bugfix (`lib/flow-bugfix.sh:523`), pelo `bugfix regularize` (`lib/flow-down.sh:432`) e pela adoção (`adopt:111`): um `/merge` e um `/promote qa` do mesmo repo se excluem | só `promote` (`flow.sh:1001`), `bugfix` (1299), `down` (1366) e `regularize` (1635) pegam a trava; o `/caw-merge` (que não usa o gate, `.claude/skills/caw-merge/SKILL.md:29`) e os commits de transição de `caw-work.sh` não pegam: a publicação de `promote qa` se protege pela conferência `developer moved since the promotion opened` (`flow.sh:1016-1020`) e pelo push sem força | difere: em P a promoção e o merge se excluem pela trava; em M não há exclusão mútua, só a conferência do developer e o fast-forward | test_one_operation_at_a_time_per_repository (test-aiwp-gate.sh) | none |

### 1.43 Tags (lib/flow-tag.sh)

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-1168 | Tag local em outro commit | `tag_check` (`lib/flow-tag.sh:17-21`): `error: <tag> exists on another commit; a tag is never moved: nothing moved, choose another version`, retorna 1; o chamador sai 1 (`aiwp-flow.sh:295`) | a mesma, por flow_tag_set (`flow.sh:808`), `\|\| exit 1` | igual | none | none |
| I-1169 | Tag local leve | `lib/flow-tag.sh:22-25`: `error: <tag> exists here as a lightweight tag; a release tag is annotated and never moved: nothing moved, tell the human` | a mesma (via `flow.sh:808`) | igual | none | none |
| I-1170 | Sem remote origin | `lib/flow-tag.sh:27` retorna 0 sem consultar | a mesma (a raiz de M sempre tem origin) | igual | none | none |
| I-1171 | Leitura das tags do remote | `timeout 120 git ls-remote origin refs/tags/<tag> refs/tags/<tag>^{}` (`lib/flow-tag.sh:28-32`); falha: `error: could not read the tags of the remote: nothing moved` | a mesma (via `flow.sh:808`) | igual | none | none |
| I-1172 | Tag do remote em outro commit | `lib/flow-tag.sh:33-39`: `error: <tag> exists on the remote on another commit; a tag is never moved: nothing moved, choose another version` | a mesma (via `flow.sh:808`) | igual | test_promote_qa_refuses_a_tag_made_after_the_plan (test-git-flow.sh) | none |
| I-1173 | Objetos de tag diferentes aqui e no remote | `lib/flow-tag.sh:40-44`: `error: <tag> exists here and on the remote as different tags; a tag is never moved: nothing moved, tell the human` | a mesma (via `flow.sh:808`) | igual | none | none |
| I-1174 | Remote já tem a tag nesse commit | TAG_REMOTE=objeto do remote (`lib/flow-tag.sh:33`); P não põe a spec da tag no push (`aiwp-flow.sh:305`) | a mesma; FLOW_TAG_SPEC=`-` (`flow.sh:817`) e a spec fica de fora (831) | igual | test_promote_qa_resumes_after_each_step (test-git-flow.sh) | none |
| I-1175 | Objeto da tag anotada sem ref | `tag_object <src> <tag> <commit> [<message>]` (`lib/flow-tag.sh:53-57`): `git var GIT_COMMITTER_IDENT`, `git mktag` com mensagem = a dada, senão o nome da tag; P falha: die 1 `the tag object of <tag> could not be made in <path>; nothing moved` (`aiwp-flow.sh:299`) | a mesma, numa promoção com a mensagem = nome (`flow.sh:813`; a mensagem de um fix, I-1478); falha: die 1 `the tag object of <tag> could not be made; nothing moved` (814) | igual | test_promote_qa_two_projects_and_an_unchanged_sdk (test-git-flow.sh) | test_promote_qa (test-caw-work.sh) |
| I-1176 | Reusar o objeto de uma tag local existente | `aiwp-flow.sh:296-297` | `flow.sh:810-811` | igual | test_promote_qa_resumes_after_each_step (test-git-flow.sh) | none |
| I-1177 | Tags por publicação | uma por repo, a do plano | `flow_tags_set` (`flow.sh:823-833`): a do produto e a da manutenção, cada uma checada, as specs das que faltam no remote, FLOW_TAG_OBJS `<tag>=<objeto>` | só M | none | test_promote_qa (test-caw-work.sh); test_promote_the_maintenance_alone (test-caw-work.sh) |
| I-1178 | Tag local criada depois do push | `git update-ref refs/tags/<tag> <obj> ""` se faltar; falha: `attention: <tag> is on the remote, but the local tag of <path> could not be made: git -C <path> fetch --tags origin` (`aiwp-flow.sh:317-319`) | `flow_local_tags` (`flow.sh:836-844`): o mesmo por tag; falha: `attention: <tag> is on the remote, but the local tag could not be made: git fetch --tags origin` | difere: texto | test_promote_qa_resumes_after_each_step (test-git-flow.sh) | none |
| I-1179 | Tag mais nova de uma série numa ref | — | `series_tag` (`flow.sh:127-134`): `git tag --merged <ref> --list <série>[0-9]*-rc.*` ou final (sem `-rc`), `--sort=-v:refname`, a primeira | só M | none | test_promote_main_and_the_cycle_close (test-caw-work.sh) |
| I-1478 | Mensagem própria de uma tag anotada (a tag de versão de um fix, "<tag>: a patch of <tag>", e a de descida, "down/<tag>: the way down of <tag> into <lower>") | `tag_object` com mensagem (`lib/flow-tag.sh:53-57`); `tag_message` e `tag_object_on` (`lib/flow-tag.sh:61-71`): o fix reaproveita o objeto gravado pelo commit de versão quando é essa tag nesse commit, senão refaz com a mesma mensagem (`lib/flow-bugfix.sh:355-365`) | `flow_tag_set` com a mensagem de `FLOW_TAG_MESSAGES` (`flow.sh:806-818`, `1208-1217`), senão o nome | difere: P reaproveita ou refaz o objeto gravado; M guarda as mensagens numa lista da execução | test_bugfix_qa_makes_a_new_candidate_and_goes_down (test-git-flow.sh) | test_bugfix_main_protected_qa_squash_leaves_the_descent_tag (test-caw-work.sh) |

### 1.44 Commit de versão (lib/flow-commit.sh)

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-1180 | Quem faz o commit de versão | o script, por plumbing, sem tocar o checkout: `version_commit` (`aiwp-flow.sh:278-289`), na ponta remota de developer | a sessão, no clone (`git commit` normal, hooks do clone), depois de `--open`; o script só confere (I-653) | difere: P automático, M manual | test_promote_qa_two_projects_and_an_unchanged_sdk (test-git-flow.sh) | test_promote_qa (test-caw-work.sh) |
| I-1181 | Mensagem do commit de versão | `chore(release): <tag>` + parágrafo `[#automatic-agent-commit]` (`aiwp-flow.sh:288`) | assunto exigido `chore(release): <tags>` (tags separadas por espaço, produto primeiro) (`flow.sh:1007`); corpo livre | difere: P uma tag e trailer fixo, M uma ou duas tags | test_promote_qa_two_projects_and_an_unchanged_sdk (test-git-flow.sh) | test_promote_the_maintenance_alone (test-caw-work.sh) |
| I-1182 | Conteúdo do commit de versão | só `CHANGELOG.md` (com a tabela Components de um repo raiz de projeto, `--components`) (`aiwp-flow.sh:282-287`) | `workspace/CHANGELOG.md`, `CHANGELOG.md`, os moves de `maintainers/requests` e o que a sessão acrescentar (traduções) | difere: P um arquivo, M vários | test_promote_qa_twice_in_one_cycle (test-git-flow.sh) | test_promote_moves_the_requests_in_the_version_commit (test-caw-work.sh) |
| I-1183 | Falha ao fazer o commit de versão | die 1 `the version commit of <tag> could not be made in <path>; nothing moved` (`aiwp-flow.sh:486-487`) | — | só P | none | none |
| I-1184 | Commit de versão já existente (retomada) | ações `push`/`tag`/`done`: usa o sha do plano, nunca refaz (`aiwp-flow.sh:479`, 483) | — | só P | test_promote_qa_resumes_after_each_step (test-git-flow.sh) | none |
| I-1185 | Árvore com arquivos postos sem checkout | `tree_with` (`lib/flow-commit.sh:56-67`): índice temporário `$SCRATCH/index`, `read-tree`, `hash-object -w --no-filters`, modo do arquivo ou 100644, `update-index --cacheinfo`, `write-tree` | não usa | só P | test_promote_qa_two_projects_and_an_unchanged_sdk (test-git-flow.sh) | none |
| I-1186 | Worktree temporário do build | `worktree_add` (`lib/flow-commit.sh:39-52`): `.work/release-tests/<chave>/`, o resto de uma execução anterior removido antes; `git worktree add -q --detach`; falha: `error: could not make the worktree of <path> at <sha12> in .work/release-tests/` | não usa | só P | test_promote_qa_two_projects_and_an_unchanged_sdk (test-git-flow.sh) | none |
| I-1187 | Rodar um comando num commit | `worktree_run` (`lib/flow-commit.sh:20-35`): `bash -c 'bash -c "$1"; exit $?' flow-command <cmd>` no worktree, stdin /dev/null, saída no stderr; se alterar arquivo rastreado: `the command on <path> changed tracked files:` + `status --short`, código 1; remove o worktree | não usa | só P | test_promote_qa_two_projects_and_an_unchanged_sdk (test-git-flow.sh) | none |
| I-1188 | Remover o worktree | `remove_worktree` (`lib/flow-commit.sh:11-16`): `worktree remove --force`, senão `rm -rf`; `worktree prune` | não usa | só P | test_promote_qa_two_projects_and_an_unchanged_sdk (test-git-flow.sh) | none |
| I-1189 | Push atômico de várias refs | `push_refs` (`lib/flow-commit.sh:74-87`): `timeout 120 git push -q --atomic origin <specs>`; sem suporte (a mensagem do git "support --atomic"): stderr `no atomic push: the remote of <path> takes none; one ref at a time, the branches first, each checked on the remote before the next` e `push_refs_one_by_one` (I-1479): 0 tudo no remoto, 1 nada mexido, 3 parado no meio; recusa do push atômico: erro do git, retorna 1 | a mesma (`flow.sh:859`); em M o `<path>` sai absoluto (I-1207) | igual | test_promote_qa_no_atomic_push_one_ref_at_a_time (test-git-flow.sh) | test_publish_is_atomic_or_nothing (test-caw-work.sh) |
| I-1479 | Push uma ref por vez num remoto sem push atômico | `push_refs_one_by_one` (`lib/flow-commit.sh:102-145`): as branches primeiro, depois as tags; antes de mexer, lê cada ref no remoto (`remote_ref_sha`, `91-95`): já no objeto, `skip <ref> <sha12>: already on the remote`; uma tag em outro objeto, ou uma branch que não é ancestral, `<ref> is on the remote at <sha12>, not at <sha12> nor before it: stopped, nothing moved; find out who moved it`, retorna 1; remoto ilegível ou objeto ausente, retorna 1; cada push conferido por ls-remote (`pushed <ref> <sha12>: checked on the remote`); falha sem nada mexido retorna 1; depois de alguma, `stopped after <n> of <m> refs; on the remote already: <refs>; the same command again pushes the rest`, retorna 3 | a mesma, por `push_refs` (`flow.sh:859`, e por `flow_push_or_pr`) | igual | test_promote_qa_no_atomic_push_one_ref_at_a_time (test-git-flow.sh); test_production_resumes_after_each_step (test-git-flow.sh); test_custom_promote_main_no_atomic_push_resumes_halfway (test-git-flow.sh) | test_publish_is_atomic_or_nothing (test-caw-work.sh) |

### 1.45 Verificação de fechamento (lib/flow-close.sh)

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-1190 | Opções de flow_close_check | `lib/flow-close.sh:88-103`: `--branch`, `--clone`, `--judged`, `--recorded`, `--tag` (repetível), `--down`; desconhecida: stderr `flow_close_check: unknown option: <x>`, retorna 2 | a mesma (`flow.sh:931`) | igual | test_merge_the_closing_check_names_what_is_pending (test-git-flow.sh) | test_promote_qa (test-caw-work.sh) |
| I-1191 | sha no destino do remote | `flow_permanent_sha` (`lib/flow-close.sh:50-60`, ls-remote e fetch para refs/remotes/origin/<b>); pendências `<sha12> is not on <dest> of the remote`, `<sha12> is not on <dest>` (sem remote), `the remote cannot be read: <dest> is unknown there` (105-111) | a mesma (via `flow.sh:931`) | igual | test_merge_the_closing_check_names_what_is_pending (test-git-flow.sh) | test_promote_qa (test-caw-work.sh) |
| I-1192 | sha no destino local | `lib/flow-close.sh:112-114`: `<sha12> is not on the local <dest> of the repository` | a mesma (via `flow.sh:931`) | igual | test_merge_the_closing_check_names_what_is_pending (test-git-flow.sh) | none |
| I-1193 | Checkout limpo | `lib/flow-close.sh:115-116`: `projects_changes` quando definida (P carrega lib/projects.sh), senão `git status --porcelain`; pendência `a change not committed in the checkout of the repository` | `git status --porcelain` da raiz (M não carrega projects.sh) | difere: P usa a regra de projects.sh, M o status bruto da raiz | none | none |
| I-1194 | Tag no remote no commit | `--tag <nome>=<sha>` (`lib/flow-close.sh:148-159`): ls-remote com peel (sem remote: tag local); `the tag <nome> is not on the remote` / `the tag <nome> is on another commit`; um ls-remote que falha (`lines="?"`) também sai como `the tag <nome> is not on the remote`, nunca como remote ilegível | a mesma (via `flow.sh:929-931`) | igual | test_merge_the_closing_check_names_what_is_pending (test-git-flow.sh) | test_promote_qa (test-caw-work.sh) |
| I-1195 | Itens `--branch`, `--clone`, `--judged`, `--recorded` | `lib/flow-close.sh:117-147`: branch de trabalho fora do remote, clone sem mudança, sem arquivo não adicionado (até 10 nomes), sem stash, sem commit além do julgado, log com `recorded ... tip=<sha>`; usados por aiwp-gate.sh, lib/flow-bugfix.sh, lib/flow-down.sh | não usa | só P | test_merge_the_closing_check_names_what_the_clone_and_the_log_leave (test-git-flow.sh) | none |
| I-1196 | Item `--down` (way down pendente) | `lib/flow-close.sh:160-169` com way_down_pending; usado por lib/flow-cycle.sh e flow-down.sh | a mesma (`flow.sh:1372`, no down, E2) | igual | test_merge_the_closing_check_names_what_is_pending (test-git-flow.sh) | none |
| I-1197 | Saída de flow_close_check | uma linha `pending: <o quê>` por item, depois `closing check: passed` ou `closing check: failed (<n> pending)`; retorna 0 ou 1 (`lib/flow-close.sh:170-176`) | a mesma | igual | test_merge_the_closing_check_names_what_is_pending (test-git-flow.sh) | none |
| I-1198 | Fechamento de uma promoção a qa | `close_repo` (`aiwp-flow.sh:405-416`): qa com `--tag <tag>=<sha>` e, só se qa passar (`&&`), developer sem tag; com qa falho, as pendências de developer não são vistas nem impressas; reimprime só as linhas `pending:` prefixadas com o path; log `close passed\|failed` | `flow_closing` (`flow.sh:926-936`): developer e qa sempre, cada um com todas as tags como `--tag`; imprime as linhas `pending:` sem prefixo e `closing check: passed` ou `closing check: failed` sem contagem | difere: P confere a tag só em qa, para no primeiro destino que falha e prefixa o path; M confere os dois destinos com as tags | test_promote_qa_two_projects_and_an_unchanged_sdk (test-git-flow.sh) | test_promote_qa (test-caw-work.sh) |
| I-1199 | Fechamento falho | die 1 `the promotion stands, but the closing check found what is pending (above) in <paths>: settle it, and /promote qa again goes on from where it stopped` (`aiwp-flow.sh:531`); a ordem não é gasta | retorna 1 sem mensagem extra (`flow.sh:1063`, 1069); a ordem é gasta mesmo assim (1064) | difere: P explica e mantém a ordem, M só sai 1 e gasta a ordem | none | none |
| I-1200 | Pares do way down | `flow_down_pairs` (`lib/flow-close.sh:23-28`): lê `git-flow.json` (ao lado da lib), tipos com `way_down_of`; também em `cmd_bugfix_regularize` (`lib/flow-down.sh:425-426`) | a mesma (via way_down_pending, `flow.sh:1370`; e `cmd_regularize`, `1628-1632`) | igual | test_merge_the_closing_check_names_what_is_pending (test-git-flow.sh) | test_regularize_a_way_down_taken_by_another_route (test-caw-work.sh) |
| I-1201 | Commit de uma branch permanente | `flow_permanent_sha` (`lib/flow-close.sh:50-60`): ls-remote; branch ausente: nada; fetch `+refs/heads/<b>:refs/remotes/origin/<b>`; sem remote: a branch local; remote ilegível: retorna 1 | a mesma (`flow.sh:905`, 1056) | igual | test_merge_the_closing_check_names_what_is_pending (test-git-flow.sh) | test_promote_main_protected_goes_through_a_pull_request (test-caw-work.sh) |
| I-1202 | Mesma árvore e squash | `flow_same_tree` (`lib/flow-close.sh:65-67`), usada só por `flow_pr_state` (`lib/flow-pr.sh:59`); o squash da descida não é mais lido pelo conteúdo (I-1480) | a mesma, só indiretamente (flow_pr_state) | igual | test_production_protected_main_goes_through_a_pull_request (test-git-flow.sh) | test_promote_main_protected_goes_through_a_pull_request (test-caw-work.sh) |
| I-1203 | Way down pendente | `way_down_pending` (`lib/flow-close.sh:75-85`): uma linha `<upper> <lower>` por par em que a de cima não está na de baixo e a tag de descida da última versão de cima não existe (`flow_descent_done`, I-1480; `lib/flow-close.sh:82`); remote ilegível: retorna 1 | a mesma (`flow.sh:1370`, E2) | igual | test_merge_the_closing_check_names_what_is_pending (test-git-flow.sh); test_bugfix_squash_by_hand_stays_pending_until_regularized (test-git-flow.sh) | test_bugfix_main_protected_qa_squash_leaves_the_descent_tag (test-caw-work.sh) |
| I-1480 | Descida feita pela regra da tabela: a de cima na de baixo, ou a tag de descida da última versão de cima no repositório; nunca pelo conteúdo | `flow_descent_done` (`lib/flow-close.sh:41-46`): `git-flow.py way-down --repo --remote <upper> <lower>`, lendo as refs de remote-tracking e as tags locais; usada por `way_down_pending` (82) | a mesma, via `way_down_pending` (`flow.sh:1370`) | igual | test_bugfix_squash_by_hand_stays_pending_until_regularized (test-git-flow.sh); test_bugfix_way_down_accepts_a_squash_merge (test-git-flow.sh) | test_bugfix_main_protected_qa_squash_leaves_the_descent_tag (test-caw-work.sh) |
| I-1481 | A branch permanente mais baixa da descida (a que recebe a tag de descida de um fix, nunca uma tag de versão) | `flow_lowest_permanent` (`lib/flow-close.sh:32-34`), usada só pelo merge do gate de um passo de descida (`aiwp-gate.sh:927`) | — | só P | test_bugfix_qa_makes_a_new_candidate_and_goes_down (test-git-flow.sh) | none |

### 1.46 Merge (lib/flow-merge.sh)

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-1204 | Motor do flow | `flow_cli` (`lib/flow-merge.sh:11-13`): `python3 -I <pasta da lib>/../git-flow.py` | só indiretamente (flow_require_own_commits, `flow.sh:1320`, 1778); M tem o próprio `flow` (`caw-work.sh:571-573`), mesma chamada pelo root | igual | test_merge_refuses_a_branch_carrying_another_permanent_branchs_commit (test-git-flow.sh) | none |
| I-1205 | Erro no formato dos scripts | `flow_fail` (`lib/flow-merge.sh:16-18`): `error: <msg>` no stderr | a mesma, indiretamente | igual | test_merge_refuses_a_branch_carrying_another_permanent_branchs_commit (test-git-flow.sh) | none |
| I-1206 | Tem remote origin | `flow_has_remote` (`lib/flow-merge.sh:21-23`); usado em `aiwp-flow.sh:262`, 306 | não chama (exige origin em `flow.sh:72`) | só P | none | none |
| I-1207 | Caminho mostrado do repo | `flow_shown` (`lib/flow-merge.sh:26-28`): `${1#$root/}`, por exemplo `projects/<repo>` | a mesma, dentro de push_refs e flow_local_destination; com o repo = `$root`, o prefixo `$root/` não casa e sai o caminho absoluto da raiz | difere: em M as mensagens mostram o caminho absoluto | test_promote_qa_no_atomic_push_one_ref_at_a_time (test-git-flow.sh) | none |
| I-1208 | Destino de uma branch de clone | `flow_destination` (`lib/flow-merge.sh:35-43`): `git-flow.py base`; diferente do base gravado: recusa `refused: <branch> enters <dest> ..., but this clone was opened from <base> by an older flow: close it ... and open it again ...; nothing changed`; usado por aiwp-gate.sh | não usa | só P | test_merge_a_fix_of_qa_or_main_never_enters_through_the_gate (test-git-flow.sh) | none |
| I-1209 | Branch em que o checkout fica | `flow_checkout_home` (`lib/flow-merge.sh:47-55`): o destino quando é developer ou não há developer; senão developer | não usa | só P | test_merge_a_fix_of_qa_or_main_never_enters_through_the_gate (test-git-flow.sh) | none |
| I-1210 | Espelhar as permanentes no clone | `flow_mirror_permanents` (`lib/flow-merge.sh:61-89`): ls-remote `--heads`, só tipo permanent, fetch para `refs/remotes/origin/<p>` do clone, apaga as que a origem não tem; falhas `could not read the branches of the remote of <path>`, `could not fetch <p> of <path> from the remote`, `could not give <p> of <path> to the clone` | a mesma, indiretamente (flow_require_own_commits, E2/F) | igual | test_merge_refuses_a_branch_carrying_another_permanent_branchs_commit (test-git-flow.sh) | none |
| I-1211 | Trava de merge (só commits próprios) | `flow_require_own_commits` (`lib/flow-merge.sh:94-99`): `git-flow.py check-merge`; recusa `refused: <why>; nothing changed` | a mesma (`flow.sh:1320`, 1778, E2/F) | igual | test_merge_refuses_a_branch_carrying_another_permanent_branchs_commit (test-git-flow.sh) | none |
| I-1212 | Estado do merge no remote | `flow_merge_state` (`lib/flow-merge.sh:106-123`): `pending`, `merged`, `past`, `moved`; remote ilegível: 1 | não usa | só P | test_merge_phase_two_stops_on_a_destination_that_moved_past_the_merge (test-git-flow.sh) | none |
| I-1213 | Destino local segue o remote | `flow_local_destination` (`lib/flow-merge.sh:129-146`): já no sha: nada; local com commits que o remote não tem: `attention: <dest> of the remote is at <sha>, but the local <dest> of <path> has commits the remote lacks: tell the human`; checado: `merge --ff-only`, falha `attention: ... could not fast-forward to it: <err>; once that is solved, the same phase 2 again goes on from here (or git -C <path> merge --ff-only origin/<dest>)`; não checado: `update-ref` com o valor antigo, ou sem valor antigo quando a branch local não existe, o que a cria (142); falha `attention: ... could not move: <err>; ... (or git -C <path> fetch origin <dest>:<dest>)`; retorna 1, nunca fatal; P: `aiwp-flow.sh:315-316` | a mesma (`flow.sh:866`, 901, 905); os textos falam de "phase 2" também numa promoção; a primeira `promote qa` cria a branch local `qa` na raiz quando ela não existe | igual | test_promote_qa_resumes_after_each_step (test-git-flow.sh); test_merge_phase_two_resumes_after_the_merge_happened (test-git-flow.sh) | none |
| I-1214 | Mover o destino por fast-forward | `flow_move_destination` (`lib/flow-merge.sh:152-164`): push simples (não atômico) e depois o local; recusas `<dest> cannot fast-forward to <sha>: run the gate again; nothing changed`, `the remote refused the push of <dest> (a protected branch?); nothing changed: tell the human`; usado por aiwp-gate.sh | não usa | só P | test_merge_an_ordinary_branch_moves_only_developer (test-git-flow.sh) | none |
| I-1215 | Apagar a branch de trabalho | `flow_delete_work_branch` (`lib/flow-merge.sh:170-195`): só quando o destino do remote tem o sha; `attention: <dest> of the remote does not show <sha>: <branch> stays on the remote`, `already gone from the remote: <branch>`, `deleted from the remote: <branch>` (log `deleted`), `attention: <branch> is still on the remote`; sem remote: `branch -D` se estiver no destino | não usa | só P | test_merge_the_work_branch_leaves_only_once_the_destination_holds_it (test-git-flow.sh) | none |

### 1.47 Pull request de qa/main protegidos (lib/flow-pr.sh)

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-1216 | qa protegido em promote qa | sem rota de PR: die 1 `the remote of <path> refused the push of <refs> (a protected qa?): nothing moved and nothing is tagged; tell the human (the promotion goes on from here once the remote takes it: /promote qa again)` (`aiwp-flow.sh:311`) | sem rota de PR (flow_publish): die 1 `the remote refused the push of <refs> (a protected branch, or one that moved): nothing moved and nothing is tagged; tell the owner` (`flow.sh:863`) | difere: texto | test_promote_qa_a_refused_qa_tags_nothing (test-git-flow.sh) | none |
| I-1217 | Nome da branch do PR | `flow_pr_branch` (`lib/flow-pr.sh:15-17`): `<kind>/<nome com / → ->` | a mesma (`flow.sh:1034`: `promote-main/<1ª tag>`; 1317, 1464, 1710) | igual | test_production_protected_main_goes_through_a_pull_request (test-git-flow.sh) | test_promote_main_protected_goes_through_a_pull_request (test-caw-work.sh) |
| I-1218 | sha registrado do PR | `flow_pr_sha` (`lib/flow-pr.sh:22-27`): lê do FLOW_LOG a linha `pr done branch=<b> sha=<s>` | a mesma (`flow.sh:915`) | igual | test_production_protected_main_goes_through_a_pull_request (test-git-flow.sh) | test_promote_main_protected_goes_through_a_pull_request (test-caw-work.sh) |
| I-1219 | Abrir o PR | `flow_pr_open` (`lib/flow-pr.sh:33-50`): push `<sha>:refs/heads/<branch>` se ainda não estiver; recusa: stderr `the remote refused <branch> too: <err>`, retorna 1; `${AIWP_GH:-gh} pr create --base --head --title --body` (timeout 120); falha: log `pr failed`, stderr `<branch> is pushed, but its pull request into <dest> could not be opened`, retorna 2; sucesso: log `pr done`, imprime a URL | a mesma, por flow_push_or_pr (`flow.sh:887`) | igual | test_production_protected_main_goes_through_a_pull_request (test-git-flow.sh) | test_promote_main_protected_goes_through_a_pull_request (test-caw-work.sh) |
| I-1220 | Estado do PR | `flow_pr_state` (`lib/flow-pr.sh:56-66`): `merged <tip>` (no sha ou na mesma árvore), `waiting`, `moved`; remote ilegível: 1 | a mesma (`flow.sh:916`) | igual | test_production_protected_main_goes_through_a_pull_request (test-git-flow.sh) | test_promote_main_protected_goes_through_a_pull_request (test-caw-work.sh) |
| I-1221 | Saída da branch do PR depois do merge | `flow_pr_leave` (`lib/flow-pr.sh:74-107`): nada registrado para a branch: nada; não mesclado: `attention: <dest> of the remote does not hold the pull request of <branch> yet: it stays on the remote`; ls-remote falha: `attention: the remote cannot be read: whether <branch> is still there is unknown`; `already gone from the remote: <branch>`; movida: `attention: <branch> of the remote is at <sha12>, not <sha12> its pull request carried: kept on the remote; tell the human`; grava `recorded` (falha: `attention: the sha of <branch> could not be recorded under .work/merges/: it stays on the remote`); `deleted from the remote: <branch> (its pull request merged; <sha12> recorded in its log)`, log `deleted`; delete recusado: `attention: <branch> is still on the remote` | a mesma (`flow.sh:1057`) | igual | test_production_protected_main_goes_through_a_pull_request (test-git-flow.sh) | test_promote_main_protected_goes_through_a_pull_request (test-caw-work.sh) |
| I-1222 | Push ou PR, com códigos 0 a 6 | `flow_push_or_pr` (`lib/flow-pr.sh:122-154`): destino e tag num push atômico (sem ele, uma ref por vez, I-1479); 0 feito (as linhas do push uma por vez no stderr, 136-139), ou nada a enviar (sem specs); 1 destino e branch recusados, ou remote ilegível antes de qualquer push (stderr `the remote cannot be read: <dest> is unknown there`, 126); 2 branch sem PR; 3 PR aberto (FLOW_PR_URL; também quando o push uma ref por vez não mexeu nada e o destino não está no sha); 4 tags recusadas depois do merge; 5 PR aberto antes espera (stderr `the pull request of <sha12> (<branch> -> <dest>) is open: <estado ou unknown>`); 6 sem push atômico e o push uma ref por vez parado no meio (o que já está no remoto no stderr) | a mesma (`flow.sh:887`); no código 1 por remote ilegível, M diz `the remote refused <dest> and the branch of its pull request (above)` (`flow.sh:896`), o que não é o caso | igual | test_production_protected_main_goes_through_a_pull_request (test-git-flow.sh) | test_publish_is_atomic_or_nothing (test-caw-work.sh) |
| I-1223 | Saída de todas as branches de PR mescladas | `flow_pr_leave_all` (`lib/flow-pr.sh:159-172`), definida na lib mas nunca chamada por P | chamada no down (`flow.sh:1682`) | só M | none | test_bugfix_main_protected_goes_through_pull_requests (test-caw-work.sh) |
| I-1224 | Publicar em qa ou main com PR e várias tags | — em promote qa; o equivalente de main está em lib/flow-production.sh (fatia E2) | `flow_publish_or_pr` (`flow.sh:875-908`): a 1ª tag como argumento de tag, as outras como specs; corpo `<title> (<sha12>), judged by the checks of the maintenance, opened because the remote refused the direct push of <dest>. Nothing is tagged before its merge, on this tree.`; depois o destino local, as outras heads que o remote já tem e flow_local_tags | só M | none | test_promote_main_protected_goes_through_a_pull_request (test-caw-work.sh) |
| I-1225 | Mensagens dos códigos de flow_push_or_pr em M | — | `flow.sh:889-900`: 3 `pull request: <url>` + die 1 `the remote refused the push of <dest> (a protected <dest>): pull request <url> opened from <branch>; nothing is tagged. Once the owner merges it, the same command goes on from there`; 5 `... waits for its merge (above) ...`; 1 `the remote refused <dest> and the branch of its pull request (above): ...`; 2 `... its pull request could not be opened: open it on the git server (<branch> -> <dest>); nothing is tagged`; 6 `the remote takes no atomic push, and the push one ref at a time stopped halfway (above: what is on the remote already); tell the owner: the same command again pushes the rest`; outro `the remote refused the tags of <dest> at <sha12> (above): none is pushed; tell the owner, then run this again` | só M | none | test_promote_main_protected_goes_through_a_pull_request (test-caw-work.sh); test_publish_is_atomic_or_nothing (test-caw-work.sh) |
| I-1226 | Ponta mesclada do PR | — em promote qa (E2 em P) | `flow_pr_merged_tip` (`flow.sh:913-922`): nenhum PR para o sha: nada; `waiting`: die 1 `the pull request of <sha12> (<branch> -> <dest>) waits for its merge: once the owner merges it, the same command goes on; nothing moved`; outro: die 1 `<dest> of the remote moved since the pull request of <sha12> (<branch>) and does not hold its tree: tell the owner; nothing moved`; ilegível: die 1 `the remote cannot be read: <dest> is unknown there; nothing moved` | só M | none | test_promote_main_protected_goes_through_a_pull_request (test-caw-work.sh) |

### 1.48 Publicação e varredura do fluxo

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-1227 | Repositório que faz o push | cada repo de origem `projects/<repo>` (`publish_repo`, `aiwp-flow.sh:293-327`) | a raiz, depois de trazer o commit do clone (flow_take_to_root); o clone não faz push | difere: P empurra do repo de origem, M da raiz | test_promote_qa_two_projects_and_an_unchanged_sdk (test-git-flow.sh) | test_promote_qa (test-caw-work.sh) |
| I-1228 | Tag checada antes do push | `aiwp-flow.sh:295-300` (tag_check, objeto) | `flow_publish` → `flow_tags_set` (`flow.sh:854-858`) | igual | test_promote_qa_refuses_a_tag_made_after_the_plan (test-git-flow.sh) | test_promote_qa (test-caw-work.sh) |
| I-1229 | Refs do push | por ação: `promote` developer e qa; `push` só qa; `tag` e `done` nenhuma branch; mais a tag se o remote não a tem (`aiwp-flow.sh:301-305`) | sempre developer e qa no sha (`flow.sh:1024`), mais as tags que faltam | difere: P escolhe pelo estado, M fixo | test_promote_qa_resumes_after_each_step (test-git-flow.sh) | test_promote_qa (test-caw-work.sh) |
| I-1230 | Sem remote | só as refs locais (`aiwp-flow.sh:306`) | — (exige origin) | só P | none | none |
| I-1231 | Push sem suporte atômico | o push vai uma ref por vez (I-1479); parado no meio: die 1 `the remote of <path> takes no atomic push, and the push one ref at a time stopped halfway (above: what is on the remote already); tell the human: /promote qa again pushes the rest` (`aiwp-flow.sh:310`) | die 1 `the remote takes no atomic push, and the push one ref at a time stopped halfway (above: what is on the remote already); tell the owner: the same command again pushes the rest` (`flow.sh:862`) | difere: texto | test_promote_qa_no_atomic_push_one_ref_at_a_time (test-git-flow.sh) | test_publish_is_atomic_or_nothing (test-caw-work.sh) |
| I-1232 | Registro do push no log | `flow_log pushed done tag=<tag> sha=<sha>` e `flow_log tagged ...` (`aiwp-flow.sh:314`, 320) | — | só P | test_promote_qa_two_projects_and_an_unchanged_sdk (test-git-flow.sh) | none |
| I-1233 | Refs locais seguem o remote | `flow_local_destination` de developer e de qa (`aiwp-flow.sh:315-316`) | `flow_local_destination` de cada spec `refs/heads/` (`flow.sh:865-867`) | igual | test_promote_qa_two_projects_and_an_unchanged_sdk (test-git-flow.sh) | none |
| I-1234 | Linha por repo publicado | `already promoted: <path>: developer and qa at <sha12>, tagged <tag>; nothing pushed` (nenhuma spec) ou `promoted: <path>: developer and qa at <sha12>, tagged <tag>` (`aiwp-flow.sh:321-325`) | — (só a linha final `promotion done:`) | só P | test_promote_qa_resumes_after_each_step (test-git-flow.sh) | none |
| I-1235 | Varredura de termos da empresa | — | `flow_scan` (`flow.sh:791-800`): `scan_leaving <clone> origin <sha> <accept>` (`caw-work.sh:2766`); 0 segue; 3: die 1 `NOT moved, waiting for the owner (a warning, not an error): keep the term with bash tests/caw-work.sh <cmd> --accept-terms, or rewrite the commit in the clone and run this again`; outro: die 1 `NOT moved: the terms scan refused (above)` | só M | none | test_promote_stops_on_a_term (test-caw-work.sh) |
| I-1236 | Relato da varredura sem o termo | — | `flow_scan_say` (`flow.sh:757-783`): descarta o WARNING próprio do push; repassa `caw-work:`, `SKIP` e linhas vazias; reconhece `<sha12>:message:<n>`, `<sha12>:<path>:<n>`, `path:<n>:<sha12>`, `identity:<n>:<sha>`; imprime `WARNING: company term at <onde> — this repository is public: once published, anyone can read it — keep it: bash tests/caw-work.sh <cmd> --accept-terms (...), or rewrite the commit in the clone without it, then run ... again` ou, aceito, `company term at <onde>: kept by the owner (--accept-terms)` | só M | none | test_promote_stops_on_a_term (test-caw-work.sh) |
| I-1237 | Lista de termos ausente | — | `SKIP terms scan: no terms list` ou `SKIP terms scan: the terms list holds no term` passam adiante e a publicação segue (`caw-work.sh:2773-2780`) | só M | none | none |
| I-1238 | Trazer o commit à raiz | — | `flow_take_to_root` (`flow.sh:747-751`): `timeout 120 git -C <root> fetch -q --no-tags <clone> HEAD`; falha: die 1 `could not bring <sha12> to the root; nothing moved`; sem o objeto: die 1 `the root does not hold <sha12>; nothing moved` | só M | none | test_promote_qa (test-caw-work.sh) |
| I-1239 | Push e refs locais da publicação de M | — | `flow_publish` (`flow.sh:850-869`): tags checadas, `push_refs <root> <specs> <tags>` (sem push atômico, uma ref por vez, I-1479), recusa com die 1 (I-1216; parado no meio, I-1231), depois as heads locais e flow_local_tags | só M | none | test_promote_qa (test-caw-work.sh); test_publish_is_atomic_or_nothing (test-caw-work.sh) |
| I-1437 | `timeout(1)` dentro das bibliotecas compartilhadas | as libs chamam `timeout` direto: `tag_check` (`lib/flow-tag.sh:28`), `push_refs` (`lib/flow-commit.sh:77`), `remote_ref_sha` (93) e o push uma ref por vez (131), `flow_permanent_sha` (`lib/flow-close.sh:53`, 55), `flow_pr_open` (`lib/flow-pr.sh:35`, 37, 42); sem `timeout(1)` todas falham | os mesmos passos (checagem de tag, push atômico ou uma ref por vez, fechamento) rodam pelas libs de P e falham do mesmo jeito; só os passos próprios de M usam `with_timeout`, que funciona sem `timeout` (`caw-work.sh:597-601`: `flow_clone`, `fetch_origin`, `flow_take_to_root`) | igual | none | none |

### 1.49 Planos de prova

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-1240 | O que prova a promoção a qa | o build de cada repo com versão, no commit exato (`--test`), ou `--untested` | as validações do que se promove, nunca uma suíte: `bash tests/check.sh --validations --base origin/qa --i18n-pending`, rodada pela sessão por `run` | difere: P roda o build dentro do comando, M exige um registro feito antes | test_promote_qa_two_projects_and_an_unchanged_sdk (test-git-flow.sh) | test_proof_plan_is_the_validations (test-caw-work.sh) |
| I-1241 | Build obrigatório por repo | `aiwp-flow.sh:466-474`: cada repo com ação promote/push/tag precisa de `--test` ou `--untested` (salvo já testado num repo não-promote); falta: die 2 `the build of each repo to promote: --test <repo>=<its build command> (or --untested <repo> when it has none) for: <paths>; nothing changed` | — | só P | test_promote_qa_refuses_a_tag_on_another_commit (test-git-flow.sh); test_promote_qa_untested_is_never_passed_on_a_rerun (test-git-flow.sh) | none |
| I-1242 | Comando de um repo | `test_of` (`aiwp-flow.sh:393-401`): a 1ª spec `--test` cuja chave casa | — | só P | test_promote_qa_two_projects_and_an_unchanged_sdk (test-git-flow.sh) | none |
| I-1243 | Rodar o build | `run_tests` (`aiwp-flow.sh:268-274`): `tests: <path> at <sha12>: <cmd>`, worktree_run, `tests passed: <path> at <sha12>`; falha: die 1 `the build of <path> failed on <sha12> (exit <rc>); nothing moved on qa and nothing is tagged: <AGAIN>`; log `tested` (497) | — | só P | test_promote_qa_refuses_a_tag_on_another_commit (test-git-flow.sh) | none |
| I-1244 | Rota de uma falha de build | AGAIN (`aiwp-flow.sh:205`): `fix it by the normal flow, a fix/<slug> clone opened from developer (bash scripts/aiwp-cmds.sh open <work> <repo> --branch fix/<slug>) and /merge, then /promote qa again (it goes on from where it stopped)`; na produção AGAIN_MAIN (`prod:21`) | `proof_run`, depois da falha de um comando da prova (`flow.sh:315-319`): `caw.flow` promote-qa `proof: a finding of the promotion: nothing moves on qa and nothing is tagged; fix it by a fix/<slug> clone from developer and /caw-merge, then /caw-promote qa again`; promote-main `proof: a finding of the production: nothing moves on main and nothing is tagged; fix it by /caw-bugfix qa (a new candidate of qa), then /caw-promote main again, on that candidate` | difere: P na falha do build dentro da promoção, M na falha de um comando da prova rodado por `run`; textos | test_promote_qa_refuses_a_tag_on_another_commit (test-git-flow.sh) | none |
| I-1245 | Repo sem build | `tests: <path>: none (--untested: the repo has no build nor unit tests)`, log `untested` (`aiwp-flow.sh:498-501`); nunca conta como testado numa retomada | — | só P | test_promote_qa_untested_is_never_passed_on_a_rerun (test-git-flow.sh) | none |
| I-1246 | Teste já feito numa execução anterior | `tests: <path> at <sha12>: passed before this run (its log)`, pulado (`aiwp-flow.sh:491-493`) | — | só P | test_promote_qa_resumes_after_each_step (test-git-flow.sh) | none |
| I-1247 | Plano: o produto mudou? | — | `proof_plan` (`flow.sh:166-173`): `proof: the product changed since qa (<n> commit(s) in workspace/, install.sh)` ou `proof: the product unchanged since qa` | só M | none | test_promote_qa (test-caw-work.sh); test_promote_the_maintenance_alone (test-caw-work.sh) |
| I-1248 | Plano: a manutenção mudou? | — | `flow.sh:174-181`: `proof: the maintenance changed since qa (<n> commit(s) outside workspace/, install.sh and its records and documents)` ou `proof: the maintenance unchanged since qa (only its records and documents: CHANGELOG.md, maintainers/, i18n/, docs/, README.md)` | só M | none | test_promote_qa (test-caw-work.sh); test_promote_the_maintenance_alone (test-caw-work.sh) |
| I-1249 | Comando do plano gravado no clone | — | `flow.sh:182-187`: qa `bash tests/check.sh --validations --base origin/qa --i18n-pending`; main `... --validations --base <mbase, senão pbase, senão origin/main>`; `git config caw.proof <cmd>` | só M | none | test_proof_plan_is_the_validations (test-caw-work.sh) |
| I-1250 | Linhas do plano impressas | — | `proof: no suite and no test installation: ...`, `proof: run in the clone: <cmd>`, `proof: each through bash tests/caw-work.sh run <work> -- <command>, on the version commit with nothing uncommitted: ...` (`flow.sh:188-190`) | só M | none | test_proof_plan_is_the_validations (test-caw-work.sh) |
| I-1251 | Clone sem plano gravado | — | die 1 `the promotion clone records no plan of its proof (caw.proof: opened before the plan was recorded): close it (close <work> --discard) and open it again; nothing moved` (`flow.sh:1011-1012`) | só M | none | none |
| I-1252 | Prova exigida na publicação | — | `proof_require` (`flow.sh:269-276`, chamada em 1013): cada comando sem passe do sha, como `bash tests/caw-work.sh run <work> -- <cmd>` no stderr, e die 1 `no recorded passing proof of <sha12> for the command(s) of its plan above: run each, then this again; nothing moved` | só M | none | test_promote_qa (test-caw-work.sh); test_promote_main_and_the_cycle_close (test-caw-work.sh) |
| I-1253 | Ledger da prova | — | `proof_ledger` (`flow.sh:281-287`): carrega `workspace/scripts/check-ledger.sh` (falta: die 1 `workspace/scripts/check-ledger.sh not found`), LEDGER_ROOT=<clone> (o ledger git-ignored do clone, `.history/check-ledger`); `proof_key` (288-290): `ledger_hash` de `caw-proof\n<sha>\n<cmd>\n` | só M | none | test_promote_qa (test-caw-work.sh) |
| I-1254 | Comando faz parte do plano | — | `proof_due` (`flow.sh:295-303`): igual a um dos comandos de `caw.proof` separados por `;`; chamado por `run` (`caw-work.sh:2087`) | só M | none | test_promote_main_and_the_cycle_close (test-caw-work.sh) |
| I-1255 | Rodar e registrar a prova | — | `proof_run` (`flow.sh:307-328`), por `run`, fora do registro de execução (`caw-work.sh:2087-2089`): falha `proof: <cmd>: failed (exit <rc>) on <sha12>; nothing recorded`; passe limpo `proof: <cmd>: passed on <sha12>, recorded for its publication` (ledger_record); passe com sujeira ou HEAD movido `proof: <cmd>: passed, but not on <sha12> alone (files not committed, or HEAD moved): nothing recorded; commit, then run it again`; devolve o código do comando | só M | none | test_promote_main_and_the_cycle_close (test-caw-work.sh) |
| I-1256 | Comandos sem passe | — | `proof_missing` (`flow.sh:332-339`): cada comando do plano sem `ledger_hit` do sha | só M | none | test_promote_qa (test-caw-work.sh) |
| I-1257 | Plano de prova de um fix | — | `fix_plan` (`flow.sh:199-205`): qa `bash tests/check.sh --merge --base origin/qa --i18n-pending`; main `bash tests/check.sh --merge --base origin/main` | só M | none | none |
| I-1482 | Os testes de um fix e de um passo da descida | nomeados no `--test` do gate: `"<the build and the tests bash scripts/execute-before-commit.sh <rel> <branch> origin/<lower> names>"` (`lib/flow-down.sh:184`, `191`, `258`); a publicação de um fix exige o gate de fase 1 com eles (I-862) | `fix_tests` (`flow.sh:211-213`): `"proof: its tests are those bash workspace/scripts/execute-before-commit.sh <clone> <branch> <base> names, each run by name through bash tests/caw-work.sh run <work> --level <n> -- <test>: a partial run is the proof"`; nível 3 com a base `origin/<qa\|main>` em `--version` (`1282`), nível 1 com `origin/<lower>` num passo limpo (`1836`) e num adaptado (`1882`); nunca gravados no plano (`caw.proof`): a sessão os roda pelo `run` | difere: P os roda pelo gate; M os nomeia e a sessão os roda pelo `run` | test_bugfix_way_down_conflict_is_adapted_in_the_destination (test-git-flow.sh) | test_bugfix_qa (test-caw-work.sh); test_bugfix_main_and_its_way_down (test-caw-work.sh); test_migration_fix_of_qa_mixed_way_down (test-caw-work.sh) |

### 1.50 Versões e grupos

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-1258 | Cálculo do próximo candidato | `flow-promote.py plan --tsv` devolve tag e label por repo (`aiwp-flow.sh:464`); o changelog por `flow-promote.py changelog` (280-286) | `next_candidate` (`flow.sh:352-359`): `flow-version.py next --prefix <série> --repo <clone> --changelog <arquivo ou ->`, a coluna `candidate`; falha: 1ª linha no stderr, retorna 1 | difere: helpers diferentes | test_promote_qa_twice_in_one_cycle (test-git-flow.sh) | test_promote_qa (test-caw-work.sh) |
| I-1259 | Duas séries de tags | uma tag por repo, no formato do repo | PRODUCT_SERIES=v e MAINTENANCE_SERIES=vm (`flow.sh:116-117`), cada uma com seu contador | só M | none | test_promote_qa (test-caw-work.sh) |
| I-1260 | Caminhos do produto e da manutenção | — | PRODUCT_PATHS=(workspace install.sh); MAINTENANCE_PATHS=tudo menos workspace, install.sh, CHANGELOG.md, maintainers, i18n, docs, README.md (`flow.sh:119-124`) | só M | none | test_proof_plan_is_the_validations (test-caw-work.sh) |
| I-1261 | Contar commits que tocam caminhos | — | `changed_count` (`flow.sh:137-141`): `git rev-list --count [^<from>] <to> -- <paths>` | só M | none | test_promote_qa (test-caw-work.sh) |
| I-1262 | Produto muda só quando workspace/ ou install.sh mudou | — | `flow.sh:624`: tag do produto só com `changed_count origin/qa..start PRODUCT_PATHS > 0`; senão só a da manutenção | só M | none | test_promote_the_maintenance_alone (test-caw-work.sh) |
| I-1263 | Grupos do Unreleased | — | `next_groups` (`flow.sh:364-375`): `flow-version.py next --json`, uma linha `<X.Y.Z> <title>` por grupo, nada na forma de categorias ou em recusa | só M | none | none |
| I-1264 | Texto de como foi lançado | — | `released_as` (`flow.sh:379-387`): `released as <n> versions, <menor> to <maior>` ou `released as [<label>]` | só M | none | test_promote_qa (test-caw-work.sh) |
| I-1265 | X.Y.Z de uma tag | — | `release_version` (`flow.sh:390-393`): tira a série e o `-rc.N` | só M | none | none |
| I-1266 | Versões já publicadas no ciclo | — | `candidate_versions` (`flow.sh:398-408`): `flow-version.py parse --json`, as seções `candidate` | só M | none | none |
| I-1267 | Migrations nomeadas para versões | — | `migration_problems` (`flow.sh:414-425`): arquivos `workspace/migrations/X.Y.Z.md` adicionados desde a última tag final do produto (sem ela: desde a árvore vazia), cada um sem versão entre os grupos e o ciclo | só M | none | none |
| I-1268 | Registro do produto no changelog raiz | — | `product_entry` (`flow.sh:343-348`): `Product <tag> published in qa: see [workspace/CHANGELOG.md](workspace/CHANGELOG.md).` ou `Product <tag> released: see ...` | só M | none | test_promote_qa (test-caw-work.sh) |
| I-1269 | Entradas próprias da manutenção | — | `own_entries` (`flow.sh:428-431`): CHANGELOG.md raiz sem as linhas de product_entry | só M | none | test_promote_the_maintenance_alone (test-caw-work.sh) |
| I-1270 | Candidato da manutenção | — | `maintenance_candidate` (`flow.sh:438-447`): next_candidate das entradas próprias; sem nenhuma e com tag do produto, `flow-version.py entry --category <cat> --text <product_entry>` e next_candidate de novo; sem tag do produto: falha com o motivo | só M | none | test_promote_qa (test-caw-work.sh) |
| I-1271 | Reescrever um arquivo pelo motor de versões | — | `flow_rewrite` (`flow.sh:99-111`): saída de `flow-version.py <args> <arquivo>` sobre o arquivo do clone; recusa: stderr, arquivo intacto, retorna 1 | só M | none | test_promote_qa (test-caw-work.sh) |
| I-1272 | Tabela Components de um repo raiz | `--components` em `flow-promote.py changelog` (`aiwp-flow.sh:282`) | — | só P | test_promote_qa_twice_in_one_cycle (test-git-flow.sh) | none |
| I-1273 | Pendências na raiz antes de abrir | pendência por projeto vem do plano (`change not committed`, commit fora do remote), conferida a cada execução, retomada incluída; die 1 de I-623 | `root_pending_refuse` (`flow.sh:145-154`, 614): só no `--open` de qa (nem em main, nem na publicação); die 1 `pending at the root: files not committed at the root; developer at the root holds commits origin/developer lacks; settle it first (commit it through /caw-merge, or put it away); nothing was created` (cada motivo só quando vale); na publicação, a raiz suja só aparece depois do push, como pendência do fechamento (I-1193) | difere: P confere por projeto via plano em toda execução; M confere a raiz pelo shell só ao abrir qa | test_promote_qa_stops_on_pending_work (test-git-flow.sh) | test_promote_the_maintenance_alone (test-caw-work.sh) |
| I-1274 | Status de origem dos requests | — | `promotion_source` (`flow.sh:459-461`): dev para qa, qa para main | só M | none | test_promote_moves_the_requests_in_the_version_commit (test-caw-work.sh) |
| I-1275 | Requests alcançados num commit | — | `promotion_reached` (`flow.sh:468-481`): lê `request:<n>  reached <t>` e `request:<n>  stays: <why>` de `index.py reached`; falha: stderr `index.py reached <t> failed: <out>`, retorna 1 | só M | none | test_promote_moves_the_requests_in_the_version_commit (test-caw-work.sh) |
| I-1276 | Mudanças permitidas em maintainers/ no commit de versão | — | `version_requests_problems` (`flow.sh:523-537`): `diff --name-status -M100% <start> <sha> -- maintainers`; aceita `M requests/index.json` e `R100 requests/dev/<n>.md → requests/qa/<n>.md`; senão `the version commit renames <from> to <to>: only requests/dev/<name>.md to requests/qa/<name>.md` ou `the version commit changes maintainers/ beyond the moves of its requests: <status> <from>[ -> <to>] (...)` | só M | none | test_promote_refuses_a_version_commit_beyond_its_moves (test-caw-work.sh) |
| I-1277 | Arquivo e entrada andam juntos | — | `flow.sh:538-541`: `the version commit renames request files with no change of requests/index.json: a move is the file and its entry` / `the version commit changes requests/index.json with no request moved` | só M | none | none |
| I-1278 | Exatamente os requests alcançados | — | `flow.sh:542-562`: sem índice em `<start>`, para; extrai maintainers/ de `<start>` por `git archive` numa pasta temporária (falhas: `no temporary folder for the check of the requests`, `maintainers/ of <sha12> could not be read`); `request:<n> reached qa (its sha is in <sha12>) and the version commit does not move it: bash tests/caw-work.sh promote qa --open moves it`; `request:<n> is moved to qa, but its recorded sha is not in <sha12> (index.py reached qa)` | só M | none | test_promote_refuses_a_version_commit_beyond_its_moves (test-caw-work.sh) |
| I-1279 | Commit de prova para index.py shape | — | `flow.sh:563-575`: índice temporário com a árvore de `<start>` e maintainers/ do sha, `commit-tree -p <start>` com mensagem `the requests of <sha12>` (objeto solto no clone), `index.py --root <clone>/maintainers shape <probe> request:<nomes> --to qa`; falha: a saída dele; sem probe: `the moves of the version commit could not be checked (the probe commit of maintainers/ was not made)` | só M | none | test_promote_refuses_a_version_commit_beyond_its_moves (test-caw-work.sh) |

### 1.51 Bibliotecas de correção (flow-bugfix.sh, flow-down.sh, flow-migration.sh)

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-1280 | `bugfix_usage` (`lib/flow-bugfix.sh:22`) | `aiwp-flow.sh:575` | — | só P | none | none |
| I-1281 | `fix_index` (`lib/flow-bugfix.sh:170`) | `fix_add`, `fix_order`, `fix_order_read` | — | só P | none | none |
| I-1282 | `fix_add` (`lib/flow-bugfix.sh:182`) | `fix_read` | — | só P | none | none |
| I-1283 | `fix_read` (`lib/flow-bugfix.sh:200`) | `cmd_bugfix_plan:426`, `cmd_bugfix_publish:515`, `cmd_bugfix_down` (`lib/flow-down.sh:374`), `cmd_bugfix_analyze` (`lib/flow-down.sh:391`) | — | só P | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh) | none |
| I-1284 | `fix_order` (`lib/flow-bugfix.sh:239`) | `cmd_bugfix_publish:537` | — | só P | none | none |
| I-1285 | `log_value` (`lib/flow-bugfix.sh:259`) | `fix_state`, `cmd_bugfix_plan`, `cmd_bugfix_publish`, `down_repo`, `down_close_repo` | — | só P | test_bugfix_resumes_after_each_step (test-git-flow.sh) | none |
| I-1286 | `fix_state` (`lib/flow-bugfix.sh:279`) | `cmd_bugfix_publish:529` | — | só P | test_bugfix_resumes_after_each_step (test-git-flow.sh) | none |
| I-1287 | `fix_version_commit` (`lib/flow-bugfix.sh:331`) | `cmd_bugfix_publish:546` | — (M: `bugfix_version`, `flow.sh:1225`) | só P | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh) | none |
| I-1288 | `fix_publish_repo` (`lib/flow-bugfix.sh:371`) | `cmd_bugfix_publish:569` | — (M: `bugfix_publish`, `flow.sh:1287`) | só P | test_bugfix_no_atomic_push_one_ref_at_a_time (test-git-flow.sh) | none |
| I-1289 | `fix_leave_branch` (`lib/flow-bugfix.sh:410`) | `cmd_bugfix_publish:570` | — | só P | test_bugfix_protected_main_and_qa_go_through_pull_requests (test-git-flow.sh) | none |
| I-1483 | `fix_tag_object` (`lib/flow-bugfix.sh:355`): o objeto da tag gravado pelo commit de versão, ou um novo com a mensagem gravada | `fix_publish_repo:377` | — (M: `flow_tag_message`, `flow.sh:1216`) | só P | test_bugfix_resumes_after_each_step (test-git-flow.sh); test_bugfix_qa_fix_numbers_each_repo_from_its_qa (test-git-flow.sh) | none |
| I-1290 | `cmd_bugfix_plan` (`lib/flow-bugfix.sh:423`) | `aiwp-flow.sh:569` | — | só P | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh) | none |
| I-1291 | `cmd_bugfix_migration` (`lib/flow-bugfix.sh:457`) | `aiwp-flow.sh:574` | — (M: `cmd_migration`) | só P | test_open_fix_main_records_its_migration (test-aiwp-cmds.sh) | none |
| I-1292 | `fix_migration_lib` (`lib/flow-bugfix.sh:466`): carga única; ausente `"attention: migration: scripts/lib/flow-migration.sh not found: the way down goes on by the code"` | `cmd_bugfix_plan:428`, `cmd_bugfix_publish:520,589`, `down_repo` (`lib/flow-down.sh:238`), `fix_down` (`lib/flow-down.sh:358`) | — (M: `caw_migration_lib`) | só P | none | none |
| I-1293 | `fix_order_read` (`lib/flow-bugfix.sh:477`) | `cmd_bugfix_plan:427`, `cmd_bugfix_publish:519` | — | só P | none | none |
| I-1294 | `cmd_bugfix_publish` (`lib/flow-bugfix.sh:491`) | `aiwp-flow.sh:570` | — (M: `cmd_bugfix` + `bugfix_publish`) | só P | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh) | none |
| I-1295 | `down_chain` (`lib/flow-down.sh:21`) | `down_pending_step`, `down_close_repo`, `down_mark_held`, `down_close_works`, `fix_down` | — | só P | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh) | none |
| I-1296 | `down_branch` (`lib/flow-down.sh:26`) | `down_pending_step`, `down_plan`, `down_repo`, `down_close_repo`, `down_mark_held` | — (M monta o nome inline, `flow.sh:1403`, `1709`, `1796`) | só P | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh) | none |
| I-1297 | `down_next_sha` (`lib/flow-down.sh:33`) | `down_pending_step`, `down_close_repo`, `down_mark_held` | — | só P | test_bugfix_way_down_carries_the_fix_not_the_upper_tip (test-git-flow.sh) | none |
| I-1484 | `down_remote` (`lib/flow-down.sh:42`): `origin`, ou nada num repo sem remoto; `down_carries` (`lib/flow-down.sh:50`): a tag de versão que um passo carrega (I-1458) | `down_merge:139`, `cmd_bugfix_regularize:439`; `down_pending_step`, `down_repo:225`, `down_close_repo`, `down_mark_held` | — (M: `series_carried`, `flow.sh:1120`) | só P | test_bugfix_main_fix_gives_qa_a_new_candidate_and_developer_its_descent (test-git-flow.sh) | none |
| I-1298 | `down_held` (`lib/flow-down.sh:60`): `<src> <carregado> <lower> <low> [<carrega>]`, o commit de `<lower>` que tem o passo: o carregado, ou o da tag de descida de `<carrega>` (`git-flow.py descent`) | `down_pending_step`, `down_close_repo`, `down_mark_held` | — | só P | test_bugfix_way_down_accepts_a_squash_merge (test-git-flow.sh); test_bugfix_squash_by_hand_stays_pending_until_regularized (test-git-flow.sh) | none |
| I-1299 | `down_pending_step` (`lib/flow-down.sh:74`): lê a tag publicada (log do fix) para a tag que cada passo carrega (`down_carries`) | `down_plan`, `down_repo`, `cmd_bugfix_analyze` | — | só P | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh); test_bugfix_analyze_writes_the_way_down_package (test-git-flow.sh) | none |
| I-1300 | `down_plan` (`lib/flow-down.sh:90`): plano da descida no `bugfix plan` | `cmd_bugfix_plan:437` | — (M tem outra função de mesmo nome, `flow.sh:263-265`, o plano de prova de um passo adaptado de fix, só as validações; e `down_plan_areas`, `232-258`, o do fechamento do ciclo: colide numa união) | só P | test_adoption_main_ahead_of_developer_is_a_pending_way_down (test-git-flow.sh) | none |
| I-1301 | `down_clone` (`lib/flow-down.sh:102`) | `down_repo:227,232`, `down_mark_held:311` | — | só P | test_bugfix_resumes_after_each_step (test-git-flow.sh) | none |
| I-1302 | `down_outcomes` (`lib/flow-down.sh:116`) | `down_merge:156,201` | — (M: `caw_migration_outcomes`) | só P | test_bugfix_migration_merge_steps_record_merged (test-git-flow.sh) | none |
| I-1303 | `down_merge` (`lib/flow-down.sh:132`): `<clone> <carregado> <upper> <lower> <tag> <modo> <src> <carrega> <arquivo de versão>` | `down_repo:253` | — (M: `caw_migration_merge`, `down_versions` e merge inline de produção) | só P | test_bugfix_way_down_conflict_is_adapted_in_the_destination (test-git-flow.sh); test_bugfix_main_fix_gives_qa_a_new_candidate_and_developer_its_descent (test-git-flow.sh) | none |
| I-1304 | `down_repo` (`lib/flow-down.sh:206`) | `fix_down:349` | — (M: `down_step`) | só P | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh) | none |
| I-1305 | `down_close_repo` (`lib/flow-down.sh:264`) | `fix_down:355` | — | só P | test_bugfix_way_down_accepts_a_squash_merge (test-git-flow.sh); test_bugfix_closed_cycle_squash_keeps_the_descent_tag_below (test-git-flow.sh) | none |
| I-1485 | `down_mark_held` (`lib/flow-down.sh:300`), `down_close_works` (`lib/flow-down.sh:330`) | `down_close_works:332`; `fix_down:362` | — (M: `down_squashed` grava o held, `down_close_works` `flow.sh:1433`) | só P | test_bugfix_fix_done_lists_the_works_to_close_all_or_none (test-git-flow.sh); test_bugfix_way_down_accepts_a_squash_merge (test-git-flow.sh) | none |
| I-1306 | `fix_down` (`lib/flow-down.sh:345`) | `cmd_bugfix_publish:590`, `cmd_bugfix_down:380` | — (M: `cmd_down`) | só P | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh) | none |
| I-1307 | `cmd_bugfix_down` (`lib/flow-down.sh:369`) | `aiwp-flow.sh:571` | — (M: `cmd_down`) | só P | test_bugfix_main_publishes_a_unit_and_takes_it_down (test-git-flow.sh) | none |
| I-1486 | `cmd_bugfix_analyze` (`lib/flow-down.sh:386`), `cmd_bugfix_regularize` (`lib/flow-down.sh:422`) | `aiwp-flow.sh:572`, `573` | — (M: `down_package`, `flow.sh:1607`; `cmd_regularize`, `flow.sh:1623`) | só P | test_bugfix_analyze_writes_the_way_down_package (test-git-flow.sh); test_bugfix_squash_by_hand_stays_pending_until_regularized (test-git-flow.sh) | none |
| I-1308 | `migration_writer` / `migration_repo` (`lib/flow-migration.sh:49-50`) | `migration_bugfix`, `migration_read`, `migration_flow_write`, `migration_gaps`, `migration_guide` | os mesmos, via `MIGRATION_WRITER`/`MIGRATION_REPO` | igual | test_bugfix_migration_merge_steps_record_merged (test-git-flow.sh) | test_migration_open_and_command (test-caw-work.sh) |
| I-1309 | `migration_driver_configure` (`lib/flow-migration.sh:56`) | — | `write_hooks` (`caw-work.sh:660`) | só M | none | test_migration_an_adapted_step_merges_with_the_next_fix (test-caw-work.sh) |
| I-1310 | `migration_commit` (`lib/flow-migration.sh:74`) | committer padrão de `migration_write` | — (trocado por `caw_migration_commit`, `flow.sh:1917`) | só P | TestCommitLibrary.test_each_write_is_one_commit_of_its_files_alone (test_flow_migration.py) | none |
| I-1311 | `migration_write` (`lib/flow-migration.sh:127`) | `migration_create`, `migration_bugfix`, `migration_flow_write` | os mesmos | igual | TestCommitLibrary.test_each_write_is_one_commit_of_its_files_alone (test_flow_migration.py) | test_migration_open_and_command (test-caw-work.sh) |
| I-1312 | `migration_repos` (`lib/flow-migration.sh:165`) | `migration_create`, `migration_bugfix`, `migration_gaps` (varre `.work/clones/<work>/*/` por `aiwp.branch` e `aiwp.source`) | os mesmos; com `MIGRATION_CLONES` vazio (`migration <work> ...` com o clone do fix fechado ou fora de `fix-qa/`/`fix-main/`: `caw_migration_fix`, `flow.sh:1978-1981`, `1995`) cai na varredura de P, que não acha nada nos clones de M (só têm `caw.branch`): o escritor roda sem `--clone` e suggest/record não buscam o branch de baixo | difere: M nem sempre passa o clone, e a varredura de P não serve aos clones de M | test_open_fix_main_records_its_migration (test-aiwp-cmds.sh) | test_migration_open_and_command (test-caw-work.sh) |
| I-1313 | `migration_base` (`lib/flow-migration.sh:190`) | `migration_create` | `migration_create` (chave `caw.start`) | igual | test_open_fix_main_records_its_migration (test-aiwp-cmds.sh) | test_migration_open_and_command (test-caw-work.sh) |
| I-1314 | `migration_create` (`lib/flow-migration.sh:203`) | `open_migration` (`aiwp-cmds.sh:1659`), `migration_bugfix` (create) | `caw_migration_open` (`flow.sh:2006`), `migration_bugfix` | igual | test_open_fix_main_records_its_migration (test-aiwp-cmds.sh) | test_migration_open_and_command (test-caw-work.sh) |
| I-1315 | `migration_bugfix` (`lib/flow-migration.sh:228`) | `cmd_bugfix_migration` (`lib/flow-bugfix.sh:461`) | `cmd_migration` (`flow.sh:1996`) | igual | test_open_fix_main_records_its_migration (test-aiwp-cmds.sh) | test_migration_open_and_command (test-caw-work.sh) |
| I-1316 | `migration_tmp` (`lib/flow-migration.sh:292`): `mktemp ${TMPDIR:-/tmp}/aiwp-migration-<what>.XXXXXX` | `migration_read`, `migration_flow_write`, `migration_gaps` | os mesmos | igual | none | none |
| I-1317 | `migration_read` (`lib/flow-migration.sh:299`) | `down_repo:243`, `migration_status`, `migration_missing`, `migration_guide`, `migration_step_check` | `caw_migration_merge:2060`, `caw_migration_synced:2120` e as mesmas internas | igual | test_bugfix_migration_an_invalid_index_never_stops_the_flow (test-git-flow.sh) | test_migration_fix_of_qa_mixed_way_down (test-caw-work.sh) |
| I-1318 | `migration_ids` / `migration_files` (`lib/flow-migration.sh:341`, `354`) | internas (`migration_missing`, `migration_step_check`, `migration_merge_keep`, `migration_adapt_line`, `migration_step_outcomes`) | as mesmas | igual | test_bugfix_migration_mixed_keeps_the_lower_files (test-git-flow.sh) | test_migration_fix_of_qa_mixed_way_down (test-caw-work.sh) |
| I-1319 | `migration_mode` (`lib/flow-migration.sh:367`) | `down_repo:244` | `caw_migration_merge:2061` | igual | test_bugfix_migration_main_fix_goes_to_developer_by_the_code (test-git-flow.sh) | test_migration_fix_of_qa_mixed_way_down (test-caw-work.sh) |
| I-1320 | `migration_flow_write` (`lib/flow-migration.sh:393`) | `migration_outcomes`, `migration_status` | os mesmos | igual | test_bugfix_migration_fast_forward_step_recorded_by_the_gate (test-git-flow.sh) | test_migration_fix_of_main_fast_forward (test-caw-work.sh) |
| I-1321 | `migration_flow_push` (`lib/flow-migration.sh:413`) | `migration_outcomes`, `migration_status` (push de custom/) | os mesmos (sem efeito: CUSTOM=0) | difere: só P empurra | test_bugfix_migration_complete_record_prints_no_gap (test-git-flow.sh) | none |
| I-1322 | `migration_outcomes` (`lib/flow-migration.sh:436`) | `migration_step_check`, `migration_step_outcomes` | os mesmos | igual | test_bugfix_migration_merge_steps_record_merged (test-git-flow.sh) | test_migration_fix_of_main_fast_forward (test-caw-work.sh) |
| I-1323 | `migration_status` (`lib/flow-migration.sh:447`) | `cmd_bugfix_publish:589` (published), `fix_down:360` (done) | `bugfix_version:1274` (published, sem commit), `caw_migration_publish:2110` (done) | igual | test_bugfix_migration_complete_record_prints_no_gap (test-git-flow.sh) | test_migration_fix_of_qa_mixed_way_down (test-caw-work.sh) |
| I-1324 | `migration_missing` (`lib/flow-migration.sh:457`) | `fix_down:359` | `caw_migration_publish:2108` | igual | test_bugfix_migration_fix_done_names_a_missing_outcome (test-git-flow.sh) | test_migration_a_missing_outcome_is_named_at_the_step_and_fix_done (test-caw-work.sh) |
| I-1325 | `migration_gaps` (`lib/flow-migration.sh:470`) | `cmd_bugfix_plan:428`, `cmd_bugfix_publish:520` | `bugfix_version:1272`, `bugfix_publish:1307` | igual | test_bugfix_migration_gaps_never_block_the_publication (test-git-flow.sh) | test_migration_fix_of_qa_mixed_way_down (test-caw-work.sh) |
| I-1326 | `migration_guide` (`lib/flow-migration.sh:497`) | `down_repo:240` | `caw_migration_merge:2059` | igual | test_bugfix_migration_merge_steps_record_merged (test-git-flow.sh) | test_migration_fix_of_qa_mixed_way_down (test-caw-work.sh) |
| I-1327 | `migration_keep_lower` / `migration_merge_paths` / `migration_code_paths` (`lib/flow-migration.sh:520`, `537`, `545`) | internas (`migration_merge_keep`, `migration_step_check`) | as mesmas | igual | test_bugfix_migration_already_fixed_synchronizes (test-git-flow.sh) | test_migration_a_synchronized_step_names_a_file_it_changes (test-caw-work.sh) |
| I-1328 | `migration_step_check` (`lib/flow-migration.sh:557`) | `gate_migration_step` (`aiwp-gate.sh:1183`) | `caw_migration_publish:2104` | igual | test_bugfix_migration_fast_forward_step_recorded_by_the_gate (test-git-flow.sh) | test_migration_a_synchronized_step_names_a_file_it_changes (test-caw-work.sh) |
| I-1329 | `migration_merge_keep` (`lib/flow-migration.sh:606`) | `down_merge:177` | `caw_migration_merge:2062` | igual | test_bugfix_migration_mixed_keeps_the_lower_files (test-git-flow.sh) | test_migration_fix_of_qa_mixed_way_down (test-caw-work.sh) |
| I-1330 | `migration_conflict_line` (`lib/flow-migration.sh:633`) | `down_merge:185` | `caw_migration_merge:2069` | igual | test_bugfix_migration_main_fix_goes_to_developer_by_the_code (test-git-flow.sh) | none |
| I-1331 | `migration_adapt_line` (`lib/flow-migration.sh:641`) | `down_merge:190` (com a work do fix) | `caw_migration_merge:2073` | igual | test_bugfix_migration_adapt_leaves_the_merge_to_the_session (test-git-flow.sh) | test_migration_adapt_is_left_to_the_session (test-caw-work.sh) |
| I-1332 | `migration_step_outcomes` (`lib/flow-migration.sh:648`) | `down_outcomes` (`lib/flow-down.sh:118`) | `caw_migration_outcomes` (`flow.sh:2090`) | igual | test_bugfix_migration_already_fixed_synchronizes (test-git-flow.sh) | test_migration_fix_of_qa_mixed_way_down (test-caw-work.sh) |
| I-1438 | `MIGRATION_SCAN` e `MIGRATION_CLONES` herdados do ambiente | `lib/flow-migration.sh:37`, `46`: `declare -p ... \|\| X=()`; uma variável de ambiente com esse nome é mantida (como escalar); `MIGRATION_SCAN` vira o comando que roda antes de cada commit (`143`) nas escritas em que P não o redefine (create, status, show, corrections, suggest, check, e todas na abertura), e `MIGRATION_CLONES` troca os clones dados ao escritor (`167-169`) | o mesmo (a lib é a de P; `caw_migration_lib` não redefine `MIGRATION_SCAN`, e `caw_migration_at` redefine `MIGRATION_CLONES`) | igual | none | none |

### 1.52 start (só M)

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-1333 | Onde o start acontece | sem comando próprio: dentro de `open --request`, resolvido antes do primeiro clone e movido depois de todos abertos (aiwp-cmds.sh:1508-1512, 1629-1637) | comando `start <name> [--branch <type>/<slug>] [--start-anyway]` na raiz, antes do open (caw-work.sh:1280-1301, 2901) | difere: dentro de open --request vs comando start próprio | test_open_request_moves_it_to_doing_once (test-aiwp-cmds.sh) | test_start_moves_the_request_and_pushes (test-caw-work.sh) |
| I-1334 | Parsing de start (M) | — | `--help`; `--branch` sem valor: die 2 "--branch needs a value"; opção desconhecida, dois nomes ou nenhum: die 2 "usage: start <name> [--branch <type>/<slug>] [--start-anyway]" (caw-work.sh:1283-1293) | só M | none | test_start_usage (test-caw-work.sh) |
| I-1335 | Formas do nome | resolve_request: nome, `request:<n>`, `<n>.md`, ou caminho custom/requests/to-do\|doing/<n>.md (absoluto aceito); outro caminho: die 2 "--request is a name of the index of custom/, or its file in custom/requests/to-do/ or custom/requests/doing/: <given>"; regex: die 2 "--request names one request of the index of custom/: <given>" (aiwp-cmds.sh:980-997) | request_name: tira `.md`; regex e não README, senão exit 2 "<name> is one request of the index of maintainers/ (its name, with or without .md; no folder, not README): <arg>" (caw-work.sh:846-851) | difere: P aceita caminho e `request:` | test_open_request_refuses_before_anything_is_created (test-aiwp-cmds.sh) | test_start_usage (test-caw-work.sh) |
| I-1336 | `--branch` | o branch é o do open | valida branch_re, senão die 2 "--branch must be <type>/<kebab-slug>: <b>"; corpo "- in progress on the branch <b>" (caw-work.sh:1295-1298) | só M | none | test_start_usage (test-caw-work.sh); test_start_moves_the_request_and_pushes (test-caw-work.sh) |
| I-1337 | Pasta do caminho dado vs status | caminho em to-do/ ou doing/ com status diferente: die 1 "request:<n> is <status> (<path>), not in <pasta>/; nothing was created" (aiwp-cmds.sh:1001) | — | só P | test_open_request_refuses_before_anything_is_created (test-aiwp-cmds.sh) | none |
| I-1338 | Índice consultado | índice local de custom/ (request_entry) (aiwp-cmds.sh:998-1000) | índice extraído de origin/developer após o fetch (start_problems) (caw-work.sh:929-956) | difere: índice local de custom/ vs índice de origin/developer | none | test_start_refuses_a_request_not_on_origin (test-caw-work.sh) |
| I-1339 | Request desconhecida | die 1 "request not found in the index of custom/: <n> (<erro>); nothing was created" (aiwp-cmds.sh:824) | not_on_origin, três textos: arquivo local não commitado ("request:<n> is not on origin/developer, and <rel> is not committed: ... Commit it (/caw-commit) on the branch that wrote it, take that branch into developer with /caw-merge, then run start again"); commitado só na raiz ("... committed here only; ... Take its commit there with /caw-merge, then run start again"); ausente ("request:<n> is not in the index of origin/developer: a request starts only from there. Written in a work clone: ...") (caw-work.sh:914-923, 934) | difere: uma mensagem vs três textos de not_on_origin | test_open_request_refuses_before_anything_is_created (test-aiwp-cmds.sh) | test_start_refuses_a_request_not_on_origin (test-caw-work.sh) |
| I-1340 | Índice ilegível | die 1 "the index of custom/ cannot be read: <msg> (bash scripts/aiwp-cmds.sh index check); nothing was created" (aiwp-cmds.sh:825) | "the index of origin/developer cannot be read: <msg>" (caw-work.sh:935) | difere: texto | none | none |
| I-1341 | Request em doing | retoma, sem move; exige o arquivo commitado sem mudança (require_committed_request: "custom/ is not a git repo: ...", "custom/<rel> is not committed in custom/: commit it by path first (git -C custom add, then commit); nothing was changed", "custom/<rel> has changes not committed: commit them by path in custom/ first; nothing was changed") (aiwp-cmds.sh:1017, 771-779) | recusa "request:<n> is in doing on origin/developer already: the request is in progress (/caw-request <n> resumes it or starts over)" (caw-work.sh:940) | difere: P retoma, M recusa | test_open_request_moves_it_to_doing_once (test-aiwp-cmds.sh) | test_start_moves_the_request_and_pushes (test-caw-work.sh) |
| I-1342 | Request em dev, qa ou main | die 1 "request:<n> is in <s>: it was merged and does not run again; nothing was created" (aiwp-cmds.sh:1018) | "request:<n> is in <s> on origin/developer: it was merged and does not run again" (caw-work.sh:941) | difere: texto | test_open_request_refuses_before_anything_is_created (test-aiwp-cmds.sh) | test_start_checks_the_eligibility (test-caw-work.sh) |
| I-1343 | Request arquivada | die 1 "request:<n> is <s>, in the archive: it does not run; nothing was created" (aiwp-cmds.sh:1019) | "request:<n> is <s>, in the archive of origin/developer: it does not run" (caw-work.sh:942) | difere: texto | none | none |
| I-1344 | Arquivo em doing/ já existe | die 1 "custom/requests/doing/<n>.md exists: that request is in progress (/request <n> resumes it or starts over); nothing was created" (aiwp-cmds.sh:1004-1005) | — | só P | test_open_request_refuses_before_anything_is_created (test-aiwp-cmds.sh) | none |
| I-1345 | Elegibilidade | `index eligible`: 0 segue; 3 sem `--start-anyway`: die 1 "request:<n> starts only with the person's decision: <razões>; /request asks it (open --start-anyway); nothing was created"; outro: die 1 "<última linha>; nothing was created" (aiwp-cmds.sh:1006-1014) | 0 segue; 3 sem `--start-anyway`: "request:<n> starts only with the owner's decision: <razões>; /caw-request asks it (start --start-anyway)"; outro: a saída sem as linhas warning (caw-work.sh:944-955) | difere: texto (person/owner, comando) | test_open_request_refuses_before_anything_is_created (test-aiwp-cmds.sh); test_open_request_start_anyway (test-aiwp-cmds.sh) | test_start_checks_the_eligibility (test-caw-work.sh); test_start_anyway_by_the_owners_decision (test-caw-work.sh) |
| I-1346 | Warnings do eligible | descartados (só a última linha numa recusa) | linhas "warning: " repassadas em stderr, nunca recusa (caw-work.sh:946) | só M | none | test_start_checks_the_eligibility (test-caw-work.sh) |
| I-1347 | `--start-anyway` | só com `--request`, senão die 2 "--start-anyway goes only with --request: the start of a request held by the person's decision"; repassado a `index move <n> doing --start-anyway` (aiwp-cmds.sh:1475-1476, 1417, 1422) | repassado a `ix move request:<n> doing --start-anyway`; em close --discard, drop e archive é erro de uso, exit 2 (caw-work.sh:1009-1011) | difere: checagem de uso de cada lado | test_open_request_start_anyway (test-aiwp-cmds.sh) | test_start_anyway_by_the_owners_decision (test-caw-work.sh) |
| I-1348 | Request de to-do escrita à mão, sem commit | pending_request: ignorada pelo git: die 1 "custom/<rel> is ignored by git in custom/: it cannot be committed; change custom/.gitignore or rename it; ..."; scan de segredos ou recusa ("holds a secret", "did not run (<por quê>): a request written by hand is committed only after the scan passes. ..."); probe index_commit_object com shape `--add` ou `--edited`; recusa "custom/<rel> and requests/index.json cannot be committed as request:<n> alone: <saída> commit the other changes of custom/requests/index.json first (another session's?); ..." (aiwp-cmds.sh:834-866) | recusa por not_on_origin (I-1339) | só P | test_open_request_commits_an_untracked_request_then_moves_it (test-aiwp-cmds.sh); test_open_request_commits_a_changed_request_then_moves_it (test-aiwp-cmds.sh); test_open_request_with_a_secret_is_refused_with_nothing_changed (test-aiwp-cmds.sh); test_open_request_refuses_when_the_scan_cannot_run (test-aiwp-cmds.sh) | test_start_refuses_a_request_not_on_origin (test-caw-work.sh) |
| I-1349 | Commit "add" antes do start | commit_pending: blobs iguais aos varridos, senão die 1 "custom/<rel> or requests/index.json changed after the secret scan: nothing committed in custom/; ..."; commit_index "chore(requests): add <n>" corpo "- written by hand, committed as it was by open --request for .work/clones/<work>"; recusa: die 1 "the commit of custom/<rel> and its entry was refused (above): ..." (aiwp-cmds.sh:870-876, 1420-1421) | — | só P | test_open_request_commits_an_untracked_request_then_moves_it (test-aiwp-cmds.sh) | none |
| I-1350 | Commit de start | commit_move to-do→doing em custom/: "chore(requests): start <n>" corpo "- in progress: .work/clones/<work>, branch <b>, repos <repos>", shape "request:<n> --to doing" (aiwp-cmds.sh:1422, 908-929) | transition_commit na raiz: "chore(requests): start <n>", corpo "- in progress on the branch <b>" só com `--branch`; shape idem (caw-work.sh:1299, 1007-1012) | difere: corpo e repositório | test_open_request_moves_it_to_doing_once (test-aiwp-cmds.sh) | test_start_moves_the_request_and_pushes (test-caw-work.sh) |
| I-1351 | Linha da decisão | "- started by the person's decision, out of: <accepted>", lida da última linha de `index history` (sed " -> doing  accepted: ") (aiwp-cmds.sh:918-921, 933-935) | idem (caw-work.sh:1013-1017) | igual | test_open_request_start_anyway (test-aiwp-cmds.sh) | test_start_anyway_by_the_owners_decision (test-caw-work.sh) |
| I-1352 | Saída | "request: custom/requests/doing/<n>.md (in progress in .work/clones/<work>)" (aiwp-cmds.sh:1637) | "request: maintainers/requests/doing/<n>.md (in progress); next: bash tests/caw-work.sh open <branch ou <type>/<slug>> --request <n>" (caw-work.sh:1300) | difere: textos e próximo passo diferentes | test_open_request_moves_it_to_doing_once (test-aiwp-cmds.sh) | test_start_moves_the_request_and_pushes (test-caw-work.sh) |
| I-1353 | Work registra outra request / outra work registra esta | na resolução: die 1 ".work/clones/<work> records another request (<rel>): use another <work>; nothing was created"; die 1 "custom/requests/doing/<n>.md is in progress in .work/clones/<o>: resume it there, or start over (bash scripts/aiwp-cmds.sh close <o> --discard --start-over); nothing was created" (aiwp-cmds.sh:1021-1027) | no open, não no start: check_request_record (caw-work.sh:1717-1726; fatia A) | difere: momento | test_open_request_refuses_before_anything_is_created (test-aiwp-cmds.sh) | test_open_request_refusals (test-caw-work.sh) |
| I-1354 | Reset das steps que a work branch não tem | open_steps_reset: request com step done com sha: head_record `steps-reset request:<n> --at <repo>=<clone>,...` ("chore(requests): steps of <n> reset"); falha: "attention: the steps of request:<n> could not be checked against the work branch (above): bash scripts/aiwp-cmds.sh index steps-reset <n> --at <at>" (aiwp-cmds.sh:1190-1203, 1530-1531, 1634) | — (as steps vivem na work branch) | só P | test_open_resets_the_steps_a_new_branch_lacks (test-aiwp-cmds.sh) | none |
| I-1355 | Retomada sob outra work | open_started_work: lê o corpo do commit start em custom/; "attention: request:<n> started in .work/clones/<s>: its Docker copy keeps its group and ports only under that name (open <s> <repo>... --request <n> --resume)" (aiwp-cmds.sh:1208-1214, 1635) | — | só P | none | none |
| I-1356 | Retomada em doing: push pendente | push_custom só dos commits deixados (aiwp-cmds.sh:1632) | — | só P | test_a_request_commit_left_unpushed_is_pushed_by_the_rerun (test-aiwp-cmds.sh) | none |
| I-1357 | Arquivo `.request` da work | "custom/requests/doing/<n>.md" (aiwp-cmds.sh:1636) | "maintainers/requests/doing/<n>.md" via record_request (caw-work.sh:1729-1732, 1769-1770; fatia A) | difere: caminho base | test_open_request_moves_it_to_doing_once (test-aiwp-cmds.sh) | test_start_moves_the_request_and_pushes (test-caw-work.sh) |

### 1.53 repair (index move --repair)

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-1358 | Parsing | a partir do segundo argumento: `--reason <v>`/`--reason=v`, outras opções ignoradas, posicionais em words; nome só com exatamente dois posicionais e o segundo `doing` (aiwp-cmds.sh:1127-1140) | idem (caw-work.sh:1341-1359) | igual | test_a_repair_is_committed_at_once (test-aiwp-cmds.sh) | test_repair_is_a_transition_commit (test-caw-work.sh) |
| I-1359 | Normalização do nome | index_request_name (tira `request:`, `.md`, regex) (aiwp-cmds.sh:1140) | tira `request:`, `.md`, regex (caw-work.sh:1356-1358) | igual | none | none |
| I-1360 | Volta ao index.py | sem nome, reason vazio ou custom/ sem HEAD: `exec index.py --root custom <args>` (aiwp-cmds.sh:1141-1143) | sem nome ou reason vazio: `exec index.py --root maintainers --group-alias all=prod --self-repo ... <args>` (caw-work.sh:1360-1362) | difere: flags e caso custom/ sem commit | test_a_repair_is_committed_at_once (test-aiwp-cmds.sh) | test_repair_is_a_transition_commit (test-caw-work.sh) |
| I-1361 | Checagens | commit_move: index.json ou arquivos sujos: die 1 "custom/ has changes not committed in requests/index.json or the files of request:<n> (another session's?): commit them by path first; nothing changed in custom/"; o resto é recusa do `index move --repair` ("index move <n> doing refused: <msg>; nothing changed in custom/", p. ex. "every step is done") (aiwp-cmds.sh:915-917) | repair_problems no índice de origin/developer: não dev: "request:<n> is in <s> on origin/developer, not dev: only a request in dev with a step not done is repaired"; steps-left 0: "every step of request:<n> is done (or it has one step or none): nothing to repair"; outro rc: "the index of origin/developer could not say whether request:<n> has steps left" (caw-work.sh:989-1002) | difere: fonte e textos | test_a_repair_is_committed_at_once (test-aiwp-cmds.sh) | test_repair_is_a_transition_commit (test-caw-work.sh) |
| I-1362 | Move | `index move request:<n> doing --repair --reason <r>`, shape "request:<n> --to doing --repair" (aiwp-cmds.sh:1145) | `ix move request:<n> doing --repair --reason <r>`, shape idem (caw-work.sh:1020-1024) | igual | test_a_repair_is_committed_at_once (test-aiwp-cmds.sh) | test_repair_is_a_transition_commit (test-caw-work.sh) |
| I-1363 | Commit | commit_move dev→doing em custom/: "chore(requests): repair <n>" corpo "- reason: <r>", push_custom (aiwp-cmds.sh:1145) | transition_commit em developer, mesmo título e corpo (caw-work.sh:1364) | difere: repositório | test_a_repair_is_committed_at_once (test-aiwp-cmds.sh) | test_repair_is_a_transition_commit (test-caw-work.sh) |
| I-1364 | Saída final | "committed in custom/: <short> chore(requests): repair <n>" e "pushed: custom/ <b>" | "pushed: developer <short> chore(requests): repair <n>" e "request: maintainers/requests/doing/<n>.md (in progress again); next: /caw-request <n>, on a new work branch from developer (bash tests/caw-work.sh open <type>/<slug> --request <n>)" (caw-work.sh:1365) | difere: commit em custom/ vs push de developer, textos diferentes | test_a_repair_is_committed_at_once (test-aiwp-cmds.sh) | test_repair_is_a_transition_commit (test-caw-work.sh) |
| I-1365 | `index repairs` antes e depois | linha "repair: bash scripts/aiwp-cmds.sh index move r doing --repair --reason \"<why>\""; depois "repairs: none" | linha "repair: bash tests/caw-work.sh index move multi doing --repair --reason ..." (via I-519) | difere: comando nomeado | test_a_repair_is_committed_at_once (test-aiwp-cmds.sh) | test_repair_is_a_transition_commit (test-caw-work.sh) |
| I-1439 | repair de request desconhecida ou índice ilegível | sem checagem própria: a recusa do `index move --repair` do index.py, "index move <n> doing refused: <msg>; nothing changed in custom/" (aiwp-cmds.sh:917) | repair_problems: "request:<n> cannot be repaired: <erro> (the index of origin/developer)" na lista da recusa, exit 1 (caw-work.sh:991-992) | difere: texto e quem recusa | none | none |

### 1.54 Commits de transição e do índice

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-1366 | Repositório das transições | custom/ (repo próprio, branch em checkout); commit local, push depois, um commit não empurrado fica para a próxima operação | raiz em developer; um commit sobre origin/developer, empurrado por sha; nada fica local | difere: custom/ com commit local vs developer da raiz, nada local | test_open_request_moves_it_to_doing_once (test-aiwp-cmds.sh) | test_start_moves_the_request_and_pushes (test-caw-work.sh) |
| I-1367 | Lista de títulos | add, start, put back, merged, step <id> of, steps of, steps of <n> reset, repair, drop e record the drop of (requests\|plans), archive, start over (promote: fatia E) | em developer: start, put back, drop, archive, repair; merged e step vão na work branch | difere: P tem mais títulos; M só os cinco de developer | none | none |
| I-1368 | Checagens comuns da raiz (root_problems) | — (checagens por operação em custom/: require_clean_custom, commit_move) | "the root is on <h>, not developer"; "<n> file(s) not committed at the root (git status): commit or remove them first"; "origin has no developer"; "developer has <n> commit(s) not on origin/developer: /caw-merge takes them first"; "developer is <n> commit(s) behind origin/developer: bring them first (git merge --ff-only origin/developer)"; "the root has no developer branch"; "origin/developer has no index of maintainers/ (requests/, plans/ or archive/ index.json): its requests move only through the index" (caw-work.sh:891-911) | só M | none | test_start_refuses_a_local_commit (test-caw-work.sh); test_start_refuses_an_uncommitted_file (test-caw-work.sh); test_start_refuses_off_developer (test-caw-work.sh); test_close_discard_refused_keeps_the_work (test-caw-work.sh) |
| I-1369 | Fetch e base | — | fetch_root (`git fetch -q origin`, timeout 120), falha: die 1 "could not fetch origin at the root: nothing was committed or pushed"; base = sha de refs/remotes/origin/developer (caw-work.sh:854-856, 1185-1186) | só M | none | test_start_moves_the_request_and_pushes (test-caw-work.sh) |
| I-1370 | Índice de origin/developer extraído | — | remote_data: `git archive <base> maintainers \| tar -x` em pasta temporária; falha: die 1 "the index of origin/developer could not be read: nothing was committed or pushed" (caw-work.sh:861-870, 1187) | só M | none | none |
| I-1371 | Formato da recusa | `error: <msg>` (die) | refuse_lines: "refused: <title>: nothing was committed or pushed:" e cada razão indentada, em stderr, exit 1 (caw-work.sh:1167-1170, 1193-1196) | difere: error: vs refused: com razões indentadas | none | test_start_refuses_a_local_commit (test-caw-work.sh) |
| I-1372 | Gancho de teste | — | test_hook: `CAW_TEST_HOOK_<AFTER_CHECKS\|AFTER_OPERATION\|BEFORE_COMMIT\|BEFORE_PUSH\|AT_PUSH>` roda `bash -c` na raiz, resultado ignorado (caw-work.sh:1099-1102) | só M | none | test_start_refuses_when_developer_moves_before_its_commit (test-caw-work.sh); test_transition_commit_undoes_only_its_own_commit (test-caw-work.sh); test_transition_push_sends_only_its_commit (test-caw-work.sh); test_transition_rollback_keeps_a_file_it_did_not_write (test-caw-work.sh) |
| I-1373 | HEAD movido por outra operação | P: CAS em index_commit/index_head_set ("HEAD of <repo> moved while the commit was made: made again on the new HEAD"; duas vezes: "... moved twice ...: nothing committed") (index-driver.sh:199-213) | head_moved após as checagens, após a operação e antes do push: "the root's developer moved during this operation (HEAD <12> on <b>, not <12> on developer): another operation is moving the root; run it again once it ends" (caw-work.sh:1106-1112, 1198-1202, 1220-1225, 1252-1257) | difere: P refaz uma vez, M recusa | none | test_start_refuses_when_developer_moves_before_its_commit (test-caw-work.sh) |
| I-1374 | Operação recusada pelo index.py | commit_move: die 1 "index move <n> <to> refused: <msg>; <after>" (aiwp-cmds.sh:917) | rollback "all" e die 1 "<title> was refused by the index script (above): rolled back; nothing was committed or pushed" (caw-work.sh:1209-1213) | difere: die simples vs rollback e die | none | none |
| I-1375 | Commit do índice (mecanismo) | commit_index: index_commit em índice temporário a partir do HEAD de custom/, shape antes de mover HEAD; CUSTOM_OWN; "committed in custom/: <short> <title>"; rc 3 nada novo (aiwp-cmds.sh:881-889) | `git add -A -- maintainers` e `git commit -q -m` no índice real da raiz; shape depois do commit (caw-work.sh:1227, 1243) | difere: índice temporário e shape antes vs índice real e shape depois | test_open_request_moves_it_to_doing_once (test-aiwp-cmds.sh) | test_start_refuses_a_change_besides_the_move (test-caw-work.sh) |
| I-1376 | commit_move | sujeira em index.json e nos arquivos do item: recusa (I-1361); index move; linha de decisão (I-1351); commit_index com shape "request:<n> --to <to>[ --repair]"; recusa: put_back_move e die 1 "the commit of the move of request:<n> to <to> was refused (above); <after>"; push_custom (aiwp-cmds.sh:908-929) | start_move, put_back_move, repair_move + transition_commit (caw-work.sh:1007-1030) | difere: commit_move único vs *_move + transition_commit | test_open_request_refuses_a_commit_that_is_not_the_move_alone (test-aiwp-cmds.sh) | test_start_refuses_a_change_besides_the_move (test-caw-work.sh) |
| I-1377 | Desfazer após recusa | put_back_move: index_restore; "nothing committed or pushed: the move written on disk was put back, custom/ is as it was" ou "nothing committed or pushed; the move stays written on disk, changed since: custom/requests/index.json and custom/<from> -> custom/<to>: check them (git -C custom status) and put them back by hand" (aiwp-cmds.sh:894-900) | rollback_transition: update-ref HEAD com "caw-work: roll back a transition commit" para o pai do commit ou a base, `reset --hard` (modo all: `add -A maintainers` antes); HEAD alheio: restaura só os arquivos próprios (transition_paths), "attention: the root's developer was moved by another operation: it stays where that one put it; only the files of this operation under maintainers/ were undone" e "attention: these files under maintainers/ were not written by this operation and stay as they are (something else wrote them):" + lista; remove pastas vazias novas; rc 1 (caw-work.sh:1122-1155) | difere: index_restore vs rollback_transition com casos de HEAD alheio | test_open_request_refuses_a_commit_that_is_not_the_move_alone (test-aiwp-cmds.sh); test_close_discard_refuses_a_commit_that_is_not_the_move_alone (test-aiwp-cmds.sh) | test_transition_rollback_keeps_a_file_it_did_not_write (test-caw-work.sh); test_start_refuses_when_developer_moves_before_its_commit (test-caw-work.sh) |
| I-1378 | Arquivos próprios da operação | caminhos dados a index_commit | transition_paths: arquivo do item no índice da base e da raiz + index.json da coleção; data_folders: pastas antes (caw-work.sh:1071-1092) | difere: caminhos dados vs transition_paths e data_folders | none | test_transition_rollback_keeps_a_file_it_did_not_write (test-caw-work.sh) |
| I-1379 | Commit falho, pai errado, forma errada | commit recusado dentro de index_commit (I-1375) | commit falho: rollback all; com HEAD movido: refuse "<title>: the commit failed; rolled back; nothing was committed or pushed", senão die 1 "the commit of <title> failed (above): rolled back; nothing was pushed"; pai ≠ base: "the commit was made on <short>, not on origin/developer <12>: the root's developer moved during this operation; ...", refuse "<title>: its commit was undone; nothing was pushed"; transition_problems ("the commit is not one commit on origin/developer" + saída de `index.py shape <made> <TRANSITION_SHAPE>`): refuse "the commit is not only <title>: rolled back, nothing was pushed" e "attention: the root holds files that were not there before (git status): something else wrote them during the commit (a git hook?); nothing deletes them" (caw-work.sh:1159-1164, 1227-1250) | difere: recusa interna do index_commit vs três checagens com rollback | test_open_request_refuses_a_commit_that_is_not_the_move_alone (test-aiwp-cmds.sh) | test_start_refuses_a_change_besides_the_move (test-caw-work.sh); test_transition_commit_undoes_only_its_own_commit (test-caw-work.sh) |
| I-1380 | Push | push_custom: carrega a lib se faltar (ausente: "attention: scripts/lib/index-driver.sh not found: the commit stays in custom/, not pushed"); index_push de custom/ com rótulo `custom/` e CUSTOM_OWN; nunca falha (aiwp-cmds.sh:946-954) | `git push -q origin <made>:refs/heads/developer`, timeout 120, sem force: "pushed: developer <short> <title>"; HEAD movido durante: "attention: the root's developer moved during the push (another operation): only <short> was pushed; developer stays where that one put it" (caw-work.sh:1258-1263) | difere: index_push de custom/ que nunca falha vs push por sha de developer | test_open_request_moves_it_to_doing_once (test-aiwp-cmds.sh) | test_transition_push_sends_only_its_commit (test-caw-work.sh) |
| I-1381 | Push recusado | index_push: "attention: the push of custom/ failed; the commit stays in custom/: git -C custom/ push origin <b>"; o commit fica local (index-driver.sh:586) | rollback; falha: die 1 "the push of developer failed and the root's developer moved meanwhile: ..."; fetch falho: "... origin cannot be fetched: rolled back; nothing was pushed"; origin igual: "the push of developer was refused (above): rolled back; nothing was pushed"; 2ª vez: "origin/developer moved again during the push: rolled back; nothing was pushed; run it again"; base fora: "origin/developer moved and no longer holds developer: ..."; ff falho: "... could not be fast-forwarded to it: ..."; senão "origin/developer moved during the push: developer fast-forwarded to it; checking and committing again, once" e repete (caw-work.sh:1265-1276) | difere: P deixa local, M desfaz e refaz uma vez | test_a_request_commit_left_unpushed_is_pushed_by_the_rerun (test-aiwp-cmds.sh) | test_start_redoes_once_when_the_remote_moved (test-caw-work.sh) |
| I-1382 | Commits deixados por um run anterior | empurrados com os novos e nomeados (index_push + index_transition_check); outro commit não-transição sem commit próprio: nada empurrado, nomeado | — (nunca ficam: rollback no push falho) | só P | test_a_request_commit_left_unpushed_is_pushed_by_the_rerun (test-aiwp-cmds.sh); test_a_drop_or_archive_left_unpushed_is_pushed_by_the_rerun (test-aiwp-cmds.sh) | none |
| I-1383 | commit_custom / commit_custom_only | `git commit -q -m <title[\n\nbody][\n\ntrailer]> -- <paths>` por caminho; CUSTOM_OWN; "committed in custom/: <short> <title>"; rc 1 se falha; commit_custom acrescenta push_custom (aiwp-cmds.sh:956-973) | — | só P | test_drop_moves_then_records_in_a_second_commit (test-aiwp-cmds.sh) | none |
| I-1384 | Trailer de agente | `[#automatic-agent-commit]` com CLAUDECODE (aiwp-cmds.sh:884, 969, 1069) | idem (caw-work.sh:1218, 1420, 1682) | igual | test_open_request_moves_it_to_doing_once (test-aiwp-cmds.sh); test_close_discard_puts_the_request_back_in_to_do (test-aiwp-cmds.sh) | none |
| I-1385 | Put back (close --discard): momento | checagens antes de apagar: require_committed_request; to-do/<n>.md existe: die 1 "refused: custom/requests/to-do/<n>.md exists, so <rel> cannot go back there: rename one of them in custom/ first; nothing was deleted"; entrada ≠ doing: die 1 "refused: request:<n> is <s> in the index of custom/, not doing, so it cannot go back to to-do: bash scripts/aiwp-cmds.sh index check; nothing was deleted"; require_clean_custom requests/index.json; o move vem depois de apagar a pasta (aiwp-cmds.sh:2031-2047, 2079-2083) | antes de apagar: fetch_root (falha: die 1 "could not fetch origin at the root: <rel> was not put back; nothing was deleted"); só se origin/developer tem `<rel>`; transition_commit em subshell; falha: die 1 ".work/clones/<work> was not deleted: fix what the lines above say and close again" (caw-work.sh:2499-2514) | difere: ordem (P apaga antes do move, M move antes de apagar) | test_close_discard_puts_the_request_back_in_to_do (test-aiwp-cmds.sh) | test_close_discard_puts_the_request_back (test-caw-work.sh); test_close_discard_refused_keeps_the_work (test-caw-work.sh) |
| I-1386 | Put back: commit | commit_move doing→to-do "chore(requests): put back <n>" corpo "- .work/clones/<work> discarded: the request is pending again"; recusa: die 1 "... ; the work folder is deleted and the request stays in doing/: put it back with bash scripts/aiwp-cmds.sh index move <n> to-do, then commit requests/index.json and both paths of its file by path in custom/" (aiwp-cmds.sh:2080-2082) | "chore(requests): put back <n>" corpo "- .work/clones/<work> discarded: the request is in to-do again"; put_back_move: `ix move request:<n> to-do`, shape "--to to-do" (caw-work.sh:2512-2513, 1026-1030) | difere: corpo e repositório | test_close_discard_puts_the_request_back_in_to_do (test-aiwp-cmds.sh); test_close_discard_refuses_a_commit_that_is_not_the_move_alone (test-aiwp-cmds.sh) | test_close_discard_puts_the_request_back (test-caw-work.sh) |
| I-1387 | Put back: checagens no índice de origin | — | put_back_problems: "request:<n> cannot be put back: <erro>"; "request:<n> is in <s> on origin/developer, not doing: nothing to put back" (caw-work.sh:959-965) | só M | none | none |
| I-1388 | Put back: request fora de doing | arquivo ausente: "attention: <rel> is not in doing/ (moved or deleted): no request to move" (aiwp-cmds.sh:2048-2050) | fora de origin/developer: "attention: <rel> is not on origin/developer (moved or put back already): no request to move" (caw-work.sh:2516-2517) | difere: arquivo ausente em doing/ vs ausente em origin/developer | none | test_close_discard_refused_keeps_the_work (test-caw-work.sh) |
| I-1389 | Put back: saída | "request: custom/requests/to-do/<n>.md (pending again)" (aiwp-cmds.sh:2083) | "request: maintainers/requests/to-do/<n>.md (to-do again)" (caw-work.sh:2515) | difere: texto pending again vs to-do again | test_close_discard_puts_the_request_back_in_to_do (test-aiwp-cmds.sh) | test_close_discard_puts_the_request_back (test-caw-work.sh) |
| I-1390 | Start over (close --discard --start-over) | só quando há "## Stopped" sem "Discarded on <data>: started over." depois: acrescenta essa linha ao arquivo e commit_custom "chore(requests): start over <n>" corpo "- .work/clones/<work> discarded with its remote work branches; the request stays in doing/"; falha: die 1 "the commit of <rel> failed: commit it by path in custom/"; este título não é transição para index_transition_check (aiwp-cmds.sh:2069-2077) | nada commitado; a request fica em doing/ | só P | test_start_over_deletes_the_work_and_its_remote_branch (test-aiwp-cmds.sh) | none |
| I-1440 | Linha "shape: ok" do index.py nos commits do índice | impressa (stderr) em todo commit feito por index_commit_object: add, start, put back, merged, steps of, repair, registros de step e steps reset (index-driver.sh:187) | impressa só nos registros de step (index_head_set, caw-work.sh:1421); nos commits de transição e em merged, a saída do shape só aparece na recusa (caw-work.sh:1163, 1685-1687) | difere: P sempre mostra o shape aprovado; M só no registro de step | test_open_request_moves_it_to_doing_once (test-aiwp-cmds.sh); test_merged_moves_the_request_to_dev_with_the_judged_sha (test-aiwp-cmds.sh); test_a_repair_is_committed_at_once (test-aiwp-cmds.sh); test_a_step_record_is_committed_at_once (test-aiwp-cmds.sh) | none |
| I-1441 | Linha "moved:" do index.py nos moves de start, put back e repair | descartada: commit_move captura a saída de `index move` e só a mostra na recusa (aiwp-cmds.sh:917) | impressa: start_move, repair_move e put_back_move rodam `ix move` sem capturar ("moved: request:<n> <de> -> <para> <caminho>") (caw-work.sh:1011, 1022, 1028) | difere: P cala a linha do move, M a imprime | none | none |
| I-1442 | Nome `put_back_move` nos dois lados com sentidos diferentes | desfaz um move recusado (index_restore) e diz o que ficou no disco (aiwp-cmds.sh:894-900) | é a própria operação do put back: `ix move request:<n> to-do` e o shape "--to to-do" (caw-work.sh:1026-1030) | difere: mesmo nome, sentidos diferentes; colidem numa união dos dois scripts | none | none |
| I-1443 | Commit de merged na raiz e os commits de transição | — (P commita merged em custom/ e empurra logo) | `merged` sem `<work>` deixa "chore(requests): merged <n> into developer" local em developer (caw-work.sh:1590-1595, 1690); até o /caw-merge empurrar developer, start, close --discard, drop, archive e repair recusam por root_problems ("developer has 1 commit(s) not on origin/developer: /caw-merge takes them first") (caw-work.sh:901) | só M | none | none |

### 1.55 publish (só M)

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-1391 | Forma: `publish <work>[/<clone>]`; número de argumentos diferente de 1 → `die 2 "usage: publish <work>[/<clone>]"`; `--help`/`-h` → uso | — | `caw-work.sh:2291-2293`, uso `caw-work.sh:184` | só M | none | test_publish_routes_by_what_changed (test-caw-work.sh) |
| I-1392 | Resolve o clone (`clone_path`) e busca origin; falha do fetch: `attention: origin not fetched: compared with origin/developer as of the last fetch` | — | `caw-work.sh:2294-2296` | só M | none | test_publish_routes_by_what_changed (test-caw-work.sh) |
| I-1393 | O que mudou: `git diff --name-only refs/remotes/origin/developer --` mais `git ls-files --others --exclude-standard` | — | `caw-work.sh:2308-2311` | só M | none | test_publish_routes_by_what_changed (test-caw-work.sh) |
| I-1394 | Ferramentas: cada `workspace/tools/<tool>/...` mudado, exceto `*.md` e `docs/`, uma vez | — | `caw-work.sh:2300-2306` | só M | none | test_publish_routes_by_what_changed (test-caw-work.sh) |
| I-1395 | Área installer: `python3 -I -B <root>/tests/proofs.py --root <clone> areas <paths>`; exit 0 ou 1 com uma linha `:` por path, senão `die 1 "the map of proofs (tests/proofs.json of the clone) could not be read: <saída>"`; uma área `installer` pede a instalação de teste | — | `installer_changed` `caw-work.sh:2273-2286`, `caw-work.sh:2312` | só M | none | test_publish_routes_by_what_changed (test-caw-work.sh) |
| I-1396 | Nada a publicar: `nothing to publish: no tool and no path of the area installer (tests/proofs.json) changed`, exit 0 | — | `caw-work.sh:2313-2316` | só M | none | test_publish_routes_by_what_changed (test-caw-work.sh) |
| I-1397 | Ferramenta sem `compose.yaml`: `nothing to publish for workspace/tools/<tool>: it has no compose.yaml` (retorno 0) | — | `caw-work.sh:2237-2240` | só M | none | test_publish_routes_by_what_changed (test-caw-work.sh) |
| I-1398 | Cópia de uma ferramenta: `copy: workspace/tools/<tool>`; configuração de `${AIWP_WORKSPACE:-$HOME/Development/ai-workspace}/custom` (`--env-file custom/env/<tool>.env` quando existe); com ela `AIWP_CUSTOM_DIR=<custom> python3 -I <root>/workspace/scripts/agent-copy.py up agent_<MMDD>-<slug>--<tool> <dir> .work/clones/<work>/agent-<tool>.compose.yaml [--env-file ...] --custom-root <clone>/workspace/custom --allow-root <clone> --allow-root <custom>`; sem ela `attention: <custom> not found (AIWP_WORKSPACE): the copy runs without the installed configuration` e `up ... --allow-root <clone>` | — | `publish_tool` `caw-work.sh:2234-2253`; `work_group` `caw-work.sh:2229-2231` | só M | none | test_publish_routes_by_what_changed (test-caw-work.sh); test_real_docker_publish_of_a_tool (test-caw-work.sh) |
| I-1399 | Instalação de teste: log `.work/clones/<work>/agent-test-install.log`; `test installation: from .work/clones/<work>/claude-cli-agents-workspace (log: <rel>)`; `$CAW_TEST_INSTALL <clone>` ou `(cd <clone> && bash tests/test-install.sh)`; repete indentadas as linhas `^(test installation:\|workspace:\|open a session:\|result:\|FAIL )`; `published: test installation (above)` ou `error: the test installation failed (exit N): <log>` | — | `publish_install` `caw-work.sh:2256-2268` | só M | none | test_publish_routes_by_what_changed (test-caw-work.sh) |
| I-1400 | Saída: 1 quando alguma cópia ou a instalação falhou, senão 0 | — | `caw-work.sh:2317-2321` | só M | none | test_publish_routes_by_what_changed (test-caw-work.sh) |
| I-1444 | Linha da instalação de teste quando o clone dado é outro | — | `publish_install` escreve `test installation: from .work/clones/<work>/$clone_dir`, sempre `claude-cli-agents-workspace`, mesmo quando `publish <work>/<clone>` deu outro clone, onde a instalação de fato roda (`$CAW_TEST_INSTALL <clone>` ou `cd <clone>`) `caw-work.sh:2259`, `2261-2263`, `537` | só M | none | none |

### 1.56 Variáveis de ambiente

- `CLAUDECODE`: P `aiwp-cmds.sh:433`, M `caw-work.sh:580` (`flow_locks_apply`: dentro de uma sessão as travas valem sem
  perguntar a `git-flow.py session`); `lib/flow-order.sh:44` (P e M: fora dela a ordem só é conferida se
  `git-flow.py session` não disser que não é sessão); trailer `[#automatic-agent-commit]` nos commits do índice e da
  migração: P `aiwp-cmds.sh:884`, `969`, `1069`, `1658`, `aiwp-flow.sh:347`, `lib/flow-migration.sh:241`, `399`; M
  `caw-work.sh:1218`, `1420`, `1682`, `flow.sh:1923`.
- `CLAUDE_CODE_SESSION_ID`: P `aiwp-cmds.sh:1704`, M `caw-work.sh:778` (dono do clone, `aiwp.session` / `caw.session`);
  `lib/flow-order.sh:38`, `53-56` (o arquivo de ordens da sessão; recusa sem ele ou fora do padrão);
  `lib/flow-lock.sh:98` (campo `session=` do dono da trava). P e M, os dois pelas bibliotecas.
- `AIWP_SECRETS_CMD`: só P, `aiwp-cmds.sh:581-582` (troca o gitleaks; recebe o clone e a faixa).
- `AIWP_DOCKER`, `AIWP_VALIDATE`: só P, `aiwp-cmds.sh:786` (o binário do docker e o `validate.sh` da varredura de um
  arquivo de `custom/`: request escrita à mão, `_scan-custom`).
- `AIWP_CUSTOM_DIR`: P só no usage (`aiwp-cmds.sh:396`), lida por `agent-copy.py`; M a define para `agent-copy.py up` em
  `publish` (`caw-work.sh:2246`).
- `AIWP_GH`: P e M por `lib/flow-pr.sh:42` (o comando no lugar de `gh` para abrir o pull request de `qa`/`main`
  protegidos; usage `aiwp-flow.sh:119`, `lib/flow-bugfix.sh:71`).
- `AIWP_TERMS_FILE`: só M, `terms.sh:13-15` (a lista de termos), lida e exportada por `run` (`caw-work.sh:2081-2083`),
  citada em `caw-work.sh:2733`, `2770` e na varredura do fluxo (`flow.sh:793`).
- `AIWP_WORKSPACE` e `HOME` (padrão `$HOME/Development/ai-workspace`): só M, `caw-work.sh:2241`, `2249`
  (configuração das tools em `publish`) e `terms.sh:18` (procura da lista de termos).
- `CAW_TEST_INSTALL`: só M, `caw-work.sh:2260-2261` (troca `tests/test-install.sh` em `publish`; testes).
- `CAW_TEST_HOOK_AFTER_CHECKS`, `CAW_TEST_HOOK_AFTER_OPERATION`, `CAW_TEST_HOOK_BEFORE_COMMIT`,
  `CAW_TEST_HOOK_BEFORE_PUSH`, `CAW_TEST_HOOK_AT_PUSH`: só M, `caw-work.sh:1099-1102` (comandos de teste rodados com
  `bash -c` nos momentos de `transition_commit`, `caw-work.sh:1197`, `1219`, `1226`, `1251`, `1258`).
- `MIGRATION_TRAILER`, `MIGRATION_WRITER`, `MIGRATION_REPO`, `MIGRATION_DIR`, `MIGRATION_FLAT`, `MIGRATION_COMMITTER`,
  `MIGRATION_CUSTOM`, `MIGRATION_CMD`, `MIGRATION_START_KEY`: tomadas do ambiente ao carregar
  `lib/flow-migration.sh:35-46`; P define só `MIGRATION_TRAILER` (`aiwp-cmds.sh:1657-1658`, I-1445); M sobrescreve
  todas em `caw_migration_lib` (`flow.sh:1901-1924`), menos `MIGRATION_REPO`/`MIGRATION_CLONES` (`caw_migration_at`).
  `MIGRATION_NOTE` é lida por M em `flow.sh:2078`.
- `INDEX_COMMIT_FROM`: `index-driver.sh:155` (definida pela própria biblioteca em `304`, `390`).
- `TMPDIR`: pastas temporárias. P `aiwp-cmds.sh:791`, `aiwp-flow.sh:449`, `lib/flow-bugfix.sh:518`,
  `lib/flow-direct.sh:123`, `lib/flow-down.sh:377`, `lib/flow-migration.sh:79`, `293`, `lib/flow-production.sh:380`,
  `index-driver.sh:158`, `256`, `372`, `439`; M `caw-work.sh:863`, `flow.sh:543`, `2016`.
- Definidas para outros programas, não lidas pelos scripts: `GIT_INDEX_FILE` (`lib/flow-commit.sh:60-66`,
  `index-driver.sh:160-183`, `flow.sh:565-568`), `WORKSPACE_DIR` (P `aiwp-cmds.sh:586`, compose do gitleaks),
  `CLAUDE_PROJECT_DIR` (P `aiwp-cmds.sh:2403`, `2416`, para `docker-network.py`), `LEDGER_ROOT` (M `flow.sh:286`, para
  `check-ledger.sh`).
- Lidas por programas chamados, não pelos scripts: `COMPOSE_FILE` (compose e `agent-copy.py deploy-binds`, usage
  `aiwp-cmds.sh:203`), `AIWP_INDEX_NOW` (`index.py`), `AIWP_NET_DOCKER`, `AIWP_NET_HOST_JSON`, `FAKE_DOCKER_STATE`
  (`docker-network.py`), `AIWP_PLAYGROUND_MIRROR` (`playground.py`), `HOME`/`XDG_CONFIG_HOME` (o ignore global do git
  em `copy_language`, `caw-work.sh:680`), `PATH` (`command -v docker`, `python3`).

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-1445 | Variáveis `MIGRATION_*` tomadas do ambiente por `lib/flow-migration.sh` | P define só `MIGRATION_TRAILER` em `open_migration` (vazio, ou `[#automatic-agent-commit]` com `CLAUDECODE`), por cima do valor do ambiente (aiwp-cmds.sh:1657-1658); as demais ficam como vêm do ambiente ou com o padrão da lib (lib/flow-migration.sh:35-46) | M sobrescreve todas em `caw_migration_lib` (flow.sh:1901-1924), menos `MIGRATION_REPO`/`MIGRATION_CLONES` (`caw_migration_at`) | difere: P só fixa o trailer | none | none |
| I-1446 | `LC_ALL` | `LC_ALL=C` definida para o `sort` da lista de repos (lib/projects.sh:68, usada por `copy_env_files` no open) | `LC_ALL=C` nos `sort` dos caminhos de uma transição (caw-work.sh:1085, 1091) | difere: usos diferentes | none | none |
| I-1447 | `TZ` (lida por `date`) | o carimbo de `deploy` (aiwp-cmds.sh:2594) e a data de `close --discard --start-over` (aiwp-cmds.sh:2073) | o nome da work de um clone novo, `$(date +%Y-%m-%d)-<slug>` (caw-work.sh:1790), e o dos clones de promoção e de fix (flow.sh:608, 1227) | difere: em M decide o nome da work | none | none |

### 1.57 Locais inferidos

Cada lugar em que um dos lados deriva um local: pela pasta do próprio script, por um nome fixo ou por uma variável de
ambiente. As linhas das tabelas trazem o uso; aqui fica a lista.

**Raiz, pela pasta do próprio script (`BASH_SOURCE`, caminho físico `pwd -P`)**

- P `aiwp-cmds.sh:401` e `aiwp-flow.sh:181`: `root` = `<pasta do script>/..` (a raiz do workspace instalado, onde os
  scripts ficam em `scripts/`).
- M `caw-work.sh:534`: `root` = `<pasta do script>/..` (a raiz do repositório, onde o produto fica em `workspace/`);
  `caw-work.sh:535`: `script` = `$root/tests/<nome do script>`, gravado nos hooks.
- P/M `lib/flow-close.sh:27`: `git-flow.json` em `<pasta da lib>/../git-flow.json`; `lib/flow-merge.sh:12`:
  `<pasta da lib>/../git-flow.py`.
- M `flow.sh:47-49`: a raiz das ordens = a raiz principal quando a raiz é um clone de trabalho
  (`caw_common.py main-root`); em P a raiz das ordens é `root`.

#### Pastas e nomes fixos sob a raiz

- P `aiwp-cmds.sh:402`, M `caw-work.sh:536`: `work_root` = `$root/.work/clones`; uma work = `.work/clones/<work>/`
  (`work_re`, `aiwp-cmds.sh:403`; M `is_work_name`, `caw-work.sh:550`).
- P `aiwp-cmds.sh:1528`: o clone de um repo em `.work/clones/<work>/<clone_name>` (`clone_name`, `aiwp-cmds.sh:483-509`;
  nome antigo pela última pasta da fonte, `aiwp-cmds.sh:1524`); M `caw-work.sh:537`, `625-629`: nome fixo
  `claude-cli-agents-workspace` (`clone_dir`), e a work = data local de hoje + slug do branch (`caw-work.sh:1790-1791`);
  M acha clones existentes em `.work/clones/*/claude-cli-agents-workspace` (`caw-work.sh:1774`).
- P `aiwp-cmds.sh:465-472`: as fontes `$root/custom`, `$root/custom/pocs|tools/<nome>`, `$root/projects/<repo>`;
  `lib/projects.sh:74`: `<root>/projects`; `aiwp-flow.sh:246-256`: repo em `$root/projects/<path>`, chave com o prefixo
  `projects/`. M: a fonte é sempre a raiz, a URL de `origin` da raiz (`caw-work.sh:1794`).
- P `aiwp-cmds.sh:407`: `custom_root` = `$root/custom` (requests, planos, arquivo, `index.json`, migração); M
  `caw-work.sh:544`, `792`: `maintainers/requests` e `maintainers` (`--root "$root/maintainers"`,
  `caw-work.sh:2946`, `2961`, `2965`); M `caw-work.sh:793`: o nome do repo no índice é a constante
  `claude-cli-agents-workspace`; P o deriva da fonte (`aiwp-cmds.sh:2133-2136`).
- `.work/clones/<work>/.request`: P `aiwp-cmds.sh:761`, `1636`; M `caw-work.sh:1698`, `1709`, `1730`.
- P `aiwp-cmds.sh:2124-2125`: `.work/clones/<work>/.gate-<clone>` e `.gate-<clone>.merged` (o registro do gate).
- P `aiwp-cmds.sh:1964`, M `caw-work.sh:2406`: nomes fixos dos arquivos da work que `close` aceita na pasta.
- P `aiwp-cmds.sh:1736`, `1755`; M `caw-work.sh:2191`, `2203`, `2220`, `2246`, `2250`:
  `.work/clones/<work>/agent-<clone ou tool>.compose.yaml`; M `caw-work.sh:2258`: `agent-test-install.log`.
- P `aiwp-cmds.sh:1818`, `1823`, `1851-1858`, `1879`, `1884`: `.work/playgrounds/<work>/<clone>` e
  `.work/playgrounds/final/<repo>`.
- P `aiwp-cmds.sh:2570-2571`: `.work/deploy/<clone_name>-main` e seu `.binds.compose.yaml`; `aiwp-cmds.sh:313-317`
  (usage), `lib/flow-direct.sh:174`: `.work/custom-main/`.
- P/M `lib/flow-lock.sh:27-35`, `41`, `85`: `.work/merges/<chave>/` com a trava `.lock/` (`owner`) e os logs
  `<branch com / trocado por _>.log`; `lib/flow-lock.sh:68`: `.lock.gone.<pid>`; logs nomeados `promote-qa`,
  `promote-main` (`aiwp-flow.sh:550`, M `flow.sh:1001`), `adopt-qa` (`lib/flow-adopt.sh:111`), `down-<work>`
  (M `flow.sh:1366`).
- P `lib/flow-bugfix.sh:208`, `240`, `lib/flow-down.sh:372`, `lib/flow-adopt.sh:54`, `71`: `.work/merges/.fixes/<work>`
  (o registro de um fix publicado).
- P `lib/flow-commit.sh:37-42`, `lib/flow-production.sh:271`: worktree em `.work/release-tests/<chave>/`.
- Clones de descida `.work/clones/<work>-to-<lower>/<clone>`: P `lib/flow-down.sh:104`, `224` (achados por
  `aiwp.source` + `aiwp.branch`); M `flow.sh:1688`, `1764-1765` (nome fixo). M: clone de promoção
  `.work/clones/<data local>-promote-<qa|main>/claude-cli-agents-workspace` (`flow.sh:71`, `609-610`).
- P/M `lib/flow-order.sh:55`: `<raiz das ordens>/.history/merge-orders/<kind>/<id da sessão>`.
- Migração: P `lib/flow-migration.sh:40`, `50`, `aiwp-cmds.sh:1659`: `custom/migration/index.json` e
  `custom/migration/<projeto>/<work>.md`; M `flow.sh:1897`, `1911-1913`, `1930`: `<clone>/migration/index.json` e
  `migration/<work>.md` (plano), e `.gitattributes` da raiz com `/migration/index.json merge=aiwp-migration`.
- P `aiwp-cmds.sh:2240`, M `caw-work.sh:678`, `730`, `822`: `.claude/settings.local.json` da raiz (o `language`); M
  também o do clone (`copy_language`).
- P `aiwp-cmds.sh:550-551`, `lib/env.sh:26`, `37`: os `.env` e `local.settings.json` da fonte, `custom/env/<nome>.env`,
  `<pasta>/.env.example`.
- P `aiwp-cmds.sh:586-587`: `$root/docker/compose.yaml` e, no contêiner, `/work/<clone>` e
  `/work/docker/config/gitleaks-history.toml`.
- `<clone>/.work-branch-hash`: P `aiwp-cmds.sh:1693`, M `caw-work.sh:2096`.
- M `caw-work.sh:2835`: o destino descartável `<clone>/tmp/?*` aceito pelo pre-push.
- M `flow.sh:697`, `691`, `701`: `workspace/VERSION`, `workspace/CHANGELOG.md` e `CHANGELOG.md` do clone; `flow.sh:966`:
  `$root/workspace/tmp/caw-documents.XXXXXX`; `flow.sh:119-124`: os conjuntos fixos `PRODUCT_PATHS` e
  `MAINTENANCE_PATHS`; `flow.sh:286`: o ledger `.history/check-ledger` do clone.
- M `caw-work.sh:1812`, `1186`, `1268`, `2505`: as refs `refs/remotes/origin/developer` (base das transições e da
  leitura da request); push para `refs/heads/developer` (`caw-work.sh:1259`).
- Branch do pull request de `main`/`qa` protegidos: `promote-main/<tag>` (`lib/flow-pr.sh:15-17`; P
  `lib/flow-production.sh:167`, `lib/flow-cycle.sh:88`; M `flow.sh:1034`).
- `lib/flow-hooks.sh:22`, `25`: `<git dir do clone>/hooks` e `<git dir>/config`, escrito por caminho a partir de `/`;
  `index-driver.sh:29-37`: o mesmo para o driver do índice.

#### Scripts auxiliares por caminho fixo

- P, sob `$root/scripts/`: `git-flow.py` (`aiwp-cmds.sh:421`), `aiwp-cmds.sh` nos hooks e no passo da descida
  (`aiwp-cmds.sh:515`, `lib/flow-down.sh:231`, `lib/flow-migration.sh:261`, `265`, `397`), `index.py`
  (`aiwp-cmds.sh:531`, `813`, `2256`, `2714`, `2749`; `aiwp-flow.sh:348`), `run-record.py` (`aiwp-cmds.sh:1691`),
  `step-range.py` (`aiwp-cmds.sh:1408`), `session-rename.py` (`aiwp-cmds.sh:2234`), `aiwp-project-state.sh` e
  `custom-repos.sh` (`aiwp-cmds.sh:708`, `728-731`, `2755`), `validate.sh` (`aiwp-cmds.sh:786`,
  `lib/flow-production.sh:277`), `agent-copy.py` (`aiwp-cmds.sh:1730`), `playground.py` (`aiwp-cmds.sh:1844`, `1922`),
  `docker-network.py` (`aiwp-cmds.sh:2403`, `2416`), `aiwp-gate.sh` e `aiwp-flow.sh` (`aiwp-cmds.sh:2773`, `2774`),
  `flow-migration.py` (`aiwp-cmds.sh:1659`, `lib/flow-migration.sh:49`), os helpers `flow-*.py` (`aiwp-flow.sh:230`),
  as bibliotecas `lib/*.sh` (`aiwp-cmds.sh:516`, `528`, `814`, `948`, `1481`, `1503`, `1647`, `2553`;
  `aiwp-flow.sh:182-190`; `lib/flow-bugfix.sh:458`, `468`; `lib/flow-migration.sh:271`, `422`, `430`).
- M, sob `$root/workspace/scripts/`: `git-flow.py` (`caw-work.sh:572`), `run-record.py` (`caw-work.sh:760`), `index.py`
  (`caw-work.sh:655`, `841`, `1361`; `flow.sh:470`, `489`, `504`, `570`), `step-range.py` (`caw-work.sh:1550`, `1558`),
  `agent-copy.py` (`caw-work.sh:2185`, `2204`, `2223`), `flow-version.py` (`flow.sh:37`), `flow-docs.py`
  (`flow.sh:948`, `950`, `985`), `validate.sh` (`flow.sh:982`), `check-ledger.sh` (`flow.sh:282`), `flow-migration.py`
  e as bibliotecas `lib/*.sh` (`caw-work.sh:641`, `657-660`, `668`; `flow.sh:27`, `1902`, `1908`, `1910`). Sob
  `$root/tests/`: `lib/terms.sh` e `lib/flow.sh` (`caw-work.sh:562-567`), `lib/caw_common.py` (`flow.sh:42`),
  `caw-session-name.py` (`caw-work.sh:816`), `test-install.sh` (`caw-work.sh:2263`), `proofs.py` com `proofs.json`
  (`caw-work.sh:2277`, `flow.sh:237`).
- M, no clone: `<clone>/workspace/scripts/index.py` e `<clone>/maintainers` para os registros de step
  (`caw-work.sh:1389-1390`); `<clone>/workspace/tools/<tool>/compose.yaml` (`caw-work.sh:2236`).

#### Por variável de ambiente

- M `caw-work.sh:2241-2243`, `terms.sh:18`: `${AIWP_WORKSPACE:-$HOME/Development/ai-workspace}` (o workspace instalado:
  `custom/`, `custom/env/<tool>.env`, `custom/core-terms.txt`).
- M `terms.sh:11-21`, `30-33`: `AIWP_TERMS_FILE`, senão a lista do workspace instalado, senão
  `<repo>/workspace/custom/core-terms.txt`; o arquivo de aceites `<lista>.accepted` ao lado (`caw-work.sh:2724-2734`).
- P/M `TMPDIR` (padrão `/tmp`): `aiwp-request-scan.XXXXXX` (`aiwp-cmds.sh:791`), `aiwp-flow.XXXXXX` (`aiwp-flow.sh:449`,
  `lib/flow-bugfix.sh:518`, `lib/flow-down.sh:377`, `lib/flow-direct.sh:123`, `lib/flow-production.sh:380`),
  `aiwp-migration-*.XXXXXX` (`lib/flow-migration.sh:79`, `293`), `aiwp-index-*.XXXXXX` (`index-driver.sh:158`, `256`,
  `372`, `439`); M `caw-index.XXXXXX` (`caw-work.sh:863`), `caw-version.XXXXXX` (`flow.sh:543`),
  `caw-migration.XXXXXX` (`flow.sh:2016`).
- P `aiwp-cmds.sh:2403`, `2416`: `CLAUDE_PROJECT_DIR=<root>` passado a `docker-network.py`; o registro do Stop hook
  acha o script por `$CLAUDE_PROJECT_DIR/scripts/aiwp-cmds.sh` (`workspace/rules/agents/settings.json:183`).

| ID | Comportamento | Produto (P) | Manutenção (M) | Relação | Cenários P | Cenários M |
| --- | --- | --- | --- | --- | --- | --- |
| I-1448 | Registro de execução: pastas e arquivos de exclusão | só no 1º `run`: `run-record.py init` grava `<clone>/.work-branch-hash`, a linha `/.work-branch-hash` no `.git/info/exclude` do clone, `.work/logs/<id>/` na raiz e `/.work/` no `.git/info/exclude` da raiz quando o git não a ignora (aiwp-cmds.sh:1693-1696; run-record.py:61-64) | os mesmos, já no `open`, novo ou reaberto, via `record_init` (caw-work.sh:764-770, 1782, 1842) | difere: momento (run vs open) | test_run_goes_through_the_execution_record (test-aiwp-cmds.sh) | test_open_and_run_keep_the_execution_record (test-caw-work.sh) |
| I-1449 | Guard do produto lido pela pasta do próprio helper | — | `tests/lib/caw_common.py` acha `workspace/scripts/guard-bash.py` pela própria pasta (`realpath(__file__)/../..`), não por `$root`, para `WORK_NAME` e `main-root` (caw_common.py:33-35, 44-51) | só M | none | none |

## 2. O que o inventário não viu (agente 2)

Como foi feito: o agente 2 repartiu a leitura em sete fatias, as mesmas do agente 1 (A, despacho, globais, `open` e
bibliotecas pequenas; B, `run`, `status`, `push`, `close`, hooks, varreduras e travas; C, o índice; D, Docker,
playgrounds, delegações e `publish`; E1, `promote qa` e as bibliotecas comuns do fluxo; E2, `promote main`, fechamento
do ciclo, promoção direta e `qa`; F, `bugfix`, descida e migração). Cada fatia foi dada a um agente de leitura (modelo
opus, esforço alto), que leu por inteiro o código dos dois lados, função por função e ramo por ramo, e as funções de
cenário das suítes que a tocam, e procurou cada comportamento nas linhas. O agente 2 conferiu ainda, por script, que
todo teste citado existe na suíte citada (todos existem) e listou os testes das suítes que nenhuma linha cita; cada
achado abaixo foi conferido no código (o `file:line` e o trecho) antes de entrar. Nada foi executado: os achados vêm
da leitura. Dos testes sem citação, ficam sem linha os que exercitam outro código: o gate e o tipo custom
(`test_custom_a_poc_branch_enters_developer_and_main_stays`, `test_custom_gate_of_custom_runs_the_checks_by_kind`),
a conferência de conteúdo (`test_content_*`), o guard e a facade (`test_guard_*` de `groups/guard.sh`) e
`tests/check.sh` (`test_check_*` de `test-caw-work.sh`).

Resultado: 152 achados, 49 do tipo faltava e 103 do tipo errado: 50 linhas novas (I-1401 a I-1450; uma delas,
I-1445, vem da correção do item `MIGRATION_*` da lista de 1.56) e 102 linhas corrigidas no lugar, com o mesmo ID.
O que mais apareceu: citações de cenário `none` onde uma suíte exercita o comportamento (muitas vezes por um grupo de `test-git-flow.sh` ou por outra suíte de `workspace/scripts/tests/` que chama `aiwp-cmds.sh`),
relações `igual` ou `só P`/`só M` que a própria linha contradiz, e interações entre comandos (a trava do repositório
dividida pelo gate e pela promoção em P e não em M; o commit de `merged` na raiz que trava os commits de transição; o
`down` de M que fecha o ciclo antes da publicação de `promote main`). Achados de confiança menor, a conferir por
execução, dizem isso na sua linha da tabela abaixo (A-109, de I-1048: o `pre-commit` num rebase).

| Achado | Tipo (faltava / errado) | Linhas (IDs) | O que era / o que é |
| --- | --- | --- | --- |
| A-01 | errado | I-011 | Cenários P era none; `test_main_copy_is_a_read_only_copy_of_main` roda `custom-main` por `aiwp-cmds.sh` (mesmo achado de I-586). |
| A-02 | errado | I-013 | Cenários P era `none`; os dois testes passam por `aiwp-cmds.sh promote`/`bugfix` e pelo exec. |
| A-03 | errado | I-014 | Cenários P era `none`; o grupo de adoção chama `aiwp-cmds.sh qa`. |
| A-04 | errado | I-017 | a linha dizia "morre com exit 1"; na verdade o script segue e `push_branch` age na pasta corrente, como a própria I-261 e os achados da introdução já dizem. |
| A-05 | errado | I-021 | Cenários P era `none`. |
| A-06 | errado | I-022 | Cenários P era `none`. |
| A-07 | errado | I-023 | Cenários P era `none`; o `record` do teste passa pela varredura `_scan-custom`. |
| A-08 | errado | I-024 | Cenários P era `none`. |
| A-09 | errado | I-035 | a relação era `só M`, mas P também tem `index repairs`; muda só a opção passada. |
| A-10 | errado | I-044 | faltavam `promote --help` e `bugfix help`; Cenários P era `none`, mas o grupo custom exercita a recusa de qa e o `--plan`. |
| A-11 | errado | I-065 | a relação era `só M`, mas a própria célula P mostra que P lê a base (a vizinha I-064 usa `difere` no mesmo caso). |
| A-12 | errado | I-069 | a lista M omitia `caw.flow`, `caw.tag` e `caw.rc`, e o `open` de M as lê (pela reutilização via `caw.branch`). |
| A-13 | faltava | I-1401 | faltava o modo de falha da validação do nome em M (um guard-bash.py quebrado faz todo comando com `<work>` falhar com uma mensagem de uso que engana). |
| A-14 | errado | I-127 | o cenário P citado não chega a `drop_clone`; a relação `igual` contradiz os textos diferentes que a própria linha cita. |
| A-15 | errado | I-131 | Cenários P era `none`. |
| A-16 | errado | I-137 | faltava que essa leitura de P não tem `timeout` (diferente de I-066 e de M, 60 s), e que num repo sem remoto ela lê a fonte local. |
| A-17 | errado | I-155 | Cenários P era `none`; o rebase do teste só é empurrado pelo post-rewrite. |
| A-18 | errado | I-156 | a relação era `igual` com textos de comentário diferentes (I-155 trata o mesmo caso como `difere`). |
| A-19 | errado | I-157 | a relação era `igual` com textos de comentário diferentes. |
| A-20 | errado | I-160 | Cenários M era `none`. |
| A-21 | errado | I-173 | a linha dizia "após o primeiro push"; num `--resume` não há push, roda do mesmo jeito e sem `caw.start`. |
| A-22 | errado | I-175 | a linha dizia que M não imprime nada ("mensagens só em P"); M imprime a sua própria linha. |
| A-23 | errado | I-177 | a linha dizia `só P`, "M não define"; M define igual (a própria seção 1.56 cita flow.sh:1923). |
| A-24 | faltava | I-1402 | faltava o open parcial; só as checagens do request e do remoto de fix acontecem antes de qualquer clone. |
| A-25 | errado | I-183 | Cenários P citava um teste que nunca chega à mensagem da linha 990. |
| A-26 | errado | I-208 | o cenário M citado (test_open_resume) não confere a mensagem. |
| A-27 | errado | I-212 | os testes citados não chegam ao ramo "sem valor"; nenhum teste dos dois lados chega. |
| A-28 | errado | I-213 | o cenário M estava `none`, mas `test_open_and_run_keep_the_execution_record` exercita esse caso. |
| A-29 | errado | I-234 | os cenários estavam `none`; todo `run` das outras funções passa por esse `exec "$@"`. |
| A-30 | faltava | I-1403 | faltava como o valor da opção é consumido (o `--` engolido como valor). |
| A-31 | errado | I-251 | o cenário P estava `none`. |
| A-32 | errado | I-253 | o cenário P estava `none`. |
| A-33 | errado | I-284 | a linha não dizia que a falha do fetch pula as outras checagens daquele clone. |
| A-34 | errado | I-289 | "só exige HEAD em origin/<base>" está errado: as checagens de mudanças não commitadas e de stash também se aplicam ao clone de promoção. |
| A-35 | errado | I-299 | a relação era `igual` embora a própria linha registre textos diferentes; o certo é `difere: texto`. |
| A-36 | errado | I-306 | estava `igual`; a condição difere, como I-250 já registra para o status. |
| A-37 | errado | I-307 | o cenário P estava `none`; a destruição é provada (a linha `attention:` de falha, não). |
| A-38 | errado | I-320 | a relação dizia "M aceita só a work"; na verdade M aceita a work ou `<work>/<clone>`. |
| A-39 | errado | I-341 | citava usage `aiwp-cmds.sh:173-174`, 6 linhas fora; o certo é 177-179. |
| A-40 | errado | I-345 | dizia só P e Cenários P none; M também libera `publish` sem pergunta, e a regra de P é provada. |
| A-41 | faltava | I-1404 | faltava. I-343 não diz que a checagem roda também depois de um `up` que falhou, nem que pode agir sobre a cópia de um `up` anterior. |
| A-42 | errado | I-353 | Cenários P era none. |
| A-43 | errado | I-357 | citava test_deploy_main_binds_the_data_of_projects_and_never_deletes_a_bound_checkout, que não passa opções; o certo é none. Faltava também que uma palavra que não é branch vira opção do compose. |
| A-44 | faltava | I-1405 | faltava. I-318 cobre só `up`; deploy e rollback falham com exit 1 em vez de mostrar o usage. |
| A-45 | faltava | I-1406 | faltava. O inventário traz as permissões de `setup-claude.sh` (I-345, I-353), mas nenhum veredito do guard-bash sobre os comandos desta fatia. |
| A-46 | faltava | I-1407 | faltava. `playground --status custom` ou `--status <work>/../x` imprime o erro e mesmo assim mostra todos os playgrounds com exit 0. `--stop` e `--destroy` saem, porque usam atribuição (`aiwp-cmds.sh:1895`). |
| A-47 | errado | I-463 | as linhas da usage citadas (220 e 222) estavam erradas; o certo é 227 e 236. |
| A-48 | errado | I-494 | o cenário M citado exercita o atalho de I-487, não a árvore igual; o certo é none. |
| A-49 | errado | I-507 | a relação "só P" contradiz a célula M, que descreve um comportamento; e faltava o cenário de test-aiwp-gate.sh. I-512 (`index set steps=`) tem o mesmo defeito de relação: o certo lá também é "difere: P commita e empurra; M passa direto ao index.py, sem commit". |
| A-50 | errado | I-512 | a relação `só P` contradizia a célula M, que descreve um comportamento (passagem direta ao index.py); o certo é `difere`. |
| A-51 | errado | I-517 | o cenário P estava errado (é none) e a relação "só P" ignorava que M tem o comando, só sem commit. |
| A-52 | errado | I-518 | estava none em P, mas dois testes passam por ela. |
| A-53 | errado | I-520 | o cenário P citado não exercita a passagem `index eligible`; o certo é none. |
| A-54 | faltava | I-1408 | faltava o caso do sha vazio após `=`. |
| A-55 | errado | I-558 | as linhas da usage citadas (286 e 211) estavam erradas; o certo é 293 e 225. |
| A-56 | errado | I-562 | estava none/none, mas as duas suítes exercitam a forma kind:name. |
| A-57 | errado | I-563 | a referência cruzada apontava para I-1369; o certo é I-1368. |
| A-58 | errado | I-570 | o cenário P citado não exercita o arquivo do item sujo; o certo é none. |
| A-59 | faltava | I-1409 | nenhuma linha traz os argumentos de shape de drop e archive nem diz que P não confere a forma do próprio commit. |
| A-60 | faltava | I-1410 | faltava esta mensagem, que é diferente da de require_custom_index ("...: the request cannot move ..."). |
| A-61 | faltava | I-1411 | I-569 só trata o status dropped; o item com status archived não estava em nenhuma linha. |
| A-62 | errado | I-586 | Cenários P era none. I-011 (1.1, fatia A) também cita none. |
| A-63 | errado | I-587 | citava as linhas do usage interno (`aiwp-cmds.sh:381-387` hoje, com o de `_close-check` em 385-387); o texto do usage está em 319-322. |
| A-64 | errado | I-588 | Cenários P era none; um cenário roda `gate` por `aiwp-cmds.sh`. |
| A-65 | faltava | I-1412 | faltava. |
| A-66 | faltava | I-1413 | faltava. O `ask` de `close --discard` (`guard-bash.py:1093-1094`, fatia B) também não aparece no inventário. |
| A-67 | errado | I-594 | Cenários P era none; os cenários do fluxo rodam `promote` por `aiwp-cmds.sh`. |
| A-68 | errado | I-595 | Cenários M era none, mas test_bugfix_qa roda `bugfix`; faltava em P o cenário do fluxo. |
| A-69 | errado | I-596 | Cenários P era none. |
| A-70 | faltava | I-1414 | faltava. |
| A-71 | errado | I-625 | o cenário M era `none`, mas test_promote_qa usa e confere esse caminho; faltava dizer que a recusa só olha o nome do dia. |
| A-72 | errado | I-627 | era test_promote_the_maintenance_alone; esse teste recusa por `root_pending_refuse` antes do clone existir e nunca chega a `flow_abandon`, então o certo é `none`. |
| A-73 | errado | I-630 | test_production_then_promote_qa_reuses_the_final_release não aparece em nenhuma linha do inventário. Ele prova o estado que o fechamento do ciclo deixa (qa e developer na final), lido por promote qa. |
| A-74 | faltava | I-1415 | faltava a recusa da tag feita pelo plano de P (I-1168 cobre só o tag_check da publicação, e o cenário citado acima não passa por ele). |
| A-75 | faltava | I-1416 | I-630 dá só a saída 0; faltavam a linha de fechamento impressa sem verificação e o gasto da ordem numa promoção que não moveu nada. |
| A-76 | faltava | I-1417 | I-639 mostra o `<sha>` faltando só no `next:` e na recusa de 578; o exemplo da ajuda tem o mesmo erro. |
| A-77 | errado | I-654 | a linha dava a entender um sha literal; o argumento aceita qualquer revisão, até `HEAD`, e por isso a conferência do "sha julgado" pode ser contornada. |
| A-78 | errado | I-656 | o cenário M era test_promote_of_the_maintenance_alone_moves_its_requests, que tem índice e move requests; quem passa pelo "sem índice" é test_promote_qa. Do lado P, todo teste sem `promote_custom` passa pelo `attention`. |
| A-79 | errado | I-688 | a linha citava test_production_resumes_after_each_step. Esse teste cobre a parada "main holds commits developer lacks" (I-723), não trabalho pendente. |
| A-80 | errado | I-725 | a linha citava test_production_refuses_a_tag_on_another_commit. Esse teste para no plano Python antes de `publish_main`. Só o caminho aprovado de `tag_check` é exercitado; a recusa na publicação não tem cenário em nenhum lado. |
| A-81 | errado | I-733 | o cenário M estava none. O push atômico é recusado uma vez, o branch passa e o gh `false` falha, então sai rc 2. O teste exercita esse caminho, mas só afirma que nada foi publicado. |
| A-82 | errado | I-746 | a relação omitia que M não confere o branch do PR. O cenário M estava none, mas test_promote_main_and_the_cycle_close roda o caminho aprovado. |
| A-83 | faltava | I-1418 | faltava. A mensagem de I-746 ("/promote main again goes on from where it stopped") esconde que P aprova o fechamento na segunda vez sem conferir de novo. |
| A-84 | faltava | I-1419 | faltava. I-714, I-715, I-716 e I-718 cobrem a linha de início, untested, reused e o consolidado, mas não as linhas passed e FAILED. |
| A-85 | errado | I-759 | "lock próprio" sugere uma trava separada. É a mesma trava da raiz, então `down` e `promote` se excluem; muda só o log (`down-<work>.log`). Por isso `flow_pr_leave_all` de `down` nunca vê os PRs de `promote-main.log`. |
| A-86 | errado | I-763 | o cenário M estava none, mas esse teste faz o avanço rápido de developer no fechamento. |
| A-87 | faltava | I-1420 | faltava. Rodado antes da publicação, `down` diz "cycle closed" e gasta a ordem `/caw-promote main`, e isso trava a produção. |
| A-88 | faltava | I-1421 | faltava. Essa mensagem não está no inventário. Ela diz "nothing moved" quando main já se moveu. |
| A-89 | faltava | I-1422 | faltava. I-737 cobre o repo sem remoto só na publicação de main, não no fechamento. |
| A-90 | errado | I-797 | o cenário P estava none. Os dois testes exercitam o reuso, mas não afirmam a linha. |
| A-91 | faltava | I-1423 | faltava. A normalização é visível para quem usa e a suíte a usa. |
| A-92 | errado | I-839 | o teste citado escreve o registro por outra função; o cenário que passa por `fix_order` é o da publicação. |
| A-93 | errado | I-908 | o cenário P era `none`; um teste do grupo custom exercita exatamente essa recusa. |
| A-94 | faltava | I-1424 | faltava: P publica sem testes e sem `--untested` quando retoma depois do commit de versão. |
| A-95 | faltava | I-1425 | faltava: a segunda execução de `bugfix <work> <tags>` em M, depois do sucesso, recusa com uma orientação enganosa. |
| A-96 | faltava | I-1426 | faltava a linha das fases da publicação do fix (o análogo de I-642 em promote). |
| A-97 | faltava | I-1427 | faltava: em M, a etapa que escreve a versão roda sem a ordem e sem a trava. |
| A-98 | faltava | I-1428 | faltava: I-872 só traz a recusa `no version for the fix`. |
| A-99 | errado | I-924 | a linha diz que P lê o remoto "sem fetch"; `flow_permanent_sha` faz ls-remote e fetch do branch a cada leitura. |
| A-100 | errado | I-929 | estava citado `test_adoption_main_ahead_of_developer_is_a_pending_way_down`, mas esse teste publica com tag; nenhum teste exercita o ramo sem tag. |
| A-101 | errado | I-938 | `test_migration_a_way_down_of_fast_forwards_ends_done` não é citado em lugar nenhum do inventário, e o caso "registro não published, ff pela raiz" também é provado por `..._record_left_open_...`. |
| A-102 | faltava | I-1429 | faltava: num passo fast-forward, P grava `merged` para todas as correções; M segue a situação gravada de cada uma. |
| A-103 | faltava | I-1430 | faltava a fonte e o momento da leitura do registro em cada passo (I-981 cobre só o comando `migration`). |
| A-104 | faltava | I-1431 | faltava: o estado e o push do clone de descida na abertura (I-933 lista as chaves de M, mas não a falta de dono e de push). |
| A-105 | faltava | I-1432 | faltava: a introdução só aponta a colisão de `down_plan`; I-010 fala do nome do comando, não da função. |
| A-106 | faltava | I-1433 | faltava a mensagem de falha do ff de I-938. |
| A-107 | errado | I-985 | estava `igual`; em M a mensagem da lib quase nunca chega, porque a falta de clone é recusada antes por `cmd_migration`. |
| A-108 | faltava | I-1434 | faltava: o único teste dos dois lados sobre a mesma saída não aparece no inventário (`test_bugfix_migration_parity_fix_of_main`, `migration-parity.sh` e `flow-lab.sh` têm zero citações). |
| A-109 | errado | I-1048 | a confiança é média. O sequencer do git cria os commits de `pick` sem rodar o pre-commit (só `reword` e um `git commit` numa parada de `edit` rodam), então o ramo do `head-name` não é alcançado pelo teste P citado. O teste M citado não tem rebase. Conferir rodando um `edit` com `git commit --amend` em sessão. |
| A-110 | errado | I-1054 | dizia que tag e ref fora de `refs/heads/` "seguem recusados" no destino descartável; isso só vale em sessão. |
| A-111 | faltava | I-1435 | faltava que a trava de commit dos dois lados não cobre o commit de um merge automático. |
| A-112 | errado | I-1067 | a linha dizia só "faixa sem commits"; uma falha do rev-list (sha ou base inválidos) também passa como limpa, sem varrer env nem segredos. |
| A-113 | errado | I-1072 | o cenário P estava `none`. |
| A-114 | errado | I-1090 | o P lia o dono só em status e no Stop hook; na verdade `aiwp.session` também decide quais clones um `/merge` pode levar para a base (a cobertura do gate). |
| A-115 | errado | I-1104 | o cenário P estava `none`. |
| A-116 | errado | I-1105 | o cenário P estava `none` (a recusa `not found` continua sem teste). |
| A-117 | errado | I-1107 | Cenários P era `none`; a suíte, sem funções `test_`, testa a função direto. |
| A-118 | errado | I-1108 | Cenários P era `none`. |
| A-119 | errado | I-1111 | a linha dizia "usado por init-repo.sh e history.sh"; history.sh não chama. Cenários P era `none`. |
| A-120 | errado | I-1112 | Cenários P era `none`. |
| A-121 | errado | I-1113 | Cenários P era `none`. |
| A-122 | errado | I-1114 | Cenários P era `none`. |
| A-123 | errado | I-1116 | faltava o uso em aiwp-project-state.sh; Cenários P era `none`. |
| A-124 | errado | I-1124 | a linha era `igual` e omitia os chamadores de M em flow.sh. |
| A-125 | errado | I-1138 | faltavam três mensagens de index_mirror e index_follow. |
| A-126 | errado | I-1141 | a lista de quem chama `index_push` omitia `workspace/scripts/docker-fix.sh` (173, 224), que I-1135 já cita para `index_commit`. |
| A-127 | errado | I-1156 | era none/none; os dois testes provam que a linha `promoted` é gravada, porque a ordem seguinte é recusada como gasta. |
| A-128 | errado | I-1158 | a linha dizia die 1 em todos os usos; em 403 a falha é ignorada. |
| A-129 | errado | I-1162 | o cenário P era none; a suíte do gate prova a mensagem da trava da lib (a introdução do inventário permite citar test-aiwp-gate.sh para isso). |
| A-130 | errado | I-1163 | o cenário P era none; dois testes da suíte do gate provam a tomada e o vencedor único. |
| A-131 | faltava | I-1436 | faltava a interação: em P a trava que a promoção pega é a mesma do merge; em M nada exclui a publicação de um `/caw-merge` ou de um commit de transição que esteja rodando. |
| A-132 | errado | I-1194 | faltava que, com o remote ilegível, a pendência da tag diz "not on the remote" e não "cannot be read", como dizem os outros itens. |
| A-133 | errado | I-1198 | a linha dizia "qa, depois developer"; developer só é conferido quando qa passa. |
| A-134 | errado | I-1213 | faltava o estado gravado: uma branch local ausente (`qa` na raiz de M, ou em projects/<repo>) é criada. |
| A-135 | errado | I-1221 | faltavam três das mensagens da função (remote ilegível, falha ao gravar, delete recusado). |
| A-136 | errado | I-1222 | o código 1 também quer dizer remote ilegível (e a mensagem de M então fala em recusa); faltavam o 0 sem nada a enviar e a linha do código 5 no stderr. |
| A-137 | faltava | I-1437 | I-066 diz que M tolera a falta de `timeout(1)`; não vale para a publicação de M, que depende de `timeout` pelas libs de P. |
| A-138 | errado | I-1273 | faltava que M confere a raiz só no `--open` de qa, enquanto P confere em toda execução. |
| A-139 | errado | I-1312 | a linha dizia que M passa "sempre pelo ramo MIGRATION_CLONES"; com o clone do fix fechado, M cai no ramo de varredura de P, que não acha nenhum clone. |
| A-140 | faltava | I-1438 | faltava: I-1010 e 1.56 listam as globais lidas do ambiente sem essas duas, e uma delas executa um comando. |
| A-141 | faltava | I-1439 | I-1361 lista as outras recusas de repair_problems, mas não esta. |
| A-142 | faltava | I-1440 | nenhuma linha diz que P imprime "shape: ok" (as suítes de P conferem isso) e M não, fora dos registros de step. |
| A-143 | faltava | I-1441 | faltava a diferença de saída: P não imprime a linha "moved:" do index.py; M imprime. |
| A-144 | faltava | I-1442 | o inventário aponta a colisão de `down_plan`, mas não esta, embora as duas funções apareçam em I-1377 e I-1386. |
| A-145 | faltava | I-1443 | faltava esta interação: o estado que `merged` deixa na raiz trava os commits de transição seguintes. |
| A-146 | faltava | I-1444 | faltava. I-1399 reproduz o texto, mas não registra que a linha ignora o clone dado. |
| A-147 | errado | I-1445; item `MIGRATION_*` da lista de 1.56 | o item `MIGRATION_*` da lista de 1.56 dizia "P não define nenhuma"; P define `MIGRATION_TRAILER` (aiwp-cmds.sh:1657-1658). O item foi corrigido e virou também linha. |
| A-148 | faltava | I-1446 | faltava na lista das variáveis definidas para outros programas. |
| A-149 | faltava | I-1447 | faltava; em M o fuso do ambiente decide a pasta da work (e por isso o `<work>` dos comandos seguintes). |
| A-150 | faltava | I-1448 | faltavam `.work/logs/<id>/` e os dois `.git/info/exclude` na lista de locais. |
| A-151 | faltava | I-1449 | faltava; 1.57 cita caw_common.py, mas não o guard-bash.py que ele carrega por caminho próprio. |
| A-152 | faltava | I-1450 | faltava o open de `fix-main/` quando `projects/<repo>` não tem `main` local (regressão provada por `test_open_fix_main_without_a_local_main`, que nenhuma linha citava). |

## 3. Plano de migração e matriz de paridade (agente 3)

### 3.1 Como ler e as contagens

**Atualização do step4.** O inventário foi lido em `e68aaf6b` e atualizado até `a2d394f8` só com o que mudou entre os
dois nos scripts dos dois lados. 120 linhas corrigidas (em 1.x, em 3.2 ou nas duas), 36 acrescentadas (I-1451 a
I-1486); em outras 1204 linhas só as citações mudaram de número, e as citações de linha dos scripts agora são de
`a2d394f8`. Gaps novos: 6 (G-47 a G-52; G-46 é o isolamento dos test runners, feito no step3 fora desta lista);
cenários novos: 17 (S-398 a S-414); 19 cenários existentes tiveram a lista de linhas, a fonte ou a diferença admitida
acertada. Nenhuma linha foi apagada.

Como foi feito: o agente 3 repartiu as 1450 linhas de então em quatro fatias, cada uma dada a um leitor (modelo opus, esforço
alto) com os guias dos componentes (`components/scripts/docs/guide/*.md`), as decisões do request e as regras de destino abaixo:
S1, 1.1 a 1.8, 1.34, 1.35 e 1.39 (a vida da work branch, os hooks, as varreduras); S2, 1.9 a 1.23, 1.40 e 1.52 a 1.57
(Docker, o índice, `start`, `repair`, os commits de transição, `publish`, o ambiente e os locais); S3, 1.24 a 1.29 e
1.41 a 1.50 (as promoções e as bibliotecas do fluxo); S4, 1.30 a 1.33, 1.36 a 1.38 e 1.51 (`bugfix`, a descida, a
migração, a adoção de `qa`). Cada leitor conferiu no código do lado e do componente o que escreveu. O agente 3 juntou
as fatias, numerou os gaps e as decisões abertas que elas propuseram (juntando os repetidos), numerou os cenários,
conferiu as citações e acertou as linhas que dependiam da recomendação de O-5 (o caminho de release, G-44, e o commit
de um fix trazido do seu caminho, G-14). Nenhuma linha nova no step2: nenhum leitor achou comportamento faltando no inventário.
Os perfis, `product.json` e `maintenance.json` de `components/scripts/aiwp-cmds/profiles/`, ainda não existem (o step4
os escreve). Tudo o que os steps 4 a 7 constroem fica em `components/scripts/`; nada de `workspace/`, `tests/` ou
`.claude/` muda, e a troca dos dois lados é o request `aiwp-cmds-switch`.

Como ler 3.2:

- Destino: `componente <nome> <comando>` (o componente já faz; `aiwp-cmds.sh` só o chama); `aiwp-cmds.sh <o quê>` (o
  que fica na entrada: o parse, a usage, a leitura do perfil, o despacho, o laço sobre os repositórios de uma
  chamada); `perfil <campo ou ponto>` (um fato do layout, ou um programa que o perfil nomeia: os pontos do Gap 7,
  `commands.<nome>` para um comando de um lado só, `publication.*` para o programa de versão, o plano da prova, o
  arquivo do fluxo e as ordens, `programs.<nome>` para um programa do produto que os dois lados chamam);
  `script do lado P|M <nome>` (um comando que não é de work branch: `aiwp-stack.sh` para as cópias Docker, os
  playgrounds e o deploy de P, `aiwp-gate.sh` e `custom-repos.sh` de P, `caw-publish.sh` de M); `fora: <decisão>`
  (sai por uma decisão nomeada); `gap G-n -> componente <nome> <comando>` (o componente não tem; entra no step3 e
  depois é chamado). Numa linha `difere`, o parêntese final diz o comportamento unificado: `(P)`, `(M)`, `(união)`,
  `(perfil: <campo>)` ou `(novo: <decisão>)`.
- Step: onde a linha entra (step3 para os gaps G-1 a G-45, com a chamada no step que 3.3 nomeia; os gaps G-47 a G-114,
  achados depois do step3, são construídos e chamados no mesmo step, o que a linha diz).
- Cenário: os cenários de 3.4 que provam a linha; os que vêm das suítes existentes primeiro, os novos depois.
- Decisão: `—` para `igual` e para `só P` ou `só M` mantidos como estão; senão a decisão que nomeia a diferença:
  `D-n` do plano anterior, `Gap n`, `BR-n`, `um-comando` (um comando só, sem entrada fina da manutenção), `scripts` (a
  pasta dos componentes no perfil) ou `O-n` (3.5, do dono).

Contagens (calculadas sobre a tabela de 3.2 e a de 3.4):

- Linhas: 1486; 36 acrescentadas depois de I-1450, na atualização do step4 (I-1451 a I-1486).
- Cenários: 416; 298 das suítes existentes (187 de P, 111 de M) e 118 novos (29 só P, 14 só M, 75 nos dois perfis); 540
  linhas ganham pelo menos um cenário novo, 372 delas não tinham cenário nenhum.
- Gaps: 105 (G-1 a G-8 das decisões do request, G-9 a G-14 previstos pelo agente 3, G-15 a G-44 achados pelas fatias,
  G-45 pela revisão da step2, G-47 a G-52 pela atualização do step4, G-53 a G-61 pela construção do step4,
  G-62 a G-82 pela primeira rodada da paridade, G-83 a G-91 pelas duas seguintes, G-92 a G-94 pelo teste
  do `qa`, G-95 a G-98 pela revisão, G-99 a G-106 pela paridade ampliada);
  decisões abertas: 6.

Linhas por destino:

| Destino | Linhas |
| --- | --- |
| componente workbranch | 249 |
| perfil | 276 |
| gap -> workbranch | 288 |
| gap -> publication | 205 |
| script do lado P aiwp-stack.sh | 121 |
| componente publication | 115 |
| aiwp-cmds.sh | 97 |
| fora: BR-9 | 27 |
| fora: BR-1 | 23 |
| script do lado M caw-publish.sh | 18 |
| script do lado P aiwp-gate.sh | 12 |
| fora: O-5 | 10 |
| gap -> index | 8 |
| script do lado P lib/projects.sh | 8 |
| fora: D-7 | 7 |
| script do lado P lib/env.sh | 4 |
| componente index | 3 |
| script do lado P custom-repos.sh | 2 |
| componente flow | 2 |
| fora: D-10 | 2 |
| componente shell-line | 2 |
| fora: O-3 | 2 |
| fora: D-2 | 2 |
| componente run-record | 1 |
| fora: O-6 | 1 |
| fora: D-5 | 1 |

Linhas por relação e step:

| Relação | step3 | step4 | step5 | step6 | step7 | total |
| --- | --- | --- | --- | --- | --- | --- |
| igual | 72 | 93 | 63 | 0 | 0 | 228 |
| difere | 192 | 194 | 179 | 0 | 4 | 569 |
| só P | 124 | 188 | 139 | 0 | 11 | 462 |
| só M | 47 | 71 | 81 | 27 | 1 | 227 |
| total | 435 | 546 | 462 | 27 | 16 | 1486 |

Linhas por decisão (uma linha conta em cada decisão que cita):

| Decisão | Linhas |
| --- | --- |
| — | 505 |
| um-comando | 34 |
| scripts | 4 |
| Gap 1 | 32 |
| Gap 2 | 16 |
| Gap 3 | 55 |
| Gap 4 | 10 |
| Gap 5 | 7 |
| Gap 6 | 16 |
| Gap 7 | 57 |
| Gap 8 | 25 |
| BR-1 | 168 |
| BR-3 | 118 |
| BR-4 | 48 |
| BR-9 | 34 |
| D-1 | 44 |
| D-2 | 15 |
| D-3 | 18 |
| D-4 | 26 |
| D-5 | 2 |
| D-6 | 5 |
| D-7 | 10 |
| D-8 | 14 |
| D-9 | 23 |
| D-10 | 220 |
| D-11 | 6 |
| O-1 | 21 |
| O-2 | 3 |
| O-3 | 5 |
| O-4 | 14 |
| O-5 | 75 |
| O-6 | 13 |
| dono (2026-12-22) | 2 |

### 3.2 Destino de cada linha

Uma linha da tabela por linha do inventário, na ordem das seções de 1. As decisões abertas (3.5) entram pela
recomendação; uma resposta diferente do dono muda as linhas que citam a `O-n`.

| Linha | Destino | Step | Cenário | Decisão |
| --- | --- | --- | --- | --- |
| I-001 | aiwp-cmds.sh modo estrito do shell | step4 | S-286 | — |
| I-002 | aiwp-cmds.sh despacho e usage | step4 | S-001, S-002 | — |
| I-003 | aiwp-cmds.sh despacho e usage | step4 | S-001, S-002 | — |
| I-004 | aiwp-cmds.sh despacho e usage | step4 | S-001, S-002 | — |
| I-005 | perfil usage (perfil: usage) | step4 | S-001, S-002 | um-comando, BR-3 |
| I-006 | aiwp-cmds.sh usage (perfil: repository) | step4 | S-285 | um-comando, BR-3 |
| I-007 | aiwp-cmds.sh usage (bloco dos commits de transição nos dois lados) | step4 | S-285 | D-10 |
| I-008 | aiwp-cmds.sh despacho (união) | step4 | S-001, S-002 | um-comando, D-10, O-4 |
| I-009 | script do lado P aiwp-stack.sh | step4 | S-003 | Gap 7 |
| I-010 | perfil commands.down (novo: O-4) | step4 | S-004, S-005 | O-4 |
| I-011 | script do lado P custom-repos.sh | step4 | S-006 | — |
| I-012 | script do lado P aiwp-gate.sh | step4 | S-316 | — |
| I-013 | componente publication promote (novo: O-5) | step5 | S-007, S-008, S-009 | um-comando, O-5 |
| I-014 | aiwp-cmds.sh despacho de qa para a publicação (adoção: fatia do fluxo) | step5 | S-010 | um-comando |
| I-015 | aiwp-cmds.sh bugfix migration (P) | step5 | S-007, S-011 | um-comando, BR-3 |
| I-016 | componente workbranch start (publish de M: script do lado M caw-publish.sh) | step4 | S-012 | D-10 |
| I-017 | componente workbranch push (novo: BR-1, BR-9) | step4 | S-013, S-014 | BR-1, BR-9 |
| I-018 | componente workbranch hook post-commit (M) | step4 | S-015, S-016 | D-4 |
| I-019 | componente workbranch hook pre-push (M) | step4 | S-017, S-018 | D-4 |
| I-020 | componente workbranch hook pre-commit (M) | step4 | S-019, S-020 | D-4 |
| I-021 | perfil after_open | step4 | S-021 | Gap 7 |
| I-022 | perfil after_open | step4 | S-022 | Gap 7 |
| I-023 | perfil programs.scan_custom | step5 | S-007 | D-8 |
| I-024 | gap G-25 -> componente workbranch leave | step3 | S-023 | BR-1, D-4 |
| I-025 | gap G-22 -> componente workbranch status | step3 | S-024 | D-4 |
| I-026 | script do lado P aiwp-stack.sh | step4 | S-025 | Gap 7 |
| I-027 | gap G-18 -> componente workbranch open | step3 | S-026 | D-4 |
| I-028 | aiwp-cmds.sh usage (novo: D-4) | step4 | S-285 | D-4 |
| I-029 | gap G-23 -> componente workbranch index | step3 | S-027, S-028 | BR-3 |
| I-030 | gap G-23 -> componente workbranch index | step3 | S-027, S-028 | — |
| I-031 | gap G-3 e G-53 -> componente workbranch step | step3 | S-029 | Gap 3 |
| I-032 | gap G-3 -> componente workbranch step | step3 | S-030 | Gap 3 |
| I-033 | gap G-26 -> componente workbranch repair | step3 | S-031, S-032 | — |
| I-034 | gap G-3 -> componente workbranch step | step3 | S-033 | Gap 3 |
| I-035 | componente workbranch index (perfil: index_config) | step4 | S-031, S-032 | BR-3 |
| I-036 | componente workbranch index (perfil: data_root) | step4 | S-034, S-035 | BR-3 |
| I-037 | aiwp-cmds.sh usage (união) | step4 | S-285 | um-comando |
| I-038 | aiwp-cmds.sh usage (perfil: usage) | step7 | S-285 | BR-3 |
| I-039 | aiwp-cmds.sh usage (união) | step4 | S-285 | um-comando |
| I-040 | aiwp-cmds.sh die | step4 | S-286 | — |
| I-041 | fora: BR-9 (terms.sh), BR-1 (flow.sh) | step6 | S-286 | BR-9, BR-1 |
| I-042 | aiwp-cmds.sh usage por comando (M) | step4 | S-287 | D-1 |
| I-043 | fora: BR-1 | step5 | S-286 | BR-1 |
| I-044 | aiwp-cmds.sh despacho de promote, bugfix e qa (P) | step5 | S-036, S-008 | um-comando, O-5 |
| I-045 | fora: BR-1 | step5 | S-286 | BR-1 |
| I-046 | perfil root (perfil: root) | step4 | S-288 | BR-3 |
| I-047 | componente workbranch hook (novo: D-4) | step4 | S-037, S-289 | D-4 |
| I-048 | perfil works | step4 | S-288 | — |
| I-049 | gap G-15 -> componente workbranch open | step3 | S-038, S-291 | D-10 |
| I-050 | componente flow type (via workbranch, perfil programs.git_flow) (M) | step4 | S-293 | D-3 |
| I-051 | gap G-58 -> componente workbranch open (perfil: branch_types) | step4 | S-293 | D-11 |
| I-052 | componente workbranch open (perfil: branch_types) | step4 | S-039 | D-11 |
| I-053 | componente workbranch hook pre-push | step4 | S-293 | — |
| I-054 | componente workbranch open | step4 | S-301 | — |
| I-055 | gap G-2 -> componente workbranch open | step3 | S-040, S-037 | Gap 2 |
| I-056 | perfil data_root (perfil: data_root) | step4 | S-288 | BR-3, D-10 |
| I-057 | perfil index_args | step4 | S-317 | — |
| I-058 | perfil programs.run_record (perfil: programs.run_record) | step4 | S-288 | BR-3 |
| I-059 | perfil programs.git_flow (perfil: programs.git_flow) | step4 | S-288 | BR-3, D-3 |
| I-060 | gap G-16 -> componente workbranch hook pre-commit | step3 | S-041, S-309 | D-9 |
| I-061 | fora: BR-1 | step4 | S-288 | BR-1 |
| I-062 | gap G-1 -> componente workbranch run | step3 | S-042, S-014 | Gap 1, D-10 |
| I-063 | componente workbranch run (novo: BR-1) | step4 | S-014, S-318 | BR-1 |
| I-064 | fora: BR-1 | step4 | S-292 | BR-1 |
| I-065 | gap G-70 -> componente workbranch status (P) | step4 | S-292 | D-3 |
| I-066 | fora: BR-1 | step4 | S-304 | BR-1 |
| I-067 | componente workbranch status | step4 | S-303 | — |
| I-068 | gap G-74 -> componente workbranch open (novo: D-3) | step4 | S-043, S-044, S-045 | D-3, Gap 8 |
| I-069 | gap G-8 -> componente workbranch open | step3 | S-046, S-037 | Gap 8 |
| I-070 | componente workbranch status (perfil: data_root) | step4 | S-047, S-048 | BR-3 |
| I-071 | componente workbranch open | step4 | S-049, S-050 | — |
| I-072 | gap G-23 -> componente workbranch index | step3 | S-027, S-028 | BR-3 |
| I-073 | gap G-23 -> componente workbranch index | step3 | S-027, S-028 | — |
| I-074 | componente workbranch status (novo: D-10) | step4 | S-047, S-048 | D-10 |
| I-075 | componente workbranch index (perfil: index_config) | step4 | S-317 | BR-3 |
| I-076 | perfil programs.index_driver_lib (perfil: programs.index_driver_lib) | step4 | S-317 | BR-1 |
| I-1401 | gap G-15 -> componente workbranch open | step3 | S-291 | D-2 |
| I-077 | gap G-1 -> componente workbranch open | step3 | S-001, S-002 | D-10, Gap 1 |
| I-078 | componente workbranch open (M) | step4 | S-051, S-039 | D-10 |
| I-079 | fora: D-10 | step4 | S-046 | D-10 |
| I-080 | gap G-1 -> componente workbranch open | step3 | S-051, S-294 | Gap 1, D-10 |
| I-081 | componente workbranch open (perfil: repository) | step4 | S-294 | — |
| I-082 | gap G-15 -> componente workbranch open | step3 | S-038 | D-10 |
| I-083 | gap G-15 -> componente workbranch open | step3 | S-046, S-037 | D-10 |
| I-084 | componente workbranch open (novo: D-10) | step4 | S-051, S-052, S-294 | D-10 |
| I-085 | componente workbranch open (novo: D-10) | step4 | S-049, S-294 | D-10 |
| I-086 | componente workbranch open | step4 | S-294 | — |
| I-087 | componente workbranch open (M) | step4 | S-294 | D-10 |
| I-088 | componente workbranch open | step4 | S-053, S-054 | — |
| I-089 | componente workbranch start (M) | step4 | S-055, S-056 | D-10 |
| I-090 | gap G-18 -> componente workbranch open | step3 | S-026 | — |
| I-091 | componente workbranch open | step4 | S-052 | — |
| I-092 | componente workbranch open (M) | step4 | S-038, S-052, S-039, S-020 | D-3, D-10 |
| I-093 | componente workbranch open (M) | step4 | S-296 | D-3 |
| I-094 | componente workbranch open (perfil: branch_types) | step4 | S-057, S-039 | D-11 |
| I-095 | gap G-1 -> componente workbranch open | step3 | S-296 | Gap 1 |
| I-096 | componente workbranch open (perfil: programs.git_flow) | step4 | S-058, S-020 | D-3 |
| I-097 | gap G-18 -> componente workbranch open | step3 | S-026 | — |
| I-098 | gap G-18 -> componente workbranch open | step3 | S-297 | — |
| I-099 | gap G-51 -> componente publication order-check (além de G-10) | step5 | S-059, S-204 | O-1 |
| I-100 | fora: BR-1 | step4 | S-286 | BR-1 |
| I-101 | componente workbranch open | step4 | S-039 | — |
| I-102 | componente workbranch open | step4 | S-039 | — |
| I-103 | gap G-17 -> componente workbranch open | step3 | S-046, S-037 | D-1, BR-4 |
| I-104 | gap G-17 e G-57 -> componente workbranch open | step3 | S-040 | BR-4, Gap 8 |
| I-105 | gap G-17 -> componente workbranch open | step3 | S-040 | — |
| I-106 | gap G-17 -> componente workbranch open | step3 | S-058, S-039 | D-10 |
| I-107 | gap G-17 -> componente workbranch open | step3 | S-019, S-046, S-060, S-061, S-062 | D-1, BR-4 |
| I-108 | componente workbranch open (perfil: repository) | step4 | S-057 | — |
| I-109 | gap G-2 -> componente workbranch open | step3 | S-063 | Gap 2 |
| I-110 | gap G-2 -> componente workbranch open | step3 | S-038 | Gap 2 |
| I-111 | gap G-2 -> componente workbranch open | step3 | S-038, S-051 | Gap 2 |
| I-112 | gap G-2 -> componente workbranch open | step3 | S-040 | Gap 2 |
| I-113 | gap G-2 -> componente workbranch open | step3 | S-319 | Gap 2 |
| I-114 | gap G-2 e G-57 -> componente workbranch open | step3 | S-040, S-063 | Gap 2 |
| I-115 | perfil after_open | step4 | S-021 | Gap 7 |
| I-116 | perfil after_open | step4 | S-295 | Gap 7 |
| I-117 | perfil after_open | step4 | S-021 | Gap 7 |
| I-118 | perfil after_open | step4 | S-295 | Gap 7 |
| I-119 | perfil after_open | step4 | S-295 | Gap 7 |
| I-120 | perfil after_open | step4 | S-063 | Gap 7 |
| I-121 | gap G-1 -> componente workbranch open | step3 | S-296 | Gap 1 |
| I-122 | gap G-1 -> componente workbranch open | step3 | S-051, S-064 | Gap 1 |
| I-123 | gap G-19 -> componente workbranch open | step3 | S-051 | D-9 |
| I-124 | gap G-19 -> componente workbranch open | step3 | S-057, S-065 | D-9, BR-4 |
| I-125 | componente workbranch open | step4 | S-296 | — |
| I-126 | componente workbranch open (M) | step4 | S-296 | D-1 |
| I-127 | componente workbranch open (M) | step4 | S-053, S-050, S-039 | D-1 |
| I-128 | componente workbranch open | step4 | S-046, S-037 | — |
| I-129 | gap G-62 -> componente workbranch open (M) | step4 | S-298 | D-1 |
| I-130 | componente workbranch open (M) | step4 | S-066, S-037 | D-1 |
| I-131 | gap G-69 -> componente workbranch open (perfil: local_start) | step4 | S-067, S-298 | BR-3 |
| I-132 | gap G-19 e G-66 -> componente workbranch open | step3 | S-298 | D-9 |
| I-133 | gap G-67 e G-69 e G-90 -> componente workbranch open (perfil: programs.git_flow) | step4 | S-064, S-057, S-298 | D-3 |
| I-134 | componente workbranch open (P) | step4 | S-066, S-020 | D-3 |
| I-135 | componente workbranch open (novo: D-3) | step4 | S-058, S-066 | D-3 |
| I-136 | gap G-8 -> componente workbranch open | step3 | S-007, S-020, S-011 | Gap 8 |
| I-137 | gap G-102 -> componente workbranch open (M) | step4 | S-298 | D-1 |
| I-138 | componente workbranch open (M) | step4 | S-053, S-039, S-054 | D-1 |
| I-139 | componente workbranch open (M) | step4 | S-053, S-054 | D-1 |
| I-140 | componente workbranch open (M) | step4 | S-053, S-054 | D-1 |
| I-141 | componente workbranch open | step4 | S-046, S-037 | — |
| I-142 | componente workbranch open (M) | step4 | S-037, S-054, S-298 | D-1 |
| I-143 | componente workbranch open (M) | step4 | S-058, S-037 | D-1 |
| I-144 | gap G-57 -> componente workbranch open | step4 | S-040 | — |
| I-145 | gap G-92 -> componente workbranch open (novo: D-3) | step4 | S-037, S-292, S-416 | D-3, Gap 8 |
| I-146 | componente workbranch open (novo: D-3) | step4 | S-046, S-020 | D-3, Gap 8 |
| I-147 | gap G-74 -> componente workbranch open | step4 | S-043, S-044 | — |
| I-148 | gap G-18 -> componente workbranch open | step3 | S-297 | Gap 8 |
| I-149 | componente workbranch open | step4 | S-053, S-054 | — |
| I-150 | componente workbranch open | step4 | S-046, S-037 | — |
| I-151 | componente workbranch open | step4 | S-019, S-060 | — |
| I-152 | componente workbranch open | step4 | S-019, S-037 | — |
| I-153 | componente workbranch hook post-commit | step4 | S-015, S-016 | — |
| I-154 | componente workbranch hook post-merge | step4 | S-068, S-069 | — |
| I-155 | componente workbranch hook post-rewrite (M) | step4 | S-015, S-070 | D-4 |
| I-156 | componente workbranch hook pre-push (novo: BR-9) | step4 | S-013, S-018 | D-4, BR-9 |
| I-157 | componente workbranch hook pre-commit (novo: D-4) | step4 | S-019, S-020 | D-4 |
| I-158 | componente workbranch hook (novo: D-4) | step4 | S-037, S-289 | D-4 |
| I-159 | componente workbranch open | step4 | S-046, S-057, S-071 | — |
| I-160 | perfil after_open | step5 | S-072 | Gap 7 |
| I-161 | componente workbranch open (perfil: env_files) | step4 | S-046, S-063 | — |
| I-162 | componente workbranch open (perfil: language) | step4 | S-073 | D-10 |
| I-163 | componente workbranch open (perfil: language) | step4 | S-074 | D-10 |
| I-164 | componente workbranch open (perfil: language) | step4 | S-299 | D-10 |
| I-165 | componente workbranch open (perfil: language) | step4 | S-061 | D-10 |
| I-166 | componente workbranch open (perfil: language) | step4 | S-061 | D-10 |
| I-167 | componente workbranch open (perfil: language) | step4 | S-075 | D-10 |
| I-168 | componente workbranch open (perfil: language) | step4 | S-299 | D-10 |
| I-169 | componente workbranch run (P) | step4 | S-062 | BR-1 |
| I-170 | componente workbranch open (M) | step4 | S-046, S-037 | D-1, D-6 |
| I-171 | componente workbranch open (M) | step4 | S-053, S-054 | D-1 |
| I-172 | componente workbranch open (novo: D-10) | step4 | S-046, S-037 | D-10 |
| I-173 | perfil after_open (P) | step5 | S-007, S-011 | Gap 7 |
| I-174 | perfil after_open (perfil: data_root) | step5 | S-007, S-011, S-020 | Gap 7, BR-3 |
| I-175 | perfil after_open (união) | step5 | S-300 | Gap 7 |
| I-176 | perfil after_open | step5 | S-300 | Gap 7 |
| I-177 | perfil after_open | step5 | S-300 | Gap 7 |
| I-1402 | gap G-1 -> componente workbranch open | step3 | S-296 | Gap 1 |
| I-178 | componente workbranch start (M) | step4 | S-076, S-050, S-012 | D-10 |
| I-179 | componente workbranch open | step4 | S-050 | D-10 |
| I-180 | gap G-17 -> componente workbranch open | step3 | S-076, S-050 | D-10 |
| I-181 | componente workbranch open (M) | step4 | S-076, S-050 | D-10 |
| I-182 | componente workbranch open (M) | step4 | S-049, S-050 | D-10 |
| I-183 | gap G-15 -> componente workbranch open | step3 | S-050, S-301 | D-10 |
| I-184 | gap G-76 -> componente workbranch start (perfil: data_root) | step4 | S-301 | D-10 |
| I-185 | componente workbranch start | step4 | S-049 | D-10 |
| I-186 | componente workbranch start (M) | step4 | S-049 | D-10 |
| I-187 | componente workbranch start (M) | step4 | S-049 | D-10 |
| I-188 | componente workbranch start (M) | step4 | S-049, S-055, S-077 | D-10 |
| I-189 | gap G-20 -> componente workbranch start | step3 | S-078 | BR-4 |
| I-190 | gap G-20 e G-103 -> componente workbranch start | step3 | S-079 | BR-4, D-8 |
| I-191 | gap G-20 -> componente workbranch start | step3 | S-078 | BR-4 |
| I-192 | gap G-20 -> componente workbranch start | step3 | S-080 | BR-4 |
| I-193 | componente workbranch open (M) | step4 | S-301 | D-1, D-10 |
| I-194 | componente workbranch start | step4 | S-049 | D-10 |
| I-195 | componente workbranch start | step4 | S-301 | D-10 |
| I-196 | componente workbranch open (M) | step4 | S-049, S-050 | D-10 |
| I-197 | componente workbranch open (novo: D-10) | step4 | S-049, S-050 | D-10 |
| I-198 | componente workbranch open (P) | step4 | S-049, S-050 | D-10 |
| I-199 | gap G-20 -> componente workbranch start | step3 | S-081, S-080 | BR-4 |
| I-200 | componente workbranch start (M) | step4 | S-076, S-012 | D-10 |
| I-201 | componente workbranch start (M) | step4 | S-055, S-056 | D-10 |
| I-202 | fora: D-10 | step4 | S-082 | D-10 |
| I-203 | gap G-73 -> componente workbranch start | step4 | S-076 | D-10 |
| I-204 | gap G-21 -> componente workbranch start | step3 | S-083 | BR-4 |
| I-205 | gap G-3 -> componente workbranch open | step3 | S-033 | Gap 3 |
| I-206 | perfil after_open (novo: D-10) | step4 | S-053 | Gap 7, D-10 |
| I-207 | componente workbranch open (perfil: data_root) | step4 | S-076, S-050 | BR-3 |
| I-208 | gap G-104 -> componente workbranch open (novo: D-10) | step4 | S-076, S-012 | D-10 |
| I-209 | componente workbranch start (M) | step4 | S-049, S-048 | D-10 |
| I-210 | gap G-1 e G-56 -> componente workbranch run | step3 | S-084, S-062, S-002 | Gap 1 |
| I-211 | componente workbranch run | step4 | S-302 | — |
| I-212 | componente workbranch run | step4 | S-302 | — |
| I-213 | componente workbranch run | step4 | S-084, S-062 | — |
| I-214 | componente workbranch run | step4 | S-042, S-085 | — |
| I-215 | componente workbranch run | step4 | S-302 | — |
| I-216 | componente workbranch run | step4 | S-084, S-062 | — |
| I-217 | gap G-1 -> componente workbranch run | step3 | S-042, S-085 | Gap 1, D-10 |
| I-218 | componente workbranch run (novo: D-10) | step4 | S-042, S-085 | D-10 |
| I-219 | fora: D-7 | step4 | S-086, S-087 | D-7 |
| I-220 | fora: D-7 | step4 | S-088, S-087 | D-7 |
| I-221 | fora: D-7 | step4 | S-086 | D-7 |
| I-222 | fora: D-7; gap G-71 -> componente workbranch | step4 | S-088 | D-7 |
| I-223 | fora: D-7 | step4 | S-086, S-087 | D-7 |
| I-224 | fora: D-7 | step4 | S-086, S-088 | D-7 |
| I-225 | fora: D-7 | step4 | S-086 | D-7 |
| I-226 | componente shell-line (via o juiz de lugar de workbranch run); gap G-95 -> componente shell-line | step4 | S-085 | D-7 |
| I-227 | componente shell-line (via o juiz de lugar de workbranch run); gap G-71 -> componente workbranch; gap G-95 -> componente shell-line | step4 | S-085 | D-7 |
| I-228 | fora: BR-9 (step6) | step6 | S-089 | BR-9 |
| I-229 | componente workbranch run (novo: D-7) | step4 | S-086 | D-7 |
| I-230 | fora: BR-9 (step6) | step6 | S-087 | BR-9 |
| I-231 | componente publication prove (novo: O-5) | step5 | S-090, S-005, S-091 | O-5 |
| I-232 | componente workbranch run | step4 | S-071 | — |
| I-233 | componente workbranch run | step4 | S-042, S-087 | — |
| I-234 | componente workbranch run (perfil: programs.run_record) | step4 | S-042, S-087 | BR-3 |
| I-235 | componente workbranch run (P) | step4 | S-084, S-062 | D-3 |
| I-236 | componente run-record run (via workbranch run); gap G-99 -> componente workbranch | step4 | S-084, S-062 | — |
| I-237 | componente workbranch run | step4 | S-071 | — |
| I-1403 | componente workbranch run | step4 | S-084, S-302 | — |
| I-238 | gap G-15 -> componente workbranch status | step3 | S-092, S-291 | D-10 |
| I-239 | aiwp-cmds.sh usage por comando | step4 | S-287 | D-1 |
| I-240 | gap G-22 -> componente workbranch status | step3 | S-047, S-048 | BR-4 |
| I-241 | componente workbranch status (M) | step4 | S-303 | D-1 |
| I-242 | componente workbranch status | step4 | S-303 | D-1 |
| I-243 | gap G-22 -> componente workbranch status | step3 | S-042, S-043, S-092 | BR-4 |
| I-244 | componente workbranch status (P) | step4 | S-042, S-092 | D-3 |
| I-245 | componente workbranch status | step4 | S-013, S-092 | — |
| I-246 | componente workbranch status | step4 | S-042, S-092 | — |
| I-247 | gap G-22 -> componente workbranch status | step3 | S-043 | BR-4 |
| I-248 | gap G-22 -> componente workbranch status | step3 | S-303 | BR-4 |
| I-249 | gap G-44 -> componente workbranch status (M; perfil: publication.session_commit) | step3 | S-009 | O-5 |
| I-250 | perfil status (união) | step4 | S-093, S-094 | Gap 7 |
| I-251 | perfil status | step4 | S-095 | Gap 7 |
| I-252 | gap G-22 -> componente workbranch status | step3 | S-047, S-092 | D-10 |
| I-253 | perfil status | step4 | S-096 | Gap 7 |
| I-254 | componente workbranch status (novo: D-10) | step4 | S-047, S-048 | D-10 |
| I-255 | componente workbranch status | step4 | S-047, S-048 | — |
| I-256 | gap G-22 -> componente workbranch status | step3 | S-093, S-094 | BR-4 |
| I-257 | gap G-23 -> componente workbranch index | step3 | S-027, S-028 | BR-3 |
| I-258 | gap G-23 -> componente workbranch index | step3 | S-027, S-028 | — |
| I-259 | gap G-1 e G-55 -> componente workbranch push | step3 | S-002, S-305 | Gap 1, BR-9 |
| I-260 | componente workbranch push (M) | step4 | S-089, S-014, S-305 | D-1, BR-9 |
| I-261 | componente workbranch push (novo: BR-1) | step4 | S-014, S-305 | BR-1 |
| I-262 | gap G-70 e G-77 -> componente workbranch push | step4 | S-292 | — |
| I-263 | componente workbranch push (novo: D-3) | step4 | S-097, S-293 | D-3, D-11 |
| I-264 | componente workbranch push | step4 | S-014, S-305 | — |
| I-265 | componente workbranch push (M) | step4 | S-015, S-098, S-089 | D-6 |
| I-266 | componente workbranch push (M) | step4 | S-098 | D-6 |
| I-267 | fora: BR-9 (step6) | step6 | S-097 | BR-9 |
| I-268 | fora: BR-9 (step6) | step6 | S-099 | BR-9 |
| I-269 | fora: BR-9 (step6) | step6 | S-100 | BR-9 |
| I-270 | componente workbranch push (M) | step4 | S-015, S-016 | D-6 |
| I-271 | gap G-85 -> componente workbranch push | step4 | S-067, S-014 | — |
| I-272 | gap G-93 -> componente workbranch push (novo: D-3) | step4 | S-015, S-016, S-416 | D-3 |
| I-273 | componente workbranch push | step4 | S-015, S-013, S-016, S-014 | — |
| I-274 | gap G-55 -> componente workbranch push (M) | step4 | S-013, S-101 | D-1 |
| I-275 | componente workbranch push | step4 | S-013, S-014 | — |
| I-276 | aiwp-cmds.sh close (--discard e --start-over levados a discard e start-over) | step4 | S-102, S-103 | um-comando |
| I-277 | aiwp-cmds.sh usage por comando | step4 | S-287 | D-1 |
| I-278 | gap G-15 -> componente workbranch close | step3 | S-103, S-291 | D-2 |
| I-279 | aiwp-cmds.sh close | step4 | S-102, S-104 | — |
| I-280 | componente workbranch close | step4 | S-103, S-306 | — |
| I-281 | componente workbranch discard (P) | step4 | S-105, S-106 | D-10 |
| I-282 | gap G-24 -> componente workbranch close | step3 | S-105, S-103, S-107 | BR-4 |
| I-283 | gap G-24 -> componente workbranch close | step3 | S-105, S-108, S-103 | BR-4, Gap 1 |
| I-284 | componente workbranch close | step4 | S-308 | dono (2026-12-22) |
| I-285 | componente workbranch close | step4 | S-105, S-103 | — |
| I-286 | componente workbranch close | step4 | S-108, S-103 | — |
| I-287 | componente workbranch close | step4 | S-108, S-109, S-103 | — |
| I-288 | componente workbranch close (M) | step4 | S-105, S-103 | D-1 |
| I-289 | gap G-44 e G-96 -> componente workbranch close (M; perfil: publication.session_commit) | step3 | S-009 | O-5 |
| I-290 | componente workbranch close (novo: D-10) | step4 | S-105, S-103 | D-10 |
| I-291 | componente workbranch discard (M) | step4 | S-102, S-110 | D-1, D-10 |
| I-292 | componente workbranch discard (M) | step4 | S-102 | D-10 |
| I-293 | componente workbranch discard | step4 | S-111 | — |
| I-294 | componente workbranch discard (novo: D-10) | step4 | S-111, S-306 | D-10 |
| I-295 | componente workbranch discard (novo: D-10) | step4 | S-102, S-112, S-110 | D-10 |
| I-296 | gap G-104 -> componente workbranch discard (novo: D-10) | step4 | S-102, S-110 | D-10 |
| I-297 | gap G-6 e G-97 -> componente workbranch start-over | step3 | S-113, S-104 | Gap 6, D-1 |
| I-298 | gap G-6 -> componente workbranch start-over | step3 | S-113, S-114 | Gap 6 |
| I-299 | gap G-6 -> componente workbranch start-over | step3 | S-307 | Gap 6 |
| I-300 | gap G-6 -> componente workbranch start-over | step3 | S-307 | Gap 6 |
| I-301 | gap G-6 -> componente workbranch start-over | step3 | S-307 | Gap 6 |
| I-302 | gap G-6 -> componente workbranch start-over | step3 | S-115, S-307 | Gap 6 |
| I-303 | gap G-6 -> componente workbranch start-over | step3 | S-113, S-104 | Gap 6 |
| I-304 | gap G-6 -> componente workbranch start-over | step3 | S-113, S-114 | Gap 6 |
| I-305 | perfil before_close (união) | step4 | S-116, S-094 | Gap 7 |
| I-306 | perfil before_close (união) | step4 | S-308 | Gap 7 |
| I-307 | perfil before_close | step4 | S-095 | Gap 7 |
| I-308 | componente workbranch close (M) | step4 | S-117, S-118, S-119, S-306 | D-1 |
| I-309 | componente workbranch close (M) | step4 | S-105, S-106, S-104 | D-1 |
| I-310 | gap G-47 -> componente workbranch close (além de G-6) | step4 | S-107, S-117, S-203 | Gap 6 |
| I-311 | componente workbranch discard | step4 | S-105, S-102, S-106, S-110 | — |
| I-312 | gap G-6 e G-105 -> componente workbranch start-over | step3 | S-113, S-104 | Gap 6, BR-3 |
| I-313 | gap G-6 -> componente workbranch start-over | step3 | S-113, S-104 | Gap 6 |
| I-314 | gap G-24 -> componente workbranch close | step3 | S-047, S-120 | BR-4 |
| I-315 | componente workbranch close | step4 | S-105, S-103 | — |
| I-1451 | aiwp-cmds.sh bugfix down (o laço tudo ou nada de workbranch `--dry-run close` e as linhas `close:`; sem comando interno) | step5 | S-409, S-203 | D-10 |
| I-1452 | gap G-52 -> componente workbranch close (M: vale só com a branch ainda no commit gravado) | step5 | S-216, S-413 | D-10 |
| I-316 | perfil commands.up | step4 | S-003, S-121, S-122, S-123 | Gap 7, um-comando |
| I-317 | script do lado P aiwp-stack.sh (união) | step4 | S-122, S-320 | Gap 7 |
| I-318 | script do lado M caw-publish.sh | step4 | S-321 | — |
| I-319 | script do lado P aiwp-stack.sh | step4 | S-124 | — |
| I-320 | script do lado P aiwp-stack.sh (união) | step4 | S-124, S-122 | Gap 1 |
| I-321 | script do lado P aiwp-stack.sh (perfil: works) | step4 | S-122, S-320 | Gap 2, D-2 |
| I-322 | script do lado P aiwp-stack.sh | step4 | S-124 | — |
| I-323 | script do lado P aiwp-stack.sh | step4 | S-124 | — |
| I-324 | script do lado P aiwp-stack.sh | step4 | S-320 | — |
| I-325 | script do lado P aiwp-stack.sh | step4 | S-320 | — |
| I-326 | script do lado P aiwp-stack.sh | step4 | S-125 | — |
| I-327 | script do lado P aiwp-stack.sh (união) | step4 | S-003, S-126, S-122 | BR-3 |
| I-328 | script do lado P aiwp-stack.sh | step4 | S-126 | — |
| I-329 | script do lado P aiwp-stack.sh (união) | step4 | S-003, S-122 | BR-3 |
| I-330 | script do lado P aiwp-stack.sh (união) | step4 | S-003, S-122 | BR-3 |
| I-331 | script do lado P aiwp-stack.sh (união) | step4 | S-003, S-122 | BR-3, D-2 |
| I-332 | script do lado M caw-publish.sh | step4 | S-323 | — |
| I-333 | script do lado M caw-publish.sh | step4 | S-122 | D-2 |
| I-334 | script do lado M caw-publish.sh | step4 | S-122 | — |
| I-335 | script do lado P aiwp-stack.sh (união) | step4 | S-123, S-322 | BR-3, D-2 |
| I-336 | script do lado M caw-publish.sh | step4 | S-122 | — |
| I-337 | script do lado M caw-publish.sh | step4 | S-122 | — |
| I-338 | script do lado M caw-publish.sh | step4 | S-122 | — |
| I-339 | script do lado P aiwp-stack.sh | step4 | S-003, S-124, S-127, S-122, S-123 | — |
| I-340 | script do lado P aiwp-stack.sh | step4 | S-124, S-321 | — |
| I-341 | script do lado P aiwp-stack.sh (união) | step4 | S-003, S-321 | BR-3 |
| I-342 | script do lado P aiwp-stack.sh | step4 | S-126 | — |
| I-343 | script do lado P aiwp-stack.sh | step4 | S-128 | — |
| I-344 | script do lado M caw-publish.sh (união) | step4 | S-003, S-122 | Gap 7 |
| I-345 | perfil commands.up (união) | step4 | S-129, S-324 | um-comando |
| I-1404 | script do lado P aiwp-stack.sh | step4 | S-322 | — |
| I-346 | perfil commands.down | step4 | S-004, S-005 | O-4 |
| I-347 | script do lado P aiwp-stack.sh | step4 | S-325 | — |
| I-348 | script do lado P aiwp-stack.sh | step4 | S-004 | — |
| I-349 | script do lado P aiwp-stack.sh | step4 | S-325 | — |
| I-350 | script do lado P aiwp-stack.sh | step4 | S-325 | — |
| I-351 | script do lado P aiwp-stack.sh | step4 | S-004 | — |
| I-352 | script do lado P aiwp-stack.sh | step4 | S-004 | — |
| I-353 | perfil commands.down | step4 | S-129 | — |
| I-354 | perfil commands.deploy | step4 | S-130 | Gap 7 |
| I-355 | script do lado P aiwp-stack.sh | step4 | S-131 | — |
| I-356 | script do lado P aiwp-stack.sh | step4 | S-132 | — |
| I-357 | script do lado P aiwp-stack.sh | step4 | S-326 | — |
| I-358 | script do lado P aiwp-stack.sh | step4 | S-131 | — |
| I-359 | script do lado P aiwp-stack.sh | step4 | S-326 | — |
| I-360 | script do lado P aiwp-stack.sh | step4 | S-326 | — |
| I-361 | script do lado P aiwp-stack.sh | step4 | S-125 | — |
| I-362 | script do lado P aiwp-stack.sh | step4 | S-130 | — |
| I-363 | script do lado P aiwp-stack.sh | step4 | S-327 | — |
| I-364 | script do lado P aiwp-stack.sh | step4 | S-131 | — |
| I-365 | script do lado P aiwp-stack.sh | step4 | S-131 | — |
| I-366 | script do lado P aiwp-stack.sh | step4 | S-131 | — |
| I-367 | script do lado P aiwp-stack.sh | step4 | S-130 | — |
| I-368 | script do lado P aiwp-stack.sh | step4 | S-132 | — |
| I-369 | script do lado P aiwp-stack.sh | step4 | S-133 | — |
| I-370 | script do lado P aiwp-stack.sh | step4 | S-327 | — |
| I-371 | script do lado P aiwp-stack.sh | step4 | S-132 | — |
| I-372 | script do lado P aiwp-stack.sh | step4 | S-132 | — |
| I-373 | script do lado P aiwp-stack.sh | step4 | S-327 | — |
| I-374 | script do lado P aiwp-stack.sh | step4 | S-327 | — |
| I-375 | script do lado P aiwp-stack.sh | step4 | S-132 | — |
| I-376 | script do lado P aiwp-stack.sh | step4 | S-132 | — |
| I-377 | script do lado P aiwp-stack.sh | step4 | S-133 | — |
| I-378 | script do lado P aiwp-stack.sh | step4 | S-130 | — |
| I-379 | script do lado P aiwp-stack.sh | step4 | S-132 | — |
| I-380 | script do lado P aiwp-stack.sh | step4 | S-327 | — |
| I-381 | script do lado P aiwp-stack.sh | step4 | S-130 | — |
| I-382 | script do lado P aiwp-stack.sh | step4 | S-130 | — |
| I-383 | script do lado P aiwp-stack.sh | step4 | S-128 | — |
| I-384 | script do lado P aiwp-stack.sh | step4 | S-130, S-128 | — |
| I-385 | script do lado P aiwp-stack.sh | step4 | S-132 | — |
| I-386 | script do lado P aiwp-stack.sh | step4 | S-128 | — |
| I-387 | script do lado P aiwp-stack.sh | step4 | S-327 | — |
| I-388 | script do lado P aiwp-stack.sh | step4 | S-130, S-132 | — |
| I-1405 | script do lado P aiwp-stack.sh | step4 | S-326 | — |
| I-1406 | perfil commands.deploy | step4 | S-134, S-135 | — |
| I-389 | perfil commands.rollback | step4 | S-136 | Gap 7 |
| I-390 | script do lado P aiwp-stack.sh | step4 | S-328 | — |
| I-391 | script do lado P aiwp-stack.sh | step4 | S-136 | — |
| I-392 | script do lado P aiwp-stack.sh | step4 | S-328 | — |
| I-393 | script do lado P aiwp-stack.sh | step4 | S-328 | — |
| I-394 | script do lado P aiwp-stack.sh | step4 | S-125 | — |
| I-395 | script do lado P aiwp-stack.sh | step4 | S-136 | — |
| I-396 | script do lado P aiwp-stack.sh | step4 | S-136 | — |
| I-397 | script do lado P aiwp-stack.sh | step4 | S-136 | — |
| I-398 | script do lado P aiwp-stack.sh | step4 | S-328 | — |
| I-399 | script do lado P aiwp-stack.sh | step4 | S-136 | — |
| I-400 | perfil commands.playground | step4 | S-001, S-137 | Gap 7 |
| I-401 | script do lado P aiwp-stack.sh | step4 | S-329 | — |
| I-402 | script do lado P aiwp-stack.sh | step4 | S-137 | — |
| I-403 | script do lado P aiwp-stack.sh | step4 | S-137 | — |
| I-404 | script do lado P aiwp-stack.sh | step4 | S-096 | — |
| I-405 | script do lado P aiwp-stack.sh | step4 | S-096 | — |
| I-406 | script do lado P aiwp-stack.sh | step4 | S-137 | — |
| I-407 | script do lado P aiwp-stack.sh | step4 | S-096 | — |
| I-408 | script do lado P aiwp-stack.sh | step4 | S-096 | — |
| I-409 | script do lado P aiwp-stack.sh | step4 | S-137 | — |
| I-410 | script do lado P aiwp-stack.sh | step4 | S-137 | — |
| I-411 | script do lado P aiwp-stack.sh | step4 | S-137 | — |
| I-412 | script do lado P aiwp-stack.sh | step4 | S-095, S-096 | — |
| I-413 | script do lado P aiwp-stack.sh | step4 | S-137, S-025 | — |
| I-414 | script do lado P aiwp-stack.sh | step4 | S-137, S-096 | — |
| I-415 | script do lado P aiwp-stack.sh | step4 | S-095, S-025 | — |
| I-416 | script do lado P aiwp-stack.sh | step4 | S-095 | — |
| I-417 | perfil status | step4 | S-095, S-096 | Gap 7 |
| I-418 | perfil before_close | step4 | S-095 | Gap 7 |
| I-1407 | script do lado P aiwp-stack.sh | step4 | S-329 | — |
| I-419 | perfil programs.agent_copy (perfil: scripts) | step4 | S-116, S-094 | scripts, D-2 |
| I-420 | script do lado P aiwp-stack.sh (união) | step4 | S-003, S-122 | BR-3 |
| I-421 | script do lado P aiwp-stack.sh (união) | step4 | S-093, S-094 | BR-3 |
| I-422 | script do lado P aiwp-stack.sh | step4 | S-003, S-122 | — |
| I-423 | script do lado P aiwp-stack.sh | step4 | S-126 | — |
| I-424 | perfil status | step4 | S-093, S-094 | Gap 7 |
| I-425 | perfil status (união) | step4 | S-093, S-094 | Gap 7, BR-3 |
| I-426 | perfil status (união) | step4 | S-093, S-094 | Gap 7 |
| I-427 | perfil status | step4 | S-093, S-094 | Gap 7 |
| I-428 | perfil status | step4 | S-093, S-094 | Gap 7 |
| I-429 | perfil status | step4 | S-330 | Gap 7 |
| I-430 | perfil status | step4 | S-093, S-121, S-094, S-123 | Gap 7 |
| I-431 | perfil status (união) | step4 | S-093, S-094 | Gap 7, O-5 |
| I-432 | perfil before_close (união) | step4 | S-116, S-094 | Gap 7 |
| I-433 | perfil before_close; gap G-72 -> componente workbranch | step4 | S-330 | Gap 7 |
| I-434 | perfil before_close (união) | step4 | S-330 | Gap 7 |
| I-435 | perfil before_close | step4 | S-116, S-138, S-094, S-123 | Gap 7 |
| I-436 | perfil before_close (M) | step4 | S-116, S-094 | Gap 7 |
| I-437 | perfil before_close | step4 | S-003, S-094 | Gap 7 |
| I-438 | gap G-24 -> componente workbranch close (união) | step3 | S-003, S-094 | BR-4, D-9 |
| I-439 | perfil commands.`_destroy-copies` | step4 | S-025 | Gap 7 |
| I-440 | script do lado P aiwp-stack.sh | step4 | S-331 | — |
| I-441 | script do lado P aiwp-stack.sh | step4 | S-025 | — |
| I-442 | script do lado P aiwp-stack.sh | step4 | S-025 | — |
| I-443 | script do lado P aiwp-stack.sh | step4 | S-331 | — |
| I-444 | script do lado P aiwp-gate.sh | step4 | S-025 | — |
| I-445 | script do lado P aiwp-stack.sh | step4 | S-124, S-131 | — |
| I-446 | script do lado P aiwp-stack.sh | step4 | S-125 | — |
| I-447 | script do lado P aiwp-stack.sh | step4 | S-125 | — |
| I-448 | script do lado P aiwp-stack.sh | step4 | S-125 | — |
| I-449 | script do lado P aiwp-stack.sh | step4 | S-128 | — |
| I-450 | script do lado P aiwp-stack.sh | step4 | S-128 | — |
| I-451 | script do lado P aiwp-stack.sh | step4 | S-322 | — |
| I-452 | script do lado P aiwp-stack.sh | step4 | S-131, S-136 | — |
| I-453 | script do lado P aiwp-stack.sh | step4 | S-137 | — |
| I-454 | script do lado P aiwp-stack.sh | step4 | S-137 | — |
| I-455 | script do lado P aiwp-stack.sh | step4 | S-130 | — |
| I-456 | script do lado P aiwp-stack.sh | step4 | S-130 | — |
| I-457 | script do lado P aiwp-stack.sh | step4 | S-130 | — |
| I-458 | script do lado P aiwp-stack.sh | step4 | S-130 | — |
| I-459 | script do lado P aiwp-stack.sh | step4 | S-130 | — |
| I-460 | script do lado P aiwp-stack.sh | step4 | S-133 | — |
| I-461 | script do lado P aiwp-stack.sh | step4 | S-128 | — |
| I-462 | script do lado P aiwp-stack.sh | step4 | S-125 | — |
| I-463 | gap G-1 -> componente workbranch merged (novo: Gap 1, O-3) | step3 | S-139, S-140 | Gap 1, O-3 |
| I-464 | aiwp-cmds.sh usage | step4 | S-332 | um-comando |
| I-465 | gap G-27 -> componente workbranch merged (M) | step3 | S-332 | D-1 |
| I-466 | aiwp-cmds.sh usage (novo: Gap 1) | step4 | S-332 | Gap 1, O-3 |
| I-467 | componente workbranch merged (novo: O-3) | step4 | S-140, S-332 | O-3 |
| I-468 | gap G-1 -> componente workbranch merged (união) | step3 | S-332 | Gap 1, Gap 2 |
| I-469 | gap G-8 e G-91 -> componente workbranch merged (perfil: record branch.<name>.*) | step3 | S-333 | Gap 8 |
| I-470 | gap G-27 -> componente workbranch merged | step3 | S-333 | — |
| I-471 | gap G-27 -> componente workbranch merged (perfil: wording) | step3 | S-139, S-333 | BR-3 |
| I-472 | fora: O-3 | step4 | S-140 | O-3 |
| I-473 | gap G-28 e G-76 -> componente workbranch merged (união) | step3 | S-139, S-140 | D-10 |
| I-474 | gap G-3 e G-100 -> componente workbranch merged (perfil: data_root, wording) | step3 | S-141, S-142 | Gap 3, BR-3 |
| I-475 | script do lado P aiwp-gate.sh | step4 | S-143 | — |
| I-476 | gap G-27 -> componente workbranch merged (união) | step3 | S-143, S-144 | BR-4 |
| I-477 | gap G-27 -> componente workbranch merged | step3 | S-143 | BR-4 |
| I-478 | gap G-2 -> componente workbranch merged (perfil: bases) | step3 | S-143, S-144 | Gap 2, BR-3 |
| I-479 | gap G-27 -> componente workbranch merged (perfil: data_root) | step3 | S-333 | BR-3, D-10 |
| I-480 | componente workbranch merged (M) | step4 | S-140, S-333 | D-1 |
| I-481 | gap G-64 -> componente workbranch merged | step4 | S-143, S-333 | — |
| I-482 | gap G-91 -> componente workbranch merged (M) | step4 | S-333 | D-1 |
| I-483 | gap G-27 e G-65 e G-83 -> componente workbranch merged (perfil: data_root) | step3 | S-139, S-334 | BR-3 |
| I-484 | gap G-31 -> componente workbranch merged (perfil: data_root) | step3 | S-143, S-144 | BR-3, D-9 |
| I-485 | gap G-84 e G-101 -> componente workbranch merged (M) | step4 | S-334 | D-1 |
| I-486 | gap G-20 -> componente workbranch merged | step3 | S-143 | D-8, BR-4 |
| I-487 | componente workbranch merged | step4 | S-144 | — |
| I-488 | componente workbranch merged | step4 | S-143, S-144 | — |
| I-489 | componente workbranch merged (M) | step4 | S-334 | D-1 |
| I-490 | componente workbranch merged (M) | step4 | S-334 | D-1 |
| I-491 | gap G-27 -> componente workbranch merged (união) | step3 | S-143, S-144 | BR-4 |
| I-492 | gap G-73 -> componente workbranch merged | step4 | S-334 | — |
| I-493 | componente workbranch merged (perfil: data_root) | step4 | S-143, S-144 | BR-3, BR-1 |
| I-494 | gap G-81 -> componente workbranch merged (M) | step4 | S-143, S-083, S-334 | D-10, Gap 8 |
| I-495 | gap G-65 e G-77 -> componente workbranch merged (M) | step4 | S-139, S-334 | D-1 |
| I-496 | gap G-102 -> componente workbranch merged | step4 | S-334 | — |
| I-497 | gap G-104 -> componente workbranch merged (novo: BR-1) | step4 | S-143, S-144, S-140 | BR-1 |
| I-498 | componente workbranch merged (perfil: data_root) | step4 | S-143, S-144, S-140 | BR-3, D-10 |
| I-499 | gap G-8 -> componente workbranch transition.commit | step3 | S-083 | Gap 8, BR-4 |
| I-500 | componente workbranch index (perfil: index_args) | step4 | S-034, S-035 | BR-3 |
| I-501 | componente workbranch index | step4 | S-034, S-335 | — |
| I-502 | gap G-29 -> componente index status (perfil: index_args) | step3 | S-027, S-028 | BR-1, BR-3 |
| I-503 | gap G-23 -> componente workbranch index | step3 | S-027, S-028 | BR-1 |
| I-504 | perfil language | step4 | S-027, S-028 | — |
| I-505 | gap G-23 -> componente workbranch index (perfil: programs.session_names) | step3 | S-027, S-028 | BR-3 |
| I-506 | gap G-29 -> componente index status | step3 | S-027, S-028 | BR-1 |
| I-507 | gap G-3 e G-53 -> componente workbranch index (perfil: data_root) | step3 | S-029, S-145, S-335 | Gap 3, BR-3 |
| I-508 | gap G-3 e G-53 -> componente workbranch index | step3 | S-029 | Gap 3 |
| I-509 | gap G-3 -> componente workbranch index | step3 | S-335 | Gap 3 |
| I-510 | gap G-3 e G-53 -> componente workbranch index | step3 | S-029 | Gap 3 |
| I-511 | gap G-3 e G-53 -> componente workbranch index | step3 | S-029 | Gap 3 |
| I-512 | gap G-3 e G-60 -> componente workbranch index (perfil: data_root) | step3 | S-030, S-335 | Gap 3, BR-3 |
| I-513 | gap G-3 e G-60 -> componente workbranch index | step3 | S-335 | Gap 3 |
| I-514 | gap G-20 e G-60 -> componente workbranch index | step3 | S-030 | D-8, BR-4 |
| I-515 | gap G-3 e G-60 -> componente workbranch index | step3 | S-030 | Gap 3 |
| I-516 | gap G-26 -> componente workbranch repair | step3 | S-031, S-032 | — |
| I-517 | gap G-3 -> componente workbranch index (perfil: data_root) | step3 | S-335 | Gap 3, BR-3 |
| I-518 | gap G-28 -> componente workbranch index | step3 | S-031, S-030 | — |
| I-519 | gap G-29 -> componente index repairs (perfil: index_args) | step3 | S-031, S-032 | BR-1, BR-3 |
| I-520 | componente workbranch index | step4 | S-056, S-335 | — |
| I-521 | perfil index_args (união) | step4 | S-335 | BR-3 |
| I-522 | gap G-3 -> componente workbranch step (união) | step3 | S-146, S-147 | Gap 3, Gap 1 |
| I-523 | gap G-3 -> componente workbranch step | step3 | S-336 | Gap 3 |
| I-524 | gap G-3 -> componente workbranch step | step3 | S-147, S-336 | Gap 3 |
| I-525 | gap G-3 -> componente workbranch step (M) | step3 | S-147, S-336 | Gap 3, D-1 |
| I-526 | gap G-3 -> componente workbranch step (novo: Gap 1) | step3 | S-146, S-336 | Gap 3, Gap 1 |
| I-527 | gap G-3 -> componente workbranch step | step3 | S-337 | Gap 3 |
| I-528 | gap G-3 e G-106 -> componente workbranch step (união) | step3 | S-336 | Gap 3 |
| I-529 | gap G-3 -> componente workbranch step (perfil: data_root) | step3 | S-148, S-142 | Gap 3, BR-3 |
| I-530 | gap G-3 -> componente workbranch step (perfil: data_root) | step3 | S-337 | Gap 3, BR-3 |
| I-531 | gap G-3 -> componente workbranch step (novo: BR-3) | step3 | S-146, S-147 | Gap 3, BR-3 |
| I-532 | gap G-3 -> componente workbranch step (perfil: wording) | step3 | S-142, S-337 | Gap 3, BR-3 |
| I-533 | gap G-3 -> componente workbranch step | step3 | S-148, S-142 | Gap 3 |
| I-534 | gap G-3 e G-106 -> componente workbranch step (união) | step3 | S-149, S-146, S-150 | Gap 3, Gap 8 |
| I-535 | gap G-3 -> componente workbranch step (P) | step3 | S-337 | Gap 3, Gap 8 |
| I-536 | gap G-3 -> componente workbranch step (união) | step3 | S-338 | Gap 3 |
| I-537 | gap G-3 -> componente workbranch step (P) | step3 | S-148, S-142 | Gap 3, Gap 1 |
| I-538 | gap G-3 -> componente workbranch step (P) | step3 | S-148, S-142 | Gap 3, Gap 1 |
| I-539 | gap G-3 -> componente workbranch step (P) | step3 | S-149, S-150 | Gap 3, Gap 1 |
| I-540 | gap G-3 e G-106 -> componente workbranch step (P) | step3 | S-338 | Gap 3, Gap 1 |
| I-541 | gap G-3 -> componente workbranch step (perfil: data_root, bases) | step3 | S-148, S-142 | Gap 3, Gap 2, BR-3 |
| I-542 | gap G-3 -> componente workbranch step (união) | step3 | S-336 | Gap 3, Gap 1 |
| I-543 | gap G-3 e G-106 -> componente workbranch step (união) | step3 | S-146, S-147 | Gap 3, Gap 1 |
| I-544 | gap G-3 -> componente workbranch step (perfil: usage) | step3 | S-146, S-147 | Gap 3, BR-3 |
| I-545 | gap G-3 -> componente workbranch step (perfil: usage) | step3 | S-146, S-337 | Gap 3, BR-3 |
| I-546 | gap G-3 -> componente workbranch step (P) | step3 | S-146, S-337 | Gap 3, Gap 1 |
| I-547 | gap G-3 -> componente workbranch step (perfil: data_root) | step3 | S-148, S-142 | Gap 3, BR-3 |
| I-548 | gap G-3 -> componente workbranch step (perfil: data_root) | step3 | S-148, S-142 | Gap 3, BR-3 |
| I-549 | gap G-3 -> componente workbranch step (perfil: data_root) | step3 | S-029, S-142 | Gap 3, BR-3 |
| I-550 | gap G-3 -> componente workbranch step | step3 | S-029, S-142 | Gap 3 |
| I-551 | gap G-3 -> componente workbranch step (perfil: data_root) | step3 | S-029, S-142 | Gap 3, BR-3 |
| I-552 | gap G-3 -> componente workbranch step (união) | step3 | S-146, S-336 | Gap 3, Gap 1 |
| I-553 | gap G-3 e G-106 -> componente workbranch step (P) | step3 | S-337 | Gap 3, Gap 8 |
| I-554 | gap G-3 -> componente workbranch step (perfil: programs.step_range) | step3 | S-338 | Gap 3, scripts |
| I-555 | gap G-3 e G-106 -> componente workbranch step (união) | step3 | S-338 | Gap 3 |
| I-556 | gap G-3 -> componente workbranch step (perfil: data_root) | step3 | S-148, S-149, S-142, S-150 | Gap 3, BR-3 |
| I-557 | gap G-3 -> componente workbranch step (perfil: data_root) | step3 | S-337 | Gap 3, BR-3 |
| I-1408 | gap G-3 -> componente workbranch step (P) | step3 | S-336 | Gap 3, D-9 |
| I-558 | gap G-5 -> componente workbranch drop (P) | step3 | S-151, S-152 | Gap 5, D-10 |
| I-559 | aiwp-cmds.sh usage | step4 | S-339 | um-comando |
| I-560 | gap G-5 -> componente workbranch drop (P) | step3 | S-151, S-152 | Gap 5, D-10 |
| I-561 | aiwp-cmds.sh usage (P) | step4 | S-153, S-056 | Gap 5 |
| I-562 | gap G-28 -> componente workbranch drop (M) | step3 | S-151, S-152 | Gap 5, D-1 |
| I-563 | gap G-31 -> componente workbranch drop (perfil: data_root) | step3 | S-153, S-339 | BR-3, D-9 |
| I-564 | componente workbranch drop (M) | step4 | S-153, S-152 | D-1 |
| I-565 | gap G-5 -> componente workbranch drop | step3 | S-153 | Gap 5, BR-4 |
| I-566 | componente workbranch drop (M) | step4 | S-153, S-152 | D-1 |
| I-567 | componente workbranch drop (M) | step4 | S-153, S-339 | D-1 |
| I-568 | componente workbranch drop (perfil: wording) | step4 | S-153, S-339 | BR-3 |
| I-569 | componente workbranch drop (M) | step4 | S-154, S-339 | D-10, Gap 8 |
| I-570 | gap G-31 -> componente workbranch drop (perfil: data_root) | step3 | S-339 | BR-3, D-9 |
| I-571 | gap G-88 -> componente workbranch drop | step4 | S-151, S-152 | — |
| I-572 | gap G-5 -> componente workbranch drop (união) | step3 | S-151, S-152 | Gap 5 |
| I-573 | gap G-5 -> componente workbranch drop (novo: Gap 5) | step3 | S-151 | Gap 5, BR-4 |
| I-574 | gap G-4 e G-75 e G-80 -> componente workbranch drop | step3 | S-151 | Gap 4 |
| I-575 | componente workbranch transition.commit (M) | step4 | S-151, S-152 | D-10 |
| I-576 | componente workbranch drop (M) | step4 | S-152, S-339 | D-10 |
| I-1409 | componente workbranch transition.commit (M) | step4 | S-154, S-152, S-155 | BR-1 |
| I-1410 | gap G-76 -> componente workbranch transition.commit (perfil: data_root) | step4 | S-340 | — |
| I-1411 | componente workbranch drop (M) | step4 | S-339 | D-1 |
| I-577 | gap G-4 -> componente workbranch archive (M) | step3 | S-156, S-155, S-056 | Gap 4, D-1 |
| I-578 | gap G-4 -> componente workbranch archive (perfil: data_root) | step3 | S-340 | Gap 4, BR-3 |
| I-579 | gap G-4 -> componente workbranch archive (M) | step3 | S-340 | Gap 4, D-1 |
| I-580 | gap G-4 e G-88 -> componente workbranch archive (M) | step3 | S-156, S-154, S-155 | Gap 4, D-10 |
| I-581 | gap G-4 -> componente workbranch archive | step3 | S-156, S-155 | Gap 4 |
| I-582 | gap G-4 -> componente workbranch archive (união) | step3 | S-156, S-155 | Gap 4 |
| I-583 | gap G-4 -> componente workbranch archive | step3 | S-156, S-155 | Gap 4 |
| I-584 | gap G-4 -> componente workbranch archive | step3 | S-156 | Gap 4, BR-4 |
| I-585 | gap G-4 -> componente workbranch archive (M) | step3 | S-156, S-155 | Gap 4, D-10 |
| I-586 | perfil commands.custom-main | step4 | S-006 | — |
| I-587 | aiwp-cmds.sh usage (perfil: commands) | step4 | S-001 | — |
| I-588 | perfil commands.gate | step4 | S-022 | — |
| I-589 | perfil commands.apply | step4 | S-341 | — |
| I-590 | perfil commands.developer | step4 | S-341 | — |
| I-591 | perfil commands.checkpoint | step4 | S-341 | — |
| I-592 | perfil commands.bring | step4 | S-341 | — |
| I-593 | perfil commands.bring-branch | step4 | S-341 | — |
| I-1412 | perfil commands.gate | step4 | S-134 | — |
| I-1413 | perfil commands.apply | step4 | S-157 | — |
| I-594 | componente publication promote | step5 | S-158, S-009 | um-comando, O-5 |
| I-595 | componente publication fix | step5 | S-007, S-159, S-091 | um-comando, O-4, O-5 |
| I-596 | gap G-33 -> componente publication adopt | step3 | S-160 | um-comando |
| I-597 | componente publication down (novo: O-4) | step5 | S-005 | O-4 |
| I-598 | perfil programs.flow_migration (novo: O-4) | step5 | S-011 | O-4, um-comando |
| I-1414 | gap G-33 -> componente publication adopt | step3 | S-134 | um-comando |
| I-599 | aiwp-cmds.sh despacho de promote para componente publication (novo: um-comando) | step5 | S-158, S-009 | um-comando |
| I-600 | aiwp-cmds.sh usage de promote (novo: O-5) | step5 | S-001, S-349 | O-5 |
| I-601 | aiwp-cmds.sh usage: promote --help imprime a ajuda do comando (novo: um-comando) | step5 | S-349 | um-comando |
| I-602 | aiwp-cmds.sh parse: alvo de promote inválido, exit 2 (novo: O-5) | step5 | S-350 | O-5 |
| I-603 | aiwp-cmds.sh usage: sem comando ou comando desconhecido, exit 2 | step5 | S-349 | um-comando |
| I-604 | perfil programs.release_plan | step5 | S-158, S-161 | — |
| I-605 | perfil programs.projects | step5 | S-158 | — |
| I-606 | perfil publication.flow | step5 | S-372 | — |
| I-607 | perfil programs.release_plan | step5 | S-161, S-162 | — |
| I-608 | aiwp-cmds.sh parse: --plan só como 2º argumento | step5 | S-350 | — |
| I-609 | aiwp-cmds.sh promote --open, prova e publicação do sha julgado (novo: O-5) | step5 | S-158, S-009 | O-5 |
| I-610 | aiwp-cmds.sh parse: promote <alvo> <work> <sha> (M) | step5 | S-009, S-090 | O-5 |
| I-611 | perfil publication.plan | step5 | S-158 | O-5 |
| I-612 | gap G-41 -> componente publication prove | step3 | S-163 | — |
| I-613 | perfil publication.version_commit | step5 | S-351 | — |
| I-614 | aiwp-cmds.sh parse: opção desconhecida, exit 2 (P) | step5 | S-350 | um-comando |
| I-615 | aiwp-cmds.sh parse: sem projeto ou sem <sha>, exit 2 (novo: O-5) | step5 | S-009, S-350 | O-5 |
| I-616 | perfil publication.flow | step5 | S-164 | — |
| I-617 | fora: BR-9 (step6) | step6 | S-165 | BR-9 |
| I-618 | fora: BR-9 (step6) | step6 | S-165 | BR-9 |
| I-619 | gap G-10 -> componente publication promote (P) | step3 | S-166, S-009 | O-1 |
| I-620 | gap G-11 -> componente publication promote (P) | step3 | S-158, S-354 | O-1 |
| I-621 | perfil programs.projects (perfil: repository) | step5 | S-158, S-009 | BR-3 |
| I-622 | componente publication promote (união) | step5 | S-362 | BR-1 |
| I-623 | perfil programs.release_plan | step5 | S-161, S-167 | — |
| I-624 | perfil publication.version_commit (P) | step5 | S-359 | D-10 |
| I-625 | gap G-44 -> componente workbranch open (M; perfil: publication.session_commit) | step3 | S-009 | O-5 |
| I-626 | gap G-44 -> componente workbranch open (M; perfil: publication.session_commit) | step3 | S-009 | BR-1, O-5 |
| I-627 | componente workbranch discard | step5 | S-358 | O-5 |
| I-628 | componente publication promote (novo: BR-1) | step5 | S-358 | BR-1 |
| I-629 | componente publication promote (novo: BR-1) | step5 | S-167, S-358 | BR-1 |
| I-630 | componente publication promote (M) | step5 | S-162, S-158, S-168, S-358 | BR-1 |
| I-631 | perfil publication.version_commit (perfil: publication.version_commit) | step5 | S-162, S-358 | BR-3 |
| I-632 | perfil publication.version_commit | step5 | S-358 | — |
| I-633 | gap G-44 -> componente workbranch open (M; perfil: publication.session_commit) | step3 | S-009 | O-5 |
| I-634 | perfil publication.version_commit (perfil: publication.version_commit) | step5 | S-169, S-009 | BR-3 |
| I-635 | perfil publication.version_commit | step5 | S-009, S-170 | — |
| I-636 | gap G-8 -> componente workbranch open | step3 | S-009 | Gap 8 |
| I-637 | componente workbranch open | step5 | S-359 | BR-1 |
| I-638 | perfil publication.version_commit (perfil: publication.version_commit) | step5 | S-167, S-009, S-170 | BR-3 |
| I-639 | aiwp-cmds.sh linhas next e path do promote --open, com o <sha> (novo: O-2) | step5 | S-359 | O-2 |
| I-640 | gap G-14 -> componente publication promote | step3 | S-360, S-188 | — |
| I-641 | componente publication promote (novo: BR-1) | step5 | S-360 | BR-1 |
| I-642 | aiwp-cmds.sh laço dos repositórios: todos conferidos (dry-run) antes do 1º push, na ordem do plano (P) | step5 | S-158, S-009 | BR-3 |
| I-1415 | gap G-12 -> componente publication promote (P) | step3 | S-171, S-361 | BR-1 |
| I-1416 | componente publication promote (M) | step5 | S-162, S-358 | BR-1 |
| I-1417 | aiwp-cmds.sh usage: exemplo de publicação com o <sha> (novo: O-2) | step5 | S-349 | O-2 |
| I-643 | fora: BR-1 | step5 | S-357 | BR-1 |
| I-644 | aiwp-cmds.sh die | step4 | S-171, S-009 | — |
| I-645 | gap G-11 -> componente publication promote (P) | step3 | S-158, S-354 | BR-1 |
| I-646 | fora: BR-1 | step5 | S-357 | BR-1 |
| I-647 | fora: BR-1 | step5 | S-357 | BR-1 |
| I-648 | perfil bases | step5 | S-372 | Gap 2 |
| I-649 | perfil bases | step5 | S-158 | Gap 2 |
| I-650 | componente workbranch status (M) | step5 | S-360 | BR-1 |
| I-651 | aiwp-cmds.sh conferência do tipo do work de promoção pelo registro (M) | step5 | S-360 | O-5 |
| I-652 | gap G-44 -> componente workbranch status (M; perfil: publication.session_commit) | step3 | S-009 | O-5 |
| I-653 | gap G-14 -> componente publication promote | step3 | S-360 | — |
| I-654 | gap G-14 -> componente publication promote | step3 | S-090 | — |
| I-655 | gap G-42 -> componente workbranch release (perfil: data_root) | step3 | S-172, S-173 | BR-3 |
| I-656 | gap G-42 -> componente workbranch release (perfil: data_root) | step3 | S-158, S-009 | BR-3 |
| I-657 | gap G-29 -> componente index reached (perfil: data_root) | step3 | S-172, S-173 | BR-3 |
| I-658 | gap G-42 -> componente workbranch release (perfil: data_root) | step3 | S-167, S-173 | BR-3 |
| I-659 | gap G-42 -> componente workbranch release (perfil: data_root) | step3 | S-174, S-364 | BR-3 |
| I-660 | gap G-42 -> componente workbranch release (M) | step3 | S-172, S-173 | D-10 |
| I-661 | gap G-42 -> componente workbranch release (perfil: data_root) | step3 | S-174, S-364 | BR-3 |
| I-662 | gap G-42 -> componente workbranch release | step3 | S-175 | — |
| I-663 | gap G-42 -> componente workbranch release | step3 | S-176 | — |
| I-664 | gap G-11 -> componente publication promote (P) | step3 | S-158, S-355 | D-10 |
| I-665 | gap G-14 -> componente publication promote (P) | step3 | S-167, S-009, S-265, S-188 | D-10 |
| I-666 | componente publication promote (novo: BR-1) | step5 | S-158, S-009 | BR-1 |
| I-667 | perfil programs.release_plan | step5 | S-372 | — |
| I-668 | aiwp-cmds.sh códigos de saída | step5 | S-171, S-009 | — |
| I-669 | componente publication promote | step5 | S-375 | — |
| I-670 | aiwp-cmds.sh despacho de promote main (novo: O-5) | step5 | S-177, S-090 | um-comando, O-5 |
| I-671 | aiwp-cmds.sh parse de promote main (novo: O-5) | step5 | S-090, S-350 | O-5 |
| I-672 | aiwp-cmds.sh parse: promote main sem projeto ou sem <sha> (novo: O-5) | step5 | S-090, S-350 | O-5 |
| I-673 | fora: BR-9 (step6) | step6 | S-373 | BR-9 |
| I-674 | aiwp-cmds.sh parse: --test, --lock, --rc pedem <repo>=<valor> | step5 | S-351 | — |
| I-675 | aiwp-cmds.sh parse: --untested pede um repo | step5 | S-351 | — |
| I-676 | aiwp-cmds.sh parse: promote main sem --major (P) | step5 | S-178, S-350 | D-10 |
| I-677 | aiwp-cmds.sh parse: opção desconhecida (P) | step5 | S-350 | um-comando |
| I-678 | aiwp-cmds.sh parse: opções repetidas, vale a primeira de cada repo | step5 | S-351 | — |
| I-679 | perfil bases | step5 | S-351 | Gap 2 |
| I-680 | gap G-10 -> componente publication promote (P) | step3 | S-178, S-352 | O-1 |
| I-681 | gap G-10 -> componente publication promote | step3 | S-178, S-352 | — |
| I-682 | fora: BR-1 | step5 | S-357 | BR-1 |
| I-683 | fora: BR-1 | step5 | S-357 | BR-1 |
| I-684 | fora: BR-1 | step5 | S-357 | BR-1 |
| I-685 | perfil programs.projects | step5 | S-365 | — |
| I-686 | gap G-11 -> componente publication promote (P) | step3 | S-354 | O-1 |
| I-687 | componente publication promote (união) | step5 | S-362 | BR-1 |
| I-688 | perfil programs.release_plan (P) | step5 | S-365 | D-10 |
| I-689 | perfil programs.release_plan (perfil: programs.release_plan) | step5 | S-179, S-180, S-090 | BR-3 |
| I-690 | perfil programs.release_plan (perfil: programs.release_plan) | step5 | S-177, S-170 | BR-3 |
| I-691 | perfil programs.release_plan | step5 | S-180 | — |
| I-692 | gap G-14 -> componente publication promote (P) | step3 | S-177, S-365 | D-10 |
| I-693 | gap G-12 -> componente publication promote | step3 | S-181 | — |
| I-694 | perfil publication.version_commit (P), gap G-107 -> componente publication promote (`--ref`) | step5 | S-182, S-365, S-400 | D-10 |
| I-695 | perfil programs.release_plan (P) | step5 | S-177, S-365 | D-10 |
| I-696 | perfil publication.version_commit (P) | step5 | S-365 | D-10 |
| I-697 | gap G-8 -> componente workbranch open | step3 | S-090 | Gap 8 |
| I-698 | perfil publication.version_commit (perfil: publication.version_commit) | step5 | S-177, S-090, S-414 | BR-3 |
| I-699 | perfil publication.version_commit | step5 | S-090, S-170 | — |
| I-700 | perfil publication.version_commit | step5 | S-181 | — |
| I-1453 | perfil publication.version_commit (união: a seção final nomeia os candidatos, e as linhas `version:` de M) | step5 | S-414, S-399 | BR-3 |
| I-701 | perfil publication.version_commit | step5 | S-177 | — |
| I-702 | perfil publication.version_commit | step5 | S-177 | — |
| I-703 | perfil publication.version_commit | step5 | S-177 | — |
| I-704 | perfil publication.version_commit | step5 | S-177 | — |
| I-705 | perfil publication.version_commit | step5 | S-366 | — |
| I-706 | perfil publication.version_commit | step5 | S-366 | — |
| I-707 | perfil publication.version_commit | step5 | S-366 | — |
| I-708 | gap G-14 -> componente publication promote (perfil: publication.version_commit) | step3 | S-177, S-173 | O-5 |
| I-709 | gap G-14 -> componente publication promote | step3 | S-177 | — |
| I-710 | perfil publication.version_commit | step5 | S-182 | — |
| I-711 | gap G-14 -> componente publication promote | step3 | S-177 | — |
| I-712 | perfil publication.version_commit | step5 | S-170, S-181 | — |
| I-713 | perfil publication.plan (perfil: publication.plan) | step5 | S-177, S-183 | BR-3 |
| I-714 | componente publication prove | step5 | S-177, S-184 | — |
| I-715 | gap G-41 -> componente publication prove | step3 | S-177 | — |
| I-716 | componente publication prove (novo: BR-1) | step5 | S-184, S-185 | BR-1 |
| I-717 | componente publication prove (novo: BR-1) | step5 | S-186 | BR-1 |
| I-718 | aiwp-cmds.sh laço dos repositórios: resultado consolidado da prova | step5 | S-177 | — |
| I-719 | componente publication prove (novo: BR-1) | step5 | S-186 | BR-1 |
| I-720 | componente publication promote (novo: BR-1) | step5 | S-177 | BR-1 |
| I-721 | perfil publication.plan | step5 | S-170, S-181, S-183 | — |
| I-722 | gap G-14 -> componente publication promote (união) | step3 | S-180, S-365 | BR-1 |
| I-723 | componente publication promote (novo: BR-1) | step5 | S-179, S-365 | BR-1 |
| I-724 | gap G-14 -> componente publication promote (M) | step3 | S-177, S-181, S-090 | D-10 |
| I-725 | componente publication promote | step5 | S-177, S-090 | — |
| I-726 | gap G-12 -> componente publication promote (perfil: publication.flow) | step3 | S-177, S-181 | BR-3 |
| I-727 | componente publication promote (novo: BR-1) | step5 | S-361 | BR-1 |
| I-728 | gap G-13 -> componente publication promote (perfil: publication.flow) | step3 | S-185, S-187 | BR-3 |
| I-729 | gap G-13 -> componente publication promote (M) | step3 | S-185, S-187 | D-10 |
| I-730 | gap G-13 -> componente publication promote (união) | step3 | S-185, S-187 | D-10 |
| I-731 | gap G-13 -> componente publication promote (M) | step3 | S-185, S-187 | D-10 |
| I-732 | gap G-13 -> componente publication promote (união) | step3 | S-367 | D-10 |
| I-733 | gap G-13 -> componente publication promote (união) | step3 | S-188, S-367 | D-10 |
| I-734 | componente publication promote (novo: BR-1) | step5 | S-179, S-188 | BR-1 |
| I-735 | gap G-13 -> componente publication promote (união) | step3 | S-188, S-367 | D-10 |
| I-736 | gap G-13 -> componente publication promote (união) | step3 | S-185, S-187, S-188 | D-10 |
| I-737 | gap G-38 -> componente publication promote | step3 | S-362 | — |
| I-738 | gap G-39 -> componente publication promote (união) | step3 | S-363 | D-10 |
| I-739 | gap G-11 -> componente publication promote (P) | step3 | S-355 | D-10 |
| I-740 | componente publication promote (novo: BR-1) | step5 | S-090, S-181, S-368 | BR-1 |
| I-741 | gap G-13 -> componente publication promote | step3 | S-185, S-187 | — |
| I-742 | gap G-40 -> componente publication down | step3 | S-179 | — |
| I-743 | perfil programs.release_plan | step5 | S-177 | — |
| I-744 | gap G-42 -> componente workbranch release (perfil: data_root) | step3 | S-189, S-173 | BR-3 |
| I-745 | gap G-42 -> componente workbranch release | step3 | S-189 | — |
| I-746 | gap G-37 -> componente publication check (P) | step3 | S-177, S-090 | D-10 |
| I-747 | fora: BR-1 | step5 | S-184 | BR-1 |
| I-748 | aiwp-cmds.sh relatório final de promote main, sem passo seguinte (P) | step5 | S-177, S-178, S-090 | O-5 |
| I-749 | gap G-10 -> componente publication promote (P) | step3 | S-090, S-353 | O-1 |
| I-750 | aiwp-cmds.sh códigos de saída | step5 | S-368 | — |
| I-751 | aiwp-cmds.sh usage de promote main (novo: O-5) | step5 | S-001, S-349 | O-5 |
| I-752 | perfil programs.projects | step5 | S-164 | — |
| I-753 | perfil programs.release_plan | step5 | S-177, S-182, S-190 | — |
| I-754 | aiwp-cmds.sh parse: --plan só como 2º argumento | step5 | S-351 | — |
| I-1418 | gap G-37 -> componente publication check (M) | step3 | S-368 | D-10 |
| I-1419 | componente publication prove | step5 | S-177 | — |
| I-755 | gap G-40 -> componente publication down (P) | step3 | S-177, S-090 | O-5 |
| I-756 | gap G-10 -> componente publication promote (P) | step3 | S-090, S-353 | O-1 |
| I-757 | fora: O-5 (o fechamento do ciclo roda dentro de promote main) | step5 | S-369 | O-5 |
| I-758 | fora: O-5 (o fechamento do ciclo roda dentro de promote main) | step5 | S-369 | O-5 |
| I-759 | gap G-11 -> componente publication promote (P) | step3 | S-177, S-090 | O-1 |
| I-760 | componente publication down (novo: BR-1) | step5 | S-369 | BR-1 |
| I-761 | componente publication down (novo: BR-1) | step5 | S-369 | BR-1 |
| I-762 | componente publication down | step5 | S-191, S-090 | — |
| I-763 | gap G-48 -> componente publication promote (`--close`; P) | step5 | S-177, S-173, S-400 | BR-1 |
| I-764 | gap G-40 -> componente publication down (perfil: publication.version_commit) | step3 | S-177, S-090, S-400 | BR-3 |
| I-765 | gap G-40 -> componente publication down (perfil: publication.version_commit) | step3 | S-177, S-005 | BR-3 |
| I-766 | componente publication down | step5 | S-005 | — |
| I-767 | componente publication down | step5 | S-090 | — |
| I-768 | componente index index-driver.sh | step5 | S-370 | — |
| I-769 | componente publication down (novo: BR-1) | step5 | S-090, S-005 | BR-1 |
| I-770 | componente publication down | step5 | S-090, S-005 | — |
| I-771 | componente publication down (P) | step5 | S-179, S-090 | BR-1 |
| I-772 | componente publication down (novo: BR-1) | step5 | S-370 | BR-1 |
| I-773 | gap G-13 -> componente publication down (M) | step3 | S-179, S-191, S-367 | D-10 |
| I-774 | gap G-40 -> componente publication down | step3 | S-366 | — |
| I-775 | gap G-39 -> componente publication down | step3 | S-363 | — |
| I-776 | componente publication down (novo: BR-1) | step5 | S-090, S-368 | BR-1 |
| I-777 | fora: BR-1 | step5 | S-369 | BR-1 |
| I-778 | gap G-37 -> componente publication check (P) | step3 | S-177, S-090 | D-10 |
| I-779 | componente publication status | step5 | S-177, S-090 | — |
| I-780 | fora: O-5 (o fechamento do ciclo roda dentro de promote main) | step5 | S-369 | O-5 |
| I-781 | fora: O-5 (o fechamento do ciclo roda dentro de promote main) | step5 | S-369 | O-5 |
| I-782 | gap G-13 -> componente publication down | step3 | S-367 | — |
| I-1420 | fora: O-5 (o fechamento do ciclo roda dentro de promote main) | step5 | S-369 | O-5 |
| I-1421 | perfil publication.version_commit (P) | step5 | S-366 | — |
| I-1422 | gap G-38 -> componente publication down | step3 | S-370 | — |
| I-783 | perfil publication.plan (novo: D-10) | step5 | S-190, S-181 | D-10 |
| I-784 | perfil publication.plan (novo: BR-1) | step5 | S-371 | BR-1 |
| I-785 | perfil publication.plan (união) | step5 | S-190, S-170 | D-10 |
| I-786 | perfil publication.plan | step5 | S-190, S-181 | — |
| I-787 | perfil publication.plan | step5 | S-190, S-192 | — |
| I-788 | componente publication prove (P) | step5 | S-190, S-192 | BR-1 |
| I-789 | perfil publication.plan (P) | step5 | S-192, S-371 | D-10 |
| I-790 | perfil publication.plan | step5 | S-371 | — |
| I-791 | componente publication prove (P) | step5 | S-190, S-193, S-192 | BR-1 |
| I-792 | perfil publication.plan | step5 | S-193, S-192 | — |
| I-793 | componente publication prove | step5 | S-371 | — |
| I-794 | fora: BR-1 | step5 | S-371 | BR-1 |
| I-795 | componente publication prove (P) | step5 | S-190, S-192 | BR-1 |
| I-796 | componente publication prove (P) | step5 | S-190 | BR-1 |
| I-797 | componente publication prove (novo: BR-1) | step5 | S-177, S-184 | BR-1 |
| I-798 | componente publication promote (união) | step5 | S-190, S-181, S-192 | D-10 |
| I-799 | aiwp-cmds.sh nada: a revisão final fica com a skill | step5 | S-368 | — |
| I-800 | perfil publication.flow | step5 | S-164 | — |
| I-801 | aiwp-cmds.sh parse: projeto e alvo de custom/ juntos, exit 2 | step5 | S-164 | — |
| I-802 | perfil publication.flow | step5 | S-164 | — |
| I-803 | perfil publication.flow | step5 | S-372 | — |
| I-804 | perfil programs.release_plan | step5 | S-194 | — |
| I-805 | perfil programs.release_plan | step5 | S-164 | — |
| I-806 | perfil publication.version_commit | step5 | S-351 | — |
| I-807 | aiwp-cmds.sh parse: opções de projeto num alvo de custom/, exit 2 | step5 | S-164 | — |
| I-808 | aiwp-cmds.sh parse: opção desconhecida | step5 | S-351 | — |
| I-809 | gap G-10 -> componente publication promote | step3 | S-194 | — |
| I-810 | fora: BR-1 | step5 | S-357 | BR-1 |
| I-811 | gap G-11 -> componente publication promote | step3 | S-356 | — |
| I-812 | perfil programs.release_plan | step5 | S-164 | — |
| I-813 | gap G-14 -> componente publication promote (perfil: publication.version_commit) | step3 | S-194, S-195 | — |
| I-814 | gap G-14 -> componente publication promote | step3 | S-195 | — |
| I-815 | gap G-14 -> componente publication promote | step3 | S-372 | — |
| I-816 | componente publication promote | step5 | S-372 | — |
| I-817 | gap G-14 -> componente publication promote | step3 | S-194, S-398 | — |
| I-818 | componente publication promote (novo: BR-1) | step5 | S-195, S-398 | BR-1 |
| I-819 | gap G-38 -> componente publication promote | step3 | S-372 | — |
| I-820 | gap G-39 -> componente publication promote | step3 | S-194 | — |
| I-821 | componente publication promote (novo: BR-1) | step5 | S-194 | BR-1 |
| I-822 | perfil programs.release_plan | step5 | S-372 | — |
| I-823 | script do lado P custom-repos.sh | step5 | S-194 | — |
| I-824 | gap G-42 -> componente workbranch release | step3 | S-196 | — |
| I-825 | gap G-37 -> componente publication check | step3 | S-194, S-196 | — |
| I-826 | aiwp-cmds.sh usage da promoção direta | step5 | S-349 | — |
| I-1423 | aiwp-cmds.sh parse: alvo com barra final normalizado | step5 | S-195 | — |
| I-827 | aiwp-cmds.sh bugfix plan/publish/down/analyze/regularize/migration (P) | step5 | S-001, S-091, S-406, S-407 | um-comando, O-5 |
| I-828 | fora: BR-1 (as bibliotecas do fluxo saem; o comando chama publication e programas do perfil) | step5 | S-378 | BR-1 |
| I-829 | aiwp-cmds.sh usage (P) | step5 | S-377 | um-comando, O-5 |
| I-830 | aiwp-cmds.sh usage (P: ajuda própria do bugfix) | step5 | S-377 | um-comando, O-5 |
| I-831 | aiwp-cmds.sh usage (P) | step5 | S-001, S-377 | um-comando, O-5 |
| I-832 | componente workbranch status (M: regra única do nome do work, <work>/<clone> por G-1) | step5 | S-380 | BR-1, Gap 1 |
| I-833 | gap G-1 -> componente workbranch status (P: vários caminhos por work) | step3 | S-159, S-091, S-408 | Gap 1 |
| I-1454 | perfil programs.git_flow destination (o alvo do `--on` de publication fix) | step5 | S-159, S-091, S-203 | BR-3 |
| I-834 | componente flow type (novo: BR-1, recusa de um branch que não é fix-qa/ nem fix-main/) | step5 | S-380 | BR-1 |
| I-835 | componente workbranch open (flow check-create --kind recusa fix num repo sem qa) | step5 | S-380 | D-10 |
| I-836 | gap G-1 -> componente workbranch open (um branch por work) | step3 | S-380 | Gap 1 |
| I-837 | componente workbranch status (novo: BR-1, work que não acha) | step5 | S-380 | BR-1 |
| I-838 | perfil programs.flow_bugfix (ordem por dependência; aiwp-cmds.sh percorre os caminhos) | step5 | S-159 | D-10 |
| I-839 | gap G-11 -> componente publication log (o registro do fix e seus repos) | step3 | S-159 | D-10 |
| I-840 | aiwp-cmds.sh bugfix plan | step5 | S-377 | O-5 |
| I-841 | componente publication status | step5 | S-159 | D-10 |
| I-842 | perfil programs.migration | step5 | S-197, S-198 | D-10 |
| I-843 | componente publication status (lê o remoto por ls-remote) | step5 | S-381 | BR-1 |
| I-844 | componente publication status | step5 | S-199 | BR-1 |
| I-845 | componente publication prove | step5 | S-381 | O-5 |
| I-846 | perfil publication.version_commit | step5 | S-159, S-197, S-402 | D-10 |
| I-847 | perfil publication.plan (os testes do repo viram o plano) | step5 | S-200, S-201 | O-5 |
| I-848 | perfil publication.plan | step5 | S-159 | O-5 |
| I-849 | aiwp-cmds.sh bugfix publish (P) | step5 | S-377 | O-5 |
| I-850 | aiwp-cmds.sh bugfix publish (P) | step5 | S-377 | O-5 |
| I-851 | fora: BR-9 (step6) | step6 | S-202 | BR-9 |
| I-852 | fora: O-5 (a forma --version vira bugfix plan) | step5 | S-202 | O-5 |
| I-853 | fora: O-5 (as tags são calculadas, nunca digitadas) | step5 | S-203 | O-5 |
| I-854 | fora: O-5 (as tags são calculadas, nunca digitadas) | step5 | S-091 | O-5 |
| I-855 | gap G-51 -> componente publication fix (além de G-10; perfil: publication.orders) | step5 | S-159, S-204, S-203, S-402, S-091 | O-1 |
| I-856 | fora: BR-1 (o componente cuida da sua pasta temporária) | step5 | S-378 | BR-1 |
| I-857 | perfil programs.migration (perfil: data_root) | step5 | S-197, S-205, S-206 | D-10 |
| I-858 | gap G-11 -> componente publication lock (P) | step3 | S-207, S-384 | O-1 |
| I-859 | componente publication fix (novo: BR-1) | step5 | S-385 | BR-1 |
| I-860 | gap G-11 -> componente publication log | step3 | S-201 | D-10 |
| I-861 | componente workbranch status (novo: BR-1) | step5 | S-380 | BR-1 |
| I-862 | componente publication prove (novo: O-5, prova nas notas com perfil publication.plan) | step5 | S-208, S-091, S-203 | O-5 |
| I-863 | perfil publication.plan | step5 | S-203 | O-5 |
| I-864 | componente publication fix (novo: BR-1, publica --ref provado, nunca o checkout) | step5 | S-382 | BR-1 |
| I-865 | componente publication fix (versão lida do changelog de --ref) | step5 | S-382 | O-5 |
| I-866 | gap G-13 -> componente publication fix (união) | step3 | S-209, S-210 | BR-1 |
| I-867 | componente publication fix (união: construído sobre a ponta e provado contra ela) | step5 | S-382 | BR-1 |
| I-868 | componente publication fix (união: --ref é o branch do fix no remoto) | step5 | S-202, S-382 | BR-1 |
| I-869 | gap G-35 -> componente publication fix | step3 | S-207, S-382 | BR-1 |
| I-870 | componente publication fix (recusa com descida pendente) | step5 | S-382 | D-10 |
| I-871 | perfil publication.plan | step5 | S-382 | O-5 |
| I-872 | perfil publication.version_commit (novo: O-5, programa no caminho do fix, sob ordem e trava) | step5 | S-159, S-201, S-091 | O-5, O-1 |
| I-873 | perfil programs.flow_bugfix version (união: uma chamada por série do perfil; as tags dadas à publicação por `--tag`) | step5 | S-200, S-091, S-203, S-402, S-403, S-411, S-414 | BR-3 |
| I-874 | perfil publication.version_commit (P: UTC) | step5 | S-385 | BR-1 |
| I-875 | perfil publication.plan | step5 | S-201 | O-5 |
| I-876 | fora: BR-9 (step6) | step6 | S-202 | BR-9 |
| I-877 | gap G-14 -> componente publication fix --from (M: o commit vem do caminho do fix) | step3 | S-385 | BR-1, O-5 |
| I-878 | gap G-12 -> componente publication fix (M: uma tag por série) | step3 | S-201, S-091 | BR-3 |
| I-1455 | gap G-49 -> componente publication fix (a mensagem de cada tag dada pelo chamador) | step5 | S-200, S-402, S-403, S-091, S-203, S-411 | BR-1 |
| I-879 | gap G-12 -> componente publication fix (M: as tags de todas as séries no mesmo push; um ref por vez de feat/publication-push-fallback, que o step5 junta) | step3 | S-159, S-091, S-211, S-408 | BR-3 |
| I-880 | componente publication fix (o push um ref por vez de feat/publication-push-fallback, que o step5 junta; novo: BR-1) | step5 | S-211, S-383, S-410 | BR-1 |
| I-881 | gap G-13 -> componente publication fix (novo: BR-1) | step3 | S-201, S-383 | BR-1 |
| I-882 | gap G-13 -> componente publication fix (novo: BR-1) | step3 | S-383 | BR-1 |
| I-883 | gap G-13 -> componente publication fix (novo: BR-1) | step3 | S-209, S-210 | BR-1 |
| I-884 | gap G-13 -> componente publication fix (novo: BR-1) | step3 | S-209, S-210 | BR-1 |
| I-885 | componente publication fix (novo: BR-1, push atômico: nada publicado) | step5 | S-383 | BR-1 |
| I-886 | gap G-38 -> componente publication fix | step3 | S-383 | BR-4 |
| I-887 | gap G-11 -> componente publication log (união) | step3 | S-201, S-384 | BR-1 |
| I-888 | componente publication fix (novo: BR-1, tags locais e refs de rastreio) | step5 | S-383 | BR-1 |
| I-889 | componente publication fix (novo: BR-1) | step5 | S-209, S-091 | BR-1 |
| I-890 | componente workbranch close (novo: Gap 6) | step5 | S-159, S-209, S-203, S-210 | Gap 6 |
| I-891 | fora: O-5 (sem registro do gate: a prova fica nas notas) | step5 | S-385 | O-5 |
| I-892 | gap G-37 -> componente publication fix (P) | step3 | S-197, S-384 | O-1 |
| I-893 | perfil programs.migration (perfil: data_root) | step5 | S-197, S-205, S-206 | D-10 |
| I-894 | componente publication fix (novo: O-6; a versão de cada passo pelo gap G-108) | step5 | S-159, S-091 | O-6 |
| I-895 | gap G-11 -> componente publication log (P) | step3 | S-201, S-384 | BR-4 |
| I-896 | componente publication fix | step5 | S-377 | — |
| I-897 | componente publication status (novo: O-5) | step5 | S-091 | O-5 |
| I-898 | componente publication fix (novo: O-5, --ref não construído sobre a ponta) | step5 | S-385 | O-5 |
| I-899 | gap G-12 -> componente publication fix (série marcada só quando seus caminhos mudam) | step3 | S-203 | BR-3 |
| I-900 | perfil programs.flow_bugfix version e changelog (união: uma série por changelog do perfil) | step5 | S-091, S-203, S-411 | BR-3, O-5 |
| I-901 | perfil programs.flow_bugfix version e changelog (perfil: as séries e seus changelogs) | step5 | S-091, S-203, S-412 | BR-3 |
| I-1456 | perfil publication.version_commit (o registro do produto no changelog da manutenção) | step5 | S-091, S-203 | — |
| I-902 | perfil programs.flow_bugfix version (P) | step5 | S-203, S-411 | BR-3 |
| I-903 | perfil publication.version_commit (o recuo A-1 do perfil da manutenção) | step5 | S-203, S-414 | D-10 |
| I-904 | fora: O-5 (caw.tag e caw.proof: tags calculadas, prova nas notas) | step5 | S-091, S-203 | O-5 |
| I-905 | aiwp-cmds.sh bugfix plan (novo: O-5) | step5 | S-091, S-203 | O-5 |
| I-906 | perfil programs.migration | step5 | S-206, S-212 | D-10 |
| I-907 | componente workbranch open (perfil: branch_types) | step4 | S-052, S-207, S-039, S-020 | D-11 |
| I-908 | componente workbranch open | step4 | S-213 | — |
| I-909 | componente workbranch open (M: recusa do flow start) | step4 | S-051, S-386 | BR-1 |
| I-910 | componente workbranch open (M) | step4 | S-058, S-203 | BR-1 |
| I-911 | componente workbranch open (novo: BR-1) | step4 | S-386 | BR-1 |
| I-912 | componente workbranch open | step4 | S-058 | D-10 |
| I-913 | gap G-8 -> componente workbranch open (P: branch.<b>.start, também na retomada) | step3 | S-007, S-011 | Gap 8 |
| I-914 | componente workbranch open (M) | step4 | S-058, S-386 | BR-1 |
| I-915 | perfil after_open (P: também na reabertura) | step5 | S-007, S-011 | Gap 7 |
| I-1424 | componente publication prove (novo: O-5, sem passe gravado nada publica) | step5 | S-384 | O-5 |
| I-1425 | gap G-11 -> componente publication log (P) | step3 | S-201, S-384 | BR-4 |
| I-1426 | aiwp-cmds.sh bugfix publish (laço: --dry-run de todos, depois cada um na ordem) | step5 | S-159, S-408 | D-10 |
| I-1427 | gap G-51 -> componente publication order-check (além de G-10; P: commit de versão sob ordem e trava) | step5 | S-203 | O-1 |
| I-1428 | perfil publication.version_commit | step5 | S-385 | D-10 |
| I-1450 | componente workbranch open | step4 | S-214 | D-10 |
| I-916 | componente publication down (P: bugfix down) | step5 | S-159, S-203 | O-4 |
| I-917 | aiwp-cmds.sh usage (M) | step5 | S-379 | um-comando |
| I-918 | aiwp-cmds.sh bugfix down (P) | step5 | S-202, S-379 | O-4, BR-9 |
| I-919 | gap G-11 -> componente publication log (P) | step3 | S-387 | O-5 |
| I-920 | componente publication down (P: o fechamento do ciclo fica em promote main) | step5 | S-090, S-387 | O-4, O-1 |
| I-921 | gap G-51 -> componente publication down (além de G-10; união: a ordem da work) | step5 | S-204, S-159, S-387, S-091, S-412, S-203 | O-1 |
| I-922 | gap G-11 -> componente publication lock (M) | step3 | S-387 | D-9 |
| I-923 | fora: BR-1 (o componente cuida da sua pasta temporária) | step5 | S-378 | BR-1 |
| I-924 | componente publication down (novo: BR-1) | step5 | S-387 | BR-1 |
| I-925 | componente publication down (M) | step5 | S-159, S-203 | BR-1 |
| I-926 | componente publication down (M: leva a ponta do branch de cima) | step5 | S-215, S-388 | O-6 |
| I-927 | gap G-50 -> componente publication down (P: o squash conta só pela tag de descida, nunca pelo conteúdo) | step5 | S-216, S-388, S-406, S-412, S-413 | D-9 |
| I-928 | componente publication down (novo: BR-1) | step5 | S-387 | BR-1 |
| I-929 | componente publication down | step5 | S-387 | D-10 |
| I-930 | gap G-11 -> componente publication down (P) | step3 | S-201 | D-9 |
| I-931 | gap G-18 -> componente workbranch open (união) | step3 | S-159, S-210 | D-10 |
| I-932 | gap G-18 -> componente workbranch open (perfil: works) | step3 | S-159, S-206 | Gap 2 |
| I-933 | gap G-18 -> componente workbranch open (P) | step3 | S-159, S-203 | D-10 |
| I-934 | gap G-18 -> componente workbranch open | step3 | S-201 | D-10 |
| I-935 | gap G-18 -> componente workbranch open | step3 | S-388 | D-10 |
| I-936 | gap G-18 -> componente workbranch open | step3 | S-388 | D-10 |
| I-937 | gap G-18 -> componente workbranch open (P: a ordem `--merge` da work do fix, checada por publication order-check com G-51) | step3 | S-207, S-388, S-204 | Gap 8, O-1 |
| I-938 | componente publication down (M) | step5 | S-217, S-218, S-219, S-220, S-221, S-404 | BR-1 |
| I-1457 | gap G-50 -> componente publication down (união: as tags do passo, a de descida no branch mais baixo) | step5 | S-159, S-200, S-403, S-405, S-091, S-203, S-411, S-413 | BR-3, O-6 |
| I-1458 | gap G-50 -> componente publication down (a versão carregada, por `--carries`; P: pelo log da publicação) | step5 | S-403, S-404, S-091, S-413, S-411 | O-6 |
| I-939 | perfil programs.migration (M) | step5 | S-198, S-218 | BR-1 |
| I-940 | componente publication down (novo: BR-1) | step5 | S-159, S-203 | BR-1 |
| I-1459 | perfil programs.flow_bugfix down-version (união: uma decisão por série do perfil), chamado por gap G-108 -> componente publication fix e down (`--down-program`) | step5 | S-159, S-403, S-404, S-203, S-411, S-206, S-414 | BR-3, O-6 |
| I-1460 | fora: O-6 (a descida limpa vai no push do fix; um passo por caminho é publicado por publication down --into --ref --tag, sem arquivo entre dois comandos) | step5 | S-403, S-201, S-200 | O-6 |
| I-941 | gap G-36 -> componente publication down (perfil: programs.flow_bugfix down-changelog, um changelog por série) | step3 | S-159, S-200, S-225, S-206, S-411 | BR-3, BR-4 |
| I-942 | perfil programs.migration | step5 | S-222, S-223, S-206, S-224 | — |
| I-943 | componente publication down (novo: BR-1) | step5 | S-225, S-005, S-226, S-407 | BR-1 |
| I-1461 | perfil programs.flow_bugfix package (união: escrito no conflito e por `bugfix analyze`) | step5 | S-407, S-005 | BR-4, O-6 |
| I-944 | perfil programs.migration | step5 | S-227, S-390 | — |
| I-945 | perfil programs.migration (M: sai 1) | step5 | S-228, S-229 | BR-1 |
| I-946 | componente publication down (novo: BR-1) | step5 | S-230, S-206 | BR-1 |
| I-947 | perfil programs.migration (perfil: data_root) | step5 | S-230, S-206 | D-10 |
| I-948 | perfil programs.migration (P) | step5 | S-230, S-206 | BR-1 |
| I-949 | gap G-18 -> componente workbranch open (P) | step3 | S-225, S-005 | BR-1 |
| I-950 | componente publication down (novo: O-6) | step5 | S-159, S-391, S-206, S-225 | O-6 |
| I-951 | componente publication down (M) | step5 | S-159, S-203 | O-6 |
| I-1462 | aiwp-cmds.sh bugfix down (P: a linha next: diz que não há revisão) | step5 | S-072, S-225 | O-6 |
| I-952 | componente workbranch status | step5 | S-389 | D-10 |
| I-953 | componente publication down (--ref é o branch remoto do passo) | step5 | S-389 | D-10 |
| I-954 | componente publication down | step5 | S-389 | D-10 |
| I-955 | gap G-35 -> componente publication down | step3 | S-389 | D-10 |
| I-956 | componente publication down | step5 | S-389 | D-10 |
| I-957 | perfil publication.plan | step5 | S-389 | — |
| I-958 | perfil publication.plan | step5 | S-005 | — |
| I-959 | perfil publication.plan | step5 | S-206 | — |
| I-960 | componente publication down | step5 | S-206, S-411 | D-10 |
| I-1463 | perfil publication.plan (um arquivo escrito pelo programa do perfil não é adaptação) | step5 | S-411 | — |
| I-961 | perfil publication.plan (fix: as validações e os testes nomeados; produção: as áreas) | step5 | S-005, S-226, S-072 | — |
| I-962 | fora: BR-9 (step6) | step6 | S-202 | BR-9 |
| I-963 | gap G-13 -> componente publication down (união) | step3 | S-209, S-210, S-403, S-411 | BR-1 |
| I-964 | gap G-11 -> componente publication log | step3 | S-389, S-413 | D-10 |
| I-965 | componente workbranch close (novo: Gap 6) | step5 | S-203, S-411 | Gap 6 |
| I-1464 | aiwp-cmds.sh bugfix down (a linha homologation: depois de um passo que fez candidato) | step5 | S-411, S-413 | O-6 |
| I-966 | gap G-13 -> componente publication down (união) | step3 | S-209, S-210 | BR-1 |
| I-1465 | gap G-50 -> componente publication down (o squash marcado pela tag de descida) | step5 | S-216, S-210, S-413 | D-9 |
| I-1466 | gap G-50 -> componente publication down (uma tag de descida que o alvo já tem fica, sem recusa) | step5 | S-404 | D-9 |
| I-967 | componente publication down (M) | step5 | S-159, S-225, S-203, S-413 | O-6 |
| I-968 | gap G-37 -> componente publication down (P; o degrau abaixo de um squash pela tag de descida, G-50) | step3 | S-159, S-091, S-216 | D-9 |
| I-1467 | gap G-52 -> componente workbranch close (o commit que a base tem pela tag de descida, gravado no registro do caminho) | step5 | S-216 | D-9 |
| I-969 | perfil programs.migration (perfil: data_root) | step5 | S-231, S-226, S-221 | D-10 |
| I-1468 | aiwp-cmds.sh bugfix down (laço de workbranch `--dry-run close` sobre as works do fix, tudo ou nada; o held por G-52) | step5 | S-409, S-203, S-091, S-210, S-413, S-072 | Gap 6 |
| I-970 | aiwp-cmds.sh bugfix down (P) | step5 | S-159, S-091, S-409 | BR-1 |
| I-971 | gap G-10 -> componente publication down | step3 | S-159, S-391, S-409, S-203, S-091 | — |
| I-972 | componente publication down (P: o fechamento do ciclo fica em promote main) | step5 | S-090, S-005 | O-1, O-4 |
| I-973 | perfil programs.migration (união) | step5 | S-232, S-228, S-224 | D-10 |
| I-974 | fora: BR-9 (step6) | step6 | S-202 | BR-9 |
| I-1429 | gap G-34 -> componente publication fix (M) | step3 | S-217, S-219 | BR-4 |
| I-1430 | perfil programs.migration (perfil: data_root) | step5 | S-230, S-072 | D-10 |
| I-1431 | gap G-18 -> componente workbranch open (P) | step3 | S-159, S-388 | D-10 |
| I-1432 | fora: BR-1 | step5 | S-379 | BR-1, O-4 |
| I-1433 | componente publication down (novo: BR-1) | step5 | S-388 | BR-1 |
| I-1469 | aiwp-cmds.sh bugfix analyze (P) | step5 | S-407 | BR-4 |
| I-1470 | aiwp-cmds.sh bugfix regularize (P) | step5 | S-002, S-412, S-406 | O-4, O-5 |
| I-1471 | aiwp-cmds.sh bugfix regularize (P: o par pela tabela do fluxo) | step5 | S-412, S-406 | O-5 |
| I-1472 | gap G-51 -> componente publication regularize (a ordem bugfix de qualquer alvo; trava) | step5 | S-412, S-406 | O-1 |
| I-1473 | gap G-50 -> componente publication regularize | step5 | S-412, S-406 | D-9 |
| I-1474 | gap G-50 -> componente publication regularize (perfil: a série, por `--carries`) | step5 | S-412, S-406 | BR-3 |
| I-1475 | gap G-50 -> componente publication regularize | step5 | S-412, S-406 | BR-1 |
| I-1476 | gap G-50 -> componente publication regularize (perfil: a mensagem) | step5 | S-412, S-406 | BR-1 |
| I-975 | perfil programs.migration (P: bugfix migration) | step5 | S-007, S-011 | O-4, O-5 |
| I-976 | aiwp-cmds.sh usage (M) | step5 | S-392 | um-comando |
| I-977 | aiwp-cmds.sh usage (P) | step5 | S-011, S-392 | um-comando |
| I-978 | perfil programs.migration (M: regra do nome do produto) | step5 | S-392 | BR-1 |
| I-979 | perfil programs.migration (M) | step5 | S-007, S-011 | BR-1 |
| I-980 | perfil programs.migration (novo: BR-1, o programa do perfil ausente) | step5 | S-392 | BR-1 |
| I-981 | perfil programs.migration (perfil: data_root) | step5 | S-007, S-011, S-229 | D-10 |
| I-982 | perfil programs.migration (perfil: data_root) | step5 | S-007, S-011 | D-10 |
| I-983 | perfil programs.migration (P: os caminhos do work por G-1) | step5 | S-011, S-392 | Gap 1 |
| I-984 | perfil programs.migration | step5 | S-233, S-011 | — |
| I-985 | perfil programs.migration (P) | step5 | S-392 | BR-1 |
| I-986 | perfil programs.migration | step5 | S-007, S-011 | — |
| I-987 | perfil scanner (perfil: data_root) | step5 | S-007, S-390 | D-8 |
| I-988 | perfil scanner | step4 | S-007 | D-8 |
| I-989 | perfil programs.migration | step5 | S-393 | — |
| I-990 | perfil programs.migration | step5 | S-234, S-011 | — |
| I-991 | perfil programs.migration | step5 | S-234, S-007, S-011 | — |
| I-992 | perfil programs.migration (perfil: data_root) | step5 | S-234, S-011 | D-10 |
| I-993 | perfil programs.migration | step5 | S-007, S-011 | — |
| I-994 | perfil programs.migration (perfil: data_root) | step5 | S-007, S-011 | D-10 |
| I-995 | perfil programs.migration | step5 | S-007, S-011 | — |
| I-996 | perfil after_open (perfil: data_root) | step5 | S-072 | Gap 7 |
| I-997 | perfil after_open (perfil: data_root) | step5 | S-007, S-011 | Gap 7 |
| I-998 | perfil programs.migration (novo: Gap 8, branch.<b>.start) | step5 | S-007, S-011 | Gap 8 |
| I-999 | perfil programs.migration | step5 | S-219 | D-10 |
| I-1000 | perfil programs.migration | step5 | S-198, S-235, S-212 | — |
| I-1001 | perfil programs.migration | step5 | S-235, S-206 | — |
| I-1002 | perfil programs.migration (perfil: usage) | step5 | S-230, S-206 | BR-3 |
| I-1003 | perfil programs.migration | step5 | S-227, S-206 | — |
| I-1004 | perfil programs.migration | step5 | S-222, S-223, S-206, S-224 | — |
| I-1005 | perfil programs.migration (perfil: data_root) | step5 | S-206, S-391 | D-10 |
| I-1006 | perfil programs.migration | step5 | S-232, S-228, S-224, S-226 | — |
| I-1007 | perfil programs.migration | step5 | S-231, S-226 | — |
| I-1008 | perfil programs.migration | step5 | S-232, S-390 | — |
| I-1009 | perfil programs.migration (perfil: data_root) | step5 | S-205, S-390 | D-10 |
| I-1010 | perfil programs.migration (novo: D-2, parâmetros e nunca o ambiente) | step5 | S-378 | D-2 |
| I-1434 | perfil programs.migration | step5 | S-236, S-237 | — |
| I-1011 | aiwp-cmds.sh qa | step5 | S-160 | D-10 |
| I-1012 | aiwp-cmds.sh usage | step5 | S-394 | D-10 |
| I-1013 | aiwp-cmds.sh qa | step5 | S-160 | D-10 |
| I-1014 | aiwp-cmds.sh qa | step5 | S-394 | D-10 |
| I-1015 | aiwp-cmds.sh qa | step5 | S-394 | D-10 |
| I-1016 | aiwp-cmds.sh qa | step5 | S-394 | D-10 |
| I-1017 | aiwp-cmds.sh qa | step5 | S-394 | D-10 |
| I-1018 | perfil bases | step5 | S-394 | Gap 2 |
| I-1019 | gap G-33 -> componente publication adopt | step3 | S-394 | D-10 |
| I-1020 | gap G-33 -> componente publication adopt | step3 | S-394 | D-10 |
| I-1021 | gap G-33 -> componente publication adopt | step3 | S-160 | D-10 |
| I-1022 | gap G-11 -> componente publication lock | step3 | S-395 | D-10 |
| I-1023 | gap G-33 -> componente publication adopt | step3 | S-395 | D-10 |
| I-1024 | perfil programs.flow_adopt | step5 | S-160, S-238, S-239 | D-10 |
| I-1025 | perfil programs.flow_adopt | step5 | S-395 | D-10 |
| I-1026 | gap G-33 -> componente publication adopt | step3 | S-160, S-238, S-239 | D-10 |
| I-1027 | gap G-33 -> componente publication adopt | step3 | S-160 | D-10 |
| I-1028 | gap G-33 -> componente publication adopt | step3 | S-395 | D-10 |
| I-1029 | gap G-33 -> componente publication adopt (novo: BR-1, só refs de rastreio) | step3 | S-160 | BR-1 |
| I-1030 | gap G-11 -> componente publication log | step3 | S-199 | D-10 |
| I-1031 | gap G-11 -> componente publication log | step3 | S-199 | D-10 |
| I-1032 | gap G-11 -> componente publication log | step3 | S-395 | D-10 |
| I-1033 | aiwp-cmds.sh qa | step5 | S-199 | D-10 |
| I-1034 | gap G-33 -> componente publication adopt | step3 | S-160 | D-10 |
| I-1035 | gap G-33 -> componente publication adopt (união) | step3 | S-395 | D-10 |
| I-1036 | componente workbranch hook post-commit (M) | step4 | S-290 | D-4 |
| I-1037 | componente workbranch hook post-rewrite (M) | step4 | S-015, S-101 | D-4 |
| I-1038 | componente workbranch hook post-rewrite | step4 | S-015, S-070 | — |
| I-1039 | gap G-44 e G-94 -> componente workbranch hook post-commit (M; perfil: publication.session_commit) | step3 | S-310 | O-5 |
| I-1040 | componente workbranch hook post-commit | step4 | S-310 | — |
| I-1041 | componente workbranch hook post-commit | step4 | S-015, S-068, S-016, S-069 | — |
| I-1042 | componente workbranch hook post-commit | step4 | S-015, S-310 | — |
| I-1043 | componente workbranch hook pre-commit (M) | step4 | S-290 | D-4 |
| I-1044 | gap G-16 -> componente workbranch hook pre-commit | step3 | S-240, S-309 | D-9 |
| I-1045 | gap G-44 -> componente workbranch hook pre-commit (M; perfil: publication.session_commit) | step3 | S-009 | O-5 |
| I-1046 | componente workbranch hook pre-commit | step4 | S-292 | — |
| I-1047 | componente workbranch hook pre-commit (P) | step4 | S-292 | D-3 |
| I-1048 | componente workbranch hook pre-commit | step4 | S-309 | — |
| I-1049 | gap G-87 -> componente workbranch hook pre-commit | step4 | S-240, S-020, S-060 | — |
| I-1050 | componente workbranch hook pre-commit | step4 | S-240, S-020 | — |
| I-1051 | componente workbranch hook pre-push (M) | step4 | S-290 | D-4 |
| I-1052 | componente workbranch hook pre-push | step4 | S-290 | — |
| I-1053 | componente workbranch hook pre-push (M) | step4 | S-017, S-311 | D-1 |
| I-1054 | componente workbranch hook pre-push | step4 | S-241, S-242, S-243 | — |
| I-1055 | gap G-44 e G-94 -> componente workbranch hook pre-push (M; perfil: publication.session_commit) | step3 | S-311 | O-5 |
| I-1056 | componente workbranch hook pre-push (P); gap G-98 -> componente flow | step4 | S-013, S-244, S-018 | D-3, D-4 |
| I-1057 | componente workbranch hook pre-push (P) | step4 | S-244, S-018 | D-4 |
| I-1058 | componente workbranch hook pre-push (P) | step4 | S-244, S-018 | D-4 |
| I-1059 | componente workbranch hook pre-push | step4 | S-244, S-017, S-018 | — |
| I-1060 | gap G-16 -> componente workbranch hook pre-push | step3 | S-245, S-041 | D-9 |
| I-1061 | componente workbranch hook pre-push | step4 | S-098, S-241 | D-6 |
| I-1062 | componente workbranch hook pre-push (M) | step4 | S-018, S-311 | D-1 |
| I-1063 | componente workbranch hook pre-push (P) | step4 | S-089, S-311 | BR-9, D-8 |
| I-1064 | gap G-85 -> componente workbranch hook pre-push | step4 | S-067, S-246, S-242 | — |
| I-1065 | componente workbranch hook pre-push (P) | step4 | S-013, S-099 | BR-9, D-8 |
| I-1066 | componente workbranch hook pre-push | step4 | S-013, S-018 | — |
| I-1435 | componente workbranch hook pre-commit | step4 | S-309 | — |
| I-1067 | gap G-25 -> componente workbranch leave | step3 | S-312 | D-9 |
| I-1068 | componente workbranch hook pre-push | step4 | S-013, S-247 | D-8 |
| I-1069 | perfil scanner | step4 | S-013 | D-8 |
| I-1070 | componente workbranch hook pre-push | step4 | S-013, S-246 | D-8 |
| I-1071 | gap G-25 -> componente workbranch leave | step3 | S-248 | BR-1 |
| I-1072 | perfil programs.scan_custom | step5 | S-007 | D-8 |
| I-1073 | perfil programs.scan_custom; gap G-103 -> aiwp-cmds.sh | step4 | S-079, S-078 | D-8 |
| I-1074 | fora: BR-9 (step6) | step6 | S-249, S-087 | BR-9 |
| I-1075 | fora: BR-9 (step6) | step6 | S-070, S-089 | BR-9 |
| I-1076 | fora: BR-9 (step6) | step6 | S-249 | BR-9 |
| I-1077 | fora: BR-9 (step6) | step6 | S-100 | BR-9 |
| I-1078 | fora: BR-9 (step6) | step6 | S-099, S-101, S-250 | BR-9 |
| I-1079 | fora: BR-9 (step6) | step6 | S-313 | BR-9 |
| I-1080 | fora: BR-9 (step6) | step6 | S-242 | BR-9 |
| I-1081 | fora: BR-9 (step6) | step6 | S-099, S-241 | BR-9 |
| I-1082 | fora: BR-9 (step6) | step6 | S-100 | BR-9 |
| I-1083 | fora: BR-9 (step6) | step6 | S-100, S-089 | BR-9 |
| I-1084 | fora: BR-9 (step6) | step6 | S-251 | BR-9 |
| I-1085 | gap G-16 -> componente workbranch hook pre-push | step3 | S-245, S-244, S-041 | D-9 |
| I-1086 | perfil programs.git_flow | step4 | S-396 | scripts, D-2 |
| I-1087 | componente workbranch hook pre-commit | step4 | S-240, S-244, S-018, S-020 | — |
| I-1088 | componente workbranch push (novo: D-5) | step4 | S-396 | D-5 |
| I-1089 | componente workbranch open (novo: Gap 8, branch.<b>.session) | step4 | S-043, S-044, S-045 | Gap 8 |
| I-1090 | gap G-22 -> componente workbranch status (P) | step3 | S-043, S-045 | D-10 |
| I-1091 | gap G-8 -> componente workbranch record (novo: Gap 8) | step3 | S-396, S-413 | Gap 8 |
| I-1092 | perfil after_open | step4 | S-021 | Gap 7 |
| I-1093 | perfil after_open | step4 | S-021 | Gap 7 |
| I-1094 | perfil after_open | step4 | S-021 | Gap 7 |
| I-1095 | perfil after_open | step4 | S-021 | Gap 7 |
| I-1096 | perfil after_open | step4 | S-063, S-022 | Gap 7 |
| I-1097 | gap G-22 -> componente workbranch stop-check | step3 | S-024 | D-4 |
| I-1098 | gap G-22 -> componente workbranch stop-check | step3 | S-024 | D-4 |
| I-1099 | gap G-22 -> componente workbranch stop-check | step3 | S-108, S-109 | D-4 |
| I-1100 | gap G-22 -> componente workbranch stop-check | step3 | S-024, S-043 | D-4 |
| I-1101 | gap G-22 -> componente workbranch stop-check | step3 | S-043 | D-4 |
| I-1102 | gap G-22 -> componente workbranch stop-check | step3 | S-024 | D-4 |
| I-1103 | script do lado P aiwp-stack.sh | step4 | S-397 | — |
| I-1104 | script do lado P aiwp-stack.sh | step4 | S-025 | — |
| I-1105 | script do lado P aiwp-stack.sh | step4 | S-025 | — |
| I-1106 | script do lado P aiwp-stack.sh | step4 | S-397 | — |
| I-1107 | script do lado P lib/env.sh | step7 | S-252 | — |
| I-1108 | script do lado P lib/env.sh | step7 | S-252 | — |
| I-1109 | script do lado P lib/env.sh | step7 | S-314 | — |
| I-1110 | script do lado P lib/env.sh | step7 | S-314 | — |
| I-1111 | script do lado P lib/projects.sh | step7 | S-253 | — |
| I-1112 | script do lado P lib/projects.sh | step7 | S-254 | — |
| I-1113 | script do lado P lib/projects.sh | step7 | S-253, S-255 | — |
| I-1114 | script do lado P lib/projects.sh | step7 | S-256, S-257 | — |
| I-1115 | componente workbranch open (perfil: env_files) | step4 | S-046 | BR-1 |
| I-1116 | script do lado P lib/projects.sh | step7 | S-254, S-255 | — |
| I-1117 | script do lado P lib/projects.sh (P) | step5 | S-315 | D-2, BR-4 |
| I-1118 | script do lado P lib/projects.sh | step7 | S-314 | — |
| I-1119 | script do lado P lib/projects.sh | step7 | S-314 | — |
| I-1120 | componente workbranch open | step4 | S-289 | — |
| I-1121 | componente workbranch open | step4 | S-289 | — |
| I-1122 | componente workbranch open | step4 | S-019, S-060 | — |
| I-1123 | componente workbranch open | step4 | S-289 | — |
| I-1124 | componente workbranch open (união) | step4 | S-019, S-060 | O-5 |
| I-1125 | componente index index-driver.sh (perfil: programs.index_driver_lib) | step4 | S-342 | scripts, D-2 |
| I-1126 | gap G-30 -> componente index index-driver.sh | step3 | S-342 | BR-1, BR-4 |
| I-1127 | gap G-30 -> componente index index-driver.sh | step3 | S-258, S-342 | BR-1, BR-4 |
| I-1128 | componente workbranch open | step4 | S-258, S-071 | — |
| I-1129 | componente index index-driver.sh | step4 | S-258, S-342 | — |
| I-1130 | gap G-89 -> componente workbranch run | step4 | S-258, S-071 | — |
| I-1131 | gap G-89 -> componente workbranch run | step4 | S-258, S-071 | — |
| I-1132 | gap G-3 -> componente workbranch step | step3 | S-148, S-142 | Gap 3 |
| I-1133 | gap G-3 e G-100 -> componente workbranch merged | step3 | S-141, S-142 | Gap 3 |
| I-1134 | componente workbranch transition.commit | step4 | S-259 | BR-1 |
| I-1135 | componente workbranch transition.commit (M) | step4 | S-259 | BR-1, D-10 |
| I-1136 | componente workbranch transition.rollback | step4 | S-259 | BR-1 |
| I-1137 | perfil publication.version_commit (perfil: data_root) | step5 | S-260 | D-4, BR-3 |
| I-1138 | gap G-68 -> componente workbranch transition.commit (M) | step4 | S-029, S-142 | BR-1, D-10 |
| I-1139 | gap G-3 -> componente workbranch step (perfil: data_root) | step3 | S-029, S-142 | Gap 3, BR-3 |
| I-1140 | gap G-8 -> componente workbranch transition.commit | step3 | S-031, S-030, S-033 | Gap 8, BR-4 |
| I-1141 | gap G-54 e G-61 e G-68 e G-77 e G-86 -> componente workbranch transition.commit (M) | step4 | S-083, S-154, S-029, S-102 | D-10, Gap 8 |
| I-1142 | gap G-10 -> componente publication promote | step3 | S-166, S-009 | — |
| I-1143 | gap G-51 -> componente publication order-check (além de G-10) | step5 | S-166, S-352, S-204, S-203 | — |
| I-1144 | gap G-10 -> componente publication promote (P) | step3 | S-166, S-352 | D-2 |
| I-1145 | gap G-10 -> componente publication promote | step3 | S-352 | — |
| I-1146 | gap G-10 -> componente publication promote | step3 | S-352 | — |
| I-1147 | gap G-10 -> componente publication promote | step3 | S-166, S-009 | — |
| I-1148 | perfil publication.orders: a ponte de `lib/` que o perfil nomeia lê o arquivo de ordens da sessão (linhas com tab) e o entrega a `--order` em linhas JSON, e grava `promoted`/`fixed` de volta depois de `order spent:` (perfil: publication.orders) | step5 | S-261, S-353 | BR-3 |
| I-1149 | perfil publication.orders: a ponte de `lib/` que o perfil nomeia lê o arquivo de ordens da sessão (linhas com tab) e o entrega a `--order` em linhas JSON, e grava `promoted`/`fixed` de volta depois de `order spent:` | step5 | S-353 | BR-3 |
| I-1150 | gap G-10 -> componente publication promote | step3 | S-166, S-352 | — |
| I-1151 | gap G-10 -> componente publication promote | step3 | S-169, S-009 | — |
| I-1152 | gap G-10 -> componente publication promote | step3 | S-166, S-009 | — |
| I-1153 | gap G-10 -> componente publication promote (perfil: usage) | step3 | S-009, S-352 | BR-3 |
| I-1154 | perfil publication.orders: a ponte de `lib/` que o perfil nomeia lê o arquivo de ordens da sessão (linhas com tab) e o entrega a `--order` em linhas JSON, e grava `promoted`/`fixed` de volta depois de `order spent:` (perfil: publication.orders) | step5 | S-166, S-353 | BR-3 |
| I-1155 | gap G-10 -> componente publication promote (P) | step3 | S-169, S-009 | O-1 |
| I-1156 | gap G-10 -> componente publication promote | step3 | S-169, S-009 | — |
| I-1477 | gap G-51 -> componente publication order-check | step5 | S-204, S-203 | — |
| I-1157 | gap G-11 -> componente publication promote | step3 | S-158, S-355 | — |
| I-1158 | gap G-11 -> componente publication promote | step3 | S-355 | — |
| I-1159 | gap G-11 -> componente publication promote | step3 | S-158, S-355 | — |
| I-1160 | gap G-11 -> componente publication promote | step3 | S-167, S-355 | — |
| I-1161 | gap G-11 -> componente publication promote | step3 | S-354 | — |
| I-1162 | gap G-11 -> componente publication promote | step3 | S-262, S-354 | — |
| I-1163 | gap G-11 -> componente publication promote | step3 | S-262, S-263, S-354 | — |
| I-1164 | gap G-11 -> componente publication promote (P) | step3 | S-354 | D-10 |
| I-1165 | gap G-11 -> componente publication promote (P) | step3 | S-158, S-355 | BR-3 |
| I-1166 | gap G-11 -> componente publication promote | step3 | S-158, S-354 | — |
| I-1167 | gap G-11 -> componente publication promote | step3 | S-158, S-355 | — |
| I-1436 | gap G-11 -> componente publication promote (P); no step5 o comando `gate` do perfil do produto roda sob `publication lock` da mesma pasta, e as duas travas se excluem | step3 | S-262, S-356 | O-1 |
| I-1168 | gap G-12 -> componente publication promote | step3 | S-361 | — |
| I-1169 | gap G-12 -> componente publication promote | step3 | S-361 | — |
| I-1170 | gap G-38 -> componente publication promote | step3 | S-362 | — |
| I-1171 | componente publication promote | step5 | S-362 | — |
| I-1172 | gap G-12 -> componente publication promote | step3 | S-264, S-361 | — |
| I-1173 | gap G-12 -> componente publication promote | step3 | S-361 | — |
| I-1174 | gap G-12 -> componente publication promote | step3 | S-167, S-361 | — |
| I-1175 | componente publication promote | step5 | S-158, S-009 | — |
| I-1176 | gap G-12 -> componente publication promote | step3 | S-167, S-361 | — |
| I-1177 | gap G-12 -> componente publication promote | step3 | S-009, S-170 | — |
| I-1178 | gap G-39 -> componente publication promote (união) | step3 | S-167, S-363 | D-10 |
| I-1179 | gap G-12 -> componente publication promote | step3 | S-090 | — |
| I-1478 | gap G-49 -> componente publication fix (a mensagem de cada tag) | step5 | S-200, S-413 | BR-1 |
| I-1180 | gap G-14 -> componente publication promote (perfil: publication.version_commit) | step3 | S-158, S-009 | O-5 |
| I-1181 | perfil publication.version_commit (perfil: publication.version_commit) | step5 | S-158, S-170 | BR-3 |
| I-1182 | perfil publication.version_commit (perfil: publication.version_commit) | step5 | S-169, S-173 | BR-3 |
| I-1183 | gap G-14 -> componente publication promote | step3 | S-375 | — |
| I-1184 | gap G-14 -> componente publication promote | step3 | S-167 | — |
| I-1185 | gap G-14 -> componente publication promote | step3 | S-158 | — |
| I-1186 | componente publication prove | step5 | S-158 | — |
| I-1187 | gap G-41 -> componente publication prove | step3 | S-158 | — |
| I-1188 | componente publication prove | step5 | S-158 | — |
| I-1189 | componente publication promote (novo: BR-1) | step5 | S-265, S-188, S-398 | BR-1 |
| I-1479 | componente publication promote (novo: BR-1; o push uma ref por vez de feat/publication-push-fallback, que o step5 junta) | step5 | S-265, S-179, S-398, S-188 | BR-1 |
| I-1190 | gap G-37 -> componente publication check | step3 | S-266, S-009 | — |
| I-1191 | gap G-37 -> componente publication check | step3 | S-266, S-009 | — |
| I-1192 | gap G-37 -> componente publication check | step3 | S-266, S-363 | — |
| I-1193 | gap G-37 -> componente publication check (P) | step3 | S-375 | D-10 |
| I-1194 | gap G-37 -> componente publication check | step3 | S-266, S-009 | — |
| I-1195 | script do lado P aiwp-gate.sh | step4 | S-267 | — |
| I-1196 | gap G-37 -> componente publication check | step3 | S-266, S-370 | — |
| I-1197 | gap G-37 -> componente publication check | step3 | S-266, S-370 | — |
| I-1198 | gap G-37 -> componente publication check (M) | step3 | S-158, S-009 | D-10 |
| I-1199 | gap G-10 -> componente publication promote (P) | step3 | S-353 | O-1 |
| I-1200 | componente publication status | step5 | S-266, S-370 | BR-1 |
| I-1201 | componente publication status | step5 | S-266, S-187 | BR-1 |
| I-1202 | gap G-13 -> componente publication status | step3 | S-370 | — |
| I-1203 | gap G-50 -> componente publication status | step5 | S-266, S-370, S-406, S-413 | BR-1 |
| I-1480 | gap G-50 -> componente publication status | step5 | S-406, S-216, S-413 | BR-1 |
| I-1481 | gap G-50 -> componente publication down (o branch mais baixo da cadeia do fluxo) | step5 | S-200 | BR-1 |
| I-1204 | script do lado P aiwp-gate.sh | step4 | S-268, S-374 | — |
| I-1205 | script do lado P aiwp-gate.sh | step4 | S-268, S-374 | — |
| I-1206 | gap G-38 -> componente publication promote | step3 | S-362 | — |
| I-1207 | componente publication promote (novo: O-2) | step5 | S-265, S-363 | O-2 |
| I-1208 | script do lado P aiwp-gate.sh | step4 | S-208 | — |
| I-1209 | script do lado P aiwp-gate.sh | step4 | S-208 | — |
| I-1210 | script do lado P aiwp-gate.sh | step4 | S-268, S-374 | — |
| I-1211 | gap G-35 -> componente publication fix | step3 | S-268, S-374 | — |
| I-1212 | script do lado P aiwp-gate.sh | step4 | S-269 | — |
| I-1213 | gap G-39 -> componente publication promote | step3 | S-167, S-270, S-363 | — |
| I-1214 | script do lado P aiwp-gate.sh | step4 | S-271 | — |
| I-1215 | script do lado P aiwp-gate.sh | step4 | S-272 | — |
| I-1216 | componente publication promote (novo: BR-1) | step5 | S-273, S-367 | D-10 |
| I-1217 | gap G-13 -> componente publication promote | step3 | S-185, S-187 | — |
| I-1218 | gap G-13 -> componente publication promote | step3 | S-185, S-187 | — |
| I-1219 | gap G-13 -> componente publication promote | step3 | S-185, S-187 | — |
| I-1220 | gap G-13 -> componente publication promote | step3 | S-185, S-187 | — |
| I-1221 | gap G-13 -> componente publication promote | step3 | S-185, S-187 | — |
| I-1222 | gap G-13 -> componente publication promote | step3 | S-185, S-188 | — |
| I-1223 | gap G-13 -> componente publication down | step3 | S-210 | — |
| I-1224 | gap G-13 -> componente publication promote | step3 | S-187 | — |
| I-1225 | gap G-13 -> componente publication promote (perfil: usage) | step3 | S-187, S-188 | — |
| I-1226 | gap G-13 -> componente publication promote | step3 | S-187 | — |
| I-1227 | componente publication promote (novo: O-5) | step5 | S-158, S-009 | O-5 |
| I-1228 | gap G-12 -> componente publication promote | step3 | S-264, S-009 | — |
| I-1229 | gap G-14 -> componente publication promote (P) | step3 | S-167, S-009 | D-10 |
| I-1230 | gap G-38 -> componente publication promote | step3 | S-362 | — |
| I-1231 | componente publication promote (novo: BR-1) | step5 | S-265, S-188 | BR-1 |
| I-1232 | gap G-11 -> componente publication promote | step3 | S-158 | — |
| I-1233 | gap G-39 -> componente publication promote | step3 | S-158, S-363 | — |
| I-1234 | componente publication promote (novo: BR-1) | step5 | S-167 | BR-1 |
| I-1235 | fora: BR-9 (step6) | step6 | S-165 | BR-9 |
| I-1236 | fora: BR-9 (step6) | step6 | S-165 | BR-9 |
| I-1237 | fora: BR-9 (step6) | step6 | S-373 | BR-9 |
| I-1238 | gap G-14 -> componente publication promote (novo: O-5) | step3 | S-009 | O-5 |
| I-1239 | componente publication promote (novo: BR-1) | step5 | S-009, S-188 | BR-1 |
| I-1437 | gap G-43 -> componente publication promote | step3 | S-362 | — |
| I-1240 | perfil publication.plan (perfil: publication.plan) | step5 | S-158, S-183 | BR-3 |
| I-1241 | perfil publication.plan | step5 | S-171, S-163 | — |
| I-1242 | perfil publication.plan | step5 | S-158 | — |
| I-1243 | componente publication prove | step5 | S-171 | — |
| I-1244 | aiwp-cmds.sh mensagem da rota de uma prova que falhou (união) | step5 | S-171, S-401 | D-10 |
| I-1245 | gap G-41 -> componente publication prove | step3 | S-163 | — |
| I-1246 | componente publication prove (novo: BR-1) | step5 | S-167 | BR-1 |
| I-1247 | perfil publication.plan | step5 | S-009, S-170 | — |
| I-1248 | perfil publication.plan | step5 | S-009, S-170 | — |
| I-1249 | perfil publication.plan (novo: BR-1) | step5 | S-183 | BR-1 |
| I-1250 | perfil publication.plan | step5 | S-183 | — |
| I-1251 | fora: BR-1 | step5 | S-360 | BR-1 |
| I-1252 | componente publication promote (novo: BR-1) | step5 | S-009, S-090 | BR-1 |
| I-1253 | componente publication prove (novo: BR-1) | step5 | S-009 | BR-1 |
| I-1254 | componente publication prove (novo: O-5) | step5 | S-090 | O-5 |
| I-1255 | componente publication prove (novo: BR-1) | step5 | S-090 | BR-1 |
| I-1256 | componente publication promote (novo: BR-1) | step5 | S-009 | BR-1 |
| I-1257 | perfil publication.plan | step5 | S-376 | — |
| I-1482 | perfil publication.plan (os testes de execute-before-commit.sh, rodados pelo record) | step5 | S-091, S-203, S-206 | O-5 |
| I-1258 | gap G-12 -> componente publication promote (perfil: publication.flow) | step3 | S-169, S-009 | BR-1 |
| I-1259 | gap G-12 -> componente publication promote | step3 | S-009 | — |
| I-1260 | gap G-12 -> componente publication promote (perfil: publication.flow) | step3 | S-183 | — |
| I-1261 | gap G-12 -> componente publication promote | step3 | S-009 | — |
| I-1262 | gap G-12 -> componente publication promote | step3 | S-170 | — |
| I-1263 | perfil publication.version_commit | step5 | S-359 | — |
| I-1264 | perfil publication.version_commit | step5 | S-009 | — |
| I-1265 | perfil publication.version_commit | step5 | S-359 | — |
| I-1266 | perfil publication.version_commit | step5 | S-359 | — |
| I-1267 | perfil publication.version_commit | step5 | S-358 | — |
| I-1268 | perfil publication.version_commit | step5 | S-009 | — |
| I-1269 | perfil publication.version_commit | step5 | S-170 | — |
| I-1270 | perfil publication.version_commit | step5 | S-009 | — |
| I-1271 | perfil publication.version_commit | step5 | S-009 | — |
| I-1272 | perfil publication.version_commit | step5 | S-169 | — |
| I-1273 | perfil programs.release_plan (P) | step5 | S-161, S-170 | D-10 |
| I-1274 | gap G-42 -> componente workbranch release | step3 | S-173 | — |
| I-1275 | gap G-29 -> componente index reached | step3 | S-173 | — |
| I-1276 | gap G-42 -> componente workbranch release | step3 | S-176 | — |
| I-1277 | gap G-42 -> componente workbranch release | step3 | S-360 | — |
| I-1278 | gap G-42 -> componente workbranch release | step3 | S-176 | — |
| I-1279 | gap G-42 -> componente workbranch release | step3 | S-176 | — |
| I-1280 | aiwp-cmds.sh usage | step5 | S-377 | um-comando |
| I-1281 | gap G-11 -> componente publication log | step3 | S-381 | D-10 |
| I-1282 | gap G-1 -> componente workbranch status | step3 | S-381 | Gap 1 |
| I-1283 | gap G-1 -> componente workbranch status | step3 | S-159 | Gap 1 |
| I-1284 | perfil programs.flow_bugfix | step5 | S-381 | D-10 |
| I-1285 | gap G-11 -> componente publication log | step3 | S-201 | D-10 |
| I-1286 | gap G-11 -> componente publication log | step3 | S-201 | D-10 |
| I-1287 | perfil publication.version_commit | step5 | S-159 | D-10 |
| I-1288 | componente publication fix | step5 | S-211 | BR-1 |
| I-1289 | componente workbranch close (novo: Gap 6) | step5 | S-209 | Gap 6 |
| I-1483 | gap G-49 -> componente publication fix (a mensagem de cada tag) | step5 | S-201, S-402 | BR-1 |
| I-1290 | aiwp-cmds.sh bugfix plan | step5 | S-159 | O-5 |
| I-1291 | perfil programs.migration | step5 | S-007 | O-5 |
| I-1292 | perfil programs.migration (P: ausente, a descida segue pelo código) | step5 | S-392 | D-10 |
| I-1293 | perfil programs.flow_bugfix | step5 | S-381 | D-10 |
| I-1294 | aiwp-cmds.sh bugfix publish | step5 | S-159 | O-5 |
| I-1295 | componente publication down | step5 | S-159 | BR-1 |
| I-1296 | gap G-18 -> componente workbranch open | step3 | S-159 | D-10 |
| I-1297 | componente publication down (novo: O-6) | step5 | S-215 | O-6 |
| I-1484 | aiwp-cmds.sh bugfix down (a tag que o passo carrega; o remoto vem do perfil) | step5 | S-403 | BR-4 |
| I-1298 | gap G-50 -> componente publication down (o passo dado pela tag de descida, nunca pelo conteúdo) | step5 | S-216, S-406 | D-9 |
| I-1299 | componente publication status | step5 | S-159, S-407 | BR-1 |
| I-1300 | componente publication status | step5 | S-199 | BR-1 |
| I-1301 | gap G-18 -> componente workbranch open | step3 | S-201 | D-10 |
| I-1302 | perfil programs.migration | step5 | S-230 | D-10 |
| I-1303 | componente publication down | step5 | S-225, S-403 | BR-1 |
| I-1304 | componente publication down | step5 | S-159 | BR-1 |
| I-1305 | gap G-37 -> componente publication down | step3 | S-216, S-404 | D-9 |
| I-1485 | aiwp-cmds.sh bugfix down (o laço de close; o held por G-52) | step5 | S-409, S-216 | BR-4 |
| I-1306 | componente publication down | step5 | S-159 | BR-1 |
| I-1307 | aiwp-cmds.sh bugfix down | step5 | S-159 | O-4 |
| I-1486 | aiwp-cmds.sh bugfix analyze; gap G-50 -> componente publication regularize | step5 | S-407, S-406 | BR-4 |
| I-1308 | perfil programs.migration | step5 | S-230, S-011 | — |
| I-1309 | perfil after_open (perfil: data_root) | step5 | S-072 | Gap 7 |
| I-1310 | perfil programs.migration (perfil: data_root) | step5 | S-234 | D-10 |
| I-1311 | perfil programs.migration | step5 | S-234, S-011 | — |
| I-1312 | perfil programs.migration (P: os caminhos do work por G-1, mesmo com o fix fechado) | step5 | S-007, S-011 | Gap 1 |
| I-1313 | perfil programs.migration | step5 | S-007, S-011 | — |
| I-1314 | perfil programs.migration | step5 | S-007, S-011 | — |
| I-1315 | perfil programs.migration | step5 | S-007, S-011 | — |
| I-1316 | perfil programs.migration | step5 | S-378 | — |
| I-1317 | perfil programs.migration | step5 | S-235, S-206 | — |
| I-1318 | perfil programs.migration | step5 | S-223, S-206 | — |
| I-1319 | perfil programs.migration | step5 | S-227, S-206 | — |
| I-1320 | perfil programs.migration | step5 | S-232, S-219 | — |
| I-1321 | perfil programs.migration (perfil: data_root) | step5 | S-205, S-390 | D-10 |
| I-1322 | perfil programs.migration | step5 | S-230, S-219 | — |
| I-1323 | perfil programs.migration | step5 | S-205, S-206 | — |
| I-1324 | perfil programs.migration | step5 | S-231, S-226 | — |
| I-1325 | perfil programs.migration | step5 | S-197, S-206 | — |
| I-1326 | perfil programs.migration | step5 | S-230, S-206 | — |
| I-1327 | perfil programs.migration | step5 | S-222, S-224 | — |
| I-1328 | perfil programs.migration | step5 | S-232, S-224 | — |
| I-1329 | perfil programs.migration | step5 | S-223, S-206 | — |
| I-1330 | perfil programs.migration | step5 | S-227, S-390 | — |
| I-1331 | perfil programs.migration | step5 | S-228, S-229 | — |
| I-1332 | perfil programs.migration | step5 | S-222, S-206 | — |
| I-1438 | perfil programs.migration (novo: D-2, parâmetros e nunca o ambiente) | step5 | S-378 | D-2 |
| I-1333 | componente workbranch start (M) | step4 | S-076, S-012 | D-10 |
| I-1334 | componente workbranch start | step4 | S-274 | — |
| I-1335 | gap G-28 -> componente workbranch start (união) | step3 | S-049, S-274 | D-10 |
| I-1336 | gap G-32 -> componente workbranch start | step3 | S-274, S-012 | D-10, D-11 |
| I-1337 | gap G-28 -> componente workbranch start | step3 | S-049 | BR-4 |
| I-1338 | componente workbranch start (M) | step4 | S-275, S-347 | D-10 |
| I-1339 | componente workbranch start (M) | step4 | S-049, S-275 | D-10 |
| I-1340 | componente workbranch start (M) | step4 | S-343 | D-10 |
| I-1341 | componente workbranch start (M) | step4 | S-076, S-012 | D-10 |
| I-1342 | componente workbranch start (M) | step4 | S-049, S-077 | D-10 |
| I-1343 | componente workbranch start (M) | step4 | S-343 | D-10 |
| I-1344 | componente workbranch start | step4 | S-049 | — |
| I-1345 | componente workbranch start (perfil: wording) | step4 | S-049, S-055, S-077, S-056 | BR-3 |
| I-1346 | componente workbranch start | step4 | S-077 | — |
| I-1347 | componente workbranch start (união) | step4 | S-055, S-056 | D-10 |
| I-1348 | gap G-20 -> componente workbranch start (perfil: data_root) | step3 | S-081, S-080, S-079, S-078, S-275 | D-8, BR-3, BR-4 |
| I-1349 | gap G-20 -> componente workbranch start (perfil: data_root) | step3 | S-081 | BR-3, BR-4 |
| I-1350 | componente workbranch start (M) | step4 | S-076, S-012 | D-10 |
| I-1351 | componente workbranch start | step4 | S-055, S-056 | — |
| I-1352 | gap G-32 -> componente workbranch start (M) | step3 | S-076, S-012 | D-10 |
| I-1353 | componente workbranch open (união) | step4 | S-049, S-050 | D-10 |
| I-1354 | gap G-3 -> componente workbranch open (perfil: data_root) | step3 | S-033 | Gap 3, BR-3 |
| I-1355 | perfil after_open | step4 | S-344 | Gap 7 |
| I-1356 | gap G-8 e G-68 -> componente workbranch transition.commit | step3 | S-083 | Gap 8, BR-4 |
| I-1357 | componente workbranch open (perfil: data_root) | step4 | S-076, S-012 | BR-3 |
| I-1358 | gap G-26 -> componente workbranch repair | step3 | S-031, S-032 | — |
| I-1359 | gap G-26 -> componente workbranch repair | step3 | S-345 | — |
| I-1360 | gap G-26 -> componente workbranch repair (perfil: index_args) | step3 | S-031, S-032 | BR-3 |
| I-1361 | gap G-26 -> componente workbranch repair (M) | step3 | S-031, S-032 | D-10 |
| I-1362 | gap G-26 -> componente workbranch repair | step3 | S-031, S-032 | — |
| I-1363 | gap G-26 -> componente workbranch repair (perfil: data_root) | step3 | S-031, S-032 | BR-3 |
| I-1364 | gap G-26 -> componente workbranch repair (perfil: usage, wording) | step3 | S-031, S-032 | BR-3 |
| I-1365 | gap G-29 -> componente index repairs (perfil: index_args) | step3 | S-031, S-032 | BR-3 |
| I-1439 | gap G-26 -> componente workbranch repair (M) | step3 | S-345 | D-10 |
| I-1366 | componente workbranch transition.commit (perfil: data_root) | step4 | S-076, S-012 | BR-3, D-10 |
| I-1367 | componente workbranch transition.commit (união) | step4 | S-343 | D-10 |
| I-1368 | componente workbranch transition.commit (perfil: data_root) | step4 | S-276, S-277, S-278, S-111 | BR-3 |
| I-1369 | componente workbranch transition.commit | step4 | S-012 | — |
| I-1370 | componente workbranch transition.commit | step4 | S-347 | — |
| I-1371 | componente workbranch transition.commit (M) | step4 | S-276, S-343 | D-10 |
| I-1372 | gap G-45 -> componente workbranch transition (perfil: test_points) | step3 | S-279, S-280, S-281, S-282 | BR-1 |
| I-1373 | componente workbranch transition.commit (M) | step4 | S-279, S-343 | D-10 |
| I-1374 | componente workbranch transition.commit (M) | step4 | S-343 | D-10 |
| I-1375 | componente workbranch transition.commit (M) | step4 | S-076, S-283 | BR-1, D-10 |
| I-1376 | componente workbranch transition.commit (M) | step4 | S-082, S-283 | BR-1, D-10 |
| I-1377 | componente workbranch transition.rollback (M) | step4 | S-082, S-112, S-282, S-279 | BR-1, D-10 |
| I-1378 | componente workbranch transition.commit (M) | step4 | S-282, S-343 | D-10 |
| I-1379 | componente workbranch transition.commit (M) | step4 | S-082, S-283, S-280 | D-10 |
| I-1380 | componente workbranch transition.commit (M) | step4 | S-076, S-281 | D-10 |
| I-1381 | gap G-79 -> componente workbranch transition.commit (perfil: data_root) | step4 | S-083, S-284 | dono (2026-12-22) |
| I-1382 | gap G-8 e G-68 -> componente workbranch transition.commit | step3 | S-083, S-154 | Gap 8, BR-4 |
| I-1383 | fora: BR-1 | step4 | S-151 | BR-1 |
| I-1384 | gap G-73 -> componente workbranch transition.commit | step4 | S-076, S-102, S-343 | — |
| I-1385 | gap G-63 -> componente workbranch discard (M) | step4 | S-102, S-110, S-111 | D-10 |
| I-1386 | componente workbranch discard (novo: BR-1) | step4 | S-102, S-112, S-110 | BR-1 |
| I-1387 | gap G-63 -> componente workbranch discard | step4 | S-346 | — |
| I-1388 | gap G-63 -> componente workbranch discard (novo: BR-1) | step4 | S-111, S-346 | BR-1 |
| I-1389 | componente workbranch discard (novo: BR-1) | step4 | S-102, S-110 | BR-1 |
| I-1390 | gap G-6 e G-105 -> componente workbranch start-over (perfil: data_root) | step3 | S-113 | Gap 6, BR-3 |
| I-1440 | gap G-31 -> componente workbranch transition.commit (P) | step3 | S-076, S-143, S-031, S-029, S-347 | BR-4 |
| I-1441 | componente workbranch transition.commit (P) | step4 | S-347 | BR-1 |
| I-1442 | fora: BR-1 | step4 | S-346 | BR-1 |
| I-1443 | fora: O-3 | step4 | S-332 | O-3 |
| I-1391 | perfil commands.publish | step4 | S-122 | Gap 7, um-comando |
| I-1392 | script do lado M caw-publish.sh | step4 | S-122 | — |
| I-1393 | script do lado M caw-publish.sh | step4 | S-122 | — |
| I-1394 | script do lado M caw-publish.sh | step4 | S-122 | — |
| I-1395 | script do lado M caw-publish.sh | step4 | S-122 | — |
| I-1396 | script do lado M caw-publish.sh | step4 | S-122 | — |
| I-1397 | script do lado M caw-publish.sh | step4 | S-122 | — |
| I-1398 | script do lado M caw-publish.sh | step4 | S-122, S-123 | BR-1 |
| I-1399 | script do lado M caw-publish.sh | step4 | S-122 | — |
| I-1400 | script do lado M caw-publish.sh | step4 | S-122 | — |
| I-1444 | script do lado M caw-publish.sh | step4 | S-323 | — |
| I-1445 | fora: D-2 | step7 | S-348 | D-2 |
| I-1446 | fora: D-5 | step7 | S-348 | D-5 |
| I-1447 | componente workbranch open (novo: D-10) | step7 | S-348 | D-10 |
| I-1448 | componente workbranch run (P) | step4 | S-084, S-062 | BR-1 |
| I-1449 | fora: D-2 | step7 | S-348 | D-2 |

### 3.3 Gaps

O que um componente não tem e uma linha precisa. Cada gap é construído no step3, em `components/scripts/`, por um agente
sem contexto, com o brief abaixo como única entrada (BR-1), e chamado depois no step nomeado; G-47 a G-114, achados na
atualização e nas construções do step4 e do step5, são construídos da mesma forma no próprio step que os chama. Os briefs estão em inglês;
cada um diz a tarefa, as entradas e saídas, os códigos de saída e as verificações de aceitação, sem contexto deste
request. "Linhas" conta as linhas de 3.2 que citam o gap (para G-1 a G-8, também a decisão `Gap n`; para G-9, as
linhas cujo destino é um campo do perfil que só a entrada lê).

| Gap | Componente | O que falta | Linhas | Chamado em |
| --- | --- | --- | --- | --- |
| G-1 | workbranch | vários repositórios numa work | 32 | step4 |
| G-2 | workbranch | o nome do clone pelas pastas base | 16 | step4 |
| G-3 | workbranch e index | as steps de uma request | 55 | step4 |
| G-4 | workbranch | archive | 10 | step4 |
| G-5 | workbranch | drop com o motivo opcional | 7 | step4 |
| G-6 | workbranch | start over e close apagam a branch remota com lease | 16 | step4 |
| G-7 | workbranch | programas do perfil em pontos fixos | 57 | step4 |
| G-8 | workbranch | o registro com as chaves de um lado e a adoção dos registros antigos | 25 | step4 |
| G-9 | workbranch | o perfil carrega campos do chamador | 220 | step4 |
| G-10 | publication | a ordem do dono | 24 | step5 |
| G-11 | publication | a trava e o log de uma operação | 37 | step5 |
| G-12 | publication | as tags dadas pelo chamador, várias séries numa publicação | 20 | step5 |
| G-13 | publication | a rota de pull request de um branch protegido | 29 | step5 |
| G-14 | publication | publicar um commit de versão dado | 21 | step5 |
| G-15 | workbranch | o padrão do nome da work | 7 | step4 |
| G-16 | workbranch | as travas de sessão decididas por um programa | 4 | step4 |
| G-17 | workbranch | reabrir um caminho que já existe | 6 | step4 |
| G-18 | workbranch | o caminho de uma descida aberto pelo fluxo | 16 | step5 |
| G-19 | workbranch | repositório sem remoto e o início local | 3 | step4 |
| G-20 | workbranch | a request escrita à mão, com a varredura de segredos antes do commit | 9 | step4 |
| G-21 | workbranch | retomar um commit de transição que ficou sem push | 1 | step4 |
| G-22 | workbranch | status com o dono e o que o Stop hook precisa | 14 | step4 |
| G-23 | workbranch | o contexto de index status | 8 | step4 |
| G-24 | workbranch | close confere os outros arquivos da work | 4 | step4 |
| G-25 | workbranch | julgar uma faixa de commits sem remoto | 3 | step4 |
| G-26 | workbranch | repair | 10 | step4 |
| G-27 | workbranch | merged com a request, o sha julgado e as recusas | 8 | step4 |
| G-28 | workbranch | as formas do nome de uma request | 5 | step4 |
| G-29 | index | os comandos que os dois lados usam | 6 | step4 |
| G-30 | index | o nome do merge driver | 2 | step4 |
| G-31 | workbranch | as opções de um commit de transição | 4 | step4 |
| G-32 | workbranch | start com a branch | 2 | step4 |
| G-33 | publication | a adoção de uma branch da cadeia | 12 | step5 |
| G-34 | publication | publicar um fix sem a descida | 1 | step5 |
| G-35 | publication | o fix carrega só os próprios commits | 3 | step5 |
| G-36 | publication | os merge drivers na descida | 1 | step5 |
| G-37 | publication | a verificação de fechamento | 15 | step5 |
| G-38 | publication | um repositório sem remoto | 7 | step5 |
| G-39 | publication | os branches locais seguem a publicação | 6 | step5 |
| G-40 | publication | o fechamento do ciclo | 5 | step5 |
| G-41 | publication | prova "untested" e o plano que altera arquivos | 4 | step5 |
| G-42 | workbranch | mover as requests que uma publicação alcançou | 16 | step5 |
| G-43 | publication | limite de tempo nas chamadas de rede | 1 | step5 |
| G-44 | workbranch | o caminho de release, onde a sessão completa o commit de versão | 9 | step5 |
| G-45 | workbranch | os pontos de teste de um commit de transição | 1 | step4 |
| G-47 | workbranch | o close apaga a tracking ref da raiz depois de apagar a branch remota | 1 | step4 |
| G-48 | publication | o fechamento do ciclo guarda o que um join trouxe sem o código | 1 | step5 |
| G-49 | publication | a mensagem de cada tag dada pelo chamador | 3 | step5 |
| G-50 | publication | a descida julgada pela tag de descida, e regularize | 15 | step5 |
| G-51 | publication | uma ordem que nomeia a sua work e um alvo que não é um branch | 8 | step5 |
| G-52 | workbranch | fechar um caminho de descida que a base tem por outro commit | 4 | step5 |
| G-53 | workbranch | os registros de step num data root próprio | 5 | step4 |
| G-54 | workbranch | a branch de um data root próprio que o perfil não fixa | 1 | step4 |
| G-55 | workbranch | push de um caminho só, e a recusa que nomeia a branch | 2 | step4 |
| G-56 | workbranch | run --level production | 1 | step4 |
| G-57 | workbranch | open acha o caminho pela fonte e aceita um link da pasta base | 3 | step4 |
| G-58 | workbranch | branch_types contra um fluxo que devolve uma classe | 1 | step4 |
| G-59 | workbranch | os programas do perfil com argumentos | 0 | step4 |
| G-60 | workbranch | index set steps= com o arquivo da request | 4 | step4 |
| G-61 | workbranch | um data root próprio sem o remoto que o perfil nomeia | 1 | step4 |
| G-62 | workbranch | open sem `update-ref --stdin` | 1 | step4 |
| G-63 | workbranch | discard recusado quando a request não pode voltar | 3 | step4 |
| G-64 | workbranch | a mudança de outra sessão no índice | 1 | step4 |
| G-65 | workbranch | o commit add só sai com o move aprovado | 2 | step4 |
| G-66 | workbranch | a base local só para o tipo que parte da base padrão | 1 | step4 |
| G-67 | workbranch | a base que o remoto não tem | 1 | step4 |
| G-68 | workbranch | um data root próprio com commits feitos à mão | 4 | step4 |
| G-69 | workbranch | open de vários repositórios como o de um | 2 | step4 |
| G-70 | workbranch | um registro que perdeu a base | 2 | step4 |
| G-71 | workbranch | o juiz de lugar e o que fica no caminho | 2 | step4 |
| G-72 | workbranch | uma pasta de work vazia | 1 | step4 |
| G-73 | workbranch | o campo agent_env do perfil | 3 | step4 |
| G-74 | workbranch | reabrir sem sessão guarda a dona | 2 | step4 |
| G-75 | workbranch | o README do arquivo morto num drop | 1 | step4 |
| G-76 | workbranch | os códigos de saída trocados | 3 | step4 |
| G-77 | workbranch | a resposta que nomeia a work, o caminho ou a branch | 3 | step4 |
| G-78 | workbranch | o caminho inteiro apagado por find | 0 | step4 |
| G-79 | workbranch | o push de uma transição que falha num data root próprio | 1 | step4 |
| G-80 | workbranch | o texto do README do arquivo morto | 1 | step4 |
| G-81 | workbranch | open manda o que ficou por mandar | 1 | step4 |
| G-82 | publication | publication sem `update-ref --stdin` | 0 | step5 |
| G-83 | workbranch | o primeiro índice de uma branch | 1 | step4 |
| G-84 | workbranch | o arquivo do item que o git não tem | 1 | step4 |
| G-85 | workbranch | uma varredura de segredos por push | 2 | step4 |
| G-86 | workbranch | o push recusado diz como mandar de novo | 1 | step4 |
| G-87 | workbranch | um commit fora da branch própria | 1 | step4 |
| G-88 | workbranch | as linhas do programa do índice num drop e num archive | 2 | step4 |
| G-89 | workbranch | o que a checagem do índice achou depois de um merge | 2 | step4 |
| G-90 | workbranch | a base que falta no remoto, e a manutenção sem developer | 1 | step4 |
| G-91 | workbranch | a recusa de merged nomeia o caminho | 2 | step4 |
| G-92 | workbranch | a varredura de um registro antigo | 1 | step4 |
| G-93 | workbranch | o último push de um registro antigo | 1 | step4 |
| G-94 | workbranch | um clone de promoção aberto pelo comando de hoje | 2 | step4 |
| G-95 | shell-line | o que `run` não deixa rodar | 2 | step4 |
| G-96 | workbranch | o que o close de um caminho de release perderia | 1 | step4 |
| G-97 | workbranch | um start-over cujo commit não pode ser feito | 1 | step4 |
| G-98 | flow | a pergunta do push sem tabela | 1 | step4 |
| G-99 | workbranch | um comando que não começa | 1 | step4 |
| G-100 | workbranch | o índice que não diz as steps | 2 | step4 |
| G-101 | workbranch | o arquivo da request que sumiu | 1 | step4 |
| G-102 | workbranch | as palavras do git numa recusa | 2 | step4 |
| G-103 | aiwp-cmds.sh | a varredura que não rodou | 2 | step4 |
| G-104 | workbranch | o arquivo da request depois de um movimento | 3 | step4 |
| G-105 | workbranch | a linha de um start over | 2 | step4 |
| G-106 | workbranch | o que uma step confere | 6 | step4 |
| G-107 | publication | o commit de versão sobre o join de uma primeira produção | 1 | step5 |
| G-108 | publication | a versão de cada passo da descida, no mesmo push do fix | 2 | step5 |
| G-109 | publication | os atributos de merge dados pelo chamador | 0 | step5 |
| G-110 | publication | o fix apaga o seu work branch depois da publicação | 0 | step5 |
| G-111 | publication | a produção de um candidato que qa já passou | 0 | step5 |
| G-112 | publication | a produção do commit de versão feito sobre um candidato que qa já passou | 0 | step5 |
| G-113 | workbranch | `release` com mudanças de outra sessão no índice | 0 | step5 |
| G-114 | publication | a rota de pull request quando o remoto recusa o push inteiro | 0 | step5 |

#### G-1 workbranch: vários repositórios numa work

Decisão: Gap 1. Linhas: 32 (I-062, I-077, I-080, I-095, I-121, I-122, I-210, I-217, I-259, I-283, I-320, I-463, I-466,
I-468, I-522, I-526, I-537 a I-540, I-542, I-543, I-546, I-552, I-832, I-833, I-836, I-983, I-1282, I-1283, I-1312,
I-1402). Chamado em step4 (`open`, `push`, `status`, `close`, `run`).

```text
Task: let one work of ./workbranch/workbranch.py hold several repositories.

Today a work is one path, <works>/<work>/<name>; work_path() refuses a work folder holding more than one path.

Wanted:
- open <type>/<slug> --repos <file> [--work <name>] [--request <name>] [--resume] [--local-start]
  <file> is a JSON list of repository paths (absolute, or relative to the profile's root), at least one, no
  duplicate. --repo <path> stays for one repository; --repos and --repo together: usage error (exit 2).
- Every repository is checked before anything is created: the git flow accepts the branch for it (check-create, then
  the profile's branch_types), the profile's remote exists and can be read (ls-remote), the path name it would get is
  free in the work and unique among the repositories of the call, the base the flow gives exists on that remote, and
  the request (when given) may be linked; the kind given to the flow is each repository's own (a "kinds" map of the
  profile from a base folder to a kind, else the profile's "kind"). Any
  failure: exit 1, one line "refused: <repository>: <reason>" per failure, then "nothing was created"; the works
  folder, the request link and every record stay exactly as they were.
- Then each repository is opened as open does today, in the order of the file, one "opened: ..." block per path; no
  branch is pushed until every path exists. A failure after the checks passed removes what this call created, pushes
  nothing, prints "removed: <path>" for each, exit 1.
- status <work>, push <work>, close <work>, discard <work>, start-over <work>, language <work>: act on each path of the
  work, in name order, one block of lines per path, each line naming its path. push: exit 1 when any path refused, the
  others pushed. close: the work folder is removed only when no path would lose anything; otherwise nothing is removed
  and each loss is listed under its path.
- run <work>/<path name> [--level <n>] [--class <k>] -- <command...>: runs in that path. run <work> keeps working for a
  work of one path; for a work of several paths it is a usage error naming them. merged <work>[/<path name>] takes the
  same form.

Acceptance checks:
- open with three repositories whose second has no readable remote: exit 1, the second named, nothing created.
- open with two valid repositories: two paths, each with its record, one request link for the work.
- push of that work pushes both branches; status prints both paths.
- close refuses, removing nothing, when one path holds a commit not pushed.
- run <work>/<name> runs only in that path; run <work> on it is a usage error.
- every existing scenario of a work of one repository passes unchanged.
```

#### G-2 workbranch: o nome do clone pelas pastas base

Decisão: Gap 2. Linhas: 16 (I-055, I-109 a I-114, I-321, I-468, I-478, I-541, I-648, I-649, I-679, I-932, I-1018).
Chamado em step4 (`open`) e step7 (as cópias do nome do clone em M).

```text
Task: name a work branch path after the repository's place among the profile's base folders.

Today the path of a work is <works>/<work>/<basename of the repository's real path>, so two repositories of the
same folder name (acme/billing-api and globex/billing-api) collide.

Wanted:
- A profile field "bases": a list of folders, relative to root, in order (for example ["projects", "."]).
- The name of a repository's path is its path relative to the first base folder that holds it, each "/" written
  "--": projects/acme/billing-api gives acme--billing-api, projects/globex/billing-api gives globex--billing-api.
- The repository that is the root itself (profile repository "root", or --repo naming root) is named by the root's
  folder name.
- A repository under no base folder: exit 1, "refused: <repository> is under no base folder of the profile (<bases>)".
- A name given to a command (run <work>/<name>, or a path that exists in the work) whose path records another
  repository (record key source) than the one the name gives: exit 1, "refused: <name> is the path of <recorded
  repository>, not of <repository>"; nothing changed.
- With no "bases" in the profile, today's naming holds.

Acceptance checks:
- acme/billing-api and globex/billing-api of projects/ opened in one work: paths acme--billing-api and
  globex--billing-api.
- the root opened: its path named by the root's folder.
- a repository outside every base folder: refused, nothing created.
- a path of the work recording another source: refused.
```

#### G-3 workbranch e index: as steps de uma request

Decisão: Gap 3. Linhas: 55 (I-031, I-032, I-034, I-205, I-474, I-507 a I-513, I-515, I-517, I-522 a I-557, I-1132,
I-1133, I-1139, I-1354, I-1408). Chamado em step4 (`step start`, `step done`, `step range`).

```text
Task: add the life of the steps of a request with several steps to ./workbranch/workbranch.py, and the step records
it needs to ./index/index.py.

A request item may hold "steps": an ordered list of objects, each with an "id", a "status" (to-do, doing, done) and,
once started or done, "base" and "sha" (lists of {"name": <path name>, "sha": <commit>}).

index.py:
- set <kind>:<name> --step <id> <field>=<value>...: sets fields of that step only; an unknown step id: exit 2.
- show --json keeps printing the steps; a new command steps-left <kind>:<name> prints each step not done ("<id>
  <status>"), exit 1 when any is left, 0 when none.
- steps-reset <kind>:<name> --keep <id>...: puts back to to-do every step done whose sha a new branch lacks.

workbranch.py:
- step start <work> [--request <name>]: the request is the one the work links, or --request. Refused (exit 1, nothing
  changed): one step or none ("runs as one step, with no step start"), every step done, a path not clean (changes not
  committed, commits not on the remote), a path of a promotion or a fix (a branch type the profile marks as
  stepless). Already started: "already: request:<name> <id> started (its base is recorded)", exit 0. Otherwise, for
  each path: fetch the base, merge it with --no-ff when it has something new ("merged: <path>: <remote>/<base> into
  <branch> (<sha>)"), or "up to date: <path>: <base> has nothing new". A conflict in any path: "conflict: <path>:
  <files>" per path, then the hint to resolve, commit and run step start again, exit 3, nothing recorded. Then the
  step record: index set request:<name> --step <id> status=doing base=[{"name", "sha"}...], committed with the title
  "chore(requests): step <id> of <name>" and one "- <field>=<value>" body line per field, where the data root is
  (profile data_root: in the work's own branch, or a transition commit in its own repository), and pushed.
- step done <work> [--request <name>] [--at <path name>=<sha>,...]: the step doing gets status=done and its sha per
  path (HEAD, or the --at sha, which must be a commit of that path's branch). Refused with no step started, every step
  done, or one step or none. A --at pair with no sha or an unknown path name: usage error (exit 2).
- step range <work>[/<path name>] [--request <name>] [--json]: what the review of the step covers: the commits of the
  path from the last reviewed point (the sha of the step done last, else the merge base with the remote base) to HEAD,
  each "review: <sha> <title>", "resolution: <sha> <title>" (a merge with a change of its own) or "skip: <sha> <title>
  (<why>)" (a merge with nothing of its own, or a step record: a commit that changes only the request's index and
  file); then "summary: <n> to review, <n> resolutions, <n> skipped". --json: {"from", "why", "head", "commits"}.
- Every path of the work takes part (several paths: one block per path, conflicts counted over all). A request with a
  step not done refuses merged, naming the next step. With a data root in a repository of its own, open --request
  resets the steps done whose sha the new branch lacks (steps-reset, a transition commit).
- The words of the messages (the command that merges, "wave" or "stage") come from the profile, never from code.

Exit codes: 0 done, 1 refused, 2 usage, 3 a conflict to resolve.

Acceptance checks:
- a request of two steps: step start records step1 doing with its base, one commit, pushed; again: "already:".
- developer moved meanwhile: step start merges it first; a conflict exits 3 and records nothing.
- step done records the sha; step done again refuses; step range lists the commits of the step and skips the record.
- a request of one step: step start refuses.
```

#### G-4 workbranch: archive

Decisão: Gap 4. Linhas: 10 (I-574, I-577 a I-585). Chamado em step4 (`archive`).

```text
Task: add the command archive to ./workbranch/workbranch.py.

archive [--plans | --requests] [--days <n>] [--dry-run]: one transition commit that moves to the archive every request
(only those older than <n> days in their status, with --days) in a final status the profile
names (requests: "released" last status, "dropped") and every plan in "promoted" or "dropped", through the index
program (move to the archive status, whose file the index configuration places in the archive collection), with the
title "chore(archive): archive <n> requests and <m> plans" and a body listing each item. It runs with the same checks
as the other transition commits (the data root's repository on its branch, nothing uncommitted, equal to its remote
after a fetch, the commit checked by the index program's shape, a plain push, made again once when the remote moved).
Nothing to archive: "nothing to archive", exit 0, no commit. The archive's README is written when missing (the same
as drop does). It needs an archive command of ./index/index.py (archive [--plans|--requests] [--days <n>]), built
first.

Acceptance checks:
- two requests in the last released status and one promoted plan: one commit moving the three, shape ok, pushed.
- nothing to archive: exit 0, no commit.
- the data root's repository with a file not committed: refused, nothing committed.
```

#### G-5 workbranch: drop com o motivo opcional

Decisão: Gap 5. Linhas: 7 (I-558, I-560 a I-562, I-565, I-572, I-573). Chamado em step4 (`drop`).

```text
Task: make the reason of drop optional in ./workbranch/workbranch.py.

Today drop <name> --reason <text> [--substitute <name>] refuses with no reason (usage error).

Wanted: drop <kind:name> [--reason <text>] [--substitute <name> | --by <name>]. With no reason, the transition
commit has no "- reason:" line; an empty or blank --reason is the same as none. --by is another name of
--substitute. A plan in its first status drops too (plan:<name>), its commit scoped "chore(plans): drop <name>". The
move, the fields reason and by, and the index's moving of after/notWith to the substitute are one commit, checked by
shape --to dropped --set reason --set by. A request a work records (its link) is refused. Everything else as today.

Acceptance checks:
- drop with no --reason: one transition commit "chore(requests): drop <name>", no reason line, exit 0.
- drop with --reason and --substitute: both lines, as today.
```

#### G-6 workbranch: start over e close apagam a branch remota com lease

Decisão: Gap 6. Linhas: 16 (I-297 a I-304, I-310, I-312, I-313, I-890, I-965, I-1289, I-1390, I-1468). Chamado em step4
(`close`, `start-over`).

```text
Task: let ./workbranch/workbranch.py delete a work branch on its remote, guarded by a lease, in start-over and close.

Today start-over refuses while the remote holds the branch and prints a forced command for a person; close deletes a
merged branch by a plain push --delete, after reading that the remote still holds the tip judged merged.

Wanted:
- start-over <work>: when the remote holds the branch at exactly the sha the path pushed last (record key pushed),
  delete it with git push --force-with-lease=refs/heads/<branch>:<that sha> <remote> :refs/heads/<branch>, then
  remove the work. The remote holding another sha (a commit pushed from elsewhere), or a remote that cannot be read:
  exit 1, why, nothing deleted, nothing removed. No recorded pushed sha while the remote holds the branch: exit 1, with
  the command for a person to check and delete it. Never a permanent branch or a tag.
- A start over keeps the linked request where it is (in progress) and prints the next "open <branch> --request
  <name>"; it never puts the request back. With a data root in a repository of its own, the request file gets the line
  "Discarded on <date>: started over." after its last "## Stopped" section, in one transition commit
  "chore(requests): start over <name>".
- close <work>: the merged branch is deleted with the same lease on the tip judged merged; the remote moved since:
  "attention: <branch> moved on the remote since it was judged merged: it stays", the work closed, exit 1 as today.
- No other forced push anywhere.

Acceptance checks:
- start-over with the remote at the pushed sha: the branch is gone from the remote, the work discarded.
- start-over after a commit was pushed to the branch from another clone: refused, the remote branch and the work kept.
- close of a merged work whose branch got a commit from elsewhere: the branch stays, the reason printed.
```

#### G-7 workbranch: programas do perfil em pontos fixos

Decisão: Gap 7. Linhas: 57 (I-009, I-021, I-022, I-026, I-115 a I-120, I-160, I-173 a I-177, I-206, I-250, I-251, I-253,
I-305 a I-307, I-316, I-317, I-344, I-354, I-389, I-400, I-417, I-418, I-424 a I-437, I-439, I-915, I-996, I-997, I-1092
a I-1096, I-1309, I-1355, I-1391). Chamado em step4 (`open`, `close`, `discard`, `status`).

```text
Task: let the profile of ./workbranch/workbranch.py name programs called at fixed points of a command.

Wanted: a profile object "points" with optional keys "after_open", "before_close" and "status", each an argv (its
first word, when it holds a slash, a path relative to root). Each is run once per work, with the work, then each path
and its branch as pairs (<work> <path> <branch> [<path> <branch>...]), from the work's folder, stdin closed:
- after_open: after every path of the open is opened (new, resumed or reopened) and recorded, before open prints its
  last line; also given --resume when the open resumed and --request <name> when it links a request. Its stdout is
  printed as it is; a non-zero exit prints "attention: after_open: exit <n>" and open stands (exit 0).
- before_close: after the checks of close or discard pass, before the folder is removed. A non-zero exit prints
  "attention: before_close: exit <n> (above); the folder goes anyway" and the close goes on.
- status: after the lines of the work's paths; its stdout printed under the work, once; a non-zero exit said.
With no "points", nothing runs. --dry-run prints "dry-run: would run <point> <argv>".

Acceptance checks:
- an after_open program that writes a file in the path: the file is there after open; its exit 1 gives the attention
  line and open exits 0.
- a before_close program exiting 1: the attention line, the work removed.
- a status program printing a line: the line appears once under its work, also for a work of two paths.
```

#### G-8 workbranch: o registro com as chaves de um lado e a adoção dos registros antigos

Decisão: Gap 8, BR-8. Linhas: 25 (I-068, I-069, I-104, I-136, I-145, I-146, I-148, I-469, I-494, I-499, I-534, I-535,
I-553, I-569, I-636, I-697, I-913, I-937, I-998, I-1089, I-1091, I-1140, I-1141, I-1356, I-1382). Chamado em step4 (todo
comando que lê um registro).

```text
Task: let the record of a work branch in ./workbranch/ hold a caller's own keys, and adopt a path recorded under
other keys.

Today the record is branch.<name>.<key> of the path's .git/config, with a fixed list of keys (base, pushed, session,
leave, scanner, kind, source).

Wanted:
- open records "start" (the start sha the flow gave), on a new path and on a resume, among the fixed keys.
- A profile field "record_keys": more key names the caller keeps in the same section (for example "fix", the work of
  a fix a way-down path belongs to; "flow", "tag", "rc", "proof" of a release path, a checkout where a version
  commit is made). A command record <work> [<key>[=<value>]...] prints or sets them
  (only keys of the fixed list or of record_keys; another key: usage error).
- A profile field "legacy_record": {"section": "<prefix>", "keys": {"<old key>": "<new key>"}} (for example the
  prefix "caw" with branch -> the branch name, base, session, start, pushed). A path whose .git/config holds no
  branch.<name>.base but holds <prefix>.<old key> values is adopted by the first command that reads it: the values
  written under branch.<branch>.<new key>, the old keys left as they are (a legacy record with no base takes the
  "default_base" of "legacy_record"), one line "adopted: <path>: <prefix>.* ->
  branch.<branch>.*". Nothing is lost: a value the new section already holds is kept, and the difference is printed.

Acceptance checks:
- a path opened by an old command (prefix keys only) is resumed by status, push and close with its base, session and
  pushed sha read through the adoption.
- record <work> start=<sha> writes branch.<branch>.start; record <work> unknown=1 is a usage error.
```

#### G-9 workbranch: o perfil carrega campos do chamador

Decisão: um-comando, BR-2. Linhas: 220 (I-005, I-010, I-023, I-058, I-059, I-076, I-316, I-345, I-346, I-353, I-354,
I-389, I-400, I-419, I-439, I-586, I-588 a I-593, I-598, I-604 a I-607, I-611, I-613, I-616, I-621, I-623, I-624, I-631,
I-632, I-634, I-635, I-638, I-648, I-649, I-667, I-679, I-685, I-688 a I-691, I-694 a I-696, I-698 a I-707, I-710,
I-712, I-713, I-721, I-743, I-752, I-753, I-783 a I-787, I-789, I-790, I-792, I-800, I-802 a I-806, I-812, I-822, I-838,
I-842, I-846 a I-848, I-857, I-863, I-871 a I-875, I-893, I-900 a I-903, I-906, I-939, I-942, I-944, I-945, I-947,
I-948, I-957 a I-959, I-961, I-969, I-973, I-975, I-978 a I-986, I-989 a I-995, I-998 a I-1010, I-1018, I-1024, I-1025,
I-1072, I-1073, I-1086, I-1137, I-1148, I-1149, I-1154, I-1181, I-1182, I-1240 a I-1242, I-1247 a I-1250, I-1257, I-1263
a I-1273, I-1284, I-1287, I-1291 a I-1293, I-1302, I-1308, I-1310 a I-1332, I-1391, I-1406, I-1412, I-1413, I-1421,
I-1428, I-1430, I-1434, I-1438, I-1453, I-1454, I-1456, I-1459, I-1461, I-1463, I-1482). Chamado em step4 (a leitura do
perfil).

```text
Task: let one profile file serve ./workbranch/workbranch.py and the program that calls it.

Today the profile refuses any unknown top-level key ("not a field of a profile").

Wanted: one top-level key, "caller", is accepted and never read: any JSON value. Every other unknown key is still
refused.

Acceptance checks:
- a profile with "caller": {"scripts": "scripts", "commands": {}} is read and every command works as without it.
- a profile with "callr" (a typo) is refused as today.
```

#### G-10 publication: a ordem do dono

Decisão: O-1, D-10. Linhas: 24 (I-099, I-619, I-680, I-681, I-749, I-756, I-809, I-855, I-921, I-971, I-1142 a I-1147,
I-1150 a I-1153, I-1155, I-1156, I-1199, I-1427). Chamado em step5 (`promote`, `bugfix`, `down`).

```text
Task: let ./publication/publication.py require a person's order before it publishes.

Wanted:
- An option --order <file> [--order-max-age <hours>] (default 12) on promote, fix, down and adopt, and a command
  order-check <file> --kind <kind> --target <branch> that only answers, so a caller can check the order before its
  own steps (a version commit, a proof). The file holds one JSON object per line: {"kind": "promote"|"bugfix",
  "target": "<branch>", "at": "<ISO time>"} for an order, and {"spent": <line number>, "by": "<what published>"} when
  one is spent.
- A publication with --order runs only when the file holds an order of its kind and target younger than the maximum
  age and not spent; otherwise exit 1, "refused: no order <kind> <target> in <file> (<who> gives it with <command>)",
  nothing published; <who> and <command> are given by --order-hint <text>.
- The order is spent (a "spent" line appended) only after the publication pushed and its closing check (a
  read-only check of what the publication left pending) passed. A refusal, a failed proof, a failed check or a
  publication that had nothing to do leaves it unspent.
- Without --order nothing changes. The file is given by path; the program never derives it.

Acceptance checks:
- promote --order with no order line: refused, nothing pushed.
- promote with a valid order: published, the order spent; the same promote again: refused (spent).
- a publication whose closing check fails: the order stays unspent.
- order-check answers 0/1 and writes nothing.
```

#### G-11 publication: a trava e o log de uma operação

Decisão: O-1, D-10. Linhas: 37 (I-620, I-645, I-664, I-686, I-739, I-759, I-811, I-839, I-858, I-860, I-887, I-895,
I-919, I-922, I-930, I-964, I-1022, I-1030 a I-1032, I-1157 a I-1167, I-1232, I-1281, I-1285, I-1286, I-1425, I-1436).
Chamado em step5, e no merge para a branch mais baixa (o gate).

```text
Task: let ./publication/publication.py hold a lock per repository, which any other program can take too, and keep a
log of a run that a later run resumes from.

Wanted:
- --lock <folder> on promote, fix, down, adopt and prove: the lock is <folder>/lock, made atomically (mkdir), holding
  "pid=<n> host=<name> session=<id> what=<text> since=<ISO time>". Held by a live process: exit 1, "refused: <what>
  is running in <repository> since <time> (pid <n>)", nothing done. Held by a process that is gone: taken over, with
  an attention line. Released at the end, whatever the exit. A run over several repositories takes one lock per
  repository, all before anything moves.
- A command lock <folder> --what <text> -- <command...>, so another program (the merge into the lowest branch) runs
  under the same lock; the exit code of the command passed through, or 1 when the lock is held.
- --log <file>: one line per step done (version, tested, pushed, tagged, close, pr, recorded, deleted), with the
  repository, branch, target and sha, so the same command resumes a run that stopped from its last step, and a fix
  whose paths are closed is still found by its way down. A target that no longer holds the logged sha: refused.

Acceptance checks:
- two promotes on one repository at the same time: one runs, the other is refused naming it.
- a stale lock of a dead pid is taken over.
- lock -- <command> while a promote runs: refused.
- a promote stopped after the push and before the tag: the same command tags, pushes nothing else.
```

#### G-12 publication: as tags dadas pelo chamador, várias séries numa publicação

Decisão: D-10, BR-3. Linhas: 20 (I-693, I-726, I-878, I-879, I-899, I-1168, I-1169, I-1172 a I-1174, I-1176, I-1177,
I-1179, I-1228, I-1258 a I-1262, I-1415). Chamado em step5.

```text
Task: let ./publication/publication.py publish the tags its caller gives, several series in one publication.

Today the tag comes from one template per branch and the first "## X.Y.Z" heading of one changelog; a candidate
heading "## [X.Y.Z-rc.N]" is not read as a version, and a release of several versions tags only the newest.

Wanted:
- --tag <name> (repeatable) on promote, fix and down: the tags of this publication, all annotated, on the commit
  published, in its one atomic push; with no --tag, today's template behavior.
- Each tag is checked before anything moves, here and on the remote: the same name on another commit, a lightweight
  tag, or a tag object that differs: exit 1, nothing moved. A tag the remote already holds on that commit is left
  out of the push; a local tag object already right is reused.
- The remote refusing any ref: nothing published (atomic), exit 1.

Acceptance checks:
- two tags (two series) given: both on the commit, one push.
- a tag of that name on another commit on the remote: refused, nothing moved.
- run again after a stop: the tag already on the remote is not pushed again.
```

#### G-13 publication: a rota de pull request de um branch protegido

Decisão: D-6, D-10. Linhas: 29 (I-728 a I-733, I-735, I-736, I-741, I-773, I-782, I-866, I-881 a I-884, I-963, I-966,
I-1202, I-1217 a I-1226). Chamado em step5.

```text
Task: let ./publication/publication.py publish to a protected branch through a pull request.

Wanted:
- An option --pull-request <program> on promote, fix and down. When the remote refuses the push of a permanent
  branch (protected), nothing is published; the commit to publish is pushed to a side branch
  "<command>-<branch>/<tag or sha>" and the program is run as <program> <repository> <side branch> <branch> <title>
  to open a pull request; the line "pending: pull request <side branch> -> <branch>" and exit 0. Nothing is tagged.
- The same command run again after the pull request is merged finds the branch holding the tree that was proved
  (also when the pull request was squash merged: the same tree) and tags it, all tags in one atomic push; another
  tree: refused, exit 1. The side branches of merged pull requests are deleted (plain deletion).
- A branch below that took the commit by a squash merge counts as holding it (status and the pending ways down).
- The words naming who merges ("the person", "the owner") come from --who <text>. Never a forced push.

Acceptance checks:
- a remote that refuses pushes to main: the side branch pushed, the program called, no tag.
- after a squash merge, the same command tags main; a different tree on main: refused.
- a way down into a protected branch goes by the same route.
```

#### G-14 publication: publicar um commit de versão dado

Decisão: D-10, BR-1, O-5. Linhas: 21 (I-640, I-653, I-654, I-665, I-692, I-708, I-709, I-711, I-722, I-724, I-813 a
I-815, I-817, I-877, I-1180, I-1183 a I-1185, I-1229, I-1238). Chamado em step5.

```text
Task: let ./publication/publication.py publish a version commit its caller made, moving the branch below and the
target together.

Today promote moves only the target, to the remote tip of the branch below.

Wanted:
- promote --to <target> --ref <sha> [--from <path>]: <sha> is a commit whose parent is the remote tip of the branch
  below (or, at the last branch, the candidate it promotes) and whose subject is "chore(release): <tags>". The branch
  below and the target move to it together, with the tags, in one atomic push. <sha> not built on that tip: refused,
  with why and the command a person would run (never a forced push). --from <path>: the commit is fetched from that
  path (a work branch path of the same repository) into <repo> first.
- fix --on <branch> --ref <sha> --from <path>: the same fetch for a fix.
- Resumed by state: a ref already at its value on the remote is left out of the push; only what is missing goes.
- The proof (prove) is asked on <sha> as today; nothing is published without its recorded pass.

Acceptance checks:
- promote --to qa --ref <version commit>: developer and qa both at the commit, the tag on it, one push.
- the same command after a stop past the push of the branches: only the tag goes.
- a --ref whose parent is not the tip below: refused, nothing pushed.
- --from a path: the commit is in <repo> and published.
```

#### G-15 workbranch: o padrão do nome da work

Decisão: D-10, D-9. Linhas: 7 (I-049, I-082, I-083, I-183, I-238, I-278, I-1401). Chamado em step4.

```text
Task: let the profile of ./workbranch/workbranch.py give the pattern and the default of a work name.

Today a work name is any ^[A-Za-z0-9][A-Za-z0-9._-]*$ and defaults to the branch's slug; open --request does not
check the request name before reading it.

Wanted:
- A profile field "work_name": {"pattern": "<regex>", "default": "date-slug" | "slug"}.
- Every command taking a <work> refuses a name outside the pattern: exit 2, "error: <work> must match <pattern>:
  <given>".
- open with no --work: "<yyyy-mm-dd>-<slug>" (the local date) under "date-slug", the slug under "slug".
- open --request <name> checks the name as start does, before anything is read or written.
- Absent "work_name": today's behavior.

Acceptance checks:
- a name of another shape: exit 2 for open, status, run, push, close.
- open feat/x with "date-slug": the work is <today>-x.
- a work named by an earlier version keeps working when it matches the pattern.
```

#### G-16 workbranch: as travas de sessão decididas por um programa

Decisão: D-9. Linhas: 4 (I-060, I-1044, I-1060, I-1085). Chamado em step4.

```text
Task: let ./workbranch/ decide whether the flow locks of a session hold by a program, not only by a variable.

Today the profile's locks is true, false or {"env": "<name>"}: with the variable empty the locks step aside.

Wanted: locks may also be {"env": "<name>", "program": [argv]}: held when the variable is set and not empty;
otherwise the program is run (no input): exit 1 means "surely no session" and releases them; any other exit, or a
program that cannot run, holds them. The hooks and every command that applies the locks use the same rule.

Acceptance checks:
- the variable unset and the program exiting 0: the locks hold.
- the variable unset and the program exiting 1: they step aside.
- the program missing: they hold.
```

#### G-17 workbranch: reabrir um caminho que já existe

Decisão: D-10, D-1. Linhas: 6 (I-103 a I-107, I-180). Chamado em step4.

```text
Task: let open of ./workbranch/workbranch.py reopen a work branch path that exists.

Today open refuses any path that exists.

Wanted:
- open <type>/<slug> [--work <w>] on a path that exists and records that branch: the hooks and the index merge
  driver installed again, the session recorded, the language carried, the request link checked and recorded again,
  "path: <relative path> (already open)", exit 0, nothing pushed.
- With no --work, the path is found by its branch among all the works (one only; several: usage error naming them).
- A path that exists with another branch or another source: exit 1, "<path> is open already on <branch>, not
  <given>: use another <work>".
- A path recorded under the keys of an earlier version (aiwp.* or caw.*) is adopted first into branch.<name>.*.

Acceptance checks:
- an open path whose hooks were deleted: open again restores them, exit 0, nothing pushed.
- the same branch with no --work: the existing path is found and reused.
- another branch in that path: refused.
```

#### G-18 workbranch: o caminho de uma descida aberto pelo fluxo

Decisão: D-10, O-6. Linhas: 16 (I-027, I-090, I-097, I-098, I-148, I-931 a I-937, I-949, I-1296, I-1301, I-1431).
Chamado em step5 (`bugfix down`).

```text
Task: let ./workbranch/workbranch.py open the path of a way down, a branch only the flow creates.

Today open always asks the flow check-create --by open, which refuses a way-down branch
(fix-<upper>-<sha12>/<slug>).

Wanted:
- open <branch> --by flow --fix <work of the fix> [--carry <sha>] [--resume]: only for a type the flow gives as a way
  down (check-create --by flow); any other type: exit 2, "only the way down of a fix opens <branch>".
- The path is <works>/<fix work>-to-<lower>/<name> (the name from the repository's place among the profile's base
  folders); the record keeps fix=<work of the fix> (a caller key of the record) and the session; the branch is
  pushed at open.
- --carry <sha>: merge --no-ff --no-commit <sha> is started in the path; the conflicts printed as "conflict:
  <files>", exit 0, the merge left for the session to finish. status says a path with a merge not committed.
- --resume: goes on from the branch the remote holds.

Acceptance checks:
- open fix-qa-<sha>/x without --by flow: refused.
- with --by flow --carry: the path, its record, the conflict lines; status names the unfinished merge.
- --resume from the remote branch.
```

#### G-19 workbranch: repositório sem remoto e o início local

Decisão: D-9. Linhas: 3 (I-123, I-124, I-132). Chamado em step4.

```text
Task: let ./workbranch/workbranch.py open a repository that has no remote, and never start a versioned type from a
local base.

Today open refuses a repository with no remote, and local_start starts any type from the local base when the fetch
fails.

Wanted:
- A repository with no remote of the profile's name: the path's remote is the repository itself (its path), one line
  "attention: <repo> has no remote; the branch is pushed to <repo> itself, not off the machine"; its close judges the
  merge on the repository's local base.
- local_start never applies to a type whose start the flow gives as a version (a tag): "could not fetch <base> from
  <remote>: a <type>/ branch starts from the last version of <base> of the remote; nothing was created", exit 1.

Acceptance checks:
- a repository with no remote: opened, pushed to itself, closed after a local merge.
- a fix type with the fetch failing and local_start: refused, nothing created.
```

#### G-20 workbranch: a request escrita à mão, com a varredura de segredos antes do commit

Decisão: D-10, D-8. Linhas: 9 (I-189 a I-192, I-199, I-486, I-514, I-1348, I-1349). Chamado em step4.

```text
Task: let a transition commit of ./workbranch/workbranch.py carry a request file written or edited by hand, scanned
for secrets first.

Today start refuses a request whose file is not committed, and a transition commit is pushed with no scan.

Wanted (only for a data root in a repository of its own, a layout fact of the profile):
- start <name> (and merged) with the request's file or its index entry new or changed and not committed: the
  profile's scanner runs on those files; then one commit "chore(requests): add <name>" of those two paths alone,
  checked by the index program's shape (--add or --edited), then the transition as usual.
- Any transition commit that carries a file the caller edited is scanned the same way before it is committed.
- Refused, nothing committed, exit 1: a secret found ("<file> holds a secret (the scan above); nothing changed"), a
  scan that cannot run ("the secret scan of <file> did not run (<why>)"), a file git ignores, blobs changed between
  the scan and the commit.
- With a data root inside the work repository: unchanged (refused as today).

Acceptance checks:
- a request written by hand and not committed: "add" then "start", two commits, pushed.
- a request holding a secret: refused, nothing committed.
- a scanner that cannot run: refused.
```

#### G-21 workbranch: retomar um commit de transição que ficou sem push

Decisão: D-10, BR-8. Linhas: 1 (I-204). Chamado em step4.

```text
Task: let ./workbranch/workbranch.py push a transition commit a stopped run left unpushed.

Today any commit of the data root's branch ahead of its remote refuses the next transition commit.

Wanted: before a transition, the commits ahead of <remote>/<branch> that are each a transition commit alone (its
title, and the index program's shape of that title) are pushed first by a plain fast-forward, one line "pushed:
<title> <sha>" each. Any other commit ahead: refused as today, naming it.

Acceptance checks:
- a start committed and not pushed (the push failed): the next transition pushes it first, then its own.
- a commit of another kind ahead: refused, nothing pushed.
```

#### G-22 workbranch: status com o dono e o que o Stop hook precisa

Decisão: D-10, D-9. Linhas: 14 (I-025, I-240, I-243, I-247, I-248, I-252, I-256, I-1090, I-1097 a I-1102). Chamado em
step4.

```text
Task: let status of ./workbranch/workbranch.py say the owner and keep going over what is no work branch path, and
give a session-end check.

Wanted:
- status: per path, owner=<session or none>; request=<file> with " (missing)" when the file is not in the data root;
  a folder of the works that is no work branch path prints "<relative path>  not a work branch path" and status goes
  on; status <work> of a work that does not exist prints "no work <work>" and exits 0; exit 0 but a usage error.
- status --json: per path: work, path, branch, base, ahead, not_pushed, uncommitted, in_base, session, request,
  detached.
- stop-check: reads the JSON a Claude Code Stop hook gets on stdin (stop_hook_active, session_id); for the session's
  own paths with commits not on the remote it prints {"decision": "block", "reason": "<the paths and what to do>"};
  for paths with no owner and such commits, a {"systemMessage": ...}; a detached HEAD counts; always exit 0.

Acceptance checks:
- a works folder holding a plain folder: status lists it and the real works, exit 0.
- stop-check with a commit not pushed in the session's own path: the block decision.
- stop-check with stop_hook_active true: prints nothing.
```

#### G-23 workbranch: o contexto de index status

Decisão: D-10. Linhas: 8 (I-029, I-030, I-072, I-073, I-257, I-258, I-503, I-505). Chamado em step4.

```text
Task: let the index command of ./workbranch/workbranch.py give index status the works and the language.

Today index passes its arguments through unchanged.

Wanted: for index status with no --works, the command adds --works <json>: one entry per work that links a request,
{"work", "request", "clones"} (clones: the paths of the work holding a .git), passed through the profile's program
programs.session_names when it names one (argv given the JSON on stdin; a failure keeps the plain JSON); and
--language <value> from the profile's language.from when the call gives none and the value is not empty. The other
global options of the index program come from the profile's index_args.

Acceptance checks:
- index status: the works JSON and the language reach the index program; with --works given, it is left alone.
- a failing session_names program: the plain JSON is used.
```

#### G-24 workbranch: close confere os outros arquivos da work

Decisão: D-9, BR-4. Linhas: 4 (I-282, I-283, I-314, I-438). Chamado em step4.

```text
Task: let close of ./workbranch/workbranch.py refuse a work folder that holds something it would lose.

Today close removes the whole work folder once its path may close.

Wanted:
- A profile field "work_files": globs of files that may sit beside the paths (for example .request,
  attempts.json, agent-*.compose.yaml, agent-*.ports.env, agent-test-install.log, gate-*.md, .gate-*).
- close: any other entry of the work folder is a loss, "<name>: not a work branch path", listed with the others; the
  close is refused, nothing removed. discard still removes everything, printing what is lost.
- After "closed:", an attention line when the linked request is still in progress.

Acceptance checks:
- a note.txt beside the path: close refuses, naming it.
- a .request and an attempts.json beside it: close goes on.
- a request still in progress: the attention line.
```

#### G-25 workbranch: julgar uma faixa de commits sem remoto

Decisão: D-8. Linhas: 3 (I-024, I-1067, I-1071). Chamado em step4 (o gate de P).

```text
Task: let ./workbranch/workbranch.py run the checks of what may not leave on a range a caller gives.

Wanted: leave <work or path> <sha> --not <ref>...: the checks of what may not leave (local env files, the secret
scan) on the commits of <sha> not in the refs given, with the path's record (or the profile's) checks and scanner.
Exit 0 clean; 1 something found, a scan that did not run, or a range that cannot be read (never passed open); 2 usage.

Acceptance checks:
- a range with an env file: exit 1, named.
- a ref that does not exist: exit 1, nothing judged as clean.
```

#### G-26 workbranch: repair

Decisão: D-10. Linhas: 10 (I-033, I-516, I-1358 a I-1364, I-1439). Chamado em step4.

```text
Task: add repair to ./workbranch/workbranch.py.

repair <name> --reason <text>: the transition commit "chore(requests): repair <name>", body "- reason: <text>", that
moves a request in the delivered status with a step not done back to the in-progress status (index move <name>
<doing> --repair of ./index/index.py), checked by shape request:<name> --to <doing> --repair. Refused,
nothing committed: the request not in the delivered status, every step done, no reason, and the other checks of a
transition commit, all read on the remote's copy of the data root. The output names the next step with the words of
the profile.

Acceptance checks:
- a delivered request with step2 not done: one commit, pushed, the request in progress.
- every step done: refused.
```

#### G-27 workbranch: merged com a request, o sha julgado e as recusas

Decisão: D-10, O-3. Linhas: 8 (I-465, I-470, I-471, I-476, I-477, I-479, I-483, I-491). Chamado em step4.

```text
Task: let merged of ./workbranch/workbranch.py record the commit a merge judged, with the checks both callers use.

Today merged <work> records HEAD and takes nothing else.

Wanted: merged <work>[/<path>] [--request <name>] [--sha <sha>]:
- --request: a request in to do, in progress or delivered that the work does not link.
- --sha: the commit the merge judged (default HEAD). With a data root in a repository of its own it must already be
  in <remote>/<base> or the source's local <base>, else exit 1, "<base> does not hold <sha> yet: ...; nothing was
  changed".
- Refused, nothing changed, exit 1: a branch the flow types as a fix of a permanent branch or a way down, a release
  path (a checkout where a version commit is made), a request with a step not done (naming the next step), a work
  with no path.
- With a data root in a repository of its own: a request in to do whose file is new or edited is first added
  (scanned for secrets, then committed);
  the body line "- <repository> at <sha12>, the commit the merge judges".
- With the data root inside the work repository: the index program is the work path's own copy.

Acceptance checks: one scenario per refusal; --sha not in the base refused; the judged sha recorded, not HEAD.
```

#### G-28 workbranch: as formas do nome de uma request

Decisão: D-10. Linhas: 5 (I-473, I-518, I-562, I-1335, I-1337). Chamado em step4.

```text
Task: let every command of ./workbranch/workbranch.py that takes a request take its usual forms.

Today a request name is ^[A-Za-z0-9][A-Za-z0-9._-]*$: request:x is refused and x.md is taken as the name x.md.

Wanted: <name>, <name>.md and request:<name> give the same request; drop also takes plan:<name>; start and open
--request also take the file's path under the data root's requests folder of to do or in progress (absolute or
relative). A path in a status folder that does not match the request's status: exit 1, "request:<name> is <status>
(<path>), not in <folder>/; nothing was created". Anything else: exit 2.

Acceptance checks: the four forms give the same commit; request:x.md.txt is a usage error.
```

#### G-29 index: os comandos que os dois lados usam

Decisão: BR-1. Linhas: 6 (I-502, I-506, I-519, I-657, I-1275, I-1365). Chamado em step4 e step5.

```text
Task: give ./index/index.py the commands both of its callers use.

Today it has add, show, move, set, eligible, shape, check and merge-driver.

Wanted, each with its output and exit codes as a stable contract, every status and layout from --config:
- status [--works <json>] [--language <l>]: the board of items by status, with the works linked to each.
- list [--status <s>] [--kind <k>], next (the item to start next), history <spec>.
- steps-left <spec>, steps-reset <spec>, set <spec> --step <id> <field>=<value>....
- move <spec> <status> --repair --reason <text>, and repairs (the moves made by repair).
- archive [--plans|--requests] [--days <n>], drop <spec> [--reason] [--by] (the reason optional).
- reached <status> --at <repository>=<rev>[,...] [--json]: the items of the status below whose recorded sha every
  repository named holds.
- global options passed by the caller: the command names it prints in its hints, a group alias, the repository's own
  name.

Acceptance checks: the existing index scenarios of both callers pass against it; each command has a test of its
output and exit codes.
```

#### G-30 index: o nome do merge driver

Decisão: BR-4, D-2. Linhas: 2 (I-1126, I-1127). Chamado em step4.

```text
Task: let ./index/index-driver.sh take the name of the merge driver as an input.

Today the driver is the constant json-index, configured as merge-driver %O %A %B; repositories configured by earlier
callers use another name, with %P.

Wanted: index_driver_configure, index_driver_require and index_check_changed take the driver name as an argument
(default json-index), and the driver line takes %P when given. A clone configured with that name keeps merging its
index files with the driver.

Acceptance checks: a merge of an index.json in a repository whose .gitattributes says merge=<given name> runs the
driver; the default name behaves as today.
```

#### G-31 workbranch: as opções de um commit de transição

Decisão: D-9, BR-3. Linhas: 4 (I-484, I-563, I-570, I-1440). Chamado em step4.

```text
Task: let the transition commits of ./workbranch/workbranch.py follow the data root's layout.

Today every transition is judged as if the whole repository of the data root must be clean, and the shape line is
never shown.

Wanted: with a data root in a repository of its own, only the index files and the item's files must be clean (a file
of another kind not committed there stays and is named); with the data root inside the work repository, the whole
repository as today. A file the caller edited (an Execution block, a change of steps) is passed as edited to the
shape. The "shape: ok <sha> (<items>)" line is printed on every transition.

Acceptance checks: an unrelated file not committed in a data root of its own: the transition commits; in a data root
inside the work repository: refused as today; the shape line printed.
```

#### G-32 workbranch: start com a branch

Decisão: D-10, D-11. Linhas: 2 (I-1336, I-1352). Chamado em step4.

```text
Task: let start of ./workbranch/workbranch.py name the branch the request will run on.

Wanted: start <name> [--branch <type>/<slug>] [--start-anyway]: the branch checked by the flow (check-create) and the
profile's branch_types before anything moves; the commit body gets "- in progress on the branch <branch>"; the output
ends with "request: <file> (in progress); next: <command> open <branch> --request <name>" (the command from the
profile).

Acceptance checks: a branch of a type the profile does not take: refused, nothing moved; the next line printed.
```

#### G-33 publication: a adoção de uma branch da cadeia

Decisão: D-10, D-6. Linhas: 12 (I-596, I-1019 a I-1021, I-1023, I-1026 a I-1029, I-1034, I-1035, I-1414). Chamado em
step5 (`qa`).

```text
Task: let ./publication/publication.py create a branch of the chain the remote lacks.

Today every command needs every branch of the chain on the remote.

Wanted: adopt <repo> --flow <file> --branch <name> --at <rev> [--lock] [--dry-run]:
- the branch absent on the remote: created at <rev> by a plain push of a creation; present at <rev>: "present",
  nothing moves; present elsewhere: refused.
- <rev> must be held by the branch above; the branch above read again after the push, refused if it moved ("... moved
  during the adoption").
- prints "branch <name> created at <sha>" and the "pending:" lines of the way down it leaves; exit 0, 1 refused, 2
  usage. Where the branch goes is the caller's choice (--at); no order needed.

Acceptance checks: developer and main only: qa created at main once; again: present; a --at not in main refused.
```

#### G-34 publication: publicar um fix sem a descida

Decisão: O-6. Linhas: 1 (I-1429). Chamado em step5.

```text
Task: let fix of ./publication/publication.py publish without bringing the fix down in the same push.

Wanted: fix ... --hold-down: publishes --on and its tags only; prints "pending: <upper> holds ... <lower> lacks" and
the down command that clears it; exit 0. status then says "way down: pending". Everything else as fix.

Acceptance checks: with --hold-down only --on and the tag move; a following down brings it down; without it, as
today.
```

#### G-35 publication: o fix carrega só os próprios commits

Decisão: D-10. Linhas: 3 (I-869, I-955, I-1211). Chamado em step5.

```text
Task: let fix and down --into of ./publication/publication.py refuse a ref that carries another branch's work.

Wanted: fix and down --into refuse (exit 1, "refused: --ref carries <n> commit(s) of <branch> that <target> lacks;
nothing published") a --ref holding commits of a lower branch of the chain that the target lacks (for down --into,
besides the branch above, which it must hold).

Acceptance checks: a fix of main with a developer commit merged in: refused; without it: published.
```

#### G-36 publication: os merge drivers na descida

Decisão: D-10, BR-4. Linhas: 1 (I-941). Chamado em step5.

```text
Task: let the merges of ./publication/publication.py (fix, down) use the merge drivers the repository declares.

Today a way down merges with git merge-tree --write-tree and no driver, so a changelog changed on both branches
conflicts.

Wanted: --merge-config <file> (git config lines merge.<name>.name and merge.<name>.driver) applied to the merges,
with the attributes read from the commits merged; a driver that fails is a conflict as today. Step3 confirms that
merge-tree honors the drivers; if not, a per-path --merge-program <program> <ours> <theirs> <base> <path>.

Acceptance checks: a fix of main with a changelog entry goes down to qa and developer with no conflict and no entry
lost.
```

#### G-37 publication: a verificação de fechamento

Decisão: D-10, O-1. Linhas: 15 (I-746, I-778, I-825, I-892, I-968, I-1190 a I-1194, I-1196 a I-1198, I-1305, I-1418).
Chamado em step5.

```text
Task: add a read-only closing check to ./publication/publication.py.

Wanted: check <repo> --flow <file> --branch <b>=<sha>... [--tag <t>=<sha>...] [--local] [--clean] [--down]
[--gone <branch>] [--pr-branch <b>]: one "pending: <what>" line per thing missing (a sha not on the remote branch;
not on the local branch with --local; a change not committed with --clean; a tag absent or on another commit; a way
down pending with --down; a branch still on the remote with --gone or --pr-branch); a remote that cannot be read is
its own pending line. Then "closing check: passed", exit 0, or "closing check: failed (<n> pending)", exit 1; 2
usage. The same check runs at the end of promote, fix, down and adopt.

Acceptance checks: after a fix whose branch is still on the remote, pending names it, exit 1; after its deletion,
passed; an unreadable remote says so.
```

#### G-38 publication: um repositório sem remoto

Decisão: D-9. Linhas: 7 (I-737, I-819, I-886, I-1170, I-1206, I-1230, I-1422). Chamado em step5.

```text
Task: let ./publication/publication.py publish a repository that has no remote.

Wanted: a flow file with "remote": null publishes by moving the local branches (update-ref with the old value as a
lease) and writing the local tags, with the same checks and the same output lines, "local" in place of the remote.

Acceptance checks: a fix of a local-only repository moves its local main and tags it; nothing else changes.
```

#### G-39 publication: os branches locais seguem a publicação

Decisão: D-10. Linhas: 6 (I-738, I-775, I-820, I-1178, I-1213, I-1233). Chamado em step5.

```text
Task: let ./publication/publication.py bring the local branches of <repo> to what it published.

Wanted: --follow-local on promote, fix, down and adopt: after the push, each local branch published moves to the new
sha when it is an ancestor (checked out: merge --ff-only; else update-ref with the old value; absent: created); a
local branch with commits the remote lacks, or a move or local tag that fails, prints "attention: ..." with the
command for a person, never fatal.

Acceptance checks: developer checked out and clean follows by a fast-forward; a local commit ahead: attention, the
branch untouched.
```

#### G-40 publication: o fechamento do ciclo

Decisão: D-10, O-5. Linhas: 5 (I-742, I-755, I-764, I-765, I-774). Chamado em step5 (`promote main`).

```text
Task: let ./publication/publication.py close the cycle after a production.

Wanted: promote --to <last> ... --close [--close-program <program>]: after the publication, every branch below takes
the final commit: by a fast-forward when it holds nothing of its own; else by a close commit whose parents are its
tip and the final and whose tree the program prints (run as <program> <repo> <branch tip> <final>); with no
program, the publication's merge, a conflict left pending. All branches in one atomic push; a branch already holding
the final unchanged; a second run prints "already closed", exit 0. What a close needs (a lockfile, a file the program
asks for) is named before anything moves.

Acceptance checks: qa and developer behind main: fast-forwarded; developer with later work: a close commit; run
again: already closed.
```

#### G-41 publication: prova "untested" e o plano que altera arquivos

Decisão: D-10, D-9. Linhas: 4 (I-612, I-715, I-1187, I-1245). Chamado em step5.

```text
Task: let prove of ./publication/publication.py record an untested result and fail a plan that changes the tree.

Wanted: prove ... --untested records result "untested" (never a pass); promote and fix accept an untested record
only when they are given --untested again for that repository, printing "untested, not run ... never counted
passed". A plan that changes a tracked file in the worktree is a fail, printing the "status --short" lines.

Acceptance checks: untested recorded and accepted with --untested; refused without it; a plan writing a tracked
file fails.
```

#### G-42 workbranch: mover as requests que uma publicação alcançou

Decisão: D-10, BR-3. Linhas: 16 (I-655, I-656, I-658 a I-663, I-744, I-745, I-824, I-1274, I-1276 a I-1279). Chamado em
step5.

```text
Task: add release to ./workbranch/workbranch.py: the moves of the requests a publication reached.

Wanted: release <status> --at <repository>=<sha>[,...] [--stage <path>] [--check <commit>]:
- the requests in the status below <status> (the profile's requests: delivered, released) whose recorded sha every
  repository named holds (the index program's reached command); each one left prints "request:<name> stays: <why>".
- data root in a repository of its own: one transition commit "chore(requests): promote <n> requests to <status>",
  pushed, an unpushed one resumed (pushed first); nothing reached: exit 3.
- data root inside the work repository: the moves staged in <path> (a release path) for the version commit.
- --check <commit>: refuses a commit whose data root changes anything but exactly those moves (shape).

Acceptance checks: two delivered requests, one reached: one moved, the other "stays"; --check refuses an extra file.
```

#### G-43 publication: limite de tempo nas chamadas de rede

Decisão: D-9. Linhas: 1 (I-1437). Chamado em step5.

```text
Task: give every network call of ./publication/publication.py a time limit.

Wanted: every fetch, ls-remote and push, and the pull-request program, runs with a time limit (default 120 seconds,
--timeout <s>); a timeout is a refusal naming the call, nothing published; no dependency on timeout(1).

Acceptance checks: a remote that never answers: refused after the limit.
```

#### G-44 workbranch: o caminho de release, onde a sessão completa o commit de versão

Decisão: O-5. Linhas: 9 (I-249, I-289, I-625, I-626, I-633, I-652, I-1039, I-1045, I-1055). Chamado em step5 (`promote
<alvo> --open`).

```text
Task: let ./workbranch/workbranch.py hold a release path: a checkout of a commit to publish, where a session completes
a version commit, which pushes nothing.

Wanted:
- open --release <target> --at <sha> [--work <w>]: a path of the repository, HEAD detached at <sha> (the tip of the
  branch below), no local branch, record kind=release, flow=<target>, and the tags and candidate number given
  (the profile field record_keys); refused when the work exists ("is open already: publish it or discard it").
- Its hooks: pre-commit allows a commit on the detached HEAD; post-commit and pre-push push nothing (a session's push
  from it is refused with "a release path pushes nothing: its publication does").
- status: "<path>  flow=<target> tag=<tags> head=<sha> uncommitted=<n> in-<base>=yes|no".
- close: one check, HEAD in <remote>/<base> after the publication, else "<name>: its version commit is not in
  <remote>/<base>"; discard as for any path.

Acceptance checks: open --release, a commit there, a push refused; status line; close after the version commit
reached the base.
```

#### G-45 workbranch: os pontos de teste de um commit de transição

Decisão: BR-1 (achado da revisão da step2). Linhas: 1 (I-1372). Chamado em step4, só pelo runner da paridade: os
cenários S-279 a S-282 movem `developer` em quatro momentos de um commit de transição (`CAW_TEST_HOOK_AFTER_CHECKS`,
`_AFTER_OPERATION`, `_BEFORE_COMMIT`, `_BEFORE_PUSH`, `tests/caw-work.sh:1095-1102`); dois deles não têm hook do git
equivalente, e sem o ponto o lado novo não reproduz a corrida de I-1373 e I-1377 a I-1380.

```text
Task: let ./workbranch/ run a command a test gives at fixed moments of a transition commit, so a test can move a
branch at that moment.

Wanted:
- A profile field "test_points" (absent in a real profile): an object whose keys are the moments "after_checks",
  "after_operation", "before_commit", "before_push" and "at_push", each a shell command line.
- At each moment of a transition commit, when its key is set, the command runs with the repository holding the data
  root as its working folder; its output and exit code are ignored, and the transition goes on as it would.
- The moments: after_checks, once the checks of the transition passed and before the move is written; after_operation,
  once the move is written and before it is staged; before_commit, right before the commit; before_push, right before
  the push; at_push, between the push's start and its result.
- No field: nothing runs and nothing prints.

Acceptance checks: a profile with "before_push" set to a command that moves the remote's branch makes the push of the
transition refused and its commit undone as when the remote moves for real; each moment's command runs once, at its
moment, in that folder; a profile without the field behaves as today.
```

#### G-47 workbranch: o close apaga a tracking ref da raiz depois de apagar a branch remota

Decisão: Gap 6. Linhas: 1 (I-310). Chamado em step4.

```text
Task: after `close` deletes a merged work branch on the remote, also delete the remote-tracking ref of that branch in
the repository the path was cloned from.

Wanted:
- When `close` deletes `refs/heads/<branch>` on the remote (the deletion under a lease it already makes), it deletes
  `refs/remotes/<remote>/<branch>` in the source repository too, so a later `git branch -r` or a check of pending work
  there does not show a branch the remote no longer has.
- A branch the close does not delete on the remote (moved, refused) keeps its tracking ref.
- A tracking ref that is already absent is not an error.

Acceptance checks:
- `billing-api` with a work path of `feat/invoice-total` merged into `developer` and fetched in the source
  repository: after `close`, neither the remote nor the source repository has the branch
  (`git -C <source> rev-parse -q --verify refs/remotes/origin/feat/invoice-total` fails).
- A close whose deletion is refused by the remote: the tracking ref in the source repository stays.
- `--dry-run close` deletes nothing.
```

#### G-48 publication: o fechamento do ciclo guarda o que um join trouxe sem o código

Decisão: BR-1. Linhas: 1 (I-763). Chamado em step5.

```text
Task: keep promote --close of ./publication/publication.py from fast-forwarding a branch whose own commits the final
commit holds only as ancestors, without their code.

Today --close fast-forwards every branch below that is an ancestor of the final. A merge may have brought the tip of
developer into the final as a parent while keeping another tree (a first production that joins main and qa and leaves
developer's unreleased work out): the fast-forward then drops that work from developer's files.

Wanted:
- A branch below the one right under the last is fast-forwarded only when its tip is an ancestor of the final and also
  of the branch above it as that branch was before the publication.
- Otherwise, with its tip an ancestor of the final only, it gets the close commit of a branch with work of its own: with
  --close-program, the tree the program prints, its parents the tip and the final; with no program, a commit with
  those parents and the tree of the tip. The line reads "branch <b> <old>..<new> (close of <last>: a join holds its
  commits without their code)".
- Every other case as today.

Acceptance checks:
- billing-api, developer two commits ahead of qa, the version commit a join whose parents include developer's tip and
  whose tree lacks those two commits: promote --to main --close leaves both changes in developer's files, and main is
  an ancestor of developer.
- developer at the tip qa had before the publication: a fast-forward, as today.
- --dry-run prints the same lines and moves nothing.
```

#### G-49 publication: a mensagem de cada tag dada pelo chamador

Decisão: BR-1. Linhas: 3 (I-1455, I-1478, I-1483). Chamado em step5.

```text
Task: let the annotated tags a caller gives to ./publication/publication.py carry a message of the caller's.

Today every tag of --tag <name> is made with its own name as its message.

Wanted:
- --tag-message <name>=<text>, repeatable, on promote, fix and down (and on any command that takes --tag): the
  annotated tag <name> is made with <text> as its message (one line). <name> must be one of the --tag names of the
  run; otherwise, or given twice, or empty: exit 2.
- A tag with no --tag-message keeps its name as its message, as today.
- Reuse is unchanged: a tag object already here, or on the remote on that commit, that is that tag on that commit is
  reused or left out whatever its message; the closing check is unchanged.
- --dry-run prints the message it would give: "would tag <name> <sha12>: <text>".

Acceptance checks:
- fix --on main --tag v1.4.7 --tag-message "v1.4.7=v1.4.7: a patch of v1.4.6": the tag on the remote is annotated and
  its subject is "v1.4.7: a patch of v1.4.6".
- down --into qa --tag v1.4.8-rc.1 --tag-message "v1.4.8-rc.1=v1.4.8-rc.1: includes the fix v1.4.7": the same on qa.
- without --tag-message the subject is the tag's name, as before; --tag-message for a name not in --tag: exit 2,
  nothing published.
```

#### G-50 publication: a descida julgada pela tag de descida, e regularize

Decisão: D-9, BR-3. Linhas: 15 (I-927, I-968, I-1203, I-1298, I-1457, I-1458, I-1465, I-1466, I-1473 a I-1476, I-1480,
I-1481, I-1486). Chamado em step5.

```text
Task: let ./publication/publication.py record the end of a way down with an annotated "descent tag" and judge every
way down by it, never by the content of the branch below; and add a command that ends a way down made by hand.

Today a branch counts as holding the branch above when the tip above is its ancestor, or when it took it by a squash
merge (a commit whose tree is the merge of the commit above): judged by content.

Wanted:
- The flow file may hold "descent": a template with {tag} once, with a prefix or a suffix ("down/{tag}"). {tag} is
  the version tag a way down carries (down/v1.4.8-rc.1 for v1.4.8-rc.1). A descent tag is never a version: the flow's
  version reading ignores it. Without the key, everything stays as today.
- With it, every judgment of a way down (status, down, the way down of fix, check --down, adopt) counts <lower> as
  holding <upper> only when the tip of <upper> is an ancestor of <lower>, or when <lower> holds (by ancestry) the
  descent tag of the newest version tag <upper> holds, or of another version tag on that same commit (several series
  may tag one commit). A descent tag <upper> holds reads as the version it names; a version tag on the same commit
  wins. A squash merge with no descent tag no longer counts: status says "way down: pending".
- down --carries <version tag> names the version the way down carries (default: the newest version tag the commit it
  brings holds; with none: "attention: <sha12> holds no version tag: <branch> gets no descent tag", and the down goes
  on). A down into the lowest branch of the chain adds the descent tag of that version to its tags,
  annotated "<descent>: the way down of <version> into <branch>", in the same push as the branch. A down whose side
  branch (the pull-request route of a protected branch) was merged by a squash adds that descent tag too, on the commit
  the branch took, annotated "<descent>: the way down of <version> into <branch>, its pull request merged by a squash".
- A descent tag that a commit the target already holds carries (made by an earlier step for the same version) is kept
  where it is and never made again: "kept: <descent> on <sha12>, which <branch> holds now", no refusal. A descent tag
  on any other commit refuses as any tag does.
- New command: regularize <repo> --flow <file> --upper <b> --lower <b> [--carries <version tag>] [--lock <folder>]
  [--log <file>] [--order <file> ...] [--dry-run]. <upper> and <lower> are adjacent in the chain (<lower> right
  below), else exit 2. After the fetch:
  a way down already done as judged above: "regularized already: <lower> holds <upper> (<sha12>); nothing moved",
  exit 0. <upper> with no version tag: refused, exit 1. When "git merge-tree --write-tree <lower> <upper>" succeeds
  and gives exactly the tree of <lower>: the descent tag of --carries (default: the newest version tag of <upper>),
  annotated
  "<descent>: the way down of <version> into <lower>, regularized (made outside the flow; its changes already in
  <lower>)", made on the tip of <lower> and pushed alone; "regularized: <descent> on <lower> at <sha12>", exit 0.
  Otherwise: refused, exit 1, naming up to ten files the merge would change (or "a conflict"), nothing moved. Its
  order, with --order, is kind bugfix.

Acceptance checks:
- qa squashed into developer by hand: status says way down pending; regularize makes the descent tag on developer's
  tip; status then says no way down; regularize again: "regularized already", nothing pushed.
- before that squash (developer lacks qa's change): regularize refused, nothing moved.
- a down into developer leaves down/<version> on developer in the same push; a protected qa whose side branch was
  merged by a squash gets the descent tag on the commit qa took, and the way down is not pending.
- a later down into developer carrying the same version, whose target already holds that tag: "kept:", no new tag.
- without "descent" in the flow file: every scenario as before.
```

#### G-51 publication: uma ordem que nomeia a sua work e um alvo que não é um branch

Decisão: O-1. Linhas: 8 (I-099, I-855, I-921, I-937, I-1143, I-1427, I-1472, I-1477). Chamado em step5.

```text
Task: let the person's order that ./publication/publication.py requires (--order <file>) name the work it covers and
a target word that is not a branch.

Today an order is {"kind": ..., "target": "<branch>", "at": ...}, and fix --on <b> needs the target <b>.

Wanted:
- --order-target <word>, repeatable, on every command that takes --order and on order-check: the order must hold one
  of these targets instead of the branch the command would need (for example "merge", one order for every command of
  one fix whatever its branch; "qa", "main" and "merge" together for a command any of them allows). Without it, as
  today.
- An order line may hold "work": "<name>". --order-work <name> on the same commands: the newest order of the kind
  counts only when it names no work or that one; one naming another work is refused, exit 1: "refused: the order on
  line <n> names the work <other>, not <name>". Without --order-work, a work in the line is ignored.
- The newest order of the kind is the one judged: an order of another target refuses ("the order on line <n> is for
  <target>, not <word>"), so a newer order of another target replaces an older valid one. Spending is unchanged.

Acceptance checks:
- {"kind": "bugfix", "target": "merge", "work": "2026-12-05-total-cents"}: fix --order-target merge --order-work
  2026-12-05-total-cents is accepted; with --order-work 2026-12-05-other: refused, nothing published.
- a newer {"kind": "bugfix", "target": "qa"} after it: fix --order-target merge refused, naming qa.
- order-check --order-target qa --order-target main --order-target merge accepts any of the three.
- without the new options every order scenario behaves as before.
```

#### G-52 workbranch: fechar um caminho de descida que a base tem por outro commit

Decisão: D-9, Gap 6. Linhas: 4 (I-1452, I-1467, I-1468, I-1485). Chamado em step5.

```text
Task: let close of ./workbranch/workbranch.py close a work branch whose base holds its change through another commit
that the caller names, as when its pull request was merged by a squash.

Today close refuses a path whose branch is not an ancestor of its base ("<branch> is not in <base>").

Wanted:
- A command held <work>[/<path>] <sha> records in the path's record the commit of the base that holds its branch, and
  the commit the branch is at now; <sha> must name a commit of the repository (else exit 2); "held: <path> <sha12>".
  --dry-run says it and writes nothing.
- close (and --dry-run close): while the branch is still at the commit recorded with held, and the held commit is in
  the base, the branch counts as in its base, and its commits up to there as on the remote (its remote branch may be
  gone since the merge). A branch that moved since, or a held commit the base does not hold: held is ignored, the
  usual checks. Everything else of close is unchanged (uncommitted files, a stash, commits off the remote, the work's
  other files still refuse; the remote branch, when it is still there, is deleted under the lease on its tip).
- status shows "held: <sha12>" for such a path.

Acceptance checks:
- a path whose branch the base took by a squash, its remote branch deleted: close refuses; after held with the squash
  commit: close removes it.
- held with a commit the base does not hold: close still refuses.
- a commit made in that path after held, not pushed: close refuses.
- --dry-run close lists the same losses and the same exit code, and removes nothing.
```

#### G-53 workbranch: os registros de step num data root próprio

Decisão: Gap 3, BR-4. Linhas: 5 (I-031, I-507, I-508, I-510, I-511). Chamado em step4.

```text
Task: the index commands that change the steps of a request commit at once, in a data root of its own.

Wanted, with data_root.in own:
- index set <name> --step <id> <field>=<value>... and index steps-reset make one commit of the data root holding the
  entry alone, pushed at once, through the transition commits of the component; step start and step done alike.
- The commit is made from HEAD's own state, never from the work tree: another session's change not committed stays on
  disk, on top, and never holds the record up. HEAD moved meanwhile: made again once.
- Titles: "chore(requests): step <id> of <name>" and "chore(requests): reset steps of <name>"; one body line
  "- <field>=<value>" per field.
- The same record twice: no second commit, exit 0. An unknown step: exit 2, nothing committed. A bare <name> is a
  request.

Acceptance checks:
- another entry changed on disk: the record commits its own entry alone, that change left on disk and out of HEAD.
- a refused shape leaves the data root as it was; --dry-run changes nothing.
- the remote away: the commit stays; back: the next transition pushes both.
```

#### G-54 workbranch: a branch de um data root próprio que o perfil não fixa

Decisão: BR-4. Linhas: 1 (I-1141). Chamado em step4.

```text
Task: with data_root.in own, let the profile leave data_root.branch out.

Wanted: the branch is the one checked out in the data root when the command runs; a detached HEAD is refused, nothing
changed. A profile that names the branch: as before.

Acceptance checks: a data root on trunk and no branch in the profile: a start commits and pushes trunk; detached:
refused, nothing changed.
```

#### G-55 workbranch: push de um caminho só, e a recusa que nomeia a branch

Decisão: BR-4. Linhas: 2 (I-259, I-274). Chamado em step4.

```text
Task: push one path of a work, and name the branch in every refusal of a push.

Wanted:
- push <work>/<path name> pushes that path alone, with the checks push <work> makes for each; an unknown path is
  refused naming the paths of the work, nothing pushed.
- "NOT pushed: <branch> stays only in this path" in place of "NOT pushed: the commit stays only in this path", in the
  hooks too.

Acceptance checks: in a work of two paths, an env file committed in the other path does not hold the named one; in the
named one it refuses the push, the line naming the branch; --dry-run pushes nothing.
```

#### G-56 workbranch: run --level production

Decisão: BR-4. Linhas: 1 (I-210). Chamado em step4.

```text
Task: run --level takes a whole number of 1 or more, or the word production, given to the record program as it is.

Anything else: exit 2, the command not run.
```

#### G-57 workbranch: open acha o caminho pela fonte e aceita um link da pasta base

Decisão: Gap 2, BR-4. Linhas: 3 (I-104, I-114, I-144). Chamado em step4.

```text
Task: open finds a path by the source it was cloned from, and names a repository reached by a link.

Wanted:
- Before it makes a path, open looks in the work's folder for one whose recorded source is that repository: on the
  same branch it is reopened under the folder name it has; on another branch, refused.
- A repository given by a link inside a base folder of the profile is named by the link's place, and accepted when the
  link points outside.

Acceptance checks: a path billing-api whose source is acme/billing-api is reopened, no second path made; the same
repository given by its link and by its real place in one call: refused, nothing made.
```

#### G-58 workbranch: branch_types contra um fluxo que devolve uma classe

Decisão: BR-4. Linhas: 1 (I-051). Chamado em step4.

```text
Task: compare the profile's branch_types with the word before the first / of the branch name, not with what the git
flow's type prints (it may print a class, ordinary). check-create still decides first.

Acceptance checks: with a flow that prints ordinary, ["feat"] opens feat/invoice-total and refuses docs/invoice-total
with nothing made; start --branch follows the same rule.
```

#### G-59 workbranch: os programas do perfil com argumentos

Decisão: BR-2. Linhas: 0 (nenhuma linha própria: o perfil nomeia as pontes). Chamado em step4.

```text
Task: each of the profile's programs (git_flow, guard_bash, run_record, index_py, session_names) takes a path, as
today, or the argv it starts with, the component's arguments added after it.

Wanted: in every argv of the profile {root} is its root and {profile} the absolute path of its file; one helper builds
the argv; the merge driver of the index works with a list, each word quoted. An empty list or a program that does not
exist: exit 2 naming the field.

Acceptance checks: a git_flow given as a list with --profile {profile} receives it before the component's arguments in
open, run, index, step start and the hook of a commit; the same profile with paths behaves as before.
```

#### G-60 workbranch: index set steps= com o arquivo da request

Decisão: Gap 3, D-8, BR-4. Linhas: 4 (I-512, I-513, I-514, I-515). Chamado em step4.

```text
Task: index set <name> steps=<json> in a data root of its own goes with the request's own file.

Wanted:
- For a request in progress, its file as it is on disk goes with the change: the secret scan judges it first, the index
  program runs on the copy of HEAD with that file in it, and one commit "chore(requests): steps of <name>" holds both
  alone, its shape checked, pushed at once. Refused at any point: the index as it was, the edit of the file kept.
- For a request in any other status: the index program runs on disk, nothing committed.

Acceptance checks: headings and steps changed together: one commit of the two paths; a secret in the file: refused,
nothing changed; another session's change to another entry stays on disk.
```

#### G-61 workbranch: um data root próprio sem o remoto que o perfil nomeia

Decisão: BR-4. Linhas: 1 (I-1141). Chamado em step4.

```text
Task: with data_root.in own, a repository that has no remote of the profile's name behaves as with remote null: the
commit is made and stays local, with one line "attention: <data root name> has no remote <name>: the commit stays
local". A remote that exists and cannot be reached is not this case.

Acceptance checks: start, drop and merged in a data root with no remote: committed, exit 0, that line printed.
```

#### G-62 a G-82: o que a primeira rodada da paridade achou

A rodada do dono de 2026-12-22 mostrou estes gaps, menos G-82, achado na leitura do código. Todos são de workbranch e
entram no step4, menos G-82, de publication, que o step5 constrói. O cenário entre parênteses é o que mostrou o gap, ou
o que o prova.

- **G-62**, open sem `update-ref --stdin` (S-020, S-060; decisão: as travas da sessão; linhas: I-129): open copies no
  remote ref and no tag of the source, one ref per git command and never `git update-ref --stdin`, which the locks of a
  session refuse.
- **G-63**, discard recusado quando a request não pode voltar (S-346; decisão: D-9; linhas: I-1385, I-1387, I-1388): the
  request file sits in the folder of doing and the index says otherwise, or the file it would go to exists: refused,
  exit 1, the work kept. The file gone from doing: one attention line, the discard goes on.
- **G-64**, a mudança de outra sessão no índice (S-143; decisão: D-9; linhas: I-481): for a request the branch holds,
  `index.json` with a change not committed refuses start and merged before anything is written; an edit of the request
  file alone goes inside the transition commit, scanned for secrets first.
- **G-65**, o commit add só sai com o move aprovado (S-139; decisão: D-9; linhas: I-483, I-495): the commit of a request
  written by hand and the move after it are built and checked before the first push and pushed together; a refusal
  undoes both.
- **G-66**, a base local só para o tipo que parte da base padrão (S-298; decisão: D-9; linhas: I-132): with the remote
  not fetched, a type that starts from another permanent branch is refused whether or not a version tag exists.
- **G-67**, a base que o remoto não tem (S-298; decisão: D-1; linhas: I-133): after a fetch that worked, a base absent
  on the remote refuses the open, nothing created, unless the git flow program names another base.
- **G-68**, um data root próprio com commits feitos à mão (S-076, S-334; decisão: D-9; linhas: I-1138, I-1141, I-1356,
  I-1382): a transition reads the branch as it is here and sits on the commits a person made, each scanned and named on
  a line; with nothing of its own to commit, nothing is pushed.
- **G-69**, open de vários repositórios como o de um (S-064, S-067; decisão: BR-3; linhas: I-131, I-133): with local
  start allowed, an unreadable remote starts from the local base with the attention line; the base is asked with the
  heads the remote has now.
- **G-70**, um registro que perdeu a base (S-292; decisão: Gap 8; linhas: I-065, I-262): a branch with any key of the
  record is the recorded one; status shows `base=?` and push goes; close and discard refuse what they cannot judge.
- **G-71**, o juiz de lugar e o que fica no caminho (S-087; decisão: D-7; linhas: I-222, I-227): `/dev/null` is never a
  place, and the reading forms of `git config` run; the writing forms are judged as before.
- **G-72**, uma pasta de work vazia (S-330; decisão: BR-4; linhas: I-433): close and discard remove a work folder with
  no path in it; any file of the person there refuses.
- **G-73**, o campo agent_env do perfil (S-012, S-048; decisão: BR-4; linhas: I-203, I-492, I-1384): the name of a
  variable: set in the environment, the commits end with the agent line; absent from the profile, `--session` decides.
- **G-74**, reabrir sem sessão guarda a dona (S-043, S-044; decisão: BR-4; linhas: I-068, I-147): a reopen with no
  `--session` keeps the session recorded.
- **G-75**, o README do arquivo morto num drop (S-301; decisão: Gap 4; linhas: I-574): drop writes the README of the
  archive when it is missing, in the same commit, as archive does.
- **G-76**, os códigos de saída trocados (S-274, S-340; decisão: BR-4; linhas: I-184, I-473, I-1410): a data root that
  is no repository: exit 1; the name README and a merged with no request: exit 2.
- **G-77**, a resposta que nomeia a work, o caminho ou a branch (S-089, S-303; decisão: BR-4; linhas: I-262, I-495,
  I-1141): every refusal, and every answer of a command that pushed, names what it is about and what stayed.
- **G-78**, o caminho inteiro apagado por find (S-086; decisão: D-7; linhas: nenhuma): `find <the path itself> -delete`
  is refused as `rm -rf .` is; a narrower find runs. The review of step4 found lines that looked narrower and reached
  the `.git` (an action before its tests, `-name hooks`): the line is tried on what the `.git` holds.
- **G-79**, o push de uma transição que falha num data root próprio (S-083, S-154; decisão: dono, 2026-12-22; linhas:
  I-1381): the commit stays local with an attention line and exit 0, and the next command that writes there sends it; a
  secret, or a scan that cannot run, still refuses and undoes. A data root inside the work repository rolls back as
  before.
- **G-80**, o texto do README do arquivo morto (S-154, S-339; decisão: Gap 4; linhas: I-574): the profile field
  `archive_readme` names the file whose bytes are written; absent, the text of the component.
- **G-81**, open manda o que ficou por mandar (S-083; decisão: D-9; linhas: I-494): open with `--request`, in a data
  root of its own, sends the transition commits that wait once the paths are open, and never fails for it.
- **G-82**, publication sem `update-ref --stdin` (cenário: o step5 escolhe; decisão: as travas da sessão; linhas:
  nenhuma): the publication moves the local refs one per git command, with the old value of each and the ones already
  moved put back when one fails, never `git update-ref --stdin`, which the locks of a session refuse.

#### G-83 a G-91: o que a segunda e a terceira rodadas da paridade acharam

As rodadas do dono de 2026-12-22 mostraram estes gaps, todos de workbranch e do step4. O cenário entre parênteses é o
que mostrou o gap, ou o que o prova.

- **G-83**, o primeiro índice de uma branch (S-240, S-334; decisão: D-9; linhas: I-483): a request written by hand in a
  data root whose branch holds no index yet: the first `index.json` enters in the `add` commit, scanned for secrets
  before anything changes.
- **G-84**, o arquivo do item que o git não tem (S-334; decisão: D-9; linhas: I-485): an item whose file is not tracked
  refuses before any commit is built, naming the file.
- **G-85**, uma varredura de segredos por push (S-067, S-304; decisão: D-8; linhas: I-271, I-1064): the pre-push hook
  scans alone when the file git runs is, byte for byte, the one open wrote and is executable; when it is not, the push
  scans too. No option or variable skips a scan.
- **G-86**, o push recusado diz como mandar de novo (S-154, S-304; decisão: BR-4; linhas: I-1141): a commit that did not
  leave names its branch, says it stays only in this path and gives the command that sends it.
- **G-87**, um commit fora da branch própria (S-240; decisão: BR-4; linhas: I-1049): the refusal of the pre-commit names
  where HEAD is, another branch or no branch.
- **G-88**, as linhas do programa do índice num drop e num archive (S-151, S-154; decisão: BR-4; linhas: I-571, I-580):
  what the index program says of the item (who references it) is printed.
- **G-89**, o que a checagem do índice achou depois de um merge (S-071; decisão: BR-4; linhas: I-1130, I-1131): the
  lines of the check come before the refusal, which names the path; the refusal of a missing merge driver names the
  branch to open again.
- **G-90**, a base que falta no remoto, e a manutenção sem developer (S-298; decisão: BR-4; linhas: I-133): the refusal
  names the branch asked and the missing base; the profile field `caller.pre_adoption: "refuse"`, of the maintenance
  alone, refuses the open instead of falling back to another base.
- **G-91**, a recusa de merged nomeia o caminho (S-333; decisão: BR-4; linhas: I-469, I-482): every refusal of merged
  names the work branch path it judged.

#### G-92 a G-94: um work aberto pelo comando de hoje

O teste do `qa` e a comparação mais rigorosa de 2026-12-22 mostraram estes gaps, todos de workbranch e do step4: o que
se perdia ao retomar um work que o comando de hoje abriu. O cenário entre parênteses é o que prova o gap.

- **G-92**, a varredura de um registro antigo (S-416; decisão: BR-8; linhas: I-145): a record adopted from the old keys
  names no scanner: it takes the one of the profile, and an open again writes the scanner of the profile over the
  recorded one, so a push of that work is scanned and goes.
- **G-93**, o último push de um registro antigo (S-416; decisão: BR-8; linhas: I-272): the hooks the old command wrote
  stay until the path is opened again, and write the sha they pushed in the old key: the sha pushed last is that one
  when it is ahead of the one recorded.
- **G-94**, um clone de promoção aberto pelo comando de hoje (S-310, S-311, S-333; decisão: BR-8; linhas: I-1039,
  I-1055): a path holding the old key `flow` of the maintenance (the profile field `legacy_record.release`) is read as a
  release path, nothing written: it pushes nothing, merged and step refuse it, and status and close read its base.

#### G-95 a G-98: o que a revisão do step4 achou

A revisão independente de 2026-12-22 mostrou estes gaps, todos do step4. O cenário, ou o teste do componente, entre
parênteses é o que prova o gap.

- **G-95**, o que `run` não deixa rodar (S-085, S-086; decisão: D-7; linhas: I-226, I-227): a git subcommand that
  reaches a remote by itself (`send-pack`, `http-push`, `fetch-pack`, `archive --remote` and the like, also as
  `git-send-pack`) reaches out as `push` does; a path in the `.git` of the place written in another case (`.GIT/x`) is a
  path in it; a recursive `chmod`, `chown` or `chgrp` of the place itself, and a `find` that runs one there, is judged
  as `rm -rf` of it (test_a_change_of_modes_of_the_whole_path_asks): git runs no hook that is not executable.
- **G-96**, o que o close de um caminho de release perderia (test_a_release_path_of_the_old_command e
  test_close_after_the_version_commit_reached_the_base; decisão: BR-4; linhas: I-289): files not committed and stashes
  refuse the close of a release path too, not only a version commit out of its base.
- **G-97**, um start-over cujo commit não pode ser feito (test_start_over_writes_the_line_in_the_request; decisão: BR-4;
  linhas: I-297): in a data root of its own, an `index.json` or the file of the request with changes not committed, or a
  request not in the index, refuses the start over before any deletion.
- **G-98**, a pergunta do push sem tabela (S-018; decisão: BR-1; linhas: I-1056): `check-push` reads nothing from the
  table, so `--table` may be left out: a side whose git flow is its own program sends that one question to the
  component.

#### G-99 a G-106: o que a paridade ampliada achou

A comparação dos motivos de cada recusa e os 26 cenários que faltavam na paridade, em 2026-12-22, mostraram estes gaps,
todos do step4. O cenário entre parênteses é o que prova o gap. A edição não commitada do arquivo de uma request, no
`start`, vai num commit próprio antes do movimento, como o G-20 já pedia.

- **G-99**, um comando que não começa (S-086; decisão: BR-4; linhas: I-236): a command `run` cannot start says `error:
  cannot run <command>: <why>; nothing was run`, exit 127 (not found) or 126 (not executable), as a shell does, never a
  traceback.
- **G-100**, o índice que não diz as steps (S-333; decisão: BR-4; linhas: I-474, I-1133): a `merged` whose request the
  index cannot read is refused before anything is written, `the index could not say whether request:<name> has <unit>s
  left: <why>`; when the gate refuses too, the refusals of `merged` itself are said first.
- **G-101**, o arquivo da request que sumiu (S-334; decisão: D-1; linhas: I-485): an entry whose file git does not have
  is known to the index: the refusal says `its file is gone: <path>`, never that the request is unknown.
- **G-102**, as palavras do git numa recusa (S-334, S-298; decisão: BR-4; linhas: I-137, I-496): a commit git or a hook
  refuses, and a remote that cannot be read by `open`, keep what git said in the refusal.
- **G-103**, a varredura que não rodou (S-078; decisão: D-8; linhas: I-190, I-1073): the scan of the files of a commit
  answers 1 only with a finding in its output; one that fails with none did not run, exit 2, and the refusal says so.
- **G-104**, o arquivo da request depois de um movimento (S-048, S-102, S-143, S-347; decisão: BR-1; linhas: I-208,
  I-296, I-497): a start, a discard, a repair and a merged print where the file went, `request: <file> (<status>...)`,
  on both sides.
- **G-105**, a linha de um start over (S-113; decisão: Gap 6; linhas: I-312, I-1390): the line `Discarded on <date>:
  started over.` goes only after a summary of a stop that has none after it: a second start over adds nothing.
- **G-106**, o que uma step confere (S-146, S-336 a S-338; decisão: Gap 3; linhas: I-528, I-534, I-540, I-543, I-553,
  I-555): `step start` and `step done` refuse a path whose HEAD is not on its work branch or with changes not committed,
  and `step done` pushes first what its hook left behind; a merge of the base whose commit a hook refuses is left to
  finish, exit 3, as a conflict; `step range` fetches the remote first, and says when a path records no base; `--at`
  takes a sha alone in a work of one path; `--request` may name another request than the one linked, and an empty name,
  or none at all, is a usage error.

#### G-107 publication: o commit de versão sobre o join de uma primeira produção

Decisão: D-10. Linhas: 1 (I-694). Chamado em step5. Achado na construção do G-48: o `promote --ref` recusa um commit de
versão cujo pai não é a ponta de qa no remoto, então o join da primeira produção (I-694, I-710) não chega à publicação, e
a primeira verificação do G-48 (S-400) não tem rota. Decidido pelo orquestrador, sem pergunta: D-10 já escolheu o join de
P nos dois lados, e o join é feito pelo programa do commit de versão do lado (I-694); falta só o componente aceitá-lo.

```text
Task: let promote --to <last> --ref <sha> of ./publication/publication.py publish a version commit built on a join of
<last> and the candidate: the first production of a <last> that holds commits the candidate lacks.

Today promote --ref refuses a version commit whose parent is not the remote tip of the branch right below <last>.

Wanted:
- The version commit <sha> may also have as its only parent a join commit J when all of these hold, judged after the
  fetch: J has exactly two parents, the remote tip of <last> and the remote tip of the branch right below it (the
  candidate), in any order; the tree of J is exactly the tree of the candidate; and the tip of <last> is not an
  ancestor of the candidate (it holds commits the candidate lacks). Any other shape is refused as today, exit 1,
  nothing moved; a join when the tip of <last> is already an ancestor of the candidate is refused too: "a join is only
  for a <last> that holds commits <below> lacks".
- Accepted, it prints "join: <last> <sha12> joined to <below> <sha12> (a first production: <last> holds commits never
  homologated)" before the usual lines, and publishes <sha> to <last> as any version commit (it is a fast-forward of
  <last>, since J holds its old tip). Everything after is unchanged: the tags, the closing check, the cycle close with
  --close (the branch right below fast-forwards to <sha>; a branch further below whose tip is in <sha> but not in the
  branch above as it was before the publication gets a close commit), the order, the lock, the log, the pull-request
  route, the record of a publication pushed one ref at a time.
- --dry-run prints the same lines and moves nothing.

Acceptance checks:
- billing-api: main at M, with one commit X qa lacks; qa at the candidate C (no X); developer at M. J = a commit with
  the tree of C and parents M and C; V = the version commit on J. promote --to main --ref V --close: main at V, the
  join line printed; qa fast-forwards to V; developer gets a close commit whose parents are M and V and whose files
  hold X, with the line "a join holds its commits without their code"; main is an ancestor of qa and of developer.
- a J whose tree differs from C's, or whose parents are not exactly the two remote tips: refused, exit 1, nothing moved.
- a J when main holds nothing qa lacks: refused, exit 1, nothing moved.
- --dry-run of the first check prints the same lines and moves nothing.
- a version commit whose parent is the candidate: everything as before.
```

#### G-108 publication: a versão de cada passo da descida, no mesmo push do fix

Decisão: O-6. Linhas: 2 (I-894, I-1459). Chamado em step5. Achado na construção do G-50: o `fix` e o `down` do
componente fazem cada passo da descida por um avanço rápido ou um merge do git, e as tags de `--tag` vão todas no commit
de `--on`; assim o passo em qa não cria a candidata nova, nem o de developer muda o título do CHANGELOG, como a leitura
de O-6 confirmada pede (o push único do fix com o rc novo em qa e só a descida em developer). Nos dois lados de hoje
quem decide é o programa `down-version` de cada lado (I-1459), que fica no lado (perfil `programs.flow_bugfix`); falta
o componente chamá-lo em cada passo. Decidido pelo orquestrador, sem pergunta: é o como de O-6, um programa do chamador
num ponto fixo, como `--close-program` (Gap 7).

```text
Task: let fix and down of ./publication/publication.py give each step of the way down the version that a program of
the caller decides, in the same push as the rest.

Today each step of a way down is a fast-forward or a merge commit made by git, and every tag of --tag goes on the
commit of --on (fix) or of the step (down).

Wanted:
- --down-program <program> on fix and on down. For each step of the way down (each branch that gets a new tip,
  including a step resolved with down --into <b> --ref <rev>), after its fast-forward or merge is made and before
  anything is pushed, the program is run as: <program> --repo <repo> --branch <branch> --commit <sha> [--carries
  <tag>]..., where --carries lists the version tags the step carries: for the first step, the version tags of the
  fix's own --tag (or, for down, the newest version tag of each series the commit it brings holds); for a next step,
  the tags the step above got from the program, else what it carried.
- It prints one JSON object on stdout: {"tags": [{"name": "<tag>", "message": "<one line>"}...], "tree": "<tree id>"
  or null, "say": ["<line>"...]}. Each line of "say" is printed as given. "tree": the step's commit is made with that
  tree instead (a merge keeps its parents and its message; a fast-forward becomes one commit on top of the tip it
  took, its message the first line of "say" or "chore(release): the version of <branch>"). "tags": annotated tags on
  the step's final commit, with their messages, carried to the next step. An empty object changes nothing.
- The tags and commits it gives go in the same atomic push as the rest (and in the record of a publication pushed one
  ref at a time, and in its identity, so a rerun makes the same objects), are checked like any tag (a tag on another
  commit refuses), and --dry-run prints them ("would tag <name> <sha12>: <message>").
- A program that exits non-zero, or prints no such object, or a tree that is not one: refused, exit 1, nothing pushed:
  "the version of <branch> on the way down could not be decided: <its first line of stderr>".
- With the flow key "descent", the descent tag of the lowest branch carries the version the step above it took.
- Without --down-program: everything as today.

Acceptance checks:
- billing-api, main at v1.4.6, qa at v1.4.7-rc.2 above developer: fix --on main --tag v1.4.7 --down-program P, where P
  gives qa {"tags": [{"name": "v1.4.8-rc.1", "message": "v1.4.8-rc.1: includes the fix v1.4.7"}]} and developer a tree
  whose CHANGELOG.md top title is changed: one atomic push carries main with v1.4.7, qa's step with v1.4.8-rc.1, and
  developer's step with the changed title; with "descent": down/v1.4.8-rc.1 on developer; P saw --carries v1.4.7 for
  qa and --carries v1.4.8-rc.1 for developer.
- P failing for developer: exit 1, nothing pushed (main, qa and developer unchanged on the remote).
- down --into qa --ref <rev> --down-program P: the resolved step tagged as P says.
- --dry-run of the first check prints the same lines and pushes nothing.
- without --down-program: every scenario as before.
```

#### G-109 e G-110: o que a fatia 3 da construção achou

Achados na construção de `bugfix` (step5), decididos pelo orquestrador por BR-1 e O-6, sem pergunta: o merge driver
do CHANGELOG.md só roda onde o `.gitattributes` do repositório o nomeia, e os repositórios dos dois lados não o nomeiam;
e os dois lados de hoje apagam o branch do fix no remoto depois da publicação (`flow_delete_work_branch`, sem fechar o
clone), o que nenhum componente faz.

```text
G-109. Task: let ./publication/publication.py take merge attributes from the caller.

Today a merge driver of --merge-config runs only where the .gitattributes of the commit merged into names it.

Wanted:
- --merge-attributes <file> on every command that takes --merge-config: a gitattributes file of "<path pattern>
  merge=<name>" lines, each <name> one of the drivers --merge-config sets. It applies to every merge the script makes
  or judges (a way down, a close, a merge-tree check), over the .gitattributes of the commit merged into, never
  written into the repository or its config.
- A line that is not "<pattern> merge=<name>", or a name no driver of --merge-config sets: exit 2, nothing done.
- Without it: as today.

Acceptance checks:
- billing-api with no .gitattributes, CHANGELOG.md changed on both sides of a way-down step, a driver "changelog" in
  --merge-config and "CHANGELOG.md merge=changelog" in --merge-attributes: fix goes down with no conflict, the driver's
  result in the step's commit.
- the same without --merge-attributes: a conflict, as today.
- a name with no driver: exit 2, nothing published.
- --dry-run judges with the same attributes.
```

```text
G-110. Task: let fix of ./publication/publication.py delete the work branch of the fix on the remote once it is
published.

Today nothing deletes the branch the fix came from.

Wanted:
- fix --branch <work branch>: after the push (or, by the pull-request route, after the merge), the branch is deleted on
  the remote by a plain push of its deletion (never forced) only when the remote target holds the published commit; a
  remote target that does not show it: "attention: <target> of the remote does not show <sha12>: <branch> stays on the
  remote", exit unchanged. Deleted: logged as the step "deleted", the line "deleted: work branch <branch>", and checked
  gone by the closing check (as --gone does). Already gone: "already gone from the remote: <branch>", silent on a rerun.
- --branch never names a permanent branch of the flow or a tag: exit 2.
- --dry-run says "would delete: work branch <branch>" and deletes nothing.
- Without it: as today.

Acceptance checks:
- fix --on main --branch fix-main/total-cents: published, the branch gone from the remote, the closing check passes.
- the same branch already deleted: published, "already gone from the remote", no error.
- --branch main: exit 2, nothing published.
- --dry-run: the branch still on the remote.
```

#### G-111: a produção de um candidato que qa já passou

Achado na paridade (S-177, S-184, S-186), decidido pelo orquestrador por BR-1: hoje a produção sai do candidato
homologado mesmo quando qa tem commits depois dele ("qa holds 1 commit(s) after v1.1.0-rc.1: they stay out"); main vai
para o candidato, e qa guarda os commits a mais. O `promote --to main --ref` da publication recusa esse caso.

```text
G-111. Task: let promote --to main --ref of ./publication/publication.py publish a candidate that the branch below
already went past.

Today --ref must be the tip of origin/<from> or a join; a candidate qa went past is refused ("is not built on
origin/qa: publishing it would drop the 1 commit of qa it lacks").

Wanted:
- promote --to main --ref <sha> where <sha> is in the history of origin/<from> (an ancestor of its tip, the candidate
  homologated) and holds origin/main: main moves to <sha> (and its tags), and <from> is not moved; the commits of
  <from> after <sha> stay there, said in one line "kept: <from> holds <n> commit(s) after <sha12>: they stay out".
- The closing check judges main at <sha> and <from> still holding main; --close closes each branch below onto the new
  main only where it does not hold it already (here <from> holds it: nothing to close there).
- A <sha> not in the history of origin/<from>, or that does not hold origin/main (and is no join): refused as today.
- Dry run says the same and moves nothing.

Acceptance checks:
- qa at v1.1.0-rc.1 plus one commit, promote --to main --ref <the rc commit>: main and v1.1.0 on the rc commit, qa
  unchanged, the "kept:" line, the closing check passes.
- the same with --close: developer, which holds qa, is not moved.
- a --ref on a side branch, not in qa's history: refused, nothing published.
- --dry-run: nothing moves.
```

#### G-112 e G-113: o que a rodada 4 da paridade achou

Decididos pelo orquestrador por BR-1, a paridade com hoje.

```text
G-112. Task: let promote --to main --ref of ./publication/publication.py take a version commit made on a candidate the
branch below went past.

G-111 takes a <sha> in the history of origin/<from>. The production of today makes its version commit on top of the
homologated candidate, so that commit is not in the history of origin/<from>; it is refused ("is not built on
origin/qa").

Wanted:
- the same path as G-111 (only the last branch and its tags move, the "kept:" line, the closing check, --close) also
  for a <sha> whose first parent is in the history of origin/<from> (the candidate), that holds origin/<last>, and that
  adds only its own commit on that parent.
- Anything else refused as today.

Acceptance checks:
- qa at v1.1.0-rc.1 plus one commit, a version commit on the rc commit, promote --to main --ref <that commit>: main and
  v1.1.0 on it, qa unchanged, "kept:", the closing check passes.
- a <sha> two commits past the candidate, off qa's history: refused.
```

```text
G-113. Task: let release of ./workbranch/workbranch.py commit the moves of a data root its own while another session
has uncommitted changes there.

Today it refuses "has changes not committed (another session's?)". The flow of today commits only the moves by path and
leaves another session's uncommitted change in the index of requests as it was (read how in
workspace/scripts/lib/ of the clone, the promotion's move of the requests).

Wanted:
- the commit holds exactly the moves (the files moved and their entries of index.json), built from the committed
  index.json plus those entries, never another session's change; after it, the working tree still holds that change,
  on top of the moves.
- The shape check of the commit as today. A change of another session to an entry the release moves: refused, nothing
  committed.

Acceptance checks:
- index.json with another request's entry changed and not committed: release commits the moves only, the change still
  in the working tree after.
- the change on an entry the release moves: refused, nothing committed.
```

#### G-114: o que a rodada 5 da paridade achou

Decidido pelo orquestrador por BR-1: hoje (`flow_push_or_pr`) qualquer recusa do push de main é tratada como main
protegido e abre o pull request.

```text
G-114. Task: let the pull-request route of ./publication/publication.py take a remote that declines the whole atomic
push.

Today the route is taken only when the remote names the protected branch's ref as refused; a pre-receive hook that
declines the whole atomic push gives every ref, the tag too, "[remote rejected] (pre-receive hook declined)", the
protected ref named only in a "remote: ..." line, and the publication refuses "origin rejected the push: nothing
published".

Wanted:
- with --pull-request given: a push the remote rejects ref by ref with one same reason for every ref (a hook declining
  the push), where a branch the route covers is among them, takes the pull-request route as a protected branch does,
  nothing tagged before its merge. Without --pull-request: refused as today.
- A refusal that differs between refs, or that names no branch the route covers: refused as today.

Acceptance checks:
- a pre-receive hook that declines every push to main, the atomic push of main and its tag, --pull-request given:
  "pending: pull request", nothing tagged, the rerun after the merge completes.
- the same with no --pull-request: "origin rejected the push: nothing published", as today.
```

### 3.4 Matriz de paridade

Como a matriz roda no laboratório do fluxo, a partir de `tests/flow-lab.sh` como ele existe hoje:

- O que o laboratório oferece: `open <work>` monta `.work/clones/<work>/agent-flow-lab/` com uma raiz em `developer`
  (o primeiro commit é a árvore da branch em mudança), um remoto bare com `developer`, `qa` e `main`, e um clone de
  trabalho aberto pelo `tests/caw-work.sh` da própria raiz do laboratório (`tests/flow-lab.sh:932-986`); `mark` e
  `back` gravam e restauram um ponto de retorno com refs, config, hooks e o estado ignorado pelo git de cada
  repositório (`tests/flow-lab.sh:734`, `851`); `flow <work> -- <args>` roda o `tests/caw-work.sh` da raiz do
  laboratório no sandbox da sessão (`tests/flow-lab.sh:3584-3591`, `cw` em `352-357`); `order` grava a ordem do dono
  (`tests/flow-lab.sh:446`, `3592-3600`). Todo comando roda com `HOME`, config do git e sessão próprios
  (`lab_env`, `tests/flow-lab.sh:310-324`).
- O que falta e o step4 constrói (o agente 4, BR-5): o runner da paridade, em `components/scripts/aiwp-cmds/tests/`, que
  recebe a pasta do laboratório (`tests/flow-lab.sh` não muda) e, para cada cenário: marca o ponto `s-nnn`; roda o cenário com o comando antigo, o de P
  (`workspace/scripts/aiwp-cmds.sh`, `aiwp-flow.sh`, `lib/`) ou o de M (`tests/caw-work.sh`, `tests/lib/flow.sh`) tirado
  do commit base da work (`git show <base>:<caminho>` para uma pasta `old/` do laboratório); guarda saída, exit, refs,
  `git config --local` de cada repositório e a árvore de trabalho; volta ao ponto (`back <work> s-nnn`); roda o mesmo
  cenário com o `aiwp-cmds.sh` novo e o perfil do lado (`--profile`); compara. As comparações normalizam shas, datas,
  o nome da pasta temporária e o id da sessão; toda outra diferença falha, a não ser a que a coluna "Diferença
  admitida" nomeia com a sua decisão.
- Os cenários existentes são as funções das suítes: elas montam o próprio workspace descartável (por exemplo
  `BASE="$(mktemp -d)"` e `SCRIPT=` em `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:42-43`; `cp` do
  `caw-work.sh` para a raiz falsa em `tests/test-caw-work.sh:107`). O runner as roda com `TMPDIR` dentro da pasta do
  laboratório (o único repositório temporário, BR-6) e com o script sob teste apontado uma vez para o antigo e uma vez
  para o novo. Os arquivos das suítes vêm da branch, nunca da raiz do laboratório, onde `open` troca cada
  `tests/test-*.sh` por um stub (`tests/flow-lab.sh:947-958`).
- Os cenários das publicações (step5) rodam na raiz do laboratório, que já tem o remoto com as três branches e a tag
  `v0.1.0`, com as ordens de `order`; o lado P deles precisa de um layout de workspace (`projects/<repo>` com remoto),
  montado pelo runner dentro do laboratório como as suítes de `test-git-flow.sh` montam.
- A corrida dos commits de transição (S-279 a S-282): o lado antigo a injeta por `CAW_TEST_HOOK_*`
  (`tests/caw-work.sh:1095-1102`); o lado novo, pelo campo `test_points` do perfil do cenário (G-45), com os mesmos
  comandos nos mesmos momentos.
- Lado: `P` roda só com o perfil do produto, `M` só com o da manutenção, `P+M` com os dois (uma vez cada).
- Rodadas parciais valem (BR-6): o runner aceita `--only S-nnn,...` e grava cada resultado; uma linha sem cenário, ou
  um cenário sem resultado verde ou com diferença não nomeada, falha a matriz.

| Cenário | Fonte | Linhas | Lado | Compara | Diferença admitida |
| --- | --- | --- | --- | --- | --- |
| S-001 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_usage` | I-002 a I-005, I-008, I-077, I-400, I-587, I-600, I-751, I-827, I-831 | P | saída, exit, estado git | as das decisões das linhas: um-comando, BR-3, D-10, O-4, Gap 1, Gap 7, O-5 |
| S-002 | `tests/test-caw-work.sh:test_usage` | I-002 a I-005, I-008, I-077, I-210, I-259, I-1470 | M | saída, exit, estado git | as das decisões das linhas: um-comando, BR-3, D-10, O-4, Gap 1, BR-9 |
| S-003 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_up_publishes_the_copy_in_its_own_group` | I-009, I-316, I-327, I-329 a I-331, I-339, I-341, I-344, I-420, I-422, I-437, I-438 | P | saída, exit, estado git | as das decisões das linhas: Gap 7, um-comando, BR-3, D-2, BR-4, D-9 |
| S-004 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_down_stops_the_group_and_keeps_volumes` | I-010, I-346, I-348, I-351, I-352 | P | saída, exit, estado git | as das decisões das linhas: O-4 |
| S-005 | `tests/test-caw-work.sh:test_down_stops_on_a_conflict` | I-010, I-231, I-346, I-597, I-765, I-766, I-769, I-770, I-943, I-949, I-958, I-961, I-972, I-1461 | M | saída, exit, estado git, config | as das decisões das linhas: O-4, O-5, BR-3, BR-1, O-1 |
| S-006 | `workspace/scripts/tests/custom-repos/test-custom-repos.sh:test_main_copy_is_a_read_only_copy_of_main` | I-011, I-586 | P | saída, exit, estado git | nenhuma |
| S-007 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_open_fix_main_records_its_migration` | I-013, I-015, I-023, I-136, I-173, I-174, I-595, I-913, I-915, I-975, I-979, I-981, I-982, I-986 a I-988, I-991, I-993 a I-995, I-997, I-998, I-1072, I-1291, I-1312 a I-1315 | P | saída, exit, estado git, config | as das decisões das linhas: um-comando, O-5, BR-3, D-8, Gap 8, Gap 7, O-4, BR-1, D-10, Gap 1 |
| S-008 | `workspace/scripts/tests/git-flow/groups/promote.sh:test_promote_qa_two_projects_and_an_unchanged_sdk` | I-013, I-044 | P | saída, exit, estado git | as das decisões das linhas: um-comando, O-5 |
| S-009 | `tests/test-caw-work.sh:test_promote_qa` | I-013, I-249, I-289, I-594, I-599, I-609, I-610, I-615, I-619, I-621, I-625, I-626, I-633 a I-636, I-638, I-642, I-644, I-652, I-656, I-665, I-666, I-668, I-1045, I-1142, I-1147, I-1151 a I-1153, I-1155, I-1156, I-1175, I-1177, I-1180, I-1190, I-1191, I-1194, I-1198, I-1227 a I-1229, I-1238, I-1239, I-1247, I-1248, I-1252, I-1253, I-1256, I-1258, I-1259, I-1261, I-1264, I-1268, I-1270, I-1271 | M | saída, exit, estado git, config | as das decisões das linhas: um-comando, O-5, O-1, BR-3, BR-1, Gap 8, D-10 |
| S-010 | `workspace/scripts/tests/git-flow/groups/adoption.sh:test_adoption_creates_qa_at_main_once` | I-014 | P | saída, exit, estado git | as das decisões das linhas: um-comando |
| S-011 | `tests/test-caw-work.sh:test_migration_open_and_command` | I-015, I-136, I-173, I-174, I-598, I-913, I-915, I-975, I-977, I-979, I-981 a I-984, I-986, I-990 a I-995, I-997, I-998, I-1308, I-1311 a I-1315 | M | saída, exit, estado git, config | as das decisões das linhas: um-comando, BR-3, Gap 8, Gap 7, O-4, O-5, BR-1, D-10, Gap 1 |
| S-012 | `tests/test-caw-work.sh:test_start_moves_the_request_and_pushes` | I-016, I-178, I-200, I-208, I-1333, I-1336, I-1341, I-1350, I-1352, I-1357, I-1366, I-1369 | M | saída, exit, estado git | as das decisões das linhas: D-10, D-11, BR-3 |
| S-013 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_prepush_refuses_bases_env_files_and_secrets` | I-017, I-156, I-245, I-273 a I-275, I-1056, I-1065, I-1066, I-1068 a I-1070 | P | saída, exit, estado git | as das decisões das linhas: BR-1, BR-9, D-4, D-1, D-3, D-8 |
| S-014 | `tests/test-caw-work.sh:test_push_command` | I-017, I-062, I-063, I-260, I-261, I-264, I-271, I-273, I-275 | M | saída, exit, estado git, config | as das decisões das linhas: BR-1, BR-9, Gap 1, D-10, D-1 |
| S-015 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_every_commit_is_pushed` | I-018, I-153, I-155, I-265, I-270, I-272, I-273, I-1037, I-1038, I-1041, I-1042 | P | saída, exit, estado git, config | as das decisões das linhas: D-4, D-6, D-3 |
| S-016 | `tests/test-caw-work.sh:test_every_commit_is_pushed` | I-018, I-153, I-270, I-272, I-273, I-1041 | M | saída, exit, estado git, config | as das decisões das linhas: D-4, D-6, D-3 |
| S-017 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_prepush_reads_every_ref_before_the_scanner` | I-019, I-1053, I-1059 | P | saída, exit, estado git | as das decisões das linhas: D-4, D-1 |
| S-018 | `tests/test-caw-work.sh:test_protected_refs_are_refused` | I-019, I-156, I-1056 a I-1059, I-1062, I-1066, I-1087 | M | saída, exit, estado git, config | as das decisões das linhas: D-4, BR-9, D-3, D-1 |
| S-019 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_open_repairs_the_hooks_of_an_old_clone` | I-020, I-107, I-151, I-152, I-157, I-1122, I-1124 | P | saída, exit, estado git, config | as das decisões das linhas: D-4, D-1, BR-4, O-5 |
| S-020 | `tests/test-caw-work.sh:test_open_takes_the_base_from_the_flow` | I-020, I-092, I-096, I-134, I-136, I-146, I-157, I-174, I-907, I-1049, I-1050, I-1087 | M | saída, exit, estado git, config | as das decisões das linhas: D-4, D-3, D-10, Gap 8, Gap 7, BR-3, D-11 |
| S-021 | `workspace/scripts/tests/aiwp-gate/test-aiwp-gate.sh:test_gate_shows_the_project_state_without_blocking` | I-021, I-115, I-117, I-1092 a I-1095 | P | saída, exit, estado git | as das decisões das linhas: Gap 7 |
| S-022 | `workspace/scripts/tests/custom-repos/test-custom-repos.sh:test_gate_takes_a_tool_of_its_own_in` | I-022, I-588, I-1096 | P | saída, exit, estado git | as das decisões das linhas: Gap 7 |
| S-023 | `workspace/scripts/tests/aiwp-gate/test-aiwp-gate.sh:test_normalization_gate_blocks_a_new_secret` | I-024 | P | saída, exit, estado git | as das decisões das linhas: BR-1, D-4 |
| S-024 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_stop_check_blocks_once_while_a_commit_is_off_the_remote` | I-025, I-1097, I-1098, I-1100, I-1102 | P | saída, exit, estado git | as das decisões das linhas: D-4 |
| S-025 | `workspace/scripts/tests/playground/test-playground.sh:test_the_gate_merge_destroys_the_playground_of_its_clone_only` | I-026, I-413, I-415, I-439, I-441, I-442, I-444, I-1104, I-1105 | P | saída, exit, estado git | as das decisões das linhas: Gap 7 |
| S-026 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_main_publishes_a_unit_and_takes_it_down` | I-027, I-090, I-097 | P | saída, exit, estado git | as das decisões das linhas: D-4 |
| S-027 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_index_status_passes_the_names_and_the_works` | I-029, I-030, I-072, I-073, I-257, I-258, I-502 a I-506 | P | saída, exit, estado git | as das decisões das linhas: BR-3, BR-1 |
| S-028 | `tests/test-caw-work.sh:test_index_status_passes_the_names_and_the_works` | I-029, I-030, I-072, I-073, I-257, I-258, I-502 a I-506 | M | saída, exit, estado git | as das decisões das linhas: BR-3, BR-1 |
| S-029 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_a_step_record_is_committed_at_once` | I-031, I-507, I-508, I-510, I-511, I-549 a I-551, I-1138, I-1139, I-1141, I-1440 | P | saída, exit, estado git | as das decisões das linhas: Gap 3, BR-3, BR-1, D-10, Gap 8, BR-4 |
| S-030 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_a_steps_change_is_committed_at_once` | I-032, I-512, I-514, I-515, I-518, I-1140 | P | saída, exit, estado git | as das decisões das linhas: Gap 3, BR-3, D-8, BR-4, Gap 8 |
| S-031 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_a_repair_is_committed_at_once` | I-033, I-035, I-516, I-518, I-519, I-1140, I-1358, I-1360 a I-1365, I-1440 | P | saída, exit, estado git | as das decisões das linhas: BR-3, BR-1, Gap 8, BR-4, D-10 |
| S-032 | `tests/test-caw-work.sh:test_repair_is_a_transition_commit` | I-033, I-035, I-516, I-519, I-1358, I-1360 a I-1365 | M | saída, exit, estado git | as das decisões das linhas: BR-3, BR-1, D-10 |
| S-033 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_open_resets_the_steps_a_new_branch_lacks` | I-034, I-205, I-1140, I-1354 | P | saída, exit, estado git | as das decisões das linhas: Gap 3, Gap 8, BR-4, BR-3 |
| S-034 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_index_is_the_script_on_custom` | I-036, I-500, I-501 | P | saída, exit, estado git | as das decisões das linhas: BR-3 |
| S-035 | `tests/test-caw-work.sh:test_index_is_the_product_script_on_maintainers` | I-036, I-500 | M | saída, exit, estado git | as das decisões das linhas: BR-3 |
| S-036 | `workspace/scripts/tests/git-flow/groups/custom.sh:test_custom_promote_refusals_and_the_listing` | I-044 | P | saída, exit, estado git | as das decisões das linhas: um-comando, O-5 |
| S-037 | `tests/test-caw-work.sh:test_open_pushes_a_branch_with_hooks` | I-047, I-055, I-069, I-083, I-103, I-128, I-130, I-141 a I-143, I-145, I-150, I-152, I-158, I-170, I-172 | M | saída, exit, estado git, config | as das decisões das linhas: D-4, Gap 2, Gap 8, D-10, D-1, BR-4, D-3, D-6 |
| S-038 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_open_refuses_bad_arguments` | I-049, I-082, I-092, I-110, I-111 | P | saída, exit, estado git | as das decisões das linhas: D-10, D-3, Gap 2 |
| S-039 | `tests/test-caw-work.sh:test_open_refuses_bad_names` | I-052, I-078, I-092, I-094, I-101, I-102, I-106, I-127, I-138, I-907 | M | saída, exit, estado git | as das decisões das linhas: D-11, D-10, D-3, D-1 |
| S-040 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_open_names_a_nested_repo_after_its_path` | I-055, I-104, I-105, I-112, I-114, I-144 | P | saída, exit, estado git, config | as das decisões das linhas: Gap 2, BR-4, Gap 8 |
| S-041 | `tests/test-caw-work.sh:test_flow_locks_step_aside_outside_a_session` | I-060, I-1060, I-1085 | M | saída, exit, estado git | as das decisões das linhas: D-9 |
| S-042 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_run_and_status` | I-062, I-214, I-217, I-218, I-233, I-234, I-243, I-244, I-246 | P | saída, exit, estado git, config | as das decisões das linhas: Gap 1, D-10, BR-3, BR-4, D-3 |
| S-043 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_stop_check_asks_only_the_owner_of_the_clone` | I-068, I-147, I-243, I-247, I-1089, I-1090, I-1100, I-1101 | P | saída, exit, estado git, config | as das decisões das linhas: D-3, Gap 8, BR-4, D-10, D-4 |
| S-044 | `tests/test-caw-work.sh:test_open_records_the_session_as_owner` | I-068, I-147, I-1089 | M | saída, exit, estado git, config | as das decisões das linhas: D-3, Gap 8 |
| S-045 | `tests/test-caw-work.sh:test_session_clones_lists_the_opened_clone` | I-068, I-1089, I-1090 | M | saída, exit, estado git, config | as das decisões das linhas: D-3, Gap 8, D-10 |
| S-046 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_open_creates_a_pushed_clone` | I-069, I-079, I-083, I-103, I-107, I-128, I-141, I-146, I-150, I-159, I-161, I-170, I-172, I-1115 | P | saída, exit, estado git, config | as das decisões das linhas: Gap 8, D-10, D-1, BR-4, D-3, D-6, BR-1 |
| S-047 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_status_names_the_request_and_flags_stale_doing_files` | I-070, I-074, I-240, I-252, I-254, I-255, I-314 | P | saída, exit, estado git | as das decisões das linhas: BR-3, D-10, BR-4 |
| S-048 | `tests/test-caw-work.sh:test_status_names_the_request_and_the_stale_ones` | I-070, I-074, I-209, I-240, I-254, I-255 | M | saída, exit, estado git | as das decisões das linhas: BR-3, D-10, BR-4 |
| S-049 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_open_request_refuses_before_anything_is_created` | I-071, I-085, I-182, I-185 a I-188, I-194, I-196 a I-198, I-209, I-1335, I-1337, I-1339, I-1342, I-1344, I-1345, I-1353 | P | saída, exit, estado git | as das decisões das linhas: D-10, BR-4, BR-3 |
| S-050 | `tests/test-caw-work.sh:test_open_request_refusals` | I-071, I-127, I-178 a I-183, I-196 a I-198, I-207, I-1353 | M | saída, exit, estado git | as das decisões das linhas: D-1, D-10, BR-3 |
| S-051 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_open_fix_main_refuses_a_repo_without_main_or_developer` | I-078, I-080, I-084, I-111, I-122, I-123, I-909 | P | saída, exit, estado git | as das decisões das linhas: D-10, Gap 1, Gap 2, D-9, BR-1 |
| S-052 | `workspace/scripts/tests/git-flow/test-git-flow.sh:test_locks_open_refuses_way_down_and_unknown_names` | I-084, I-091, I-092, I-907 | P | saída, exit, estado git | as das decisões das linhas: D-10, D-3, D-11 |
| S-053 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_resume_opens_the_remote_branch_when_the_folder_is_gone` | I-088, I-127, I-138 a I-140, I-149, I-171, I-206 | P | saída, exit, estado git, config | as das decisões das linhas: D-1, Gap 7, D-10 |
| S-054 | `tests/test-caw-work.sh:test_open_resume` | I-088, I-138 a I-140, I-142, I-149, I-171 | M | saída, exit, estado git, config | as das decisões das linhas: D-1 |
| S-055 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_open_request_start_anyway` | I-089, I-188, I-201, I-1345, I-1347, I-1351 | P | saída, exit, estado git | as das decisões das linhas: D-10, BR-3 |
| S-056 | `tests/test-caw-work.sh:test_start_anyway_by_the_owners_decision` | I-089, I-201, I-520, I-561, I-577, I-1345, I-1347, I-1351 | M | saída, exit, estado git | as das decisões das linhas: D-10, Gap 5, Gap 4, D-1, BR-3 |
| S-057 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_open_custom_for_a_poc` | I-094, I-108, I-124, I-133, I-159 | P | saída, exit, estado git | as das decisões das linhas: D-11, D-9, BR-4, D-3 |
| S-058 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_open_fix_main_starts_from_the_remote_main` | I-096, I-106, I-135, I-143, I-910, I-912, I-914 | P | saída, exit, estado git | as das decisões das linhas: D-3, D-10, D-1, BR-1 |
| S-059 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_orders_never_mix` | I-099 | P | saída, exit, estado git | nenhuma |
| S-060 | `tests/test-caw-work.sh:test_open_repairs_the_hooks_of_an_old_clone` | I-107, I-151, I-1049, I-1122, I-1124 | M | saída, exit, estado git, config | as das decisões das linhas: D-1, BR-4, O-5 |
| S-061 | `tests/test-caw-work.sh:test_open_merges_the_language_into_the_clone_file` | I-107, I-165, I-166 | M | saída, exit, estado git | as das decisões das linhas: D-1, BR-4, D-10 |
| S-062 | `tests/test-caw-work.sh:test_open_and_run_keep_the_execution_record` | I-107, I-169, I-210, I-213, I-216, I-235, I-236, I-1448 | M | saída, exit, estado git, config | as das decisões das linhas: D-1, BR-4, BR-1, Gap 1, D-3 |
| S-063 | `workspace/scripts/tests/custom-repos/test-custom-repos.sh:test_open_a_poc_of_its_own` | I-109, I-114, I-120, I-161, I-1096 | P | saída, exit, estado git | as das decisões das linhas: Gap 2, Gap 7 |
| S-064 | `workspace/scripts/tests/git-flow/test-git-flow.sh:test_locks_open_names_a_missing_permanent_and_the_pre_adoption_base` | I-122, I-133 | P | saída, exit, estado git | as das decisões das linhas: Gap 1, D-3 |
| S-065 | `tests/test-caw-work.sh:test_open_needs_an_origin` | I-124 | M | saída, exit, estado git | as das decisões das linhas: D-9, BR-4 |
| S-066 | `workspace/scripts/tests/git-flow/test-git-flow.sh:test_locks_open_starts_each_type_from_the_flow` | I-130, I-134, I-135 | P | saída, exit, estado git | as das decisões das linhas: D-1, D-3 |
| S-067 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_prepush_scans_what_the_remote_lacks_not_the_local_tracking_refs` | I-131, I-271, I-1064 | P | saída, exit, estado git | as das decisões das linhas: BR-3 |
| S-068 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_a_merge_is_pushed` | I-154, I-1041 | P | saída, exit, estado git | nenhuma |
| S-069 | `tests/test-caw-work.sh:test_a_merge_is_pushed` | I-154, I-1041 | M | saída, exit, estado git | nenhuma |
| S-070 | `tests/test-caw-work.sh:test_rebase_pushes_at_the_end` | I-155, I-1038, I-1075 | M | saída, exit, estado git | as das decisões das linhas: D-4, BR-9 |
| S-071 | `tests/test-caw-work.sh:test_run_merges_an_index_only_with_its_driver` | I-159, I-232, I-237, I-1128, I-1130, I-1131 | M | saída, exit, estado git | nenhuma |
| S-072 | `tests/test-caw-work.sh:test_migration_an_adapted_step_merges_with_the_next_fix` | I-160, I-961, I-996, I-1309, I-1430, I-1462, I-1468 | M | saída, exit, estado git | as das decisões das linhas: Gap 7, D-10 |
| S-073 | `tests/test-caw-work.sh:test_open_without_a_root_language_writes_nothing` | I-162 | M | saída, exit, estado git | as das decisões das linhas: D-10 |
| S-074 | `tests/test-caw-work.sh:test_open_copies_the_language_only_where_git_ignores_it` | I-163 | M | saída, exit, estado git | as das decisões das linhas: D-10 |
| S-075 | `tests/test-caw-work.sh:test_open_copies_the_preferred_language` | I-167 | M | saída, exit, estado git | as das decisões das linhas: D-10 |
| S-076 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_open_request_moves_it_to_doing_once` | I-178, I-180, I-181, I-200, I-203, I-207, I-208, I-1333, I-1341, I-1350, I-1352, I-1357, I-1366, I-1375, I-1380, I-1384, I-1440 | P | saída, exit, estado git | as das decisões das linhas: D-10, BR-3, BR-1, BR-4 |
| S-077 | `tests/test-caw-work.sh:test_start_checks_the_eligibility` | I-188, I-1342, I-1345, I-1346 | M | saída, exit, estado git | as das decisões das linhas: D-10, BR-3 |
| S-078 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_open_request_refuses_when_the_scan_cannot_run` | I-189, I-191, I-1073, I-1348 | P | saída, exit, estado git | as das decisões das linhas: BR-4, D-8, BR-3 |
| S-079 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_open_request_with_a_secret_is_refused_with_nothing_changed` | I-190, I-1073, I-1348 | P | saída, exit, estado git | as das decisões das linhas: BR-4, D-8, BR-3 |
| S-080 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_open_request_commits_a_changed_request_then_moves_it` | I-192, I-199, I-1348 | P | saída, exit, estado git | as das decisões das linhas: BR-4, D-8, BR-3 |
| S-081 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_open_request_commits_an_untracked_request_then_moves_it` | I-199, I-1348, I-1349 | P | saída, exit, estado git | as das decisões das linhas: BR-4, D-8, BR-3 |
| S-082 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_open_request_refuses_a_commit_that_is_not_the_move_alone` | I-202, I-1376, I-1377, I-1379 | P | saída, exit, estado git | as das decisões das linhas: D-10, BR-1 |
| S-083 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_a_request_commit_left_unpushed_is_pushed_by_the_rerun` | I-204, I-494, I-499, I-1141, I-1356, I-1381, I-1382 | P | saída, exit, estado git | as das decisões das linhas: BR-4, D-10, Gap 8 |
| S-084 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_run_goes_through_the_execution_record` | I-210, I-213, I-216, I-235, I-236, I-1403, I-1448 | P | saída, exit, estado git, config | as das decisões das linhas: Gap 1, D-3, BR-1 |
| S-085 | `tests/test-caw-work.sh:test_run_refuses_paths_outside_the_clone_and_its_git_dir` | I-214, I-217, I-218, I-226, I-227 | M | saída, exit, estado git, config | as das decisões das linhas: Gap 1, D-10, D-7 |
| S-086 | `tests/test-caw-work.sh:test_run_refuses_what_is_not_on_its_list` | I-219, I-221, I-223 a I-225, I-229 | M | saída, exit, estado git | as das decisões das linhas: D-7 |
| S-087 | `tests/test-caw-work.sh:test_run_allows_its_list` | I-219, I-220, I-223, I-230, I-233, I-234, I-1074 | M | saída, exit, estado git | as das decisões das linhas: D-7, BR-9, BR-3 |
| S-088 | `tests/test-caw-work.sh:test_run_refuses_abbreviated_and_grouped_options` | I-220, I-222, I-224 | M | saída, exit, estado git, config | as das decisões das linhas: D-7 |
| S-089 | `tests/test-caw-work.sh:test_accept_terms_keeps_the_hard_refusals` | I-228, I-260, I-265, I-1063, I-1075, I-1083 | M | saída, exit, estado git, config | as das decisões das linhas: BR-9, D-1, D-6, D-8 |
| S-090 | `tests/test-caw-work.sh:test_promote_main_and_the_cycle_close` | I-231, I-610, I-654, I-670 a I-672, I-689, I-697 a I-699, I-724, I-725, I-740, I-746, I-748, I-749, I-755, I-756, I-759, I-762, I-764, I-767, I-769 a I-771, I-776, I-778, I-779, I-920, I-972, I-1179, I-1252, I-1254, I-1255 | M | saída, exit, estado git, config | as das decisões das linhas: O-5, um-comando, BR-3, Gap 8, D-10, BR-1, O-1, O-4 |
| S-091 | `tests/test-caw-work.sh:test_bugfix_qa` | I-231, I-595, I-827, I-833, I-854, I-855, I-862, I-872, I-873, I-878, I-879, I-889, I-894, I-897, I-900, I-901, I-904, I-905, I-921, I-968, I-970, I-971, I-1454 a I-1458, I-1468, I-1482 | M | saída, exit, estado git, config | as das decisões das linhas: O-5, um-comando, O-4, Gap 1, O-1, BR-3, BR-1, O-6, D-10, D-9 |
| S-092 | `tests/test-caw-work.sh:test_status` | I-238, I-243 a I-246, I-252 | M | saída, exit, estado git, config | as das decisões das linhas: D-10, BR-4, D-3 |
| S-093 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_status_lists_the_groups_of_each_clone` | I-250, I-256, I-421, I-424 a I-428, I-430, I-431 | P | saída, exit, estado git, config | as das decisões das linhas: Gap 7, BR-4, BR-3, O-5 |
| S-094 | `tests/test-caw-work.sh:test_status_and_close_with_copy_groups` | I-250, I-256, I-305, I-419, I-421, I-424 a I-428, I-430 a I-432, I-435 a I-438 | M | saída, exit, estado git, config | as das decisões das linhas: Gap 7, BR-4, scripts, D-2, BR-3, O-5, D-9 |
| S-095 | `workspace/scripts/tests/playground/test-playground.sh:test_a_copy_runs_without_docker_and_close_destroys_it` | I-251, I-307, I-412, I-415 a I-418 | P | saída, exit, estado git | as das decisões das linhas: Gap 7 |
| S-096 | `workspace/scripts/tests/playground/test-playground.sh:test_the_final_stack_stop_status_and_destroy` | I-253, I-404, I-405, I-407, I-408, I-412, I-414, I-417 | P | saída, exit, estado git | as das decisões das linhas: Gap 7 |
| S-097 | `tests/test-caw-work.sh:test_a_missing_pre_push_still_blocks_a_term` | I-263, I-267 | M | saída, exit, estado git | as das decisões das linhas: D-3, D-11, BR-9 |
| S-098 | `tests/test-caw-work.sh:test_rewriting_pushed_commits_is_refused` | I-265, I-266, I-1061 | M | saída, exit, estado git, config | as das decisões das linhas: D-6 |
| S-099 | `tests/test-caw-work.sh:test_a_term_in_a_file_is_not_pushed` | I-268, I-1065, I-1078, I-1081 | M | saída, exit, estado git | as das decisões das linhas: BR-9, D-8 |
| S-100 | `tests/test-caw-work.sh:test_accept_terms_keeps_a_term_and_pushes` | I-269, I-1077, I-1082, I-1083 | M | saída, exit, estado git | as das decisões das linhas: BR-9 |
| S-101 | `tests/test-caw-work.sh:test_a_term_in_a_message_is_not_pushed` | I-274, I-1037, I-1078 | M | saída, exit, estado git | as das decisões das linhas: D-1, D-4, BR-9 |
| S-102 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_close_discard_puts_the_request_back_in_to_do` | I-276, I-279, I-291, I-292, I-295, I-296, I-311, I-1141, I-1384 a I-1386, I-1389 | P | saída, exit, estado git | as das decisões das linhas: um-comando, D-1, D-10, Gap 8, BR-1 |
| S-103 | `tests/test-caw-work.sh:test_close_refuses_what_would_be_lost` | I-276, I-278, I-280, I-282, I-283, I-285 a I-288, I-290, I-315 | M | saída, exit, estado git, config | as das decisões das linhas: um-comando, D-2, BR-4, Gap 1, D-1, D-10 |
| S-104 | `tests/test-caw-work.sh:test_close_start_over` | I-279, I-297, I-303, I-309, I-312, I-313 | M | saída, exit, estado git | as das decisões das linhas: Gap 6, D-1, BR-3 |
| S-105 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_close_keeps_what_would_be_lost` | I-281 a I-283, I-285, I-288, I-290, I-309, I-311, I-315 | P | saída, exit, estado git, config | as das decisões das linhas: D-10, BR-4, Gap 1, D-1 |
| S-106 | `tests/test-caw-work.sh:test_close_discard` | I-281, I-309, I-311 | M | saída, exit, estado git | as das decisões das linhas: D-10, D-1 |
| S-107 | `tests/test-caw-work.sh:test_close_after_the_merge_deletes_the_remote_branch` | I-282, I-310 | M | saída, exit, estado git | as das decisões das linhas: BR-4, Gap 6 |
| S-108 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_close_and_stop_look_at_branches_stashes_and_extra_files` | I-283, I-286, I-287, I-1099 | P | saída, exit, estado git, config | as das decisões das linhas: BR-4, Gap 1, D-4 |
| S-109 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_a_commit_on_a_detached_head_is_not_lost` | I-287, I-1099 | P | saída, exit, estado git, config | as das decisões das linhas: D-4 |
| S-110 | `tests/test-caw-work.sh:test_close_discard_puts_the_request_back` | I-291, I-295, I-296, I-311, I-1385, I-1386, I-1389 | M | saída, exit, estado git | as das decisões das linhas: D-1, D-10, BR-1 |
| S-111 | `tests/test-caw-work.sh:test_close_discard_refused_keeps_the_work` | I-293, I-294, I-1368, I-1385, I-1388 | M | saída, exit, estado git | as das decisões das linhas: D-10, BR-3, BR-1 |
| S-112 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_close_discard_refuses_a_commit_that_is_not_the_move_alone` | I-295, I-1377, I-1386 | P | saída, exit, estado git | as das decisões das linhas: D-10, BR-1 |
| S-113 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_start_over_deletes_the_work_and_its_remote_branch` | I-297, I-298, I-303, I-304, I-312, I-313, I-1390 | P | saída, exit, estado git | as das decisões das linhas: Gap 6, D-1, BR-3 |
| S-114 | `tests/test-caw-work.sh:test_close_start_over_keeps_a_branch_pushed_from_elsewhere` | I-298, I-304 | M | saída, exit, estado git | as das decisões das linhas: Gap 6 |
| S-115 | `tests/test-caw-work.sh:test_close_start_over_refuses_without_caw_pushed` | I-302 | M | saída, exit, estado git, config | as das decisões das linhas: Gap 6 |
| S-116 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_close_destroys_only_the_copy_groups_by_label` | I-305, I-419, I-432, I-435, I-436 | P | saída, exit, estado git | as das decisões das linhas: Gap 7, scripts, D-2 |
| S-117 | `tests/test-caw-work.sh:test_close_after_a_test_installation_in_the_clone` | I-308, I-310 | M | saída, exit, estado git | as das decisões das linhas: D-1, Gap 6 |
| S-118 | `tests/test-caw-work.sh:test_close_discard_with_a_read_only_tree` | I-308 | M | saída, exit, estado git | as das decisões das linhas: D-1 |
| S-119 | `tests/test-caw-work.sh:test_close_failed_delete_keeps_the_remote_branch` | I-308 | M | saída, exit, estado git | as das decisões das linhas: D-1 |
| S-120 | `tests/test-caw-work.sh:test_close_after_the_merge_with_a_request` | I-314 | M | saída, exit, estado git | as das decisões das linhas: BR-4 |
| S-121 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_real_docker_copy_beside_the_final_stack` | I-316, I-430 | P | saída, exit, estado git | as das decisões das linhas: Gap 7, um-comando |
| S-122 | `tests/test-caw-work.sh:test_publish_routes_by_what_changed` | I-316, I-317, I-320, I-321, I-327, I-329 a I-331, I-333, I-334, I-336 a I-339, I-344, I-420, I-422, I-1391 a I-1400 | M | saída, exit, estado git | as das decisões das linhas: Gap 7, um-comando, Gap 1, Gap 2, D-2, BR-3, BR-1 |
| S-123 | `tests/test-caw-work.sh:test_real_docker_publish_of_a_tool` | I-316, I-335, I-339, I-430, I-435, I-1398 | M | saída, exit, estado git | as das decisões das linhas: Gap 7, um-comando, BR-3, D-2, BR-1 |
| S-124 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_up_refuses_what_it_cannot_isolate_and_the_final_stack` | I-319, I-320, I-322, I-323, I-339, I-340, I-445 | P | saída, exit, estado git | as das decisões das linhas: Gap 1 |
| S-125 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_publications_are_blocked_by_a_network_conflict` | I-326, I-361, I-394, I-446 a I-448, I-462 | P | saída, exit, estado git | nenhuma |
| S-126 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_a_second_clone_or_another_folder_gets_its_own_group` | I-327, I-328, I-342, I-423 | P | saída, exit, estado git | as das decisões das linhas: BR-3 |
| S-127 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_up_starts_a_service_off_the_safe_list_with_a_warning` | I-339 | P | saída, exit, estado git | nenhuma |
| S-128 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_a_publication_whose_network_collides_goes_down_at_once` | I-343, I-383, I-384, I-386, I-449, I-450, I-461 | P | saída, exit, estado git | nenhuma |
| S-129 | `workspace/scripts/tests/setup-claude/test-setup-claude.sh:test_core_allow_rules_added_once_to_an_empty_source` | I-345, I-353 | P | saída, exit, estado git | as das decisões das linhas: um-comando |
| S-130 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_deploy_developer_tags_the_last_publication_first` | I-354, I-362, I-367, I-378, I-381, I-382, I-384, I-388, I-455 a I-459 | P | saída, exit, estado git | as das decisões das linhas: Gap 7 |
| S-131 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_deploy_refuses_a_moved_checkout_a_copy_and_a_clone` | I-355, I-358, I-364 a I-366, I-445, I-452 | P | saída, exit, estado git | nenhuma |
| S-132 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_deploy_main_builds_a_checkout_of_main_under_the_final_name` | I-356, I-368, I-371, I-372, I-375, I-376, I-379, I-385, I-388 | P | saída, exit, estado git | nenhuma |
| S-133 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_deploy_main_binds_the_data_of_projects_and_never_deletes_a_bound_checkout` | I-369, I-377, I-460 | P | saída, exit, estado git | nenhuma |
| S-134 | `workspace/scripts/tests/guard-bash/test-guard-bash.sh:test_aiwp_warnings` | I-1406, I-1412, I-1414 | P | saída, exit, estado git | as das decisões das linhas: um-comando |
| S-135 | `workspace/scripts/tests/guard-bash/test-guard-bash.sh:test_protected_folders` | I-1406 | P | saída, exit, estado git | nenhuma |
| S-136 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_rollback_points_the_final_stack_back_and_never_builds` | I-389, I-391, I-395 a I-397, I-399, I-452 | P | saída, exit, estado git | as das decisões das linhas: Gap 7 |
| S-137 | `workspace/scripts/tests/playground/test-playground.sh:test_usage_and_refusals` | I-400, I-402, I-403, I-406, I-409 a I-411, I-413, I-414, I-453, I-454 | P | saída, exit, estado git | as das decisões das linhas: Gap 7 |
| S-138 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_a_name_that_is_not_a_copy_group_is_never_destroyed` | I-435 | P | saída, exit, estado git | as das decisões das linhas: Gap 7 |
| S-139 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_merged_from_to_do_and_refusals` | I-463, I-471, I-473, I-483, I-495 | P | saída, exit, estado git | as das decisões das linhas: Gap 1, O-3, BR-3, D-10, D-1 |
| S-140 | `tests/test-caw-work.sh:test_merged_at_the_root` | I-463, I-467, I-472, I-473, I-480, I-497, I-498 | M | saída, exit, estado git | as das decisões das linhas: Gap 1, O-3, D-10, D-1, BR-1, BR-3 |
| S-141 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_merged_refuses_a_request_with_steps_left` | I-474, I-1133 | P | saída, exit, estado git | as das decisões das linhas: Gap 3, BR-3 |
| S-142 | `tests/test-caw-work.sh:test_steps_of_a_request_in_the_maintenance` | I-474, I-529, I-532, I-533, I-537, I-538, I-541, I-547 a I-551, I-556, I-1132, I-1133, I-1138, I-1139 | M | saída, exit, estado git, config | as das decisões das linhas: Gap 3, BR-3, Gap 1, Gap 2, BR-1, D-10 |
| S-143 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_merged_moves_the_request_to_dev_with_the_judged_sha` | I-475 a I-478, I-481, I-484, I-486, I-488, I-491, I-493, I-494, I-497, I-498, I-1440 | P | saída, exit, estado git | as das decisões das linhas: BR-4, Gap 2, BR-3, D-9, D-8, BR-1, D-10, Gap 8 |
| S-144 | `tests/test-caw-work.sh:test_merged_moves_the_request_to_dev_in_the_branch` | I-476, I-478, I-484, I-487, I-488, I-491, I-493, I-497, I-498 | M | saída, exit, estado git | as das decisões das linhas: BR-4, Gap 2, BR-3, D-9, BR-1, D-10 |
| S-145 | `workspace/scripts/tests/aiwp-gate/test-aiwp-gate.sh:test_gate_of_custom_passes_while_another_request_records_a_step` | I-507 | P | saída, exit, estado git | as das decisões das linhas: Gap 3, BR-3 |
| S-146 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_the_step_commands_refuse_what_is_not_a_step` | I-522, I-526, I-531, I-534, I-543 a I-546, I-552 | P | saída, exit, estado git, config | as das decisões das linhas: Gap 3, Gap 1, BR-3, Gap 8 |
| S-147 | `tests/test-caw-work.sh:test_step_usage_and_one_step` | I-522, I-524, I-525, I-531, I-543, I-544 | M | saída, exit, estado git | as das decisões das linhas: Gap 3, Gap 1, D-1, BR-3 |
| S-148 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_a_step_starts_from_the_current_developer_and_ends_on_its_reviewed_commit` | I-529, I-533, I-537, I-538, I-541, I-547, I-548, I-556, I-1132 | P | saída, exit, estado git, config | as das decisões das linhas: Gap 3, BR-3, Gap 1, Gap 2 |
| S-149 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_a_step_start_stops_at_a_conflict_and_its_resolution_is_reviewed` | I-534, I-539, I-556 | P | saída, exit, estado git, config | as das decisões das linhas: Gap 3, Gap 8, Gap 1, BR-3 |
| S-150 | `tests/test-caw-work.sh:test_step_start_with_a_conflict` | I-534, I-539, I-556 | M | saída, exit, estado git, config | as das decisões das linhas: Gap 3, Gap 8, Gap 1, BR-3 |
| S-151 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_drop_moves_then_records_in_a_second_commit` | I-558, I-560, I-562, I-571 a I-575, I-1383 | P | saída, exit, estado git | as das decisões das linhas: Gap 5, D-10, D-1, BR-4, Gap 4, BR-1 |
| S-152 | `tests/test-caw-work.sh:test_drop_is_a_transition_commit` | I-558, I-560, I-562, I-564, I-566, I-571, I-572, I-575, I-576, I-1409 | M | saída, exit, estado git | as das decisões das linhas: Gap 5, D-10, D-1, BR-1 |
| S-153 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_drop_refuses_and_changes_nothing` | I-561, I-563 a I-568 | P | saída, exit, estado git | as das decisões das linhas: Gap 5, BR-3, D-9, D-1, BR-4 |
| S-154 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_a_drop_or_archive_left_unpushed_is_pushed_by_the_rerun` | I-569, I-580, I-1141, I-1382, I-1409 | P | saída, exit, estado git | as das decisões das linhas: D-10, Gap 8, BR-1, Gap 4, BR-4 |
| S-155 | `tests/test-caw-work.sh:test_archive_is_a_transition_commit` | I-577, I-580 a I-583, I-585, I-1409 | M | saída, exit, estado git | as das decisões das linhas: BR-1, Gap 4, D-1, D-10 |
| S-156 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_archive_lists_and_commits_once_or_not_at_all` | I-577, I-580 a I-585 | P | saída, exit, estado git | as das decisões das linhas: Gap 4, D-1, D-10, BR-4 |
| S-157 | `workspace/scripts/tests/test_guard_bash.py:test_apply_and_discard_ask` | I-1413 | P | saída, exit, estado git | nenhuma |
| S-158 | `workspace/scripts/tests/git-flow/groups/promote.sh:test_promote_qa_two_projects_and_an_unchanged_sdk` | I-594, I-599, I-604, I-605, I-609, I-611, I-620, I-621, I-630, I-642, I-645, I-649, I-656, I-664, I-666, I-1157, I-1159, I-1165 a I-1167, I-1175, I-1180, I-1181, I-1185 a I-1188, I-1198, I-1227, I-1232, I-1233, I-1240, I-1242 | P | saída, exit, estado git | as das decisões das linhas: um-comando, O-5, O-1, BR-3, BR-1, Gap 2, D-10 |
| S-159 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_main_publishes_a_unit_and_takes_it_down` | I-595, I-833, I-838, I-839, I-841, I-846, I-848, I-855, I-872, I-879, I-890, I-894, I-916, I-921, I-925, I-931 a I-933, I-940, I-941, I-950, I-951, I-967, I-968, I-970, I-971, I-1283, I-1287, I-1290, I-1294 a I-1296, I-1299, I-1304, I-1306, I-1307, I-1426, I-1431, I-1454, I-1457, I-1459 | P | saída, exit, estado git, config | as das decisões das linhas: um-comando, O-4, O-5, Gap 1, D-10, O-1, BR-3, Gap 6, O-6, BR-1, Gap 2, BR-4, D-9 |
| S-160 | `workspace/scripts/tests/git-flow/groups/adoption.sh:test_adoption_creates_qa_at_main_once` | I-596, I-1011, I-1013, I-1021, I-1024, I-1026, I-1027, I-1029, I-1034 | P | saída, exit, estado git | as das decisões das linhas: um-comando, D-10, BR-1 |
| S-161 | `workspace/scripts/tests/git-flow/groups/promote.sh:test_promote_qa_stops_on_pending_work` | I-604, I-607, I-623, I-1273 | P | saída, exit, estado git | as das decisões das linhas: D-10 |
| S-162 | `workspace/scripts/tests/git-flow/groups/promote.sh:test_promote_qa_an_empty_unreleased_is_promoted_as_a_patch` | I-607, I-630, I-631, I-1416 | P | saída, exit, estado git | as das decisões das linhas: BR-1, BR-3 |
| S-163 | `workspace/scripts/tests/git-flow/groups/promote.sh:test_promote_qa_untested_is_never_passed_on_a_rerun` | I-612, I-1241, I-1245 | P | saída, exit, estado git | nenhuma |
| S-164 | `workspace/scripts/tests/git-flow/groups/custom.sh:test_custom_promote_refusals_and_the_listing` | I-616, I-752, I-800 a I-802, I-805, I-807, I-812 | P | saída, exit, estado git | nenhuma |
| S-165 | `tests/test-caw-work.sh:test_promote_stops_on_a_term` | I-617, I-618, I-1235, I-1236 | M | saída, exit, estado git | as das decisões das linhas: BR-9 |
| S-166 | `workspace/scripts/tests/git-flow/groups/promote.sh:test_promote_qa_needs_the_promote_order` | I-619, I-1142 a I-1144, I-1147, I-1150, I-1152, I-1154 | P | saída, exit, estado git | as das decisões das linhas: O-1, D-2, BR-3 |
| S-167 | `workspace/scripts/tests/git-flow/groups/promote.sh:test_promote_qa_resumes_after_each_step` | I-623, I-629, I-638, I-658, I-665, I-1160, I-1174, I-1176, I-1178, I-1184, I-1213, I-1229, I-1234, I-1246 | P | saída, exit, estado git | as das decisões das linhas: BR-1, BR-3, D-10 |
| S-168 | `workspace/scripts/tests/git-flow/groups/production.sh:test_production_then_promote_qa_reuses_the_final_release` | I-630 | P | saída, exit, estado git | as das decisões das linhas: BR-1 |
| S-169 | `workspace/scripts/tests/git-flow/groups/promote.sh:test_promote_qa_twice_in_one_cycle` | I-634, I-1151, I-1155, I-1156, I-1182, I-1258, I-1272 | P | saída, exit, estado git | as das decisões das linhas: BR-3, O-1, BR-1 |
| S-170 | `tests/test-caw-work.sh:test_promote_the_maintenance_alone` | I-635, I-638, I-690, I-699, I-712, I-721, I-785, I-1177, I-1181, I-1247, I-1248, I-1262, I-1269, I-1273 | M | saída, exit, estado git, config | as das decisões das linhas: BR-3, D-10 |
| S-171 | `workspace/scripts/tests/git-flow/groups/promote.sh:test_promote_qa_refuses_a_tag_on_another_commit` | I-644, I-668, I-1241, I-1243, I-1244, I-1415 | P | saída, exit, estado git | as das decisões das linhas: BR-1 |
| S-172 | `workspace/scripts/tests/git-flow/groups/promote.sh:test_promote_qa_moves_the_requests_whose_every_repo_is_in_qa` | I-655, I-657, I-660 | P | saída, exit, estado git | as das decisões das linhas: BR-3, D-10 |
| S-173 | `tests/test-caw-work.sh:test_promote_moves_the_requests_in_the_version_commit` | I-655, I-657, I-658, I-660, I-708, I-744, I-763, I-1182, I-1274, I-1275 | M | saída, exit, estado git, config | as das decisões das linhas: BR-3, D-10, O-5, BR-1 |
| S-174 | `workspace/scripts/tests/git-flow/groups/promote.sh:test_promote_qa_moves_its_requests_when_run_again` | I-659, I-661 | P | saída, exit, estado git | as das decisões das linhas: BR-3 |
| S-175 | `workspace/scripts/tests/git-flow/groups/promote.sh:test_promote_qa_pushes_a_move_left_unpushed` | I-662 | P | saída, exit, estado git | nenhuma |
| S-176 | `tests/test-caw-work.sh:test_promote_refuses_a_version_commit_beyond_its_moves` | I-663, I-1276, I-1278, I-1279 | M | saída, exit, estado git | nenhuma |
| S-177 | `workspace/scripts/tests/git-flow/groups/production.sh:test_production_promotes_the_homologated_candidate` | I-670, I-690, I-692, I-695, I-698, I-701 a I-704, I-708, I-709, I-711, I-713 a I-715, I-718, I-720, I-724 a I-726, I-743, I-746, I-748, I-753, I-755, I-759, I-763 a I-765, I-778, I-779, I-797, I-1419 | P | saída, exit, estado git, config | as das decisões das linhas: um-comando, O-5, BR-3, D-10, BR-1, O-1 |
| S-178 | `workspace/scripts/tests/git-flow/groups/production.sh:test_production_needs_the_main_order` | I-676, I-680, I-681, I-748 | P | saída, exit, estado git | as das decisões das linhas: D-10, O-1, O-5 |
| S-179 | `workspace/scripts/tests/git-flow/groups/production.sh:test_production_resumes_after_each_step` | I-689, I-723, I-734, I-742, I-771, I-773, I-1479 | P | saída, exit, estado git | as das decisões das linhas: BR-3, BR-1, D-10 |
| S-180 | `workspace/scripts/tests/git-flow/groups/production.sh:test_production_refuses_a_tag_on_another_commit` | I-689, I-691, I-722 | P | saída, exit, estado git, config | as das decisões das linhas: BR-3, BR-1 |
| S-181 | `tests/test-caw-work.sh:test_promote_main_of_a_product_change` | I-693, I-700, I-712, I-721, I-724, I-726, I-740, I-783, I-786, I-798 | M | saída, exit, estado git, config | as das decisões das linhas: D-10, BR-3, BR-1 |
| S-182 | `workspace/scripts/tests/git-flow/groups/production.sh:test_production_joins_a_main_ahead_of_the_candidate` | I-694, I-710, I-753 | P | saída, exit, estado git | as das decisões das linhas: D-10 |
| S-183 | `tests/test-caw-work.sh:test_proof_plan_is_the_validations` | I-713, I-721, I-1240, I-1249, I-1250, I-1260 | M | saída, exit, estado git, config | as das decisões das linhas: BR-3, BR-1 |
| S-184 | `workspace/scripts/tests/git-flow/groups/production.sh:test_production_never_reuses_evidence_of_another_cycle` | I-714, I-716, I-747, I-797 | P | saída, exit, estado git | as das decisões das linhas: BR-1 |
| S-185 | `workspace/scripts/tests/git-flow/groups/production.sh:test_production_protected_main_goes_through_a_pull_request` | I-716, I-728 a I-731, I-736, I-741, I-1217 a I-1222 | P | saída, exit, estado git, config | as das decisões das linhas: BR-1, BR-3, D-10 |
| S-186 | `workspace/scripts/tests/git-flow/groups/production.sh:test_production_cycle_end_forgets_evidence_of_the_same_key` | I-717, I-719 | P | saída, exit, estado git | as das decisões das linhas: BR-1 |
| S-187 | `tests/test-caw-work.sh:test_promote_main_protected_goes_through_a_pull_request` | I-728 a I-731, I-736, I-741, I-1201, I-1217 a I-1221, I-1224 a I-1226 | M | saída, exit, estado git, config | as das decisões das linhas: BR-3, D-10, BR-1 |
| S-188 | `tests/test-caw-work.sh:test_publish_is_atomic_or_nothing` | I-640, I-665, I-733 a I-736, I-1189, I-1222, I-1225, I-1231, I-1239, I-1479 | M | saída, exit, estado git | as das decisões das linhas: D-10, BR-1 |
| S-189 | `workspace/scripts/tests/git-flow/groups/production.sh:test_production_moves_the_requests_to_main_and_pushes_them` | I-744, I-745 | P | saída, exit, estado git | as das decisões das linhas: BR-3 |
| S-190 | `workspace/scripts/tests/git-flow/groups/production.sh:test_production_proves_the_documents` | I-753, I-783, I-785 a I-788, I-791, I-795, I-796, I-798 | P | saída, exit, estado git | as das decisões das linhas: D-10, BR-1 |
| S-191 | `workspace/scripts/tests/git-flow/groups/production.sh:test_production_cycle_close_keeps_a_branch_already_closed` | I-762, I-773 | P | saída, exit, estado git | as das decisões das linhas: D-10 |
| S-192 | `tests/test-caw-work.sh:test_promote_main_proves_the_standard_of_root_documents` | I-787 a I-789, I-791, I-792, I-795, I-798 | M | saída, exit, estado git | as das decisões das linhas: BR-1, D-10 |
| S-193 | `workspace/scripts/tests/git-flow/groups/production.sh:test_production_documents_judge_only_what_the_promotion_wrote` | I-791, I-792 | P | saída, exit, estado git | as das decisões das linhas: BR-1 |
| S-194 | `workspace/scripts/tests/git-flow/groups/custom.sh:test_custom_promote_main_custom_gives_a_final_tag_and_no_rc` | I-804, I-809, I-813, I-817, I-820, I-821, I-823, I-825 | P | saída, exit, estado git | as das decisões das linhas: BR-1 |
| S-195 | `workspace/scripts/tests/git-flow/groups/custom.sh:test_custom_promote_main_a_poc_resumes_after_a_refused_push` | I-813, I-814, I-818, I-1423 | P | saída, exit, estado git | as das decisões das linhas: BR-1 |
| S-196 | `workspace/scripts/tests/git-flow/groups/custom.sh:test_custom_promote_main_a_poc_moves_its_requests_to_main` | I-824, I-825 | P | saída, exit, estado git | nenhuma |
| S-197 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_migration_gaps_never_block_the_publication` | I-842, I-846, I-857, I-892, I-893, I-1325 | P | saída, exit, estado git | as das decisões das linhas: D-10, O-1 |
| S-198 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_migration_no_record_goes_down_by_the_code` | I-842, I-939, I-1000 | P | saída, exit, estado git | as das decisões das linhas: D-10, BR-1 |
| S-199 | `workspace/scripts/tests/git-flow/groups/adoption.sh:test_adoption_main_ahead_of_developer_is_a_pending_way_down` | I-844, I-1030, I-1031, I-1033, I-1300 | P | saída, exit, estado git | as das decisões das linhas: BR-1, D-10 |
| S-200 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_qa_makes_a_new_candidate_and_goes_down` | I-847, I-873, I-941, I-1455, I-1457, I-1460, I-1478, I-1481 | P | saída, exit, estado git | as das decisões das linhas: O-5, BR-3, BR-4 |
| S-201 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_resumes_after_each_step` | I-847, I-860, I-872, I-875, I-878, I-881, I-887, I-895, I-930, I-934, I-1285, I-1286, I-1301, I-1425, I-1460, I-1483 | P | saída, exit, estado git, config | as das decisões das linhas: O-5, D-10, O-1, BR-3, BR-1, BR-4, D-9 |
| S-202 | `tests/test-caw-work.sh:test_bugfix_and_down_take_accept_terms` | I-851, I-852, I-868, I-876, I-918, I-962, I-974 | M | saída, exit, estado git | as das decisões das linhas: BR-9, O-5, BR-1, O-4 |
| S-203 | `tests/test-caw-work.sh:test_bugfix_main_and_its_way_down` | I-310, I-853, I-855, I-862, I-863, I-873, I-890, I-899 a I-905, I-910, I-916, I-921, I-925, I-933, I-940, I-951, I-965, I-967, I-971, I-1143, I-1427, I-1451, I-1454 a I-1457, I-1459, I-1468, I-1477, I-1482 | M | saída, exit, estado git, config | as das decisões das linhas: O-5, O-1, BR-3, Gap 6, D-10, BR-1, O-4, O-6 |
| S-204 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_orders_never_mix` | I-099, I-855, I-921, I-937, I-1143, I-1477 | P | saída, exit, estado git | as das decisões das linhas: O-1 |
| S-205 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_migration_complete_record_prints_no_gap` | I-857, I-893, I-1009, I-1321, I-1323 | P | saída, exit, estado git | as das decisões das linhas: D-10 |
| S-206 | `tests/test-caw-work.sh:test_migration_fix_of_qa_mixed_way_down` | I-857, I-893, I-906, I-932, I-941, I-942, I-946 a I-948, I-950, I-959, I-960, I-1001 a I-1005, I-1317 a I-1319, I-1323, I-1325, I-1326, I-1329, I-1332, I-1459, I-1482 | M | saída, exit, estado git, config | as das decisões das linhas: D-10, Gap 2, BR-1, BR-3 |
| S-207 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_way_down_and_merge_lock_are_the_flows` | I-858, I-869, I-907, I-937 | P | saída, exit, estado git, config | as das decisões das linhas: O-1, BR-1, D-11, Gap 8 |
| S-208 | `workspace/scripts/tests/git-flow/groups/merge.sh:test_merge_a_fix_of_qa_or_main_never_enters_through_the_gate` | I-862, I-1208, I-1209 | P | saída, exit, estado git, config | as das decisões das linhas: O-5 |
| S-209 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_protected_main_and_qa_go_through_pull_requests` | I-866, I-883, I-884, I-889, I-890, I-963, I-966, I-1289 | P | saída, exit, estado git | as das decisões das linhas: BR-1, Gap 6 |
| S-210 | `tests/test-caw-work.sh:test_bugfix_main_protected_goes_through_pull_requests` | I-866, I-883, I-884, I-890, I-931, I-963, I-966, I-1223, I-1465, I-1468 | M | saída, exit, estado git | as das decisões das linhas: BR-1, Gap 6, D-10 |
| S-211 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_no_atomic_push_one_ref_at_a_time` | I-879, I-880, I-1288 | P | saída, exit, estado git | as das decisões das linhas: BR-1, BR-3 |
| S-212 | `tests/test-caw-work.sh:test_migration_no_record_goes_down_by_the_code` | I-906, I-1000 | M | saída, exit, estado git | as das decisões das linhas: D-10 |
| S-213 | `workspace/scripts/tests/git-flow/groups/custom.sh:test_custom_no_fix_branches_and_the_pre_adoption_base` | I-908 | P | saída, exit, estado git | nenhuma |
| S-214 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_open_fix_main_without_a_local_main` | I-1450 | P | saída, exit, estado git | as das decisões das linhas: D-10 |
| S-215 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_way_down_carries_the_fix_not_the_upper_tip` | I-926, I-1297 | P | saída, exit, estado git | as das decisões das linhas: O-6 |
| S-216 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_way_down_accepts_a_squash_merge` | I-927, I-968, I-1298, I-1305, I-1452, I-1465, I-1467, I-1480, I-1485 | P | saída, exit, estado git | as das decisões das linhas: D-9 |
| S-217 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_migration_fast_forward_step_records_merged` | I-938, I-1429 | P | saída, exit, estado git | as das decisões das linhas: BR-1, BR-4 |
| S-218 | `tests/test-caw-work.sh:test_migration_no_record_fast_forward_says_so` | I-938, I-939 | M | saída, exit, estado git | as das decisões das linhas: BR-1 |
| S-219 | `tests/test-caw-work.sh:test_migration_fix_of_main_fast_forward` | I-938, I-999, I-1320, I-1322, I-1429 | M | saída, exit, estado git | as das decisões das linhas: BR-1, BR-4, D-10 |
| S-220 | `tests/test-caw-work.sh:test_migration_a_way_down_of_fast_forwards_ends_done` | I-938 | M | saída, exit, estado git | as das decisões das linhas: BR-1 |
| S-221 | `tests/test-caw-work.sh:test_migration_a_record_left_open_is_named_at_fix_done` | I-938, I-969 | M | saída, exit, estado git | as das decisões das linhas: BR-1, D-10 |
| S-222 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_migration_already_fixed_synchronizes` | I-942, I-1004, I-1327, I-1332 | P | saída, exit, estado git | nenhuma |
| S-223 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_migration_mixed_keeps_the_lower_files` | I-942, I-1004, I-1318, I-1329 | P | saída, exit, estado git | nenhuma |
| S-224 | `tests/test-caw-work.sh:test_migration_a_synchronized_step_names_a_file_it_changes` | I-942, I-973, I-1004, I-1006, I-1327, I-1328 | M | saída, exit, estado git | as das decisões das linhas: D-10 |
| S-225 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_way_down_conflict_is_adapted_in_the_destination` | I-941, I-943, I-949, I-950, I-967, I-1303, I-1462 | P | saída, exit, estado git | as das decisões das linhas: BR-1, O-6 |
| S-226 | `tests/test-caw-work.sh:test_migration_a_missing_outcome_is_named_at_the_step_and_fix_done` | I-943, I-961, I-969, I-1006, I-1007, I-1324 | M | saída, exit, estado git, config | as das decisões das linhas: BR-1, D-10 |
| S-227 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_migration_main_fix_goes_to_developer_by_the_code` | I-944, I-1003, I-1319, I-1330 | P | saída, exit, estado git | nenhuma |
| S-228 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_migration_adapt_leaves_the_merge_to_the_session` | I-945, I-973, I-1006, I-1331 | P | saída, exit, estado git | as das decisões das linhas: BR-1, D-10 |
| S-229 | `tests/test-caw-work.sh:test_migration_adapt_is_left_to_the_session` | I-945, I-981, I-1331 | M | saída, exit, estado git | as das decisões das linhas: BR-1, D-10 |
| S-230 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_migration_merge_steps_record_merged` | I-946 a I-948, I-1002, I-1302, I-1308, I-1322, I-1326, I-1430 | P | saída, exit, estado git | as das decisões das linhas: BR-1, D-10, BR-3 |
| S-231 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_migration_fix_done_names_a_missing_outcome` | I-969, I-1007, I-1324 | P | saída, exit, estado git | as das decisões das linhas: D-10 |
| S-232 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_migration_fast_forward_step_recorded_by_the_gate` | I-973, I-1006, I-1008, I-1320, I-1328 | P | saída, exit, estado git | as das decisões das linhas: D-10 |
| S-233 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_migration_suggest_reads_the_lower_branch_of_now` | I-984 | P | saída, exit, estado git | nenhuma |
| S-234 | `workspace/scripts/tests/test_flow_migration.py:TestCommitLibrary.test_each_write_is_one_commit_of_its_files_alone` | I-990 a I-992, I-1310, I-1311 | P | saída, exit, estado git | as das decisões das linhas: D-10 |
| S-235 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_migration_an_invalid_index_never_stops_the_flow` | I-1000, I-1001, I-1317 | P | saída, exit, estado git | nenhuma |
| S-236 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_migration_parity_fix_of_main` | I-1434 | P | saída, exit, estado git | nenhuma |
| S-237 | `tests/flow-lab.sh:step_fix_main` | I-1434 | M | saída, exit, estado git | nenhuma |
| S-238 | `workspace/scripts/tests/git-flow/groups/adoption.sh:test_adoption_creates_qa_at_a_published_candidate` | I-1024, I-1026 | P | saída, exit, estado git | as das decisões das linhas: D-10 |
| S-239 | `workspace/scripts/tests/git-flow/groups/adoption.sh:test_adoption_at_and_its_refusals` | I-1024, I-1026 | P | saída, exit, estado git | as das decisões das linhas: D-10 |
| S-240 | `workspace/scripts/tests/git-flow/test-git-flow.sh:test_locks_commit_lock` | I-1044, I-1049, I-1050, I-1087 | P | saída, exit, estado git | as das decisões das linhas: D-9 |
| S-241 | `tests/test-caw-work.sh:test_scratch_destination_in_tmp_takes_the_test_installation` | I-1054, I-1061, I-1081 | M | saída, exit, estado git | as das decisões das linhas: D-6, BR-9 |
| S-242 | `tests/test-caw-work.sh:test_scratch_destination_skips_what_origin_has` | I-1054, I-1064, I-1080 | M | saída, exit, estado git | as das decisões das linhas: BR-9 |
| S-243 | `tests/test-caw-work.sh:test_scratch_destination_is_only_the_clones_tmp` | I-1054 | M | saída, exit, estado git | nenhuma |
| S-244 | `workspace/scripts/tests/git-flow/test-git-flow.sh:test_locks_push_lock_in_a_session` | I-1056 a I-1059, I-1085, I-1087 | P | saída, exit, estado git, config | as das decisões das linhas: D-3, D-4, D-9 |
| S-245 | `workspace/scripts/tests/git-flow/test-git-flow.sh:test_locks_outside_a_session_only_the_scans_hold` | I-1060, I-1085 | P | saída, exit, estado git | as das decisões das linhas: D-9 |
| S-246 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_prepush_scans_against_the_remote_being_pushed_to` | I-1064, I-1070 | P | saída, exit, estado git | as das decisões das linhas: D-8 |
| S-247 | `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh:test_every_kind_of_env_file_commit_is_refused` | I-1068 | P | saída, exit, estado git | as das decisões das linhas: D-8 |
| S-248 | `workspace/scripts/tests/aiwp-gate/test-aiwp-gate.sh:test_gate_refuses_secrets_that_never_reached_the_remote` | I-1071 | P | saída, exit, estado git | as das decisões das linhas: BR-1 |
| S-249 | `tests/test-caw-work.sh:test_no_terms_list_skips_the_scan` | I-1074, I-1076 | M | saída, exit, estado git | as das decisões das linhas: BR-9 |
| S-250 | `tests/test-caw-work.sh:test_terms_in_paths_and_identities_are_not_pushed` | I-1078 | M | saída, exit, estado git | as das decisões das linhas: BR-9 |
| S-251 | `tests/test-caw-work.sh:test_check_repo_terms_skips_accepted_terms` | I-1084 | M | saída, exit, estado git | as das decisões das linhas: BR-9 |
| S-252 | `workspace/scripts/tests/sync-env/test-sync-env.sh (as verificações de env.sh)` | I-1107, I-1108 | P | saída, exit, estado git | nenhuma |
| S-253 | `workspace/scripts/tests/test-projects-layout.sh:test_init_client` | I-1111, I-1113 | P | saída, exit, estado git | nenhuma |
| S-254 | `workspace/scripts/tests/test-projects-layout.sh:test_projects_repos` | I-1112, I-1116 | P | saída, exit, estado git | nenhuma |
| S-255 | `workspace/scripts/tests/test-projects-layout.sh:test_nested_repos` | I-1113, I-1116 | P | saída, exit, estado git | nenhuma |
| S-256 | `workspace/scripts/tests/test-projects-layout.sh:test_history` | I-1114 | P | saída, exit, estado git | nenhuma |
| S-257 | `workspace/scripts/tests/test-projects-layout.sh:test_git_file` | I-1114 | P | saída, exit, estado git | nenhuma |
| S-258 | `workspace/scripts/tests/index/test-index.sh:test_driver_configuration_refusal_and_check` | I-1127 a I-1131 | P | saída, exit, estado git | as das decisões das linhas: BR-1, BR-4 |
| S-259 | `workspace/scripts/tests/index/test-index.sh:test_index_commit_compare_and_swap_and_restore` | I-1134 a I-1136 | P | saída, exit, estado git | as das decisões das linhas: BR-1, D-10 |
| S-260 | `workspace/scripts/tests/index/test-index.sh:test_index_promote_commit_from_head_by_compare_and_swap` | I-1137 | P | saída, exit, estado git | as das decisões das linhas: D-4, BR-3 |
| S-261 | `workspace/scripts/tests/git-flow/groups/promote.sh:test_promote_qa_a_promote_order_is_no_merge_order` | I-1148 | P | saída, exit, estado git | as das decisões das linhas: BR-3 |
| S-262 | `workspace/scripts/tests/aiwp-gate/test-aiwp-gate.sh:test_one_operation_at_a_time_per_repository` | I-1162, I-1163, I-1436 | P | saída, exit, estado git | as das decisões das linhas: O-1 |
| S-263 | `workspace/scripts/tests/aiwp-gate/test-aiwp-gate.sh:test_the_takeover_of_a_gone_lock_has_one_winner` | I-1163 | P | saída, exit, estado git | nenhuma |
| S-264 | `workspace/scripts/tests/git-flow/groups/promote.sh:test_promote_qa_refuses_a_tag_made_after_the_plan` | I-1172, I-1228 | P | saída, exit, estado git | nenhuma |
| S-265 | `workspace/scripts/tests/git-flow/groups/promote.sh:test_promote_qa_no_atomic_push_one_ref_at_a_time` | I-665, I-1189, I-1207, I-1231, I-1479 | P | saída, exit, estado git | as das decisões das linhas: BR-1, O-2 |
| S-266 | `workspace/scripts/tests/git-flow/groups/merge.sh:test_merge_the_closing_check_names_what_is_pending` | I-1190 a I-1192, I-1194, I-1196, I-1197, I-1200, I-1201, I-1203 | P | saída, exit, estado git | as das decisões das linhas: BR-1 |
| S-267 | `workspace/scripts/tests/git-flow/groups/merge.sh:test_merge_the_closing_check_names_what_the_clone_and_the_log_leave` | I-1195 | P | saída, exit, estado git | nenhuma |
| S-268 | `workspace/scripts/tests/git-flow/groups/merge.sh:test_merge_refuses_a_branch_carrying_another_permanent_branchs_commit` | I-1204, I-1205, I-1210, I-1211 | P | saída, exit, estado git | nenhuma |
| S-269 | `workspace/scripts/tests/git-flow/groups/merge.sh:test_merge_phase_two_stops_on_a_destination_that_moved_past_the_merge` | I-1212 | P | saída, exit, estado git | nenhuma |
| S-270 | `workspace/scripts/tests/git-flow/groups/merge.sh:test_merge_phase_two_resumes_after_the_merge_happened` | I-1213 | P | saída, exit, estado git | nenhuma |
| S-271 | `workspace/scripts/tests/git-flow/groups/merge.sh:test_merge_an_ordinary_branch_moves_only_developer` | I-1214 | P | saída, exit, estado git | nenhuma |
| S-272 | `workspace/scripts/tests/git-flow/groups/merge.sh:test_merge_the_work_branch_leaves_only_once_the_destination_holds_it` | I-1215 | P | saída, exit, estado git | nenhuma |
| S-273 | `workspace/scripts/tests/git-flow/groups/promote.sh:test_promote_qa_a_refused_qa_tags_nothing` | I-1216 | P | saída, exit, estado git | as das decisões das linhas: D-10 |
| S-274 | `tests/test-caw-work.sh:test_start_usage` | I-1334 a I-1336 | M | saída, exit, estado git | as das decisões das linhas: D-10, D-11 |
| S-275 | `tests/test-caw-work.sh:test_start_refuses_a_request_not_on_origin` | I-1338, I-1339, I-1348 | M | saída, exit, estado git | as das decisões das linhas: D-10, D-8, BR-3, BR-4 |
| S-276 | `tests/test-caw-work.sh:test_start_refuses_a_local_commit` | I-1368, I-1371 | M | saída, exit, estado git | as das decisões das linhas: BR-3, D-10 |
| S-277 | `tests/test-caw-work.sh:test_start_refuses_an_uncommitted_file` | I-1368 | M | saída, exit, estado git | as das decisões das linhas: BR-3 |
| S-278 | `tests/test-caw-work.sh:test_start_refuses_off_developer` | I-1368 | M | saída, exit, estado git | as das decisões das linhas: BR-3 |
| S-279 | `tests/test-caw-work.sh:test_start_refuses_when_developer_moves_before_its_commit` | I-1372, I-1373, I-1377 | M | saída, exit, estado git | as das decisões das linhas: BR-1, D-10 |
| S-280 | `tests/test-caw-work.sh:test_transition_commit_undoes_only_its_own_commit` | I-1372, I-1379 | M | saída, exit, estado git | as das decisões das linhas: BR-1, D-10 |
| S-281 | `tests/test-caw-work.sh:test_transition_push_sends_only_its_commit` | I-1372, I-1380 | M | saída, exit, estado git | as das decisões das linhas: BR-1, D-10 |
| S-282 | `tests/test-caw-work.sh:test_transition_rollback_keeps_a_file_it_did_not_write` | I-1372, I-1377, I-1378 | M | saída, exit, estado git | as das decisões das linhas: BR-1, D-10 |
| S-283 | `tests/test-caw-work.sh:test_start_refuses_a_change_besides_the_move` | I-1375, I-1376, I-1379 | M | saída, exit, estado git | as das decisões das linhas: BR-1, D-10 |
| S-284 | `tests/test-caw-work.sh:test_start_redoes_once_when_the_remote_moved` | I-1381 | M | saída, exit, estado git | as das decisões das linhas: D-10 |
| S-285 | novo: repo temporário com o perfil do lado; aiwp-cmds.sh --help; o parágrafo de abertura, o bloco dos commits de transição, a lista interna, a tabela de exit, Environment e Examples conferidos | I-006, I-007, I-028, I-037 a I-039 | P+M | saída, exit | textos novos da usage única (um-comando, D-4): sem lista interna `_*`, exit 3 listado nos dois, exemplos dos dois lados |
| S-286 | novo: repo temporário; um comando com argumento que chega ao die (ex.: close <work> inexistente) e --help com tests/lib/terms.sh, lib/projects.sh e as libs do fluxo ausentes; error: no stderr e exit | I-001, I-040, I-041, I-043, I-045, I-100 | P+M | saída, exit | M deixa de recusar sem terms.sh/flow.sh e P sem projects.sh (BR-9, BR-1) |
| S-287 | novo: repo temporário; open --help, status --help e close --help; a usage em stdout e exit 0 | I-042, I-239, I-277 | P+M | saída, exit | P passa a mostrar a ajuda (antes exit 2 ou nome de work) (D-1) |
| S-288 | novo: repo temporário com o perfil do lado e a pasta das works por symlink; open, run, status e close; caminhos de root, works, data_root, run_record e git_flow vindos do perfil | I-046, I-048, I-056, I-058, I-059, I-061 | P+M | saída, exit, estado git, config | — |
| S-289 | novo: repo temporário; open; os cinco hooks chamam workbranch.py --profile <arquivo> hook <nome>; core.hooksPath igual à pasta; um clone com hooksPath torto é reparado ao reabrir | I-047, I-158, I-1120, I-1121, I-1123 | P+M | saída, exit, config | texto dos hooks e caminho do script (D-4) |
| S-290 | novo: clone aberto; os hooks internos chamados sem argumentos (`_autopush`, `_precommit`, `_prepush` sem remoto; no novo, hook <nome> sem caminho ou sem remoto); exit 2 com usage | I-1036, I-1043, I-1051, I-1052 | P+M | saída, exit | P sai 2 com usage em vez do erro do bash; pre-push sem remoto vira exit 2 (D-4) |
| S-291 | novo: repo temporário; open, run, status e close com work malformada (ex.: Foo_bar) e com guard-bash.py ilegível; exit 2, nada criado | I-049, I-238, I-278, I-1401 | P+M | saída, exit, estado git | o padrão de nome vem do perfil, não do guard-bash.py (G-15, D-2) |
| S-292 | novo: clone aberto; as chaves de config após open; depois a base apagada e uma branch local extra; status, commit (pre-commit) e push | I-064, I-065, I-145, I-262, I-1046, I-1047 | P+M | saída, exit, config | chaves branch.<b>.* (Gap 8); sem base o commit é recusado também em M (D-3) |
| S-293 | novo: repo temporário; open e push de developer, qa, main, master e de um tipo fora de branch_types; push que apaga a própria branch (sha nulo); recusas e exits | I-050, I-051, I-053, I-263 | P+M | saída, exit, estado git | master só é permanente se o fluxo disser; tipos de M pelo perfil (D-11, D-3) |
| S-294 | novo: repo temporário; open com segundo posicional, opção desconhecida, --request sem valor, --request repetido e branch repetido; exits e mensagens | I-080, I-081, I-084 a I-087 | P+M | saída, exit, estado git | mensagens do argparse do componente; vários repos só por --repos (D-10, Gap 1) |
| S-295 | novo: projeto com way down pendente, workspace desatualizado, marcador atual, mais novo e o próprio workspace; open; as linhas attention/state impressas pelo programa after_open | I-116, I-118, I-119 | P | saída, exit | — |
| S-296 | novo: fluxo que não dá base, kind de repo recusado, fix com remoto ilegível, falha no 2º repo de um open de vários, git clone que falha; nada criado em .work/clones nem no remoto | I-093, I-095, I-121, I-125, I-126, I-1402 | P+M | saída, exit, estado git | P deixa de abrir parcialmente (Gap 1); textos do componente |
| S-297 | novo: bugfix down abrindo o clone de descida sem --fix ou com dois repos; e um válido: a chave fix registrada no clone | I-098, I-148 | P | saída, exit, config | chave branch.<b>.fix no lugar de aiwp.fix (G-18, Gap 8) |
| S-298 | novo: remoto que falha o fetch (branch comum e fix), remoto sem developer, ls-remote da branch ilegível; e um open normal: upstream e refs/tags copiadas apagadas | I-129, I-131 a I-133, I-137, I-142 | P+M | saída, exit, estado git, config | P ganha upstream e tags apagadas (M); fetch falho segue do local só com local_start (perfil) |
| S-299 | novo: raiz com language; .claude do clone é um arquivo; e um python3 que falha na cópia; open segue com a linha attention | I-164, I-168 | M | saída, exit, estado git | — |
| S-300 | novo: open de um fix com o programa de migração ausente, com a escrita recusada e com CLAUDECODE definido; open segue; trailer do commit | I-175 a I-177 | P+M | saída, exit, estado git | textos do programa after_open (Gap 7) |
| S-301 | novo: custom/ sem git, request no arquivo morto, request em doing com mudança não commitada, nome README e nome com /; start e open --request | I-054, I-183, I-184, I-193, I-195 | P | saída, exit, estado git | textos do start do componente; a request em doing alterada não é mais recusada (D-10, D-1) |
| S-302 | novo: clone aberto; run sem argumentos, run com --level sem valor, --level repetido e --level seguido de --; exits e o registro de execução | I-211, I-212, I-215, I-1403 | P+M | saída, exit | opção repetida: vale a última (novo); nada roda nos casos de uso |
| S-303 | novo: work com clone de .git arquivo, fetch de origin que falha, pasta com .git sem branch registrada e commits fora do remoto; status | I-067, I-241, I-242, I-248 | P+M | saída, exit | linhas do status do componente; pasta quebrada não derruba o status (G-22) |
| S-304 | novo: PATH sem timeout(1); open, push, status e close | I-066 | P+M | saída, exit, estado git | P deixa de falhar sem timeout(1) (BR-1) |
| S-305 | novo: clone aberto; push sem argumento, com argumento extra, com work inexistente rodado de dentro de outro repo, e com HEAD fora da branch; nada enviado | I-259 a I-261, I-264 | P | saída, exit, estado git | exit 2/1 sem empurrar a pasta corrente (BR-1) |
| S-306 | novo: close de work inexistente; discard com request já fora de doing; close com uma pasta que não se apaga (pasta pai sem escrita) | I-280, I-294, I-308 | P | saída, exit, estado git | textos do componente; a branch remota só some quando a pasta sumir (D-1) |
| S-307 | novo: start over com clone sem branch registrada, branch com nome de base, remoto ilegível e sem sha empurrado; nada apagado | I-299 a I-302 | P+M | saída, exit, estado git | lease em pushed e textos do componente (Gap 6) |
| S-308 | novo: work com grupo de cópia e sem docker no PATH; e um fetch de origin que falha no close; close | I-284, I-306 | P+M | saída, exit, estado git | P também pula as outras checagens quando o fetch falha (M) |
| S-309 | novo: commit fora de sessão (sem CLAUDECODE, processo sem Claude Code), merge sem conflito na branch e commit numa parada de rebase edit; o que a trava deixa passar | I-060, I-1044, I-1048, I-1435 | P+M | saída, exit, estado git | — |
| S-310 | novo: commit com --no-verify, rebase em curso com post-rewrite amend e um clone que era de promoção; o que é empurrado | I-1039, I-1040, I-1042 | M | saída, exit, estado git | o clone de promoção vira caminho de release do componente (G-44, O-5) |
| S-311 | novo: pre-push com linhas vazias no stdin, só deleções com remoto ilegível, sem lista de termos, e push de um clone de promoção em sessão | I-1053, I-1055, I-1062, I-1063 | P+M | saída, exit, estado git | sem termos, o remoto é lido para env e segredos (BR-9, D-8); o clone de promoção vira caminho de release do componente (G-44, O-5) |
| S-312 | novo: gate chamando a checagem de faixa com sha ou base inexistentes e com faixa vazia; exit e mensagem | I-1067 | P | saída, exit | faixa ilegível recusa em vez de passar (G-25, D-9) |
| S-313 | novo: lista de termos presente e grep que falha; push; o push segue sem varredura de termos | I-1079 | M | saída, exit, estado git | sem varredura de termos (BR-9) |
| S-314 | novo: sync-env.sh com arquivo de env ausente, e custom-repos.sh com POC fora do workspace; antes e depois da migração | I-1109, I-1110, I-1118, I-1119 | P | saída, exit | — |
| S-315 | novo: clone de publicação com um repo aninhado não ignorado alterado; verificação de fechamento | I-1117 | P+M | saída, exit | M passa a ignorar o repo aninhado como P (BR-4) |
| S-316 | novo: aiwp-cmds.sh gate, apply, developer, checkpoint, bring e bring-branch com --help; chegam a aiwp-gate.sh | I-012 | P | saída, exit | — |
| S-317 | novo: index list, index status e index repairs com o perfil de cada lado; os argumentos do index.py (--root, --self-repo, --index-command, a config) e a lib do driver | I-057, I-075, I-076 | P+M | saída, exit | argumentos vindos do perfil (BR-3) |
| S-318 | novo: run com caminho absoluto, com pasta fora de .work/clones e com subpasta de um clone; exits e mensagens | I-063 | P | saída, exit | só <work>/<clone>; textos do componente (D-10, BR-1) |
| S-319 | novo: open de uma pasta de projects/ que não é raiz de repo (dentro de outro repo); exit e nada criado | I-113 | P | saída, exit, estado git | textos do componente (Gap 2) |
| S-320 | novo: work com um clone; up sem argumento, up <work>/<clone inexistente>, up com PATH sem docker e depois sem python3; usage exit 2, not found exit 1, docker/python3 not found exit 1 | I-317, I-321, I-324, I-325 | P | saída, exit | — |
| S-321 | novo: clone com uma tool alterada e docker falso sem resposta; publish --help, publish <work>; usage exit 0, "Docker: not reachable" exit 1, e com docker ok o arquivo agent-<tool>.ports.env gravado | I-318, I-340, I-341 | M | saída, exit, estado git | — |
| S-322 | novo: override de um up anterior, docker e docker-network falsos com colisão; up que o helper recusa, e up cuja derrubada falha; AIWP_CUSTOM_DIR herdado, grupo antigo destruído exit 3, linha attention | I-335, I-451, I-1404 | P | saída, exit | — |
| S-323 | novo: AIWP_WORKSPACE sem custom/, CAW_TEST_INSTALL falso, área installer alterada num segundo clone; publish <work>/<outro>; linha attention da configuração e linha da instalação de teste | I-332, I-1444 | M | saída, exit | — |
| S-324 | novo: settings da manutenção instalados; o juízo de permissão da linha de publish da manutenção; roda sem pergunta | I-345 | M | saída, exit | a regra de permissão nomeia workspace/scripts/aiwp-cmds.sh com o perfil, não tests/caw-work.sh (um-comando) |
| S-325 | novo: work com clone; down sem argumento e com dois, down <work>/<inexistente>, down com PATH sem docker; usage exit 2, not found exit 1, docker not found exit 1 | I-347, I-349, I-350 | P | saída, exit | — |
| S-326 | novo: repo de projects/ com compose e docker falso que registra os argumentos; deploy <repo> --pull always, deploy --help, sem lib/projects.sh, sem docker; opção repassada, erros e exits | I-357, I-359, I-360, I-1405 | P | saída, exit | — |
| S-327 | novo: repo com compose sem nome, sem main, remoto ilegível, docker falso que falha o up; deploy <repo> [main]; mensagens de recusa, attention do fetch, linha deploy: e falha com rollback | I-363, I-370, I-373, I-374, I-380, I-387 | P | saída, exit, estado git | — |
| S-328 | novo: stack final com tags rollback-latest e docker falso; rollback sem argumento, com -- opções, sem docker, com colisão de rede depois; usage, opções repassadas, exit 1 e 3 | I-390, I-392, I-393, I-398 | P | saída, exit | — |
| S-329 | novo: clone e playgrounds existentes; playground com PATH sem python3, playground --status custom; python3 not found exit 1; erro impresso e todos listados com exit 0 | I-401, I-1407 | P | saída, exit | — |
| S-330 | novo: work com overrides, docker falso cujo list falha com rc 1, work sem grupos, docker ausente; status e close; linha "could not be listed", close sem destruir, linha "no copy destroyed" | I-429, I-433, I-434 | P+M | saída, exit, estado git | — |
| S-331 | novo: work com clone e grupo; `_destroy-copies` sem argumento, com dois, com <work>/<clone> cujo destroy falha; usage exit 2, exit 1 e 0 | I-440, I-443 | P | saída, exit | — |
| S-332 | novo: work com request em doing; merged --help, --request sem valor, opção desconhecida, sem alvo, formas do alvo; depois start na raiz | I-464 a I-468, I-1443 | P+M | saída, exit, estado git | M: merged sem <work> recusado (O-3) e start não fica travado; textos de uso unificados (um-comando) |
| S-333 | novo: clones sem registro, de promoção, de fix, sem índice; requests desconhecida, em main, sem arquivo; merged <work>; cada recusa com nothing was changed | I-469 a I-471, I-479 a I-482 | P+M | saída, exit, estado git, config | chaves branch.<name>.* no lugar de aiwp.*/caw.* (Gap 8); textos do componente (D-1) |
| S-334 | novo: request de to-do não commitada, arquivo não rastreado, index.py falso que recusa move, set e shape, git commit falho, CLAUDECODE; merged; recusas, desfazer e trailer | I-483, I-485, I-489, I-490, I-492, I-494 a I-496 | P+M | saída, exit, estado git | P: o commit do merged segue o perfil data_root; nada fica local para empurrar depois (D-10) |
| S-335 | novo: raiz de dados com request de várias steps; index --root dobrado, set --step, set steps=, steps-reset, eligible exit 3, show com repos da raiz; saída, exit e commits | I-501, I-507, I-509, I-512, I-513, I-517, I-520, I-521 | P+M | saída, exit, estado git | M: set --step, steps= e steps-reset commitados conforme data_root (Gap 3) |
| S-336 | novo: work com request de duas steps e dois clones (P) ou um (M); step --help, start sem work, --request inválido, --at vazio e <repo>=, range <work>; usage e recusas | I-523 a I-526, I-528, I-542, I-552, I-1408 | P+M | saída, exit | M: start sem work exit 2 nos dois; --at <repo>= recusado (P) |
| S-337 | novo: clones de promoção e fix, índice ilegível, todas as steps feitas, sem base, done sem start, --at fora da branch, sem index.py; step start/done/range; cada recusa | I-527, I-530, I-532, I-535, I-545, I-546, I-553, I-557 | P+M | saída, exit, config | base sempre do registro branch.<name>.base (Gap 8) |
| S-338 | novo: remoto ilegível, merge que falha sem conflito (hook), step-range.py ausente; step start e step range; mensagens de fetch, de merge e de programa ausente | I-536, I-540, I-554, I-555 | P+M | saída, exit, estado git | — |
| S-339 | novo: índices sujos, request em dev, plan promoted, item já dropped e archived, índice local diferente do remoto; drop --help e drop <name>; recusas | I-559, I-563, I-567 a I-570, I-576, I-1411 | P+M | saída, exit, estado git | P: drop de item já dropped recusado e lido do remoto (D-10) |
| S-340 | novo: raiz de dados que não é repo git, índice sujo, index.py falso que recusa archive; archive e drop; recusas com nada commitado | I-578, I-579, I-1410 | P+M | saída, exit, estado git | P: recusa do archive desfaz e sai 1 (D-1) |
| S-341 | novo: aiwp-gate.sh falso que imprime seus argumentos; apply, developer, checkpoint, bring, bring-branch com argumentos; repassados ao gate, exit do gate | I-589 a I-593 | P | saída, exit | — |
| S-342 | novo: clone novo e lib do driver ausente; open, git config merge.*, merge com index.json alterado; nome e comando do driver, caminhos com o atributo, recusa sem a lib | I-1125 a I-1127, I-1129 | P+M | saída, exit, config | — |
| S-343 | novo: índice ilegível, request arquivada, HEAD movido no meio, index.py que recusa, arquivo alheio, CLAUDECODE; start; recusas, rollback e títulos e trailer | I-1340, I-1343, I-1367, I-1371, I-1373, I-1374, I-1378, I-1384 | P+M | saída, exit, estado git | P: start é transição própria antes do open; HEAD movido recusa (D-10) |
| S-344 | novo: request iniciada por outra work (corpo do commit start); open --request --resume sob outro nome; linha attention do grupo Docker | I-1355 | P | saída, exit | — |
| S-345 | novo: request em dev com step não feita; index move request:r.md doing --repair --reason x, e para request desconhecida; nome normalizado e recusa | I-1359, I-1439 | P+M | saída, exit, estado git | — |
| S-346 | novo: work cuja request está em to-do no remoto, ou fora de doing; close --discard; recusa de put back e linha attention; move recusado devolvido | I-1387, I-1388, I-1442 | P+M | saída, exit, estado git | textos do componente (BR-1) |
| S-347 | novo: raiz com índice local diferente do remoto, git archive falho; start e repair; índice lido do remoto, recusa da cópia, linha shape: ok e linha moved: | I-1338, I-1370, I-1440, I-1441 | P+M | saída, exit, estado git | M: shape: ok mostrada (P); moved: calada (P) |
| S-348 | novo: ambiente com MIGRATION_DIR, LC_ALL=pt_BR, TZ distante e guard-bash.py ausente ao lado; open e uma transição; nada lido do ambiente nem da pasta do script | I-1445 a I-1447, I-1449 | P+M | saída, exit, estado git | locais e nomes vêm do perfil e dos argumentos (D-2, D-5, D-10) |
| S-349 | novo: repo de fluxo com developer/qa/main; rodar sem argumento, --help, promote --help e promote help; conferir as formas de promote qa/main/direta e o exemplo com <sha> | I-600, I-601, I-603, I-751, I-826, I-1417 | P+M | saída, exit | texto de uso unificado (O-5); exemplo de M passa a trazer o <sha> (O-2) |
| S-350 | novo: repo de fluxo; promote com alvo inválido, opção desconhecida, sem projeto/sem <sha>, promote main --major x, --plan fora da 2ª posição; todos exit 2 sem nada mudar | I-602, I-608, I-614, I-615, I-671, I-672, I-676, I-677 | P+M | saída, exit, estado git | mensagens de uso unificadas (O-5); M ganha a recusa própria de --major (D-10) |
| S-351 | novo: dois projetos em projects/; --test sem =, --untested sem valor, --test repetido, repo sem prefixo projects/, --major <repo> e <alvo>, opção desconhecida; conferir exit e plano | I-613, I-674, I-675, I-678, I-679, I-754, I-806, I-808 | P | saída, exit, estado git | — |
| S-352 | novo: sessão simulada (CLAUDECODE, CLAUDE_CODE_SESSION_ID); promote main sem ordem, fora de sessão, id inválido, sem id, ordem vencida, tipo desconhecido; conferir recusa e exit | I-680, I-681, I-1143 a I-1146, I-1150, I-1153 | P+M | saída, exit, estado git | M exige a ordem já no --open (O-1); M usa a lib com o caminho dado (D-2); nomes de comando pelo perfil |
| S-353 | novo: ordem gravada no orders do perfil (raiz principal em M); promote main até o fim e promote qa com fechamento falho; conferir onde a ordem é lida e quando a linha promoted é gravada | I-749, I-756, I-1148, I-1149, I-1154, I-1199 | P+M | saída, exit, estado git | ordem gasta só depois do fechamento aprovado nos dois lados (O-1); fechamento sem segunda ordem (O-5) |
| S-354 | novo: .work/merges/<chave>/.lock de um pid vivo, de um pid morto e pasta não gravável; promote qa e main; conferir recusa, tomada, texto do owner e a trava solta no fim | I-620, I-645, I-686, I-1161 a I-1164, I-1166 | P+M | saída, exit, estado git | M trava desde a abertura (O-1); texto da operação de P (D-10) |
| S-355 | novo: promote qa de um repo (P) e da raiz (M) até o fim; conferir a chave da pasta em .work/merges/, o nome promote-qa.log e as linhas version/pushed/tagged/close | I-664, I-739, I-1157 a I-1160, I-1165, I-1167 | P+M | saída, exit, estado git | M passa a ter uma linha por passo no log (D-10) |
| S-356 | novo: trava do repositório tomada por um merge em curso; promote qa e promote main de um alvo de custom/; conferir a recusa de outra operação viva | I-811, I-1436 | P+M | saída, exit, estado git | em M o merge e a promoção passam a se excluir (O-1) |
| S-357 | novo: sem workspace/scripts/lib/flow-*.sh e com TMPDIR vazio; promote qa --plan e promote main; conferir que roda e que nenhuma aiwp-flow.*/caw-version.* fica em TMPDIR | I-643, I-646, I-647, I-682 a I-684, I-810 | P+M | saída, exit, estado git | antigo falha por lib ausente; novo não precisa delas (BR-1) |
| S-358 | novo: remoto sem qa; qa à frente de developer; qa igual a developer; Unreleased vazio; migration sem grupo; promote qa --open (O-5, nos dois lados); conferir recusa e nada criado | I-627 a I-632, I-1267, I-1416 | P+M | saída, exit, estado git | recusas e textos da publication (BR-1); nada a promover sai 1 sem gastar ordem (BR-1) |
| S-359 | novo: TZ local diferente de UTC; dois grupos no Unreleased e uma versão já candidata no ciclo; promote qa --open; conferir data, linhas version/next/path, hooks e idioma no clone | I-624, I-637, I-639, I-1263, I-1265, I-1266 | P+M | saída, exit, estado git, config | data em UTC nos dois lados (D-10); linha next com o <sha> (O-2) |
| S-360 | novo: clone de promoção aberto; developer movido, HEAD sem assunto chore(release), work de outro destino, nome inválido, índice sem move, sem caw.proof; publicar; conferir recusa | I-640, I-641, I-650, I-651, I-653, I-1251, I-1277 | M | saída, exit, estado git | recusas pela publication e pelo registro do work (BR-1, O-5); sem caw.proof deixa de ser recusa (BR-1) |
| S-361 | novo: tag do candidato já existente: noutro commit local, leve, no remoto noutro commit, objetos diferentes, já no commit certo, sem identidade de committer; promote qa --open (O-5, nos dois lados) | I-727, I-1168, I-1169, I-1172 a I-1174, I-1176, I-1415 | P+M | saída, exit, estado git | M recusa antes do commit de versão (BR-1) |
| S-362 | novo: projeto sem remoto; remoto ilegível; sem timeout(1) no PATH; promote qa e main; conferir refs locais movidas sem push, a recusa da leitura e que roda sem timeout(1) | I-622, I-687, I-737, I-1170, I-1171, I-1206, I-1230, I-1437 | P+M | saída, exit, estado git | textos de fetch da publication (BR-1) |
| S-363 | novo: branch local developer/qa atrás do remoto e outra com commit próprio; promote qa e main com fechamento; conferir avanço local, attention e caminho mostrado | I-738, I-775, I-1178, I-1192, I-1207, I-1213, I-1233 | P+M | saída, exit, estado git | M deixa de mostrar o caminho absoluto da raiz (O-2) |
| S-364 | novo: raiz com índice de requests; nenhum request em dev alcançado; um move recusado por index.py; promote qa --open; conferir as linhas requests e o abandono | I-659, I-661 | M | saída, exit, estado git | texto pelo data_root (BR-3) |
| S-365 | novo: candidato rc em qa; final já existente; main com commit não homologado; qa com commits depois do rc; novo rc depois da abertura; trabalho pendente; promote main | I-685, I-688, I-692, I-694 a I-696, I-722, I-723 | P+M | saída, exit, estado git | M retoma o final existente e faz o join (D-10); data UTC (D-10) |
| S-366 | novo: projeto com lockfile; comando de lock que falha, que muda outro arquivo, lock inválido; fechamento que pede lockfile sem --lock; promote main | I-705 a I-707, I-774, I-1421 | P | saída, exit, estado git | — |
| S-367 | novo: remoto que recusa main, qa ou developer e a branch do PR; gh falso que falha; tag recusada; promote qa, promote main e o fechamento; conferir códigos e textos | I-732, I-733, I-735, I-773, I-782, I-1216 | P+M | saída, exit, estado git | textos unificados (D-10); P ganha o PR de qa no fechamento (D-10) |
| S-368 | novo: promote main até o fim; segunda execução depois de um fechamento falho; conferir linhas da publicação e do fechamento, exit e que nada de revisão roda | I-740, I-750, I-776, I-799, I-1418 | P+M | saída, exit, estado git | linhas da publication (BR-1); P confere o fechamento de novo (D-10) |
| S-369 | novo: promote main publicado; down <work> da produção antes e depois da publicação; remoto ilegível no fechamento; conferir que o fechamento roda dentro de promote main | I-757, I-758, I-760, I-761, I-777, I-780, I-781, I-1420 | P+M | saída, exit, estado git | M: down <work> de produção deixa de existir, fechamento em promote main (O-5) |
| S-370 | novo: descida pendente com squash; remoto sem push atômico; repo sem remoto; índice quebrado após merge; fechamento do ciclo; conferir pending e closing check | I-768, I-772, I-1196, I-1197, I-1200, I-1202, I-1203, I-1422 | P+M | saída, exit, estado git | textos da publication (BR-1) |
| S-371 | novo: documentos alterados desde main, com e sem achado; worktree impossível de criar; promote main; conferir início do intervalo, linha do padrão e nenhuma cópia em workspace/tmp | I-784, I-789, I-790, I-793, I-794 | P+M | saída, exit, estado git | M julga numa worktree temporária, sem cópia (BR-1) |
| S-372 | novo: custom/pocs/x sem remoto e projeto inexistente; promote qa --plan custom/..., promote main custom/..., repo deixado de fora; conferir recusas, refs locais e linhas | I-606, I-648, I-667, I-803, I-815, I-816, I-819, I-822 | P | saída, exit, estado git | — |
| S-373 | novo: raiz sem lista de termos e commit com um termo da lista; promote main <work> <sha> --accept-terms e sem a opção; conferir que publica sem varredura | I-673, I-1237 | M | saída, exit, estado git | novo recusa --accept-terms como uso e não varre termos (BR-9) |
| S-374 | novo: fix de qa cuja branch carrega um commit de developer; bugfix qa e publicação; conferir a recusa da trava de commits próprios | I-1204, I-1205, I-1210, I-1211 | M | saída, exit, estado git | — |
| S-375 | novo: checkout sujo depois do push; commit de versão impossível (objeto bloqueado); promote qa; conferir pendência de fechamento, recusa e que nenhuma branch ou tag é apagada | I-669, I-1183, I-1193 | P+M | saída, exit, estado git | regra de checkout limpo de P nos dois lados (D-10) |
| S-376 | novo: clones de fix de qa e de main; bugfix <work> --version; conferir a linha proof: run in the clone e o comando gravado do plano do fix | I-1257 | M | saída, exit, config | — |
| S-377 | novo: repo com um work de fix; bugfix sem argumento, bugfix --help, bugfix x, bugfix plan a b, bugfix publish w --x; confere usage, ajuda própria e exit 2/0 | I-829 a I-831, I-840, I-849, I-850, I-896, I-1280 | P+M | saída, exit | M passa à forma de P por subcomandos e à ajuda própria do bugfix (O-5, um-comando) |
| S-378 | novo: TMPDIR numa pasta vazia, MIGRATION_SCAN e MIGRATION_CLONES no ambiente; bugfix plan e bugfix down de um fix; nenhum arquivo sobra em TMPDIR e as variáveis não mudam nada | I-828, I-856, I-923, I-1010, I-1316, I-1438 | P+M | saída, exit, estado git | o ambiente MIGRATION_* deixa de valer (D-2); nenhuma mensagem de biblioteca ausente (BR-1) |
| S-379 | novo: um work de fix publicado e uma cópia Docker falsa; down <work> e bugfix down <work> [--accept-terms], bugfix down --help; cada um vai ao seu lado, usage exit 2/0 | I-917, I-918, I-1432 | P+M | saída, exit | M: down vira bugfix down e down é a cópia Docker (O-4); --accept-terms recusado como uso (BR-9) |
| S-380 | novo: works: nome inválido, feat/x, sem caminho, dois repos em branches diferentes, repo de custom/; bugfix publish <work>; recusas exit 2/1 sem mudar nada | I-832, I-834 a I-837, I-861 | P+M | saída, exit, estado git | textos do componente (BR-1); M aceita vários caminhos por work (Gap 1) |
| S-381 | novo: fix com dois repos dependentes, um sem prova e um remoto que não responde; bugfix plan <work>; ordem dos repos, linha de prova ausente e falha de leitura, nada escrito | I-843, I-845, I-1281, I-1282, I-1284, I-1293 | P | saída, exit, estado git | a ordem e o registro saem de .work/merges/.fixes para o log da publicação (G-11); prova pelas notas (O-5) |
| S-382 | novo: fix provado; em cada volta: arquivo sujo, changelog sem versão, alvo movido, branch remoto diferente, commit de developer, descida pendente, sem plano; bugfix publish; recusa exit 1 | I-864, I-865, I-867 a I-871 | P+M | saída, exit, estado git | arquivo sujo não recusa (publica --ref provado, BR-1); alvo movido pede nova prova contra a ponta (união) |
| S-383 | novo: remoto sem push atômico que recusa a tag e depois a aceita (um ref por vez: o destino primeiro, a tag na nova rodada, sem empurrar o destino de novo); remoto com hook que recusa o destino, a tag; repo sem remoto; bugfix publish; nada publicado nem marcado quando o destino é recusado, tags locais só após sucesso | I-880 a I-882, I-885, I-886, I-888 | P+M | saída, exit, estado git, config | textos do componente (BR-1); repo sem remoto depende de G-38 |
| S-384 | novo: fix publicado com falha no fechamento, depois rodado de novo, e outro run concorrente; bugfix publish duas vezes; trava recusa o 2º, retomada segue sem refazer, exit 0 | I-858, I-887, I-892, I-895, I-1424, I-1425 | P+M | saída, exit, estado git | M deixa de recusar a repetição (G-11, P); P deixa de gravar untested sem --untested (O-5) |
| S-385 | novo: TZ com dia diferente do UTC, fetch que falha, fix sem histórico comum, changelog ilegível; bugfix publish; data UTC, recusas exit 1, nada levado à raiz nem arquivo .gate- | I-859, I-874, I-877, I-891, I-898, I-1428 | P+M | saída, exit, estado git | M passa a UTC; o commit trazido do caminho do fix por publication --from (G-14, O-5); sem .gate- em P (O-5) |
| S-386 | novo: remoto sem main, remoto que não responde, clone com outros heads; open fix-main/x; recusa sem nada criado, só o branch do fix fica local | I-909, I-911, I-914 | P+M | saída, exit, estado git | textos do componente workbranch (BR-1); P apaga outros heads em todo open (M) |
| S-387 | novo: works: sem fix publicado, feat, sem ordem, trava tomada; qa adotado sem tag com descida pendente; bugfix down; recusas exit 1 e descida sem tag publicada | I-919 a I-922, I-924, I-928, I-929 | P+M | saída, exit, estado git | M: produção não desce por bugfix down (O-4); a ordem `--merge` da work nos dois lados (O-1, G-51); trava em P (D-9) |
| S-388 | novo: fix de main com conflito para qa, qa protegido mergeado por squash, upper movido; bugfix down; caminho de descida aberto com dono e push, squash aceito, opções de open recusadas | I-926, I-927, I-935 a I-937, I-1431, I-1433 | P+M | saída, exit, estado git, config | M leva a ponta de cima como P hoje não leva (O-6); M ganha dono e push na abertura (P) |
| S-389 | novo: caminho de descida resolvido: não aberto pelo comando, não enviado, sem o commit de cima, com commit de developer, lower movido, índice quebrado; bugfix down; recusa exit 1 | I-952 a I-957, I-964 | M | saída, exit, estado git | textos de publication down --into (BR-1); log da descida pelo G-11 |
| S-390 | novo: fix com registro de migração e conflito no passo; bugfix down e bugfix migration outcome; linha de migração no conflito, escrita do fluxo commitada no caminho e enviada pelos hooks | I-944, I-987, I-1008, I-1009, I-1321, I-1330 | M | saída, exit, estado git | nenhuma: dado dentro do work, push pelos hooks (perfil: data_root) |
| S-391 | novo: fix de qa com passo limpo e um passo adaptado que muda migration/; bugfix down até o fim; linha next:, ordem gasta no fim, migration/ fora do código do passo em M | I-950, I-971, I-1005 | P+M | saída, exit, estado git | next: manda prove e down --into (O-6); P exclui a pasta só com dado dentro do work |
| S-392 | novo: bugfix migration --help, sem subcomando, work inválido, programa do perfil ausente, fix fechado, sem caminho de fix; usage exit 0/2, recusas exit 1, descida segue sem o programa | I-976 a I-978, I-980, I-983, I-985, I-1292 | P+M | saída, exit | M: migration vira bugfix migration (O-5); o perfil nomeia o programa (BR-1) |
| S-393 | novo: scanner do perfil que falha (exit 2) com dado num repositório próprio; bugfix migration <work> record; linha attention e arquivos escritos sem commit, exit 0 | I-989 | P | saída, exit, estado git | — |
| S-394 | novo: qa --help, --at vazio, --x, dois repos, sem repo, repo ausente, pasta sem git, repo sem origin; usage exit 0/2 e recusas exit 1, nada criado | I-1012, I-1014 a I-1020 | P+M | saída, exit | M ganha o comando qa (G-33, D-10) |
| S-395 | novo: remoto sem qa, trava tomada, fetch que falha, qa criado por outro no meio, log ilegível; qa <repo> --create; recusas sem mudar nada, qa criado uma vez | I-1022, I-1023, I-1025, I-1028, I-1032, I-1035 | P+M | saída, exit, estado git | M deixa a adoção manual e usa qa --create (G-33) |
| S-396 | novo: work aberto em cada lado; push com HEAD em developer e config lida pelos hooks; recusa do push de base, chaves branch.<b>.* gravadas e lidas, git-flow do perfil | I-1086, I-1088, I-1091 | P+M | saída, exit, config | chaves aiwp.*/caw.* viram branch.<b>.* (Gap 8); o piso sem python sai (D-5) |
| S-397 | novo: docker falso que falha ao destruir um grupo; aiwp-stack.sh destroy-copies sem argumento e com <work>; usage exit 2, exit 1 quando um grupo fica | I-1103, I-1106 | P | saída, exit | nome do comando interno passa ao script do lado P (aiwp-stack.sh) |
| S-398 | `workspace/scripts/tests/git-flow/groups/custom.sh:test_custom_promote_main_no_atomic_push_resumes_halfway` | I-817, I-818, I-1189, I-1479 | P | saída, exit, estado git | as das decisões das linhas: BR-1 |
| S-399 | novo: um candidato de qa substituído por um fix de main (a versão dele tomada pelo fix), nunca lançado; promoção a main; conferir a seção final do changelog que nomeia o candidato substituído | I-1453 | P | saída, estado git | as das decisões das linhas: BR-3 |
| S-400 | novo: primeira produção com um developer que guarda, por um join, commits sem o código deles (topo no commit final, fora do qa de antes); promoção a main com o fechamento do ciclo; conferir o commit de fechamento do developer e a linha "a join holds its commits without their code" | I-763, I-764 | P | saída, exit, estado git | as das decisões das linhas: BR-1, BR-3 |
| S-401 | novo: clone de promoção a qa e outro a main, um comando da prova que falha rodado por `run`; conferir a linha `proof: a finding of the promotion: ...` e a de produção, e que nada se grava | I-1244 | M | saída, exit | as das decisões das linhas: D-10 |
| S-402 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_qa_fix_numbers_each_repo_from_its_qa` | I-846, I-855, I-873, I-1455, I-1483 | P | saída, exit, estado git | as das decisões das linhas: D-10, O-1, BR-3, BR-1 |
| S-403 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_main_fix_gives_qa_a_new_candidate_and_developer_its_descent` | I-873, I-963, I-1303, I-1455, I-1457 a I-1460, I-1484 | P | saída, exit, estado git | as das decisões das linhas: BR-3, BR-1, BR-4, O-6 |
| S-404 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_closed_cycle_squash_keeps_the_descent_tag_below` | I-938, I-1305, I-1458, I-1459, I-1466 | P | saída, exit, estado git | as das decisões das linhas: BR-1, D-9, BR-4, BR-3, O-6 |
| S-405 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_descent_tag_resumes_after_a_push_one_ref_at_a_time` | I-1457 | P | saída, exit, estado git | as das decisões das linhas: BR-3, O-6 |
| S-406 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_squash_by_hand_stays_pending_until_regularized` | I-827, I-927, I-1203, I-1298, I-1470 a I-1476, I-1480, I-1486 | P | saída, exit, estado git | as das decisões das linhas: D-9, BR-3, BR-4 |
| S-407 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_analyze_writes_the_way_down_package` | I-827, I-943, I-1299, I-1461, I-1469, I-1486 | P | saída, exit, estado git | as das decisões das linhas: BR-1, BR-4 |
| S-408 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_two_repos_joined_later_complete_on_a_rerun` | I-833, I-879, I-1426 | P | saída, exit, estado git, config | as das decisões das linhas: Gap 1, BR-3, D-10 |
| S-409 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_fix_done_lists_the_works_to_close_all_or_none` | I-970, I-971, I-1451, I-1468, I-1485 | P | saída, exit, estado git | as das decisões das linhas: BR-1, BR-4 |
| S-410 | `workspace/scripts/tests/git-flow/groups/bugfix.sh:test_bugfix_push_refs_one_by_one_stops_before_moving` | I-880 | P | saída, exit, estado git | as das decisões das linhas: BR-1 |
| S-411 | `tests/test-caw-work.sh:test_bugfix_main_with_a_candidate_in_qa` | I-873, I-900, I-902, I-941, I-960, I-963, I-965, I-1455, I-1457 a I-1459, I-1463, I-1464 | M | saída, exit, estado git, config | as das decisões das linhas: BR-3, O-6, BR-1 |
| S-412 | `tests/test-caw-work.sh:test_regularize_a_way_down_taken_by_another_route` | I-901, I-921, I-927, I-1470 a I-1476 | M | saída, exit, estado git | as das decisões das linhas: O-1, O-4, O-5, BR-1, BR-3, D-9 |
| S-413 | `tests/test-caw-work.sh:test_bugfix_main_protected_qa_squash_leaves_the_descent_tag` | I-927, I-964, I-967, I-1091, I-1203, I-1452, I-1457, I-1458, I-1464, I-1465, I-1468, I-1478, I-1480 | M | saída, exit, estado git | as das decisões das linhas: D-9, O-6, Gap 6 |
| S-414 | `tests/test-caw-work.sh:test_promote_main_names_the_candidates_a_fix_replaced` | I-698, I-873, I-903, I-1453, I-1459 | M | saída, exit, estado git | as das decisões das linhas: BR-3, D-10, O-6 |
| S-415 | novo: `open <branch> acme/billing-api globex/billing-api` numa work só; os caminhos `acme--billing-api` e `globex--billing-api`, cada um com a sua fonte registrada | nenhuma (AC-5) | P | saída, exit, estado git | nenhuma |
| S-416 | novo: work com o registro só nas chaves antigas (aiwp.*/caw.*); status, commit, push, open de novo, commit, commit com segredo, close --discard --start-over | I-145, I-272 | P+M | saída, exit, estado git, config | chaves branch.<b>.* (Gap 8, BR-8); em M o segredo passa a ser recusado (D-8) |

### 3.5 Decisões abertas

Cada decisão abaixo é uma diferença ou um defeito que nenhuma decisão do request cobre. O dono respondeu as seis em
2026-12-14 (step2), cada uma com a recomendação (a): as linhas que a citam seguem o que 3.2 escreve, e a matriz admite
a diferença com o nome `O-n`.

Defeitos que uma decisão já cobre, decididos aqui sem pergunta:

- O `push` de P que segue com `git -C ""` depois de `clone_path` falhar (`aiwp-cmds.sh:2698`): corrigido por BR-1; o
  componente recusa uma work que não acha (`workbranch.py:238-247`).
- `lib/flow-order.sh:45` rodando `<root>/scripts/git-flow.py`, ausente na raiz das ordens de M: corrigido por D-2; a
  pasta das ordens vem do perfil (`publication.orders`, G-10).
- As funções de mesmo nome e sentido diferente (`down_plan`, `put_back_move`, `cmd_down`): saem com as bibliotecas
  (`fora: BR-1`).
- O `close` simples de M que apaga a branch remota, e o de P que não apaga: Gap 6, o de M com o lease (G-6).
- Os defeitos de P nos caminhos de `up`, `deploy` e `playground` (I-1404, I-1405, I-1407) ficam como estão no
  `aiwp-stack.sh`, presos por cenários; corrigi-los é outra mudança (BR-4: o mesmo resultado de antes).
- `promote qa` sem nada a promover (I-1416): o de M (exit 1, ordem não gasta); P imprime `closing check: passed` sem
  verificação e gasta a ordem (G-10: nunca gasta numa publicação sem nada a fazer).
- main com commits nunca homologados (I-694): o de P (o `join` da primeira produção), que é a regra que a recusa de M
  cita (git-flow BR-31) (D-10).

#### O-1 As ordens e as travas do fluxo de M

Linhas: 21 (I-099, I-619, I-620, I-680, I-686, I-749, I-756, I-759, I-855, I-858, I-872, I-892, I-920, I-921, I-937,
I-972, I-1155, I-1199, I-1427, I-1436, I-1472).

O que difere: em `promote qa`, M marca a ordem como gasta mesmo quando a verificação de fechamento falha
(`tests/lib/flow.sh:1062-1064`), P só depois que ela passa (`aiwp-flow.sh:531-535`); o `down` de M antes da
publicação de `promote main` fecha o ciclo e gasta a ordem (I-1420); o `bugfix --version` de M roda sem ordem e sem
trava (I-855, I-858); em P `/merge` e `promote qa` dividem uma trava, em M nada exclui uma publicação de um
`/caw-merge` (I-1436).

Opções: (a) as regras de P nos dois lados: a ordem gasta só depois da verificação de fechamento (G-10, G-37), o
fechamento do ciclo só dentro de `promote main`, a versão de um fix feita sob ordem e trava, uma trava por
repositório que o merge também toma (G-11); (b) manter cada lado como está, a diferença vinda do perfil.

Recomendação: (a). D-10 pede a união das proteções; D-9 diz que a biblioteca não é mais estrita onde o script
funcionou, e aqui o de M não funcionou: gasta a ordem numa publicação que falhou e fecha um ciclo não publicado.

Decisão do dono (2026-12-14): (a).

Atualização (step4): o `bugfix --version` de M agora exige a ordem `/caw-bugfix --merge` do dono (I-855) e segue sem
trava (I-858); a ordem dos dois lados passou a nomear `merge` como alvo e a work do fix (G-51). A decisão não muda.

#### O-2 Os defeitos de saída de M

Linhas: 3 (I-639, I-1207, I-1417).

O que difere: as linhas `next:` e `is open already` de `promote --open` mandam rodar `promote <alvo> <work>` sem o
`<sha>` que o comando exige (`tests/lib/flow.sh:611`, `741`, exit 2); `flow_shown` imprime o caminho absoluto da raiz
de M (`lib/flow-merge.sh:26-28`).

Opções: (a) corrigir: a linha `next:` com o `<sha>`, o caminho relativo à raiz; (b) manter o texto antigo.

Recomendação: (a). Nenhum chamador depende do texto errado, e um caminho absoluto pessoal não deve sair numa saída
que vai para um relatório.

Decisão do dono (2026-12-14): (a).

#### O-3 O `merged` sem work de M

Linhas: 5 (I-463, I-466, I-467, I-472, I-1443).

O que difere: `merged` sem `<work>` em M faz um commit local no `developer` da raiz, que trava todo commit de
transição até o `/caw-merge` publicá-lo (I-1443); P sempre registra pela work.

Opções: (a) recusar como uso (exit 2): o merge registra sempre na work branch (D-10); (b) manter a forma sem work
com um layout de dados próprio.

Recomendação: (a). O `/caw-merge` já chama `merged <work>`; a forma sem work só deixa o estado que trava a raiz.

Decisão do dono (2026-12-14): (a).

#### O-4 O nome `down`

Linhas: 14 (I-008, I-010, I-346, I-595, I-597, I-598, I-916, I-918, I-920, I-972, I-975, I-1307, I-1432, I-1470).

O que difere: o `down` de P para a cópia Docker de um clone; o `down` de M é o caminho de descida de um fix e o
fechamento do ciclo; `migration` de M é um comando de topo, em P é `bugfix migration`. Um comando só não aceita os
dois sentidos (I-010).

Opções: (a) o `down` de P fica um comando de lado (`perfil commands.down` para `aiwp-stack.sh`) e a descida do fluxo
é `bugfix down` nos dois lados, `migration` vira `bugfix migration`; (b) o contrário: `down` é a descida nos dois
lados e a cópia Docker ganha outro nome (`stack down`).

Recomendação: (a). Muda só a linha de comando de M (as skills `/caw-bugfix` e a regra `git.md` mudam na troca,
`aiwp-cmds-switch`); a de P, usada por pessoas e pelos playgrounds, fica igual.

Decisão do dono (2026-12-14): (a).

#### O-5 A forma de `promote` e `bugfix`

Linhas: 75 (I-013, I-044, I-231, I-249, I-289, I-431, I-594, I-595, I-600, I-602, I-609 a I-611, I-615, I-625 a I-627,
I-633, I-651, I-652, I-670 a I-672, I-708, I-748, I-751, I-755, I-757, I-758, I-780, I-781, I-827, I-829 a I-831, I-840,
I-845, I-847 a I-850, I-852 a I-854, I-862, I-863, I-865, I-871, I-872, I-875, I-877, I-891, I-897, I-898, I-900, I-904,
I-905, I-919, I-975, I-1039, I-1045, I-1055, I-1124, I-1180, I-1227, I-1238, I-1254, I-1290, I-1291, I-1294, I-1420,
I-1424, I-1470, I-1471, I-1482).

O que difere: P promove por projeto, a partir dos repositórios de origem, por plumbing, num comando só, com
`--test`; M abre um clone de promoção (`promote <alvo> --open`), a sessão completa o commit de versão ali (as
traduções, I-1182), prova pelo `run`, e publica com `promote <alvo> <work> <sha>` da raiz. O `bugfix` de P tem
`plan|publish|down|migration <work>`; o de M tem `bugfix <work> --version`, as tags digitadas e `down <work>`.

O componente decide parte da resposta: `publication.py` publica só um commit que já tem um passe gravado do mesmo
plano (`require_proof`, `publication.py:342-351`; `run_promote`, `541-565`), e as notas da prova ficam no repositório
que publica; e os hooks de um clone de trabalho recusam empurrar `developer`, `qa`, `main` e tags numa sessão
(`tests/lib/flow.sh:717`).

Opções:

- (a) Três chamadas nos dois lados, a publicação sempre no próprio repositório (P `projects/<repo>`, M a raiz):
  `promote <alvo> --open` (ordem, trava, o commit de versão pelo programa do lado: por plumbing em P; num caminho de
  release em M, onde a sessão completa e commita, `publication.session_commit`, G-44), `prove` (`publication prove`
  com o plano do lado, `--test` e `--untested` de P passando para cá) e `promote <alvo> <work|projeto> <sha>`
  (`publication promote --ref`, G-14; a verificação de fechamento, G-37; as requests movidas, G-42; a ordem gasta; em
  `main` o fechamento do ciclo no mesmo comando, G-40). `bugfix plan|publish|down|migration <work>` nos dois lados, o
  commit do fix trazido do seu caminho para o repositório (`--from`, G-14), as tags calculadas pelo programa de versão
  do lado e dadas à publicação (G-12).
- (b) A forma de P nos dois lados, um comando só, sem caminho de release: o commit de versão sempre por plumbing.
  M perde o que a sessão acrescenta ao commit de versão (I-1182), uma perda (BR-4).

Recomendação: (a). É a sequência que a publicação já exige (o commit de versão existe e é provado antes de ser
publicado, no repositório que publica), guarda o que M faz na versão, e cabe em P sem perda: a skill de P passa de
uma chamada para três, `--test` e `--untested` passam de `promote` para `prove`. Com (a), o `--version` de M vira
`bugfix plan`, e o `down <work>` de uma produção sai (o fechamento roda dentro de `promote main`, o que fecha I-1420).

Decisão do dono (2026-12-14): (a).

#### O-6 A descida de um fix

Linhas: 13 (I-894, I-926, I-950, I-951, I-967, I-1297, I-1457 a I-1462, I-1464).

O que difere: P leva cada passo da descida por um clone próprio e pelo gate, sem revisão
(`lib/flow-down.sh:258`), e carrega só o commit do fix (I-926); M leva o avanço rápido direto e os outros passos por um
clone de descida, o merge limpo publicado sem plano de prova e só o adaptado provado (`tests/lib/flow.sh:1850-1885`).

Opções: (a) a de M: `publication fix` desce no mesmo push atômico quando todo passo é limpo e nenhum modo de migração
pede um caminho; um passo que conflita ou pede um modo vai por um caminho de descida (G-18), provado, depois
`publication down --into --ref`; (b) a de P: cada passo separado, pelo gate e pela revisão, o fix publicado com
`--hold-down` (G-34).

Recomendação: (a). P perde o gate de um passo limpo e o "só o commit do fix", que não pesam: uma promoção ou outro
fix é recusado enquanto há descida pendente (`publication.py:517-523`; P `lib/flow-bugfix.sh:323-325`), então nada
alheio entra no passo.

Decisão do dono (2026-12-14): (a).

Atualização (step4): a premissa mudou depois da decisão. Nenhum lado revisa mais um passo da descida (I-1462), e um passo
agora pode criar uma versão: a nova candidata de qa, o título do changelog de developer e a tag de descida (I-1457 a
I-1460, I-1464). Esse passo não é mais só um avanço ou um merge de commits prontos. As linhas de 3.2 foram
escritas com "limpo" lido como sem conflito, sem modo de migração e sem versão própria.

Decisão do dono sobre a atualização (2026-12-22), nas suas palavras: "push unico, rc novo, mas em developer, sem
promote". Leitura: a descida que cria uma versão também vai no push único do fix; em `qa` o passo cria a nova candidata;
em `developer` entra só a descida, sem candidata e sem promote. O caminho de descida fica para o passo que conflita ou
pede um modo de migração. O step5 começa confirmando essa leitura com o dono e acertando por ela as linhas, os cenários
e os briefs (G-49, G-50) que citam O-6.

Confirmação do dono (2026-12-22, início do step5): a leitura acima está certa. As linhas, os cenários e os briefs de G-49
e G-50 ficam como estão.

#### Decisões do dono na construção do step4 (2026-12-22)

- O push de uma transição que falha num data root próprio (`custom/` do produto), I-1381: "Manter como hoje". O commit
  fica local, com uma linha de atenção, o comando segue e o próximo que escreve ali manda o que ficou. Na manutenção, a
  transição continua desfeita e recusada.
- `close` com o remoto que não responde, I-284: "Recusar sem remoto", dos dois lados. Nada é apagado.

#### Decisões do orquestrador na construção do step5 (2026-12-22)

Perguntas do agente da construção, cada uma decidida pelas decisões já tomadas (O-1, O-5, BR-1, BR-3, BR-4), sem
pergunta ao dono, que pode revertê-las:

- Q1, as três chamadas de P para um projeto de vários repositórios (O-5, I-642): `promote qa --open <projeto>...
  [--major <repo>]...` toma a ordem, uma trava por repositório, o fetch, o plano de release e um commit de versão por
  repositório, feito por plumbing e registrado como passo `version` no log de cada um; `prove <repo> <sha> --test
  <comando> | --untested`; `promote qa <projeto>...` publica o commit de versão registrado de cada repositório, na ordem
  do plano, depois do dry-run de todos. M fica `promote qa --open`, `prove <work> <sha>`, `promote qa <work> <sha>`.
- Q2, a identidade do plano de P: `prove` grava o plano como um arquivo feito só do comando
  (`.work/merges/<chave>/plans/<sha256>.sh`: o mesmo comando, o mesmo plano) e o registra no log, de onde a publicação o
  acha; nada é digitado de novo.
- Q3, as ordens: uma ponte em `lib/`, nomeada pelo `publication.orders` do perfil, converte o arquivo da sessão (linhas
  com tab, `.history/merge-orders/<tipo>/<sessão>`) em linhas JSON para `--order` e grava `promoted`/`fixed` de volta
  depois de `order spent:`; os hooks não mudam até a troca. Fora de uma sessão, como o programa `locks` do perfil
  decide, nenhum `--order`.
- Q4, a trava do merge (O-1, I-1436): o comando `gate` do perfil do produto roda sob `publication lock` da mesma pasta,
  e `/merge` e uma publicação se excluem; o `/caw-merge` de M toma a trava na troca (`aiwp-cmds-switch`).

O que a fatia 1 da construção (`promote qa`) fixou, dentro dessas decisões: o `--open` de M passa a exigir a ordem
(O-1); `prove` registra o passo `recorded` com o run `plan` ou `plan untested` (a publication não tem passo `plan`); a
data de M é UTC (D-10); a linha `next:` leva o `<sha>` (O-2); uma nova rodada reusa o commit de versão e a prova
aprovada que acha no log. S-168, S-170 e S-173 vão para a fatia 2 (também rodam `promote main`); os cenários novos
S-349 a S-375 de `promote qa` ficam fora da paridade até a primeira rodada no terminal do dono.

O que a fatia 2 (`promote main`) fixou: o fechamento do ciclo roda dentro de `promote main` (`--close`), e o `down
<work>` antigo de M vira rodar a publicação de novo; a ação `done` de P (main com tag, qa não fechado) vai por
`publication down`, que `promote --ref` recusa; o "main holds commits <mrc> lacks" de M vira o join (D-10); a prova de
documentos roda na publicação, por um programa só para os dois lados, e a prova nunca é reusada; `--lock` é dado no
`--open` e guardado para a publicação; a ordem antes do `--open` no ajudante `promote_to_qa` de M é uma troca da suíte
inteira, por O-1. O programa de pull request de cada lado (S-185, S-187, S-188): uma ponte de `lib/` na interface de
`publication --pull-request` que chama o programa que o perfil nomeia (`gh`, como `lib/flow-pr.sh` hoje), decidido pelo
orquestrador por BR-4.

A rota de pull request: `lib/pr_bridge.py`, a mesma para os dois lados, chama o programa de `caller.publication
.pull_request` (padrão `gh`, no lugar de `AIWP_GH`, BR-2); um pull request pendente sai 0, onde o comando antigo saía
1, e o título e o branch lateral são os da publication (BR-1). O CHANGELOG.md de um passo da descida: um merge driver no
`--merge-config` de cada lado, que chama o `down-changelog` do lado, como hoje os dois lados reconstroem o arquivo sem o
merge de texto do git; assim o passo que só conflita no CHANGELOG.md segue no push único do fix (O-6), decidido pelo
orquestrador por BR-1 e G-36.

O caminho de um passo da descida que conflita ou pede um modo de migração (S-005, S-388 a S-391), decidido pelo
orquestrador por O-4, O-5 e BR-2: o fechamento de uma produção que conflita abre o seu caminho por `promote main <work>`
de novo (o fechamento fica em `promote main`, O-4), e o de um fix por `bugfix down <work>` (O-5); o caminho de P é
provado por `prove <work do caminho> <sha> --test <cmd>`, como a versão (Q1); o pacote de análise fica em
`.work/way-down/<work>/<branch de baixo>/`, como hoje, pelo programa do campo `publication.fix.package` do perfil; o
plano das áreas de um passo de produção de M é o programa `plans.down-main` do perfil. Antes de um fix publicar, um
passo cujo registro de migração pede `already-fixed`, `mixed` ou `adapt` para e vai por um caminho, nunca desce como
merge.

Quem termina um fix cujo push levou a descida inteira, decidido pelo orquestrador por O-6 e O-1 (a): o próprio
`bugfix publish` (a ordem gasta no closing check da publicação, as works fechadas, "fix done"); `bugfix down <work>` só
abre e publica o caminho de um passo que conflita ou foi segurado pela migração. A chamada `down` antiga de M depois de
um fix limpo vira um `skip` com O-6 nos cenários.

A facade do produto (`workspace/scripts/guard_flow.py`, `flow_owned`) só deixa `aiwp-gate.sh` e `aiwp-flow.sh` moverem
os branches permanentes de `projects/`, e recusa o push de `publication.py` chamado por `aiwp-cmds.sh`. Decidido pelo
orquestrador, sem mudar `workspace/` (AC-9): na paridade, o workspace descartável da execução nova dá ao comando novo
o mesmo lugar que a facade dá hoje a `aiwp-flow.sh`, por uma entrada `changes` com esta decisão; a facade do produto
segue como está. Fica para `aiwp-cmds-switch`: a facade reconhece `aiwp-cmds.sh` (e a `publication.py` que ele chama)
no lugar de `aiwp-flow.sh`, a mesma proteção, nunca mais larga, junto com o `--profile` antes de `run` que o step4 já
deixou.

#### O que o step5 recebe do step4

- G-82, em `publication`.
- I-996: a admissão da matriz que cobre a falta do driver de merge `aiwp-migration` sai quando o step5 o puser.
- I-915: as duas admissões que cobrem o registro de migração que `open` de um fix ainda não escreve (S-020, S-066,
  S-208, S-268, S-333 e S-386) saem quando o step5 puser o ponto `after_open`.

### 3.6 Ordem da construção e riscos

A ordem segue a dependência: nada é chamado antes de o componente ter o que a linha precisa (BR-1).

| Step | O que toma | Linhas | Depende de |
| --- | --- | --- | --- |
| step3 | Os gaps de 3.3, um brief por gap, em `components/scripts/`, por agentes sem contexto; cada gap entra com os testes do componente e a página do seu guia (G-47 a G-52, achados depois, no step que os chama) | 435 | as respostas das decisões abertas que tocam o gap (O-1 em G-10 e G-11) |
| step4 | O `aiwp-cmds.sh` novo, em `components/scripts/aiwp-cmds/`: usage, perfil (`--profile`), despacho, a vida da work branch, os hooks, o push com a varredura de segredos, `run` pelo juiz de lugar, o índice, os commits de transição, `merged`, `step`, `drop`, `archive`, `repair`; os pontos do Gap 7; os comandos de um lado (`perfil commands`) e os scripts de lado (`aiwp-stack.sh`, `caw-publish.sh`); os dois perfis (`profiles/`); o runner da paridade e os cenários das linhas do step | 546 | G-1 a G-9 e os gaps de work branch e de índice achados; G-47, construído aqui |
| step5 | As publicações do fluxo sobre `components/scripts/publication`: `promote qa\|main`, `bugfix`, o caminho de descida, o fechamento do ciclo, a adoção de `qa`, a promoção direta, as tags, as ordens, as travas, a rota de pull request, o commit de versão, os registros de migração; os cenários das linhas do step | 462 | G-10 a G-14 e os gaps de publicação achados; G-48 a G-52, construídos aqui; O-1, O-4, O-5 respondidas; a leitura de O-6 confirmada; a branch `feat/publication-push-fallback` |
| step6 | A ausência da validação de termos de empresa no comando novo, provada com os dois perfis (BR-9), com a varredura de segredos mantida | 27 | step4 e step5 (ela vivia no push e nas publicações) |
| step7 | O resto no comando novo: o ambiente da sessão e o veredito do fluxo pelos componentes (BR-11), os locais inferidos (1.57) e as variáveis de ambiente (1.56) vindos do perfil; depois a matriz inteira no código final e a conferência do request `aiwp-cmds-switch` contra ela | 16 | step4 (o perfil e o nome do clone de G-2) |

O inventário foi lido em `e68aaf6b`; os scripts mudaram depois (o request `bugfix-flow` e o `maintenance-speed-part-2`),
e o step4 atualizou este plano só com essa diferença, até `a2d394f8` (3.1, "Atualização do step4"). As linhas que diziam
que o produto recusa um remoto sem push atômico (I-734, I-772, I-880, I-1189, I-1231) agora dizem que ele envia uma ref
por vez (I-1479); a função do componente está na branch `feat/publication-push-fallback`, que o step5 junta.

O que muda nos dois lados quando passarem a usar o comando novo (a retirada da validação de termos, a regra textual, as
cópias da manutenção, `tests/caw-guard.py`, as skills, regras, hooks e documentos) é o request `aiwp-cmds-switch`.

Riscos:

- Volume da paridade: 416 cenários, cada um rodado duas vezes (226 na paridade do step4; 190 fora dela, com o motivo:
  161 do step5, 7 do step6, 8 do step7 e 14 que não chamam o comando); o runner precisa de `--only` e de rodadas
  parciais gravadas (BR-6), e os cenários pesados do fluxo (os grupos de `test-git-flow.sh`) dominam o tempo. Mitigação:
  rodar por step, só os cenários das linhas do step.
- Normalização: shas, datas e caminhos temporários diferem entre as duas rodadas; uma normalização larga demais esconde
  regressão. Mitigação: normalizar só os padrões listados em 3.4 e comparar o resto byte a byte.
- O perfil no lugar do caminho do script (BR-2): quando os lados trocarem, todo chamador do `aiwp-cmds.sh` (skills,
  hooks, regras, docs dos dois lados) passa a dar o perfil, e um esquecido quebra em uso real. Fica com a troca
  (`aiwp-cmds-switch`), com uma busca pelos nomes antigos.
- O `run` da manutenção sem lista fechada (D-7): linhas que a lista de hoje recusa passam a rodar, `git commit
  --no-verify` e `git commit -n` entre elas. Quem as recusa numa sessão é o guard, que lê a linha de dentro do `run`;
  mas ele só a julga na pasta do clone quando `run` é a primeira palavra depois de `aiwp-cmds.sh`, e com `--profile`
  antes toma a pasta da sessão (`guard-bash.py`, `aiwp_run`). Fica com a troca (`aiwp-cmds-switch`): o guard passa a
  reconhecer a forma do comando novo.
- Registros abertos pelos comandos antigos (`aiwp.*`, `caw.*`): uma work aberta antes da troca precisa seguir (BR-8,
  G-8). Mitigação: cenários de retomada com registros antigos em step4.
- Mensagens: muitas linhas `difere` são só texto (o nome do comando, `custom/` ou `maintainers/`); a forma unificada
  depende do perfil (`usage`, `requests`) e cada texto novo precisa estar nomeado na matriz, ou a paridade falha por
  ruído.
- Os gaps são de agentes sem contexto: um gap mal entendido volta como retrabalho. Mitigação: cada brief tem as suas
  verificações de aceitação, e o step4 só começa com os gaps de work branch entregues.
- O `down` de nome duplo (O-4) e a forma de `promote` (O-5) mudam a linha de comando de um lado; as skills e regras que
  os citam mudam na troca (`aiwp-cmds-switch`).
