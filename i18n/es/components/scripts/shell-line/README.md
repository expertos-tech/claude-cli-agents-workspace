<!-- source: components/scripts/shell-line/README.md sha256:0d1c096608b4f5a066f4b96c5dc02ac35da5abe85717de0f8e97c56ac6679647 -->

# shell-line

El lector de líneas de comando: lee una línea de shell, como la dividiría un shell, y dice cada comando que ejecuta, la
carpeta en la que se ejecuta cada uno, cada ruta que toca y si alcanza algo remoto. Nunca ejecuta la línea, nunca lee un
archivo que la línea nombra y nunca mira el disco: la línea, la carpeta desde la que se ejecuta y la carpeta home son
toda su entrada.

- Comillas y sustituciones: simples, dobles, `$'...'` y barras invertidas; los comandos de `$(...)`, comillas
  invertidas, `<(...)` y `>(...)` se leen como comandos propios.
- Redirecciones, here-documents (se lee su cuerpo; un delimitador sin comillas ejecuta las sustituciones del cuerpo) y
  here-strings, cuyo texto no es una ruta.
- Asignaciones antes de un comando (su entorno) o solas (las variables de la línea).
- Comandos envueltos: `env`, `sudo`, `timeout`, `xargs`, `uv run`... se quitan, así que el comando que ejecutan es el
  que se lee; `env -C` y `sudo -D` mueven su carpeta.
- Texto leído de nuevo como comando: `bash -c`, `eval`, `su -c`, `watch`, un shell alimentado con un here-document y un
  archivo que la línea escribe con un here-document y luego ejecuta. Un texto que no puede leer, o uno pasado por pipe a
  un shell, se informa como no leído.
- `cd`, `pushd` y `popd` mueven la carpeta de los comandos que les siguen; un `cd` dentro de `( )` o de un pipeline se
  queda ahí.
- Remoto: un comando que se ejecuta en otra máquina o en un contenedor (`ssh`, `docker exec`), o que alcanza un sistema
  remoto o actúa fuera de su carpeta por lo que es (`git push`, `git send-pack`, `git archive --remote`, `curl`, `npm
  publish`, una instalación global), entre ellos los programas propios de git ejecutados por su archivo
  (`git-send-pack`).

El juez de lugar de `./workbranch/` (`place.py`) carga este mismo archivo como módulo, su parser de líneas de comando
(`guard_bash`): `walk(line, cwd, shared)` y los helpers y constantes que enumera. Con este archivo en lugar del stand-in
`./workbranch/tests/standins/bash_guard.py`, pasan todos los escenarios de `./workbranch/`
(`bash ./workbranch/tests/test-real-components.sh`).

Cómo ejecutarlo: [./docs/guide/shell-line.md](../../../../../components/scripts/docs/guide/shell-line.md).

## Qué contiene

Su entrada, `./shell-line/shell-line.py`, la línea de comando que un llamador ejecuta por su ruta y el módulo que carga
el juez de lugar, y detrás un paquete de Python, `shell_line`, un módulo por responsabilidad ("Librerías"). Solo la
librería estándar. El paquete tiene una carpeta propia junto a la entrada, `./shell-line/shell_line/`: el nombre de la
carpeta del componente tiene un guion, que ningún nombre de paquete admite, así que la entrada pone su propia carpeta
en `sys.path` e importa `shell_line` desde allí.

| Archivo | Qué es |
| --- | --- |
| `./shell-line/shell-line.py` | La entrada: su uso (`--help`), la lectura de sus argumentos, el informe impreso como texto o JSON, los exit codes; cargada como módulo, responde con cada nombre público que tenía cuando era un solo archivo, cada uno desde el módulo que lo contiene ahora |
| `./shell-line/shell_line/` | Las librerías, un paquete de Python, cada módulo usable solo ("Librerías") |
| `./shell-line/test-shell-line.sh` | Sus pruebas: la línea de comando y el contrato del módulo, sobre líneas inventadas (`/srv/billing-api`) |

## Librerías

Cada módulo recibe como parámetros aquello sobre lo que trabaja (una línea, la carpeta desde la que se ejecuta, la
carpeta home que representa `~`, el dict `shared` de una lectura) e importa solo los módulos que están por encima de él
en esta tabla, nunca la entrada. Su docstring dice qué hace y cómo usarlo solo, con un ejemplo.

