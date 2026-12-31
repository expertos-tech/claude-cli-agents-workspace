<!-- source: components/scripts/workbranch/README.md sha256:3395ecb274a623e4b4a24df96b5d54e05222981cbc406b3951e5d419d2dd0e0f -->

# workbranch

Una rama de trabajo: una rama de un repositorio git en checkout en una ruta recibida como entrada, y todo lo que puede
pasarle. Lo que puede pasarle a una rama (su tipo, su base, su inicio, si se permite un commit o un push de ella) es la
respuesta de un programa de git flow recibido como entrada, nunca una regla de este paquete.

Cómo usarlo: [./docs/guide/workbranch.md](../../../../../components/scripts/docs/guide/workbranch.md).

## Qué contiene

Su entrada, `./workbranch/workbranch.py`, la línea de comando que un llamador ejecuta por su ruta con un perfil, y detrás
un paquete de Python, `workbranch`, un módulo por responsabilidad, cada uno recibiendo como parámetros aquello sobre lo
que trabaja. La entrada solo lee la línea de comando: cada comando es un método de `Entry` (`./workbranch/entry.py`),
de los módulos `entry_*`.

| Archivo | Responsabilidad |
| --- | --- |
| `./workbranch/workbranch.py` | La entrada, solo la línea de comando: las opciones globales y los argumentos de cada comando leídos, el comando ejecutado sobre un `Entry` con el perfil, `--help`, los exit codes |
| `./workbranch/usage.py` | El uso que imprime el `--help` de la entrada, byte a byte |
| `./workbranch/profile.py` | El perfil: la disposición y los programas de un archivo de perfil, leídos y comprobados, cada ruta resuelta |
| `./workbranch/entry_shared.py` | Los nombres que comparten las partes de la entrada: la ruta del script de entrada (el comando de los hooks), el patrón de un nombre de trabajo, los tipos de trabajo que `merged` rechaza, el texto de un rechazo |
| `./workbranch/entry.py` | `Entry`, una ejecución de la línea de comando: el perfil, la sesión, `--dry-run` y adónde van sus líneas; sus comandos son sus métodos, de los catorce mixins de abajo |
| `./workbranch/entry_works.py` | Los trabajos y sus rutas (`<works>/<work>/<repository name>`), los nombres de una ruta y de un trabajo, el pedido que registra un trabajo, el nombre de un pedido que recibe un comando |
| `./workbranch/entry_data.py` | La raíz de datos del perfil y los commits de transición hechos en ella, un commit hecho a partir de lo que contiene `HEAD` con el cambio de otra sesión puesto de nuevo encima |
| `./workbranch/entry_own_clone.py` | Una raíz de datos propia con remoto: cada transición en un clon temporal de ese remoto, un pedido escrito a mano llevado dentro, el checkout llevado a lo enviado |
| `./workbranch/entry_open.py` | `open`, de un repositorio o de varios (`--repos`, en pasos con nombre), los puntos de un comando, y lo que un open comprueba, instala y registra; una ruta que existe se reabre |
| `./workbranch/entry_start.py` | `start`, y el inicio o el nacimiento del pedido de `open --request`, comprobado antes de abrir ninguna ruta |
| `./workbranch/entry_moves.py` | `repair`, `drop` y `archive`, y la ruta de rama de trabajo en que se commitea un movimiento de una raíz de datos guardada en el repositorio de trabajo |
| `./workbranch/entry_flow_paths.py` | Las rutas que solo abre el git flow: la ruta de un camino de bajada (`open --by flow`) y una ruta de release (`open --release`) |
| `./workbranch/entry_status.py` | `status` y `stop-check` |
| `./workbranch/entry_paths.py` | `run`, `push`, `leave`, `record`, `language` y `hook`, sobre las rutas de un trabajo |
| `./workbranch/entry_close.py` | `close`, `held`, `discard` (con su pedido devuelto) y `start-over` |
| `./workbranch/entry_merged.py` | `merged`, y los checks de un pedido antes de registrar su merge |
| `./workbranch/entry_index.py` | `index`, el programa de índice ejecutado sobre la raíz de datos, con los comandos que cambian los pasos de un pedido commiteados |
| `./workbranch/entry_release.py` | `release`: los movimientos de los pedidos que alcanzó una publicación, commiteados, en stage o comprobados |
| `./workbranch/entry_steps.py` | `step start`, `step done` y `step range` |
| `./workbranch/__init__.py` | El paquete, sus módulos y los programas que da un llamador |
| `./workbranch/common.py` | Llamadas a git, los errores y sus exit codes, el argv de un programa dado como ruta o lista, la llamada al programa del git flow |
| `./workbranch/record.py` | El registro de una rama de trabajo, en la propia configuración git de su ruta (`branch.<name>.*`; `release.*` para una ruta de release, que no tiene rama), con las claves propias del llamador, la adopción de un registro guardado bajo otras claves, y un registro que perdió su base |
| `./workbranch/place.py` | El juez de lugar: a qué rama de trabajo pertenece una carpeta, y si una línea de comando se queda en ella y deja en paz su `.git` |
| `./workbranch/containers.py` | El juez de docker, para el juez de lugar: un contenedor, un build o un servicio de compose que solo alcanza la ruta y lo que el trabajo creó se ejecuta; lo que el trabajo creó se guarda en un archivo del `.git` de la ruta, así que puede cambiarse y eliminarse; cualquier otra cosa pregunta, con su motivo |
| `./workbranch/containers.json` | Lo que ese juez conoce: los subcomandos, sus opciones y lo que alcanza cada una, las claves de un servicio de compose, los comandos que publican. Lo que no está en la lista pregunta |
| `./workbranch/kept_git.py` | Los hooks y la configuración del `.git` de una ruta, guardados antes de un contenedor que puede escribir allí y devueltos después de él, con lo que había cambiado |
| `./workbranch/life.py` | El clon local de una ruta con los refs solo de su remoto; open, resume, status, close (con el tracking ref de una rama borrada en el repositorio de origen), discard y start over; el open, status y close de una ruta de release |
| `./workbranch/hooks.py` | Los git hooks de una ruta de rama de trabajo y lo que hace cada uno |
| `./workbranch/hook_files.py` | El texto de cada hook de una ruta, y si git lo ejecuta allí sin cambios |
| `./workbranch/leave.py` | Lo que no puede salir de la máquina en un push, o en un rango que da un llamador |
| `./workbranch/push.py` | El push de una rama de trabajo, nunca forzado, sus commits escaneados en busca de secretos una vez: por el hook `pre-push` cuando git lo ejecuta tal como se escribió, si no aquí (el único push forzado del componente es el borrado de una rama de trabajo bajo un lease sobre un sha conocido, en `life.py`) |
| `./workbranch/run.py` | Un comando ejecutado en una ruta de rama de trabajo a través de un registro de ejecución; un `git merge` allí mantenido bajo la protección del índice, uno que se detiene completado con la resolución del llamador cuando recibió un mensaje; una línea de docker ejecutada con lo que crea guardado y el `.git` devuelto si un contenedor lo cambió |
| `./workbranch/link.py` | El pedido que registra una carpeta de trabajo |
| `./workbranch/inbranch.py` | Un movimiento del índice de una raíz de datos guardada en el repositorio de trabajo, hecho como commit de una ruta de rama de trabajo: comprobado con el `shape` del programa de índice antes de que `HEAD` se mueva, commiteado por ruta; y el final de un merge detenido solo en los archivos de ítems indexados, decidido por las rutas del índice, con las líneas que dicen cada ítem conservado |
| `./workbranch/transition.py` | El commit de transición: su contrato (el docstring) y cada nombre que usan sus llamadores, de los seis módulos de abajo ("Librerías"). El commit de un movimiento de un índice de pedidos, y su push; las copias de una raíz de datos que leen sus checks (una que conserva los tracking refs, para la vista en curso); el commit de los pasos de un pedido hecho a partir de lo que contiene HEAD, con el archivo del pedido cuando se define su lista de pasos, y así el commit de un release, solo sus movimientos, con el cambio de otra sesión en otra entrada dejado en disco; el push primero de uno que una ejecución detenida dejó sin enviar; los dos commits de un pedido escrito a mano y movido, un push; los commits que una persona hizo en una raíz de datos propia, sobre los que se apoya una transición; allí, el commit que queda local cuando su push falla, y lo que `open --request` envía de ellos; hecho en un clon temporal, un push que falla se deshace y se rechaza |
| `./workbranch/data_root.py` | Dónde está una raíz de datos en su repositorio, las rutas bajo ella, el programa de índice ejecutado sobre ella, y las copias de ella que lee un check (`remote_copy`; `view_copy`, que conserva los tracking refs, para la vista en curso) |
| `./workbranch/work_tree.py` | El árbol de trabajo alrededor de una operación: lo que muestra git status, el estado justo antes, las rutas que escribió, los checks del repositorio antes de un commit, y el rollback solo de esas rutas, nunca con `git reset --hard` |
| `./workbranch/one_commit.py` | Un commit de transición hecho sobre una base y sin enviar: el `Move` que rellena una operación, el commit solo de las rutas que escribió, comprobado con el `shape` del programa de índice, los escaneos de secretos de lo que lleva, su deshacer, la costura de prueba |
| `./workbranch/upstream.py` | La rama remota de una transición: el fetch, el push de un commit por su sha, nunca forzado; los commits por delante de ella, enviados antes o usados como base; dónde se hace una transición de una raíz de datos propia; lo que deja un push que falla |
| `./workbranch/commit_move.py` | `commit`: un commit de transición hecho sobre la rama remota tal como la leyó un fetch y enviado, o sobre la punta de una rama y dejado al llamador (`on='head'`), en pasos con nombre |
| `./workbranch/from_head.py` | `commit_from_head`: un commit de transición construido a partir de lo que contiene `HEAD`, de los pasos de un pedido o de los movimientos de un release, y el árbol de trabajo que sigue al nuevo `HEAD`, con el cambio de otra sesión conservado encima |
| `./workbranch/requests.py` | Los movimientos de los pedidos: el contrato del programa de índice para ellos (el docstring) y cada nombre de los cinco módulos de abajo ("Librerías"). Los checks y movimientos de los pedidos de una raíz de datos (un inicio, el nacimiento de un pedido en curso, una devolución, un drop, una reparación), el README del archivo, el archivado de los pedidos y planes en un estado final, los movimientos de los pedidos que alcanzó una publicación (un release), y el registro de un merge, con la línea que nombra su trabajo y si este trabajo entregó un pedido |
| `./workbranch/request_forms.py` | Los estados de los pedidos, el nombre y el archivo de un ítem, las rutas de su archivo y colección a partir de las rutas del índice, el título de un borrador, la línea que un start over escribe en el archivo de un pedido |
| `./workbranch/request_checks.py` | Los checks de cada movimiento de un pedido, leídos en una copia de la raíz de datos del remoto (un inicio, con la vista en curso, una devolución, un drop, una reparación, el nacimiento de un pedido en curso), y las respuestas del programa de índice que leen |
| `./workbranch/request_moves.py` | Las operaciones de los commits de transición de un pedido y sus formas, el README del archivo, los títulos que nombran una transición y la forma de un commit dejado sin enviar |
| `./workbranch/request_merge.py` | El registro de un merge, como transición o como commit de la propia rama de trabajo, la línea que nombra su trabajo, y si este trabajo entregó un pedido |
| `./workbranch/request_batch.py` | El archivado de los pedidos y planes en un estado final, y el release: los movimientos de los pedidos que alcanzó una publicación, commiteados, o en stage en una ruta de release |
| `./workbranch/steps.py` | Los pasos de un pedido con varios pasos: los checks del inicio de un paso, el merge de la base, el registro de un paso, los comandos de índice que cambian los pasos (su commit), el rango de su revisión |
| `./workbranch/settings.py` | Un ajuste `language` llevado de un archivo de settings a una ruta de rama de trabajo |
| `./workbranch/points.py` | Los programas que un perfil nombra en puntos fijos de un comando (`after_open`, `before_close`, `status`): su argv y su ejecución; las líneas de comando de shell de los puntos de prueba de un commit de transición (`test_points`) |
| `./workbranch/driver.py` | El merge driver del índice cuando el programa de índice se da como argv: su configuración en una ruta, el check de los índices que cambió un merge |
| `./workbranch/tests/` | Sus pruebas ([./workbranch/tests/README.md](tests/README.md)) |

