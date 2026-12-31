<!-- source: components/scripts/workbranch/README.md sha256:3395ecb274a623e4b4a24df96b5d54e05222981cbc406b3951e5d419d2dd0e0f -->

# workbranch

Uma branch de trabalho: uma branch de um repositório git em checkout num caminho dado como entrada, e tudo o que pode
acontecer com ela. O que pode acontecer com uma branch (o tipo, a base, o início, se um commit ou um push dela é
permitido) é a resposta de um programa do git flow dado como entrada, nunca uma regra deste pacote.

Como usar: [./docs/guide/workbranch.md](../../../../../components/scripts/docs/guide/workbranch.md).

## O que contém

A sua entrada, `./workbranch/workbranch.py`, a linha de comando que um chamador roda pelo caminho com um perfil, e atrás
dela um pacote Python, `workbranch`, um módulo por responsabilidade, cada um recebendo como parâmetros aquilo em que
trabalha. A entrada só lê a linha de comando: cada comando é um método de `Entry` (`./workbranch/entry.py`), vindo dos
módulos `entry_*`.

| Arquivo | Responsabilidade |
| --- | --- |
| `./workbranch/workbranch.py` | A entrada, só a linha de comando: as opções globais e os argumentos de cada comando lidos, o comando rodado num `Entry` com o perfil, `--help`, os exit codes |
| `./workbranch/usage.py` | O uso que o `--help` da entrada imprime, byte a byte |
| `./workbranch/profile.py` | O perfil: a disposição e os programas de um arquivo de perfil, lidos e conferidos, todo caminho resolvido |
| `./workbranch/entry_shared.py` | Os nomes que as partes da entrada compartilham: o caminho do script da entrada (o comando dos hooks), o padrão de um nome de trabalho, os tipos de trabalho que `merged` recusa, o texto de uma recusa |
| `./workbranch/entry.py` | `Entry`, uma execução da linha de comando: o perfil, a sessão, `--dry-run` e para onde vão as linhas; os comandos são os métodos, dos catorze mixins abaixo |
| `./workbranch/entry_works.py` | Os trabalhos e os seus caminhos (`<works>/<work>/<repository name>`), os nomes de um caminho e de um trabalho, o pedido que um trabalho registra, o nome de um pedido dado a um comando |
| `./workbranch/entry_data.py` | A raiz de dados do perfil e os commits de transição feitos nela, um commit feito do que `HEAD` contém com a mudança de outra sessão reposta por cima |
| `./workbranch/entry_own_clone.py` | Uma raiz de dados própria com remoto: toda transição num clone temporário desse remoto, um pedido escrito à mão levado para dentro, o checkout levado ao que foi enviado |
| `./workbranch/entry_open.py` | `open`, de um repositório ou de vários (`--repos`, em passos nomeados), os pontos de um comando e o que um open confere, instala e registra; um caminho que existe reaberto |
| `./workbranch/entry_start.py` | `start`, e o início ou o nascimento do pedido de `open --request`, conferido antes de qualquer caminho abrir |
| `./workbranch/entry_moves.py` | `repair`, `drop` e `archive`, e o caminho de branch de trabalho em que um movimento de uma raiz de dados guardada no repositório de trabalho é commitado |
| `./workbranch/entry_flow_paths.py` | Os caminhos que só o git flow abre: o caminho de uma descida (`open --by flow`) e um caminho de release (`open --release`) |
| `./workbranch/entry_status.py` | `status` e `stop-check` |
| `./workbranch/entry_paths.py` | `run`, `push`, `leave`, `record`, `language` e `hook`, nos caminhos de um trabalho |
| `./workbranch/entry_close.py` | `close`, `held`, `discard` (com o pedido devolvido) e `start-over` |
| `./workbranch/entry_merged.py` | `merged`, e os checks de um pedido antes de o seu merge ser registrado |
| `./workbranch/entry_index.py` | `index`, o programa de índice rodado na raiz de dados, os comandos que mudam os passos de um pedido commitados |
| `./workbranch/entry_release.py` | `release`: os movimentos dos pedidos que uma publicação alcançou, commitados, staged ou conferidos |
| `./workbranch/entry_steps.py` | `step start`, `step done` e `step range` |
| `./workbranch/__init__.py` | O pacote, os módulos e os programas que um chamador dá |
| `./workbranch/common.py` | Chamadas git, os erros e os seus exit codes, o argv de um programa dado como caminho ou lista, a chamada do programa do git flow |
| `./workbranch/record.py` | O registro de uma branch de trabalho, na própria configuração git do caminho (`branch.<name>.*`; `release.*` para um caminho de release, que não tem branch), com as chaves próprias do chamador, a adoção de um registro guardado sob outras chaves, e um registro que perdeu a base |
| `./workbranch/place.py` | O juiz de lugar: a que branch de trabalho uma pasta pertence, e se uma linha de comando fica nela e deixa o `.git` em paz |
| `./workbranch/containers.py` | O juiz do docker, para o juiz de lugar: um container, um build ou um serviço do compose que só alcança o caminho e o que o trabalho criou roda; o que o trabalho criou fica guardado num arquivo do `.git` do caminho, e por isso pode ser alterado e removido; qualquer outra coisa pergunta, com o motivo |
| `./workbranch/containers.json` | O que esse juiz conhece: os subcomandos, as opções deles e o que cada uma alcança, as chaves de um serviço do compose, os comandos que publicam. O que não está na lista pergunta |
| `./workbranch/kept_git.py` | Os hooks e a configuração do `.git` de um caminho, guardados antes de um container que pode escrever ali e devolvidos depois dele, com o que tinha mudado |
| `./workbranch/life.py` | O clone local de um caminho com os refs só do seu remoto; open, resume, status, close (com o tracking ref de uma branch apagada no repositório de origem), discard e start over; o open, status e close de um caminho de release |
| `./workbranch/hooks.py` | Os git hooks de um caminho de branch de trabalho e o que cada um faz |
| `./workbranch/hook_files.py` | O texto de cada hook de um caminho, e se o git o roda ali sem alteração |
| `./workbranch/leave.py` | O que não pode sair da máquina num push, ou num intervalo que um chamador dá |
| `./workbranch/push.py` | O push de uma branch de trabalho, nunca forçado, com os commits varridos por segredos uma vez: pelo hook `pre-push` quando o git o roda como foi escrito, senão aqui (o único push forçado do componente é a exclusão de uma branch de trabalho sob um lease num sha conhecido, em `life.py`) |
| `./workbranch/run.py` | Um comando rodado num caminho de branch de trabalho através de um registro de execução; um `git merge` ali mantido sob a proteção do índice, um que para completado pela resolução do chamador quando recebeu uma mensagem; uma linha de docker rodada com o que ela cria guardado e o `.git` devolvido se um container o alterou |
| `./workbranch/link.py` | O pedido que uma pasta de trabalho registra |
| `./workbranch/inbranch.py` | Um movimento do índice de uma raiz de dados guardada no repositório de trabalho, feito como commit de um caminho de branch de trabalho: conferido pelo `shape` do programa de índice antes de `HEAD` se mover, commitado por caminho; e o fim de um merge parado só nos arquivos de itens indexados, decidido pelos caminhos do índice, com as linhas que dizem cada item mantido |
| `./workbranch/transition.py` | O commit de transição: o seu contrato (a docstring) e todo nome que os chamadores usam, dos seis módulos abaixo ("Bibliotecas"). O commit de um movimento de um índice de pedidos e o seu push; as cópias de uma raiz de dados que os checks leem (uma que mantém os tracking refs, para a visão em andamento); o commit dos passos de um pedido feito do que HEAD contém, com o arquivo do pedido quando a lista de passos é definida, e assim o commit de um release, só os movimentos, com a mudança de outra sessão em outra entrada deixada no disco; o push primeiro de um que uma execução parada deixou sem enviar; os dois commits de um pedido escrito à mão e movido, um push; os commits que uma pessoa fez numa raiz de dados própria, sobre os quais uma transição se apoia; ali, o commit que fica local quando o push falha, e o que `open --request` envia deles; feito num clone temporário, um push que falha é desfeito e recusado |
| `./workbranch/data_root.py` | Onde uma raiz de dados está no seu repositório, os caminhos sob ela, o programa de índice rodado nela e as cópias dela que um check lê (`remote_copy`; `view_copy`, que mantém os tracking refs, para a visão em andamento) |
| `./workbranch/work_tree.py` | A árvore de trabalho em torno de uma operação: o que o git status mostra, o estado logo antes, os caminhos que escreveu, os checks do repositório antes de um commit e o rollback só desses caminhos, nunca com `git reset --hard` |
| `./workbranch/one_commit.py` | Um commit de transição feito sobre uma base e não enviado: o `Move` que uma operação preenche, o commit só dos caminhos que escreveu, conferido pelo `shape` do programa de índice, as varreduras de segredos do que carrega, o seu desfazer, a costura de teste |
| `./workbranch/upstream.py` | A branch remota de uma transição: o fetch, o push de um commit pelo sha, nunca forçado; os commits à frente dela, enviados antes ou usados como base; onde uma transição de uma raiz de dados própria é feita; o que um push que falha deixa |
| `./workbranch/commit_move.py` | `commit`: um commit de transição feito na branch remota como um fetch a leu e enviado, ou na ponta de uma branch e deixado ao chamador (`on='head'`), em passos nomeados |
| `./workbranch/from_head.py` | `commit_from_head`: um commit de transição construído do que `HEAD` contém, dos passos de um pedido ou dos movimentos de um release, e a árvore de trabalho que segue o novo `HEAD`, com a mudança de outra sessão mantida por cima |
| `./workbranch/requests.py` | Os movimentos dos pedidos: o contrato do programa de índice para eles (a docstring) e todo nome dos cinco módulos abaixo ("Bibliotecas"). Os checks e movimentos dos pedidos de uma raiz de dados (um início, o nascimento de um pedido em andamento, uma devolução, um drop, um reparo), o README do arquivo, o arquivamento dos pedidos e planos num status final, os movimentos dos pedidos que uma publicação alcançou (um release) e o registro de um merge, com a linha que nomeia o seu trabalho e se este trabalho entregou um pedido |
| `./workbranch/request_forms.py` | Os status dos pedidos, o nome e o arquivo de um item, os caminhos do seu arquivo e coleção a partir dos caminhos do índice, o título de um rascunho, a linha que um start over escreve no arquivo de um pedido |
| `./workbranch/request_checks.py` | Os checks de cada movimento de um pedido, lidos numa cópia da raiz de dados do remoto (um início, com a visão em andamento, uma devolução, um drop, um reparo, o nascimento de um pedido em andamento), e as respostas do programa de índice que eles leem |
| `./workbranch/request_moves.py` | As operações dos commits de transição de um pedido e os seus formatos, o README do arquivo, os títulos que nomeiam uma transição e o formato de um commit deixado sem enviar |
| `./workbranch/request_merge.py` | O registro de um merge, como transição ou como commit da própria branch de trabalho, a linha que nomeia o trabalho e se este trabalho entregou um pedido |
| `./workbranch/request_batch.py` | O arquivamento dos pedidos e planos num status final, e o release: os movimentos dos pedidos que uma publicação alcançou, commitados ou staged num caminho de release |
| `./workbranch/steps.py` | Os passos de um pedido com vários passos: os checks de um início de passo, o merge da base, o registro de um passo, os comandos de índice que mudam os passos (o commit deles), o intervalo da sua revisão |
| `./workbranch/settings.py` | Uma configuração `language` levada de um arquivo de settings para um caminho de branch de trabalho |
| `./workbranch/points.py` | Os programas que um perfil nomeia em pontos fixos de um comando (`after_open`, `before_close`, `status`): o argv e a execução; as linhas de comando shell dos pontos de teste de um commit de transição (`test_points`) |
| `./workbranch/driver.py` | O merge driver do índice quando o programa de índice é dado como argv: a configuração num caminho, o check dos índices que um merge mudou |
| `./workbranch/tests/` | Os testes ([./workbranch/tests/README.md](tests/README.md)) |

