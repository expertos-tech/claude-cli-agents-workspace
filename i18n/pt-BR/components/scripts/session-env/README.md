<!-- source: components/scripts/session-env/README.md sha256:941710a4cc44b6304b21ad6b5d62420c88ec3b4816867c29eb7684be0e65c81b -->

# session-env

O ambiente da sessão: ele põe um facade do git em primeiro no `PATH` de uma sessão de um agente de IA, de modo que todo
`git` que a sessão roda passa pelo facade. Um facade do git é uma pasta com um executável chamado `git`, um wrapper que
faz as vezes do git; o facade e o arquivo de ambiente da sessão vêm como entrada.

- Ele acrescenta uma linha, `export PATH=<facade>:"$PATH"`, ao arquivo de ambiente que a sessão carrega antes de cada
  comando.
- Uma vez por arquivo de ambiente: um arquivo que já tem a linha é deixado como está.
- Sem o facade (sem pasta, ou sem um `git` executável nela), ele não escreve nada e avisa.
- Ele nunca muda o perfil do shell da máquina: escreve só o arquivo que recebe, e recusa um nomeado como perfil de
  shell (`.bashrc`, `.profile`, `.zshrc`...).

A sua consulta (`query`) responde a duas perguntas para um chamador que nomeia as suas variáveis, e não escreve nada:

- Há uma sessão rodando? Com `--env <VAR>`, a variável definida e não vazia significa que sim; senão o programa de
  `--program <argv>` roda, e só o exit `1` dele significa que não há sessão: qualquer outro exit, ou um programa que
  não consegue rodar, significa que há sessão. Exit `0` rodando, `1` sem sessão, `2` um erro de uso.
- O id da sessão: o valor da variável que `--id-env <VAR>` nomeia, impresso só quando casa com
  `[A-Za-z0-9][A-Za-z0-9._-]{0,127}`; caso contrário, exit `1` com o motivo.
- Ele não lê nenhuma variável além das que lhe são nomeadas.

Como rodar: [./docs/guide/session-env.md](../../../../../components/scripts/docs/guide/session-env.md).

## O que contém

| Arquivo | O que é |
| --- | --- |
| `./session-env/session-env.py` | A entrada: um arquivo, só a biblioteca padrão |
| `./session-env/test-session-env.sh` | Os testes: cenários em pastas descartáveis (um facade `acme`), e da consulta com variáveis inventadas (`ACME_*`) |

## Ainda não atendido

Nada: ele atende às regras de [./docs/architecture.md](../../../../../components/scripts/docs/architecture.md) e
[./docs/components.md](../../../../../components/scripts/docs/components.md).
