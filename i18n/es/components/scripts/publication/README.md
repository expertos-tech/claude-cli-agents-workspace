<!-- source: components/scripts/publication/README.md sha256:fd45a5d77eb648e14601a3463e50dcb94ee6a679f51dc7f2287207742a06dffb -->

# publication

La publicación de un git flow: mueve una cadena de ramas en un remoto (`developer → qa → main`, los nombres son una
entrada) con sus tags de versión, y nunca reescribe lo publicado.

- Una promoción mueve una rama a la punta de la rama de abajo, un fast-forward, con su tag (`v1.2.0-rc.1` en `qa`,
  `v1.2.0` en `main`, las plantillas son una entrada), rama y tag en un push atómico.
- Un fix mueve una rama por encima de la primera a un commit construido sobre su punta, con su tag, y lo baja a cada
  rama inferior (un fast-forward, o un merge commit hecho desde objetos git), todo en el mismo push atómico. Un camino
  de bajada que entra en conflicto queda pendiente, con los comandos para que la persona lo resuelva.
- Mientras hay un camino de bajada pendiente (una rama tiene commits que la rama de abajo no tiene), un fix y una
  promoción se rechazan.
- Un fix que recibe su rama de trabajo (`fix --branch <work branch>`, nunca una rama de la cadena ni un tag) la borra en
  el remoto una vez publicado (después del push, o después del merge de su pull request), con un push simple de su
  borrado, solo cuando el destino remoto contiene el commit publicado; el check de cierre comprueba que ya no está. Sin
  ello, como antes.
- Un fix, y un camino de bajada que resolvió una persona (`down --into`), cuyo `--ref` arrastra el trabajo de otra rama
  (commits de una rama por debajo del destino que el destino no tiene) se rechaza antes de comprobar su orden y antes de
  que nada se mueva.
- La versión sale del changelog en el commit publicado: su primer título de versión, nunca una sección `Unreleased` con
  entradas, y nunca una versión que no sea más nueva que la última publicada.
- Solo se publica un commit cuya prueba planificada pasó y quedó registrada: el plan, un programa recibido como entrada,
  se ejecuta en un worktree temporal del commit contra la punta sobre la que se publicará, y su resultado se registra en
  el commit en un notes ref. Un plan que deja cambiado un archivo rastreado del worktree falla. Una prueba no ejecutada
  (`prove --untested`) se registra como `untested`, nunca como pass: una publicación la acepta solo cuando también
  recibe `--untested`, y lo dice.
- Nunca un push forzado: cuando haría falta uno, se detiene, dice por qué e imprime el comando para que lo ejecute la
  persona.
- Un check de cierre, de solo lectura, dice qué falta todavía después de una publicación (un commit que no está en una
  rama, un tag ausente o en otro lugar, un camino de bajada pendiente, una rama todavía en el remoto, un cambio sin
  commitear); toda publicación termina con él, y uno que falla hace que el comando salga con 1, sin deshacer nada.
- Un lock por repositorio (`--lock <folder>`, una carpeta creada con `mkdir`), que otro programa también toma mediante
  el comando `lock`: una ejecución se rechaza mientras lo tiene un proceso vivo, y se toma el lock de un proceso que ya
  no existe.
- Un log de la ejecución (`--log <file>`), una línea por paso, para que el mismo comando retome una ejecución detenida
  después de su push y antes de su tag (un fix también cuando su push nunca llegó al log), y un camino de bajada halla
  su fix con la rama del fix ya borrada.
- Los tags del llamador (`--tag <name>`, repetible): varias series en una publicación, cada una comprobada aquí y en el
  remoto antes de que nada se mueva, un tag que el remoto ya tiene sobre ese commit queda fuera del push; cada uno se
  crea con el mensaje de una línea del llamador (`--tag-message <name>=<text>`), o con su nombre como mensaje.
