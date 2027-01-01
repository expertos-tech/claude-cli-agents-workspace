<!-- source: workspace/docs/usage.md sha256:ac2b67e0279dbcd581203288edef6c5ac69a88d866b9e6ab3a09903ade3867d1 -->

# Usar el workspace

Guía de uso del día a día. El diseño y sus motivos están en [overview.md](overview.md) y en la [decisión 0001](../../../../workspace/docs/decisions/0001-base-design.md).

- [La idea en una frase](#la-idea-en-una-frase)
- [Antes de la primera sesión](#antes-de-la-primera-sesión)
- [Abrir una sesión](#abrir-una-sesión)
- [El registro y la actualización](#el-registro-y-la-actualización)
- [Hacer un pedido](#hacer-un-pedido)
- [Dónde ocurre el trabajo](#dónde-ocurre-el-trabajo)
- [Olas: checkpoint, merge y continuación](#olas-checkpoint-merge-y-continuación)
- [Lo que Claude te pregunta](#lo-que-claude-te-pregunta)
- [Comandos](#comandos)
- [Revisión](#revisión)
- [Pruebas que una persona haría a mano](#pruebas-que-una-persona-haría-a-mano)
- [Proyectos](#proyectos)
- [Varias sesiones a la vez](#varias-sesiones-a-la-vez)
- [Validar](#validar)
- [Cambiar el propio workspace](#cambiar-el-propio-workspace)
- [Cuando algo sale mal](#cuando-algo-sale-mal)
- [Dónde está cada cosa](#dónde-está-cada-cosa)

## La idea en una frase

Tú dices **qué** quieres; Claude decide **cómo** y lo hace en un clon aislado, donde todo está permitido. La verificación pesada y las preguntas quedan en un solo lugar: el gate que lleva el trabajo a la base.

## Antes de la primera sesión

Una vez por workspace:

| Paso | Comando |
| --- | --- |
| Crear el workspace: el núcleo de solo lectura, la capa custom en `custom/` y la carpeta `.claude/` | lo hace el instalador (pregunta la carpeta); otro: `aiwp new <folder>` (pide la URL del repositorio de la capa custom, o `--custom <url>`; una respuesta vacía inicia uno local) |
| Comprobar Docker, que usan las validaciones | `docker info` |
| Crear el `.env` rellenado de las herramientas de validación, `custom/env/docker.env` | `/local-env docker`, en una sesión; luego rellena los valores en un editor |
| Opcional, pero la única forma de medir las sesiones: levantar el stack de observabilidad (un Grafana local) | `/run-tools`, en una sesión, marcando Observability; luego su README activa la telemetría de Claude Code |

A partir de ahí `.claude/` se mantiene al día sola: un hook de inicio de sesión ejecuta `setup-claude.sh`.

Para eliminar un workspace, devuelve antes el permiso de escritura, ya que el núcleo es de solo lectura: `chmod -R u+w <folder> && rm -rf <folder>`. Haz push de `custom/` y de tus proyectos antes: se van con él.

## Abrir una sesión

```bash
cd <workspace> && aiwp
```

`aiwp` comprueba si hay una release nueva (como mucho una vez al día, límite de 5 s; sin conexión sigue adelante) y, cuando la hay, imprime "A new workspace version X was detected (this workspace: Y). Run `aiwp update` to update; opening this workspace on Y." Luego ejecuta `setup-claude.sh` e inicia `claude` en la versión actual, con los argumentos que des después de `--` (`aiwp -- --resume`). Abrir nunca actualiza. Después de una actualización interrumpida, se niega a abrir hasta que `aiwp repair` (o `aiwp update`) restaure el workspace. `claude` solo también abre el workspace: cuando hay una release nueva, el inicio de la sesión lo dice, y Claude te indica que cierres la sesión y ejecutes `aiwp update` en una terminal.

**Nunca dentro de una sesión.** Desde una sesión de Claude Code (su herramienta Bash, un hook) `aiwp` rechaza `update`, `rollback`, `repair`, `forget`, la apertura y un `new` sobre una carpeta registrada, y `guard-bash` también los deniega: cambian las reglas de la sesión abierta o inician `claude` dentro de ella. `aiwp list`, `check`, `network`, `docker-fix`, `version` y `--help` funcionan en cualquier lugar. Un comando desconocido es un error de uso; los argumentos para `claude` van después de `--`.

- **Los componentes:** `scripts/aiwp-cmds.sh` ejecuta los programas de `scripts/components/`, encontrados mediante `AIWP_COMPONENTS`. Una sesión la recibe del `env` de `.claude/settings.json`, que escribe `setup-claude.sh`; en tu propia terminal, expórtala antes de ejecutar el script (`export AIWP_COMPONENTS=<workspace>/scripts/components`), si no, se niega nombrando la variable.
- **Siempre en la raíz del workspace**, incluso para trabajar en un proyecto: ahí es donde valen `AGENTS.md`, las reglas y los hooks.
- **Una sesión por pedido.** Cuando el asunto termine, usa `/clear` o abre otra sesión. Una sesión larga sale cara: cada paso vuelve a leer todo el contexto.
- **Effort:** `medium` sirve para un trabajo de alcance claro. Súbelo a `high` con `/effort high` cuando el cambio toca un hook, un permiso, un merge o la seguridad, o para depurar una falla difícil. Para un único paso difícil, escribe `ultrathink` en el prompt.
- **Nombre de la sesión:** la lista de sesiones (`/resume`) muestra a qué workspace y a qué pedido pertenece cada sesión, y dónde está el pedido. La primera parte es el tag del workspace, `<tag>` abajo ("Tag" abajo; sin tag los nombres son los mismos sin él: `ai-workspace-01`, `rq-<words>`, `ai-workspace-release-<...>`). Una sesión nueva es `ai-<tag>-01`, `ai-<tag>-02`... (uno más que la sesión abierta de mayor número con el mismo tag, por el nombre que muestra la lista de sesiones, `ai-<tag>-01` si no hay ninguna; después de `/clear`, en el primer prompt). `/request <file>` la nombra `<tag>-rq-<words>` a partir de la línea `**Session:** rq-<a>-<b> | rq-<c>-<d>` del pedido, la primera sugerencia que ninguna sesión abierta tiene, si no la segunda (sin esa línea: las primeras palabras del nombre del archivo; `/request <text>`, un pedido escrito sin archivo, y `/bugfix qa|main <description>`: un nombre provisional con las primeras palabras del texto, que Claude sustituye enseguida por un resumen funcional del trabajo, de dos a cuatro palabras en tu idioma, como `atualizar-indice-reqs`); ambas ocupadas: Claude te pide un nombre nuevo. Su panel de cierre la vuelve `<tag>-rq-done-<words>`, su merge en `developer` `<tag>-rq-closed-<words>`; `/promote qa|main <project>...` es `ai-<tag>-release-<the first project>` (sin proyecto, `ai-<tag>-release-<qa|main>`), luego `ai-<tag>-closed-release-<...>`, y `/bugfix qa|main <description>` `<tag>-fix-<words>`, `<tag>-fix-done-<words>`, `<tag>-fix-closed-<words>`; el primer guardado de `/draft-prompt` la nombra `<tag>-plan-<words>` y el de `/new-request` `<tag>-new-rq-<words>` (las palabras del slug del archivo; escribir cualquiera de los comandos no nombra nada), y el `/merge` de su clon, en la sesión que escribió allí, `<tag>-plan-closed-<words>` o `<tag>-new-rq-closed-<words>`; `/merge` no recibe parámetro y, por lo demás, conserva el nombre que tiene la sesión. Un nombre que otra sesión abierta ya tiene nunca se da: un nombre final ocupado por una sesión terminada que dejaste abierta primero te pide que la cierres o que tomes el sufijo `02`. `/rename-workspace <text>` nombra la sesión `<tag>-rq-<text>`; el `/rename` de Claude Code funciona como siempre, hasta el siguiente de estos cambios. Un nombre que da una skill cambia en unos segundos, sin ningún mensaje tuyo: Claude lanza un pequeño subagente en segundo plano, cuyo final dispara el hook.
- **Tag:** de 3 a 5 caracteres que dicen, en el nombre de cada sesión, a qué workspace pertenece, para que las pestañas de dos workspaces nunca se confundan: primero una letra minúscula, luego letras minúsculas o dígitos (`acmep`, `games`), distinto en cada workspace de la máquina. `aiwp new` lo pide, con una sugerencia a partir del nombre de la carpeta (`ai-workspace-games` da `games`), y `aiwp update` se lo pide una vez a un workspace que no tiene ninguno. Es la única línea de `.claude/workspace-tag`, solo en tu workspace: edítala para cambiar el tag, y los nombres dados después llevan el nuevo.
- **Idioma:** Claude responde en tu idioma preferido de comunicación, el que `aiwp new` preguntó al crear el workspace, aunque ejecute un archivo de pedido escrito en inglés. Es el ajuste `language` de Claude Code en `.claude/settings.local.json` del workspace (por ejemplo `"language": "portuguese"`); `aiwp update` nunca cambia ese archivo. Sin ninguno puesto ahí ni en tu `~/.claude/settings.json`, Claude responde en el idioma en que escribes. Para ponerlo o cambiarlo después, edita esa clave. Todo lo que Claude te muestra está en ese idioma: planes, pedidos, documentos, reglas, resúmenes y paneles. El código y la configuración se muestran exactamente como son; los comentarios y docstrings mostrados para leer están en tu idioma; un bloque para copiar en un archivo, un diff, un patch, un mensaje de error o la salida de un comando se muestra literal y se explica alrededor. Un plan (`custom/plans/`) se guarda en tu idioma; un pedido se guarda en inglés, incluidos sus encabezados y etiquetas en negrita.

## El registro y la actualización

La carpeta de datos guarda `workspaces.json`, con todo workspace instalado (ruta, versión, creado, actualizado). `aiwp new` registra un workspace, y la primera ejecución de `aiwp` en uno no registrado lo añade.

Toda versión que muestra `aiwp`, al instalar, en `list`, `update` y `version`, y la línea `Workspace version: X.` al inicio de la sesión, es la versión exacta de lo instalado: de una etiqueta de release o candidata, esa etiqueta (`0.2.0`, `0.2.0-rc.1`); de `developer` o cualquier otro ref, la etiqueta más nueva alcanzable, los commits posteriores y el commit (`0.2.0-rc.1+12.9cca36d`). `aiwp version` también nombra el ref y el commit del que vino; `bash scripts/aiwp.sh version --exact` imprime solo la versión, para un script.

| Comando | Hace |
| --- | --- |
| `aiwp list` | Cada workspace registrado con su versión exacta y su estado: al día, actualización disponible (X), núcleo cambiado, carpeta ausente, fijado en X, detenido a medias |
| `aiwp forget <folder>` | Quita la entrada (de una carpeta que ya no existe, o que ya no actualizas); nunca toca la carpeta |
| `aiwp update` | Lista los workspaces registrados (número, versión, estado, ruta) y pregunta `[1] Update all` (por defecto), `[2] Choose which` (números) o `[3] Cancel` |
| `aiwp update <folder>` | Actualiza solo ese workspace, sin preguntar |
| `aiwp update --all` | Actualiza todos los workspaces registrados, sin preguntar |
| `aiwp docker-fix` | Registra el pedido que mueve tus contenedores generales del antiguo `custom/my-docker/` a `custom/my-dockers/` ("Contenedores generales") |

La actualización ocurre solo por comando, en una terminal, sin ninguna sesión abierta. `aiwp update` mueve la carpeta de datos a la release más nueva una vez, y luego actualiza cada workspace elegido: lo verifica contra su manifest, respalda lo que reemplaza en `.aiwp/backup/<version>/`, escribe un diario, intercambia archivos por rename y muestra el changelog. El núcleo incluye `scripts/components/`, de solo lectura como el resto. Un workspace donde una promoción directa de `custom/` con el comando reemplazado (`/promote main custom`) quedó a medias no se actualiza, y la ejecución lo dice: termina esa promoción con la release instalada y luego actualiza. Un workspace cuyo núcleo cambió o cuya carpeta falta se salta y se informa, y los demás siguen; una tabla resumen cierra la ejecución. Una actualización desde una versión que guardaba el trabajo en `tmp/` mueve el antiguo `tmp/work/merges/` a `.work/merges/`, el resto de `tmp/work/` a `.work/clones/`, `tmp/worktrees/`, `tmp/request.md`, `tmp/normalize/` y `tmp/deploy/` a los mismos nombres en `.work/`, `tmp/custom-repos/undone/` a `.work/undone-repos/`, `tmp/playground/` a `.work/playgrounds/` y `tmp/flow/` a `.work/release-tests/` (`scripts/work-folder.py`), manteniendo en funcionamiento los hooks de los clones y los worktrees; un stack final desplegado desde `main` o un playground que corre desde allí se nombra en una línea `attention:`: vuelve a desplegarlo con `/docker-deploy`, o detén y vuelve a iniciar el playground. A partir de entonces `tmp/` puede borrarse en cualquier momento, incluso con algo en ejecución. Cada actualización también adopta una vez el git flow sin `qa` en tu capa custom: `developer` creada desde `main` en `custom/` y en cada repositorio de un tipo (`custom/pocs`, `custom/tools`; enviada cuando hay remoto), el checkout de `custom/` movido a `developer`, y `.work/custom-main/`, la copia de solo lectura de `main` de `custom/` desde la que arrancan tus stacks de contenedores, rehecha (`bash scripts/custom-repos.sh adopt`). Una vez `custom/` está en `developer`, primero lleva tus POCs y herramientas a un repositorio por tipo (`bash scripts/custom-repos.sh apply`): las que `custom/` aún rastrea y las que un núcleo anterior convirtió en repositorios propios, cada una con todo su historial, sus etiquetas renombradas `<item>/<tag>`, `main` con cada una en su propia `main` y `developer` con su trabajo sin publicar. Un repositorio anterior nunca se borra: su `.git` se guarda en `.work/item-repos/` con su remoto, que no recibe nada, con lo que no se trae (sus otras ramas, su stash, notas, la versión staged de un archivo) nombrado, cada uno con el comando que lo muestra; una línea `kept:` dice lo que aún guarda que no está en ninguna otra parte y da el comando que lo elimina cuando ya no lo necesites, con su pequeño mapa de commits antiguos a nuevos conservado para los pedidos registrados sobre él. Cada paso se registra: una actualización que se detiene la termina o la deshace la siguiente. Lo que no puede hacer (un push fallido, cambios sin commit en `custom/`, cambios staged de `custom/` bajo `pocs/` o `tools/`, un repositorio anterior con otra rama en checkout o con un worktree vinculado) es un aviso con el comando a ejecutar, y la siguiente actualización lo intenta de nuevo.

- **Los workspaces fijados** (después de `aiwp rollback`) se dejan como están con `--all` y con Update all; elegir uno por número o por carpeta lo actualiza y quita la fijación.
- **Sin terminal:** se requiere `--all` o una carpeta; si no, es un error de uso (exit 2).
- **Un `claude` en ejecución:** antes de cambiar un workspace donde corre un proceso `claude` (su carpeta actual dentro del workspace), nombra el pid y pregunta. Con `--all` salta ese workspace salvo que añadas `--force`.
- **Exit code 1** cuando un workspace se saltó por un núcleo cambiado, un `claude` en ejecución o un error.

## Hacer un pedido

**Un pedido simple:** escríbelo en palabras.

```text
corrige el enlace roto en el README de my-project
```

**Un pedido funcional (una funcionalidad, un sistema):** el formulario es `templates/request.md`. Sus encabezados y etiquetas en negrita se quedan en inglés; el contenido va en tu idioma. Hay dos formas de rellenarlo.

| Forma | Cómo |
| --- | --- |
| Desde un texto suelto, organizado primero | `/draft-prompt <text or file>` convierte un texto dictado o apresurado en un plan en tu idioma (contexto, instrucciones, guía final con las lagunas como preguntas), guardado en `custom/plans/planning/` con su criticidad y prioridad en el índice; `/new-request <plan name or file>` escribe luego el pedido, después de evaluar el plan, investigarlo y proponer mejoras numeradas, cada una en el pedido solo si la aceptas |
| Desde ideas sueltas | `/new-request I want a monthly report of...`; Claude organiza primero el texto (no se guarda ningún plan), pregunta solo lo que bloquea, marca el resto como "decisión asumida" y lo guarda en `custom/requests/to-do/`, con su entrada en el índice |
| Tú mismo | copia `templates/request.md` a `.work/request.md` y rellénalo |

Luego `/request <name>` pregunta al índice de `custom/` dónde está el pedido y lo ejecuta desde su primer paso no hecho; `/request` solo lee `.work/request.md`.

- Los pedidos de `/new-request` viven en `custom/requests/`, dentro de la capa custom, un repositorio git propio: el historial de los pedidos se versiona allí.
- Los pedidos y planes de `custom/` están indexados: `custom/requests/`, `custom/plans/` y `custom/archive/` tienen cada uno un `index.json`, escrito solo por `scripts/index.py` (`bash scripts/aiwp-cmds.sh index <command>`), con el estado de cada ítem, el proyecto (`focus`), la criticidad, la prioridad, el orden (`round`, los pedidos `required` o `suggested` después de los que viene, aquellos con los que no debe correr) y el modelo, effort y estado de cada paso. Claude consulta el script y lee solo el archivo que devuelve; los `.md` conservan el contenido, sin línea de estado, y los `README.md` de las carpetas no tienen tabla (`rules/index.md`).
- Un pedido pasa por estas carpetas: `custom/requests/to-do/` mientras está pendiente (`ready`, o una idea con decisiones abiertas); `custom/requests/doing/` desde que `/request` abre su clon hasta `/merge` (ninguna lista ni panel de cierre lo ofrece de nuevo, y ejecutarlo otra vez pregunta si reanudar o empezar de nuevo; `bash scripts/aiwp-cmds.sh close <work> --discard` lo devuelve a `to-do/`, y `status` marca como `stale` uno que ningún trabajo abierto registra); `custom/requests/dev/` una vez que `/merge` lo llevó a `developer`, con un bloque "Execution" de lo hecho y, por repositorio, el commit que juzgó el gate; `custom/requests/qa/` una vez que `/promote qa` llevó su código a `qa` en cada repositorio que toca; `custom/requests/main/` una vez que `/promote main` lo llevó a producción, tras validarlo contra el código. Un pedido solo de `custom/` (sus POCs, sus herramientas, el propio `custom/`), que no tienen `qa`, va de `dev/` directo a `main/` con `/promote main <target>`. Un cambio escrito en la conversación, sin archivo de pedido, se hace de inmediato a partir de un borrador corto en `.work/requests/`, sin entrada en el índice: `/merge` lo registra, ya entregado, en `custom/requests/dev/`. Un pedido está en curso mientras `developer` de `custom/` o cualquier rama de trabajo de su remoto lo tiene en `doing`: ninguna lista, panel ni otra sesión lo ofrece. Cada movimiento lo hace el script del índice, el archivo y su entrada juntos, en un clon temporal de `custom/`, comprobado para que contenga solo ese movimiento y enviado a `developer` de `custom/` de inmediato (un push de otra sesión mientras tanto lo mezcla el merge driver propio del índice, sin preguntas; un movimiento que otra sesión hizo del mismo pedido lo rechaza); el checkout de `custom/` no recibe commit y solo avanza por fast-forward cuando no tiene nada sin commit; una promoción mueve sus pedidos justo después de su publicación, y uno con un repositorio aún no promovido espera (`bash scripts/aiwp-cmds.sh index show <name>` lo nombra, con la etiqueta de cada repositorio leída de git). Una idea es un pedido en `to-do` con `ready` falso; no hay backlog.
- `/request` reanuda un pedido en su primer paso no hecho y registra el inicio y el fin de cada paso, y cada subida de effort, con su tiempo; rechaza un pedido con `ready` falso; uno cuyo predecesor `required` sigue pendiente, o cuyo pedido `notWith` está en `doing`, te pregunta primero, nombrando cada uno (`Wait`, recomendado, o `Start anyway`, que registra con el inicio), y ejecuta uno fuera de su orden `suggested` con un aviso de una línea. `/request --status` muestra lo que hace esta sesión: los pasos, el porcentaje del effort hecho (pesos `low` 1, `medium` 2, `high` 3), el tiempo transcurrido y una previsión a partir de los pasos ya hechos ("no basis yet" antes del primero), cada dato diciendo de dónde viene. `/new-request --status` muestra el panel de pendientes, de solo lectura, como tablas Markdown en tu idioma con un semáforo por fila (🔵 en ejecución, 🔴 alta, 🟡 media, 🟢 baja, ⚪ sin criticidad), solo los ítems pendientes: por grupo de `custom/groups.json` (cada plan y pedido tiene su `subject`; sin archivo de grupos, por proyecto), los pedidos en ejecución y los libres para ejecutar, luego los bloqueados con lo que falta decidir y por quién y los planes aún sin pedido; cada uno con su criticidad (`*` cuando se infiere, `—` para backlog), luego las decisiones que te esperan, las sesiones que ya no corren con los comandos para reanudarlas o terminarlas, y por último el siguiente pedido a ejecutar y el plan a convertir en uno; `--open` muestra el mismo panel; `--doing` (con la rama, el clon, el paso actual y el porcentaje), `--done` (`dev`, `qa` y `main`, con la etiqueta de cada repositorio) y `--archive <days>` una tabla por estado. Un pedido en ejecución nunca se ofrece para ejecutar: se nombra `<name> running: session <session>, step <step>, branch <branch>`.
- `/request --drop <name> [reason] [--by <name>]` y `/draft-prompt --drop <name> ...` descartan un pedido pendiente o un plan aún en planificación a `custom/archive/dropped/`, sin preguntar nada: un commit del movimiento, luego uno del motivo y del sustituto (las referencias al ítem descartado pasan a él), enviados a `developer` de `custom/` de inmediato. Un pedido cuyo clon está abierto, o ya con merge, y un plan ya promovido se rechazan. `/archive [--plans | --requests] [--days N]` mueve los pedidos en producción y los planes promovidos desde hace más de N días (por defecto 7) a `custom/archive/` en un commit, enviado de la misma forma, solo cuando lo pides; nada del archivo se lee salvo que lo pidas.
- Los planes de `/draft-prompt` viven en `custom/plans/planning/`, sin línea de estado: el índice guarda la criticidad de cada uno (`high`: un hueco de seguridad o de datos, un flujo roto que bloquea el uso diario, o algo que otro ítem pendiente espera; `medium`: una mejora real de un flujo usado a menudo; `low`: higiene, comodidad, nombres), su prioridad (propuesta igual a la criticidad) y su estado (`planning`, luego `promoted` con el nombre de su pedido). El resumen en pantalla dice dónde quedó el plan nuevo y por qué. `/draft-prompt screen <text>` no guarda nada: imprime el plan entero, listo para copiar. Un pedido claro de una o dos líneas igualmente recibe su plan, corto y guardado, y el resumen da el comando `/new-request`.
- `/draft-prompt` y `/new-request` nunca escriben en el checkout de `custom/`: antes de su primera escritura abren un clon de trabajo de él en `docs/<slug>` (un pedido de un plan aún sin merge va en la rama del plan; un plan o pedido escrito durante un trabajo, en el clon de `custom/` que ese trabajo ya tiene, y entra con su `/merge`), y commitean allí el plan y su índice, o el pedido y su índice, en cada versión (desde un plan, con el plan movido a `promoted` bajo el nombre del pedido); el clon hace push de su rama, y `/merge`, que escribes tú, los lleva a `custom/`, donde `/request <name>` encuentra entonces el pedido; `/request` commitea y hace push del movimiento a doing (mediante `bash scripts/aiwp-cmds.sh open --request`), el registro de sus pasos con cada ola, `/merge` el movimiento a dev, `/promote qa` y `/promote main` los movimientos a qa y main, cada uno desde un clon temporal de `custom/`, nunca en su checkout, y una ola su punto de continuación ([Olas](#olas-checkpoint-merge-y-continuación)).
- `aiwp new` prepara `custom/`: clona el repositorio cuya URL des (uno vacío recibe un esqueleto), o inicia uno local; luego añade `custom/my-dockers/README.md`, las reglas de tus contenedores generales, sin commit (cada `aiwp update` lo vuelve a añadir cuando falta, nunca sobre el tuyo). Si la carpeta falta más adelante, la sesión lo dice al inicio, y `bash scripts/setup-claude.sh --custom-repo <url>` en una terminal la clona.

El pedido escrito es tan grande como lo que pediste. `/new-request` elige uno de tres tamaños antes de escribir y dice cuál:

| Tamaño | Cuándo | Qué sale | Tope |
| --- | --- | --- | --- |
| Ajuste | cambia un comportamiento de algo que existe ("añadir un overlay de confirmación") | unas pocas líneas: qué, dónde, hecho cuando, effort | unas 120 palabras |
| Funcionalidad | una capacidad nueva en un sistema que existe | objetivo, reglas, criterios de aceptación, fuera de alcance, pasos y effort | unas 400 palabras, como mucho 8 reglas |
| Sistema | un sistema nuevo, arquitectura, infra, integración externa, datos personales | el formulario completo | sin tope |

- Una regla que no declaraste no se escribe, salvo que sin ella pudieran construirse dos cosas distintas.
- ¿Demasiado grande o demasiado pequeño? Responde "más pequeño" o "más grande".
- Un pedido del tamaño de ajuste puede ir directo a la sesión, sin archivo.
- En pantalla muestra un resumen, no el pedido: el archivo, el tamaño, el objetivo, una línea por regla de negocio, lo que cubren los criterios de aceptación, cada decisión asumida, las mejoras aceptadas y rechazadas, las preguntas abiertas, las autorizaciones y los pasos con su effort. Pide el pedido entero para verlo.

**Effort por paso.** Cada pedido escrito lleva el effort que pide cada paso: una línea en el tamaño de ajuste y, en los demás, un encabezado `### stepN:` por paso en "Steps and effort", con el modelo y effort de cada paso en el índice. Ajustas la sesión con `/effort <level>` antes de cada paso; Claude dice al inicio de cada uno qué nivel pide y pasa ese nivel a los subagentes del paso.

| Effort | Cuándo |
| --- | --- |
| `low` | un cambio mecánico: un texto, una etiqueta, un rename |
| `medium` | un alcance claro; el predeterminado |
| `high` | donde importa la verificación: seguridad, datos personales, dinero, permisos, migración, un paso destructivo, un bug en código que existe |

Qué esperar:

- Claude pregunta las **lagunas funcionales**, todas a la vez, antes de empezar. No pide tu aprobación para decisiones técnicas.
- Una pregunta o un pedido de solo lectura se responde directamente, sin rama ni prueba.
- Al final, un resumen corto: qué cambió, qué se verificó y cómo, qué falta. Un check que falla se informa como falla, con su salida.

## Dónde ocurre el trabajo

- **Una pregunta o una lectura:** Claude responde; no se abre nada.
- **Un cambio en un proyecto o una POC:** Claude abre un clon en `.work/clones/<date>-<subject>/<clone>/` (`<clone>`: la ruta del repositorio relativa a `projects/`, cada `/` escrita como `--`) (`bash scripts/aiwp-cmds.sh open`), dice la ruta y trabaja solo allí. En el clon Claude trabaja sin preguntar: `guard-bash` aprueba una línea cuando cada comando de ella corre en ese clon, cada ruta que nombra se queda en él y nada actúa sobre un sistema remoto (un push, una publicación, un deploy, una CLI de nube, `ssh`); lo que no puede determinar sigue el modo de permisos de Claude Code. Cada commit va solo al remoto, tras un escaneo de secretos de los commits que salen; un commit con un secreto o un `.env` se queda en el clon.
- **Un paso cada vez:** `/request`, `/merge` y `/new-request` corren como flows: un programa (`bash scripts/flow.sh`) le dice a Claude el siguiente paso, hace solo lo que no necesita decisión (el clon, las pruebas de lo que cambió con su lint y build, los commits, los registros, el panel de cierre) y rechaza, la primera vez, lo que el paso no autoriza, de modo que el trabajo no depende de lo que la sesión aún recuerde. El flow nunca detiene el trabajo y no necesita clave: lo que rechaza dos veces por el mismo motivo sigue fuera de él, y Claude vuelve a él en el paso siguiente. Una prueba que una protección bloquea, o que sigue fallando después de algunas correcciones, queda sin comprobar. Encuentras cada una de ellas en la línea `Outside:` del panel de cierre, y `/merge`, que nunca sale de sus pasos, pide esa prueba de nuevo y no entra nada sin ella. Un pedido ya empezado se retoma sin preguntar, salvo que pidas empezarlo de nuevo u otra sesión esté trabajando en él.
- **Cuáles son las pruebas de un proyecto:** el programa encuentra la prueba de cada archivo cambiado por el patrón de su lenguaje; lo que se sale del patrón es una línea de `custom/tests-config.json`, que Claude propone y `/merge` mantiene. En `/merge` también pone pequeños errores en las líneas cambiadas y muestra los que ninguna prueba notó: cada uno recibe una prueba mejor, o el motivo por el que no importa.
- **Qué viene después:** el panel ofrece el siguiente pedido del mismo proyecto, si no de su grupo. Los grupos son tuyos, en `custom/project-groups.json`: `{"billing": ["billing-api", "billing-web"]}`; sin archivo, cada proyecto es su propio grupo.
- **Llevarlo a la base:** `/merge`, sin parámetro, toma todo trabajo listo de esta sesión (cada clon que abrió con un commit por delante de su base), listado en su primera respuesta, sin preguntar cuál: un solo `/merge` para todos. Varios trabajos entran uno tras otro, cada uno con sus propias pruebas y su propia revisión; recibes un panel de avisos para todos, una pregunta solo por un problema que un trabajo no puede resolver (corrígelo a tu manera, deja fuera ese trabajo o retén los demás), y un panel de cierre; los trabajos listos entran entretanto. Un trabajo que no entró necesita un nuevo `/merge`. El destino es la única rama que indica el tipo de la rama del clon (`python3 -I scripts/git-flow.py table`; `developer` para el trabajo común). Hace merge del destino en el clon y escribe las entradas del `CHANGELOG.md` del proyecto bajo `## [Unreleased]`, sin número de versión (la versión viene de `/promote` y `/bugfix`, `rules/docs.md`), antes del gate. El gate trae el destino al día, rechaza una rama que lleva commits de otra rama permanente (el bloqueo de merge), ejecuta la prueba de la diferencia (las pruebas que `scripts/execute-before-commit.sh` nombra con la base) y el `validate.sh` completo, escanea cada commit entrante en busca de secretos, escribe la auditoría de lo que sale de la base (archivos borrados o renombrados fuera, pruebas eliminadas o desactivadas, SQL destructivo, infra, dependencias, los avisos) y pide una revisión contra el pedido. Solo una regla innegociable detiene el gate: un secreto o un archivo env, un comando de prueba que falla, un check que cambia archivos rastreados, la regla de alcance de la normalización. Todo otro check de `validate.sh` que falla (lint, vulnerabilidades, infra, cobertura...) es un aviso: va a la auditoría bajo "Warnings", `/merge` lo muestra en su panel de avisos y continúa solo después de que decidas cada uno. `/merge` lo escribes solo tú: el gate rechaza la fase 2 en otro caso. Solo se te pregunta por lo que el pedido no explica. Luego el destino avanza por fast-forward exactamente al commit que pasó, y el clon puede cerrarse (`aiwp-cmds.sh close`). `/merge` nunca promueve ni hace deploy.
- **Homologación y producción:** `/promote qa` y `/promote main` llevan un proyecto de `developer` a `qa`, y luego la candidata homologada a `main`; `/bugfix qa` y `/bugfix main` abren y trabajan un fix de `qa` o de producción desde su última versión, sin publicar nada, y `/bugfix --merge` lo publica y lo baja. Escribes cada uno; bajo esa orden las ramas, merges, pushes y etiquetas se ejecutan sin más preguntas ([Proyectos](#proyectos)).
- **La copia de la tarea:** al final de una tarea Claude la publica en el Docker local con `aiwp-cmds.sh up <work>/<clone>`, como una copia en su propio grupo compose `agent_<MMDD>-<slug>` (`--<clone>` añadido cuando otro clon del trabajo lo posee), con cada puerto movido a uno libre en 61000-65535. Nunca toca el stack final. Sus redes son internas, con un gateway aislado (Docker Engine 28 o posterior), de modo que un contenedor sin puerto publicado no alcanza ni el host ni el exterior; `up` rechaza lo que su aislamiento requiere (red del host, un socket de Docker o un bind fuera del clon, redes o volúmenes externos, Docker anterior al 28). Un servicio con una clave fuera de la lista segura (privilegios, capabilities, devices, sysctls...) arranca con un aviso, y `exec` en él sigue el modo de permisos en lugar de ser aprobado por el hook. `aiwp-cmds.sh down <work>/<clone>` la detiene; `close` y el gate la destruyen. Claude trabaja libremente dentro de ese grupo sin prompt (`down -v`, `logs`, `exec` en un contenedor aislado), volúmenes incluidos; arrancarla o reconstruirla pasa de nuevo por `up`.
- **Publicación y deploy:** pídelo, en el pedido ("Al final, publica la versión candidata en el feed") o en un mensaje, y Claude lo hace: un paquete, una imagen, un sitio, una aplicación en una nube, lo que sea que publique el proyecto, con el comando del propio proyecto. En un pedido es el final del trabajo, o del paso que lo pide, después de las pruebas; en un mensaje, se hace ahora, con o sin pedido, desde cualquier rama, y con archivos sin commit Claude avisa y pregunta qué va. Cada comando que alcanza otro sistema sigue el modo de permisos de Claude Code. Luego Claude lo lee de vuelta desde donde fue a parar y muestra la línea (`Delivered:` en el closing board); sin eso el paso queda abierto, salvo que digas que lo viste allí o que lo abandones. `developer`, `qa`, `main` y las etiquetas de versión siguen moviéndose solo con sus comandos.
- **Pruebas que pides:** escríbelas en el paso ("Tests: las pruebas de la biblioteca"), o dilo durante el trabajo. Se ejecutan aunque no haya cambiado ningún código, además de las que exige el propio cambio.
- **`projects/` siempre se queda en `developer`.** Nadie edita ahí; solo el gate mueve la base.

## Olas: checkpoint, merge y continuación

Una ola es cada etapa de un plan por etapas (la sección "Steps and effort" del pedido, el estado de cada paso en el índice). Un pedido con un paso, o ninguno, es una ola, que se cierra cuando termina. Una pregunta o una lectura no abre ninguna ola.

- **Una parte va a la base solo cuando escribes `/merge`**, cuando lo decidas. Una base que publica a producción: el gate pregunta antes de hacer el merge. Una rama de migración también espera tu orden.
- **Cuando la ola se cierra**, Claude:
  1. hace el checkpoint: un commit en el clon, que va solo al remoto (`aiwp-cmds.sh status` muestra `not-pushed=0`);
  2. añade al pedido que se estaba ejecutando, en `custom/requests/doing/`, dónde se detuvo (el trabajo, el clon, la rama y el sha), las decisiones tomadas, los ítems abiertos y los siguientes pasos con su effort; el pedido se queda en `doing/`, y el siguiente `/request` lo reanuda;
  3. cuando la ola reunió avisos, primero muestra el panel de avisos: cada aviso numerado (`W-1`, `W-2`...), con lo que se vio, su caso (1: la sesión no puede resolverlo; 2: rompería una regla innegociable; 3: el pedido, tal como se pidió, rompe un flujo), por qué puede ser un problema y una sugerencia. Nada más es un aviso: un defecto pequeño dentro del alcance se corrige y se nombra en el panel, y ningún aviso, el resultado normal, significa que no hay panel de avisos. La sesión se detiene ahí hasta que respondas cada uno: `fix` (hecho ahora y probado de nuevo), `request` (un pedido `ready` en `custom/requests/to-do/`) o `accept` (el riesgo se mantiene, nunca se vuelve a informar);
  4. termina la respuesta con el panel de cierre: primero un resumen en palabras sencillas de lo hecho en la sesión y lo que cambia para ti, luego las líneas técnicas (una sin nada que decir se omite), cuya línea `Warnings:` lista tu decisión sobre cada aviso: qué se hizo y se verificó, las direcciones de la copia, un ítem a probar por criterio de aceptación, lo que falta, el pedido a reanudar y las dos salidas: `/merge` para aprobar, `aiwp-cmds.sh close <work> --discard` para descartar el trabajo. En un pedido con más de un paso, un paso con pasos restantes ofrece `/request <name>` para el siguiente en lugar de `/merge`: el trabajo entra en `developer`, y el pedido en `dev`, solo después de su último paso (`/merge` lo rechaza antes, sin cambiar nada), y la revisión del merge cubre entonces solo lo que las revisiones de los pasos no vieron. Tras el panel la sesión se detiene; la siguiente ola empieza en una sesión nueva, con `/request <file>`.
- La sesión no termina su respuesta con un commit que falta en el remoto: un hook la hace intentarlo de nuevo o decir por qué no pudo.

Regla completa: `rules/git.md`, secciones "Gate" y "Waves".

## Lo que Claude te pregunta

El resto sigue el modo de permisos de Claude Code: el auto mode juzga lo que es destructivo.

| Situación | Qué ocurre |
| --- | --- |
| Un gate con algo que el pedido no explica, destrucción fuera de la máquina, o una base que publica a producción | una pregunta, en una ronda, antes del merge |
| Una línea que mezcla un comando aprobado con comandos en el clon | rechazada con "Run it alone": Claude ejecuta primero los otros y el pedido solo, así la pregunta muestra solo este |
| Borrar una base de datos: `docker volume rm`, `docker compose down -v`, `DROP`/`TRUNCATE`, borrar una carpeta `.data/` | Claude dice qué se va, y el hook pide tu confirmación |
| `/promote qa`, `/promote main`, `/bugfix --merge` (`qa` o `main` se mueve, y su etiqueta se envía; `/bugfix qa` y `/bugfix main` solo abren y trabajan el fix) | solo cuando escribes el comando; luego un plan y ninguna pregunta en medio, salvo un conflicto entre proyectos, una elección que el plan no puede hacer o un defecto hallado antes de la publicación (corrígelo en la promoción, o cancela) |
| `aiwp-cmds.sh apply --apply` (Terraform en la nube) | confirmación del plan mostrado, y solo a tu pedido |
| Una publicación o un deploy que pediste, con archivos sin commit | un aviso y una pregunta: hacer commit de ellos primero, o publicar tal como está |
| Un paso con un criterio de aceptación sin probar, o algo pedido para publicar que nadie vio llegar | lo que falta, y tu decisión: hacerlo ahora, dejar el paso abierto, o cerrarlo tal como está |
| Borrar, mover o vaciar los datos de Grafana (`tools/observability/.data`), donde sea que corra | confirmación, incluso en un clon |
| `aiwp-cmds.sh deploy` (actualiza el stack final de un proyecto, con los pasos de `/docker-deploy`), `checkpoint`, `developer --create`, `qa --create` y `gate --untested` | el hook imprime un aviso y el modo de permisos decide |
| `aiwp-cmds.sh close --discard` (borrar trabajo sin merge) | confirmación |
| Una escritura git en `projects/` o en el núcleo fuera del gate y de los scripts del flow, Terraform fuera de `apply`, `git push --no-verify`, un movimiento fuera del git flow (una rama sobre la base equivocada, una rama permanente o una etiqueta movida a mano) | rechazado, con la forma correcta |
| Un subagente en Fable | el hook pide tu confirmación |
| Borrar un proyecto, POC o herramienta entero | Claude muestra el comando; **tú** lo ejecutas |

## Comandos

| Comando | Hace |
| --- | --- |
| `/merge` | Toma todo trabajo listo de los clones de esta sesión, sin parámetro, cada uno a la única rama que indica su tipo, por el gate, escribiendo las entradas del `CHANGELOG.md` bajo `Unreleased` y moviendo el pedido a `custom/requests/dev/` con lo hecho |
| `/promote qa [<project>...]` | `developer` a `qa` en los proyectos elegidos y aquellos de los que dependen: la candidata `vX.Y.Z-rc.N` (una nueva candidata del mismo ciclo renombra su sección del `CHANGELOG.md` en su sitio), el build sobre el commit exacto (un defecto hallado aquí se corrige dentro de la promoción cuando tú lo dices, con su entrada en el changelog, o la promoción se cancela), `qa` por fast-forward y la etiqueta, y luego, sobre la candidata publicada, la prueba completa de la diferencia respecto a la `qa` anterior y la revisión de la integración (un defecto va a `/bugfix qa`); devuelve la etiqueta y el commit a desplegar |
| `/promote main [<project>...]` | La candidata homologada de `qa` a producción: la `vX.Y.Z` final, las dependencias hechas finales, las suites completas proporcionales al cambio y consolidadas, la revisión final por proyecto (los pedidos en `qa` que cubre validados contra el código), un defecto hallado allí corregido dentro de la promoción cuando tú lo dices, con su entrada en el changelog, una nueva prueba y una revisión de retorno, o la promoción cancelada, `main` por fast-forward (un pull request cuando `main` está protegida), la etiqueta y su release en GitHub (se nombra un repositorio que no está allí, y la promoción se mantiene), y luego el ciclo cerrado en `qa` y `developer`; los pedidos pasan a `main/` |
| `/bugfix qa\|main [<description>]`, `/bugfix --merge [<work>]` | Un fix de homologación o producción desde su última versión, en cada repositorio que toca como una unidad: `/bugfix qa\|main` abre un clon por repositorio en `fix-qa/` o `fix-main/` (un repositorio hallado después se une con `open <type>/<slug> <repo> --work <work>` en la misma rama) y trabaja el fix, sin nada publicado, etiquetado ni versionado; `/bugfix --merge` lo ejecuta hasta el final sin preguntas: el gate de cada clon, una revisión de todos antes de cualquier push (un BLOCKER lo detiene sin nada enviado), la candidata `vX.Y.(Z+1)-rc.1` o el patch `vX.Y.(Z+1)` con su etiqueta en todos los repositorios o en ninguno (la misma orden otra vez completa una parada), luego la bajada `main` → `qa` → `developer` sin revisión, solo el build y las pruebas de cada paso, cada changelog inferior escrito por el flow y una etiqueta de bajada `down/<tag>` dejada en `developer`, y al final todos los trabajos del fix cerrados, todos o ninguno; una bajada que quedó pendiente no bloquea nada. `bash scripts/aiwp-cmds.sh bugfix analyze <work>` escribe el paquete de análisis del siguiente paso en `.work/way-down/`; `bugfix regularize <repo> <upper> <lower>` limpia una bajada hecha fuera del flow (un squash) |
| `/changelog-update [<project>... \| custom]` | Numera los grupos del `Unreleased` de un changelog en versiones fechadas sin promoción ni etiqueta, en un clon de trabajo con un pedido en `doing` que los lista, y luego `/merge` |
| `/commit [--all] [--repo <dir>]` | Un commit por cambio lógico, en un clon o en `custom/` |
| `/push [--repo custom \| <work>/<clone>]` | Hace push de `custom/`, o repite el push de un clon cuyo push automático falló |
| `/docker-deploy [developer\|main] [<repo>]` | Actualiza el stack Docker local final de un repositorio desde `developer` o `main`, etiquetando las imágenes reemplazadas para rollback y sin borrar ningún volumen; solo a tu pedido |
| `/validate [folder] [--only <checks>] [--sonar]` | Ejecuta las validaciones en Docker |
| `/draft-prompt [screen] [text \| file]` | Organiza un texto suelto en un plan con su criticidad y prioridad en el índice, o lo imprime con `screen`; `--drop <name>` descarta un plan en planificación |
| `/new-request [ideas \| plan \| file]` | Construye un pedido funcional a partir de ideas o de un plan de `/draft-prompt`, y muestra un resumen; `--status [--doing \| --open \| --done \| --archive <days>]` lista lo que existe |
| `/request [name \| path \| text]` | Ejecuta el pedido escrito en un archivo desde su primer paso no hecho, o hace de inmediato lo que escribiste, nombrando la sesión según él ("Nombre de la sesión" arriba); `--status` muestra el progreso de esta sesión; `--drop <name>` descarta un pedido pendiente |
| `/archive [--plans \| --requests] [--days N]` | Mueve lo que está en producción o promovido desde hace más de N días (por defecto 7) a `custom/archive/`, en un commit |
| `/rename-workspace <text>` | Nombra la sesión `<tag>-rq-<text>` normalizado (`-02` cuando está ocupado); no abre nada, y ofrece un clon con la rama `feat/<the same words>` |
| `/profile <developer\|architect\|qa\|reviewer> <task>` | Ejecuta una tarea en un perfil (`/profile-dev`, `-architect`, `-qa`, `-reviewer` son atajos); el reviewer aquí no es aprobación del gate |
| `/rules [exclude <name> \| include <name> \| add <subject> \| replace <rule> \| lessons]` | Muestra y cambia las reglas, skills y agentes que carga una sesión (abajo, "Cambiar el propio workspace") |
| `/pilot [assisted\|auto\|manual]` | Muestra o cambia el modo: quién ejecuta las pruebas manuales, y si Claude explica el flujo en cuadros (abajo, "Pruebas que una persona haría a mano") |
| `/local-env [folder]` | Crea o completa un `.env` rellenado sin mostrar valores (`custom/env/<name>.env` para `docker/`, `docker/sonar/` y una herramienta) |
| `/run-tools [--down [tool...]]` | Inicia las herramientas locales que marques (abajo, "Herramientas locales"); `--down` detiene |
| `/my-docker [--down [stack...]]` | Inicia los contenedores generales de `custom/my-dockers/` que marques (abajo, "Contenedores generales"); `--down` detiene |
| `/normalize-projects [<project>... \| --from <url \| folder>]` | Lista el estado de los proyectos, o trae uno o varios al workspace o los pone al día (abajo, "Proyectos") |
| `/import-workspace <folder>` | Trae el trabajo de un workspace anterior, sin perder nada y sin mostrar secretos: repositorios copiados enteros, sus worktrees y clones de trabajo, carpetas sin repositorio propio, trabajo pendiente y backlog (abajo, "Cambiar el propio workspace") |
| `/question [text]` | Hace las preguntas del texto, o de la última respuesta de Claude, cada una en el modelo de su tipo y en tu idioma; toda pregunta de Claude pasa por él |
| `/bug-report <what happened> \| --gather <since> [<until>]` | Escribe un informe de un problema en `custom/bug-reports/`: tu texto con la hora, la sesión, la operación en curso, la versión exacta, los últimos errores del registro de ejecución (y del registro de uso cuando está activado) y el sistema operativo, sin secretos, listo para enviar al producto; `--gather` junta los informes de un período en un documento ordenado por severidad, listo para convertirse en un plan. Con el registro de uso activado o no |

El comando del área de trabajo: `bash scripts/aiwp-cmds.sh --help` (`open`, `start`, `run`, `status`, `push`, `leave`, `record`, `close`, `merged`, `step`, `index`, `up`, `down`, `deploy`, `rollback`, `gate`, `promote`, `prove`, `bugfix`, `apply`, `developer`, `qa`, `checkpoint`, `bring`, `bring-branch`, entre otros).

Los comandos propios de Claude Code que más ayudan aquí:

| Comando | Para |
| --- | --- |
| `/rewind` (o Esc dos veces) | deshacer ediciones de archivos y devolver la conversación a un punto anterior |
| `/clear` | empezar otro pedido con un contexto limpio |
| `/effort`, `/model` | cambiar el effort y el modelo |
| `/usage` | ver el costo y el uso de la sesión |

## Revisión

- Una ronda por gate, entre las dos fases, por el subagente `reviewer`: contexto limpio, solo lectura. Hacia `developer` ve solo la diferencia que entra; un `/bugfix --merge` ve todos los repositorios del fix juntos contra su destino, antes de cualquier push, y su bajada no tiene ninguna; `/promote main` ve todo desde la última etiqueta final, ampliado a llamadores, dependientes y docs. `/promote qa` revisa solo la integración, sobre la candidata publicada: cada cambio se revisó en su `/merge`, así que juzga si funcionan juntos.
- Un `reviewer` por merge, effort `medium` hacia `developer` y para la integración de `/promote qa`, `high` para `/promote main` y `/bugfix --merge` (uno para todos los repositorios de un fix); un rango demasiado grande para un contexto se divide en partes, en paralelo. El brief lleva lo que autorizaste, y eso nunca es un hallazgo.
- Tres preguntas: lo pedido frente a lo hecho (cada regla y criterio, probado o no), lo que fue más allá del pedido (una consecuencia o sin explicar), y lo que existía y se perdió (un comportamiento, una prueba o una protección eliminada o debilitada sin pedido). Informa solo defectos.
- Un **BLOCKER** es solo una regla innegociable, un defecto de corrección, un cambio fuera del alcance del pedido, un riesgo que un error alcanza o una prueba que el pedido exige ahora; se corrige en el clon, y el gate se ejecuta de nuevo. Un **WARNING** es solo lo que la sesión no puede resolver, una regla innegociable o un pedido que rompe un flujo: nunca devuelve la rama; `/merge` lo muestra en su panel de avisos, con su caso, y decides (`fix`, `request` o `accept`) antes de que el merge continúe. Un defecto pequeño dentro del alcance es un **FIX**, aplicado por la sesión y nombrado en el resumen; nada más se informa.
- Si Claude no está de acuerdo con un hallazgo, trae ambas posturas y tú decides.

## Pruebas que una persona haría a mano

Cada sesión empieza con el valor por defecto de tu workspace y cambia con `/pilot`. El inicio de la sesión dice qué modo está vigente.

| Modo | Quién prueba | Cuadros | Dura |
| --- | --- | --- | --- |
| `assisted` | Claude, como en `auto` | sí | el predeterminado de un workspace nuevo, hasta que elijas `auto` |
| `auto` | Claude, incluidos los checks visuales, con el navegador que tenga la sesión | no | tu predeterminado una vez que lo eliges |
| `manual` | tú: Claude da una lista numerada con lo que cambió, dónde verlo, los pasos y qué informar, y espera | no | solo esta sesión: para una prueba que necesita tu ojo, un login real o un dispositivo físico |

En todo modo, las pruebas unitarias, la cobertura, el lint y el escaneo de secretos son de Claude.

El predeterminado se guarda en `.claude/pilot-mode`, solo en tu workspace: la capa custom se comparte con tu equipo, y un compañero nuevo empieza en `assisted` elijas lo que elijas. Un workspace actualizado desde una versión sin este modo, que ya tiene un proyecto o un registro de prompts, empieza en `auto`. Con `/pilot` desactivado en `custom/rules-config.json`, toda sesión está en `auto`.

### Los cuadros de `assisted`

En los momentos en que un recién llegado suele equivocarse en el flujo, Claude se detiene antes de actuar con una elección que muestra un cuadro junto a sus opciones, y espera:

```text
╭─ ASSISTED · Branches · Push to main ─────────────
│ What:  a push straight to main
│ Why:   main moves only by /promote main and /bugfix main
│ How:   work in a clone, /merge, then /promote qa and /promote main
╰─ /pilot auto turns these boxes off ──────────────
```

- **Continue**: el trabajo sigue como pediste. Las reglas siguen valiendo: el push de arriba se rechaza igualmente.
- **Don't show this again**: el trabajo sigue, y los cuadros de ese tipo paran hasta que termine la sesión. Una sesión nueva los muestra otra vez, hasta `/pilot auto`.
- **La forma mejor**, cuando la hay (aquí "Do it in a clone"): Claude lo hace así.

Los momentos: la primera respuesta de una sesión; una tarea nueva en una sesión que ya cerró una (limpia el contexto y empieza desde el pedido); un commit, push o merge en `developer`, `qa`, `main` o `master`; un cambio directo en `projects/`; un pedido grande o vago escrito en el prompt (primero `/new-request`); un cambio en el núcleo de solo lectura (mejor tu propia regla en `custom/my-rules/`); un secreto o un `.env` en la conversación; un rechazo de un hook o del gate (en palabras sencillas, con la forma permitida); y el panel de cierre (lo que viene después). Los cuadros solo explican: nunca cambian lo permitido o rechazado, y un subagente nunca muestra uno.

## Proyectos

- Cada proyecto es un repositorio git independiente en `projects/`, nunca parte del núcleo. La lista está en `custom/projects.md`.
- **Crear:** pídelo ("crea el proyecto X en projects/client-y"). Claude usa `scripts/init-repo.sh`. La carpeta de un proyecto nuevo es tu decisión; si no la dices, Claude pregunta.
- **Ramas, el git flow `developer` → `qa` → `main`:** el checkout en `projects/` se queda en `developer`; el trabajo ocurre en un clon bajo `.work/clones/`, en una rama cuyo tipo da su base y su único destino (`python3 -I scripts/git-flow.py table`), y vuelve por el gate. `qa` se mueve solo con `/promote qa` (una candidata `vX.Y.Z-rc.N`) y con un fix de `qa`; `main` solo con `/promote main` (la `vX.Y.Z` final de la candidata que homologaste, por fast-forward) y con un fix de `main` (un patch); un fix se abre con `/bugfix qa|main` y se publica con `/bugfix --merge`. Un fix es el siguiente patch de la versión publicada en su rama (`v1.4.6` → `v1.4.7`; en `qa`, `v1.4.2-rc.4` → `v1.4.3-rc.1`). Baja por la cadena, `main` → `qa` → `developer`, un paso cada vez por el gate, sin revisión; una rama inferior cambia de número solo cuando tiene la versión que tomó el fix, y `developer` recibe una etiqueta de bajada `down/<tag>` por fix, nunca una versión. Tres bloqueos sostienen el flow: la base de la rama (una rama se abre solo desde la base que da su tipo), el bloqueo de merge (una rama trae solo sus propios commits) y el bloqueo de las ramas protegidas (ninguna sesión mueve `developer`, `qa`, `main` ni una etiqueta fuera de los scripts del flow). El flow termina con la etiqueta y no hace deploy de nada: un deploy desde ella se hace cuando lo pides (`rules/git.md`, "Publications and deploys"). Terraform aplica solo desde `main`, con `aiwp-cmds.sh apply`, a tu pedido y con el plan confirmado.
- **Adoptar el flow:** `/normalize-projects` crea `qa` en el remoto de cada repositorio (`migrations/0.2.0.md`): sobre el código publicado en QA cuando lo encuentra solo leyendo (una etiqueta candidata, una etiqueta de entorno, una rama de release), si no sobre la punta de `main`, después de que confirmes; `main` nunca se mueve. Un fix en `main` que nunca volvió a `developer` queda registrado para tu `/bugfix --merge <work>`.
- **Docker local:** `aiwp-cmds.sh up <work>/<clone>` publica la copia de una tarea en su propio grupo `agent_` y nunca sobre el stack final; `aiwp-cmds.sh up <repo>` se rechaza. El stack final cambia solo por orden tuya, con `/docker-deploy` (`aiwp-cmds.sh deploy`), que primero etiqueta las imágenes que reemplaza; `aiwp-cmds.sh rollback <repo>` vuelve a ellas. Una copia no tiene etiqueta de rollback: ejecuta `up` de nuevo.
- **Proyectos del workspace:** la primera línea del `README.md` de cada proyecto (y del de cada carpeta de POC) es un marcador con la versión del workspace con la que se normalizó por última vez: `<!-- AI-WORKSPACE-PROJECT 0.1.0 -->`. `bash scripts/aiwp-project-state.sh` muestra el estado de cada uno. Cuando un mensaje nombra un proyecto sin el marcador, o uno al que una versión más nueva del workspace le pide algo (`migrations/`), Claude lo dice y pregunta si ejecutar `/normalize-projects <project>`. Decir que no nunca bloquea el pedido; el aviso vuelve la próxima vez que nombres el proyecto. `aiwp-cmds.sh open` y el gate muestran el mismo aviso.
- **Traer un proyecto existente:** `/normalize-projects --from <url | folder>` lo clona en `projects/` (desde una carpeta, sus ramas locales vienen y `origin` apunta a su remoto real; los cambios sin commit allí se listan, ya que un clon no los lleva). Un proyecto clonado a mano o una POC movida a `custom/pocs/` se normaliza igual: `/normalize-projects <project>`.
- **Cómo va una normalización:** primero, cuatro analistas leen un clon nuevo y Claude escribe un plan en `custom/migrations/`, una línea por hallazgo: lo que va a tu capa custom (conocimiento de empresa y de entorno), lo que se queda en el proyecto como documentación, lo que cambia en él (marcador, "How to test", `.env` ignorado, archivos de instrucciones de otras herramientas eliminados) y las lagunas y alertas de seguridad que solo informa. Apruebas, editas o quitas cada línea y eliges el idioma de la documentación. Luego, tras confirmar cada push: `developer` en el remoto, las etiquetas de checkpoint `ai-workspace-migration/<date>/developer` y `.../main` en las cabezas antiguas, `qa` creada en el remoto donde está el código publicado en QA, si no en `main` (la adopción del git flow, `migrations/0.2.0.md`), una rama `feat/ai-workspace-migration` con el plan en commits y la documentación completa, una prueba de la rama contigo, y `/merge` a `developer`. `main` nunca se mueve: producción es tu `/promote qa`, luego `/promote main`. Un proyecto ya en `0.1.0` solo recibe `qa` y el marcador nuevo, sin análisis. Nunca reescribe código, escribe pruebas ni corrige un hueco de seguridad: las lagunas van a `AI-WORKSPACE-MIGRATION.md` en la raíz del proyecto, y las alertas de seguridad (archivo, línea y tipo, nunca el valor) se te muestran al final. Una POC recibe el mismo análisis y aprobación, con sus cambios hechos en un clon del repositorio de las POCs y llevados con `/merge`. Varios proyectos a la vez (`/normalize-projects acme-back acme-front`, o una carpeta que agrupa varios repositorios): cada uno en su propio trabajo y subagente, como mucho 3 a la vez, el resto en cola; aún respondes cada aprobación de cada proyecto, reunidas en rondas, cada una con una respuesta con un bloque por proyecto (los planes y el idioma, luego la base, las etiquetas y `qa`, luego la prueba); un proyecto que rechazas no cambia nada y los demás siguen. Termina con un `/merge` que lleva cada normalización de la sesión.
- **POC o herramienta local:** una POC es una carpeta de `custom/pocs/`, un repositorio con todas las POCs, y se trabaja en un clon de ese repositorio (`open <type>/<slug> custom/pocs`); `bash scripts/init-repo.sh --type poc` crea el repositorio con la primera POC y añade cada una posterior mediante un clon de trabajo y `/merge`. El gate ejecuta la prueba de cada POC que toca el trabajo, el comando bajo "How to test" de su README. Como el propio `custom/` y tus herramientas de `custom/tools/` (un repositorio del mismo modo), sigue el git flow sin `qa` una vez que tiene `developer`: una rama de trabajo, `/merge` a `developer`, y `/promote main <target>` (`custom`, `custom/pocs`, `custom/tools`; una POC o herramienta nombra su tipo) directo a `main`, sin candidata: `custom/` con una etiqueta final, un repositorio de tipo publicando cada POC o herramienta cambiada desde su última etiqueta, cada una con su propia versión y su etiqueta `<item>/vX.Y.Z`, el plan listando las que quedan fuera; sus pedidos pasan de `dev` a `main` con ella, y un pedido que además cambia un proyecto sigue las promociones del proyecto. Una herramienta que vive en `tools/`, parte del núcleo, cambia solo con el producto. Ambas solo necesitan compilar, pasar el escaneo de secretos y tener un README.
- **Puertos:** POCs y stacks de `docker/` desde 20000 en adelante; herramientas y proyectos en su puerto convencional.
- **Idioma:** se recomienda código en inglés en tus proyectos, no es obligatorio (`rules/rules.md` "Language").
- **Infraestructura:** no la dimensionas. Sin un número tuyo, empieza en el tamaño más pequeño que ejecuta la entrega (plan de consumo, un nodo, una región) y lista para crecer: los límites son variables de Terraform, y los docs del proyecto dicen qué señal indica que es hora de escalar y cuánto cuesta el siguiente paso. Si tienes un requisito real (un volumen, un plazo, un tope de presupuesto), dilo en el pedido y se convierte en un requisito. Antes de crear un recurso que se factura, Claude da la estimación mensual.
- **Ideas:** una idea aún no lista es un pedido en `custom/requests/to-do/` con `ready` falso en el índice, en el tamaño de ajuste de `templates/request.md` (What, Where, Done when, Effort).

## Docker y la red de la máquina

Docker crea una red para cada proyecto compose y toma sus direcciones de sus address pools. Sus pools por defecto incluyen `192.168.0.0/16`, el rango de las redes domésticas, y Docker comprueba una colisión solo cuando crea una red. Cuando la máquina después se une a una red que usa el mismo rango (un portátil que cambia de Wi-Fi), una red de Docker que ya ocupa esa dirección, la del router por ejemplo, se queda con el tráfico destinado a ella: la máquina pierde la red, y el servicio de IA con ella. El workspace se protege de eso en cuatro lugares:

- **Instalación:** el instalador instala Docker (puede seguir sin él) y fija sus address pools en un rango fuera de los habituales de casa y oficina: `10.213.0.0/16` o el siguiente `10.x` libre, y `192.168.255.0/24`, un rango que los routers domésticos rara vez usan, solo cuando una VPN toma todo `10.x` (`docker/README.md`). Un pool en `192.168.0.0/16` cuenta como conflicto, salvo uno dentro de `192.168.255.0/24`; cualquier pool que se solape con una red de la máquina también.
- **Inicio de la sesión:** un hook comprueba los pools y redes de Docker contra las redes de la máquina (sus interfaces, su router, sus servidores DNS). Ante un conflicto, antes de cualquier respuesta, un cuadro muestra qué colisiona, el riesgo y lo que hace la corrección, y pregunta `1. Fix` o `2. Go on without fixing`. Ningún Docker engine respondiendo, o ningún conflicto: no se muestra nada.
- **Corrección:** `aiwp network` muestra el mismo check en una terminal (exit 1 ante un conflicto); `aiwp network --fix` elimina las redes en conflicto de la copia de una tarea (contenedores y redes; volúmenes e imágenes se quedan), nombra la de otro proyecto con el comando para eliminarla y mueve los pools a un rango seguro, preguntando antes de reiniciar Docker, ya que los contenedores en ejecución se detienen (`aiwp network --fix --yes` salta esa pregunta, para cuando ya aceptaste o no hay terminal donde preguntar). Una corrección que necesita la contraseña de administrador no se ejecuta dentro de Claude Code: imprime el comando (mensaje D) para ejecutarlo en una terminal fuera de él, y luego ejecutas `aiwp network` de nuevo.
- **Publicación:** `up`, `deploy`, `rollback`, `/run-tools`, `/my-docker` y el `up` de Sonar ejecutan primero el check. Mientras falla, no se publica nada y un cuadro (C) ofrece `1. Fix` o `2.`: para `up` y `deploy`, ejecutar el proyecto sin Docker en un playground (`aiwp-cmds.sh playground <work>/<clone>`, la app directamente en esta máquina, en un puerto libre de `127.0.0.1`, en `.work/playgrounds/`, con runtimes comprobados contra sus checksums y firmas, lo que necesita `gpg`; pierde el aislamiento de Docker, y `close` lo borra); para los demás, no publicar ahora. Una publicación que deja una red en colisión se derriba de inmediato.

Dos reglas innegociables protegen la máquina: Claude no publica nada en Docker ni crea ninguna red de Docker mientras el check informa un conflicto, y nunca cambia la red de la máquina (interfaces, rutas, firewall, DNS, el servicio de red, los archivos de configuración de red de Docker fuera de la corrección). Arrancar, detener o reiniciar el propio Docker (su servicio, Colima, `dockerd`) no es un cambio de ese tipo, y `docker rm` conserva sus propias reglas. Cualquier otro cambio de esa clase es tuyo, en una terminal.

## Herramientas locales

`/run-tools` muestra casillas con las herramientas de esta máquina, agrupadas en dos preguntas (observabilidad y consolas; simuladores), cada una con su URL y estado, e inicia las que marques. Desmarcar una herramienta que está levantada no detiene nada; `/run-tools --down` detiene.

- Las herramientas en contenedor (observabilidad, los simuladores de login y Safe Browsing, la consola de Azurite) corren en un solo proyecto compose, `claude-cli-agents-tools`: la consola de contenedores las muestra como un grupo (`tools/compose.yaml`).
- Solo aparece la consola de contenedores de esta máquina: docker-ce en Linux y WSL con Docker Engine, Colima en macOS. Es un servicio de la máquina: `/run-tools` la instala (`make install`) o la inicia.
- La configuración de una herramienta vive en `custom/`: `custom/env/<tool>.env` (`/local-env tools/<tool>`) y `custom/config/<tool>/`. Sin ella la herramienta aparece como "configuration missing" y no arranca; un puerto ocupado se muestra igual.
- Cada arranque etiqueta las imágenes que reemplaza como `<name>:rollback-latest`.
- Una herramienta instalada antes del grupo, que aún corre en su propio proyecto compose, pasa al grupo en su primer arranque. Un volumen con nombre (el de Azurite) se copia primero al nombre del grupo; el antiguo se queda hasta que confirmes su borrado. Cuando el stack de un proyecto aún usa una de las redes de la herramienta, `/run-tools` dice cuál, no cambia nada, y detienes ese stack primero.

## Contenedores generales

Tus contenedores generales, servicios compartidos por varios proyectos e imágenes de terceros (Postgres, Redis, Kafka...), viven en `custom/my-dockers/<stack>/`, una carpeta por stack, según las reglas de `custom/my-dockers/README.md`. `/my-docker` muestra casillas con los stacks, cada uno con su URL y estado, e inicia los que marques; `/my-docker --down` los detiene.

- Cada stack es su propio proyecto compose, `my-dockers-<stack>`, así que arranca y se detiene por su cuenta y la consola de contenedores muestra un grupo por stack. Su `.env` rellenado vive en la carpeta del stack (`/local-env custom/my-dockers/<stack>`).
- Un stack arranca desde la copia de solo lectura de `main` de `custom/` (`.work/custom-main/my-dockers/<stack>/`), con el `.env` y la carpeta `data/` de `custom/my-dockers/<stack>/`: un stack nuevo o cambiado corre solo después de que lo commitees en `custom/` y lo promuevas (`/promote main custom`); hasta entonces `/my-docker` lo lista como aún no en main.
- Un stack cuyo bind mount, volumen con nombre ligado a una ruta del host (`device:`), o `file:` de secret o config esté escrito como ruta absoluta, o resuelva fuera de su carpeta, se rechaza con el motivo; también uno con un puerto ocupado o un archivo o variable faltante. Los otros stacks marcados arrancan igualmente.
- Cada arranque etiqueta las imágenes que reemplaza como `<name>:rollback-latest`; `--down` solo detiene: contenedores, volúmenes e imágenes se quedan.
- Aún sin stacks: pide a Claude que escriba uno según las reglas del README de la carpeta; no hay comando que lo genere.
- Un workspace anterior al plural conserva sus stacks en `custom/my-docker/`: nunca se lee, `aiwp update` no escribe nada de `custom/my-dockers/` a su lado y nombra `aiwp docker-fix`, y `/my-docker` rechaza un stack cuyos datos siguen bajo el nombre antiguo (un volumen `my-docker-<stack>_<volume>`, o su `.env` o `data/` en la carpeta antigua) hasta que se mueva. Mientras `main` de `custom/` no tenga `my-dockers/`, sus stacks corren desde la carpeta antigua de la copia, como `my-dockers-<stack>`.
- Para moverlos, ejecuta `aiwp docker-fix` (después de `aiwp update`, en una terminal o una sesión): no ejecuta ningún comando Docker ni toca ningún stack; registra el pedido `docker-fix-my-dockers` en `custom/requests/to-do/`, con los stacks de la carpeta antigua, lo commitea solo en `developer` de `custom/` y hace push. Luego `/request docker-fix-my-dockers` mueve cada stack: la carpeta renombrada en un commit de fix para tu `/merge`, cada volumen con nombre del proyecto antiguo copiado al del nuevo y comprobado como igual, el `.env` y `data/` movidos, y los stacks que estaban corriendo bajados e iniciados de nuevo. No se borra ni se sobrescribe nada: los volúmenes, contenedores e imágenes antiguos se quedan para que los limpies, un stack que no puede trasladarse se queda como estaba con el motivo, y `/promote main custom` sigue siendo tuyo. Ejecutado de nuevo, dice que el pedido ya está registrado; una vez hecho el merge del fix con la carpeta antigua aún ahí, nombra lo que esa carpeta contiene.

## Varias sesiones a la vez

- **Un clon por trabajo.** Cada sesión trabaja en su propio clon bajo `.work/clones/`; dos sesiones no comparten nada salvo el remoto. Dos no pueden abrir la misma rama.
- **El gate por fast-forward.** Si otra sesión hizo el merge primero, la fase 2 se niega y el gate empieza de nuevo con la nueva base.
- **`scripts/heavy-run.sh`.** Antes de una tarea pesada de CPU o GPU (gráficos, renderizado 3D), lee la temperatura: a 88 °C o más, espera a 85 °C. Las pruebas, los builds y los contenedores corren directamente, sin cola.
- **Un recurso compartido** (un puerto, un proyecto Compose en uso): dos clones del mismo proyecto compiten por los mismos puertos. Levanta el stack de uno cada vez, y dile a la sesión qué ya está corriendo.

## El registro de uso

Un registro detallado de lo que hacen las sesiones, desactivado por defecto, para ver dónde gasta el tiempo una operación y para informar de un
problema. `python3 -I -B scripts/usage-log.py on` lo activa, `off` lo desactiva, `status` muestra el estado, la carpeta
y los días guardados. Activado, los hooks escriben, sin ningún modelo involucrado, una línea JSON por evento en
`logs/usage/<yyyy-mm-dd>.jsonl`, legible solo por ti y guardada 30 días: el inicio y el fin de cada sesión con la
versión de la instalación, cada skill o comando llamado, cada llamada de herramienta con su duración, los hooks con la suya,
cada rechazo o pregunta de un guard, cada pregunta de permiso, cada subagente con su modelo, effort y tokens, y
cada uno de tus mensajes con si recibió respuesta, incluido uno enviado mientras la sesión trabaja. Solo metadatos:
nunca el texto de un prompt, un comando, la entrada o salida de una herramienta, ni un archivo. Desactivado, no se escribe nada y nada
corre por él. Nunca sale de la máquina. Activado, la sonda de flow de las skills también escribe allí una línea por ejecución: la
operación, el ítem y el resultado de cada check; cada skill que cambia estado marca allí sus fases, y su entrada de
operación (los números de la operación y una línea de diagnóstico) va a `logs/usage/operations.jsonl`
(`scripts/operation-report.py --help`).

Opcionalmente, el OpenTelemetry propio de Claude Code puede ir a un receptor que corre en esta máquina (el receptor
local de los mantenedores): `python3 -I -B scripts/usage-log.py on --otel [<endpoint>]` (por defecto `http://127.0.0.1:14318`; solo
se acepta `http://127.0.0.1:<port>` o `http://localhost:<port>`, lo demás se rechaza) añade al `env` de tu
`.claude/settings.local.json` las variables que activan la telemetría, la envían a ese endpoint y mantienen los prompts y
el contenido de las llamadas de herramientas desactivados (`OTEL_LOG_USER_PROMPTS=0`, `OTEL_LOG_TOOL_DETAILS=0`). Tus otros ajustes y claves
de `env` se quedan como están; `off`, u `on` sin `--otel`, retira exactamente lo que añadió, y `status` muestra el
endpoint o `telemetry: off`. Una sesión ya en ejecución conserva su entorno: el cambio aplica a la siguiente sesión.
El propio registro de uso no necesita ningún servicio: los hooks y las transcripciones siguen siendo sus fuentes.

## El pie, el informe de operación y los informes de bug

Todo comando que una sesión ejecuta para un trabajo pasa por el registro de ejecución de la rama de trabajo
(`bash scripts/aiwp-cmds.sh run <work>/<clone> [--level 1|2|3|4|production] [--class <class>] -- <command>`): el
comando, su nivel de prueba, su inicio, su duración, su resultado y el commit sobre el que corrió, y para una falla su
firma (la prueba y su primera línea de error, la misma para la misma falla) y su clase (código, entorno,
infraestructura, prueba inestable).
Toda skill que cambia estado (`/request` en cada paso, `/merge`, `/promote`, `/bugfix`, `/new-request`,
`/draft-prompt`, `/import-workspace`, `/normalize-projects`, `/archive`, `/changelog-update`, `/commit`, `/push`,
`/docker-deploy`, `/local-env`, `/rules`, `/run-tools`) termina con un pie construido a partir de ese registro por
`python3 -I -B scripts/run-record.py footer`, con el registro de uso activado o no, mostrado justo debajo del panel de cierre: cada prueba
en palabras con su resultado, intentos y tiempo; cada subagente con su modelo, effort, tarea, tiempo, rondas y el tiempo dedicado
a corregir; cada script con cuántas veces corrió y su tiempo; y el tiempo del trabajo, en pruebas, en subagentes y en
corrección.

Con el registro de uso activado, las mismas skills también escriben una entrada de operación en `logs/usage/operations.jsonl`
(`python3 -I -B scripts/operation-report.py --help`): el tiempo total, el tiempo por fase, el tiempo esperándote,
las herramientas más lentas, las llamadas repetidas, los rechazos, los tokens por subagente y cada mensaje tuyo que quedó sin
respuesta (su hora y longitud, nunca su texto), calculados por el script a partir del log y
las transcripciones, los mismos números cada vez que corre sobre los mismos eventos; un subagente en segundo plano (`claude-sonnet-5-5`,
effort `medium`) solo añade una línea de diagnóstico.

`/bug-report <what happened>` escribe un informe en `custom/bug-reports/`, tuyo hasta que lo borres, con el registro de uso activado
o no: tu texto, la hora, la sesión, la operación en curso, la versión exacta, los últimos errores del registro de
ejecución (y del registro de uso cuando está activado), el sistema operativo y unas líneas de contexto. Los secretos se eliminan antes
de escribirlo. Tú lo envías al producto;
`/bug-report --gather <since> [<until>]` junta los informes de un período en un documento ordenado por severidad, listo para
convertirse en un plan.

## Validar

| Qué | Comando |
| --- | --- |
| Un clon o una carpeta | `/validate .work/clones/<work>/<clone>`, o `bash scripts/validate.sh --path <folder>` |
| Solo algunos checks | `bash scripts/validate.sh --path <dir> --only secrets,markdown` |
| SonarQube, cuando lo quieras | `/validate <dir> --sonar` |

Los checks viven en `docker/compose.yaml`, con versión y digest fijos. Un check que ya pasó para el mismo contenido aparece como `CACHED` y no se ejecuta otra vez; `--no-cache` lo fuerza.

## Cambiar el propio workspace

- **Una sesión nunca cambia el núcleo.** `AGENTS.md`, `rules/`, `scripts/`, `docker/`, `docs/` y `tools/` son de solo lectura: en un workspace instalado sus archivos son de solo lectura en disco, Claude Code rechaza la edición y el hook rechaza la escritura, un `chmod`, un `chown` y un `git init` allí. La raíz del workspace no es un repositorio git: `custom/` y cada proyecto lo son. Tus propias herramientas van a `custom/tools/` (`bash scripts/init-repo.sh --type tool`). Cuando una regla estorba, Claude escribe la propuesta en `custom/docs/lessons.md` y te avisa.
- **Actualizaciones:** una release nueva llega al workspace solo por `aiwp update`, en una terminal sin ninguna sesión abierta, que reemplaza solo los archivos del núcleo que cambiaron ([El registro y la actualización](#el-registro-y-la-actualización)). Abrir con `aiwp` solo dice que existe una.
- **Quién cambia el producto:** un pull request al repositorio del producto, mantenido desde su raíz.
- **Tus propias reglas:** `/rules` muestra las reglas que carga una sesión, con de dónde viene cada una, y desactiva reglas, skills y agentes del núcleo, reemplaza una regla del núcleo o añade las tuyas, en `custom/rules-config.json` y `custom/my-rules/`; el núcleo obligatorio siempre se carga. También puedes editar esos archivos a mano. Un cambio llega a las siguientes sesiones, nunca a la abierta. Un workspace que aún tiene `custom/rules/`: renómbralo con `git -C custom mv rules my-rules`.
- **Un workspace anterior:** `/import-workspace <folder>` trae su trabajo, sin cambiarlo nunca: un script lo lee y pregunta a Claude solo lo que necesita criterio (si este repositorio es un proyecto, de qué proyecto, POC o herramienta trata un ítem del backlog), cada pregunta con su evidencia. Sus carpetas sin repositorio propio (código hallado por sus archivos, no solo por un manifest; un proyecto en partes es una carpeta) te llegan en tres rondas de casillas, POCs, luego herramientas, luego proyectos, cada una con su evidencia en una línea (tamaño, tipos de archivo, manifests, cuánto historial de ella tiene el propio repositorio del workspace anterior): lo que toma una ronda sale de las siguientes, y lo que ninguna toma se deja atrás. Un repositorio propio fuera de su carpeta de proyectos también llega a las rondas. Lo que tomas es el proyecto: se copia entero, tal como está, con cada repositorio y worktree dentro (ninguno preguntado ni copiado por separado), y se trae: un proyecto como un repositorio local nuevo en `projects/` sin remoto (añade uno antes de normalizarlo), con el historial que el propio repositorio del workspace anterior tiene de esa carpeta cuando sus objetos están completos; una POC o una herramienta al repositorio de su tipo, `custom/pocs/` o `custom/tools/`, con su fila en su índice y el historial de su propio repositorio cuando lo tiene: un tipo sin repositorio aún recibe uno, con los ítems en su `developer`; un tipo cuyo repositorio existe los recibe en un clon de trabajo, en un commit en `feat/import-<slug>`, con la rama enviada por los hooks del clon como cualquier trabajo, y entran con tu `/merge` de ese trabajo. Solo se commitea lo que puede: sus archivos `.env`, claves, archivos ignorados, carpetas de build y archivos que marca gitleaks se quedan en la copia, sin commit, listados por ruta en su `.git/info/exclude` (desde un clon de trabajo, también copiados a `custom/<type>/<name>/` y listados allí) y nombrados en el plan, sin mostrar nunca sus valores; un historial viene entero, con lo que gitleaks encuentra en él nombrado en el pedido de trabajo pendiente del proyecto (en `custom/`, un historial con un hallazgo se queda en un ref local que ningún push lleva; todo otro ref del repositorio de una POC o herramienta, sus ramas, etiquetas y entradas de stash, va a refs locales de `custom/` que ningún push lleva, con su carpeta git, worktrees y clones de trabajo copiados enteros bajo `projects/.imported/.custom/`, y las ramas de sus clones de trabajo que no están en él en refs locales de `custom/` también). Un destino puede renombrarse (`answer <C-n> <kind> --name <name>`). Una carpeta solo de documentos se juzga por su lista de archivos, sin abrir ninguno. Recibes un plan: cada proyecto con dónde va, su tamaño e `import` o `skip` (deja fuera los pesados que no necesitas), las ramas de sus worktrees y clones de trabajo que vienen, el trabajo pendiente (cada repositorio se copia entero, con sus archivos sin commit, stashes y todas las ramas; sus worktrees y clones de trabajo se copian bajo `projects/.imported/`; los hooks y ajustes que ejecutarían un comando se desactivan en las copias, también los de un submódulo, de un repositorio bare o anidado, así que nada en una copia se ejecuta; un pedido por proyecto lista lo que vino para revisar), los links (todo link sigue siendo un link: uno que nombra un lugar que la importación copia se apunta a su copia; uno que nombra cualquier otro lugar, en el workspace anterior o fuera de él, es una pregunta para ti, una por lugar, recomendando traerlo al workspace, o mantener el link como está, o quitarlo; un link de una carpeta git nunca se mantiene apuntando fuera; el plan puede escribirse con uno abierto, y el apply espera tu respuesta; el plan lista cada link con su destino antes y después, el pedido de trabajo pendiente cada uno con el que recibió, y ninguna escritura de la importación sigue jamás un link fuera del workspace), los ítems del backlog que se vuelven pedidos (preguntados después de las rondas, para que un ítem sobre una carpeta que tomaste, POC, herramienta o proyecto, la conserve como su proyecto), lo que no se importa, y cada carpeta del workspace anterior en un grupo (traída, propia, borrador, dejada atrás con el motivo). Termina invitando a ajustes en tus palabras ("X is a tool", "leave Y"): el plan se escribe de nuevo, y nada se aplica hasta que lo confirmes. Un workspace copiado de otra máquina, o un snapshot tomado mientras git escribía, se maneja tal cual: los worktrees cuyos punteros nombran la ruta antigua se cuentan una vez con su rama y se apuntan a la copia, y los refs a un objeto faltante vienen como están, nombrados. Sus reglas solo se listan: se escribieron para otra forma de trabajar y podrían bloquear esta; trae una a mano con `/rules add` si vale la pena. No se escribe nada antes de que confirmes, y `custom/` no se envía; un repositorio cuyo remoto es una ruta local la conserva, y el apply la nombra al final. Luego `/normalize-projects <project>` lleva cada proyecto a los estándares del workspace.
- **Lecciones:** cuando algo sale mal por la forma en que se hizo el trabajo, Claude escribe una línea fechada en `custom/docs/lessons.md`. Ese archivo no se carga en las sesiones. Revísalo de vez en cuando y decide, línea por línea: se vuelve un hook (sin excepción permitida), una frase en una regla, o se va.
- **Antes de añadir una regla, pregunta:** ¿Claude ya lo hace bien sin ella? ¿Puede garantizarlo un hook? Si la respuesta a cualquiera es sí, la regla no entra.

## Cuando algo sale mal

| Síntoma | Qué hacer |
| --- | --- |
| Claude editó lo que no debía | `/rewind`, o Esc dos veces; en un clon, `git restore <file>` como último recurso |
| Un comando, una skill o un subagente no aparece | `bash scripts/setup-claude.sh` y reinicia la sesión |
| El hook pregunta o rechaza donde no debería | escríbelo en `custom/docs/lessons.md`; el conjunto está en `scripts/guard-bash.py` (`bash scripts/guard-bash.sh --help`) |
| "NOT pushed" en el clon | el hook pre-push rechazó (un secreto, un `.env`) o el remoto no respondió: lee la salida, reescribe la rama en el clon si hace falta, y `aiwp-cmds.sh push` |
| "The secret scan did not run" | Docker no respondió: arranca Docker y ejecuta `aiwp-cmds.sh push`; el commit se queda en el clon hasta entonces |
| Cuadro "DOCKER NETWORK CONFLICT" o "DOCKER PUBLISHING BLOCKED", o `aiwp-cmds.sh` sale con 3 | una red o un address pool de Docker colisiona con la red de la máquina: elige `1. Fix` o ejecuta `aiwp network --fix` ("Docker y la red de la máquina") |
| La publicación a Docker salió mal | `bash scripts/aiwp-cmds.sh rollback <repo>` vuelve a la imagen anterior del stack final; la copia de una tarea no tiene rollback: ejecuta `up <work>/<clone>` de nuevo |
| `heavy-run.sh` salió con 75 | nada se ejecutó: la máquina no llegó a 85 °C en 30 minutos. La salida tiene la última lectura; ejecútalo de nuevo más tarde |
| El gate rechazó la fase 2 | la base se movió, o el clon cambió después de la fase 1: el gate se ejecuta de nuevo |
| Una regla bloquea la solución más simple | Claude se detiene y muestra las opciones. Puedes anular cualquier regla |

## Dónde está cada cosa

| Qué | Dónde |
| --- | --- |
| Lo que vale en toda sesión | `AGENTS.md` |
| Reglas por tema | `rules/*.md` |
| Subagentes y comandos | `rules/agents/`, `rules/skills/` |
| Hooks y permisos | `rules/agents/settings.json`, `scripts/guard-bash.sh`, `scripts/guard-subagent-model.sh`, `scripts/aiwp-cmds.sh` (los hooks de los clones y `Stop`) |
| Scripts | `scripts/README.md` |
| Herramientas de validación | `docker/README.md` |
| Decisiones | `docs/decisions/` |
| Lecciones | `custom/docs/lessons.md` |
| Pedidos escritos | `custom/requests/` (en la capa custom) |
| Pedidos (`to-do/`, `doing/`, `dev/`, `qa/`, `main/`), planes, el archivo | `custom/requests/`, `custom/plans/`, `custom/archive/`, consultados mediante `bash scripts/aiwp-cmds.sh index` (`rules/index.md`) |
| Empresa: nube, identidad visual, proyectos y puertos | `custom/` (`custom/README.md`) |
| Clones de trabajo, worktrees y borradores: lo que no existe en ningún otro sitio | `.work/` (fuera de git; los clones en `.work/clones/<work>/`, `aiwp-cmds.sh status`) |
| Archivos temporales, borrables en cualquier momento | `tmp/` |
| El registro de uso, cuando está activado (`scripts/usage-log.py status`) | `logs/usage/` |
