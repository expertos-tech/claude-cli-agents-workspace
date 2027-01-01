<!-- source: components/scripts/execution-flow/README.md sha256:6ee0a6390394a6e811ce1174d0e48c8c842051373e8856606b0ac53a7614542d -->

# execution-flow

La máquina de estados de una skill. El llamador (una sesión de IA) dice lo que va a hacer y recibe el siguiente paso;
entrega el resultado de ese paso y recibe el que viene, hasta el final. El orden de los pasos y lo que puede hacer cada
uno viven en un archivo JSON por skill, no en la memoria de la sesión.

- Un paso pertenece a la IA, a la persona (una pregunta) o al programa, que lo hace solo y sigue.
- Un resultado solo se acepta cuando el paso lo tiene, con lo que necesita, y cuando su prueba se sostiene: un commit
  informado con archivos sin commitear no avanza.
- Cada paso dice lo que autoriza. Un facade pregunta antes de ejecutar un script: una acción que el paso no autoriza se
  rechaza, y el script no se ejecuta.
- El flujo es obligatorio y siempre se intenta primero, y nunca detiene el trabajo. El primer rechazo dice por qué y qué
  espera el paso; el mismo otra vez en ese paso sigue fuera del flujo, y el flujo guarda una nota de ello. Entrar en un
  paso lo vuelve estricto de nuevo. Un rechazo cuyo motivo cambia cada vez es progreso, y tiene su propio límite
  (`outside`, en `config.json`).
- No hay clave. El token de una llamada nombra el flujo, no el paso: uno antiguo se acepta donde está el flujo, y uno de
  ningún flujo significa el flujo abierto de la sesión.
- Los scripts detrás del facade no saben nada del flujo y nunca cambian por él: el flujo es una regla del workspace que
  los usa, no de los scripts.
- Un paso del programa que falla dos veces lo hace la sesión, que da su resultado.
- Las pruebas de un cambio llegan como una lista cerrada, con el porqué de que cada una se ejecute y de que cada otra no:
  lo que pasó sobre el mismo contenido nunca se ejecuta de nuevo, en ningún clon, y se deja fuera una prueba que solo
  comparte un nombre con lo que cambió.
- Después de perderse el contexto, `where` devuelve el paso actual, con todo lo que guardó el flujo.
- Un flujo puede no tener salida fuera de él (`"outside": false`): el merge no tiene ninguna, y sus acciones nunca salen
  en ningún flujo. Un resultado tampoco puede tenerla (`strict`): una entrega que nadie leyó de vuelta.
- Lo que pertenece a un workspace (abrir un clon, listar las pruebas, probar un commit) es un programa recibido como
  entrada, las acciones. La máquina no conoce rutas, comandos ni reglas de un lado.

El flujo previene errores, no a un llamador hostil.

Cómo ejecutarlo: [./docs/guide/execution-flow.md](../../../../../components/scripts/docs/guide/execution-flow.md).

## Qué contiene

