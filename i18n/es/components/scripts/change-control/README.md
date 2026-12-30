<!-- source: components/scripts/change-control/README.md sha256:18ae3e061adfff35ea61ff74af86f41411ed6aa0531f37558cc6b9a4e99bbf0e -->

# change-control

A partir del diff de un cambio en un repositorio git, y solo de él, dice siempre de la misma forma qué necesita el
cambio. Un llamador que lo adopta actúa según lo que dice, no según su propio criterio de lo que necesita el cambio.

- Nombra el tipo de cada archivo cambiado y los checks de ese tipo (Markdown, código fuente, configuración y los tipos
  que nadie listó).
- Decide qué pruebas se ejecutan, cada una con su porqué, y dice WRITE A TEST para un fuente cambiado que ninguna
  prueba cubre.
- Encuentra dónde se usa cada adición o cambio: sus dependientes (secciones citadas, puntos de llamada, importadores,
  lectores).
- Encuentra lo que el cambio rompió: una referencia a una ruta, sección u opción borrada o renombrada.
- Encuentra los conflictos a leer de una regla nueva o cambiada (las otras reglas sobre el mismo tema) y de un script
  nuevo o cambiado (los otros scripts con el mismo nombre o que definen una función que él añade).
- Se ejecuta antes de cualquier prueba de un cambio; antes del commit, cuando algo cambió desde la última prueba (un
  cambio sobre el que no corrió ninguna prueba); y una vez antes de un merge, contra la rama base, para todo el trabajo
  de la rama, otra vez después de resolver un conflicto de merge. Cuando las pruebas de un cambio y el build pasan, ese
  cambio se commitea de inmediato, para que el siguiente trabajo parta de un estado verde commiteado.
- Cada prueba que nombra se ejecuta sola, como una ejecución parcial de los archivos que devuelve; nada de lo que dice
  convierte una suite entera en la única prueba válida.

Cómo ejecutarlo: [./docs/guide/change-control.md](../../../../../components/scripts/docs/guide/change-control.md).

## Qué contiene

Su entrada, `./change-control/change-control.py`, la línea de comando que un llamador ejecuta por su ruta, y detrás un
paquete de Python, `change_control`, un módulo por responsabilidad ("Librerías"). Solo la librería estándar. El paquete
tiene una carpeta propia junto a la entrada, `./change-control/change_control/`: el nombre de la carpeta del componente
tiene un guion, que ningún nombre de paquete admite, así que la entrada pone su propia carpeta en `sys.path` e importa
`change_control` desde allí.

| Archivo | Qué es |
| --- | --- |
| `./change-control/change-control.py` | La entrada: su uso (`--help`), la lectura de sus argumentos, el informe impreso como texto o JSON, los exit codes |
| `./change-control/change_control/` | Las librerías, un paquete de Python, cada módulo usable solo ("Librerías") |
| `./change-control/test-change-control.sh` | Sus pruebas: escenarios en repositorios desechables (`acme`, `billing-api`) |

## Librerías

Cada módulo recibe como parámetros aquello sobre lo que trabaja (un repositorio, un `tree.Tree`, los cambios que lee
`changes.read_changes()`, un dict de config, las opciones de una ejecución como un namespace con los nombres de la línea
de comando) e importa solo los módulos que están por encima de él en esta tabla, nunca la entrada. Su docstring dice qué
hace y cómo usarlo solo, con un ejemplo.

