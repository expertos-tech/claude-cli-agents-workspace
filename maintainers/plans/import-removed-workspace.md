# `/import-workspace` a partir da pasta de um workspace removido

Status: draft (2026-12-06). Criticality: low.

## Contexto

- Surgiu das decisões do plano `maintainers/plans/aiwp-remove.md`: o `aiwp remove` apaga o núcleo do workspace, mas
  deixa a pasta com os dados da pessoa (`projects/`, `custom/`, `pre-remove/logs/`, `pre-remove/history/`) e um
  `README.md` que diz o que foi feito.
- O `aiwp new` só instala numa pasta vazia ou que não existe, e continua assim: reinstalar sobre a pasta removida
  ficou fora do `aiwp remove`.
- O `/import-workspace` (`workspace/rules/skills/import-workspace/`, plano `maintainers/plans/import-workspace.md`)
  já traz o trabalho de um workspace antigo (repositórios, worktrees, clones de trabalho, backlog) para um workspace
  novo, sem as regras dele.

## Instruções

- O `/import-workspace` passa a entender a pasta de um workspace removido como origem e traz o que está nela para um
  workspace novo.

## Orientação final

1. Avalie esta proposta antes de agir sobre ela.
2. Pergunte quando houver dúvida.
3. Pesquise as boas práticas na web só com termos genéricos: nunca o nome de uma empresa, cliente ou projeto, um
   caminho ou uma URL interna numa busca.
4. Não se prenda só a este texto: evolua a ideia e proponha melhorias.
5. As lacunas encontradas:
   - Como o `/import-workspace` reconhece uma pasta removida (o `README.md` do remove, o `pre-remove/remove.log`)?
   - O `custom/` da pasta removida vira o `custom/` do workspace novo, ou é trazido como os outros dados?
   - O que fazer com `pre-remove/logs/` e `pre-remove/history/`: trazer, ou deixar na pasta removida?
   - Depois de importar, a pasta removida é deixada como está, ou o import sugere apagá-la?
   - Depende do `aiwp-remove-v2.md` estar no `developer`.
