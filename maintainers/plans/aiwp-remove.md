# Remover um workspace instalado e desinstalar o `aiwp`

Status: draft (2026-12-05). Criticality: medium.

## Contexto

- Hoje não existe comando de desinstalação. Os comandos do `aiwp` são `new`, `list`, `forget`, `update`, `rollback`,
  `repair`, `check` e `version`.
- O núcleo de um workspace instalado fica em 555/444, então um `rm -rf` simples falha. O README e o
  `docs/usage.md` mandam rodar `chmod -R u+w <pasta> && rm -rf <pasta>` e depois `aiwp forget <pasta>`, num terminal
  fora do Claude Code, depois de dar push no `custom/` e nos projetos. É um passo manual e sem checagem, que pode
  apagar trabalho sem push.
- O request `maintainers/requests/aiwp-remove.md` (pendente, rodada 2) desenha o `aiwp remove <pasta>`: confere o que
  se perderia, pergunta, libera a permissão só daquele workspace, apaga a pasta e a tira da lista de instalados. A
  decisão "se vale construir" ainda está aberta. Ele nasceu dos pontos abertos da etapa do instalador e do pedido do
  owner de que as ferramentas "saibam lidar" com o núcleo em 555.
- O uso real (2026-12-05) mostrou três lacunas desse desenho:
  - **Docker do workspace:** um workspace de teste deixado de lado ainda tinha o grupo do compose rodando 2 semanas
    depois, com o volume do banco. Apagar a pasta deixa containers, volumes e redes para trás.
  - **Pasta sem permissão de leitura** dentro do workspace: quebra a checagem do que se perderia e a remoção.
  - **Desinstalar o próprio `aiwp`** não existe nem como ideia. À mão: o link `~/.local/bin/aiwp`; a pasta de dados
    com a versão instalada e a lista de instalados (`~/.local/share/claude-cli-agents-workspace` no Linux e no WSL,
    outro lugar no macOS); a linha do `PATH` no `~/.bashrc` ou `~/.zshrc`, se a pessoa a adicionou (o `install.sh`
    só a mostra); os pools de endereço que o `install.sh` gravou no `/etc/docker/daemon.json`.
- O plano `maintainers/plans/tools-hub.md` já prevê um `uninstall` por sistema, que remove só o que o instalador do
  hub marcou como seu (os itens de menu e o serviço).

## Instruções

### Remover um workspace (`aiwp remove <pasta>`)

- Partir do desenho do request `aiwp-remove.md`: só age numa pasta que é um workspace (tem `.aiwp/manifest.json`) ou
  que está na lista de instalados; resolve links antes de decidir; nunca dentro de uma sessão do Claude Code
  (`aiwp` recusa e o `guard-bash` nega).
- Antes de apagar, listar o que se perderia, só lendo: `custom/` e cada repositório de `projects/` e clone de
  `tmp/work/` com mudanças sem commit, commits ou branches sem push, sem remoto; um processo `claude` rodando na pasta.
- Confirmação: sem nada em risco, um `[y/N]`; com algo em risco, digitar o nome da pasta; sem terminal, recusa sem
  `--yes`, e com algo em risco recusa também sem `--force`.
- Apagar: liberar a escrita só dentro daquela pasta, apagar, tirar da lista. Uma falha no meio deixa uma mensagem
  clara com o que sobrou.
- Nunca tocar na pasta de dados, no comando `aiwp` nem em outros workspaces.
- README, `docs/usage.md` e traduções trocam a linha manual pelo comando.

### Docker do workspace

- Incluir na lista do que se perderia os grupos do compose, os volumes e as redes do workspace.
- Oferecer derrubá-los antes de apagar a pasta, com os volumes só numa confirmação separada.

### Pasta sem permissão de leitura

- Nomear a pasta que não dá para ler e dizer como liberá-la, em vez de falhar no meio em silêncio.

### Desinstalar o `aiwp`

- Registrar o passo a passo manual de hoje (link, pasta de dados, linha do `PATH`, pools do Docker).
- O request sugere "agora não" para um `aiwp uninstall`, deixando-o para quando o `tools-hub` criar os itens de menu.

### Evoluir a ideia

- O owner pediu para evoluir o desenho a partir do request, não só copiá-lo.

## Orientação final

1. Avalie esta proposta antes de agir sobre ela.
2. Pergunte quando houver dúvida.
3. Pesquise as boas práticas na web só com termos genéricos: nunca o nome de uma empresa, cliente ou projeto, um
   caminho ou uma URL interna numa busca.
4. Não se prenda só a este texto: evolua a ideia e proponha melhorias.
5. As lacunas encontradas:
   - Vale construir o `aiwp remove`, ou basta documentar melhor a linha manual (decisão 1 do request)?
   - Como achar o Docker de um workspace: pelo label `com.docker.compose.project`, pelo diretório de trabalho do
     compose, ou por um registro que o próprio workspace grava ao subir uma ferramenta?
   - Derrubar o Docker é parte do `aiwp remove` ou um comando à parte (por exemplo `aiwp stop <pasta>`), útil também
     para um workspace que fica instalado mas parado?
   - Os volumes do banco: apagar, manter, ou oferecer um backup antes?
   - Qual era a pasta sem permissão de leitura no caso real (dados de uma ferramenta gravados por um container com
     outro usuário?) e o `aiwp` pode liberá-la sem `sudo`?
   - O `aiwp uninstall` entra agora, ou espera o `tools-hub` (decisão 2 do request)? E, quando entrar, ele só aceita
     rodar com a lista de instalados vazia, ou remove os workspaces junto?
   - Os pools de endereço do Docker: o uninstall os desfaz (reinicia o Docker e pode afetar outros projetos) ou só
     avisa que ficaram?
   - Manter o `custom/` a pedido (`--keep-custom`, decisão 3 do request), ou basta a lista do que está em risco?
   - Um aviso de workspaces esquecidos (parados há semanas, com Docker rodando) no `aiwp list` ou no `aiwp check`
     resolveria o caso real antes da remoção?
   - Este plano substitui o desenho do request `aiwp-remove.md` (reescrito pelo `/caw-new-request`) ou o complementa?
