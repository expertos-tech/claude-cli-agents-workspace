<!-- source: components/scripts/aiwp-cmds/README.md sha256:759fb94b9460721e483717caf11585630f7b6b52e2a2f745af1d21679dd9d6cb -->

# aiwp-cmds

El comando de rama de trabajo: una línea de comando sobre los componentes de esta carpeta, la misma para cualquier
disposición. Abre, ejecuta, hace push, cierra y registra ramas de trabajo, inicia y descarta pedidos y consulta el
índice de pedidos y planes.

- Lee la línea de comando y despacha. Lo que cubre un componente es del componente, llamado por su ruta: la rama de
  trabajo, su registro, sus hooks y sus commits de transición son de [workbranch](../workbranch/README.md).
- Lo que difiere entre dos llamadores es un dato del perfil recibido (`--profile`): dónde están los trabajos, si el
  repositorio es la raíz o se indica, dónde viven los pedidos, qué programas responden. Nada pregunta quién es el
  llamador.
- Un comando que solo tiene un lado (sus copias Docker, su gate, su publish) es un programa que nombra el perfil.
- Todo lugar viene del perfil, y cada script de un lado recibe sus lugares como opciones que da el perfil: ejecutado
  desde cualquier carpeta, trabaja sobre lo que da el perfil. Desde su propia carpeta un archivo solo halla su propio
  código. Del entorno de la sesión solo lee las variables que nombra el perfil (`caller.session_env`, `agent_env`,
  `locks`).
- La sesión de una llamada viene de [session-env](../session-env/README.md), por su ruta en la carpeta de componentes
  del perfil (`caller.scripts`): su `query --id-env` lee el id en la variable que nombra `caller.session_env`
  (`aiwp-cmds.sh`, `lib/order_bridge.py`, `lib/release.py`), y su `query --env --program` dice si hay una sesión en
  ejecución, con la variable y el programa de los `locks` del perfil (`lib/order_bridge.py`). El comando no tiene una
  regla de sesión propia.

El producto lo ejecuta mediante `scripts/aiwp-cmds.sh` de una instalación y el mantenimiento del repositorio que
contiene esta carpeta mediante `bash scripts/caw-work.sh`, ambos con `AIWP_COMPONENTS` nombrando la carpeta de
componentes.

Cómo ejecutarlo: [./docs/guide/aiwp-cmds.md](../../../../../components/scripts/docs/guide/aiwp-cmds.md).

## Qué contiene

