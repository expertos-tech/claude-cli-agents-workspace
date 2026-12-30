<!-- source: components/scripts/workbranch/tests/README.md sha256:f8864a428f898f98683f30528d2691ae8f0be78ebfea7202383a968c87da4945 -->

# Pruebas de workbranch

Las pruebas de `./workbranch/`: un `test_<module>.py` por módulo, ejecutadas por el runner de abajo en repositorios
desechables con un origin bare, solo con datos inventados (`billing-api`).

| Archivo | Qué es |
| --- | --- |
| `./workbranch/tests/test-workbranch.sh` | El runner: copia el paquete a una carpeta propia dentro de la carpeta que recibe (`--tmp <folder>`, obligatoria, fuera de la carpeta de los componentes) y ejecuta las pruebas desde esa copia, de modo que un módulo que halla un lugar a partir de su propia carpeta falla; todos los repositorios van también allí (`TMPDIR`), y la carpeta se elimina al final. Con `--real`, los componentes reales de esta carpeta hacen de programas en lugar de los stand-ins |
| `./workbranch/tests/test-real-components.sh` | La prueba con los componentes reales: el runner con `--real`, todos los escenarios una vez con `./flow/`, `./shell-line/`, `./run-record/` e `./index/` |
| `./workbranch/tests/helpers.py` | Las fixtures: el import del paquete, los programas entregados (los stand-ins, o los componentes con `--real`), la configuración entregada al índice, los repositorios desechables |
| `./workbranch/tests/entry_support.py` | Lo que comparten las pruebas de la entrada y `test_moves.py`: la ruta de la entrada, los valores predeterminados del perfil, las clases base que construyen un repositorio raíz con su raíz de datos y un perfil para cada prueba a partir de los repositorios que presta `helpers.py` (`EntryCase`; `OwnRoot`, `SafeCase` y `OwnCase` sobre ella) y los checks que varias de ellas hacen. No contiene pruebas, y su nombre lo deja fuera del descubrimiento |
| `./workbranch/tests/fixtures/` | `flow-table.json`, la tabla a la que se liga el launcher del flujo con `--real` (el flujo del stand-in); `index-config.json`, la configuración del índice, entregada en ambos modos |
| `./workbranch/tests/test_*.py` | Las pruebas de un módulo cada una (`test_transition.py` para `transition.py`, `test_requests.py` para `requests.py`, `test_push.py` para `push.py` y `hook_files.py`, `test_driver.py` para `driver.py` y el argv de un programa), `test_entry_*.py` para la entrada, ejecutada por su ruta con un perfil, `test_entry_safe_*.py` para lo que la entrada no debe perder, publicar ni ocultar del trabajo de alguien (ambas listadas abajo), `test_inbranch.py` para `inbranch.py` (un movimiento como commit de una rama de trabajo, un merge detenido completado por las rutas del índice), `test_moves.py` para dónde commitea la entrada cada movimiento del índice (una rama de trabajo, un clon temporal del remoto de una raíz de datos) y lo que allí rechaza la vista en curso, mediante un programa de índice propio que hace las veces del llamador (`CALLER_INDEX`), `test_helpers.py` para las fixtures, `test_runner.py` para el runner (un comando git suelto de una ejecución no alcanza ningún repositorio, un runner detenido por una señal termina primero sus pruebas), y `test_standins.py`, que comprueba que los stand-ins responden a las llamadas del paquete como los componentes reales |
| `./workbranch/tests/standins/` | Los programas que recibe el paquete, simulados para las pruebas ([./workbranch/tests/standins/README.md](standins/README.md)) |

## Las pruebas de la entrada

Un módulo por área, cada clase con el nombre con el que la selecciona el `--only` del runner (`-k <class>`):