- El commit de versión del llamador (`promote --ref <sha>`): un commit sobre la punta remota de la rama de abajo, asunto
  `chore(release): <tags>`; la rama de abajo y el destino se mueven a él junto con los tags, en un push atómico, lo que
  el remoto ya tiene queda fuera; `--from <path>` lo trae antes desde una ruta de rama de trabajo. Los fixes hechos
  sobre él antes de la publicación, en una línea: `<sha>` el último de ellos, probado, con una línea `fix: ...` cada
  uno. La primera producción de una última rama que tiene commits que el candidato no tiene: el commit de versión puede
  construirse sobre un join de las dos puntas remotas con el árbol del candidato (`join: ...`, una primera producción),
  publicado como cualquier commit de versión. Un candidato que la rama de abajo dejó atrás
  (`promote --to <last> --ref <sha>`, `<sha>` en el historial de la rama de abajo y conteniendo la última rama, o un
  commit sobre él, el commit de versión de la producción): solo la última rama se mueve a él con sus tags, la rama de
  abajo conserva los commits posteriores al candidato (`kept: ...`); un commit de versión baja con el close merge de
  `--close`, o queda pendiente (`way down left: ...`).
- La orden de una persona (`--order <file>`): una publicación se ejecuta solo cuando el archivo contiene una orden de su
  tipo y destino, lo bastante reciente y sin gastar, y la gasta solo después de su push y de un check de cierre
  superado; `order-check` responde la misma pregunta y no escribe nada. `--order-target <word>` (repetible) admite un
  destino que no es rama en su lugar (`merge`, una orden para cada comando de un fix), y `--order-work <name>` rechaza
  una orden que nombra otro trabajo; con cualquiera de las dos, la orden más nueva del tipo es la que se juzga, así que
  una orden más nueva de otro destino rechaza.

- Una rama protegida (`--pull-request <program>`): el commit va a una rama lateral y el programa abre un pull request,
  sin publicar ni etiquetar nada; el mismo comando ejecutado de nuevo después del merge (también un squash merge)
  etiqueta lo integrado, publica el resto en un push atómico (con el camino de bajada de un merge commit) y borra las
  ramas laterales; un camino de bajada o un cierre hacia una rama protegida inferior va por su propio pull request,
  esperado y completado de la misma forma, salvo en un fix: el --on y los pasos por encima de la rama protegida se
  publican en un nuevo push atómico, y la rama protegida y las de abajo quedan retenidas, como con `--hold-down`, para
  un `down --pull-request` posterior, en su primera ejecución y en la repetición después de integrarse el pull request
  de --on; una rama lateral integrada de una publicación anterior con otro `--ref` se rechaza, con el comando que la
  completa.
- Los merge drivers del repositorio (`--merge-config <file>`): los merges de un camino de bajada y los merges que juzgan
  un squash merge los aplican, con los attributes leídos del commit en el que se hace el merge; un driver que falla es
  un conflicto. Con `--merge-attributes <file>`, las líneas `<pattern> merge=<name>` del llamador, cada nombre un driver
  de `--merge-config`, se leen sobre esos attributes, sin escribirse nunca en el repositorio; una línea de otra forma o
  un nombre sin driver es exit 2.
- Las ramas locales (`--follow-local`): después del push, cada rama local publicada lo sigue (creada, o un
  fast-forward); una con commits que el remoto no tiene, o un movimiento que falla, es una línea de atención y se deja
  como está.
- El cierre de una producción (`promote --to <last> --close [--close-program <program>]`): cada rama inferior se cierra,
  en el mismo push atómico, sobre la nueva punta de la rama que está justo encima (la que está justo debajo de la
  última, sobre el commit final), con un fast-forward, un close commit cuyo árbol imprime el programa, o el merge de un
  camino de bajada; una rama más abajo cuyos commits un join contiene sin su código (su punta un ancestro del final, no
  de la rama de encima como estaba) recibe un close commit, con el árbol del programa o el suyo; los fixes que el final
  contiene sobre su commit de versión se fusionan en la punta que recibe el programa, así que ninguno se pierde; un
  programa que falla detiene todo antes de cualquier push; una rama cuyo cierre entra en conflicto se deja a una
  persona, el resto se publica, exit 1; ejecutado de nuevo, `already closed`.