## Librerías

El commit de transición y los movimientos de los pedidos son cada uno un conjunto de módulos pequeños detrás de un
módulo que conserva cada nombre que usan sus llamadores: `transition` y `requests`, cuyos docstrings son los contratos.
Cada módulo recibe como parámetros aquello sobre lo que trabaja, importa solo los módulos de debajo, nunca la entrada, y
su docstring dice qué hace y cómo usarlo solo, con un ejemplo.

| Módulo | Qué hace | Funciones principales |
| --- | --- | --- |
| `data_root` | Dónde está una raíz de datos en su repositorio, las rutas bajo ella, el programa de índice ejecutado sobre ella, las copias de ella que lee un check | `locate`, `prefix_of`, `under`, `index_files`, `has_index`, `index_run`, `item_in`, `remote_copy`, `view_copy` |
| `work_tree` | El árbol de trabajo alrededor de una operación: su estado, el estado anterior, las rutas escritas, los checks del repositorio, el rollback | `status_map`, `Before`, `written`, `own_paths`, `repo_problems`, `head_moved`, `rollback`, `restore`, `left_lines` |
| `one_commit` | Un commit de transición sobre una base, sin enviar: el movimiento que rellena una operación, el commit comprobado con `shape`, sus escaneos de secretos, su deshacer, la costura de prueba | `Move`, `Written`, `refusal`, `shape_problems`, `edited_shape`, `push_scan_problems`, `MARKER`, `MOMENTS` |
| `upstream` | La rama remota: el fetch y el push por sha, los commits por delante de ella, dónde se hace una transición, lo que deja un push que falla | `fetch`, `unreachable`, `ahead_commits`, `pending_problems`, `publish_pending`, `Held`, `stand`, `Stand`, `failed_push`, `kept_line`, `refused_push` |
| `commit_move` | Un commit de transición hecho sobre la rama remota y enviado, o sobre la punta de una rama (`on='head'`) | `commit` |
| `from_head` | Un commit de transición construido a partir de lo que contiene `HEAD`, y el árbol de trabajo que lo sigue | `commit_from_head`, `moved_files`, `advance`, `follow` |
| `transition` | El contrato de un commit de transición, y los nombres de los seis módulos de arriba | todos los de arriba |
| `request_forms` | Los estados de los pedidos, los nombres, archivos y rutas de un ítem, el título de un borrador, la línea de un start over | `Statuses`, `item_form`, `is_path`, `file_templates`, `request_at`, `in_repo`, `collection_of`, `draft_title`, `awaits_discarded_line`, `add_discarded_line` |
| `request_checks` | Los checks de cada movimiento de un pedido sobre una copia de la raíz de datos del remoto, y las respuestas del programa de índice que leen | `show`, `steps_left`, `start_problems`, `in_progress_refusal`, `put_back_problems`, `drop_problems`, `repair_problems`, `birth_problems` |
| `request_moves` | Las operaciones de los commits de transición de un pedido y sus formas; los títulos y la forma de un commit dejado sin enviar | `move_operation`, `repair_operation`, `birth_operation`, `drop_operation`, `drop_dry_run`, `write_readmes`, `pending_shape`, `TITLES` |
| `request_merge` | El registro de un merge, como transición o como commit de la rama de trabajo | `merged_operation`, `merged_in_branch`, `merged_by_work`, `work_line` |
| `request_batch` | El archivado, y los movimientos de los pedidos que alcanzó una publicación, commiteados o en stage | `archive_operation`, `reached`, `release_operation`, `stage_release` |
| `requests` | El contrato del programa de índice para los pedidos, y los nombres de los cinco módulos de arriba | todos los de arriba |

