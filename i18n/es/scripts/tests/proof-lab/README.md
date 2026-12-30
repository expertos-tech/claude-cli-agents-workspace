<!-- source: scripts/tests/proof-lab/README.md sha256:076e4fcf5c8ed2d7c3867f25c68dad18213611f4a0dbeef830b032d405955795 -->

# Proof lab: defectos plantados

Un conjunto fijo de defectos y un runner que dice, para un comando de prueba, cuáles de ellos atrapa la prueba y cuánto
tarda. Responde una pregunta con una medición: ¿una disposición de pruebas más rápida todavía atrapa lo que atrapaba la
más lenta?

- Un **defecto** es una pequeña edición determinista de un archivo real de este repositorio, definida en
  `defects/<id>.json`.
- Una **prueba** es cualquier comando de shell que sale con 0 cuando no encuentra nada mal: una suite, un gate, un lint,
  o varios unidos por `&&`.
- Una **disposición** es una prueba con un nombre, para poder comparar dos.

El lab nunca cambia este repositorio: cada defecto se hace y se commitea en una copia desechable bajo `tmp/proof-lab/`,
ignorado por git, solo local, nunca enviada, y las copias se eliminan al final.

## Los defectos

`python3 -I -B scripts/tests/proof-lab/defects.py list` los imprime, con qué es cada uno y qué check se espera que lo
atrape. Las clases:

| Clase | Qué representa |
| --- | --- |
| `syntax` | Un archivo que ya no se puede parsear (bash, python) |
| `logic` | Un script que todavía se parsea y hace lo incorrecto; un escenario o prueba unitaria suya debería fallar |
| `layer` | Una capa de mantenimiento cuyo puntero `@` nombra un archivo de producto que no existe |
| `settings` | Un registro de hook eliminado de `.claude/settings.json`, con el JSON todavía válido |
| `docs` | Un documento fuera del estándar markdown |
| `rule` | Una frase añadida a una skill que contradice las otras reglas; ningún check mecánico la lee |

El defecto `rule` es el control: se espera que una prueba hecha solo de scripts no lo vea. Muestra lo que solo atrapa
una revisión que lee las reglas, y una prueba que llama a un reviewer puede medirse como cualquier otra.

## Ejecución

Desde la raíz del clon de trabajo (o del repositorio):

```bash
python3 -I -B scripts/tests/proof-lab/defects.py list --check
python3 -I -B scripts/tests/proof-lab/defects.py run --name syntax --proof 'bash -n scripts/caw-work.sh' --jobs 4
python3 -I -B scripts/tests/proof-lab/defects.py run --name gate --jobs 4 \
  --proof 'bash scripts/check.sh --base origin/developer --i18n-pending'
python3 -I -B scripts/tests/proof-lab/defects.py run --name merge --defect-alone --expect-caught --jobs 4 \
  --proof 'bash scripts/check.sh --merge --proofs --base origin/developer --i18n-pending'
python3 -I -B scripts/tests/proof-lab/defects.py compare --baseline gate
```

La disposición `merge` es la prueba del área del gate (`scripts/proofs.json`): con `--defect-alone`, el
`origin/developer` de cada copia es el commit desde el que parten las copias, así que la prueba del merge juzga cada
defecto como una rama cuyo único cambio es el defecto: las validaciones de la diferencia más las pruebas del área que
cambia el defecto, que allí se ejecutan porque una copia no tiene registro de ejecución. Con `--expect-caught` la
ejecución es un pasa o falla, no solo una medición: todo defecto que no es un control debe atraparse, y uno no visto,
agotado por tiempo o no ejecutado se nombra en una línea `NOT CAUGHT, expected caught: <ids>` y hace que la ejecución
salga con 1. Un control (`"control": true` en su definición, el defecto `rule`) nunca es obligatorio; si se atrapa,
tampoco es un fallo.

`--help` tiene todas las opciones. Lo que hace `run`:

1. Una copia del HEAD de este repositorio para el árbol limpio y una por defecto, en
   `tmp/proof-lab/defects-<timestamp>/<id>/<repository folder>` (`git clone --local`). En cada copia `origin/developer`,
   `origin/qa` y `origin/main` son los commits que este repositorio tiene para ellos, así que funciona una prueba que
   compara con una base (`--base origin/developer`); se quita la dirección de push de `origin`.
2. El defecto se hace y se commitea en su copia. Cada copia está lista antes de que empiece ninguna prueba: una
   definición que no se aplica detiene la ejecución allí, con exit 2.
