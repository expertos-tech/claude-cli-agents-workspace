<!-- source: components/scripts/aiwp-cmds/README.md sha256:759fb94b9460721e483717caf11585630f7b6b52e2a2f745af1d21679dd9d6cb -->

# aiwp-cmds

O comando de branch de trabalho: uma linha de comando sobre os componentes desta pasta, a mesma para todo layout. Ele
abre, roda, faz push, fecha e registra branches de trabalho, inicia e descarta pedidos e consulta o índice de pedidos e
planos.

- Ele lê a linha de comando e despacha. O que um componente cobre é do componente, chamado pelo caminho: a branch de
  trabalho, o registro, os hooks e os commits de transição são do [workbranch](../workbranch/README.md).
- O que difere entre dois chamadores é um fato do perfil informado (`--profile`): onde estão os trabalhos, se o
  repositório é a raiz ou é informado, onde vivem os pedidos, quais programas respondem. Nada pergunta quem é o
  chamador.
- Um comando que só um lado tem (as cópias Docker dele, o gate, o publish) é um programa que o perfil nomeia.
- Todo lugar vem do perfil, e cada script de um lado recebe os seus lugares como opções que o perfil dá: rodado de
  qualquer pasta, trabalha no que o perfil dá. Da própria pasta, um arquivo acha só o próprio código. Do ambiente da
  sessão ele lê só as variáveis que o perfil nomeia (`caller.session_env`, `agent_env`, `locks`).
- A sessão de uma chamada vem do [session-env](../session-env/README.md), pelo caminho dele na pasta de componentes do
  perfil (`caller.scripts`): o seu `query --id-env` lê o id na variável que `caller.session_env` nomeia
  (`aiwp-cmds.sh`, `lib/order_bridge.py`, `lib/release.py`), e o seu `query --env --program` diz se há uma sessão
  rodando, com a variável e o programa dos `locks` do perfil (`lib/order_bridge.py`). O comando não tem regra própria
  de sessão.

O produto o roda por `scripts/aiwp-cmds.sh` de uma instalação, e a manutenção do repositório que contém esta pasta, por
`bash scripts/caw-work.sh`, ambos com `AIWP_COMPONENTS` nomeando a pasta de componentes.

Como rodar: [./docs/guide/aiwp-cmds.md](../../../../../components/scripts/docs/guide/aiwp-cmds.md).

## O que contém

