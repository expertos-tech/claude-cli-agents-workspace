<!-- source: docs/maintenance.md sha256:5f19db65ecbdb2d63fd4531c974b353113c278e3504df3fd596f9a8e02afd017 -->

# Mantenimiento

[English](../../../docs/maintenance.md) · [Português (Brasil)](../../pt-BR/docs/maintenance.md) · Español

Cómo se mantiene este repositorio. Una sesión abierta en la raíz del repositorio cambia el producto; no lo usa. Las
reglas de esa sesión son el `CLAUDE.md` de la raíz y `.claude/rules/`, seis de las cuales son capas sobre reglas del
producto ("Reglas").

- [Mantener desde la raíz del repositorio](#mantener-desde-la-raíz-del-repositorio)
- [El proceso](#el-proceso)
- [`maintainers/`](#maintainers)
- [Reglas](#reglas)
- [Skills](#skills)
- [Subagentes](#subagentes)
- [Dónde ocurre el trabajo](#dónde-ocurre-el-trabajo)
- [`/caw-merge`](#caw-merge)
- [Revisiones](#revisiones)
- [Receptor local de telemetría](#receptor-local-de-telemetría)
- [Repositorio público](#repositorio-público)

## Mantener desde la raíz del repositorio

- El producto es `workspace/`. Su `AGENTS.md`, `CLAUDE.md`, `rules/`, skills, agentes y hooks son código que se edita,
  nunca instrucciones para la sesión de mantenimiento, salvo mediante las capas ("Reglas", "Skills").
  `.claude/settings.json` los deja fuera del contexto con `claudeMdExcludes`.
- Inicia Claude Code en la raíz del repositorio. La configuración del proyecto se lee de la carpeta donde empieza la
  sesión, así que una sesión iniciada dentro de `workspace/` no ve la configuración de la raíz.
- Los patrones de `claudeMdExcludes` coinciden con rutas absolutas. Los del commit suponen que la carpeta del clon se
  llama `claude-cli-agents-workspace`. En un clon con otro nombre, añade los mismos patrones con tu ruta absoluta a
  `.claude/settings.local.json`, que git ignora.
- Aquí no se ejecuta ningún hook del producto salvo el del formato de las preguntas. Toda pregunta pasa por
  `/caw-question`, que la construye en su modelo con el `workspace/scripts/ask-question-format.py build` del producto; la
  primera sesión de un clon pregunta una vez dónde se instala la comprobación de ese hook: en esta raíz (las sesiones
  iniciadas aquí y en sus clones de trabajo) o global (tus ajustes de usuario, `~/.claude/settings.json` y una copia en
  `~/.claude/hooks/`: toda sesión de Claude Code de la máquina). La respuesta se guarda en
  `.claude/ask-question-format.local`, ignorado por git; `python3 -I -B scripts/caw-ask-question-format.py show` la
  imprime, y `... set root` o `... set global` la cambia. Esa pregunta viene justo después de la del idioma preferido,
  cuando esta se hace. Con `global`, el inicio de sesión avisa cuando la copia en `~/.claude/hooks/` falta o difiere de
  `workspace/scripts/ask-question-format.py` (desactualizada); `... set global` la actualiza. Nunca ejecutes
  `workspace/scripts/setup-claude.sh` dentro de `workspace/`; prueba los hooks en una instalación de prueba
  (`/caw-test-install`).
- Los nombres de las sesiones son los del producto (`workspace/scripts/session-title.py` y `session-rename.py`),
  ejecutados por `scripts/caw-session-name.py` con el perfil de este repositorio, para una sesión en la raíz o en un clon
  de trabajo: `caw-NN` para una sesión que no ejecuta ningún pedido; `/caw-request <name>` da `caw-rq-<words>` a partir
  de la línea `**Session:**` del pedido (`/caw-request <text>`, un pedido suelto, y `/caw-bugfix` con una descripción: un
  nombre provisional con las primeras palabras del texto, sustituido enseguida por el resumen funcional de
  `scripts/caw-session-name.py summary`), su panel de cierre `caw-rq-done-<words>` y `/caw-merge`
  `caw-rq-closed-<words>`; `/caw-promote qa` da `caw-release-qa`, luego `caw-closed-release-qa`; `/caw-bugfix qa|main` da
  `caw-fix-<words>`, `caw-fix-done-` y `caw-fix-closed-` (`/caw-bugfix --merge` conserva el nombre); el primer guardado
  de `/caw-draft-prompt` da `caw-plan-<words>` y el de `/caw-new-request` `caw-new-rq-<words>`, y `/caw-merge` de su
  clon, en la sesión que escribió allí, `caw-plan-closed-` o `caw-new-rq-closed-`. Un nombre dado nunca es el de otra
  sesión en ejecución en la máquina. La raíz y sus clones comparten un almacén, el `.history/session-names/` de la raíz,
  ignorado por git. Aquí solo se ejecutan los nombres: las órdenes del hook del producto y los avisos de proyecto nunca
  (`scripts/caw-order.py` registra el `/caw-promote` y el `/caw-bugfix` del owner).

## El proceso

Detalle en `.claude/rules/process.md`. Corregir un typo puede saltarse el plan y el pedido.

1. **Evaluar** el producto y, solo lectura, su uso real (un workspace instalado, transcripciones, el registro de
   prompts, mediciones). Un hallazgo que nombra una empresa, un cliente o un proyecto se queda en `.work/`, ignorado por
   git.
2. **Planificar** en `maintainers/plans/`: el problema, opciones, una recomendación y decisiones numeradas para el
   owner.
3. **Pedido**, con las respuestas del owner, en `maintainers/requests/`: objetivo, BR-n, AC-n, fuera de alcance y las
   etapas con effort.
4. **Ejecutar** por etapas, con subagentes cuando valga la pena, siempre con modelo y effort explícitos; las pruebas que
   nombra `workspace/scripts/execute-before-commit.sh`, registradas por `bash scripts/caw-work.sh run`, cierran cada
   etapa; la revisión llega en el merge, y en el cierre de cada paso de un pedido con más de un paso.
5. **Probar** en el pedido que hace el cambio, nunca de nuevo al usarlo: `/caw-merge` ejecuta las pruebas que nombra el
   script con la base `origin/developer`, luego
   `bash scripts/check.sh --merge --base origin/developer --i18n-pending`, las validaciones de lo que cambió; una
   promoción ejecuta las validaciones, y un fix y una bajada las validaciones y las pruebas que el script nombra con su
   base, sin suite ni instalación de prueba. Las pruebas de las áreas (`bash scripts/check.sh --list`), la ejecución
   completa (`bash scripts/check.sh --all`) y `/caw-test-install` son herramientas, que se ejecutan cuando el owner lo
   pide o cuando la salida del script las nombra.
6. **Cerrar**: commits en Conventional Commits, un cambio lógico cada uno; push solo cuando el owner lo pide. El
   producto (`vX.Y.Z`) y el mantenimiento (`vmX.Y.Z`) se versionan con el git flow `developer` → `qa` → `main`:
   `/caw-promote` y `/caw-bugfix` ([releases](releases.md)).

## `maintainers/`

El trabajo de quienes mantienen, a la vista. Nada de allí llega a un workspace instalado.

| Carpeta | Qué guarda |
| --- | --- |
| `maintainers/plans/` | Diseños: problema, opciones, recomendación, decisiones numeradas; `planning/` mientras se escriben, `promoted/` cuando se construye un pedido a partir de uno |
| `maintainers/requests/to-do/` | Pedidos no iniciados, `ready` o una idea con decisiones abiertas: planes aprobados, ideas, hallazgos de revisión. No hay backlog |
| `maintainers/requests/doing/` | Pedidos en curso, desde su inicio, el primer commit de la rama de trabajo (`bash scripts/caw-work.sh open ... --request`, ejecutado por `/caw-request`), hasta `/caw-merge`; ningún panel de cierre los ofrece para ejecutar |
| `maintainers/requests/dev/` | Pedidos en `developer`, cada uno con el bloque "Execution" de cada merge (`/caw-merge`) |
| `maintainers/requests/qa/`, `maintainers/requests/main/` | Pedidos promovidos a `qa` y a `main`, movidos en el commit de versión de `/caw-promote qa` y `/caw-promote main` |
| `maintainers/archive/` | Pedidos y planes descartados (`--drop`) o archivados (`/caw-archive`); se leen solo cuando el owner lo pide |
| `maintainers/reviews/` | Informes de revisiones independientes; lo crea la primera |

Cada colección (`requests/`, `plans/`, `archive/`) contiene un `index.json`: el estado, el orden, las dependencias y los
pasos de sus ítems, escrito solo por el `workspace/scripts/index.py` del producto (`workspace/rules/index.md`). Una
sesión lo consulta con `bash scripts/caw-work.sh index <command>` (`next` para lo que va después, `list`, `find`, `show`,
`check`), nunca una tabla ni un listado de carpeta. Cada movimiento, incluidos el inicio, la devolución, el descarte, el
archivo y la reparación, es un commit de una rama de trabajo hecho por `bash scripts/caw-work.sh`, y entra en
`developer` mediante `/caw-merge` como todo lo demás. Un pedido con varios pasos ejecuta un paso por sesión
(`bash scripts/caw-work.sh step start` y `step done`, los registros de paso en su rama de trabajo) y entra en `developer`
solo después de su último paso: hasta entonces `/caw-merge` lo rechaza, nombrando el siguiente paso.

## Reglas

`process.md` y `product.md` de `.claude/rules/` contienen solo reglas de mantenimiento. `security.md`, `review.md`,
`models.md`, `git.md`, `docs.md` y `scripts.md` son capas sobre la regla del producto del mismo nombre en
`workspace/rules/`, que sigue siendo la única fuente: la primera línea del cuerpo apunta a ella
(`@workspace/rules/<name>.md`: se lee entera desde la raíz, sean cuales sean sus `paths:`, como la convención del
producto de una línea que contiene solo `@<path>` (`workspace/AGENTS.md` "Pointers") se lee aquí, con la diferencia de
`.claude/session-index.md` "Pointers"), y tres secciones prevalecen sobre ella: "Ignore from the product rule",
"Mapping" (los nombres del producto a los de este repositorio: la persona al owner, `/merge` a `/caw-merge`,
`custom/requests/` a `maintainers/requests/`) y "CAW rules" (lo que solo hace este repositorio: sus filas de reglas
innegociables, el repositorio público, el aviso de nombre de empresa). Una línea que gana la regla del producto llega al
mantenimiento sin ninguna copia que actualizar. El archivo del producto se lee en lugar de importarse:
`claudeMdExcludes` bloquea un import `@` desde `workspace/`, y un archivo con `paths:` no se carga por un import.
`scripts/check.sh` falla ante una regla con contraparte en el producto que no sea una capa, una capa cuya regla del
producto desapareció y una capa a la que le falta una sección.

Cuándo leer cada regla es el índice de la sesión. El producto mantiene su propio índice en `workspace/AGENTS.md`
"Reference" ("read `rules/git.md` before a commit..."), cargado en cada sesión de un workspace instalado, y su hook
SessionStart `workspace/scripts/session-index.py` lo entrega de nuevo, con la convención de los punteros, al iniciar una
sesión y después de cada compactación. Aquí el mismo hook se ejecuta a través de un envoltorio delgado,
`scripts/caw-session-index.py`, que le da las rutas de este repositorio: lee esa sección, aplica
`.claude/session-index.md` (las reglas que el mantenimiento deja fuera, como `quality.md`; las palabras que se
corresponden, como el gate con `/caw-merge`; las filas que solo tiene este repositorio; la diferencia de sus punteros) y
entrega a la sesión una lista corta, una línea por regla, con la tarea antes de la cual leerla. Una fila que gana el
índice del producto llega al mantenimiento sin cambios aquí.

## Skills

Las skills de mantenimiento llevan el prefijo `caw-`, para no chocar con las skills del producto del mismo propósito
(`/merge`, `/commit`, `/request`...). Viven en `.claude/skills/`.

`/caw-merge`, `/caw-promote`, `/caw-bugfix`, `/caw-request`, `/caw-commit`, `/caw-draft-prompt`, `/caw-new-request`,
`/caw-archive` y `/caw-changelog-update` son capas sobre la skill del producto del mismo propósito, así que un cambio de
flujo en el producto les llega solo: la primera línea del cuerpo nombra la skill del producto
(`@workspace/rules/skills/<name>/SKILL.md`, leída entera como el procedimiento), y luego tres secciones prevalecen sobre
ella: "Ignore from the product skill", "Mapping" (la mecánica del producto a la de este repositorio:
`bash scripts/aiwp-cmds.sh` a `bash scripts/caw-work.sh`, el gate a `scripts/check.sh`, `custom/requests/` a
`maintainers/requests/`) y "CAW rules" (lo que solo hace este repositorio: los dos changelogs, las dos series de
etiquetas del producto y del mantenimiento, las traducciones en `/caw-promote qa`). `scripts/check.sh` falla ante una
capa cuya skill del producto falta o a la que le falta una sección. `/caw-check` y `/caw-test-install` no tienen
contraparte en el producto y son skills completas.

| Skill | Argumentos | Qué hace |
| --- | --- | --- |
| `/caw-check` | `[--merge \| --validations \| --all \| --list] [--base <ref>] [extra check.sh options]` | Una herramienta que pide el owner: ejecuta `scripts/check.sh` en el modo pedido (el del merge, solo las validaciones, la ejecución completa, el listado de áreas) y explica cada falla |
| `/caw-commit` | `[--all]` | Un Conventional Commit por cambio lógico de la sesión, por ruta, en su clon de trabajo (los hooks del clon hacen push); en la raíz se niega |
| `/caw-draft-prompt` | `[screen] [text \| path] \| --drop <name> [reason] [--by <name>]` | Organiza un texto suelto en un borrador de plan en `maintainers/plans/planning/`, en el idioma del owner, registrado en el índice con una criticidad y una prioridad, escrito y commiteado en un clon de trabajo `docs/<slug>`; `screen` solo lo imprime; `--drop` descarta un plan en `planning` |
| `/caw-new-request` | `[ideas \| plan \| path] \| --status [...]` | Convierte ideas, o un plan de `/caw-draft-prompt`, en un pedido en `to-do` registrado en el índice, escrito y commiteado en un clon de trabajo para `/caw-merge`, nunca iniciado, preguntando solo lo que no tiene mejor alternativa y nada que el plan ya decidió; un resumen en pantalla; `--status` lista lo que existe, desde el índice |
| `/caw-request` | `[name \| path] \| --status \| --drop <name> [reason] [--by <name>]` | Ejecuta un pedido escrito en un archivo: un nombre simple se consulta al índice (en curso: reanudar o empezar de nuevo), si no se busca en `.work/requests/`, luego `.work/notes/`; sin argumento lee `.work/request.md`; `--status` muestra qué hace la sesión; `--drop` descarta un pedido en `to-do` |
| `/caw-archive` | `[--plans \| --requests] [--days N]` | Mueve los pedidos en `main` y los planes `promoted` desde hace más de N días (por defecto 7) a `maintainers/archive/`, en un commit de un clon de trabajo que entra en `developer` mediante `/caw-merge` |
| `/caw-changelog-update` | `[product \| maintainer]` | Numera los grupos de `Unreleased` del changelog del producto, del mantenedor o de ambos en versiones fechadas, cada uno en su propia serie, sin promoción ni etiqueta: un clon `docs/changelog-update-<date>` con su pedido nacido en `doing`, y luego `/caw-merge` |
| `/caw-test-install` | `[--keep]` | Instala un workspace desechable a partir del árbol actual en `tmp/test-install/` y ejercita hooks y scripts: la prueba del instalador, de los hooks del producto y de `setup-claude.sh`, o una herramienta que pide el owner |
| `/caw-merge` | ninguno | Lleva el trabajo de la sesión a `developer` por los gates y ambos changelogs (cada cambio en su grupo de `Unreleased`), y mueve el pedido a `dev` |
| `/caw-promote` | `qa \| main` | `qa`: la última versión de `developer` a `qa` como las candidatas `vmX.Y.Z-rc.N` y, cuando cambió el producto, `vX.Y.Z-rc.N`; `main`: la candidata homologada a producción como `vmX.Y.Z` (y `vX.Y.Z`), los pedidos de `qa` a `main` en su commit de versión, y luego el cierre del ciclo ([releases](releases.md)) |
| `/caw-bugfix` | `qa \| main [<description> \| <request file>] \| --merge [<work>]` | `qa \| main`: abre y trabaja un fix de `qa` (la candidata del siguiente patch) o `main` (un patch) desde su última versión, sin publicar nada; `--merge`: una revisión, la publicación con su etiqueta, la bajada a las ramas inferiores con la etiqueta de bajada `down/<tag>` en `developer`, y el cierre de sus trabajos, sin preguntas; `regularize` limpia una bajada hecha fuera del flow ([releases](releases.md#caw-bugfix)) |
| `/caw-pilot` | `[assisted \| auto \| manual]` | Muestra o cambia el modo de la sesión: `assisted` (por defecto: las comprobaciones son del agente, más cuadros cortos sobre el flujo de mantenimiento), `auto` (sin cuadros) o `manual` (el owner ejecuta la comprobación detallada, solo en esta sesión) |

### Modo pilot

Una sesión en la raíz empieza en `assisted` salvo que `.claude/pilot-mode.local.md` (ignorado por git, solo de este clon)
diga otra cosa: el `CLAUDE.md` de la raíz, "Pilot mode", lo dice e importa ese archivo, y un import ausente se omite en
silencio, así que la raíz no necesita ningún hook para ello. Una sesión iniciada en un clon de trabajo carga el
`CLAUDE.md` de la raíz pero no ese import (Claude Code omite un import fuera de la carpeta donde empezó la sesión), así
que el hook del índice de sesión `scripts/caw-session-index.py` lee allí el archivo de la raíz y añade la línea
`Pilot mode: ...` al contexto inicial; hay un modo por raíz, nunca por clon. En `assisted` la sesión lee
`.claude/assisted.md`, una capa sobre el `workspace/rules/assisted.md` del producto con las situaciones del
mantenimiento: la primera respuesta de una sesión, un cambio sin pedido, un commit o push en `developer`, `qa` o `main`,
algo privado en un archivo a commitear, una tarea nueva tras un panel de cierre, una traducción entre promociones. Cada
cuadro espera una elección: continuar, no mostrar ese grupo de nuevo en esta sesión, o la forma mejor cuando la hay.
`/caw-pilot auto` escribe `auto` en el archivo y los cuadros se detienen definitivamente; `/caw-pilot assisted` los
recupera. `scripts/check.sh` comprueba `.claude/assisted.md` como las demás capas.

## Subagentes

Cada llamada a un subagente indica su modelo y su effort; una llamada que los heredaría es un error. Effort `high` para
hooks, el instalador, seguridad y acciones riesgosas (`.claude/rules/models.md`); el effort de una revisión sigue su base
(`medium` hacia `developer` y para la integración de `/caw-promote qa`, `high` para un fix de `qa` o `main` y la revisión
final de una producción).

| Tarea | Agente | Modelo | Effort |
| --- | --- | --- | --- |
| Lagunas de un plan o pedido | `requirements-analyst` | claude-opus-5-5 | high |
| Revisión independiente; puede llamar a los perfiles de abajo en subagentes propios | `reviewer` | claude-opus-5-5 | medium hacia `developer` y para la integración de una candidata, high para un fix y una producción ([revisiones](#revisiones)) |
| Implementación de una etapa | `developer` | claude-opus-5-5 | el de la etapa; uno mayor solo cuando el owner lo elige en el circuit breaker |
| Probar sin contexto: las pruebas que nombra `execute-before-commit.sh`, contra las reglas, mutación en una copia | `qa` | claude-opus-5-5 | high |
| Un diseño, una definición abierta, las reglas de un pedido suelto | `architect` | claude-opus-5-5 | high |
| Scripts, hooks y sus pruebas | `script-engineer` | claude-opus-5-5 | high para hooks y el instalador, si no medium |
| Docs en inglés | `docs-writer` | claude-sonnet-5-5 | medium |
| Las traducciones pt-BR y es, una vez por ciclo (`/caw-promote qa`) | `docs-writer`, una llamada | claude-sonnet-5-5 | medium |
| Ejecutar la suite, devolviendo solo las líneas de resultado | `verifier` | claude-haiku-5-5 | low |
| Docs oficiales, versiones, precios | `web-researcher` | claude-sonnet-5-5 | high |

Lo predeterminado es ningún subagente. Los subagentes nunca hacen commit ni push: lo hace la sesión principal. Cada
ejecución trabaja en un perfil (`workspace/rules/models.md` "Profiles"): `/caw-request` como developer,
`/caw-new-request` como architect, `/caw-merge` con el reviewer y, para código, el qa; `/caw-profile <profile> <task>`
ejecuta una tarea en un perfil. Los cuatro agentes de `.claude/agents/` son capas sobre los del producto, comprobadas por
`scripts/check.sh` (caw-layers).

## Dónde ocurre el trabajo

- **Un solo comando:** `bash scripts/caw-work.sh` es la entrada de mantenimiento del comando de rama de trabajo del
  producto: ejecuta `components/scripts/aiwp-cmds/` con el perfil `maintenance.json` de allí (`--help` lista todos los
  comandos). Necesita `AIWP_COMPONENTS=<repository root>/components/scripts` y se niega sin ella. Una sesión de Claude
  Code la recibe al inicio; una terminal, incluido el runner del owner, y un `/caw-test-install` ejecutado allí la
  exportan: `export AIWP_COMPONENTS=<repository root>/components/scripts`. Una sesión que empezó antes de que se
  escribiera la variable la recibe al reanudarse.
- **En un clon:** `/caw-request` abre un clon del repositorio en `.work/clones/<yyyy-mm-dd>-<slug>/`, en una rama de
  trabajo `<type>/<slug>`, y trabaja solo allí, sin prompt: `bash scripts/caw-work.sh` está permitido, y los hooks del
  clon hacen push de la rama después de cada commit, una vez superadas las comprobaciones de lo que no puede salir
  (archivos env locales y el escaneo de secretos, que necesita Docker). El inicio de un pedido es el primer commit de esa
  rama (`open <type>/<slug> --request <name>`). Un prompt muestra una sola cosa: lo que necesita autorización se ejecuta
  solo, en su propia llamada. El único prompt de una tarea es el push de `developer` por `/caw-merge`; bajo el
  `/caw-promote` y el `/caw-bugfix --merge` del owner, los pushes y etiquetas del flow no preguntan nada
  (`bash scripts/caw-work.sh promote`, `bugfix`).
- **El guard de la raíz:** en una sesión, `scripts/caw-guard.sh` (antes de cada llamada Bash y cada escritura), la facade
  de git `scripts/facade/git` (primera en el PATH de la sesión) y los hooks de los clones rechazan un movimiento de `qa`,
  `main` o de una etiqueta fuera del flow, una escritura dentro de una carpeta `.git` y lo que se salta los hooks de un
  clon; `scripts/caw-order.py` registra el `/caw-promote` y el `/caw-bugfix` del owner. Fuera de una sesión (una
  terminal) los bloqueos del flow se apartan.
- **Nada se commitea en la raíz:** cada cambio, planes y pedidos incluidos, se escribe y commitea en un clon de trabajo y
  entra en `developer` mediante `/caw-merge`, incluidos los movimientos del índice de `maintainers/`; la raíz recibe solo
  el fast-forward de `/caw-merge` y las publicaciones del git flow.
- **Los planes** se guardan en el idioma del owner y **los pedidos** en inglés; ambos, y todo lo demás en pantalla, se
  muestran en el idioma del owner, salvo el código y la configuración, que se muestran exactamente como son.

## `/caw-merge`

Solo cuando el owner lo pide. Ejecutarlo es la orden del owner para los pushes que hace.

- **Desde un clon:** hace merge de `origin/developer` en el clon, escribe los changelogs, ejecuta las pruebas que nombra
  `execute-before-commit.sh` con la base `origin/developer`, luego
  `bash scripts/check.sh --merge --base origin/developer --i18n-pending` (las validaciones de la diferencia), y luego la
  revisión de la diferencia ([revisiones](#revisiones)). Solo entonces, en la raíz, avanza `developer` en fast-forward
  hasta el commit del clon, hace push, borra la rama de trabajo y el clon.
- **Un clon de planes y pedidos** (`docs/<slug>`, de `/caw-draft-prompt` o `/caw-new-request`; o de un descarte, un
  archivo o una reparación): los mismos gates, sin qa y sin mover ningún pedido a `dev`; los pedidos se quedan en
  `to-do` para `/caw-request`. Ninguna de las skills ofrece el merge de un plan: el owner dice cuándo está listo, o
  escribe `/caw-merge`.
- **Sin clon:** se niega y no commitea nada.
- **No aquí:** una promoción (`/caw-promote`) y un fix de `qa` o `main` con su bajada (`/caw-bugfix`)
  ([releases](releases.md)).

## Revisiones

Un subagente `reviewer` con un contexto limpio, que no escribió el cambio (`.claude/rules/review.md`).

- **Tres preguntas:** lo pedido frente a lo hecho, qué fue más allá del pedido, qué existía y se perdió.
- **Merge en `developer`:** solo la diferencia que entra; lo que ya está en `developer` fue revisado.
- **La integración de `/caw-promote qa`:** sobre la candidata publicada, el rango desde la `qa` anterior; un defecto va a
  `/caw-bugfix qa`.
- **Un fix de `qa` o `main`:** bajo `/caw-bugfix --merge`, una revisión del fix contra su base antes de su publicación;
  una bajada no tiene ninguna, ni con un conflicto adaptado; **la revisión final de `/caw-promote main`:** todo desde la
  última etiqueta final, ampliada según haga falta ([releases](releases.md)).
- **Effort según la base:** `medium` hacia `developer` y para la integración, `high` para un fix y una producción; un
  rango demasiado grande para un contexto se divide en partes, cada una para su propio reviewer, en paralelo. No hay
  revisión independiente de una etapa, salvo la que cierra cada paso de un pedido con más de un paso.
- **Hallazgos:** un BLOCKER es solo una regla innegociable, un defecto de corrección, un cambio fuera del alcance del
  pedido, un riesgo que un error alcanza o una prueba que el pedido exige ahora; se corrige antes del merge y el fix se
  revisa. Un WARNING es solo uno de los tres casos de `workspace/rules/security.md` "Warnings": nunca devuelve el
  trabajo; va al panel numerado de avisos, con su caso, y el merge continúa solo después de que el owner responde `fix`,
  `request` o `accept` a cada uno. Un defecto pequeño dentro del alcance es un FIX, aplicado en el clon y nombrado en el
  resumen; nada más se informa. El brief lleva las autorizaciones del owner, y lo que cubren no es un hallazgo.
- **Nombres de empresa:** ningún script escanea términos de empresa. La sesión lee en busca de un nombre de empresa,
  cliente o proyecto antes de un commit, un push o un informe; uno encontrado es un aviso (caso 1 de
  `workspace/rules/security.md` "Warnings"), y solo el owner lo conserva.

Nunca hace merge con un check fallando o un BLOCKER abierto, y nunca reescribe `developer`, `qa` ni `main`.

## Receptor local de telemetría

Una fuente opcional de uso real: `scripts/caw-telemetry.py` recibe el OpenTelemetry de Claude Code de las sesiones de un
workspace instalado en la misma máquina. Las fuentes por defecto del registro de uso siguen siendo los hooks y las
transcripciones, sin ningún servicio en ejecución; el receptor solo se ejecuta cuando lo inicias.

```bash
python3 -I -B scripts/caw-telemetry.py start --background   # listens on 127.0.0.1:14318 (--port, 0 for a free one)
python3 -I -B scripts/caw-telemetry.py status
python3 -I -B scripts/caw-telemetry.py env                  # the variables a sending session needs
python3 -I -B scripts/caw-telemetry.py stop
```

- **Solo local:** escucha en `127.0.0.1` y rechaza cualquier otra dirección de bind, así que otra máquina no puede
  alcanzarlo; también rechaza una petición de una página web (un header `Origin` u otro `Host`). No envía nada a ninguna
  parte.
- **Protocolo:** OTLP sobre HTTP con JSON, `POST /v1/logs` y `POST /v1/metrics`; un cuerpo por encima de `--max-body`
  (1 MiB por defecto), también una vez descomprimido de gzip, se rechaza.
- **Solo metadatos:** una lista de permitidos de claves de atributos: el nombre del evento o de la métrica, la hora, el
  id de sesión, el nombre de la herramienta, el éxito, la duración, el modelo, los recuentos de tokens, el costo y el tipo
  de token. El prompt, la entrada, los parámetros y la salida de herramientas, el contenido de archivos, los comandos, los
  textos de error y la cuenta nunca se escriben.
- **Dónde:** una línea JSON por registro en `logs/telemetry/<yyyy-mm-dd>.jsonl` de la raíz principal (ignorado por git;
  también desde un clon de trabajo), archivos con modo 600; los días de más de 30 se eliminan al arrancar y en el primer
  registro de cada día nuevo.
- **Envío:** `env` imprime las variables de una sesión emisora: `CLAUDE_CODE_ENABLE_TELEMETRY=1`, los exporters `otlp` de
  logs y métricas, `OTEL_EXPORTER_OTLP_PROTOCOL=http/json`, el endpoint en `127.0.0.1` y su puerto, y
  `OTEL_LOG_USER_PROMPTS=0` y `OTEL_LOG_TOOL_DETAILS=0`. El flag de registro de uso del producto fija las mismas siete
  líneas en el workspace instalado, que contiene el propio contrato (una instalación no tiene
  `scripts/caw-telemetry.py`). El stack de observabilidad del producto (`workspace/tools/observability/`) es un destino
  aparte, con sus propios ajustes en `~/.claude/settings.json`; mientras `--otel` está activo, el propio
  `.claude/settings.local.json` del workspace prevalece en sus sesiones.
- **Una instalación de prueba:** con el receptor en ejecución, en el workspace instalado (una instalación de prueba de
  `/caw-test-install`, bajo `tmp/`) ejecuta `python3 -I -B scripts/usage-log.py on --otel` (o
  `on --otel http://127.0.0.1:<port>` para otro puerto de `env`), y luego abre allí una nueva sesión de Claude Code: una
  sesión ya en ejecución conserva su entorno. `status` allí muestra el endpoint; `off`, u `on` sin `--otel`, retira solo
  las claves que añadió a `.claude/settings.local.json`. Un endpoint que no sea `127.0.0.1` o `localhost` se rechaza.
- **Prueba:** `python3 scripts/tests/test-caw-telemetry.py` (el área `telemetry-receiver` de
  `bash scripts/check.sh --list`).

## Repositorio público

Este repositorio es público: todo lo que se commitea, incluido `maintainers/`, puede leerlo cualquiera
(`.claude/rules/security.md`).

- Nunca commitees un término de empresa, el nombre de un cliente o proyecto, una ruta personal, una dirección de e-mail,
  una URL interna, un token o cualquier secreto, ni imprimas ninguno en un issue, commit, pull request o informe. Un
  nombre de empresa o cliente lo lee la sesión, no un escaneo ([revisiones](#revisiones)).
- Los análisis privados del uso real viven en `.work/`, ignorado por git, o en la capa custom del owner; el repositorio
  recibe el hallazgo general.
- Los archivos `.env` nunca se leen ni se editan; las plantillas `.env.example` sí.
- Los ejemplos y fixtures usan datos inventados (`acme`, `example.com`, `billing-api`).
- Un cambio que debilita una protección del producto (un hook, una regla deny, el gate, un modo de archivo) necesita la
  aprobación explícita del owner y la revisión en su merge.
