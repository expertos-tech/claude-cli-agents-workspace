<!-- source: maintainers/requests/README.md sha256:d6ba0cbf538244a21e7f9440332a48915f1f958334b78c788f547002bfcf30ce -->

# Pedidos

[English](../../../../maintainers/requests/README.md) · [Português (Brasil)](../../../pt-BR/maintainers/requests/README.md) · Español

Pedidos funcionales para el propio workspace, ejecutados en la raíz del repositorio, donde se mantiene el proyecto
(`/caw-request <name>`). Cada uno tiene el objetivo, las reglas de negocio (BR-n), los criterios de aceptación (AC-n),
lo que queda fuera de alcance y las etapas; un ajuste tiene solo What, Where, Done when y Effort. El diseño detrás de
uno grande está en `maintainers/plans/`.

## El índice

Cada pedido es un archivo en la carpeta de su estado y una entrada de `index.json`, que solo escribe el script del
producto (`workspace/rules/index.md`, con `maintainers/` en lugar de `custom/`). Su estado, orden, dependencias y pasos
viven solo ahí. Pregúntale al índice, nunca a esta carpeta: `bash scripts/caw-work.sh index next` para el siguiente
pedido a ejecutar, `index list`, `index find <words>`, `index show <name>`
(`python3 -I -B workspace/scripts/index.py --help` muestra todos los comandos).

## Ciclo de vida

| Estado y carpeta | Dónde está su código | Quién lo mueve allí |
| --- | --- | --- |
| `to-do/` | Todavía en ningún lado: `ready`, o una idea con decisiones abiertas (`ready` en false) | `/caw-new-request`, en un clon de trabajo, mediante `/caw-merge`; `bash scripts/caw-work.sh close <work> --discard` devuelve uno aquí |
| `doing/` | En su rama de trabajo, en un clon de `.work/clones/`, desde su inicio hasta `/caw-merge` | `/caw-request`, mediante `bash scripts/caw-work.sh open <type>/<slug> --request <name>`: el primer commit de la rama de trabajo (un pedido suelto nace ahí con `--new`) |
| `dev/` | En `developer`, con un bloque "Execution" de cada merge | `/caw-merge` (`bash scripts/caw-work.sh merged`), en la rama de trabajo |
| `qa/` | En un candidato de `qa` | `/caw-promote qa`, en su commit de versión |
| `main/` | En una final de `main` | `/caw-promote main`, en su commit de versión |

Un pedido se mueve una vez a `doing/`, como el primer commit de su rama de trabajo, y nunca de nuevo mientras sus etapas
corren: una etapa que se detiene lo deja ahí. Hasta `/caw-merge`, `developer` lo tiene en `to-do` (un pedido suelto
nacido en `doing` por `open --new`: ni eso), y un pedido que una rama de trabajo de `origin` tiene en `doing` cuenta
como `doing` (`bash scripts/caw-work.sh index status`). Un pedido en `doing` nunca se ofrece para ejecutar: un closing
board o un resumen lo nombra `<name> in progress: <work>`. Un pedido sale del trabajo hacia `maintainers/archive/`
por un drop (`/caw-request --drop`, un pedido en `to-do`) o por `/caw-archive` (en `main` desde hace más de N días). No
hay backlog: una idea es un pedido en `to-do` con `ready` en false.

Todo movimiento, incluidos el inicio, la devolución, el drop, el archivado y la reparación, es un commit de una rama de
trabajo hecho y enviado solo por `bash scripts/caw-work.sh`, dentro de sus verificaciones (`.claude/rules/git.md`
"Remote"); entra en `developer`, como cualquier otro cambio, incluidos un pedido nuevo o un campo, mediante
`/caw-merge`.