| Módulo | Qué hace | Funciones principales |
| --- | --- | --- |
| `common` | La parada ante un error (`change-control: <message>`, exit 2) y las llamadas a git | `die`, `git` |
| `patterns` | Las expresiones regulares de lo que nombra una línea: opciones, nombres de archivo, títulos entre comillas, code spans, negaciones, pasos | `OPTION`, `FILE_TOKEN`, `QUOTED`, `CODE_SPAN`, `NEGATION`, `STEPS` |
| `kinds` | El tipo de una ruta (por su nombre, extensión y shebang) y sus roles: prueba, fixture, instrucciones, manifiesto, ci, historial | `kind_of`, `roles_of`, `CODE_KINDS`, `CONFIG_KINDS`, `TEST_NAME` |
| `tree` | Un lado de un cambio: el árbol de trabajo, o el árbol de un commit leído de los objetos git sin checkout | `Tree` (`files`, `has`, `has_dir`, `read`, `grep`) |
| `code_lines` | Qué son las líneas de un texto de shell o Python: prosa o código, las condiciones bajo las que se ejecutan, las opciones y funciones de las que tratan | `prose_lines`, `enclosing_conditions`, `accepted_options`, `definitions`, `enclosing_functions`, `option_refs` |
| `changes` | Los cambios de un diff (árbol de trabajo, merge base o un commit), cada uno con sus textos, líneas cambiadas y palabras cambiadas | `read_changes`, `Change`, `parse_raw`, `parse_patch`, `word_changes` |
| `markdown` | La estructura de un texto Markdown: títulos, las secciones que contienen una línea, pasos, anclas | `headings`, `chain`, `section_names`, `step_of`, `slug` |
| `references` | Rutas y las referencias a ellas: el nombre con el que se cita un archivo, un nombre como palabra completa, una cita resuelta | `unique_suffix`, `boundary`, `resolve`, `windows`, `writes_over` |
| `checks` | Los checks ejecutados sobre un archivo cambiado (marcadores de conflicto, JSON, TOML, Python, shell, enlaces Markdown) y el comando de lint de cada tipo | `builtin_checks`, `markdown_links`, `lint_commands` |
| `runners` | El comando que ejecuta un archivo de prueba, y el runner propio de un paquete para sus pruebas de Python | `test_command`, `runner_of`, `stem_key` |
| `selection` | Las pruebas que necesita un cambio, cada una con su porqué; un fuente que ninguna prueba cubre; los cambios que no necesitan ninguna | `select_tests`, sus pasos `change_tests`, `naming_lines`, `naming_tests`, `config_tests`, `merge_only_runs`, `not_run` |
| `mentions` | Dónde se nombra una ruta, las rutas que nunca se listan, las referencias a una ruta borrada o renombrada que ya no resuelven | `mentions`, `excluded`, `history`, `gone_dependents` |
| `markdown_dependents` | Quién cita una sección o un paso cambiado de un archivo Markdown, quién lo importa entero | `markdown_dependents` |
| `interface` | Qué tocó el cambio de un archivo de código, como lo ven quienes lo llaman: opciones, funciones y alcance | `interface` |
| `code_dependents` | El código que ejecuta o importa un archivo de código cambiado, las llamadas a una función cambiada, los documentos que usan sus opciones | `code_dependents`, `go_import_path` |
| `config_dependents` | El código que lee un archivo de configuración cambiado, y sus claves añadidas, eliminadas o cambiadas | `config_dependents`, `changed_keys`, `parse_config` |
| `conflicts` | Los conflictos a leer de una regla o un script nuevo o cambiado: los candidatos por tema, nombre y función | `conflicts`, `rule_conflicts`, `script_conflicts`, `rule_subjects` |
| `analysis` | Todo lo que contiene el informe, como datos simples: lo que imprime el comando | `analyse` |
| `report` | El informe como texto, en un orden fijo, cada sección un paso propio | `render`, `changes_lines`, `checks_lines`, `tests_lines`, `dependents_lines`, `broken_lines`, `closing_lines` |

Para usar uno solo, pon `./change-control/` en `sys.path` e importa el módulo: solo se cargan los módulos que necesita,
y nada se ejecuta al importar. Una función lee git como lo hace bajo la entrada, y no escribe nada:

