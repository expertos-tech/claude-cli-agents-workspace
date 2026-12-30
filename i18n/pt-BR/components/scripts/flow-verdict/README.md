<!-- source: components/scripts/flow-verdict/README.md sha256:63bc6bfba8fc4c2e084d621e1b96cefbc62b7945f90690064e10c6506dc1dba2 -->

# flow-verdict

O veredito do fluxo sobre uma linha de comando git: se ela move uma branch permanente ou uma tag, e se o fluxo permite
isso para os tipos de repositório informados. Um chamador (um guard antes de um comando rodar, um facade do git)
pergunta antes de a linha rodar e age conforme o exit code.

- As branches permanentes vêm da tabela do fluxo, o arquivo que o programa do fluxo ([./flow/](../flow/README.md))
  recebe; as tags julgadas e os movimentos permitidos, das regras do veredito, um arquivo JSON próprio. Os dois são
  entradas: o script não tem nome de branch nem regra de fluxo alguma.
- Ele lê a linha como um shell a dividiria: vários comandos, `cd`, `git -C` e `-c`, aliases, `sh -c`, wrappers e
  here-documents. Encontra cada movimento: um push, um fetch para um ref local, um reset, uma branch ou tag criada,
  forçada, apagada ou renomeada, um commit, merge, pull, rebase, cherry-pick, revert ou `am` numa branch permanente,
  `update-ref`, uma reescrita de histórico.
- Cada movimento é permitido quando uma regra permite a sua ação no seu ref para um dos tipos informados (`root`,
  `clone`: os nomes do chamador); caso contrário a linha é recusada, com um motivo por movimento.
- Um comando git que pode mover um ref e que ele não consegue ler (uma variável, uma substituição, `xargs`, uma pasta
  que não sabe determinar, outro repositório, `--git-dir`) é recusado: um guard contra enganos, não contra uma linha
  hostil.
- Só leitura: ele não roda nada além de `git` lendo o repositório.
- Ele vê só os refs locais: num push com `--mirror` ou `--prune`, nomeia as branches e tags locais e as branches
  permanentes que a tabela escreve sem curinga, nunca um ref que só existe no remoto.

Como rodar: [./docs/guide/flow-verdict.md](../../../../../components/scripts/docs/guide/flow-verdict.md).

## O que contém

A sua entrada, `./flow-verdict/flow-verdict.py`, a linha de comando que um chamador roda pelo caminho, e atrás dela um
pacote Python, `flow_verdict`, um módulo por responsabilidade ("Bibliotecas"). Só a biblioteca padrão. O pacote tem uma
pasta própria ao lado da entrada, `./flow-verdict/flow_verdict/`: o nome da pasta do componente tem um hífen, que
nenhum nome de pacote aceita, então a entrada põe a própria pasta no `sys.path` e importa `flow_verdict` dali.

| Arquivo | O que é |
| --- | --- |
| `./flow-verdict/flow-verdict.py` | A entrada: o uso (`--help`), a leitura dos argumentos, o relatório impresso como texto ou JSON, os exit codes |
| `./flow-verdict/flow_verdict/` | As bibliotecas, um pacote Python, cada módulo usável sozinho ("Bibliotecas") |
| `./flow-verdict/test-flow-verdict.sh` | Os testes: cenários num repositório descartável (`acme`, `billing-api`) |

## Bibliotecas

Cada módulo recebe como parâmetros aquilo em que trabalha (uma linha, a pasta em que ela começa, um `repo.Repo`, a
tabela que `table.load_table` lê, os tipos informados) e importa só os módulos acima dele nesta tabela, nunca a
entrada. A sua docstring diz o que faz e como usá-lo sozinho, com um exemplo.

| Módulo | O que faz | Funções principais |
| --- | --- | --- |
| `common` | Os erros de um veredito: um erro de uso (exit `2`) e um comando git que não consegue ler (recusado); o teste de uma palavra que contém uma variável ou uma substituição | `Usage`, `Unclear`, `clear`, `UNREADABLE`, `MAX_DEPTH` |
| `table` | A tabela do fluxo e as regras do veredito, lidas e conferidas; se uma regra permite um movimento para um dos tipos informados | `load_table`, `allowed`, `matches`, `is_glob` |
| `repo` | O repositório julgado, lido com git, cada resposta lida uma vez: as suas pastas, a configuração com os valores de `-c` primeiro, a branch atual, as branches, tags e refs | `Repo`, `git_dir` |
| `line` | Os comandos git de uma linha de shell na ordem da linha, cada um com a pasta em que roda: separadores, grupos `( )`, `cd` e `pushd`, here-documents pulados, wrappers removidos, `sh -c` lido de novo | `walk`, `tokens`, `unwrap`, `drop_heredocs` |
| `options` | Quais comandos git podem mover um ref, as opções de cada um que recebem um valor ou só listam, e os argumentos de um comando divididos em flags, operandos e caminhos | `MOVERS`, `VALUED`, `BRANCH_LIST`, `TAG_LIST`, `Options` |
| `moves` | Os movimentos de um comando git: cada branch ou tag que cria, move, força ou apaga, aqui ou num remoto, a branch atual acompanhada ao longo da linha | `Command` (`run`, `push`, `refspec`, `fetch`, `pull`, `merge`, `rebase`, `reset`, `branch_command`, `tag`, `update_ref`, `rewrite`...) |
| `report` | O relatório como o texto que o comando imprime, e um movimento em palavras | `render`, `describe` |
| `judgement` | O veredito sobre uma linha: os movimentos de cada comando git (os aliases seguidos, as opções globais do git lidas), mantidos quando o fluxo julga o ref, cada um permitido ou recusado, com os motivos | `judge`, `judge_git`, `git_globals` |

Para usar um sozinho, ponha `./flow-verdict/` no `sys.path` e importe o módulo: só os módulos de que precisa são
carregados e nada roda no import. O git roda só por `repo` (`moves` e `judgement` leem o repositório por ele), e só
para ler; `line`, `options`, `table` e `report` nunca o rodam:

```python
import sys

sys.path.insert(0, '/opt/scripts/flow-verdict')  # the folder that holds ./flow_verdict/
from flow_verdict.judgement import judge
from flow_verdict.line import walk
from flow_verdict.repo import Repo
from flow_verdict.report import render
from flow_verdict.table import load_table

for argv, folder, xargs in walk('cd docs && git push origin main', '/srv/acme'):
    print(argv, folder)  # what the line runs, with no repository read
table = load_table('/srv/acme/flow.json', '/srv/acme/verdict.json')
report = judge('git merge --ff-only feat/billing-api', Repo('/srv/acme'), table, ['root'])
print(render(report))
```

Uma tabela ou regras inválidas levantam `common.Usage`, assim como uma pasta que não é um repositório (`Repo`); um
comando git que ele não consegue ler é um motivo do veredito, não uma exceção de `judge`. Copiado para outro lugar, o
componente é a sua pasta: a entrada e `./flow_verdict/` juntos.

## Ainda não atendido

Nada: ele atende às regras de [./docs/architecture.md](../../../../../components/scripts/docs/architecture.md) e
[./docs/components.md](../../../../../components/scripts/docs/components.md).