| Archivo | Qué es |
| --- | --- |
| `./execution-flow/execution-flow.py` | La entrada: su uso (`--help`), sus argumentos, la respuesta como texto o JSON, los exit codes |
| `./execution-flow/flow-facade.py` | Ejecuta un script, sin cambiarlo, solo cuando el paso actual lo autoriza |
| `./execution-flow/flow-tests.py` | La lista de pruebas de un cambio, la ejecución de una prueba con su resultado guardado, y si pasaron; `change-control`, al que consulta, no cambia |
| `./execution-flow/workspace-flow.py` | Los flujos sobre un workspace, con un comando corto |
| `./execution-flow/execution_flow/config.py` | Lee ese archivo |
| `./execution-flow/execution_flow/flow.py` | Lee un flujo y nombra lo que está mal en él: un estado al que nunca se llega, uno sin camino al final |
| `./execution-flow/execution_flow/store.py` | Las ejecuciones en disco, un archivo cada una |
| `./execution-flow/execution_flow/machine.py` | La máquina de estados: start, done, again, check |
| `./execution-flow/execution_flow/outside.py` | Lo que sigue fuera del flujo, y las notas de ello |
| `./execution-flow/execution_flow/selection.py` | Qué pruebas tienen que ver con un cambio, a partir de los motivos que da change-control |
| `./execution-flow/execution_flow/tests_config.py` | Las pruebas que los lenguajes y el proyecto asignan a un archivo cambiado |
| `./execution-flow/execution_flow/proof.py` | Lo que dice la ejecución de una prueba: passed, barred, o failed y por qué |
| `./execution-flow/execution_flow/projects.py` | Las dependencias, el lint y el build de un proyecto, según su tipo |
| `./execution-flow/execution_flow/test_runners.py` | Cómo se ejecuta un archivo de prueba de un proyecto, cuando solo lo sabe el proyecto |
| `./execution-flow/execution_flow/several.py` | Las líneas que recibe un paso, también varias de ellas en un solo valor |
| `./execution-flow/execution_flow/ledger.py` | Lo último que hizo cada prueba, sobre qué contenido, y el resultado de los errores puestos en cada archivo |
| `./execution-flow/execution_flow/side.py` | Un workspace, como lo describe su archivo de lado |
| `./execution-flow/execution_flow/mutation.py`, `./execution-flow/mutation-run.mjs`, `mutation-jest.mjs`, `mutation-node.mjs`, `mutation-stop.mjs`, `mutation-ps.sh` | Los errores puestos en las líneas cambiadas, y cuáles ninguna prueba vio |
| `./execution-flow/execution_flow/request_actions.py`, `merge_actions.py`, `new_request_actions.py` | Lo que el programa hace solo, y lo que un resultado tiene que probar, en cada flujo |
| `./execution-flow/execution_flow/tests_of.py` | Las pruebas de los clones de un trabajo |
| `./execution-flow/execution_flow/commit_message.py` | El mensaje de un commit frente al formato del workspace, antes de ejecutarse |
| `./execution-flow/execution_flow/asks.py` | Lo que las palabras de un trabajo piden además del cambio: pruebas, y algo que publicar o de lo que hacer deploy, con su prueba |
| `./execution-flow/execution_flow/contradictions.py` | Las instrucciones de un pedido frente a una regla del workspace |
| `./execution-flow/execution_flow/next_request.py` | El siguiente pedido: del mismo proyecto, si no de su grupo |
| `./execution-flow/execution_flow/ending.py`, `./execution-flow/boards.json` | El final de un flujo: el nombre de la sesión, la telemetría y el closing board |
| `./execution-flow/execution_flow/hooks.py` | Los hooks de una sesión |
| `./execution-flow/diff-proof.py` | Prueba un cambio por sí solo: halla sus pruebas, las ejecuta, dice lo que queda por decidir |
| `./execution-flow/tests-config.json` | Dónde está la prueba de un archivo de cada lenguaje, qué archivos no necesitan ninguna, y el lint, el build y las pruebas de cada tipo de proyecto |
| `./execution-flow/config.json` | Cada lista y límite del programa: los comandos que cuentan como prueba, los que solo leen, lo que puede ejecutar un commit, los minutos antes de preguntar. Ninguna lista está escrita en el código |
| `./execution-flow/sides/` | El archivo de lado de cada workspace |
| `./execution-flow/flows/request.json`, `merge.json`, `new-request.json` | El flujo de cada skill |
| `./execution-flow/flows/rules.json` | Las reglas que un pedido puede contradecir |
| `./execution-flow/test-execution-flow.sh` | Sus pruebas (`--tmp <dir>`, y luego los nombres de las que ejecutar) |
| `./execution-flow/tests/cases.json` | Las tablas de casos de las pruebas |
| `./execution-flow/tests/simulation/` | Un workspace desechable para probar un flujo con un agente sin contexto (`build.sh --help`), uno sobre los scripts reales del producto (`build-workspace.sh --help`), las respuestas erróneas de sesiones reales reproducidas sobre él, que el flujo tiene que corregir por sí solo, sin nada fuera de él (`dead-ends.py --help`), y una terminal simulada, que ejecuta una sesión real y responde a su caja de preguntas y a sus pedidos de permiso desde un JSON (`terminal.py --help`, `answers.json`) |

## En un workspace