Para usar uno solo, pon la carpeta que está encima de `./workbranch/` en `sys.path` e importa el módulo: solo se cargan
los módulos que necesita, y nada se ejecuta al importar. Una función llama a git y a los programas que recibe como lo
hace bajo la entrada:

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

Un módulo lanza `common.Refused` y `common.Usage` donde la entrada sale con `1` y `2`.

### Las librerías de la entrada

Los comandos de la entrada son los métodos de `entry.Entry`, construido a partir de un `profile.Profile`, la sesión
(`None`: una terminal) y `--dry-run`. Sus métodos comparten el estado de una ejecución (las líneas que dice, la última
línea que `open` retiene, el clon temporal de una raíz de datos propia mientras uno hace sus veces), así que cada
responsabilidad es una clase mixin en un módulo propio, con sus métodos movidos allí como estaban, y `Entry` las
compone; `usage`, `profile` y `entry_shared` van por separado. Un mixin importa solo `entry_shared` y los módulos de las
tablas de arriba, nunca `entry` ni otro mixin: llama a los métodos de los otros mediante `self`.

| Módulo | Qué hace | Nombres principales |
| --- | --- | --- |
| `usage` | El uso que imprime `--help`, byte a byte | `HELP` |
| `profile` | El archivo de perfil leído y comprobado, cada ruta resuelta | `Profile` (`program`, `requests_layout`, `readme_text`, `locked`), `PROFILE_KEYS`, `PROGRAMS` |
| `entry_shared` | Los nombres que comparten las partes de la entrada: el script de entrada, el patrón de un nombre de trabajo, los tipos de trabajo que `merged` rechaza, el texto de un rechazo | `ENTRY`, `NAME`, `MERGE_REFUSED`, `RELEASE_HEAD`, `shown` |
| `entry` | Una ejecución de la línea de comando, compuesta por los mixins de abajo | `Entry` (`say`, `warn`, `say_lines`, `saying`) |
| `entry_works` | Los trabajos, sus rutas y nombres, el pedido que registra un trabajo, el nombre de un pedido que recibe un comando | `Works`: `work_folder`, `work_paths`, `work_path`, `works`, `path_in`, `path_name`, `request_of`, `request_name`, `given_request` |
| `entry_data` | La raíz de datos y los commits de transición hechos en ella | `DataRoot`: `data_top`, `branch_copy`, `data_branch`, `data_remote`, `transition`, `transition_from_head`, `committed`, `show` |
| `entry_own_clone` | El clon temporal del remoto de una raíz de datos propia, y un pedido escrito a mano llevado dentro | `OwnClone`: `own_clone`, `by_hand`, `carry`, `follow_checkout`, `next_open` |
| `entry_open` | `open` (un repositorio, o `--repos` en pasos con nombre), los puntos, y lo que un open comprueba, instala y registra | `Open`: `open`, `open_several`, `check_repo`, `check_branch`, `reopen`, `point`, `hook_command`, `send` |
| `entry_start` | `start`, y el inicio o el nacimiento del pedido de `open --request` | `Start`: `start`, `start_request`, `own_open_move`, `start_checked`, `start_first`, `start_own`, `born_own` |
| `entry_moves` | `repair`, `drop`, `archive`, y la ruta de rama de trabajo en que se commitea un movimiento | `Moves`: `repair`, `drop`, `archive`, `operation_path`, `move_in_path`, `branch_move`; `item_slug` |
| `entry_flow_paths` | La ruta de un camino de bajada y una ruta de release | `FlowPaths`: `open_way_down`, `open_release`, `way_down`, `carry_merge` |
| `entry_status` | `status` y `stop-check` | `Status`: `status`, `survey`, `path_states`, `release_line`, `stop_check` |
| `entry_paths` | `run`, `push`, `leave`, `record`, `language` y `hook` | `PathCommands`: `run`, `push`, `push_path`, `leave`, `record`, `language`, `hook` |
| `entry_close` | `close`, `held`, `discard` y `start-over` | `Close`: `close`, `held`, `discard`, `put_back`, `start_over` |
| `entry_merged` | `merged`, y los checks de un pedido antes de registrar su merge | `Merged`: `merged`, `judged_sha`, `steps_refused`, `delivered_status`, `path_index` |
| `entry_index` | `index`, el programa de índice ejecutado sobre la raíz de datos | `Index`: `index`, `fetch_view`, `index_steps`, `index_works`, `session_names`; `index_command_at` |
| `entry_release` | `release`: los movimientos de los pedidos que alcanzó una publicación | `Release`: `release`, `release_commit`, `release_stage`, `release_check` |
| `entry_steps` | `step start`, `step done` y `step range` | `Steps`: `step`, `step_start`, `step_done`, `step_range`, `reset_steps` |