## Bibliotecas

O commit de transição e os movimentos dos pedidos são cada um um conjunto de módulos pequenos atrás de um módulo que
mantém todo nome que os chamadores usam: `transition` e `requests`, cujas docstrings são os contratos. Cada módulo
recebe como parâmetros aquilo em que trabalha, importa só os módulos abaixo dele, nunca a entrada, e a sua docstring diz
o que faz e como usá-lo sozinho, com um exemplo.

| Módulo | O que faz | Funções principais |
| --- | --- | --- |
| `data_root` | Onde uma raiz de dados está no seu repositório, os caminhos sob ela, o programa de índice rodado nela, as cópias dela que um check lê | `locate`, `prefix_of`, `under`, `index_files`, `has_index`, `index_run`, `item_in`, `remote_copy`, `view_copy` |
| `work_tree` | A árvore de trabalho em torno de uma operação: o status, o estado antes, os caminhos escritos, os checks do repositório, o rollback | `status_map`, `Before`, `written`, `own_paths`, `repo_problems`, `head_moved`, `rollback`, `restore`, `left_lines` |
| `one_commit` | Um commit de transição sobre uma base, não enviado: o movimento que uma operação preenche, o commit conferido por `shape`, as varreduras de segredos, o desfazer, a costura de teste | `Move`, `Written`, `refusal`, `shape_problems`, `edited_shape`, `push_scan_problems`, `MARKER`, `MOMENTS` |
| `upstream` | A branch remota: o fetch e o push por sha, os commits à frente dela, onde uma transição é feita, o que um push que falha deixa | `fetch`, `unreachable`, `ahead_commits`, `pending_problems`, `publish_pending`, `Held`, `stand`, `Stand`, `failed_push`, `kept_line`, `refused_push` |
| `commit_move` | Um commit de transição feito na branch remota e enviado, ou na ponta de uma branch (`on='head'`) | `commit` |
| `from_head` | Um commit de transição construído do que `HEAD` contém, e a árvore de trabalho que o segue | `commit_from_head`, `moved_files`, `advance`, `follow` |
| `transition` | O contrato de um commit de transição, e os nomes dos seis módulos acima | todos os acima |
| `request_forms` | Os status dos pedidos, os nomes, arquivos e caminhos de um item, o título de um rascunho, a linha de um start over | `Statuses`, `item_form`, `is_path`, `file_templates`, `request_at`, `in_repo`, `collection_of`, `draft_title`, `awaits_discarded_line`, `add_discarded_line` |
| `request_checks` | Os checks de cada movimento de um pedido numa cópia da raiz de dados do remoto, e as respostas do programa de índice que eles leem | `show`, `steps_left`, `start_problems`, `in_progress_refusal`, `put_back_problems`, `drop_problems`, `repair_problems`, `birth_problems` |
| `request_moves` | As operações dos commits de transição de um pedido e os formatos; os títulos e o formato de um commit deixado sem enviar | `move_operation`, `repair_operation`, `birth_operation`, `drop_operation`, `drop_dry_run`, `write_readmes`, `pending_shape`, `TITLES` |
| `request_merge` | O registro de um merge, como transição ou como commit da branch de trabalho | `merged_operation`, `merged_in_branch`, `merged_by_work`, `work_line` |
| `request_batch` | O arquivamento, e os movimentos dos pedidos que uma publicação alcançou, commitados ou staged | `archive_operation`, `reached`, `release_operation`, `stage_release` |
| `requests` | O contrato do programa de índice para os pedidos, e os nomes dos cinco módulos acima | todos os acima |