`workspace-flow.py` ejecuta los flujos sobre un workspace con un comando corto, que nombra el workspace
(`scripts/flow.sh`): su archivo de lado (`./sides/product.json`) dice dónde están las cosas y qué comando abre un clon,
y nada más aquí lo hace. El producto contiene el resto: `workspace/scripts/flow.sh`, los hooks de
`workspace/rules/agents/settings.json`, lo que puede ejecutar una sesión en `workspace/scripts/setup-claude.sh` y las
skills cortas de `workspace/rules/skills/`, que dicen cómo seguir un flujo y no contienen ningún paso. Los hooks
(`./execution_flow/hooks.py`) inician el flujo cuando la persona escribe el comando, recuperan el paso después de
perderse el contexto, retienen el fin del turno en un paso sin terminar y rechazan, una vez en cada paso, un archivo, un
commit o una prueba que el paso no autoriza. Los archivos del flujo se pueden leer, como el log de una prueba, y solo su
programa los escribe. También rechazan un `sleep` de más de 30 segundos y dejan que el turno termine mientras un agente
o un comando trabaja en segundo plano: Claude Code vuelve a llamar a la sesión cuando termina. Un hook que falla no
opina: nunca detiene el trabajo.

- `/request`: por su nombre (con sus pasos, la revisión y el registro de cada uno), por un archivo o por un texto, que
  no tiene entrada en el índice hasta el merge.
- Desde su inicio hasta su board, `/request` pregunta a la persona solo lo que le toca decidir. Un pedido en curso se
  retoma, y a la persona se le pregunta solo cuando quiere empezarlo de nuevo, o cuando un flujo de otra sesión trabajó
  en él en las últimas horas (`resume`). Un paso por encima de su límite de visitas va a la sesión (`stuck`): otra
  causa, o seguir con lo que queda nombrado como no probado. El merge vuelve a listarlo, y no entra nada sin ello.
- `/merge`: un trabajo a la vez por el gate del workspace. No tiene salida fuera del flujo, y ninguna prueba se ejecuta
  de nuevo: el gate pregunta si queda algo por ejecutar sobre ese contenido.
- `/new-request`: escribe y nunca ejecuta. Lo que contradice una regla (`./flows/rules.json`), en las palabras de la
  persona o en el pedido, se pregunta: seguir la regla, o mantenerlo a propósito, escrito en el pedido. `/request`
  pregunta lo mismo antes de abrir el clon de un pedido escrito antes de ese check. Lo que un paso dejó registrado no es
  una instrucción.
- Un commit solo se ejecuta con el comando de su paso, que no admite nada salvo `git add` y `git commit`, con sus hooks,
  y rechaza un mensaje fuera del formato del workspace antes de que exista el commit: una vez enviado, se queda en el
  historial.
- Una prueba que una protección impidió ejecutar (un hook, un guard, un permiso) es `barred`, nunca fallida: la sesión
  la nombra con la línea que lo dice, y el programa comprueba esa línea en lo que imprimió la prueba. En `/request` el
  trabajo sigue sin prueba de ella ni de lo que espera por ella, y no se pregunta a nadie: los errores puestos en el
  código se siguen ejecutando, con las pruebas que quedan. En el merge decide la persona: con su sí (`allowed`, solo para
  una prueba mostrada como barred), el propio flujo ejecuta esa prueba solo por el registro de ejecución, y cuenta como
  cualquier otra; nada entra sin ello. Lo que espera por ella (un build, para el install) nunca arrancó, así que nadie
  pide que pase, y la persona ve su nombre. Una ejecución de la persona en una terminal solo cuenta con
  `test <token> "<the test>"`, que la registra.
- Una llamada prueba un cambio: `prove <token>`, sobre `diff-proof.py`, que también se ejecuta solo. Halla las pruebas,
  ejecuta cada una aún no probada sobre este contenido, guarda el resultado y responde el paso por sí mismo: la sesión
  solo lee lo que falló, y por qué.
- Antes de las pruebas van las dependencias que faltan o están viejas (`npm ci`, desde el lock), el lint de los archivos
  cambiados y el build de su proyecto. El lint vuelve con las pruebas, en una sola respuesta; sin build no arranca
  ninguna prueba. El build de una prueba que se va a ejecutar siempre se ejecuta, pues la prueba necesita lo que genera
  en ese clon; uno que escribe un archivo del repositorio se ejecuta de nuevo sobre lo que escribió. Una línea del
  changelog, o un documento, no recompila nada (`notBuilt`).