Para usarlos solos, construye el perfil y la entry, y luego llama a un método; un comando recibe los campos que le da
`workbranch.py`, como un `argparse.Namespace`, y devuelve el exit code. `repair`, `merged`, `drop`, `archive` y
`release` sin `--stage` ni `--check` se ejecutan dentro de `entry.own_clone()`, como los ejecuta la entrada:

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

## Los movimientos del índice

Un movimiento del índice de pedidos y planes (un inicio, el nacimiento de un pedido en curso, una devolución, un drop,
un archivado, una reparación, un merge registrado, un registro de paso, los pasos definidos, un start over, los
movimientos de un release) nunca es un commit en la rama base de un checkout en el que trabaja una persona u otra
sesión:

- una raíz de datos guardada en el repositorio de trabajo (`in: work`): el movimiento es un commit de una rama de
  trabajo, comprobado con el `shape` del programa de índice antes de que `HEAD` se mueva y enviado después de su escaneo
  de secretos. El inicio y el nacimiento (`open --request`, `open --request --new`) son el primer commit de la rama
  nueva, con sus checks hechos sobre la base del remoto antes de crear nada, en una copia que conserva los tracking refs
  de la raíz, de modo que la vista en curso del programa de índice rechaza un pedido que otra rama de trabajo tiene en
  curso (el rechazo del movimiento allí, que nombra la rama); la devolución (`discard`) se commitea en la rama del trabajo
  antes de que la carpeta desaparezca, con una línea de atención cuando la base tiene el pedido en curso; drop, archive y
  repair van en el trabajo indicado (`--work`) o en uno abierto para ellos; `merged` en la rama del trabajo, con su cuerpo
  nombrando el trabajo, sin commitear nada cuando la base tiene el pedido entregado por otro trabajo. La raíz y su rama
  base nunca se mueven. Un archivo del movimiento con cambios sin commitear en esa ruta rechaza, nombrándola como
  `the clone <path>` y el comando que volver a ejecutar. Un merge de la base que se detiene solo en los archivos de ítems
  indexados (`step start`, o un `git merge -m <message>` dado a `run`) se completa con las rutas del índice, cada ítem
  conservado donde lo nombra el índice mezclado, una línea `resolved:` cada uno.
