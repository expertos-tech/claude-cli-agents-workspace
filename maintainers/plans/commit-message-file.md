# O arquivo da mensagem de commit num clone de trabalho

Status: draft (2026-12-05). Criticality: high.

## Contexto

- O `/caw-commit` (`.claude/skills/caw-commit/SKILL.md`, "CAW rules") manda, num clone de trabalho, gravar a mensagem
  em `.git/CAW_COMMIT_MSG` e commitar com
  `bash tests/caw-work.sh run <work> -- git commit -F .git/CAW_COMMIT_MSG -- <paths>`.
- O `tests/caw-work.sh run` recusa qualquer argumento que aponte para dentro da pasta git do clone:
  `refused: nothing was run: .git/CAW_COMMIT_MSG: a path in the clone's git dir (.git, its hooks and config)`.
- As duas regras entraram no mesmo dia (2026-11-18): o skill em `ea2e1aa`, a recusa em `554dc53`. Desde então, todo
  commit feito pelo procedimento do skill num clone falha na primeira tentativa.
- Na sessão de 2026-12-05 o contorno foi gravar a mensagem em `tmp/caw-commit-msg` dentro do clone (`/tmp/` é
  ignorado pelo git) e passar `-F tmp/caw-commit-msg`. Funcionou, com push pelos hooks do clone.
- A mensagem da tentativa recusada ficou em `.git/CAW_COMMIT_MSG` daquele clone.

## Instruções

- Fazer o skill e o script concordarem sobre onde fica o arquivo da mensagem de commit num clone.
- Conferir se outro skill ou rule de `.claude/` aponta para o mesmo caminho.
- Cobrir o caso com um teste, para que os dois não voltem a divergir.

## Orientação final

1. Avalie esta proposta antes de agir sobre ela.
2. Pergunte quando houver dúvida.
3. Pesquise as boas práticas na web só com termos genéricos: nunca o nome de uma empresa, cliente ou projeto, um
   caminho ou uma URL interna numa busca.
4. Não se prenda só a este texto: evolua a ideia e proponha melhorias.
5. As lacunas encontradas:
   - Corrigir o skill (mensagem em `tmp/` do clone) ou o script (aceitar um arquivo de mensagem dentro de `.git/`)?
     A recusa de `.git/` protege os hooks e a config do clone.
   - Um nome fixo (`tmp/caw-commit-msg`) ou um arquivo por commit? E quem o apaga depois?
   - O teste fica no `tests/test-caw-work.sh` (o `run` aceita o caminho que o skill ensina) ou no `caw-layers`
     (o caminho escrito no skill passa pela regra do script)?
   - O produto tem o mesmo problema (`/commit` com `aiwp-cmds.sh run` num clone)?
