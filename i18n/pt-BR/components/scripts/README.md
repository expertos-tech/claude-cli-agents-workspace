<!-- source: components/scripts/README.md sha256:7a92d3a3f2a271ab8025b8a5ae666e7f6f94788f48a163e8d469ea69014848c1 -->

# Scripts

Um conjunto de scripts que controlam o fluxo de qualquer ambiente agêntico: sessões de agentes de IA trabalhando em
repositórios git. Os scripts dizem o que uma mudança precisa, abrem e fecham branches de trabalho, julgam se um comando
roda no lugar certo, decidem o que pode sair da máquina e registram o que foi rodado.

Quem os usa os chama pelo caminho, com argumentos, e lê a saída deles; nunca os importa nem copia a lógica deles. Cada
script roda no repositório e nos caminhos que recebe, copiado para qualquer lugar.

**Em uso** pelos dois lados do repositório que contém esta pasta, através do comando de branch de trabalho `aiwp-cmds`,
cada um com `AIWP_COMPONENTS` nomeando esta pasta:

| Lado | Pasta que `AIWP_COMPONENTS` nomeia | Entrada |
| --- | --- | --- |
| O produto, numa instalação | `<installation>/scripts/components` | `scripts/aiwp-cmds.sh` |
| A manutenção | `<repository root>/components/scripts` | `bash scripts/caw-work.sh` |

Esta pasta segue as regras daquele repositório; ela não tem regras, branches, versões nem releases próprias. Uma mudança
aqui é uma mudança de produto lá: ela chega a toda instalação.

## Componentes

| Componente | Pasta | O que faz | Guia |
| --- | --- | --- | --- |
| change-control | [./change-control/](change-control/README.md) | O script central: o que uma mudança num repositório git precisa, só a partir do diff (checks, testes, dependentes, o que quebrou) | [./docs/guide/change-control.md](../../../../components/scripts/docs/guide/change-control.md) |
| execution-flow | [./execution-flow/](execution-flow/README.md) | A máquina de estados de uma skill: o próximo passo a partir do resultado do último, cada passo com o que ele autoriza, tentada primeiro e sem nunca parar o trabalho, e a lista fechada dos testes de uma mudança | [./docs/guide/execution-flow.md](../../../../components/scripts/docs/guide/execution-flow.md) |
| flow | [./flow/](flow/README.md) | O programa do git flow: a partir de uma tabela recebida como entrada, o tipo de uma branch, se ela pode ser criada, onde começa, se um commit ou um push é aceito | [./docs/guide/flow.md](../../../../components/scripts/docs/guide/flow.md) |
| flow-verdict | [./flow-verdict/](flow-verdict/README.md) | O veredito do fluxo sobre uma linha de comando git: se ela move uma branch permanente ou uma tag, permitido ou recusado com o motivo, para os tipos de repositório informados | [./docs/guide/flow-verdict.md](../../../../components/scripts/docs/guide/flow-verdict.md) |
| workbranch | [./workbranch/](workbranch/README.md) | Uma branch de trabalho: uma branch em checkout num caminho, com open, status, close, hooks, push, o que não pode sair, onde um comando roda | [./docs/guide/workbranch.md](../../../../components/scripts/docs/guide/workbranch.md) |
| session-env | [./session-env/](session-env/README.md) | O ambiente da sessão: um facade do git posto em primeiro no `PATH` de uma sessão, através do arquivo de ambiente que recebe, uma vez por arquivo, nunca no perfil do shell | [./docs/guide/session-env.md](../../../../components/scripts/docs/guide/session-env.md) |
| run-record | [./run-record/](run-record/README.md) | O registro de execução de um caminho: roda cada comando dado nele, registra o comando com o resultado e marca o caminho como registrado | [./docs/guide/run-record.md](../../../../components/scripts/docs/guide/run-record.md) |
| publication | [./publication/](publication/README.md) | A publicação de um git flow: promoções por uma cadeia de branches com as tags de versão, um fix e o seu caminho de descida, cada uma num push atômico (um ref por vez, cada um conferido, num remoto que não aceita), só um commit cuja prova planejada passou e foi registrada, nunca forçado | [./docs/guide/publication.md](../../../../components/scripts/docs/guide/publication.md) |
| shell-line | [./shell-line/](shell-line/README.md) | O leitor de linha de comando: cada comando de uma linha de shell, a pasta em que roda, cada caminho que toca e se alcança algo remoto; o parser do juiz de lugar do `workbranch` | [./docs/guide/shell-line.md](../../../../components/scripts/docs/guide/shell-line.md) |
| index | [./index/](index/README.md) | O índice de pedidos e planos com status: add, show, move, set, se um item pode começar, o check de formato de um commit de transição, o merge driver do arquivo de índice | [./docs/guide/index.md](../../../../components/scripts/docs/guide/index.md) |
| repo-marks | [./repo-marks/](repo-marks/README.md) | Pontos de retorno de uma pasta de repositórios git, guardados pelo git: mark, back, check, drop, list; um teste constrói os seus repositórios uma vez e os devolve à marca depois de cada caso | [./docs/guide/repo-marks.md](../../../../components/scripts/docs/guide/repo-marks.md) |
| aiwp-cmds | [./aiwp-cmds/](aiwp-cmds/README.md) | O comando de branch de trabalho: uma linha de comando sobre estes componentes, com um perfil por chamador, e os programas de um lado que o seu perfil nomeia | [./docs/guide/aiwp-cmds.md](../../../../components/scripts/docs/guide/aiwp-cmds.md) |

## Documentação

- [./docs/README.md](docs/README.md): o índice dos documentos (arquitetura, componentes, testes, roadmap, guia).
- Os test runners escrevem só na pasta que recebem (`--tmp <folder>`, uma pasta existente fora desta, obrigatória, sem
  fallback; os testes Python de `./aiwp-cmds/`, rodados sozinhos, em `TMPDIR`, exigida do mesmo jeito):
  [./docs/testing.md](../../../../components/scripts/docs/testing.md).