- una raíz de datos en un repositorio propio (`in: own`) con remoto: el movimiento se hace en un clon temporal de ese
  remoto, en su rama tal como la tiene el remoto, se escanea en busca de secretos y se envía desde allí. Nada del
  checkout va con él: ni un commit que su remoto no tiene, que un movimiento nunca envía, ni un cambio sin commitear (de
  otra sesión, incluido un `index.json`), que nunca detiene un movimiento. La única excepción es un pedido que una
  persona escribió a mano: solo su archivo y su entrada van primero, en un commit propio,
  `chore(requests): add <name>`. Después el checkout recibe un fast-forward cuando no tiene nada sin commitear; si no,
  queda como estaba, `HEAD` y archivos, con una línea de atención (`holds commits its remote lacks`, o
  `could not fast-forward to the pushed commit (changes not committed in <files>)`). Un remoto que no puede traerse, un
  secreto o un push que rechaza hacen que el comando se rechace y no cambie nada. Un pedido que el checkout solo tiene en
  un commit que su remoto no tiene se rechaza, nombrando el push. `open --request` comprueba el inicio, con la vista en
  curso, y escanea un borrador `--new` en busca de secretos antes de que se abra ninguna ruta; `merged` dice cuando otro
  trabajo entregó el pedido, y commitea solo primero un archivo editado a mano en to do; un `release` toma los commits del
  checkout sobre los archivos de los pedidos que mueve; `index next`, `eligible` y `status` traen primero el remoto, con
  una línea de atención cuando no pueden. Sin remoto, el movimiento es un commit de la rama del checkout hecho a partir
  de lo que contiene `HEAD`; el cambio sin commitear de otra sesión nunca lo detiene y queda encima (un `index.json`
  mezclado y nombrado, el archivo de un ítem movido se mueve con su edición). `open --request` sobre una raíz de datos
  que no es un repositorio git rechaza antes de abrir ninguna ruta.
- el borrador de `open --request <name> --new <draft>`, sea cual sea la raíz de datos: un archivo bajo la carpeta
  `requests/` junto a la carpeta de trabajos; cualquier otra ruta se rechaza antes de crear nada.

El detalle: [./docs/guide/workbranch.md](../../../../../components/scripts/docs/guide/workbranch.md), "The moves of the
index".

## Aún no cumplido

Lo que piden las reglas de [./docs/architecture.md](../../../../../components/scripts/docs/architecture.md) y
[./docs/components.md](../../../../../components/scripts/docs/components.md) y este componente todavía no hace: nada.