| Archivo | Qué es |
| --- | --- |
| `./aiwp-cmds/aiwp-cmds.sh` | La entrada |
| `./aiwp-cmds/usage.txt` | El uso, con los bloques que activa un dato del perfil |
| `./aiwp-cmds/lib/caller.py` | Lee los campos `caller` del perfil: lugares, repositorios, comandos de un lado, uso |
| `./aiwp-cmds/lib/flow_bridge.py` | El programa del git flow de un lado, `check-push` respondido por [flow](../flow/README.md) |
| `./aiwp-cmds/lib/index_bridge.py` | El programa de índice de un lado, en los términos en que lo pregunta `workbranch` |
| `./aiwp-cmds/lib/names_bridge.py`, `scan_bridge.py`, `points.py` | Los nombres de sesión, el escaneo de secretos y los puntos de un lado |
| `./aiwp-cmds/lib/side-common.sh`, `side_facts.py` | Lo que comparten los tres scripts de abajo: mensajes, límites de tiempo, los lugares del perfil |
| `./aiwp-cmds/aiwp-stack.sh`, `lib/stack-*.sh` | Copias Docker, playgrounds, el deploy y el rollback de un stack final |
| `./aiwp-cmds/aiwp-notes.sh` | Las líneas de estado después de un open |
| `./aiwp-cmds/caw-publish.sh`, `lib/publish-parts.sh` | Lo que un cambio de un repositorio de herramientas publica en esta máquina |
| `./aiwp-cmds/lib/release.py`, `order_bridge.py`, `pr_bridge.py` | Las publicaciones, mediante [publication](../publication/README.md), las órdenes de la persona de una sesión entregadas a él, y el pull request de una rama protegida; `release.py` es solo la línea de comando de las publicaciones, lo que hace cada una está en los módulos de al lado ("Librerías") |
| `./aiwp-cmds/lib/release_*.py`, `promote_*.py`, `fix_*.py`, `down_*.py`, `adoption.py` | Las librerías de las publicaciones, cada una usable sola ("Librerías") |
| `./aiwp-cmds/lib/direct.py` | La promoción directa de `developer` a `main` de los repositorios de un tipo (el `custom/` del producto), en una llamada: su despacho, su plan, sus commits de versión y su publicación (`promote main <target>...`) |
| `./aiwp-cmds/lib/fix_record.py` | El registro de un fix sin ruta, el camino de bajada que deja pendiente una adopción de `qa`, que baja `bugfix down <work>` |
| `./aiwp-cmds/aiwp-version.sh`, `caw-version.sh`, `caw-plan-qa.sh`, `caw-plan-main.sh`, `caw-plan-fix-qa.sh`, `caw-plan-fix-main.sh`, `caw-plan-down-fix.sh`, `caw-plan-down-main.sh` | El commit de versión de cada lado (de `qa` y de `main`, el join de una primera producción, el árbol de un cierre de ciclo, un fix) y los planes de prueba del mantenimiento, entre ellos un paso de un camino de bajada resuelto en su ruta (de un fix: las validaciones; del cierre de una producción: con las pruebas de las áreas de los archivos adaptados) |
| `./aiwp-cmds/lib/down_version.py` | La versión de cada paso del camino de bajada de un fix y el merge driver de un changelog, para ambos lados, mediante el `flow-bugfix.py` del lado |
| `./aiwp-cmds/aiwp-migration.sh` | Los registros de migración de un fix, para ambos lados, mediante el `flow-migration.py` del lado y su librería: en su open, en su versión, una vez publicado, en cada paso de su bajada y al final, y `bugfix migration` |
| `./aiwp-cmds/aiwp-documents.sh` | La prueba de documentos de una producción, para ambos lados: el lugar y las referencias de los documentos, y después su estándar |
| `./aiwp-cmds/profiles/<name>.json` | Los dos perfiles: `product` y `maintenance` |
| `./aiwp-cmds/tests/` | Las pruebas unitarias (`test_command_*.py`, su apoyo `command_support.py` y `scratch.py`) y `test-side-scripts.sh`, los scripts de un lado con stubs |

## Librerías

Cada módulo de Python de `./aiwp-cmds/lib/` es una librería usable sola, entre ellos los bridges y programas. Un
programa (`--help`) se ejecuta por su ruta; una librería no ejecuta nada al importarse. Cada uno recibe como parámetros
aquello sobre lo que trabaja: el perfil (`caller.Profile`) y, para las publicaciones, el contexto de una llamada, `ctx`.
Su docstring dice qué hace y cómo usarlo solo, con un ejemplo.