3. La prueba se ejecuta en cada copia, `--jobs` a la vez, cada una bajo `--timeout` segundos.
4. Se imprime la tabla y la ejecución se registra en `tmp/proof-lab/results.json` bajo el nombre de la disposición. Los
   logs quedan en `tmp/proof-lab/defects-<timestamp>/<id>.log`.

Conviene saber:

- Las copias contienen solo HEAD. `--dirty` también trae lo que aún no está commiteado (archivos cambiados, borrados y
  nuevos que git no ignora), que es como se mide una prueba que todavía se está escribiendo.
- Las copias empiezan con un check ledger vacío (`.history/`), así que el gate corre en frío: ninguna línea `CACHED`
  acorta una prueba.
- Con `--jobs` mayor que 1 las pruebas comparten la máquina y cada una tarda más. Compara disposiciones ejecutadas con el
  mismo `--jobs`; para el tiempo de una prueba sola, usa `--jobs 1`.
- `--clean-first` ejecuta la prueba solo sobre la copia limpia y se detiene cuando falla: úsalo para una prueba costosa
  que quizá todavía no pase.
- Una prueba que arranca contenedores se ejecuta una vez por copia a la vez; baja `--jobs` cuando compitan.

## Lectura del resultado

```text
ID                 CLASS   FILE                           RESULT  EXIT  SECONDS
clean              -       -                              pass    0     28.6
01-bash-syntax     syntax  scripts/caw-work.sh              missed  0     28.4
04-product-logic   logic   workspace/scripts/attempts.py  caught  1     0.9
```

- `clean` es la prueba sobre el árbol sin defecto. Debe decir `pass`. Un `fail` o `timeout` ahí vuelve la disposición
  **inválida**: la prueba falla por sí sola, así que cada `caught` de abajo no significa nada. Corrige primero la prueba
  o el árbol.
- `caught`: la prueba salió con un status distinto de 0 en la copia con el defecto. `missed`: salió con 0. `timeout`: se
  detuvo, que no es ni una cosa ni la otra.
- `SECONDS` es el tiempo de la prueba sola, no de hacer la copia. Los segundos de `clean` son lo que cuesta la
  disposición cuando nada está mal; un defecto atrapado suele ser más rápido, porque la prueba se detiene en el primer
  fallo.
- Un `caught` solo dice que la prueba falló. Con `--verbose`, o en el log, comprueba una vez que falló por el defecto y
  no por otra cosa.

El JSON guarda una entrada por disposición: `arrangements.<name>` con `proof`, `valid`, `clean` y `defects`, cada
defecto con `id`, `class`, `file`, `result`, `caught` (true, false, o null en un timeout), `exit`, `seconds` y `tail`
(las últimas líneas de salida, con las rutas de la copia y del repositorio reemplazadas por `<copy>` y `<clone>`). Una
ejecución con un nombre que el archivo ya tiene reemplaza esa entrada.

`compare` imprime una columna por disposición y, para cada una, los defectos que no ve y la línea base sí atrapa. Esa
línea es la respuesta a la pregunta de arriba: una disposición más rápida es aceptable cuando no deja pasar nada que la
línea base atrapa, y sus segundos de `clean` dicen cuánto ahorra.

## Añadir un defecto

Un archivo, `defects/<id>.json`, el id en kebab-case con un número delante para conservar el orden:

```json
{
  "id": "11-sample",
  "class": "logic",
  "file": "scripts/caw-work.sh",
  "description": "what the defect is, in one line",
  "expect": "the check that should catch it",
  "edits": [
    { "find": "the exact text there today", "replace": "the text with the defect" }
  ]
}
```

- `find` y `replace` son una cadena, o una lista de líneas unidas por saltos de línea (termina la lista con `""` para
  incluir el último salto de línea, que es como se quita una línea entera). `count` es cuántas veces debe estar en el
  archivo el texto de find, 1 cuando se omite; se reemplazan todas.
- En lugar de `edits`, `"patch": "<name>.patch"` nombra un archivo de patch de `defects/`, aplicado con `git apply`.
- `"control": true` (opcional, false cuando se omite) marca un defecto que no se espera que atrape ningún check
  mecánico, como el defecto `rule`: `run --expect-caught` no lo exige.
- Elige una edición real (un error que alguien podría cometer) y estable (un texto de find poco probable de cambiar), en
  un archivo que juzga un check conocido, y di ese check en `expect`.
- Una definición falla ruidosamente: cuando el texto de find no está en el archivo el número de veces que dice,
  `list --check` y `run` se detienen con exit 2 y nombran la definición. El archivo cambió: actualiza el texto de find.
- Solo datos inventados, como en todo este repositorio.
- Ejecuta `list --check`, y luego el defecto solo contra el check que espera:
  `run --only <id> --proof '<that check>' --verbose`.