| Módulo | Qué hace | Funciones principales |
| --- | --- | --- |
| `contract` | Las constantes que reutiliza el juez de lugar: qué convierte una palabra en un texto, una URL, los caracteres de un patrón, el presupuesto de textos leídos de nuevo, los destinos que no son lugar, los wrappers que no puede seguir, los comandos que borran una carpeta entera, un archivo local de secretos | `TOKEN_SEPARATORS`, `URL`, `WILDCARDS`, `MAX_TEXTS`, `SAFE_TARGETS`, `UNCLEAR_WRAPPERS`, `WHOLE_CLONE`, `SECRET` |
| `grammar` | La gramática leída: los separadores y pipes, las redirecciones, las asignaciones, las palabras reservadas que abren y cierran un comando, los shells, los escapes de `$'...'` | `SEPARATORS`, `PIPES`, `REDIRECT`, `ASSIGNMENT`, `OPENERS`, `CLOSERS`, `SHELLS`, `WRITES`, `ANSI_C` |
| `operands` | Las palabras de un comando que no son opción, y la primera de ellas | `first_operand`, `plain_words` |
| `lexer` | Los tokens de un texto, como lo divide un shell: palabras sin sus comillas y con sus sustituciones leídas, separadores, redirecciones, here-documents con sus cuerpos, here-strings, los patrones de un `case` | `tokens`, `Word` |
| `commands` | Los comandos simples de una lista de tokens, en orden, con los subshells que los rodean; la definición de una función conserva su cuerpo | `split` |
| `wrappers` | Los wrappers y runners que se quitan antes de un comando (`env`, `sudo`, `timeout`, `xargs`, `uv run`...): sus opciones que llevan valor, mueven la carpeta o abren un archivo; la lectura de las opciones iniciales | `WRAPPERS`, `RUNNERS`, `_options` |
| `remote` | Si un comando se ejecuta en otra máquina o en un contenedor, o alcanza un sistema remoto o actúa fuera de su carpeta por lo que es, y por qué | `reach_reason`, `reaches_out`, `runs_elsewhere`, `git_reaches` |
| `walker` | Una lectura de una línea: una entrada por comando, en el orden en que se ejecutan, con su carpeta, redirecciones, entorno, variables y wrappers; los textos leídos de nuevo como comandos; los archivos que escribe la línea | `walk`, `shell_call`, `environment_home` |
| `stays` | Si una palabra, una ruta o la carpeta a la que lleva un `cd` se queda en un lugar, fuera de su `.git` (en cualquier capitalización) y de un archivo local de secretos; si un comando elimina ese `.git` | `word_stays`, `path_stays`, `resolve_folder`, `removes_git`, `in_git`, `inside` |
| `report` | El informe de una línea como datos (el JSON de la línea de comando) y como el texto que imprime; las palabras de un comando que pueden nombrar una ruta | `report`, `render`, `paths_of`, `describe` |

Para usar uno solo, pon `./shell-line/` en `sys.path` e importa el módulo: solo se cargan los módulos que necesita y
nada se ejecuta al importar. Ningún módulo ejecuta un comando ni lee un archivo; solo `stays` mira el disco, para
resolver enlaces (`os.path.realpath`), como necesita el juez de lugar:

```python
import sys

sys.path.insert(0, '/opt/scripts/shell-line')  # the folder that holds ./shell_line/
from shell_line.remote import reach_reason
from shell_line.report import render, report
from shell_line.stays import word_stays
from shell_line.walker import walk

shared = {'home': '/home/acme'}  # the folder ~ stands for; None: unknown
for entry in walk('cd src && git push origin HEAD > /tmp/out.txt', '/srv/billing-api', shared):
    print(entry['argv'], entry['folder'], reach_reason(entry['argv']))
print(word_stays('../secrets/.env', '/srv/billing-api/src', '/srv/billing-api', home=None))  # False
print(render(report('cat ~/.netrc', '/srv/billing-api', None)))
```

Una línea que no puede leer lanza `ValueError` en `walk`; `report` la convierte en `LINE: NOT READ`. Copiado a otra
parte, el componente es su carpeta: la entrada y `./shell_line/` juntos.

## Aún no cumplido

Lo que piden las reglas de [./docs/architecture.md](../../../../../components/scripts/docs/architecture.md) y
[./docs/components.md](../../../../../components/scripts/docs/components.md) y este componente todavía no hace:

- Cargado como módulo sin `home` en `shared` (o sin el argumento `home` en `word_stays` y `resolve_folder`), `~`
  representa el `HOME` del entorno. `./workbranch/place.py` siempre lo entrega (el `home` de su perfil, `None` cuando
  se desconoce); la línea de comando toma el home solo de `--home`.
- El juez de lugar lo carga como módulo, cuando las reglas piden que un componente use otro por su entrada con
  argumentos: el contrato de `guard_bash` en `./workbranch/` es el de un módulo. La línea de comando responde la misma
  lectura con argumentos, para cuando `./workbranch/` la llame así.
- Lo que no lee: un script en disco que la línea ejecuta (solo uno que la propia línea escribe con un here-document);
  texto que un comando construye al ejecutarse (`$(...)` en una ruta, una variable); el cuerpo de una función ejecutada
  después por su nombre (sus comandos se leen donde se define); un archivo que la línea reescribe con un comando que no
  es `cat` ni `tee` pierde su texto solo cuando un comando posterior lo nombra con la misma palabra, no mediante un
  patrón o una variable.