- El tipo de un proyecto se conoce por su manifiesto, y `tests-config.json` tiene sus comandos (`kinds`):
  `package.json` (npm, eslint, prettier, tsc, `ng test`, vitest, jest, el runner de Node), `*.sln` y `*.csproj`,
  `go.mod`, `pyproject.toml`. Solo el proyecto sabe con qué los ejecuta, su script o contenedor: una línea por
  herramienta (`tools`, `"node": "bash scripts/node.sh --dir {root}"`), preguntada una vez, como un runner.
- Cada paso de un pedido, y un merge, también pregunta si las pruebas valen algo. Después de que pasan, la misma llamada
  pone errores pequeños en las líneas del código cambiado (en un pedido, desde la base de su paso), uno a la vez
  (Stryker, en una carpeta que git ignora, nunca una dependencia del proyecto), y ejecuta las pruebas de esos archivos.
  Con vitest, jest y .NET, cada error ejecuta solo las pruebas que llegan a su línea; con el runner de Node, `ng test`,
  o una prueba que arranca el código en otro proceso, nada dice cuáles lo hacen, y se ejecutan todas las pruebas del
  archivo. Lo mismo ocurre cuando el runner que Stryker tiene para vitest o jest no da informe, como con una prueba jest
  que tiene un entorno propio, o un jest que tiene `projects`. En ambos casos se detiene en la primera prueba que falla,
  salvo en jest y Karma (ver abajo). Cada línea de prueba dice cómo (`tests-config.json`, su `mutation`). `config.json`
  dice quién lo pide (`mutation`, `by`), nunca la sesión. Un error con el que ninguna prueba falla sobrevivió, y el paso
  no se commitea, ni entra el trabajo, mientras uno no tenga respuesta: una prueba mejor, comprobada cuando los errores
  se ponen de nuevo, o por qué no importa, lo que juzga el reviewer (el del paso; el del merge, para un pedido sin
  pasos) y nunca se vuelve a preguntar. En un pedido, su tiempo queda fuera de los 15 minutos tras los cuales se
  pregunta a la persona (`mutation`, `outOfTheTime`): se ejecutan al final, en segundo plano. No hay puntaje que
  alcanzar: algunos errores no cambian nada que alguien pueda ver. El gate también lo pide. Una herramienta que se
  rompe, o que no se pudo preparar, no detiene ningún trabajo, y se dice, también en el merge. El resultado se guarda
  por archivo, con sus pruebas y las líneas que recibieron errores: vale mientras conserven su contenido, solo para esas
  líneas. Así, un merge pone errores solo en los archivos sin resultado para cada línea cambiada desde su base, en todas
  esas líneas, y nunca otra vez en un archivo solo porque cambió otro.
- Una ejecución que no encuentra pruebas que correr no prueba nada: es un fallo, sea cual sea su exit code.
- La prueba de un archivo se busca en este orden: donde su lenguaje dice que está (`tests-config.json`), las que nombra
  change-control, las que lo usan o, si no hay, las de los archivos que lo usan, un solo nivel. El proyecto añade lo que
  se sale del patrón en `custom/tests-config.json`: cómo se ejecuta un archivo de prueba de una carpeta (`runners`), las
  pruebas de una regla de una carpeta entera (`paths`, una línea que termina en `/`; un comando que recibe los archivos,
  `{files}`, prueba cada uno de ellos, como un check en el navegador de los ejemplos que cambiaron), un lenguaje propio,
  y lo que no necesita prueba (`none`).
- Una prueba que arma el nombre de un archivo (`identity-${id}.css`, `styles/*.css`) se halla por las partes que
  escribe. Un archivo cambiado de un lenguaje que puede tener prueba y no necesita ninguna (una hoja de estilos), que
  ninguna prueba nombra, se menciona en la lista: una prueba que solo lee lo que el build hace de él no nombra nada, y
  se pide, o recibe una línea del proyecto.