Para usar um sozinho, ponha a pasta acima de `./workbranch/` no `sys.path` e importe o módulo: só os módulos de que
precisa são carregados, e nada roda no import. Uma função chama o git e os programas que recebe como faz sob a entrada:

```python
import shutil
import sys

sys.path.insert(0, '/opt/scripts')  # the folder that holds ./workbranch/
from workbranch.data_root import locate, remote_copy
from workbranch.request_checks import start_problems
from workbranch.request_forms import Statuses

statuses = Statuses.of({'requests': 'requests', 'to_do': 'to-do', 'doing': 'doing', 'delivered': 'dev'})
top, rel = locate('/srv/acme', 'data')
where = 'origin/developer'
options = {'repo': top, 'data_rel': rel, 'where': where, 'run_command': 'workbranch.py open', 'statuses': statuses}
tmp, copy = remote_copy(top, where, rel, 'data')
try:
    if copy is None:
        print(f'{where} has no data root')
    else:
        for line in start_problems('/opt/index.py', copy, 'billing-api', **options):
            print('refused:', line)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
```

Um módulo levanta `common.Refused` e `common.Usage` onde a entrada sai com `1` e `2`.

### As bibliotecas da entrada

Os comandos da entrada são os métodos de `entry.Entry`, construído de um `profile.Profile`, da sessão (`None`: um
terminal) e de `--dry-run`. Os métodos compartilham o estado de uma execução (as linhas que diz, a última linha que
`open` retém, o clone temporário de uma raiz de dados própria enquanto um faz as vezes dela), então cada
responsabilidade é uma classe mixin num módulo próprio, com os métodos movidos para lá como eram, e `Entry` as compõe;
`usage`, `profile` e `entry_shared` ficam sozinhos. Um mixin importa só `entry_shared` e os módulos das tabelas acima,
nunca `entry` nem outro mixin: chama os métodos dos outros por `self`.

