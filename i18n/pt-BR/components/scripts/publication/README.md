<!-- source: components/scripts/publication/README.md sha256:fd45a5d77eb648e14601a3463e50dcb94ee6a679f51dc7f2287207742a06dffb -->

# publication

A publicação de um git flow: move uma cadeia de branches num remoto (`developer → qa → main`, os nomes são uma entrada)
com as tags de versão, e nunca reescreve o que está publicado.

- Uma promoção move uma branch para a ponta da branch abaixo, um fast-forward, com a tag (`v1.2.0-rc.1` em `qa`,
  `v1.2.0` em `main`, os templates são uma entrada), branch e tag num push atômico.
- Um fix move uma branch acima da primeira para um commit construído sobre a ponta dela, com a tag, e o desce para toda
  branch abaixo (um fast-forward, ou um merge commit feito de objetos git), tudo no mesmo push atômico. Uma descida que
  conflita fica pendente, com os comandos para a pessoa resolvê-la.
- Enquanto uma descida está pendente (uma branch tem commits que a branch abaixo não tem), um fix e uma promoção são
  recusados.
- Um fix que recebe a sua branch de trabalho (`fix --branch <work branch>`, nunca uma branch da cadeia nem uma tag) a
  apaga no remoto depois de publicado (depois do push, ou depois do merge do pull request), por um push simples da
  exclusão, só quando o alvo remoto contém o commit publicado; o check de fechamento confere que ela sumiu. Sem isso,
  como antes.
- Um fix, e uma descida que uma pessoa resolveu (`down --into`), cujo `--ref` carrega o trabalho de outra branch
  (commits de uma branch abaixo do alvo que o alvo não tem) é recusado antes de a ordem ser conferida e antes de
  qualquer coisa se mover.
- A versão vem do changelog no commit publicado: o primeiro título de versão, nunca uma seção `Unreleased` com entradas,
  e nunca uma versão que não seja mais nova que a última lançada.
- Só um commit cuja prova planejada passou e foi registrada é publicado: o plano, um programa dado como entrada, roda
  num worktree temporário do commit contra a ponta sobre a qual será publicado, e o resultado é registrado no commit num
  notes ref. Um plano que deixa um arquivo rastreado do worktree alterado falha. Uma prova não rodada
  (`prove --untested`) é registrada como `untested`, nunca um pass: uma publicação só a aceita quando também recebe
  `--untested`, e diz isso.
- Nunca um push forçado: quando um seria necessário, para, diz por quê e imprime o comando para a pessoa rodar.
- Um check de fechamento, só de leitura, diz o que ainda falta depois de uma publicação (um commit fora de uma branch,
  uma tag ausente ou em outro lugar, uma descida pendente, uma branch ainda no remoto, uma mudança sem commit); toda
  publicação termina com ele, e um que falha faz o comando sair com 1, sem nada desfeito.
- Um lock por repositório (`--lock <folder>`, uma pasta feita com `mkdir`), que outro programa também pega pelo comando
  `lock`: uma execução é recusada enquanto um processo vivo o tem, e o lock de um processo que se foi é tomado.
- Um log da execução (`--log <file>`), uma linha por passo, para o mesmo comando retomar uma execução parada depois do
  push e antes da tag (um fix também quando o push nunca chegou ao log), e uma descida acha o seu fix com a branch do
  fix já apagada.
- As tags do chamador (`--tag <name>`, repetível): várias séries numa publicação, cada uma conferida aqui e no remoto
  antes de qualquer coisa se mover, uma tag que o remoto já tem naquele commit fica fora do push; cada uma feita com a
  mensagem de uma linha do chamador (`--tag-message <name>=<text>`), ou com o nome como mensagem.
- O commit de versão do chamador (`promote --ref <sha>`): um commit sobre a ponta remota da branch abaixo, assunto
  `chore(release): <tags>`; a branch abaixo e o alvo se movem para ele junto com as tags, num push atômico, o que o
  remoto já tem fica de fora; `--from <path>` o busca antes num caminho de branch de trabalho. Os fixes feitos sobre ele
  antes da publicação, numa linha: `<sha>` o último deles, provado, com uma linha `fix: ...` cada. Na primeira produção
  de uma última branch que tem commits que o candidato não tem: o commit de versão pode ser construído sobre um join das
  duas pontas remotas com a árvore do candidato (`join: ...`, uma primeira produção), publicado como qualquer commit de
  versão. Um candidato que a branch abaixo ultrapassou (`promote --to <last> --ref <sha>`, `<sha>` no histórico da
  branch abaixo e contendo a última branch, ou um commit sobre ele, o commit de versão da produção): só a última branch
  se move para ele com as tags, a branch abaixo mantém os commits depois do candidato (`kept: ...`); um commit de versão
  desce pelo close merge de `--close`, ou fica pendente (`way down left: ...`).
