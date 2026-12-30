<!-- source: components/scripts/index/README.md sha256:c1b27aa980704714480aa10adfac8ee08061cac4eaf2c2cc42d6f5f4643186fc -->

# index

O índice dos pedidos e planos de uma raiz de dados, com status: ele registra um item, mostra, move de um status para
outro (com o arquivo), define os campos dele e os dos seus passos, diz se pode começar e qual começa a seguir, lista os
itens e imprime o quadro, o histórico e os reparos, arquiva e descarta, diz quais alcançaram o próximo status, confere
que um commit é a movimentação dos itens dados e nada mais, e faz o merge do arquivo de índice para o git. Que tipos
existem, os seus status, onde fica o arquivo de cada status e as regras de um início vêm de um arquivo de configuração
dado como entrada, nunca do código.

Ele responde ao contrato em que o `./workbranch/` se apoia para o programa `index_py` e a biblioteca
`index_driver_lib`, então pode ser fornecido no lugar dos stand-ins de `./workbranch/tests/standins/`, com a
configuração nomeada pelo perfil do `./workbranch/` (`index_config`), que a passa como `--config <file>` antes de cada
comando; os cenários do `./workbranch/` rodam com ele (`bash ./workbranch/tests/test-real-components.sh`).

Como rodar: [./docs/guide/index.md](../../../../../components/scripts/docs/guide/index.md).

## O que contém

| Arquivo | O que é |
| --- | --- |
| `./index/index.py` | A entrada: a linha de comando (`add`, `show`, `move`, `set`, `eligible`, `shape`, `check`, `merge-driver`, `status`, `list`, `next`, `history`, `steps-left`, `steps-reset`, `repairs`, `archive`, `drop`, `reached`) |
| `./index/index-driver.sh` | A biblioteca bash do merge driver: configura, exige antes de um merge, confere os índices que um merge mudou |
| `./index/__init__.py` | A biblioteca, carregada pela entrada a partir da própria pasta |
| `./index/common.py` | Os erros e os seus exit codes, especificações de item, valores de campo, o formato de um arquivo de índice |
| `./index/config.py` | A configuração: tipos, status, a disposição dos arquivos, as regras de um início |
| `./index/store.py` | Os itens de uma raiz de dados: find, add, move, set, check |
| `./index/eligible.py` | Se um item pode começar, está retido só pela decisão da pessoa, ou é recusado |
| `./index/steps.py` | Os passos de um item: definir um, os que faltam, zerar os feitos, o check de um reparo |
| `./index/board.py` | Só leitura: list, next, history, repairs e o quadro de status |
| `./index/moves.py` | archive e drop |
| `./index/references.py` | As referências a um item descartado no `after` e no `notWith` dos outros, movidas para o substituto dele |
| `./index/reached.py` | Os itens cujos commits registrados os repositórios nomeados contêm |
| `./index/shape.py` | Se um commit é a movimentação dos itens dados e nada mais |
| `./index/merge.py` | O merge de três vias de um arquivo de índice, por item e campo |
| `./index/tests/` | Os testes: um `test_<module>.py` cada, o runner `test-index.sh`, as fixtures em `fixtures/` |

## Ainda não atendido

O que as regras de [./docs/architecture.md](../../../../../components/scripts/docs/architecture.md) e
[./docs/components.md](../../../../../components/scripts/docs/components.md) pedem e este componente ainda não faz:

- O merge driver que o git roda é `python3 -I -B '<index program>' merge-driver %O %A %B`: o `python3` do `PATH` no
  momento do merge, já que quem o roda é o git, não o componente.