| Módulo | O que faz | Nomes principais |
| --- | --- | --- |
| `usage` | O uso que o `--help` imprime, byte a byte | `HELP` |
| `profile` | O arquivo de perfil lido e conferido, todo caminho resolvido | `Profile` (`program`, `requests_layout`, `readme_text`, `locked`), `PROFILE_KEYS`, `PROGRAMS` |
| `entry_shared` | Os nomes que as partes da entrada compartilham: o script da entrada, o padrão de um nome de trabalho, os tipos de trabalho que `merged` recusa, o texto de uma recusa | `ENTRY`, `NAME`, `MERGE_REFUSED`, `RELEASE_HEAD`, `shown` |
| `entry` | Uma execução da linha de comando, composta dos mixins abaixo | `Entry` (`say`, `warn`, `say_lines`, `saying`) |
| `entry_works` | Os trabalhos, os caminhos e nomes, o pedido que um trabalho registra, o nome de um pedido dado a um comando | `Works`: `work_folder`, `work_paths`, `work_path`, `works`, `path_in`, `path_name`, `request_of`, `request_name`, `given_request` |
| `entry_data` | A raiz de dados e os commits de transição feitos nela | `DataRoot`: `data_top`, `branch_copy`, `data_branch`, `data_remote`, `transition`, `transition_from_head`, `committed`, `show` |
| `entry_own_clone` | O clone temporário do remoto de uma raiz de dados própria, e um pedido escrito à mão levado para dentro | `OwnClone`: `own_clone`, `by_hand`, `carry`, `follow_checkout`, `next_open` |
| `entry_open` | `open` (um repositório, ou `--repos` em passos nomeados), os pontos, e o que um open confere, instala e registra | `Open`: `open`, `open_several`, `check_repo`, `check_branch`, `reopen`, `point`, `hook_command`, `send` |
| `entry_start` | `start`, e o início ou o nascimento do pedido de `open --request` | `Start`: `start`, `start_request`, `own_open_move`, `start_checked`, `start_first`, `start_own`, `born_own` |
| `entry_moves` | `repair`, `drop`, `archive`, e o caminho de branch de trabalho em que um movimento é commitado | `Moves`: `repair`, `drop`, `archive`, `operation_path`, `move_in_path`, `branch_move`; `item_slug` |
| `entry_flow_paths` | O caminho de uma descida e um caminho de release | `FlowPaths`: `open_way_down`, `open_release`, `way_down`, `carry_merge` |
| `entry_status` | `status` e `stop-check` | `Status`: `status`, `survey`, `path_states`, `release_line`, `stop_check` |
| `entry_paths` | `run`, `push`, `leave`, `record`, `language` e `hook` | `PathCommands`: `run`, `push`, `push_path`, `leave`, `record`, `language`, `hook` |
| `entry_close` | `close`, `held`, `discard` e `start-over` | `Close`: `close`, `held`, `discard`, `put_back`, `start_over` |
| `entry_merged` | `merged`, e os checks de um pedido antes de o seu merge ser registrado | `Merged`: `merged`, `judged_sha`, `steps_refused`, `delivered_status`, `path_index` |
| `entry_index` | `index`, o programa de índice rodado na raiz de dados | `Index`: `index`, `fetch_view`, `index_steps`, `index_works`, `session_names`; `index_command_at` |
| `entry_release` | `release`: os movimentos dos pedidos que uma publicação alcançou | `Release`: `release`, `release_commit`, `release_stage`, `release_check` |
| `entry_steps` | `step start`, `step done` e `step range` | `Steps`: `step`, `step_start`, `step_done`, `step_range`, `reset_steps` |