- A ordem de uma pessoa (`--order <file>`): uma publicação roda só quando o arquivo tem uma ordem do seu tipo e alvo,
  nova o bastante e não gasta, e a gasta só depois do push e de um check de fechamento passado; `order-check` responde a
  mesma pergunta e não escreve nada. `--order-target <word>` (repetível) aceita um alvo que não é branch no lugar dele
  (`merge`, uma ordem para todo comando de um fix), e `--order-work <name>` recusa uma ordem que nomeia outro trabalho;
  com qualquer um, a ordem mais nova do tipo é a julgada, então uma ordem mais nova de outro alvo recusa.

- Uma branch protegida (`--pull-request <program>`): o commit vai para uma branch lateral e o programa abre um pull
  request, nada publicado nem marcado com tag; o mesmo comando rodado de novo depois do merge (um squash merge também)
  marca o que foi integrado, publica o resto num push atômico (com a descida de um merge commit) e apaga as branches
  laterais; uma descida ou um fechamento para uma branch protegida abaixo vai por um pull request próprio, esperado e
  concluído do mesmo jeito, exceto num fix: o --on e os passos acima da branch protegida são publicados num novo push
  atômico, e a branch protegida e as abaixo dela são retidas, como com `--hold-down`, para um `down --pull-request`
  posterior, na primeira execução e na reexecução depois que o pull request do --on foi integrado; uma branch lateral
  já integrada de uma publicação anterior com outro `--ref` é recusada, com o comando que a completa.
- Os merge drivers do repositório (`--merge-config <file>`): os merges de uma descida e os merges que julgam um squash
  merge os aplicam, os attributes lidos do commit no qual se faz o merge; um driver que falha é um conflito. Com
  `--merge-attributes <file>`, as linhas `<pattern> merge=<name>` do chamador, cada nome um driver de `--merge-config`,
  são lidas por cima desses attributes, nunca escritas no repositório; uma linha de outro formato ou um nome sem driver
  é exit 2.
- As branches locais (`--follow-local`): depois do push, cada branch local publicada o segue (criada, ou um
  fast-forward); uma com commits que o remoto não tem, ou um movimento que falha, é uma linha de atenção, deixada como
  está.
- O fechamento de uma produção (`promote --to <last> --close [--close-program <program>]`): toda branch abaixo fecha, no
  mesmo push atômico, na nova ponta da branch logo acima dela (a logo abaixo da última, no commit final), por um
  fast-forward, um close commit cuja árvore o programa imprime, ou o merge de uma descida; uma branch mais abaixo cujos
  commits um join contém sem o código (a ponta um ancestral do final, não da branch acima como estava) ganha um close
  commit, com a árvore do programa ou a dela; os fixes que o final contém sobre o seu commit de
  versão são mesclados na ponta que o programa recebe, então nenhum se perde; um programa que falha para antes de
  qualquer push; uma branch cujo
  fechamento conflita fica para uma pessoa, o resto é publicado, exit 1; rodado de novo, `already closed`.
- Um repositório sem remoto (`"remote": null` no fluxo): as branches e tags locais são as publicadas, chamadas `local`;
  cada ref é movido pelo seu próprio `git update-ref`, uma branch com o valor antigo, uma tag só quando ausente, e
  quando um falha os já movidos são devolvidos, então nada é publicado; os mesmos checks e linhas.
- Uma branch que o remoto não tem (`adopt --branch <name> --at <rev>`): criada num commit que a branch acima contém, por
  um push simples de criação, depois lida de novo (movida por outra pessoa enquanto isso: recusada); já ali naquele
  commit, nada se move; em outro lugar, recusada.
- O fim de uma descida (`"descent": "down/{tag}"` no fluxo, opcional): uma descida para a branch mais baixa (`down`, e a
  descida de um fix no próprio push do fix) cria uma tag de descida anotada da versão que carrega (`--carries`, senão a
  tag de versão mais nova do commit que traz) no commit que essa branch recebe, no mesmo push; uma descida cujo pull
  request foi integrado por squash a cria no commit que a branch recebeu. Todo julgamento de uma descida passa então a
  contar que uma branch contém a de cima só por ancestralidade ou por essas tags de descida, nunca pelo conteúdo da
  branch: um squash merge sem tag de descida deixa a descida pendente. Uma tag de descida que um passo anterior criou
  num commit que a branch contém é mantida, nunca refeita, e uma tag de descida nunca é uma versão. Sem a chave, tudo
  como antes.