- Un repositorio sin remoto (`"remote": null` en el flujo): sus ramas y tags locales son los publicados, llamados
  `local`; cada ref se mueve con su propio `git update-ref`, una rama con su valor antiguo, un tag solo cuando no
  existe, y cuando uno falla los ya movidos se devuelven, así que no se publica nada; los mismos checks y líneas.
- Una rama que el remoto no tiene (`adopt --branch <name> --at <rev>`): se crea en un commit que la rama de encima
  contiene, con un push simple de creación, y se vuelve a leer (movida por otra persona mientras tanto: se rechaza); si
  ya está en ese commit, nada se mueve; en otro lugar, se rechaza.
- El fin de un camino de bajada (`"descent": "down/{tag}"` en el flujo, opcional): un camino de bajada a la rama más
  baja (`down`, y el camino de bajada de un fix en el propio push del fix) crea un tag de bajada anotado de la versión
  que lleva (`--carries`, si no el tag de versión más nuevo del commit que trae) sobre el commit que recibe esa rama, en
  el mismo push; un camino de bajada cuyo pull request se integró por squash lo crea sobre el commit que recibió la
  rama. Cada juicio sobre un camino de bajada cuenta entonces que una rama contiene la de encima solo por ascendencia o
  por esos tags de bajada, nunca por el contenido de la rama: un squash merge sin tag de bajada deja el camino de bajada
  pendiente. Un tag de bajada que un paso anterior creó sobre un commit que la rama contiene se conserva, nunca se
  vuelve a crear, y un tag de bajada nunca es una versión. Sin la clave, todo como antes.
- La versión de cada paso de un camino de bajada (`fix` o `down` con `--down-program <program>`): después del
  fast-forward o merge de cada paso, el programa del llamador, informado de los tags de versión que lleva el paso, le da
  sus tags con sus mensajes, un árbol (el commit del paso rehecho con él) y líneas que imprimir; todo va en el mismo
  push atómico, comprobado como cualquier tag, y con `descent` el tag de bajada lleva la versión que tomó el paso de
  encima. Un programa que falla rechaza la publicación, sin enviar nada. Sus respuestas se guardan: una repetición de
  una publicación detenida a la mitad las toma de su registro, y un paso que va por pull request guarda la suya, así que
  la repetición después del merge etiqueta el commit que recibió la rama; nunca se pregunta dos veces al programa por un
  paso. Sin él, todo como antes.
- Un camino de bajada hecho a mano por una persona (`regularize --upper <b> --lower <b>`): cuando la rama inferior ya
  contiene los cambios de la superior (su merge da su propio árbol), el tag de bajada se crea en su punta y se envía
  solo; un camino de bajada ya hecho no mueve nada; cualquier otra cosa se rechaza, nombrando los archivos que el merge
  cambiaría.
- Un remoto que no admite push atómico (mensaje del propio git: el servidor no lo anuncia): los mismos refs van de uno
  en uno, primero las ramas, luego cada tag, cada uno comprobado en el remoto antes del siguiente, así que un tag nunca
  apunta a un commit fuera de su rama; las ramas laterales de `--pull-request` y su borrado también van de uno en uno.
  Una repetición del mismo comando después de una parada lee el remoto como estaba antes, publica los mismos refs (un
  merge que rehace se reemplaza por el registrado), omite lo que ya está en el remoto en el sha correcto y se detiene,
  sin mover nada, cuando un ref está allí en otro sha; luego termina como cualquier publicación (el log, el check de
  cierre, la orden). Un remoto que admite push atómico se publica en un push atómico, como siempre.