Para usá-los sozinhos, construa o perfil e a entry, depois chame um método; um comando recebe os campos que
`workbranch.py` lhe dá, como um `argparse.Namespace`, e devolve o exit code. `repair`, `merged`, `drop`, `archive` e
`release` sem `--stage` nem `--check` rodam dentro de `entry.own_clone()`, como a entrada os roda:

```python
import argparse
import sys

sys.path.insert(0, '/opt/scripts')  # the folder that holds ./workbranch/
from workbranch import common
from workbranch.entry import Entry
from workbranch.profile import Profile

entry = Entry(Profile('/srv/acme/flow.json'), session=None, dry_run=True)
try:
    for work, path in entry.works():
        print(work, entry.relative(path))
    code = entry.close(argparse.Namespace(work='invoice-total'))
    with entry.own_clone():
        code = entry.drop(argparse.Namespace(name='invoice-total', reason='superseded', substitute=None, work=None))
except common.Refused as error:
    print(error)
    code = common.EXIT_REFUSED
```

## Os movimentos do índice

Um movimento do índice de pedidos e planos (um início, o nascimento de um pedido em andamento, uma devolução, um drop,
um arquivamento, um reparo, um merge registrado, um registro de passo, os passos definidos, um start over, os movimentos
de um release) nunca é um commit na branch base de um checkout em que uma pessoa ou outra sessão trabalha:

