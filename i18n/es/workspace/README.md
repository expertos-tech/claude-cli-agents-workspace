<!-- source: workspace/README.md sha256:e305ff4176910b27e1ec460a871ab87730e6cb8da67ad22737ab1957b634a57a -->

# Claude CLI Agents Workspace

<p align="center"><img src="../../../workspace/assets/logo.png" alt="Claude CLI Agents Workspace" width="320"></p>

Un workspace para desarrollar con la **Claude Code CLI**: tú dices **qué** quieres, y Claude decide **cómo**, trabajando en un clon aislado donde todo está permitido. Las verificaciones pesadas y las preguntas para ti quedan en un solo lugar: el gate que lleva el trabajo a la base del proyecto.

> **Hecho para la CLI.** Los hooks, los permisos, las skills y los nombres de sesión se diseñaron y probaron en Claude Code de terminal (`claude`). La app de Claude (escritorio o web) y las extensiones de IDE probablemente puedan abrir el workspace, pero pueden tratar los hooks, los permisos y los comandos de otra forma; allí, lo que describe este README no está garantizado.

## Participa

Este workspace nació del uso diario: equivocarse, medir y simplificar. Mejora con cada persona que lo usa en un proyecto real.

¿Encontraste una forma mejor de hacer algo? ¿Corregiste un bug? ¿Escribiste un hook que ahorra preguntas, una regla más clara, una herramienta útil? **Compártelo** como pull request al repositorio del producto (su README explica cómo).

- **Bug o idea:** abre un issue con lo que pasó, lo que esperabas y cómo reproducirlo.
- **Lo tuyo se queda contigo:** empresa, proyectos, identidad visual y pedidos viven en tu capa custom (`custom/`), nunca en un pull request.
- **Una regla nueva:** prefiere un hook o un script probado a más texto, y di qué agrega o quita el cambio en cada sesión (un paso, una pregunta, texto cargado).

## Inicio rápido

De cero al primer trabajo con merge, en seis pasos.

**Lo que necesitas:**

