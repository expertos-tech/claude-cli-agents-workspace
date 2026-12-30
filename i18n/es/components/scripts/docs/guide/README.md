<!-- source: components/scripts/docs/guide/README.md sha256:9c0609eceef3572ac078963b7e8a72d9344e0bd8a1aacc14e95a3709cb7d60f4 -->

# Guía

Cómo ejecutar cada script de esta carpeta: una página por script, escrita o actualizada por cada cambio que crea o
modifica ese script. Toda ruta escrita `./...` en estas páginas y en los READMEs es relativa a esta carpeta,
`components/scripts/`. Quién los ejecuta: [./README.md](../../README.md).

- [./docs/guide/change-control.md](../../../../../../components/scripts/docs/guide/change-control.md): `./change-control/change-control.py`, qué necesita un cambio.
- [./docs/guide/execution-flow.md](../../../../../../components/scripts/docs/guide/execution-flow.md): `./execution-flow/execution-flow.py`, el siguiente paso de una skill.
- [./docs/guide/flow.md](../../../../../../components/scripts/docs/guide/flow.md): `./flow/flow.py`, el programa del git flow, a partir de una tabla.
- [./docs/guide/flow-verdict.md](../../../../../../components/scripts/docs/guide/flow-verdict.md): `./flow-verdict/flow-verdict.py`, el veredicto del flujo sobre una línea de
  comando git.
- [./docs/guide/workbranch.md](../../../../../../components/scripts/docs/guide/workbranch.md): `./workbranch/workbranch.py`, una rama de trabajo: open, status, run, push,
  leave (los checks de un rango), close (retenido: una rama que la base tomó por squash), discard, start over, los
  commits de transición de los pedidos y los pasos de un pedido.
- [./docs/guide/session-env.md](../../../../../../components/scripts/docs/guide/session-env.md): `./session-env/session-env.py`, un facade de git primero en el `PATH` de una sesión.
- [./docs/guide/run-record.md](../../../../../../components/scripts/docs/guide/run-record.md): `./run-record/run-record.py`, el registro de ejecución de una ruta.
- [./docs/guide/publication.md](../../../../../../components/scripts/docs/guide/publication.md): `./publication/publication.py`, la publicación de un git flow.
- [./docs/guide/shell-line.md](../../../../../../components/scripts/docs/guide/shell-line.md): `./shell-line/shell-line.py`, las rutas que toca una línea de shell y lo que
  alcanza de forma remota.
- [./docs/guide/index.md](../../../../../../components/scripts/docs/guide/index.md): `./index/index.py`, el índice de pedidos y planes, y su librería de merge driver.
- [./docs/guide/aiwp-cmds.md](../../../../../../components/scripts/docs/guide/aiwp-cmds.md): `./aiwp-cmds/aiwp-cmds.sh`, el comando de rama de trabajo sobre estos scripts, un
  perfil por llamador.
- [./docs/guide/repo-marks.md](../../../../../../components/scripts/docs/guide/repo-marks.md): `./repo-marks/repo-marks.py`, puntos de retorno de una carpeta de repositorios git,
  guardados por git, y el patrón de una prueba construida sobre ellos.
