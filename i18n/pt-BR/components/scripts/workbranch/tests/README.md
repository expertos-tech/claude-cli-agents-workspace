<!-- source: components/scripts/workbranch/tests/README.md sha256:b5a2221d03ad0bc2aebf14316369d05e7f247c57363d4dd75342ad178699973c -->

# Testes do workbranch

Os testes do `./workbranch/`: um `test_<module>.py` por módulo, rodados pelo runner abaixo em repositórios
descartáveis com um origin bare, só com dados inventados (`billing-api`).

| Arquivo | O que é |
| --- | --- |
| `./workbranch/tests/test-workbranch.sh` | O runner: copia o pacote para uma pasta própria na pasta que recebe (`--tmp <folder>`, obrigatória, fora da pasta dos componentes) e roda os testes a partir dessa cópia, de modo que um módulo que acha um lugar pela própria pasta falha; todo repositório também vai para lá (`TMPDIR`), e a pasta é removida no fim. Com `--real`, os componentes reais desta pasta fazem o papel dos programas, no lugar dos stand-ins |
| `./workbranch/tests/test-real-components.sh` | A prova com os componentes reais: o runner com `--real`, todos os cenários uma vez com `./flow/`, `./shell-line/`, `./run-record/` e `./index/` |
| `./workbranch/tests/helpers.py` | As fixtures: o import do pacote, os programas fornecidos (os stand-ins, ou os componentes com `--real`), a configuração dada ao índice, os repositórios descartáveis |
| `./workbranch/tests/entry_support.py` | O que os testes da entrada e o `test_moves.py` compartilham: o caminho da entrada, os padrões do perfil, as classes base que montam um repositório raiz com a sua raiz de dados e um perfil para cada teste a partir dos repositórios que o `helpers.py` empresta (`EntryCase`; `OwnRoot`, `SafeCase` e `OwnCase` sobre ela) e os checks que vários deles fazem. Não tem teste, e o nome o mantém fora da descoberta |
| `./workbranch/tests/fixtures/` | `flow-table.json`, a tabela a que o launcher do fluxo é ligado com `--real` (o fluxo do stand-in); `index-config.json`, a configuração do índice, fornecida nos dois modos; `containers-cases.json`, as linhas de docker e de compose com o motivo pelo qual cada uma pergunta (nenhum: ela roda), e o que o docker dos testes diz que existe |
| `./workbranch/tests/test_*.py` | Os testes de um módulo cada (`test_transition.py` para `transition.py`, `test_requests.py` para `requests.py`, `test_push.py` para `push.py` e `hook_files.py`, `test_driver.py` para `driver.py` e o argv de um programa, `test_containers.py` para `containers.py`, `kept_git.py` e as linhas de docker de `run.py`, sobre um docker que responde a partir de uma tabela), `test_entry_*.py` para a entrada, rodada pelo caminho com um perfil, `test_entry_safe_*.py` para o que a entrada não pode perder, publicar ou esconder do trabalho de alguém (ambos listados abaixo), `test_inbranch.py` para `inbranch.py` (um movimento como commit de uma branch de trabalho, um merge parado completado pelos caminhos do índice), `test_moves.py` para onde a entrada commita cada movimento do índice (uma branch de trabalho, um clone temporário do remoto de uma raiz de dados) e o que a visão em andamento recusa ali, através de um programa de índice próprio que faz as vezes do chamador (`CALLER_INDEX`), `test_helpers.py` para as fixtures, `test_runner.py` para o runner (um comando git solto de uma execução não alcança repositório algum, um runner parado por um sinal encerra os testes primeiro), e `test_standins.py`, que confere que os stand-ins respondem às chamadas do pacote como os componentes reais |
| `./workbranch/tests/standins/` | Os programas que o pacote recebe, encenados para os testes ([./workbranch/tests/standins/README.md](standins/README.md)) |

## Os testes da entrada

Um módulo por área, cada classe com o nome pelo qual o `--only` do runner a seleciona (`-k <class>`):

