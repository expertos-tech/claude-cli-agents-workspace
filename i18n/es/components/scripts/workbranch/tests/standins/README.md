<!-- source: components/scripts/workbranch/tests/standins/README.md sha256:5bcfadd7a8704b107edb72cf419b1121959e7461f9637547221b0dcb9d78024d -->

# Stand-ins

Los programas que `./workbranch/` recibe por sus rutas, escritos para sus pruebas: cada uno responde lo que el paquete
le pide, como dice el docstring del módulo que lo llama. Ninguno forma parte del paquete.

| Archivo | Simula |
| --- | --- |
| `./workbranch/tests/standins/git_flow.py` | El programa del git flow (`git_flow`); el real: `./flow/flow.py` mediante un launcher ligado |
| `./workbranch/tests/standins/bash_guard.py` | El parser de líneas de comando (`guard_bash`), con la carpeta home tomada de su entrada; el real: `./shell-line/shell-line.py` |
| `./workbranch/tests/standins/run_record.py` | El registro de ejecución (`run_record`); el real: `./run-record/run-record.py` |
| `./workbranch/tests/standins/index_store.py` | El programa de índice de una raíz de datos (`index_py`), que necesita `--config` para add, move, juzgar un inicio y archive, como el real: `./index/index.py` |
| `./workbranch/tests/standins/index_driver.sh` | La librería bash del merge driver del índice (`index_driver_lib`); el real: `./index/index-driver.sh` |

`./workbranch/tests/test_standins.py` comprueba que los stand-ins del índice y del parser responden a las llamadas del
paquete como los componentes reales; `./workbranch/tests/test-real-components.sh` ejecuta todos los escenarios con los
componentes reales.