Cómo ejecutarlo: [./docs/guide/publication.md](../../../../../components/scripts/docs/guide/publication.md).

## Qué contiene

Su entrada, `./publication/publication.py`, la línea de comando que un llamador ejecuta por su ruta, y detrás un paquete
de Python, `publication`, un módulo por responsabilidad ("Librerías"). Solo la librería estándar.

| Archivo | Qué es |
| --- | --- |
| `./publication/publication.py` | La entrada: su uso (`--help`), el despacho de cada comando, las entradas de una ejecución comprobadas, los exit codes |
| `./publication/__init__.py` y los módulos de al lado | Las librerías, cada una usable sola ("Librerías") |
| `./publication/test-publication.sh` | Sus pruebas: el runner, que construye un repositorio (`billing-api`) y su remoto bare una vez, dentro de la carpeta que recibe (`--tmp`), y carga los casos |
| `./publication/tests/helpers.sh` | Los helpers de los casos: los checks y sus recuentos, la ejecución de la entrada, el mundo de cada caso devuelto por git |
| `./publication/tests/<group>.sh` | Los casos, un archivo por grupo, cargados por el runner en orden |

## Librerías

Cada módulo recibe como parámetros aquello sobre lo que trabaja (un repositorio, un flujo leído por `flow.load_flow()`,
el estado del remoto leído por `remote.remote_state()`, las opciones de una ejecución como un namespace con los nombres
de la línea de comando) e importa solo los módulos de debajo, nunca la entrada. Su docstring dice qué hace y cómo usarlo
solo, con un ejemplo.