| Arquivo | O que é |
| --- | --- |
| `./aiwp-cmds/aiwp-cmds.sh` | A entrada |
| `./aiwp-cmds/usage.txt` | O uso, com os blocos que um fato do perfil liga |
| `./aiwp-cmds/lib/caller.py` | Lê os campos `caller` do perfil: lugares, repositórios, comandos de um lado, uso |
| `./aiwp-cmds/lib/flow_bridge.py` | O programa do git flow de um lado, `check-push` respondido pelo [flow](../flow/README.md) |
| `./aiwp-cmds/lib/index_bridge.py` | O programa de índice de um lado, nos termos que o `workbranch` pergunta |
| `./aiwp-cmds/lib/names_bridge.py`, `scan_bridge.py`, `points.py` | Os nomes de sessão, a varredura de segredos e os pontos de um lado |
| `./aiwp-cmds/lib/side-common.sh`, `side_facts.py` | O que os três scripts abaixo compartilham: mensagens, limites de tempo, os lugares do perfil |
| `./aiwp-cmds/aiwp-stack.sh`, `lib/stack-*.sh` | Cópias Docker, playgrounds, o deploy e o rollback de uma stack final |
| `./aiwp-cmds/aiwp-notes.sh` | As linhas de estado depois de um open |
| `./aiwp-cmds/caw-publish.sh`, `lib/publish-parts.sh` | O que uma mudança num repositório de ferramentas publica nesta máquina |
| `./aiwp-cmds/lib/release.py`, `order_bridge.py`, `pr_bridge.py` | As publicações, por [publication](../publication/README.md), as ordens da pessoa numa sessão dadas a ele e o pull request de uma branch protegida; `release.py` é só a linha de comando das publicações, o que cada uma faz está nos módulos ao lado ("Bibliotecas") |
| `./aiwp-cmds/lib/release_*.py`, `promote_*.py`, `fix_*.py`, `down_*.py`, `adoption.py` | As bibliotecas das publicações, cada uma usável sozinha ("Bibliotecas") |
| `./aiwp-cmds/lib/direct.py` | A promoção direta de `developer` para `main` dos repositórios de um tipo (o `custom/` do produto), numa chamada: o despacho, o plano, os commits de versão e a publicação deles (`promote main <target>...`) |
| `./aiwp-cmds/lib/fix_record.py` | O registro de um fix sem caminho, a descida que uma adoção de `qa` deixa pendente, que o `bugfix down <work>` desce |
| `./aiwp-cmds/aiwp-version.sh`, `caw-version.sh`, `caw-plan-qa.sh`, `caw-plan-main.sh`, `caw-plan-fix-qa.sh`, `caw-plan-fix-main.sh`, `caw-plan-down-fix.sh`, `caw-plan-down-main.sh` | O commit de versão de cada lado (de `qa` e de `main`, o join de uma primeira produção, a árvore de um fechamento de ciclo, um fix) e os planos de prova da manutenção, entre eles um passo de descida resolvido no seu caminho (de um fix: as validações; do fechamento de uma produção: com as provas das áreas dos arquivos adaptados) |
| `./aiwp-cmds/lib/down_version.py` | A versão de cada passo da descida de um fix e o merge driver de um changelog, para os dois lados, pelo `flow-bugfix.py` do lado |
| `./aiwp-cmds/aiwp-migration.sh` | Os registros de migração de um fix, para os dois lados, pelo `flow-migration.py` do lado e a sua biblioteca: no open, na versão, depois de publicado, em cada passo da descida e no fim, e `bugfix migration` |
| `./aiwp-cmds/aiwp-documents.sh` | A prova de documentos de uma produção, para os dois lados: o lugar e as referências dos documentos, depois o padrão deles |
| `./aiwp-cmds/profiles/<name>.json` | Os dois perfis: `product` e `maintenance` |
| `./aiwp-cmds/tests/` | Os testes unitários (`test_command_*.py`, o apoio `command_support.py` e `scratch.py`) e `test-side-scripts.sh`, os scripts de um lado com stubs |

## Bibliotecas

Todo módulo Python de `./aiwp-cmds/lib/` é uma biblioteca usável sozinha, entre eles os bridges e programas. Um programa
(`--help`) roda pelo caminho; uma biblioteca não roda nada no import. Cada um recebe como parâmetros aquilo em que
trabalha: o perfil (`caller.Profile`) e, para as publicações, o contexto de uma chamada, `ctx`. A sua docstring diz o
que faz e como usá-lo sozinho, com um exemplo.