```python
import sys
from argparse import Namespace

sys.path.insert(0, '/opt/scripts/change-control')  # the folder that holds ./change_control/
from change_control.analysis import analyse
from change_control.changes import read_changes
from change_control.conflicts import conflicts
from change_control.report import tests_lines

repo = '/srv/acme'  # the top folder of the repository
label, old, new, changes = read_changes(repo, Namespace(commit=None, base='origin/main'), {})
for change in changes:
    found = conflicts(change, new, {}, []) if change.status != 'D' else None
    if found:
        print(change.path, len(found['rows']), 'conflicts to read')
report = analyse(repo, Namespace(commit=None, base='origin/main', exclude=None), {})
print('\n'.join(tests_lines(report)))
```

Un módulo que llama a git detiene el proceso con exit `2` ante un fallo de git, como hace la entrada (`common.die`, un
`SystemExit` que el llamador puede capturar). Copiado a otra parte, el componente es su carpeta: la entrada y
`./change_control/` juntos.

## Sus requisitos

Los requisitos para los que se construyó, cada uno comprobado contra el código y sus pruebas.

1. Un bloqueo lógico: quien actúa sobre un cambio actúa según lo que dice, no según su propio criterio. Cumplido:
   `NOTHING ELSE`.
2. El tipo de cada cambio y los checks de la plataforma que corren sobre él: Markdown, código fuente, configuración y
   los tipos que nadie listó. Cumplido: `CHANGES` (tipo y roles), `CHECKS` (los checks que ejecuta, el comando de lint
   de cada tipo, `checks` de `--config`).
3. Qué pruebas se ejecutan, devueltas como instrucciones. Cumplido: `TESTS`, cada una con su porqué, `WRITE A TEST`, el
   runner propio del paquete.
4. Dónde se usa cada adición o cambio: sus dependientes. Cumplido: `DEPENDENTS`.
5. Una regla nueva o cambiada: sus conflictos con las otras reglas; un script nuevo o cambiado: lo mismo. Cumplido en
   parte: los conflictos a leer al final de `DEPENDENTS`, los candidatos hallados por tema, nombre y función ("Aún no
   cumplido").
6. Determinista y preciso, para que un modelo no olvide nada ni pruebe más de lo que necesita. Cumplido: salida
   ordenada sin reloj ni entorno; el escenario `deterministic`.
7. Se ejecuta durante el trabajo, antes de cualquier prueba y antes de un commit de lo que ninguna prueba recorrió, y
   dice qué probar. Cumplido: el modo predeterminado, el árbol de trabajo contra `HEAD`; los momentos se indican en su
   `--help` y al final de su informe.
8. En un merge se ejecuta primero, una vez, contra la rama base, y de nuevo después de resolver un conflicto. Cumplido:
   `--base <ref>` y el check de marcadores de conflicto.
9. La inteligencia determinista de cada sesión, como un IDE. Cumplido como un programa que cualquier sesión llama con
   una línea; nada en esta carpeta lo conecta a una sesión.
10. Construido solo, como un programa externo independiente de cualquier workspace, probado cruzando cambios reales de
    un repositorio, como un único script. Cumplido: una entrada que el llamador ejecuta por su ruta, solo la librería
    estándar, su lógica en el paquete de al lado, librerías pequeñas cada una usable sola ("Librerías"); no cumplido: la
    prueba sobre cambios reales no está registrada en esta carpeta ("Aún no cumplido").
11. A los agentes se les indica llamarlo con una línea corta. No cumplido aquí: ninguna regla del repositorio que
    contiene esta carpeta le dice a un agente que lo llame.

## Aún no cumplido

Lo que piden las reglas de [./docs/architecture.md](../../../../../components/scripts/docs/architecture.md) y
[./docs/components.md](../../../../../components/scripts/docs/components.md) y sus requisitos, y este componente todavía
no hace:

- Requisito 5: encuentra los candidatos a conflicto, no el conflicto en sí. Dos reglas sobre el mismo tema se listan,
  con una marca cuando una línea niega y la otra no; si se contradicen lo lee una persona o un agente. Los conflictos de
  un script son solo los de un nombre de archivo y de una función de nivel superior que añade.
- Requisito 10: su prueba sobre commits reales de un repositorio (`--commit <rev>` a lo largo de un rango de un
  historial real, cada informe comprobado) no está registrada en esta carpeta.
