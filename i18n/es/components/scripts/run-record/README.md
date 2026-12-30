<!-- source: components/scripts/run-record/README.md sha256:c1d870e780d65d347f1310e5ea2ca8ace4feb6d16b37a66855115eb7e51a5c76 -->

# run-record

El registro de ejecución de una ruta: ejecuta cada comando que recibe en la ruta, con su salida y su exit code tal cual,
registra el comando con su resultado bajo una raíz y marca la ruta como registrada. Quien necesita saber qué se
ejecutó en una ruta, y cómo terminó, lee su registro en lugar de confiar en lo que se dijo.

- `init` marca la ruta como registrada: el marcador `<path>/.work-branch-hash`, fuera de git, y el inicio de su
  registro con la base de la ruta.
- `run` ejecuta un comando en la ruta y añade un paso a su registro: el comando, su exit code, su nivel, clase y
  script, y el commit y el estado dirty de la ruta antes de ejecutarse.
- Responde al contrato del programa `run_record` que recibe `./workbranch/`
  ([./docs/guide/workbranch.md](../../../../../components/scripts/docs/guide/workbranch.md) "External programs"), así
  que `./workbranch/` puede recibirlo en lugar de su stand-in, `./workbranch/tests/standins/run_record.py`.

Cómo ejecutarlo: [./docs/guide/run-record.md](../../../../../components/scripts/docs/guide/run-record.md).

## Qué contiene

| Archivo | Qué es |
| --- | --- |
| `./run-record/run-record.py` | La entrada: un archivo, solo la librería estándar |
| `./run-record/test-run-record.sh` | Sus pruebas: escenarios en repositorios desechables (`billing-api`), y las mismas llamadas sobre el stand-in de `./workbranch/`, respondidas igual |

## Aún no cumplido

Lo que piden las reglas de [./docs/architecture.md](../../../../../components/scripts/docs/architecture.md) y
[./docs/components.md](../../../../../components/scripts/docs/components.md) y este componente todavía no hace:

- `run` sale con el exit code del propio comando, como pide su contrato: un `1` o un `2` ahí es del comando, no un
  rechazo ni un error de uso del script. Solo un error de uso detectado antes de ejecutar el comando es con seguridad su
  propio `2`.
- Su lock (`fcntl`) existe solo en Linux y macOS.
- El último escenario de sus pruebas lee el stand-in de `./workbranch/` por su ruta; copiado sin él, ese escenario se
  omite.