- Lo que las palabras de la persona piden además del cambio lo halla el programa y lo nombra la sesión, cada cosa con
  las palabras de ella: una prueba, o algo que publicar o de lo que hacer deploy. Se busca en el paso del pedido (en su
  último paso, también en lo que no está en ningún paso), en las instrucciones tras su nombre, en un texto escrito y en
  lo que la persona escribe mientras el flujo está abierto (`./execution_flow/asks.py`, los patrones en
  `./config.json`, `asks`).
- Una prueba pedida entra en la lista aun sin código cambiado, entera, y se ejecuta de nuevo después de cualquier cambio
  del repositorio. Es un archivo que existe, o un comando que solo ejecuta pruebas: nada más se ejecuta sin pedir
  permiso.
- Una publicación o un deploy pedido, de cualquier tipo, va al final, desde el commit que las pruebas comprobaron, nunca
  como un tipo de paso. La sesión ejecuta el comando del proyecto, bajo el permiso de la persona, como siempre. Su
  prueba es la lectura de vuelta: un comando del registro de ejecución, ejecutado después de que empezó el paso, sobre
  ese commit, que imprimió lo que muestra que está allí. Sin ella, el paso nunca se registra como hecho: la persona lo
  intenta de nuevo, dice que lo vio allí, lo abandona con sus propias palabras, o deja el paso abierto para otro día.
- Un paso solo se cierra cuando su sección dice que cada criterio que cubre está probado; uno que no lo está va a la
  persona.
- Un archivo cambiado al que nada de eso llega es `not_tested`, y detiene la prueba: lo único sobre pruebas que decide
  la sesión. Escribe la prueba, nombra una que existe (nunca un comando) o dice por qué el archivo no necesita ninguna.
  La respuesta vale para el trabajo de inmediato, entra en `custom/tests-config.json` con el merge y nunca se vuelve a
  preguntar.
- Un runner se pregunta a la sesión una vez de la misma forma, comprobado para que nombre un archivo y nunca la suite, y
  para que no necesite ningún shell, ya que se ejecuta sin ninguno (`shell` en `config.json`): `$PWD`, `$(id -u)`, `~/`
  y `&&` se rechazan indicando cómo escribirlos. Uno que aun así sea erróneo se ve cuando falla una prueba:
  `runner-wrong` en la corrección, admitido solo cuando una línea del proyecto hizo esa prueba, pide otro comando de la
  misma carpeta o herramienta, y las pruebas se ejecutan de nuevo.
- Donde un paso recibe varias líneas `<x> => <y>` (`proofs`, `runner`, `answers`, `asked`, `delivered`), el mismo
  `--set` va una vez por cada línea, o un valor contiene una línea cada una.
- Un fallo del propio flujo (un archivo que no puede escribir) lo dice, y nunca es uno que corregir en el proyecto.
- Un paso empieza, un paso termina y un merge trae la base solo sobre lo que está commiteado. Un archivo dejado suelto
  va a la sesión, por su nombre: ella lo commitea, o lo vuelve a escribir, en `settle-clone`, y el flujo sigue; al final
  de un paso vuelve a las pruebas, al commit y a la revisión. Lo que se commitea así pertenece al paso que empieza: sus
  pruebas se listan, desde la rama a la que entra el trabajo. Un paso ya empezado se retoma con su trabajo abierto.
- El registro de un paso mira solo el archivo del pedido: lo que otras sesiones tienen abierto en `custom/` es de ellas.
  Los comandos que mueven un pedido dejan esa carpeta como está mientras haya algo abierto en ella, así que el flujo la
  lleva a su remoto antes de leer qué paso viene después, qué falta, y si un merge puede empezar.
- Lo que change-control halla mal en un archivo cambiado (un enlace muerto, un JSON que no puede leerse) va a la
  corrección antes de cualquier prueba.
- Quien revisa lee el cambio con `diff <token>`, que solo lee: no hace falta permitir ningún `git` para eso.
- Un flujo termina con un board que abre con un resumen para la persona: lo que se pidió, lo que se hizo en la sesión y
  lo que cambia para quien lo usa. El programa da los commits del trabajo y lo que hicieron los otros flujos de la
  sesión, así que el resumen no depende del contexto; una línea sin nada que decir se omite (`./boards.json`).
