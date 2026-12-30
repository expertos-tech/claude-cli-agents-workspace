<!-- source: components/scripts/index/README.md sha256:c1b27aa980704714480aa10adfac8ee08061cac4eaf2c2cc42d6f5f4643186fc -->

# index

El índice de los pedidos y planes de una raíz de datos, con estados: registra un ítem, lo muestra, lo mueve de un estado
a otro (con su archivo), define sus campos y los de sus pasos, dice si puede empezar y cuál empieza después, lista los
ítems e imprime su tablero, historial y reparaciones, los archiva y descarta, dice cuáles alcanzaron el siguiente
estado, comprueba que un commit es el movimiento de los ítems dados y nada más, y hace el merge del archivo de índice
para git. Qué tipos existen, sus estados, dónde vive el archivo de cada estado y las reglas de un inicio vienen de un
archivo de configuración recibido como entrada, nunca del código.

Responde al contrato en el que se apoya `./workbranch/` para el programa `index_py` y la librería `index_driver_lib`,
así que puede entregarse en lugar de los stand-ins de `./workbranch/tests/standins/`, con su configuración nombrada por
el perfil de `./workbranch/` (`index_config`), que la pasa como `--config <file>` antes de cada comando; los escenarios
de `./workbranch/` se ejecutan con él (`bash ./workbranch/tests/test-real-components.sh`).

Cómo ejecutarlo: [./docs/guide/index.md](../../../../../components/scripts/docs/guide/index.md).

## Qué contiene

| Archivo | Qué es |
| --- | --- |
| `./index/index.py` | La entrada: la línea de comando (`add`, `show`, `move`, `set`, `eligible`, `shape`, `check`, `merge-driver`, `status`, `list`, `next`, `history`, `steps-left`, `steps-reset`, `repairs`, `archive`, `drop`, `reached`) |
| `./index/index-driver.sh` | La librería bash del merge driver: configurarlo, exigirlo antes de un merge, comprobar los índices que un merge cambió |
| `./index/__init__.py` | La librería, cargada por la entrada desde su propia carpeta |
| `./index/common.py` | Los errores y sus exit codes, especificaciones de ítem, valores de campo, el formato de un archivo de índice |
| `./index/config.py` | La configuración: tipos, estados, la disposición de sus archivos, las reglas de un inicio |
| `./index/store.py` | Los ítems de una raíz de datos: find, add, move, set, check |
| `./index/eligible.py` | Si un ítem puede empezar, está retenido solo por la decisión de la persona, o se rechaza |
| `./index/steps.py` | Los pasos de un ítem: definir uno, los que faltan, reiniciar los hechos, la comprobación de una reparación |
| `./index/board.py` | Solo lectura: list, next, history, repairs y el tablero de estados |
| `./index/moves.py` | archive y drop |
| `./index/references.py` | Las referencias a un ítem descartado en el `after` y `notWith` de los demás, movidas a su sustituto |
| `./index/reached.py` | Los ítems cuyos commits registrados contienen los repositorios nombrados |
| `./index/shape.py` | Si un commit es el movimiento de los ítems dados y nada más |
| `./index/merge.py` | El merge de tres vías de un archivo de índice, por ítem y campo |
| `./index/tests/` | Sus pruebas: un `test_<module>.py` cada una, su runner `test-index.sh`, las fixtures en `fixtures/` |

## Aún no cumplido

Lo que piden las reglas de [./docs/architecture.md](../../../../../components/scripts/docs/architecture.md) y
[./docs/components.md](../../../../../components/scripts/docs/components.md) y este componente todavía no hace:

- El merge driver que ejecuta git es `python3 -I -B '<index program>' merge-driver %O %A %B`: el `python3` del `PATH`
  en el momento del merge, ya que lo ejecuta git, no el componente.
