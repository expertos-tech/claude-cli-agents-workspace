<!-- source: components/scripts/flow-verdict/README.md sha256:63bc6bfba8fc4c2e084d621e1b96cefbc62b7945f90690064e10c6506dc1dba2 -->

# flow-verdict

El veredicto del flujo sobre una línea de comando git: si mueve una rama permanente o un tag, y si el flujo lo permite
para los tipos de repositorio indicados. Un llamador (un guard antes de que se ejecute un comando, un facade de git) lo
pregunta antes de que la línea se ejecute y actúa según su exit code.

- Las ramas permanentes vienen de la tabla del flujo, el archivo que recibe el programa del flujo
  ([./flow/](../flow/README.md)); los tags juzgados y los movimientos permitidos, de las reglas del veredicto, un
  archivo JSON propio. Ambos son entradas: el script no tiene ningún nombre de rama ni regla de flujo.
- Lee la línea como la dividiría un shell: varios comandos, `cd`, `git -C` y `-c`, alias, `sh -c`, wrappers y
  here-documents. Encuentra cada movimiento: un push, un fetch hacia un ref local, un reset, una rama o tag creado,
  forzado, borrado o renombrado, un commit, merge, pull, rebase, cherry-pick, revert o `am` en una rama permanente,
  `update-ref`, una reescritura del historial.
- Cada movimiento se permite cuando una regla permite su acción sobre su ref para uno de los tipos indicados (`root`,
  `clone`: los nombres del llamador); si no, la línea se rechaza, con un motivo por movimiento.
- Un comando git que puede mover un ref y que no puede leer (una variable, una sustitución, `xargs`, una carpeta que no
  puede determinar, otro repositorio, `--git-dir`) se rechaza: un guard contra errores, no contra una línea hostil.
- Solo lectura: no ejecuta nada salvo `git` leyendo el repositorio.
- Solo ve los refs locales: ante un push con `--mirror` o `--prune`, nombra las ramas y tags locales y las ramas
  permanentes que la tabla escribe sin comodín, nunca un ref que solo existe en el remoto.

Cómo ejecutarlo: [./docs/guide/flow-verdict.md](../../../../../components/scripts/docs/guide/flow-verdict.md).

## Qué contiene

Su entrada, `./flow-verdict/flow-verdict.py`, la línea de comando que un llamador ejecuta por su ruta, y detrás un
paquete de Python, `flow_verdict`, un módulo por responsabilidad ("Librerías"). Solo la librería estándar. El paquete
tiene una carpeta propia junto a la entrada, `./flow-verdict/flow_verdict/`: el nombre de la carpeta del componente
tiene un guion, que ningún nombre de paquete admite, así que la entrada pone su propia carpeta en `sys.path` e importa
`flow_verdict` desde allí.

| Archivo | Qué es |
| --- | --- |
| `./flow-verdict/flow-verdict.py` | La entrada: su uso (`--help`), la lectura de sus argumentos, el informe impreso como texto o JSON, los exit codes |
| `./flow-verdict/flow_verdict/` | Las librerías, un paquete de Python, cada módulo usable solo ("Librerías") |
| `./flow-verdict/test-flow-verdict.sh` | Sus pruebas: escenarios en un repositorio desechable (`acme`, `billing-api`) |

## Librerías

Cada módulo recibe como parámetros aquello sobre lo que trabaja (una línea, la carpeta en la que empieza, un
`repo.Repo`, la tabla que lee `table.load_table`, los tipos indicados) e importa solo los módulos que están por encima
de él en esta tabla, nunca la entrada. Su docstring dice qué hace y cómo usarlo solo, con un ejemplo.

| Módulo | Qué hace | Funciones principales |
| --- | --- | --- |
| `common` | Los errores de un veredicto: un error de uso (exit `2`) y un comando git que no puede leer (rechazado); la comprobación de una palabra que contiene una variable o una sustitución | `Usage`, `Unclear`, `clear`, `UNREADABLE`, `MAX_DEPTH` |
| `table` | La tabla del flujo y las reglas del veredicto, leídas y comprobadas; si una regla permite un movimiento para uno de los tipos indicados | `load_table`, `allowed`, `matches`, `is_glob` |
| `repo` | El repositorio juzgado, leído con git, cada respuesta leída una vez: sus carpetas, su configuración con los valores de `-c` primero, su rama actual, sus ramas, tags y refs | `Repo`, `git_dir` |
| `line` | Los comandos git de una línea de shell en el orden de la línea, cada uno con la carpeta en la que se ejecuta: separadores, grupos `( )`, `cd` y `pushd`, here-documents omitidos, wrappers quitados, `sh -c` leído de nuevo | `walk`, `tokens`, `unwrap`, `drop_heredocs` |
| `options` | Qué comandos git pueden mover un ref, las opciones de cada uno que llevan valor o solo listan, y los argumentos de un comando separados en flags, operandos y rutas | `MOVERS`, `VALUED`, `BRANCH_LIST`, `TAG_LIST`, `Options` |
| `moves` | Los movimientos de un comando git: cada rama o tag que crea, mueve, fuerza o borra, aquí o en un remoto, con la rama actual seguida a lo largo de la línea | `Command` (`run`, `push`, `refspec`, `fetch`, `pull`, `merge`, `rebase`, `reset`, `branch_command`, `tag`, `update_ref`, `rewrite`...) |
| `report` | El informe como el texto que imprime el comando, y un movimiento en palabras | `render`, `describe` |
| `judgement` | El veredicto sobre una línea: los movimientos de cada comando git (sus alias seguidos, las opciones globales de git leídas), conservados cuando el flujo juzga su ref, cada uno permitido o rechazado, con los motivos | `judge`, `judge_git`, `git_globals` |

Para usar uno solo, pon `./flow-verdict/` en `sys.path` e importa el módulo: solo se cargan los módulos que necesita y
nada se ejecuta al importar. Git se ejecuta solo a través de `repo` (`moves` y `judgement` leen el repositorio mediante
él), y solo para leer; `line`, `options`, `table` y `report` nunca lo ejecutan:

```python
import sys

sys.path.insert(0, '/opt/scripts/flow-verdict')  # the folder that holds ./flow_verdict/
from flow_verdict.judgement import judge
from flow_verdict.line import walk
from flow_verdict.repo import Repo
from flow_verdict.report import render
from flow_verdict.table import load_table

for argv, folder, xargs in walk('cd docs && git push origin main', '/srv/acme'):
    print(argv, folder)  # what the line runs, with no repository read
table = load_table('/srv/acme/flow.json', '/srv/acme/verdict.json')
report = judge('git merge --ff-only feat/billing-api', Repo('/srv/acme'), table, ['root'])
print(render(report))
```

Una tabla o unas reglas no válidas lanzan `common.Usage`, igual que una carpeta que no es un repositorio (`Repo`); un
comando git que no puede leer es un motivo del veredicto, no una excepción de `judge`. Copiado a otra parte, el
componente es su carpeta: la entrada y `./flow_verdict/` juntos.

## Aún no cumplido

Nada: cumple las reglas de [./docs/architecture.md](../../../../../components/scripts/docs/architecture.md) y
[./docs/components.md](../../../../../components/scripts/docs/components.md).