- Donde no se pudo poner ningún error en el código (un lenguaje sin herramienta aquí), un agente sin contexto lee si las
  pruebas protegen las reglas. Es un paso propio: un blocker suyo se corrige, o va a la persona, y la revisión nunca
  empieza por encima de él.
- El siguiente pedido ofrecido es del mismo proyecto, si no de su grupo, `project-groups.json` en la capa custom
  (`{"billing": ["billing-api", "billing-web"]}`), nunca de otro tema.

## Aún no cumplido

- El mantenimiento no tiene archivo de lado: `/caw-request`, `/caw-merge` y `/caw-new-request` siguen el texto del
  producto (`procedure.md`, junto a cada skill) a mano.
- El informe de operación del log de uso no lo escribe un flujo. Varios trabajos entran uno después del otro, nunca al
  mismo tiempo.
- Lo que pide un texto se halla por sus palabras: una prueba o una publicación dichas con otras palabras que las de
  `config.json` son cosa de quien lee el pedido, que las añade en la implementación. Que la línea leída de vuelta sea la
  correcta no lo juzga nadie, solo que un comando la imprimió.
- Un pedido dado por su ruta no se compara con las reglas.
- El mantenimiento no tiene archivo de lado: su comando cambia con `aiwp-cmds-switch`.
- `/promote`, `/bugfix` y las demás skills no tienen flujo.
- `/merge` toma los trabajos uno después del otro, sin subagente por trabajo; un fix de `qa` o `main` no le
  corresponde.
- `flow-tests.py` solo conoce los pases hechos a través de él: una prueba comprobada antes de que estuviera en uso se
  ejecuta una vez más. El tiempo de una prueba que nunca ejecutó cuenta como cero contra los 15 minutos.
- Una suite (un script que ejecuta una carpeta de pruebas, o que recibe los nombres de sus casos) se rechaza sin ningún
  nombre después, pero nada dice si un nombre dado contiene cada caso de lo que cambió.
- Una prueba ejecutada con solo algunos de sus casos cuenta como su pase, con esos nombres guardados al lado: nada dice
  todavía si eran los correctos.
- Los errores solo se ponen en proyectos Node y .NET, cuyas herramientas están en `tests-config.json` (`mutation`); un
  archivo cambiado de otro lenguaje se menciona, sin ningún error puesto en él. Un cambio de solo una prueba no pone
  ninguno: ninguna línea del código cambió.
- El resultado de un archivo conoce solo las pruebas de ese archivo, las que la lista le da: un error que solo vio la
  prueba de otro archivo sigue visto cuando esa prueba cambia.
- jest, ejecutado por Stryker, no puede detenerse en la primera prueba que falla: cada error ejecuta toda prueba que
  llega a su línea. Tampoco puede `ng test` con Karma: cada error ejecuta toda prueba del archivo.
- Una prueba que arranca el código en otro proceso se conoce por su propio texto y por el de los archivos que importa
  por una ruta relativa, un solo nivel (`apart`): una que lo hace más lejos, o un archivo que se arranca a sí mismo allí
  y es el único que cambió, deja errores que ninguna prueba parece ver.
- Los archivos de prueba que se ejecutan al mismo tiempo que el que falla pueden terminar antes de que la parada los
  alcance.
- Nada prueba que el runner dado para un proyecto sea correcto antes de que una prueba se ejecute con él.
- Un comando pedido o una línea de `proofs` que está mal solo recibe añadidos, nunca se reemplaza.
- Un pase queda sostenido por los archivos que hicieron ejecutar la prueba y por la propia prueba. No se ve un cambio en
  una dependencia más profunda, a dos llamadas: change-control tampoco la nombra.
- Las pruebas de una carpeta que existían antes de la configuración solo están en ella cuando alguien escribe su línea:
  nada las halla, pues no nombran ningún archivo.
- Una prueba hallada por uso es la que importa o nombra el archivo: puede no llegar a la línea que cambió. Como máximo
  se ejecutan tres por archivo, las más cercanas. Una prueba que entra por una ruta de la aplicación no nombra ningún
  archivo: se pregunta una vez.
- Los hooks leen la línea de comando: no se ve un archivo cambiado por un comando de shell (`sed -i`, una redirección)
  fuera de su paso. Una contradicción dicha con otras palabras que las de `rules.json` es cosa de quien lee el pedido.
