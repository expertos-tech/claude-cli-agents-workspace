<!-- source: components/scripts/workbranch/tests/standins/README.md sha256:5bcfadd7a8704b107edb72cf419b1121959e7461f9637547221b0dcb9d78024d -->

# Stand-ins

Os programas que o `./workbranch/` recebe pelos seus caminhos, escritos para os testes dele: cada um responde o que o
pacote pede, como diz a docstring do módulo que o chama. Nenhum faz parte do pacote.

| Arquivo | Encena |
| --- | --- |
| `./workbranch/tests/standins/git_flow.py` | O programa do git flow (`git_flow`); o real: `./flow/flow.py` por um launcher ligado |
| `./workbranch/tests/standins/bash_guard.py` | O parser de linha de comando (`guard_bash`), com a pasta home tirada da sua entrada; o real: `./shell-line/shell-line.py` |
| `./workbranch/tests/standins/run_record.py` | O registro de execução (`run_record`); o real: `./run-record/run-record.py` |
| `./workbranch/tests/standins/index_store.py` | O programa de índice de uma raiz de dados (`index_py`), que precisa de `--config` para add, move, julgar um início e archive, como o real: `./index/index.py` |
| `./workbranch/tests/standins/index_driver.sh` | A biblioteca bash do merge driver do índice (`index_driver_lib`); o real: `./index/index-driver.sh` |

`./workbranch/tests/test_standins.py` confere que os stand-ins do índice e do parser respondem às chamadas do pacote
como os componentes reais; `./workbranch/tests/test-real-components.sh` roda todos os cenários com os componentes reais.