| Módulo | O que faz | Funções principais |
| --- | --- | --- |
| `caller` | Os campos `caller` do perfil: lugares, repositórios, os comandos de um lado, o uso | `Profile`, `settings`, `repositories`, `usage_text`, `Usage`, `Refused` |
| `flow_bridge` | O programa do git flow de um lado, `check-push` respondido pelo [flow](../flow/README.md) (um programa) | `main` |
| `index_bridge` | O programa de índice de um lado, nos termos que o `workbranch` pergunta (um programa) | `Bridge`, `entries_of`, `shape` |
| `names_bridge`, `scan_bridge`, `points` | Os nomes de sessão, a varredura de segredos de um intervalo e os pontos de um lado (programas) | `main`, `words_of` |
| `side_facts` | Os fatos de um perfil de que os scripts de um lado precisam (um programa) | `settings`, `final`, `base_of` |
| `order_bridge` | As ordens da pessoa numa sessão dadas a publication como o arquivo de ordem, gasto quando ele diz | `check`, `run`, `spent`, `session_env` |
| `pr_bridge` | O pull request de uma branch protegida, pelo programa que o perfil nomeia (um programa) | `main`, `body` |
| `fix_record` | O registro de um fix sem caminho, a descida que uma adoção de `qa` deixa pendente | `record`, `read`, `folder` |
| `down_version` | A versão de cada passo da descida de um fix e o merge driver de um changelog (um programa) | `down`, `driver`, `step` |
| `direct` | A promoção direta de `developer` para `main` dos repositórios de um tipo | `is_direct`, `promote`, `listing`, `no_qa` |
| `release_basics` | `Exit` e `refuse`, uma chamada git, a execução de um programa, o fetch, a ponta de uma branch do remoto, a data pelo relógio do perfil (`caller.publication.date`) | `git`, `rev`, `shows`, `captured`, `refuse`, `fetch`, `remote_tip`, `today`, `repo_word` |
| `release_context` | O contexto de uma chamada: o perfil, a seção de publicação, os argvs dos programas que roda, a pasta de locks, os logs e o arquivo de fluxo de um repositório, a rota de uma branch protegida, o check da ordem | `CallContext`, `lock_folder` |
| `release_log` | Os logs de uma publicação como as promoções os leem: o commit de versão registrado, a prova de um commit, um pass no ciclo ainda aberto, o commit que um pull request levou | `read_log`, `logged`, `version_logged`, `main_version_logged`, `version_under`, `built_on`, `proven`, `merged_ref`, `passed_in_cycle`, `proof_target` |
| `release_plans` | O plano de uma prova (um arquivo de um comando `--test`, ou o programa do perfil), as linhas de um plano de release, as linhas `key=value` do programa de versão | `write_plan`, `plan_program`, `plan_rows`, `plan_commands`, `version_lines` |
| `release_programs` | O que uma publicação recebe para um repositório: o programa de fechamento, merge drivers, programa de descida, série carregada; a prova de documentos e os comandos de lockfile | `close_program`, `merge_config`, `down_program`, `fix_merge_config`, `carried_series`, `documents`, `lock_commands` |
| `release_steps` | Uma publicação rodada com a ordem da sessão, a recusa a meio caminho de um dry run, a parada em pull requests abertos, os pedidos movidos | `publish_step`, `resumes`, `left_pending`, `release_requests`, `index_in` |
| `release_closing` | O check de fechamento depois de publicado, como os comandos de hoje fecham uma | `promotion_closing`, `flow_closing`, `production_closing`, `session_closing` |
| `fix_work` | O fix de um trabalho: caminhos e repositórios, o lock de merge da sua branch, o que decidiu e o log, as tags | `fix_paths`, `fix_state`, `fix_keep`, `fix_log`, `fix_tags`, `own_commits`, `recorded_fix` |
| `fix_migration` | Os registros de migração de um fix em cada ponto do `bugfix`, que nunca o param | `migration_point`, `migration_argv`, `HOLD` |
| `down_paths` | Os caminhos de uma descida: o passo em que uma publicação parou, os passos esperando, um caminho aberto e provado | `waiting_steps`, `way_down_paths`, `conflict_in`, `open_path`, `path_entry`, `path_prove` |
| `down_steps` | A descida de um fix publicado passo a passo, o fix concluído; `bugfix analyze`, `migration`, `regularize` | `run_down`, `down_repo`, `way_down_rest`, `fix_done`, `bugfix_analyze`, `bugfix_regularize` |
| `promote_program` | `promote qa`, `prove` e `--plan` onde a versão é por `program`: os repositórios, o plano de release, os commits de versão, a prova e a publicação | `program_open`, `program_prove`, `program_publish`, `program_listing`, `program_plan`, `program_repos` |
| `promote_main` | `promote main` onde a versão é por `program`: os commits de versão de main, depois cada um publicado com o fechamento do seu ciclo, uma função por passo | `program_open_main`, `program_publish_main`, `production_rows`, `production_dry_runs`, `production_requests` |
| `promote_session` | `promote qa\|main` e `prove` onde a versão é por `session`: o caminho de release, a prova, a publicação | `session_open`, `session_prove`, `session_publish`, `release_entry` |
| `release_fix` | Os fixes feitos dentro de uma promoção, sobre o seu commit de versão: o caminho de release de um repositório dado (`--fix`), o que eles precisam conter (o changelog, nenhuma raiz de dados), o commit que uma promoção publica | `fix_open`, `fix_ready`, `standing`, `changelog_entries`, `data_root_untouched`, `resumed_fixes` |
| `github_release` | A release que uma produção deixa no GitHub, uma por tag final de uma série que o perfil nomeia, com as notas sendo as seções do changelog daquela publicação; nunca uma recusa | `releases`, `notes`, `previous_final`, `changelog_of` |
| `fix_publication` | As peças da publicação de um fix: a versão, a prova, se está publicado, a varredura de segredos, o argv do `fix` de publication | `fix_version_line`, `fix_prove`, `fix_tagged`, `scan_leaving`, `fix_words`, `published_point` |
| `fix_publish` | `bugfix plan`, `bugfix publish` e `bugfix down`, por `program` e por `session` | `program_fix_plan`, `program_fix_publish`, `session_fix_plan`, `session_fix_publish`, `bugfix_down` |
| `adoption` | `qa <repo>`: a adoção de `qa`, e a descida que deixa pendente registrada como um fix sem caminho | `adopt`, `adoption_down` |
| `release` | A entrada das publicações: a linha de comando, o despacho, os exit codes; `Context`, a chamada com a execução dessa mesma chamada sob os locks (`under_locks`); os poucos nomes que `direct` tira dele (`captured`, `refuse`, `publish_step`...), importados pelo nome | `main`, `promote`, `prove`, `bugfix`, `Context` |