- **Linux.** En Windows, solo mediante **WSL2**: instala una distribución Linux (Ubuntu, por ejemplo) y haz todo dentro de ella, con la misma estructura que en Linux. El workspace, los proyectos, Docker y `claude` viven en el sistema de archivos de WSL (`~/...`), nunca en `/mnt/c`. No hay versión nativa para Windows.
- La Claude Code CLI instalada y con sesión iniciada: `claude` abre una sesión.
- `git`, Docker Engine (28 o posterior para la copia Docker de una tarea), `bash` y `python3`. El instalador instala Docker por defecto (Colima con Homebrew en macOS, Docker CE con `get.docker.com` y `sudo` en Linux y WSL) y fija sus address pools; puedes seguir sin él, y lo que necesita Docker lo dice.
- **Opcional, pero muy importante: el stack de observabilidad** (`tools/observability/`, un Grafana local en <http://localhost:3000>). El workspace funciona sin él, pero es lo que muestra cuánto cuesta cada sesión, en tokens, tiempo y modelo, y `scripts/performance/measure.py` solo mide con él levantado. Sin medir, no hay forma de saber si un cambio en las reglas mejoró o empeoró el trabajo. Con tu sesión abierta (paso 4), ejecuta `/run-tools` y marca Observability, luego sigue su README para activar la telemetría de Claude Code.
- **Recomendado: [Claude in Chrome](https://claude.com/chrome)**, la extensión que permite a Claude abrir páginas en tu Chrome, hacer clic, leer la consola y tomar capturas de pantalla. Con ella, Claude revisa layouts y flujos de pantalla por su cuenta, como lo haría una persona a mano (`/pilot auto`). Instala la extensión en Chrome y conéctala a la sesión con `/chrome` ([cómo usarla](https://code.claude.com/docs/en/chrome)). No funciona en WSL: en Windows, esas pruebas quedan contigo (`/pilot manual`).

### 1. Crea tu workspace

El instalador del repositorio del producto (su README) instala el comando `aiwp` y crea tu workspace: pregunta la carpeta, que debe ser nueva o estar vacía (o la recibe como argumento o en `AIWP_WORKSPACE`). Para crear otro:

```bash
aiwp new ~/my-workspace
cd ~/my-workspace
```

El núcleo del workspace es de solo lectura, y la raíz del workspace no es un repositorio git: `custom/` y cada proyecto son los repositorios. Todo workspace está en el registro de la carpeta de datos (`aiwp list`; `aiwp forget <folder>` quita una entrada y nunca toca la carpeta). Las releases nuevas llegan solo por comando: `aiwp update`, en una terminal sin sesión abierta, lista los workspaces registrados y pregunta si actualiza todos, elige cuáles o cancela; reemplaza solo los archivos del núcleo que cambiaron, y tu `custom/`, `projects/`, `.work/` y `tmp/` nunca se tocan, salvo el único traslado del trabajo que una versión anterior guardaba en `tmp/` a `.work/` ([uso](docs/usage.md#el-registro-y-la-actualización)). `aiwp` solo avisa cuando hay una release nueva. Cuando una sesión empieza y hay una release nueva, Claude avisa; cierra la sesión y ejecuta `aiwp update` en una terminal (Claude nunca lo ejecuta: cambia las reglas de la sesión abierta).

Para eliminar un workspace, devuelve antes el permiso de escritura, ya que el núcleo es de solo lectura: `chmod -R u+w <folder> && rm -rf <folder>`. Tu capa custom y tus proyectos se van con él: haz push antes.

### 2. Conecta tu capa custom

La capa custom es un **repositorio privado tuyo** que guarda lo que no pertenece a nadie más: tu empresa, la nube y el tenant, la identidad visual, la lista de tus proyectos, los pedidos (pendientes, en qa, en producción), las lecciones, tus propias POCs (`custom/pocs/`) y herramientas (`custom/tools/`), cada tipo un repositorio que ella ignora, tus contenedores generales (`custom/my-dockers/`) y los archivos `.env` rellenados (`custom/env/`, nunca se commitean). Crea un repositorio vacío en tu servidor git: `aiwp new` te pide su URL (o la recibe con `--custom <url>`) y lo clona en `custom/`; un repositorio vacío recibe un esqueleto y un primer commit.

¿Solo quieres probarlo? Deja la URL vacía: `aiwp new` crea un repositorio local con el esqueleto, y puedes darle un remoto después (`git -C custom remote add origin <url>`). Lo que va en la capa está en `rules/rules.md`, sección "Custom layer".

### 3. Trae un proyecto

Un proyecto que ya existe, en la sesión (paso 4): `/normalize-projects --from <url of your project or its folder> --name my-app`. Clona el proyecto en `projects/my-app` y lo normaliza (cómo funciona: [docs/usage.md](docs/usage.md), "Proyectos"). Un proyecto que clonas a mano, o una POC que mueves a `custom/pocs/`, también sirve: la sesión avisa que aún no es un proyecto del workspace y pide normalizarlo.

`developer` es la base de trabajo; la normalización la crea cuando el remoto no la tiene, después de preguntar. Un proyecto nuevo: `bash scripts/init-repo.sh --type project --name my-app`, ya marcado como proyecto del workspace.

### 4. Abre la sesión en la raíz

```bash
aiwp
```

`aiwp` comprueba si hay una release nueva (nunca actualiza), ejecuta `scripts/setup-claude.sh` e inicia `claude`; los argumentos para `claude` van después de `--`.

`setup-claude.sh` también fija `AIWP_COMPONENTS` para la sesión: la carpeta `scripts/components/`, cuyos programas ejecuta el área de trabajo (`scripts/aiwp-cmds.sh`). Para ejecutar ese script en tu propia terminal, expórtala antes: `export AIWP_COMPONENTS=<workspace>/scripts/components`.

Siempre en la raíz del workspace, incluso para trabajar en un proyecto: ahí es donde valen las reglas y los hooks. Se recomienda el auto mode de Claude Code. El workspace le deja el juicio sobre lo que es destructivo y guarda en los hooks solo lo que nunca debe ocurrir. Claude responde en tu idioma preferido, que se pregunta al crear el workspace (el ajuste `language` de Claude Code), o si no, en el idioma en que escribes.

Un workspace nuevo empieza en el modo `assisted`: en los momentos en que un recién llegado suele equivocarse en el flujo (un push a `main`, un cambio directo en `projects/`, una sesión larga), Claude muestra un cuadro corto que dice qué está a punto de pasar, por qué y la forma del workspace, y luego pregunta: continuar, no mostrar más este tipo en esta sesión, o hacerlo de la mejor forma. Los cuadros nunca cambian lo permitido. `/pilot auto` los apaga definitivamente; `/pilot assisted` los recupera.

### 5. Pide

```text
en my-app, crea un endpoint GET /health que responda 200 con la versión de la aplicación
```

Claude pregunta solo lo que le impide empezar y abre un clon en `.work/clones/<date>-<subject>/my-app/`. Dice la ruta y trabaja solo allí, con pruebas. Cada commit va solo al remoto, después de un escaneo de secretos.

### 6. Llévalo a la base

```text
/merge
```

`/merge` no recibe argumento: lleva todos los clones listos de esta sesión, todos en un solo `/merge`, cada uno a la rama que indica su tipo (`developer` para una rama común). El gate trae la `developer` actualizada, ejecuta la prueba de la diferencia (las pruebas que `scripts/execute-before-commit.sh` nombra con la base) y las validaciones, busca secretos, muestra lo que sale de la base y pide una revisión contra tu pedido. Solo se te pregunta si aparece algo que el pedido no explica. Luego `developer` avanza exactamente al commit que pasó. `/merge` también escribe las entradas del `CHANGELOG.md` del proyecto bajo `Unreleased`, sin versión, antes del gate.

**Después:** para pedidos más grandes, construye el pedido con `/new-request` y ejecútalo con `/request`; la sesión toma el nombre del pedido (`acmep-rq-login-sso`), luego `acmep-rq-done-login-sso` cuando termina y `acmep-rq-closed-login-sso` una vez hecho el merge, así la lista de sesiones muestra dónde está cada pedido; una sesión sin pedido es `ai-acmep-01`, `ai-acmep-02`... Aquí `acmep` es el tag del workspace, que pregunta `aiwp new`; sin tag, los nombres son `rq-login-sso` y `ai-workspace-01`. La guía completa está en [docs/usage.md](docs/usage.md).

## Cómo funciona

1. **Una pregunta o una lectura:** Claude responde; no se abre nada.
2. **Un cambio en un proyecto o una POC:** un clon en `.work/clones/` (`bash scripts/aiwp-cmds.sh open`). Dentro de él Claude trabaja sin preguntar (commit, rebase, reset, la copia Docker de la propia tarea), y la rama siempre está en el remoto: un hook no deja que la respuesta termine con un commit solo en la máquina.
3. **Base:** `/merge`, escrito solo por ti, pasa por el gate, en dos fases (verificación, revisión contra el pedido, merge del commit verificado). Una tarea termina con su copia Docker publicada y un panel de cierre: direcciones, qué probar, y `/merge` o `close --discard`.
4. **Olas:** en un plan por etapas, cada etapa cierra con un commit, un pedido de continuación en `custom/requests/` y un panel de lo hecho y lo pendiente. La siguiente etapa empieza en una sesión nueva.

## Lo que nunca ocurre sin ti

- **`projects/` se queda en `developer` y cambia solo por el gate.** Un hook rechaza cualquier escritura git en `projects/` o en el núcleo fuera de él.
- **Homologación, producción y la nube solo a tu pedido.** Todo proyecto sigue el git flow `developer` → `qa` → `main`: `qa` se mueve solo con `/promote qa` (una candidata `vX.Y.Z-rc.N`) o un fix de `qa`, `main` solo con `/promote main` (la `vX.Y.Z` final de la candidata que homologaste) o un fix de `main` (un patch): `/bugfix qa|main` abre y trabaja el fix, sin publicar nada, y `/bugfix --merge` lo publica, cada uno escrito por ti; bajo tu orden, las ramas, merges, pushes y etiquetas de esa operación se ejecutan sin más preguntas, dentro de los bloqueos del flow. El flow termina con la etiqueta y no hace deploy de nada. Una publicación o un deploy de cualquier tipo (un paquete en un feed, una imagen en un registry, una aplicación en una nube) ocurre cuando lo pides, en un pedido o en un mensaje, desde cualquier rama: cada comando que alcanza otro sistema sigue el modo de permisos de Claude Code, y Claude lo lee de vuelta desde donde fue a parar antes de decir que está hecho. Terraform aplica solo con `bash scripts/aiwp-cmds.sh apply`, desde `main` y con el plan confirmado.
- **Borrar una base de datos pide tu confirmación**: un volumen de Docker, `DROP`, `dropdb` y similares.
- **Docker nunca se queda con tu red:** la sesión comprueba Docker contra la red de la máquina al empezar y ofrece la corrección (`aiwp network --fix`); mientras dure un conflicto no se publica nada en Docker, y Claude nunca cambia la red de la máquina (`docs/usage.md`, "Docker y la red de la máquina").
- **La copia Docker de una tarea es libre:** `bash scripts/aiwp-cmds.sh up <work>/<clone>` la publica en su propio grupo `agent_`, en los puertos 61000-65535, nunca sobre el stack final. El stack final cambia solo con `/docker-deploy`, que etiqueta antes las imágenes reemplazadas; `rollback <repo>` vuelve a ellas.
- **Un secreto no sale de la máquina:** el escaneo corre antes de cada push y otra vez en el gate.
- **La sesión no cambia el workspace:** reglas, scripts, hooks y herramientas son de solo lectura y cambian solo con una release nueva. `guard-bash` rechaza un `chmod`, `chown` o `git init` que alcance el núcleo, y `aiwp update`, `rollback`, `repair`, `forget` y la apertura dentro de una sesión.
- **El resto sigue el modo de permisos de Claude Code.**

Los hooks: `scripts/guard-bash.sh` (git, Terraform, bases de datos, secretos, el núcleo de solo lectura; `--help` lo enumera todo), `scripts/release-notice.sh` (al inicio de una sesión, avisa cuando hay una release nueva), `scripts/guard-subagent-model.sh` (el modelo de cada subagente), el hook `Stop` de `scripts/aiwp-cmds.sh` (commits que no están en el remoto), `scripts/session-title.py` (el nombre de la sesión, al inicio y en cada prompt, y el aviso sobre un proyecto nombrado en el mensaje que no tiene marcador o está desactualizado), `scripts/prompt-log.py` (el registro de prompts; al inicio de una sesión, el resumen del último día) y `scripts/ask-question-format.py` (la comprobación de que cada pregunta que Claude te hace, construida por la skill de preguntas `/question`, está en el modelo de su tipo: una decisión, con el problema, un ejemplo real, las alternativas con su resultado, una recomendación y la decisión; una confirmación; una elección; una selección; una solicitud de información). El diseño: [docs/decisions/0001-base-design.md](../../../workspace/docs/decisions/0001-base-design.md).

## Comandos

| Comando | Hace |
| --- | --- |
| `/merge` | Lleva todo el trabajo listo de los clones de esta sesión, sin parámetros, cada uno a la única rama que indica su tipo (`developer` para una rama común), por el gate, escribiendo las entradas del `CHANGELOG.md` bajo `Unreleased`; nunca promueve ni hace deploy |
| `/promote qa [<project>...]` | Promueve la última versión de `developer` a `qa` en los proyectos que elijas y en aquellos de los que dependen: la versión candidata `vX.Y.Z-rc.N` con su sección del `CHANGELOG.md`, el build, `qa` por fast-forward y la etiqueta, luego la prueba de la diferencia y la revisión de la integración sobre la candidata publicada; devuelve la etiqueta y el commit a desplegar |
| `/promote main [<project>...]` | Promueve la candidata homologada de `qa` a producción: la versión final `vX.Y.Z`, las dependencias hechas finales, las suites completas (solo lo que cambió y lo que afecta, todo consolidado), una revisión final por proyecto, `main` por fast-forward (un pull request cuando `main` está protegida) y la etiqueta, y luego el ciclo cerrado en `qa` y `developer` |
| `/bugfix qa\|main [<description>]`, `/bugfix --merge [<work>]` | Corrige `qa` o producción desde su última versión, en cada repositorio que toca el fix como una unidad: `/bugfix qa\|main` abre y trabaja el fix, sin publicar nada; `/bugfix --merge` lo ejecuta hasta el final sin preguntas: el gate y una revisión de todos sus repositorios antes de cualquier push, una nueva candidata `rc.N` o un patch `vX.Y.(Z+1)` con su etiqueta en todos los repositorios o en ninguno, el fix bajado `main` → `qa` → `developer` sin revisión en el camino, y sus trabajos cerrados |
| `/changelog-update [<project>... \| custom]` | Numera los grupos en espera del `Unreleased` de un changelog en versiones fechadas en el flujo normal, sin promoción ni etiqueta: un clon de trabajo, un pedido en `doing` que lista las versiones, el archivo revisado, y luego `/merge`; solo cuando lo pides |
| `/docker-deploy [developer\|main] [<repo>]` | Actualiza el stack Docker local final desde `developer` o `main`, con etiquetas de rollback y sin borrar ningún volumen; solo a tu pedido |
| `/commit [--all] [--repo <dir>]` | Un commit por cambio lógico, en un clon o en `custom/` |
| `/push [--repo custom \| <work>/<clone>]` | Hace push de `custom/`, o repite el push de un clon cuyo push automático falló |
| `/validate [folder] [--only <checks>] [--sonar]` | Ejecuta las validaciones en Docker y, opcionalmente, SonarQube |
| `/draft-prompt [screen] [text \| file]` | Organiza un texto suelto (dictado, transcrito, escrito con prisa) en un plan en tu idioma, con las lagunas como preguntas; lo guarda en `custom/plans/planning/` con su criticidad y prioridad en el índice, en una rama de trabajo de `custom/` que `/merge` lleva a `custom/`, o solo lo imprime con `screen`; `--drop <name> [reason] [--by <name>]` descarta un plan aún en planificación, sin preguntar nada |
| `/new-request [ideas \| plan \| file]` | Convierte tus ideas, o un plan de `/draft-prompt`, en un pedido del tamaño adecuado (ajuste, funcionalidad o sistema), con el modelo y el effort de cada etapa; pregunta solo lo que bloquea, lo guarda en `custom/requests/to-do/` con su entrada en el índice, en una rama de trabajo de `custom/` que `/merge` lleva a `custom/`, y muestra un resumen; `--status` lista lo que existe, solo lectura (`to-do` en el orden de `next`; `--doing`, `--open`, `--done`, `--archive <days>`) |
| `/request [name \| path \| text]` | Ejecuta un pedido escrito desde su primer paso no hecho, o hace de inmediato lo que escribiste, un paso cada vez dado por un programa (`bash scripts/flow.sh`), registrando el inicio y el fin de cada paso, y nombra la sesión según él (`<tag>-rq-<words>`, luego `<tag>-rq-done-<words>` con su panel de cierre); `/merge` lo mueve a `dev` (la sesión `<tag>-rq-closed-<words>`), `/promote qa` a `qa` y `/promote main` a `main`; `--status` muestra qué hace esta sesión (pasos, porcentaje, tiempo y previsión); `--drop <name> [reason] [--by <name>]` descarta un pedido pendiente, sin preguntar nada |
| `/archive [--plans \| --requests] [--days N]` | Mueve los pedidos en producción y los planes promovidos desde hace más de N días (por defecto 7) a `custom/archive/`, listados antes, en un commit; solo cuando lo pides, y nada de allí se lee salvo que lo pidas |
| `/rename-workspace <text>` | Nombra esta sesión `<tag>-rq-<text>` (minúsculas, sin acentos, palabras unidas por guiones; `-02` cuando otra sesión abierta lo tiene); no abre nada, y ofrece un clon con una rama de las mismas palabras |
| `/profile <developer\|architect\|qa\|reviewer> <task>` | Ejecuta una tarea en exactamente un perfil, en esta sesión, hasta que termine ("profile `<x>` ended"); después se recomienda una sesión nueva. El reviewer aquí no es aprobación del gate. Atajos: `/profile-dev`, `/profile-architect`, `/profile-qa`, `/profile-reviewer` |
| `/rules [exclude <name> \| include <name> \| add <subject> \| replace <rule> \| lessons]` | Muestra las reglas, skills y agentes que carga una sesión y de dónde viene cada uno; desactiva o activa los del núcleo, reemplaza una regla del núcleo o añade las tuyas, en `custom/rules-config.json` y `custom/my-rules/` (el núcleo obligatorio siempre se carga); `lessons` propone reglas propias a partir de las lecciones marcadas |
| `/pilot [assisted\|auto\|manual]` | Muestra o cambia el modo: `assisted` (el predeterminado de un workspace nuevo: Claude ejecuta las pruebas que una persona haría a mano y explica el flujo en cuadros cortos), `auto` (lo mismo, sin los cuadros) o `manual` (tú ejecutas esas pruebas, solo en esta sesión); `assisted` y `auto` pasan a ser tu valor por defecto |
| `/local-env [folder]` | Crea o completa el `.env` rellenado a partir de `.env.example`, sin mostrar valores: para `docker/`, `docker/sonar/` y una herramienta de `tools/`, en `custom/env/<name>.env` |
| `/run-tools [--down [tool...]]` | Casillas con las herramientas locales de esta máquina (observabilidad, los simuladores, la consola de Azurite, la consola de contenedores de esta máquina); inicia las que marques, en un solo grupo compose, después de decir qué le falta a cada una; `--down` detiene |
| `/my-docker [--down [stack...]]` | Casillas con tus contenedores generales, los stacks de `custom/my-dockers/` (Postgres, Redis...: un proyecto compose cada uno, `my-dockers-<stack>`); inicia los que marques, después de decir qué le falta a cada uno, y rechaza un stack cuyo bind mount sea absoluto o esté fuera de su carpeta; `--down` los detiene, conservando volúmenes e imágenes |
| `/normalize-projects [<project>... \| --from <url \| folder> [--name <path>]]` | Lista el estado de cada proyecto y POC; o analiza cada uno nombrado (cuatro analistas, un plan que apruebas, el idioma de su documentación) y lo migra en una rama probada, con etiquetas de checkpoint, a `developer`, y crea `qa` en el remoto (la adopción del git flow); varios proyectos corren en paralelo (como mucho 3 a la vez), con cada aprobación pedida por proyecto, y terminan en un solo `/merge` |
| `/import-workspace <folder>` | Trae el trabajo de un workspace tuyo anterior, sin perder nada y sin mostrar ningún secreto: sus repositorios copiados enteros a `projects/` (eliges cuáles, viendo el tamaño de cada uno; se conservan cada ref, stash y archivo sin commit, sin ejecutar nada de ellos), sus worktrees y clones de trabajo copiados con ellos, sus ramas, su trabajo pendiente y su backlog como pedidos (un ítem sobre un proyecto, POC o herramienta que trae lo conserva como su proyecto); sus carpetas sin repositorio propio y sus otros repositorios, que clasificas como POC, herramienta o proyecto en rondas de casillas, copiados enteros y traídos con su historial cuando lo hay (un proyecto como un repositorio local nuevo, una POC o una herramienta al repositorio de su tipo, `custom/pocs` o `custom/tools`, creado cuando aún no existe, si no mediante un clon de trabajo que llevas con `/merge`; solo se commitea lo que puede commitearse, el resto se queda local); cada carpeta contabilizada en el plan; sus reglas se listan, nunca se importan |
| `/question [text]` | Te hace cada pregunta del texto, o de la última respuesta de Claude, construida en el modelo de su tipo (una decisión, una confirmación, una elección, una selección, una solicitud de información) y en tu idioma; toda pregunta que hace Claude pasa por él (`rules/questions.md`) |
| `/bug-report <what happened> \| --gather <since> [<until>]` | Escribe un informe de un problema (tu texto, la hora, la sesión, la operación, la versión exacta, los últimos errores, el sistema operativo; ningún secreto) en `custom/bug-reports/`; `--gather` junta los informes de un período en un documento por severidad |

El área de trabajo tiene su propio comando: `bash scripts/aiwp-cmds.sh --help` (`open`, `start`, `run`, `status`, `push`, `record`, `close`, `up`, `down`, `deploy`, `rollback`, `gate`, `promote`, `prove`, `bugfix`, `apply`, y `developer`, `qa`, `checkpoint`, `bring`, `bring-branch` para la normalización y la importación, entre otros). Los comandos propios de Claude Code siguen aplicando: `/rewind`, `/rename`, `/usage`.

## Proyecto de prompts

Para escribir pedidos fuera de la sesión de desarrollo, crea un proyecto en Claude solo para eso: pega en sus instrucciones todo lo que está debajo del marcador `<!-- paste below -->` de `rules/request-writing.md` y conecta la carpeta del workspace como referencia. `/new-request` sigue el mismo archivo dentro del workspace.

## Entorno local

- Validación en Docker: `bash scripts/validate.sh --help`. SonarQube, opcional: `bash scripts/sonar.sh --help`.
- Medir el rendimiento del workspace: `python3 -I -B scripts/performance/measure.py --name <name>` (con la observabilidad levantada) escribe `custom/performance/<date>-<name>.md`, comparado con la medición anterior y las cinco últimas.
- Las tareas pesadas de CPU o GPU (gráficos, renderizado 3D) pasan por `bash scripts/heavy-run.sh`, que espera a que la máquina se enfríe; las pruebas y los builds se ejecutan directamente.
- Herramientas en `tools/`: el Grafana local para la telemetría de Claude Code (`tools/observability/`, en <http://localhost:3000>), las consolas de contenedores, los simuladores de login y Safe Browsing, la consola de Azurite, el informe de uso y la alerta de Fable. Cada una tiene su README ([tools/README.md](tools/README.md)); `/run-tools` las inicia, las de contenedor en un solo proyecto compose, `claude-cli-agents-tools`. Las que admiten ajustes leen `custom/env/<name>.env` (`/local-env tools/<name>`) y `custom/config/<name>/`. Tus propias herramientas viven en `custom/tools/`, un repositorio con todas ellas (`bash scripts/init-repo.sh --type tool`).

## Estructura

- `AGENTS.md`: punto de entrada de Claude (cargado por `CLAUDE.md`). Lo que vale en toda sesión, en una página.
- `rules/`: reglas por tema, los subagentes (`rules/agents/`), los comandos (`rules/skills/`) y la configuración de hooks y permisos (`rules/agents/settings.json`).
- `scripts/`: el área de trabajo, el gate, los hooks, la validación y la creación de repositorios (catálogo en [scripts/README.md](scripts/README.md)); en `scripts/components/`, los componentes que ejecuta el área de trabajo.
- `docker/`: herramientas de validación en contenedores.
- `docs/`: guía de uso, visión general y registros de decisión.
- `assets/`: el logo del proyecto (`logo.png`, `logo-white.png`) y el ícono recortado de él (`icon.png`).
- `tools/`: las herramientas locales del producto, parte del núcleo.
- `templates/`: los formularios que copias y rellenas: un pedido funcional (`templates/request.md`), cuyo tamaño más pequeño, un ajuste, también contiene una idea; y `templates/docker-fix-request.md`, el pedido que `aiwp docker-fix` rellena y registra por ti.
- `VERSION` y `CHANGELOG.md`: la release instalada y lo que cambió cada release.
- `projects/`: un repositorio git independiente por proyecto, nunca parte del núcleo.
- `custom/`: tu capa custom, un repositorio git propio, con tus POCs en `custom/pocs/` y tus herramientas en `custom/tools/` (un repositorio por tipo, que ella ignora), tus contenedores generales (servicios compartidos e imágenes de terceros, un stack por carpeta) en `custom/my-dockers/`, y los archivos `.env` rellenados en `custom/env/` (ignorados por git). Las mediciones de rendimiento viven en `custom/performance/`. El registro de prompts, por proyecto y por semana, vive fuera de ella, en `logs/prompts/` en la raíz del workspace, nunca versionado (`scripts/prompt-log.py`).
- `.work/`: lo que no existe en ningún otro sitio, fuera de git: los clones de trabajo (`.work/clones/`, uno por pedido), los worktrees (`.work/worktrees/`) y el pedido por defecto de `/request` (`.work/request.md`); y lo que usa un stack, playground o promoción en ejecución (`.work/deploy/`, `.work/playgrounds/`, `.work/release-tests/`).
- `tmp/`: solo archivos temporales; puede borrarse en cualquier momento, incluso con algo en ejecución.