| Archivo | Qué cubre | Clases |
| --- | --- | --- |
| `test_entry_life.py` | La vida de un trabajo: `--help`, los errores de uso y el perfil; open, status, los hooks, push, close y sus dry runs; retenido; los checks de leave sobre un rango; status: el owner de cada ruta, `--json`, stop-check | `UsageTest`, `LifeTest`, `HeldTest`, `LeaveRangeTest`, `StatusOwnerTest` |
| `test_entry_open.py` | Los open: una ruta que existe (reabierta o rechazada), el camino de bajada que abre el git flow (`open --by flow`), el nombre de una ruta bajo las bases del perfil, el `work_name` del perfil | `ReopenTest`, `WayDownTest`, `BasesTest`, `WorkNameTest` |
| `test_entry_several.py` | Un trabajo de varios repositorios (`open --repos`): cada repositorio comprobado antes de crear nada, los comandos actuando sobre cada ruta | `SeveralTest` |
| `test_entry_programs.py` | Lo que ejecuta la entrada: record y los `record_keys` del perfil, run y `run --level` a través del registro de ejecución, los `test_points`, `locks` y `points` del perfil | `RecordCommandTest`, `RunTest`, `RunLevelTest`, `TestPointsTest`, `LocksTest`, `PointsTest` |
| `test_entry_requests.py` | Los movimientos de los pedidos: `open --request`, merged, discard, drop e index en una raíz de datos dentro del repositorio de trabajo; start, repair, drop y archive en una raíz de datos propia | `RequestsTest`, `StartTest`, `RepairTest`, `DropTest`, `ArchiveTest` |
| `test_entry_data_root.py` | Una raíz de datos en un repositorio propio: sus commits de transición sin push cuando no hay remoto, un pedido escrito a mano escaneado y commiteado solo antes de moverse | `OwnDataRootTest`, `HandRequestTest` |
| `test_entry_merged.py` | merged, en una raíz de datos dentro del repositorio de trabajo y en una propia | `MergedTest`, `MergedOwnTest` |
| `test_entry_release.py` | release (los pedidos que alcanzó una publicación movidos a un estado de publicado) y `open --release` (una ruta de release) | `ReleaseTest`, `ReleasePathTest` |
| `test_entry_index.py` | Los comandos de índice: index status, index next, eligible y status haciendo antes fetch de una raíz de datos propia, los registros de paso (`index set --step`, `set steps=`, `steps-reset`) | `IndexStatusTest`, `ViewFetchTest`, `IndexStepsTest` |
| `test_entry_steps.py` | Los pasos: step start, done y range, merged esperando el último paso; junto a ella las dos clases cuyos perfiles toman sus palabras (`StepsTest.WORDS`): la rama de una raíz de datos propia, los programas dados como listas | `StepsTest`, `OwnBranchTest`, `ProgramArgvTest` |
| `test_entry_safe_own.py` | Con una raíz de datos propia: un discard cuyo pedido no puede volver, los cambios de otra sesión, un `open --request` rechazado antes de que se abra ninguna ruta, el primer índice de una rama, lo que imprime un drop y el README que escribe, un pedido escrito a mano y su movimiento en un solo push | `DiscardRequestTest`, `OtherSessionTest`, `OpenRefusedFirstTest`, `FirstIndexTest`, `DropSaysTest`, `TwoCommitsTest`, `DropReadmeTest` |
| `test_entry_safe_push.py` | Lo que se envía: cada commit de transición escaneado antes, commits que una persona hizo y no envió, un remoto que no puede leerse o rechaza el push | `PushScanTest`, `HandCommitsTest`, `FailedPushTest` |
| `test_entry_safe_paths.py` | Las rutas y las respuestas: la base de un open (un repositorio o varios, un registro que la perdió), run sobre líneas que el juez de lugar tomó por una salida, una carpeta de trabajo sin ruta, la línea del agente de un commit, los exit codes y lo que nombra cada respuesta | `BaseTest`, `ReposBaseTest`, `LostBaseTest`, `RunPlaceTest`, `EmptyWorkTest`, `AgentTest`, `AnswersTest`, `MarkerTest` |

Cómo ejecutarlas: [./docs/guide/workbranch.md](../../../../../../components/scripts/docs/guide/workbranch.md).