- uma raiz de dados guardada no repositório de trabalho (`in: work`): o movimento é um commit de uma branch de trabalho,
  conferido pelo `shape` do programa de índice antes de `HEAD` se mover e enviado depois da varredura de segredos. O
  início e o nascimento (`open --request`, `open --request --new`) são o primeiro commit da branch nova, com os checks
  feitos na base do remoto antes de qualquer coisa ser criada, numa cópia que mantém os tracking refs da raiz, para a
  visão em andamento do programa de índice recusar um pedido que outra branch de trabalho mantém em andamento (a recusa
  do movimento ali, que nomeia a branch); a devolução (`discard`) é commitada na branch do trabalho antes de a pasta ir,
  com uma linha de atenção quando a base mantém o pedido em andamento; drop, archive e repair vão no trabalho informado
  (`--work`) ou num aberto para eles; `merged` na branch do trabalho, com o corpo nomeando o trabalho, nada commitado
  quando a base mantém o pedido entregue por outro trabalho. A raiz e a sua branch base nunca se movem. Um arquivo do
  movimento com mudanças não commitadas nesse caminho recusa, nomeando-o como `the clone <path>` e o comando a rodar de
  novo. Um merge da base que para só nos arquivos de itens indexados (`step start`, ou um `git merge -m <message>` dado a
  `run`) é completado pelos caminhos do índice, cada item mantido onde o índice mesclado o nomeia, uma linha `resolved:`
  cada.
- uma raiz de dados num repositório próprio (`in: own`) com remoto: o movimento é feito num clone temporário desse
  remoto, na branch como o remoto a tem, varrido por segredos e enviado dali. Nada do checkout vai junto: nem um commit
  que o remoto não tem, nunca enviado por um movimento, nem uma mudança não commitada (de outra sessão, um `index.json`
  incluído), que nunca para um movimento. A única exceção é um pedido que uma pessoa escreveu à mão: o arquivo e a
  entrada dele sozinhos vão primeiro, num commit próprio, `chore(requests): add <name>`. Depois o checkout recebe um
  fast-forward quando nada nele está sem commit; senão fica como estava, `HEAD` e arquivos, com uma linha de atenção
  (`holds commits its remote lacks`, ou `could not fast-forward to the pushed commit (changes not committed in
  <files>)`). Um remoto que não pode ser buscado, um segredo, ou um push que ele recusa recusam o comando e não mudam
  nada. Um pedido que o checkout contém só num commit que o remoto não tem é recusado, nomeando o push.
  `open --request` confere o início, com a visão em andamento, e varre um rascunho `--new` por segredos antes de qualquer
  caminho abrir; `merged` diz quando outro trabalho entregou o pedido, e commita sozinho antes um arquivo editado à mão
  em to do; um `release` pega os commits do checkout nos arquivos dos pedidos que move; `index next`, `eligible` e
  `status` fazem fetch do remoto primeiro, com uma linha de atenção quando não conseguem. Sem remoto, o movimento é um
  commit da branch do checkout feito do que `HEAD` contém; a mudança de outra sessão não commitada nunca o para e fica
  por cima (um `index.json` mesclado e nomeado, o arquivo de um item movido movido com a edição). `open --request` numa
  raiz de dados que não é um repositório git recusa antes de qualquer caminho abrir.
- o rascunho de `open --request <name> --new <draft>`, seja qual for a raiz de dados: um arquivo sob a pasta `requests/`
  ao lado da pasta de trabalhos; qualquer outro caminho é recusado antes de qualquer coisa ser criada.

O detalhe: [./docs/guide/workbranch.md](../../../../../components/scripts/docs/guide/workbranch.md), "The moves of the
index".

## Ainda não atendido

O que as regras de [./docs/architecture.md](../../../../../components/scripts/docs/architecture.md) e
[./docs/components.md](../../../../../components/scripts/docs/components.md) pedem e este componente ainda não faz: nada.