- A versão de cada passo de uma descida (`fix` ou `down` com `--down-program <program>`): depois do fast-forward ou
  merge de cada passo, o programa do chamador, informado das tags de versão que o passo carrega, dá as tags dele com as
  mensagens, uma árvore (o commit do passo refeito com ela) e linhas a imprimir; tudo isso vai no mesmo push atômico,
  conferido como qualquer tag, e com `descent` a tag de descida carrega a versão que o passo acima pegou. Um programa
  que falha recusa a publicação, nada enviado. As respostas são guardadas: uma reexecução de uma publicação parada no
  meio as tira do registro dela, e um passo que vai por pull request guarda a própria, então a reexecução depois do
  merge marca o commit que a branch recebeu; o programa nunca é perguntado duas vezes sobre um passo. Sem ele, tudo como
  antes.
- Uma descida que uma pessoa fez à mão (`regularize --upper <b> --lower <b>`): quando a branch inferior já contém as
  mudanças da superior (o merge delas dá a própria árvore), a tag de descida é criada na ponta dela e enviada sozinha;
  uma descida já feita não move nada; qualquer outra coisa é recusada, nomeando os arquivos que o merge mudaria.
- Um remoto que não aceita push atômico (mensagem do próprio git: o servidor não o anuncia): os mesmos refs vão um de
  cada vez, as branches primeiro, depois cada tag, cada um conferido no remoto antes do próximo, então uma tag nunca
  aponta para um commit fora da sua branch; as branches laterais de `--pull-request` e a exclusão delas também vão uma
  de cada vez. Uma reexecução do mesmo comando depois de uma parada lê o remoto como era antes, publica os mesmos refs
  (um merge que refaz é substituído pelo registrado), pula o que já está no remoto no sha certo e para, sem mover nada,
  quando um ref está lá em outro sha; depois termina como qualquer publicação (o log, o check de fechamento, a ordem).
  Um remoto que aceita push atômico é publicado num push atômico, como sempre.

Como rodar: [./docs/guide/publication.md](../../../../../components/scripts/docs/guide/publication.md).

## O que contém

A sua entrada, `./publication/publication.py`, a linha de comando que um chamador roda pelo caminho, e atrás dela um
pacote Python, `publication`, um módulo por responsabilidade ("Bibliotecas"). Só a biblioteca padrão.

| Arquivo | O que é |
| --- | --- |
| `./publication/publication.py` | A entrada: o uso (`--help`), o despacho de cada comando, as entradas de uma execução conferidas, os exit codes |
| `./publication/__init__.py` e os módulos ao lado | As bibliotecas, cada uma usável sozinha ("Bibliotecas") |
| `./publication/test-publication.sh` | Os testes: o runner, que constrói um repositório (`billing-api`) e o seu remoto bare uma vez, dentro da pasta que recebe (`--tmp`), e carrega os casos |
| `./publication/tests/helpers.sh` | Os helpers dos casos: os checks e as contagens, a execução da entrada, o mundo de cada caso devolvido pelo git |
| `./publication/tests/<group>.sh` | Os casos, um arquivo por grupo, carregados pelo runner em ordem |

## Bibliotecas

Cada módulo recebe como parâmetros aquilo em que trabalha (um repositório, um fluxo lido por `flow.load_flow()`, o
estado do remoto lido por `remote.remote_state()`, as opções de uma execução como um namespace com os nomes da linha de
comando) e importa só os módulos abaixo dele, nunca a entrada. A sua docstring diz o que faz e como usá-lo sozinho, com
um exemplo.