As bibliotecas de shell, carregadas com source e nunca rodadas: `side-common.sh` (o que os scripts de um lado
compartilham), `stack-*.sh` (as partes de `aiwp-stack.sh`) e `publish-parts.sh` (de `caw-publish.sh`).

Os módulos das publicações, de `release_basics` a `adoption`, importam só os módulos acima deles na tabela, nunca
`release.py`. Para usar um sozinho, ponha `./aiwp-cmds/lib/` no `sys.path` e importe-o; uma função imprime, roda o git e
os programas do perfil, e recusa (`release_basics.Exit`, o motivo dito) como faz sob a entrada:

```python
import sys

sys.path.insert(0, '/opt/scripts/aiwp-cmds/lib')
import caller
import release_closing
import release_context
import release_log

ctx = release_context.CallContext(caller.Profile('/srv/ws/profile.json'), '', False, True)
try:
    src = '/srv/ws/projects/billing-api'
    proof = release_log.proven(ctx.log(src, 'qa'), 'c0ffee0123456789c0ffee0123456789c0ffee01')
    missing = release_closing.flow_closing(ctx, [('projects/billing-api', src)], ('qa', 'developer'), True)
finally:
    ctx.close()
```

Uma função que pega os locks dos repositórios (`program_open`, `program_publish_main`, `session_publish`,
`program_fix_publish`, `bugfix_down`, `adopt` com `--create`...) roda essa mesma chamada de `release.py` de novo sob
eles (`Context.under_locks`), então precisa de `release.Context`; feito com `held` true, uma chamada já sob os locks,
roda onde está. `release_context.CallContext` serve a toda função que não pega lock.

## Não feito aqui

- `down`, `migration` e `regularize` agora são formas de `bugfix` (`bugfix down`, `bugfix migration`,
  `bugfix regularize`): cada um diz isso, exit `2`.
- `--dry-run` dos scripts de um lado (`aiwp-stack.sh`, `aiwp-notes.sh`, `caw-publish.sh`): a entrada o recusa para os
  comandos que os chamam.
- O merge driver dos registros de migração num caminho novo (`merge.aiwp-migration`), que vem com essas publicações.
- O índice é o que cada lado tem hoje (`caller.programs.index`), atrás de `index_bridge.py`: o componente
  [index](../index/README.md) não lê os dados desses índices.
- `caw-publish.sh` tira o workspace instalado da variável que o seu `--installed-env` nomeia quando definida, senão de
  `--installed` (`~/` a pasta home), e o programa de uma instalação de teste da variável de `--test-install-env`:
  lugares dados por uma variável, como faz o comando atual da manutenção.
- Os planos da prova da manutenção (`caw-plan-*.sh`) rodam `scripts/check.sh` e `scripts/proofs.py` do worktree que
  recebem, e `caw-plan-main.sh` nomeia as séries `vm` e `v`: um plano é um executável (`caller.publication.plans`), que
  não recebe opções.
- Os nomes da cadeia do fluxo (`developer`, `qa`, `main`) são a gramática das publicações (`promote qa|main`, `bugfix`,
  `deploy developer|main`, as branches inferiores de um fix de `main`), a cadeia de `caller.publication.flow`.
