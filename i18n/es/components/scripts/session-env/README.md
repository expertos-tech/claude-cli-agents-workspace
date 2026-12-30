<!-- source: components/scripts/session-env/README.md sha256:941710a4cc44b6304b21ad6b5d62420c88ec3b4816867c29eb7684be0e65c81b -->

# session-env

El entorno de la sesión: pone un facade de git primero en el `PATH` de una sesión de un agente de IA, de modo que todo
`git` que ejecuta la sesión pasa por el facade. Un facade de git es una carpeta con un ejecutable llamado `git`, un
wrapper que hace las veces de git; tanto el facade como el archivo de entorno de la sesión llegan como entrada.

- Añade una línea, `export PATH=<facade>:"$PATH"`, al archivo de entorno que la sesión carga antes de cada comando.
- Una vez por archivo de entorno: un archivo que ya tiene la línea se deja como está.
- Si falta el facade (sin carpeta, o sin un `git` ejecutable en ella), no escribe nada y lo dice.
- Nunca cambia el perfil del shell de la máquina: escribe solo el archivo que recibe, y rechaza uno nombrado como
  perfil de shell (`.bashrc`, `.profile`, `.zshrc`...).

Su consulta (`query`) responde dos preguntas a un llamador que nombra sus variables, y no escribe nada:

- ¿Hay una sesión en ejecución? Con `--env <VAR>`, la variable definida y no vacía significa que sí; si no, se ejecuta
  el programa de `--program <argv>`, y solo su exit `1` significa que no hay sesión: cualquier otro exit, o un programa
  que no puede ejecutarse, significa que hay una sesión. Exit `0` en ejecución, `1` sin sesión, `2` un error de uso.
- El id de la sesión: el valor de la variable que nombra `--id-env <VAR>`, impreso solo cuando coincide con
  `[A-Za-z0-9][A-Za-z0-9._-]{0,127}`; si no, exit `1` con el motivo.
- No lee ninguna variable salvo las que se le nombran.

Cómo ejecutarlo: [./docs/guide/session-env.md](../../../../../components/scripts/docs/guide/session-env.md).

## Qué contiene

| Archivo | Qué es |
| --- | --- |
| `./session-env/session-env.py` | La entrada: un archivo, solo la librería estándar |
| `./session-env/test-session-env.sh` | Sus pruebas: escenarios en carpetas desechables (un facade `acme`), y de la consulta con variables inventadas (`ACME_*`) |

## Aún no cumplido

Nada: cumple las reglas de [./docs/architecture.md](../../../../../components/scripts/docs/architecture.md) y
[./docs/components.md](../../../../../components/scripts/docs/components.md).
