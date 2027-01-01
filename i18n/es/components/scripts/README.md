<!-- source: components/scripts/README.md sha256:7a92d3a3f2a271ab8025b8a5ae666e7f6f94788f48a163e8d469ea69014848c1 -->

# Scripts

Un conjunto de scripts que controlan el flujo de cualquier entorno agéntico: sesiones de agentes de IA que trabajan en
repositorios git. Los scripts dicen qué necesita un cambio, abren y cierran ramas de trabajo, juzgan si un comando se
ejecuta en el lugar correcto, deciden qué puede salir de la máquina y registran lo que se ejecutó.

Quien los usa los llama por su ruta, con argumentos, y lee su salida; nunca los importa ni copia su lógica. Cada script
se ejecuta sobre el repositorio y las rutas que recibe, copiado a cualquier parte.

**En uso** por los dos lados del repositorio que contiene esta carpeta, mediante el comando de rama de trabajo
`aiwp-cmds`, cada uno con `AIWP_COMPONENTS` nombrando esta carpeta:

| Lado | Carpeta que nombra `AIWP_COMPONENTS` | Entrada |
| --- | --- | --- |
| El producto, en una instalación | `<installation>/scripts/components` | `scripts/aiwp-cmds.sh` |
| El mantenimiento | `<repository root>/components/scripts` | `bash scripts/caw-work.sh` |

Esta carpeta sigue las reglas de ese repositorio; no tiene reglas, ramas, versiones ni releases propios. Un cambio aquí
es un cambio de producto allí: llega a todas las instalaciones.

## Componentes

| Componente | Carpeta | Qué hace | Guía |
| --- | --- | --- | --- |
| change-control | [./change-control/](change-control/README.md) | El script central: qué necesita un cambio en un repositorio git, solo a partir de su diff (checks, pruebas, dependientes, qué rompió) | [./docs/guide/change-control.md](../../../../components/scripts/docs/guide/change-control.md) |
| execution-flow | [./execution-flow/](execution-flow/README.md) | La máquina de estados de una skill: el siguiente paso a partir del resultado del último, cada paso con lo que autoriza, intentada primero y sin detener nunca el trabajo, y la lista cerrada de las pruebas de un cambio | [./docs/guide/execution-flow.md](../../../../components/scripts/docs/guide/execution-flow.md) |
| flow | [./flow/](flow/README.md) | El programa del git flow: a partir de una tabla recibida como entrada, el tipo de una rama, si puede crearse, dónde empieza, si se acepta un commit o un push | [./docs/guide/flow.md](../../../../components/scripts/docs/guide/flow.md) |
| flow-verdict | [./flow-verdict/](flow-verdict/README.md) | El veredicto del flujo sobre una línea de comando git: si mueve una rama permanente o un tag, permitido o rechazado con el motivo, para los tipos de repositorio indicados | [./docs/guide/flow-verdict.md](../../../../components/scripts/docs/guide/flow-verdict.md) |
| workbranch | [./workbranch/](workbranch/README.md) | Una rama de trabajo: una rama en checkout en una ruta, su open, status, close, hooks, push, lo que no puede salir, dónde se ejecuta un comando | [./docs/guide/workbranch.md](../../../../components/scripts/docs/guide/workbranch.md) |
| session-env | [./session-env/](session-env/README.md) | El entorno de la sesión: un facade de git puesto primero en el `PATH` de una sesión, mediante el archivo de entorno que recibe, una vez por archivo, nunca en el perfil del shell | [./docs/guide/session-env.md](../../../../components/scripts/docs/guide/session-env.md) |
| run-record | [./run-record/](run-record/README.md) | El registro de ejecución de una ruta: ejecuta cada comando que recibe en ella, registra el comando con su resultado y marca la ruta como registrada | [./docs/guide/run-record.md](../../../../components/scripts/docs/guide/run-record.md) |
| publication | [./publication/](publication/README.md) | La publicación de un git flow: promociones por una cadena de ramas con sus tags de versión, un fix y su camino de bajada, cada una en un push atómico (un ref a la vez, cada uno comprobado, en un remoto que no lo admite), solo un commit cuya prueba planificada pasó y quedó registrada, nunca forzado | [./docs/guide/publication.md](../../../../components/scripts/docs/guide/publication.md) |
| shell-line | [./shell-line/](shell-line/README.md) | El lector de líneas de comando: cada comando de una línea de shell, la carpeta en la que se ejecuta, cada ruta que toca y si alcanza algo remoto; el parser del juez de lugar de `workbranch` | [./docs/guide/shell-line.md](../../../../components/scripts/docs/guide/shell-line.md) |
| index | [./index/](index/README.md) | El índice de pedidos y planes con estados: add, show, move, set, si un ítem puede empezar, la comprobación de forma de un commit de transición, el merge driver del archivo de índice | [./docs/guide/index.md](../../../../components/scripts/docs/guide/index.md) |
| repo-marks | [./repo-marks/](repo-marks/README.md) | Puntos de retorno de una carpeta de repositorios git, guardados por git: mark, back, check, drop, list; una prueba construye sus repositorios una vez y los devuelve a la marca después de cada caso | [./docs/guide/repo-marks.md](../../../../components/scripts/docs/guide/repo-marks.md) |
| aiwp-cmds | [./aiwp-cmds/](aiwp-cmds/README.md) | El comando de rama de trabajo: una línea de comando sobre estos componentes, con un perfil por llamador, y los programas de un lado que su perfil nombra | [./docs/guide/aiwp-cmds.md](../../../../components/scripts/docs/guide/aiwp-cmds.md) |

## Documentación

- [./docs/README.md](docs/README.md): el índice de los documentos (arquitectura, componentes, pruebas, roadmap, guía).
- Los test runners escriben solo en la carpeta que reciben (`--tmp <folder>`, una carpeta existente fuera de esta,
  obligatoria, sin fallback; las pruebas Python de `./aiwp-cmds/`, ejecutadas solas, en `TMPDIR`, exigida de la misma
  forma): [./docs/testing.md](../../../../components/scripts/docs/testing.md).
