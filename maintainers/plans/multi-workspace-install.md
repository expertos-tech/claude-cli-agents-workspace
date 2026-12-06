# Instalação multi-workspace e desinstalação do `aiwp`

Status: draft (2026-12-06). Criticality: low.

## Contexto

- Surgiu das decisões do plano `maintainers/plans/aiwp-remove.md`: o `aiwp remove` remove um workspace só, e a
  desinstalação ficou fora dele.
- A mesma máquina pode ter vários workspaces instalados, registrados na lista de instalados da pasta de dados do
  `aiwp`.
- Hoje não existe desinstalação do `aiwp`. À mão sobram o link `~/.local/bin/aiwp`, a pasta de dados (a versão
  instalada e a lista de instalados), a linha do `PATH` que a pessoa tenha posto no `~/.bashrc` ou `~/.zshrc` e os
  pools de endereço que o `install.sh` grava no `/etc/docker/daemon.json`.
- O plano `maintainers/plans/tools-hub.md` prevê um `uninstall` por sistema, que remove só os itens de menu e o
  serviço que o instalador do hub marcou como seus.

## Instruções

São hipóteses, a evoluir em planos próprios; nada aqui está decidido.

1. Melhorar o `install.sh` para ele entender que é multi-workspace: a mesma máquina pode ter vários workspaces.
2. Um uninstall que tira o controle do `aiwp` da máquina inteira, limpando as regras dele em todos os workspaces
   instalados.

## Orientação final

1. Avalie esta proposta antes de agir sobre ela.
2. Pergunte quando houver dúvida.
3. Pesquise as boas práticas na web só com termos genéricos: nunca o nome de uma empresa, cliente ou projeto, um
   caminho ou uma URL interna numa busca.
4. Não se prenda só a este texto: evolua a ideia e proponha melhorias.
5. As lacunas encontradas:
   - O que o `install.sh` faz hoje que supõe um workspace só, e o que muda para vários?
   - O uninstall apaga os workspaces, exige que todos já tenham sido removidos com o `aiwp remove`, ou deixa as pastas
     e só limpa as regras do `aiwp` nelas? O que são essas regras (hooks, `.claude/`, o núcleo somente leitura)?
   - Os pools de endereço do Docker: o uninstall os desfaz (reinicia o Docker e pode afetar outros projetos) ou só
     avisa que ficaram?
   - Como fica a relação com o `uninstall` do `tools-hub`?