| Arquivo | O que cobre | Classes |
| --- | --- | --- |
| `test_entry_life.py` | A vida de um trabalho: `--help`, os erros de uso e o perfil; open, status, os hooks, push, close e os seus dry runs; retido; os checks de leave num intervalo; status: o dono de cada caminho, `--json`, stop-check | `UsageTest`, `LifeTest`, `HeldTest`, `LeaveRangeTest`, `StatusOwnerTest` |
| `test_entry_open.py` | Os opens: um caminho que existe (reaberto ou recusado), o caminho de descida que o git flow abre (`open --by flow`), o nome de um caminho sob as bases do perfil, o `work_name` do perfil | `ReopenTest`, `WayDownTest`, `BasesTest`, `WorkNameTest` |
| `test_entry_several.py` | Um trabalho de vários repositórios (`open --repos`): cada repositório conferido antes de qualquer criação, os comandos agindo em cada caminho | `SeveralTest` |
| `test_entry_programs.py` | O que a entrada roda: record e os `record_keys` do perfil, run e `run --level` pelo registro de execução, os `test_points`, `locks` e `points` do perfil | `RecordCommandTest`, `RunTest`, `RunLevelTest`, `TestPointsTest`, `LocksTest`, `PointsTest` |
| `test_entry_requests.py` | Os movimentos dos pedidos: `open --request`, merged, discard, drop e index numa raiz de dados dentro do repositório de trabalho; start, repair, drop e archive numa raiz de dados própria | `RequestsTest`, `StartTest`, `RepairTest`, `DropTest`, `ArchiveTest` |
| `test_entry_data_root.py` | Uma raiz de dados num repositório próprio: os commits de transição sem push quando não há remoto, um pedido escrito à mão varrido e commitado sozinho antes de se mover | `OwnDataRootTest`, `HandRequestTest` |
| `test_entry_merged.py` | merged, numa raiz de dados dentro do repositório de trabalho e numa própria | `MergedTest`, `MergedOwnTest` |
| `test_entry_release.py` | release (os pedidos que uma publicação alcançou, movidos para um status de lançado) e `open --release` (um caminho de release) | `ReleaseTest`, `ReleasePathTest` |
| `test_entry_index.py` | Os comandos de índice: index status, index next, eligible e status buscando antes uma raiz de dados própria, os registros de passo (`index set --step`, `set steps=`, `steps-reset`) | `IndexStatusTest`, `ViewFetchTest`, `IndexStepsTest` |
| `test_entry_steps.py` | Os passos: step start, done e range, merged esperando o último passo; ao lado, as duas classes cujos perfis usam as suas palavras (`StepsTest.WORDS`): a branch de uma raiz de dados própria, os programas dados como listas | `StepsTest`, `OwnBranchTest`, `ProgramArgvTest` |
| `test_entry_safe_own.py` | Com uma raiz de dados própria: um discard cujo pedido não consegue voltar, as mudanças de outra sessão, um `open --request` recusado antes de qualquer caminho abrir, o primeiro índice de uma branch, o que um drop imprime e o README que escreve, um pedido escrito à mão e o seu movimento num push só | `DiscardRequestTest`, `OtherSessionTest`, `OpenRefusedFirstTest`, `FirstIndexTest`, `DropSaysTest`, `TwoCommitsTest`, `DropReadmeTest` |
| `test_entry_safe_push.py` | O que é enviado: cada commit de transição varrido antes, commits que uma pessoa fez e não enviou, um remoto que não pode ser lido ou que recusa o push | `PushScanTest`, `HandCommitsTest`, `FailedPushTest` |
| `test_entry_safe_paths.py` | Os caminhos e as respostas: a base de um open (um repositório ou vários, um registro que a perdeu), run em linhas que o juiz de lugar tomou por uma saída, uma pasta de trabalho sem caminho, a linha do agente de um commit, os exit codes e o que cada resposta nomeia | `BaseTest`, `ReposBaseTest`, `LostBaseTest`, `RunPlaceTest`, `EmptyWorkTest`, `AgentTest`, `AnswersTest`, `MarkerTest` |

Como rodá-los: [./docs/guide/workbranch.md](../../../../../../components/scripts/docs/guide/workbranch.md).