| Módulo | Qué hace | Funciones principales |
| --- | --- | --- |
| `caller` | Los campos `caller` del perfil: lugares, repositorios, los comandos de un lado, el uso | `Profile`, `settings`, `repositories`, `usage_text`, `Usage`, `Refused` |
| `flow_bridge` | El programa del git flow de un lado, `check-push` respondido por [flow](../flow/README.md) (un programa) | `main` |
| `index_bridge` | El programa de índice de un lado, en los términos en que lo pregunta `workbranch` (un programa) | `Bridge`, `entries_of`, `shape` |
| `names_bridge`, `scan_bridge`, `points` | Los nombres de sesión, el escaneo de secretos de un rango y los puntos de un lado (programas) | `main`, `words_of` |
| `side_facts` | Los datos de un perfil que necesitan los scripts de un lado (un programa) | `settings`, `final`, `base_of` |
| `order_bridge` | Las órdenes de la persona de una sesión entregadas a publication como su archivo de orden, gastado cuando él lo dice | `check`, `run`, `spent`, `session_env` |
| `pr_bridge` | El pull request de una rama protegida, mediante el programa que nombra el perfil (un programa) | `main`, `body` |
| `fix_record` | El registro de un fix sin ruta, el camino de bajada que deja pendiente una adopción de `qa` | `record`, `read`, `folder` |
| `down_version` | La versión de cada paso del camino de bajada de un fix y el merge driver de un changelog (un programa) | `down`, `driver`, `step` |
| `direct` | La promoción directa de `developer` a `main` de los repositorios de un tipo | `is_direct`, `promote`, `listing`, `no_qa` |
| `release_basics` | `Exit` y `refuse`, una llamada a git, la ejecución de un programa, el fetch, la punta de una rama del remoto, la fecha según el reloj del perfil (`caller.publication.date`) | `git`, `rev`, `shows`, `captured`, `refuse`, `fetch`, `remote_tip`, `today`, `repo_word` |
| `release_context` | El contexto de una llamada: el perfil, la sección de publicación, los argv de los programas que ejecuta, la carpeta de locks, los logs y el archivo de flujo de un repositorio, la ruta de una rama protegida, el check de la orden | `CallContext`, `lock_folder` |
| `release_log` | Los logs de una publicación como los leen las promociones: el commit de versión registrado, la prueba de un commit, un pass en el ciclo aún abierto, el commit que llevó un pull request | `read_log`, `logged`, `version_logged`, `main_version_logged`, `version_under`, `built_on`, `proven`, `merged_ref`, `passed_in_cycle`, `proof_target` |
| `release_plans` | El plan de una prueba (un archivo de un comando `--test`, o el programa del perfil), las filas de un plan de release, las líneas `key=value` del programa de versión | `write_plan`, `plan_program`, `plan_rows`, `plan_commands`, `version_lines` |
| `release_programs` | Lo que recibe una publicación para un repositorio: su programa de cierre, merge drivers, programa de bajada, serie arrastrada; la prueba de documentos y los comandos de lockfile | `close_program`, `merge_config`, `down_program`, `fix_merge_config`, `carried_series`, `documents`, `lock_commands` |
| `release_steps` | Una publicación ejecutada con la orden de la sesión, el rechazo a mitad de camino de un dry run, la parada ante pull requests abiertos, los pedidos movidos | `publish_step`, `resumes`, `left_pending`, `release_requests`, `index_in` |
| `release_closing` | El check de cierre una vez publicado, como los comandos de hoy cierran una | `promotion_closing`, `flow_closing`, `production_closing`, `session_closing` |
| `fix_work` | El fix de un trabajo: sus rutas y repositorios, el lock de merge de su rama, lo que decidió y su log, sus tags | `fix_paths`, `fix_state`, `fix_keep`, `fix_log`, `fix_tags`, `own_commits`, `recorded_fix` |
| `fix_migration` | Los registros de migración de un fix en cada punto de `bugfix`, que nunca lo detienen | `migration_point`, `migration_argv`, `HOLD` |
| `down_paths` | Las rutas de un camino de bajada: el paso en que se detuvo una publicación, los pasos en espera, una ruta abierta y probada | `waiting_steps`, `way_down_paths`, `conflict_in`, `open_path`, `path_entry`, `path_prove` |
| `down_steps` | El camino de bajada de un fix publicado paso a paso, el fix terminado; `bugfix analyze`, `migration`, `regularize` | `run_down`, `down_repo`, `way_down_rest`, `fix_done`, `bugfix_analyze`, `bugfix_regularize` |
| `promote_program` | `promote qa`, `prove` y `--plan` donde la versión es por `program`: los repositorios, el plan de release, los commits de versión, su prueba y publicación | `program_open`, `program_prove`, `program_publish`, `program_listing`, `program_plan`, `program_repos` |
| `promote_main` | `promote main` donde la versión es por `program`: los commits de versión de main, después cada uno publicado con el cierre de su ciclo, una función por paso | `program_open_main`, `program_publish_main`, `production_rows`, `production_dry_runs`, `production_requests` |
| `promote_session` | `promote qa\|main` y `prove` donde la versión es por `session`: la ruta de release, su prueba, su publicación | `session_open`, `session_prove`, `session_publish`, `release_entry` |
| `release_fix` | Los fixes hechos dentro de una promoción, sobre su commit de versión: la ruta de release de un repositorio dado (`--fix`), lo que deben contener (el changelog, ninguna raíz de datos), el commit que publica una promoción | `fix_open`, `fix_ready`, `standing`, `changelog_entries`, `data_root_untouched`, `resumed_fixes` |
| `github_release` | La release que una producción deja en GitHub, una por cada tag final de una serie que nombra el perfil, con las secciones del changelog de esa publicación como notas; nunca un rechazo | `releases`, `notes`, `previous_final`, `changelog_of` |
| `fix_publication` | Las piezas de la publicación de un fix: su versión, su prueba, si está publicado, el escaneo de secretos, el argv del `fix` de publication | `fix_version_line`, `fix_prove`, `fix_tagged`, `scan_leaving`, `fix_words`, `published_point` |
| `fix_publish` | `bugfix plan`, `bugfix publish` y `bugfix down`, por `program` y por `session` | `program_fix_plan`, `program_fix_publish`, `session_fix_plan`, `session_fix_publish`, `bugfix_down` |
| `adoption` | `qa <repo>`: la adopción de `qa`, y el camino de bajada que deja pendiente registrado como un fix sin ruta | `adopt`, `adoption_down` |
| `release` | La entrada de las publicaciones: su línea de comando, el despacho, los exit codes; `Context`, la llamada con la ejecución de esa misma llamada bajo los locks (`under_locks`); los pocos nombres que `direct` toma de ella (`captured`, `refuse`, `publish_step`...), importados por nombre | `main`, `promote`, `prove`, `bugfix`, `Context` |