| Módulo | Qué hace | Funciones principales |
| --- | --- | --- |
| `common` | Los errores (`Refused`, exit 1; `Usage`, exit 2), llamadas a git, llamadas de red dentro de un límite de tiempo | `git`, `git_network`, `network`, `resolve`, `ancestor`, `has_commit`, `ref_ok`, `absolute`, `attention` |
| `state` | El estado de una ejecución que comparten los módulos, cada dict vacío hasta que una ejecución lo llena | `HALFWAY`, `MESSAGES`, `ANSWERS`, `KNOWN` |
| `flow` | Las entradas: el repositorio y el archivo de flujo, la identidad de un plan, una plantilla de tag rellenada | `load_flow`, `check_repo`, `plan_identity`, `tag_name` |
| `record` | El registro de una publicación detenida a la mitad, para que el mismo comando la termine | `halfway`, `load_record`, `save_record`, `drop_record`, `as_before` |
| `remote` | Lo que tiene el remoto, leído con un `ls-remote`; un commit traído desde una ruta | `remote_state`, `read_remote`, `remote_refs`, `remote_objects`, `fetch_from` |
| `merges` | Merges hechos desde objetos git, los merge drivers del llamador, un squash merge reconocido, los objetos de un dry run | `merge`, `merge_tree`, `took`, `Quarantine`, `merge_config`, `merge_attributes` |
| `local_branches` | `--follow-local`: las ramas y tags locales llevados a lo publicado | `follow_local`, `follow_branch`, `follow_tag`, `checked_out` |
| `lock` | Un lock por repositorio que cualquier programa puede tomar, liberado termine como termine la ejecución | `holding`, `take`, `release`, `run_lock` |
| `log` | El log de los pasos de una publicación, para retomar una ejecución detenida a la mitad | `log_read`, `log_append`, `logged`, `unfinished`, `run_log` |
| `order` | La orden de la persona que necesita una publicación, hallada, comprobada y gastada una vez | `order_line`, `order_take`, `order_spend`, `check_order`, `run_order_check` |
| `tags` | Los tags que da un llamador, comprobados aquí y en el remoto; objetos de tag anotado creados sin ref | `caller_tags`, `make_tag`, `tag_message` |
| `descent` | Los caminos de bajada: lo que a una rama le falta de la rama de encima, tags de versión y de bajada | `pending`, `held_down`, `is_version`, `is_descent`, `with_descents`, `carried_versions` |
| `versions` | La versión del changelog y el tag de una publicación; un commit que arrastra el trabajo de otra rama se rechaza | `version_at`, `next_tag`, `tags_of`, `carried` |
| `proofs` | La prueba de un commit: un plan ejecutado contra una base, su resultado en git notes, exigido para publicar | `run_prove`, `records`, `require_proof`, `command` |
| `push` | Un push atómico, o un ref a la vez, cada uno comprobado, en un remoto que no admite push atómico | `push_specs`, `push_alone`, `one_ref_at_a_time`, `protected` |
| `waydown` | El camino de bajada por la cadena: fast-forwards y merges, la versión de cada paso dada por un programa del llamador | `way_down`, `down_program`, `forced` |
| `publishing` | La publicación: actualizaciones y tags impresos y luego enviados; un flujo sin remoto mueve sus refs locales | `publish`, `publish_local` |
| `sides` | Las ramas laterales de pull requests y las respuestas guardadas para ellas | `side_name`, `load_sides`, `kept_answers`, `foreign_sides` |
| `pull` | La ruta de pull request de una rama protegida, las ramas laterales integradas y borradas | `open_pull_requests`, `route_of`, `pull_requests`, `delete_sides` |
| `closing_check` | Lo que falta en el remoto, las ramas locales y el árbol de trabajo después de una publicación | `closing_check`, `closing_report`, `closing`, `run_check` |
| `ending` | El final de una publicación: sus últimas líneas y pasos de log, una ejecución retomada, una que esperaba completada | `complete`, `finish`, `summary`, `steps`, `delete_work` |
| `close` | `promote --close`: las ramas por debajo de la última llevadas al commit que tiene una producción | `close_moves`, `closed_publish`, `close_only` |
| `promote`, `fix`, `down`, `adopt`, `regularize` | Un comando cada uno (`down` también `status`) | `run_promote`, `run_fix`, `run_down`, `run_status`, `run_adopt`, `run_regularize` |
| `arguments` | La línea de comando: el parser y los checks de las opciones de cada comando | `command_parser`, `check_args`, `parse_lock`, `parse_log`, `parse_order_check` |

Para usar uno solo, pon la carpeta que está encima de `./publication/` en `sys.path` e importa el módulo: solo se cargan
los módulos que necesita, y nada se ejecuta al importar. Una función imprime, escribe y llama a git como lo hace bajo la
entrada:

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

Un módulo lanza `common.Refused` y `common.Usage` donde la entrada sale con `1` y `2`; los cuatro dicts de `state`
empiezan vacíos y una ejecución de la entrada los llena, así que un llamador que define uno (un mensaje de tag en
`MESSAGES`) lo define para todos los módulos.

## Aún no cumplido

Lo que piden las reglas de [./docs/architecture.md](../../../../../components/scripts/docs/architecture.md) y
[./docs/components.md](../../../../../components/scripts/docs/components.md) y este componente todavía no hace:

- Nada conocido. Límites por diseño: las pruebas se registran en el notes ref del repositorio indicado y nunca se
  envían, así que una prueba registrada en otro clon no cuenta; las ramas locales nunca se mueven salvo con
  `--follow-local` y con un flujo cuyo remoto es null (si no, solo el remoto, los remote-tracking refs y los tags
  locales que publicó); un merge limpio de un camino de bajada no necesita prueba, solo un merge que resolvió una
  persona. En un remoto que no admite push atómico, una publicación no es todo o nada: se registra en
  `publication-pending/` de la carpeta git del repositorio hasta que su último ref está en el remoto, y una parada a la
  mitad deja el remoto con sus primeros refs (las ramas antes que los tags) hasta que se ejecute de nuevo el mismo
  comando.
