<!-- source: components/scripts/docs/guide/README.md sha256:9c0609eceef3572ac078963b7e8a72d9344e0bd8a1aacc14e95a3709cb7d60f4 -->

# Guia

Como rodar cada script desta pasta: uma página por script, escrita ou atualizada por toda mudança que cria ou altera
esse script. Todo caminho escrito `./...` nestas páginas e nos READMEs é relativo a esta pasta,
`components/scripts/`. Quem os roda: [./README.md](../../README.md).

- [./docs/guide/change-control.md](../../../../../../components/scripts/docs/guide/change-control.md): `./change-control/change-control.py`, o que uma mudança precisa.
- [./docs/guide/execution-flow.md](../../../../../../components/scripts/docs/guide/execution-flow.md): `./execution-flow/execution-flow.py`, o próximo passo de uma skill.
- [./docs/guide/flow.md](../../../../../../components/scripts/docs/guide/flow.md): `./flow/flow.py`, o programa do git flow, a partir de uma tabela.
- [./docs/guide/flow-verdict.md](../../../../../../components/scripts/docs/guide/flow-verdict.md): `./flow-verdict/flow-verdict.py`, o veredito do fluxo sobre uma linha de
  comando git.
- [./docs/guide/workbranch.md](../../../../../../components/scripts/docs/guide/workbranch.md): `./workbranch/workbranch.py`, uma branch de trabalho: open, status, run, push,
  leave (os checks de um intervalo), close (retido: uma branch que a base recebeu por squash), discard, start over, os
  commits de transição dos pedidos e os passos de um pedido.
- [./docs/guide/session-env.md](../../../../../../components/scripts/docs/guide/session-env.md): `./session-env/session-env.py`, um facade do git em primeiro no `PATH` de uma sessão.
- [./docs/guide/run-record.md](../../../../../../components/scripts/docs/guide/run-record.md): `./run-record/run-record.py`, o registro de execução de um caminho.
- [./docs/guide/publication.md](../../../../../../components/scripts/docs/guide/publication.md): `./publication/publication.py`, a publicação de um git flow.
- [./docs/guide/shell-line.md](../../../../../../components/scripts/docs/guide/shell-line.md): `./shell-line/shell-line.py`, os caminhos que uma linha de shell toca e o que ela
  alcança remotamente.
- [./docs/guide/index.md](../../../../../../components/scripts/docs/guide/index.md): `./index/index.py`, o índice de pedidos e planos, e a sua biblioteca de merge driver.
- [./docs/guide/aiwp-cmds.md](../../../../../../components/scripts/docs/guide/aiwp-cmds.md): `./aiwp-cmds/aiwp-cmds.sh`, o comando de branch de trabalho sobre estes scripts, um
  perfil por chamador.
- [./docs/guide/repo-marks.md](../../../../../../components/scripts/docs/guide/repo-marks.md): `./repo-marks/repo-marks.py`, pontos de retorno de uma pasta de repositórios git,
  guardados pelo git, e o padrão de um teste construído sobre eles.