Las librerías de shell, cargadas con source y nunca ejecutadas: `side-common.sh` (lo que comparten los scripts de un
lado), `stack-*.sh` (las partes de `aiwp-stack.sh`) y `publish-parts.sh` (de `caw-publish.sh`).

Los módulos de las publicaciones, de `release_basics` a `adoption`, importan solo los módulos que están por encima de
ellos en la tabla, nunca `release.py`. Para usar uno solo, pon `./aiwp-cmds/lib/` en `sys.path` e impórtalo; una función
imprime, ejecuta git y los programas del perfil, y rechaza (`release_basics.Exit`, diciendo su motivo) como lo hace bajo
la entrada:

```python
import sys

sys.path.insert(0, '/opt/scripts/aiwp-cmds/lib')
import caller
import release_closing
import release_context
import release_log

ctx = release_context.CallContext(caller.Profile('/srv/ws/profile.json'), '', False, True)
try:
    src = '/srv/ws/projects/billing-api'
    proof = release_log.proven(ctx.log(src, 'qa'), 'c0ffee0123456789c0ffee0123456789c0ffee01')
    missing = release_closing.flow_closing(ctx, [('projects/billing-api', src)], ('qa', 'developer'), True)
finally:
    ctx.close()
```

Una función que toma los locks de los repositorios (`program_open`, `program_publish_main`, `session_publish`,
`program_fix_publish`, `bugfix_down`, `adopt` con `--create`...) ejecuta esa misma llamada de `release.py` de nuevo bajo
ellos (`Context.under_locks`), así que necesita `release.Context`; creado con `held` true, una llamada ya bajo los locks,
se ejecuta donde está. `release_context.CallContext` sirve a toda función que no toma ningún lock.

## No hecho aquí

- `down`, `migration` y `regularize` ahora son formas de `bugfix` (`bugfix down`, `bugfix migration`,
  `bugfix regularize`): cada uno lo dice, exit `2`.
- `--dry-run` de los scripts de un lado (`aiwp-stack.sh`, `aiwp-notes.sh`, `caw-publish.sh`): la entrada lo rechaza
  para los comandos que los llaman.
- El merge driver de los registros de migración en una ruta nueva (`merge.aiwp-migration`), que llega con esas
  publicaciones.
- El índice es el que cada lado tiene hoy (`caller.programs.index`), detrás de `index_bridge.py`: el componente
  [index](../index/README.md) no lee los datos de esos índices.
- `caw-publish.sh` toma el workspace instalado de la variable que nombra su `--installed-env` cuando está definida, si
  no de `--installed` (`~/` la carpeta home), y el programa de una instalación de prueba de la variable de
  `--test-install-env`: lugares dados por una variable, como hace el comando actual del mantenimiento.
- Los planes de la prueba del mantenimiento (`caw-plan-*.sh`) ejecutan `scripts/check.sh` y `scripts/proofs.py` del
  worktree que reciben, y `caw-plan-main.sh` nombra las series `vm` y `v`: un plan es un ejecutable
  (`caller.publication.plans`), que no recibe opciones.
- Los nombres de la cadena del flujo (`developer`, `qa`, `main`) son la gramática de las publicaciones
  (`promote qa|main`, `bugfix`, `deploy developer|main`, las ramas inferiores de un fix de `main`), la cadena de
  `caller.publication.flow`.