| Módulo | O que faz | Funções principais |
| --- | --- | --- |
| `common` | Os erros (`Refused`, exit 1; `Usage`, exit 2), chamadas git, chamadas de rede dentro de um limite de tempo | `git`, `git_network`, `network`, `resolve`, `ancestor`, `has_commit`, `ref_ok`, `absolute`, `attention` |
| `state` | O estado de uma execução que os módulos compartilham, cada dict vazio até uma execução o preencher | `HALFWAY`, `MESSAGES`, `ANSWERS`, `KNOWN` |
| `flow` | As entradas: o repositório e o arquivo de fluxo, a identidade de um plano, um template de tag preenchido | `load_flow`, `check_repo`, `plan_identity`, `tag_name` |
| `record` | O registro de uma publicação parada no meio, para o mesmo comando terminá-la | `halfway`, `load_record`, `save_record`, `drop_record`, `as_before` |
| `remote` | O que o remoto tem, lido com um `ls-remote`; um commit buscado de um caminho | `remote_state`, `read_remote`, `remote_refs`, `remote_objects`, `fetch_from` |
| `merges` | Merges feitos de objetos git, os merge drivers do chamador, um squash merge reconhecido, os objetos de um dry run | `merge`, `merge_tree`, `took`, `Quarantine`, `merge_config`, `merge_attributes` |
| `local_branches` | `--follow-local`: as branches e tags locais levadas ao que foi publicado | `follow_local`, `follow_branch`, `follow_tag`, `checked_out` |
| `lock` | Um lock por repositório que qualquer programa pode pegar, liberado não importa o que encerre a execução | `holding`, `take`, `release`, `run_lock` |
| `log` | O log dos passos de uma publicação, para uma execução parada no meio retomar | `log_read`, `log_append`, `logged`, `unfinished`, `run_log` |
| `order` | A ordem da pessoa de que uma publicação precisa, achada, conferida e gasta uma vez | `order_line`, `order_take`, `order_spend`, `check_order`, `run_order_check` |
| `tags` | As tags que um chamador dá, conferidas aqui e no remoto; objetos de tag anotada feitos sem ref | `caller_tags`, `make_tag`, `tag_message` |
| `descent` | As descidas: o que uma branch não tem da branch acima dela, tags de versão e de descida | `pending`, `held_down`, `is_version`, `is_descent`, `with_descents`, `carried_versions` |
| `versions` | A versão do changelog e a tag de uma publicação; um commit carregando o trabalho de outra branch recusado | `version_at`, `next_tag`, `tags_of`, `carried` |
| `proofs` | A prova de um commit: um plano rodado contra uma base, o resultado em git notes, exigido para publicar | `run_prove`, `records`, `require_proof`, `command` |
| `push` | Um push atômico, ou um ref de cada vez, cada um conferido, num remoto que não aceita push atômico | `push_specs`, `push_alone`, `one_ref_at_a_time`, `protected` |
| `waydown` | A descida pela cadeia: fast-forwards e merges, a versão de cada passo por um programa do chamador | `way_down`, `down_program`, `forced` |
| `publishing` | A publicação: atualizações e tags impressas e depois enviadas; um fluxo sem remoto move os refs locais | `publish`, `publish_local` |
| `sides` | As branches laterais de pull requests e as respostas guardadas para elas | `side_name`, `load_sides`, `kept_answers`, `foreign_sides` |
| `pull` | A rota de pull request de uma branch protegida, as branches laterais integradas e apagadas | `open_pull_requests`, `route_of`, `pull_requests`, `delete_sides` |
| `closing_check` | O que falta no remoto, nas branches locais e na árvore de trabalho depois de uma publicação | `closing_check`, `closing_report`, `closing`, `run_check` |
| `ending` | O fim de uma publicação: as últimas linhas e passos do log, uma execução retomada, uma que esperava concluída | `complete`, `finish`, `summary`, `steps`, `delete_work` |
| `close` | `promote --close`: as branches abaixo da última levadas ao commit que uma produção tem | `close_moves`, `closed_publish`, `close_only` |
| `promote`, `fix`, `down`, `adopt`, `regularize` | Um comando cada (`down` também `status`) | `run_promote`, `run_fix`, `run_down`, `run_status`, `run_adopt`, `run_regularize` |
| `arguments` | A linha de comando: o parser e os checks das opções de cada comando | `command_parser`, `check_args`, `parse_lock`, `parse_log`, `parse_order_check` |

Para usar um sozinho, ponha a pasta acima de `./publication/` no `sys.path` e importe o módulo: só os módulos de que
precisa são carregados, e nada roda no import. Uma função imprime, escreve e chama o git como faz sob a entrada:

```python
import sys

sys.path.insert(0, '/opt/scripts')  # the folder that holds ./publication/
from publication.descent import pending
from publication.flow import load_flow
from publication.lock import holding
from publication.remote import remote_state

flow = load_flow('/srv/acme', '/srv/acme-flow.json')
with holding([('/srv/locks/acme', '/srv/acme')], 'report acme', '', False):
    heads = remote_state('/srv/acme', flow, True, 120)['heads']
    for line in pending('/srv/acme', flow, heads):
        print('pending:', line)
```

Um módulo levanta `common.Refused` e `common.Usage` onde a entrada sai com `1` e `2`; os quatro dicts de `state` começam
vazios e uma execução da entrada os preenche, então um chamador que define um (uma mensagem de tag em `MESSAGES`) o
define para todo módulo.

## Ainda não atendido

O que as regras de [./docs/architecture.md](../../../../../components/scripts/docs/architecture.md) e
[./docs/components.md](../../../../../components/scripts/docs/components.md) pedem e este componente ainda não faz:

- Nada conhecido. Limites por desenho: as provas são registradas no notes ref do repositório informado e nunca enviadas,
  então uma prova registrada em outro clone não conta; as branches locais nunca são movidas a não ser com
  `--follow-local` e com um fluxo cujo remoto é null (caso contrário só o remoto, os remote-tracking refs e as tags
  locais que publicou); um merge limpo de uma descida não precisa de prova, só um merge que uma pessoa resolveu.
  Num remoto que não aceita push atômico, uma publicação não é tudo ou nada: é registrada em `publication-pending/` da
  pasta git do repositório até o último ref estar no remoto, e uma parada no meio deixa o remoto com os primeiros refs
  (as branches antes das tags) até o mesmo comando ser rodado de novo.
