<!-- source: workspace/scripts/performance/README.md sha256:612b612662a6b309bbede0b41d3e5ea4e4566322972deea2534d2a2e2bf49227 -->

# performance

Mide cómo se comporta el workspace en sesiones reales: cuánto del trabajo de Claude se va en el proceso del workspace, cuánto en validación y en el gate, cuántas preguntas te llegan, cuánto contexto carga cada sesión y cuánto tarda hasta la primera edición.

## Cómo ejecutarlo

Necesita el stack de observabilidad levantado. Sin él, el script se niega y muestra el comando que lo levanta:

```bash
bash scripts/run-tools.sh up observability   # or /run-tools in a session
python3 -I -B scripts/performance/measure.py --name after-the-gate
```

- Escribe `custom/performance/<yyyy-mm-dd>-<name>.md` (nombre por defecto: `measurement`). Sin `custom/`, pasa `--out <folder>`.
- El período empieza donde terminó la medición anterior. `--since <date>` elige otro inicio; `--all` mide todo lo que las transcripciones todavía conservan.
- El informe compara con la medición anterior y pone las cinco últimas lado a lado (`--compare <n>` cambia la cantidad).
- **Por proyecto:** líneas entregadas por hora de trabajo del agente, en código y en documentación, con el total del período y la tasa anterior de cada proyecto. Las horas salen de los turnos de las sesiones, y cada pedido cuenta para el proyecto que más tocaron sus herramientas (`projects/<project>`, un clon en `.work/clones/`); las líneas salen de los commits del agente (`[#automatic-agent-commit]`) de los repositorios de `projects/`, sin archivos generados (lock, build, imágenes, fuentes). Con menos de media hora en un proyecto, la tasa queda en blanco. Sin `git` en la máquina, la sección lo dice y el resto del informe sale igual.
- Los números de cada informe van dentro de él, en un comentario `performance-data`, y la siguiente medición compara a partir de ahí.

## Qué lee

- Las transcripciones de las sesiones abiertas en la raíz del workspace (`~/.claude/projects/<root>/*.jsonl`), solo la sesión principal; los subagentes quedan fuera.
- Del script solo salen agregados: ningún texto de prompt, ningún contenido de archivo.
- El formato de las transcripciones es interno de Claude Code y puede cambiar entre versiones. Las transcripciones se borran después de `cleanupPeriodDays` (30 días por defecto): mide antes de eso.
- La clasificación de cada llamada a herramienta es heurística (`classify` y `SCRIPT_CATEGORY` en `measure.py`). Cuando un script del workspace cambia de nombre o de función, actualízala allí.

## Cómo probarlo

```bash
cd scripts && python3 -I -B -m unittest discover -s tests -p 'test_performance.py'
```

## Adónde va el tiempo de un pedido (`request-time.py`)

Dice, por sesión de pedido y en total, adónde va el tiempo: el modelo principal, la espera de subagentes, pruebas (tests, lint, el gate), git, lectura. También cuenta las ejecuciones de pruebas que se repitieron sin nada cambiado. No necesita ningún stack: solo lee las transcripciones e imprime.

```bash
python3 -I -B scripts/performance/request-time.py                                # the last 12 request sessions
python3 -I -B scripts/performance/request-time.py --since 2026-11-01 --json tmp/request-time.json
python3 -I -B scripts/performance/request-time.py --session 1a2b3c4d             # one session, each subagent listed
python3 -I -B scripts/performance/request-time.py --session 1a2b3c4d --from 2026-12-22T02:58:03Z --to 2026-12-22T04:41
python3 -I -B scripts/performance/request-time.py --root <another workspace> --all
```

- **Qué sesiones:** las que ejecutaron `/request` (aquí o en un clon de trabajo), con cinco minutos activos o más (`--min-active <seconds>`). `--last <n>` (por defecto 12), `--since <date>` y `--until <date>` (UTC, `YYYY-MM-DD[THH:MM]`) eligen el período; `--all` toma todas las conservadas y también las sesiones que solo ejecutaron `/merge`; `--session <id>` toma una sesión, ejecutara lo que ejecutara.
- **Un pedido de una sesión larga:** `--from <time>` y `--to <time>`, con `--session` (UTC, `YYYY-MM-DD[THH:MM[:SS]][Z]`, así que una hora del `history` del pedido en el índice sirve tal cual), cuentan solo lo que ocurrió dentro de esa ventana: los registros del hilo principal y de cada subagente dentro de ella, una llamada Bash iniciada dentro de ella (cortada en su final), los subagentes con un registro dentro de ella. El pedido y los merges son los comandos escritos dentro de ella; sin ventana, la sesión entera como antes.
- **Qué transcripciones:** las sesiones abiertas en la raíz dada por `--root` (por defecto: este workspace) y en sus clones de trabajo (`.work/clones/<work>/<repo>`, y `tmp/work/<work>/<repo>` en las transcripciones conservadas de antes), cada una con sus subagentes (`<session>/subagents/`). `--transcripts <folder>` lee en su lugar una sola carpeta de transcripciones.
- **Por sesión:** la duración y el tiempo activo (la duración menos la espera por ti: prompts, preguntas, permiso); en el hilo principal, el tiempo del modelo, de sus llamadas Bash por clase y de la espera de subagentes y pruebas en segundo plano; las ejecuciones de pruebas de cada hilo, el tiempo con una prueba en ejecución, las suites completas fuera y dentro de la fase de merge, y las ejecuciones de suite repetidas sin ninguna edición en el hilo desde su última ejecución de la misma suite; los subagentes con su tiempo activo, ejecuciones de pruebas y tiempo de pruebas.
- **En total:** la misma línea, luego los cubos del hilo principal y de los hilos de subagentes, las llamadas Bash por clase, las ejecuciones de pruebas por tipo (full, suite, lint, e2e), las repeticiones según lo que se editó en medio, las suites más ejecutadas y los subagentes por tipo, modelo y effort.
- `--json <file>` escribe los mismos agregados, por sesión y en total, para comparar antes y después de un cambio de reglas.
- Del script solo salen agregados: ningún texto de prompt, ningún contenido de archivo, ningún texto de comando. Una prueba se nombra por el nombre base de su script (`aiwp-gate.sh`, `test_invoice.py`) o por su herramienta (`pytest`, `npm-test`); una sesión por su id (los ocho primeros caracteres en el texto) y el nombre de su archivo de pedido o carpeta de trabajo; una carpeta de transcripciones por su ruta desde la raíz.
- Las clases de comandos (prueba, git, lectura, otros), los tipos de prueba y los comandos que abren cada fase son una sola tabla al inicio de `request-time.py` (`COMMAND_CLASSES`, `PHASES`). Conoce las pruebas de un workspace (`scripts/aiwp-gate.sh`, `aiwp-cmds.sh gate`, `scripts/validate.sh`, `pytest`, `npm test`, `go test`, `mvn test`...) y del repositorio del propio workspace (`scripts/check.sh`, `tests/test-*.sh`, una instalación de prueba). Un proyecto con otro comando de prueba: añádelo allí.
- El método (cómo cada intervalo entre dos registros de un hilo va a un cubo) está en el docstring al inicio del script. Códigos de salida: `0` se imprimió el informe, `1` ninguna sesión coincide, `2` error de uso.

```bash
cd scripts && python3 -I -B -m unittest discover -s tests -p 'test_request_time.py'
```
