<!-- source: components/scripts/flow/README.md sha256:4f4a3fe7eca1abcafb6a10dad983e8a33834d9e14eee50e752e10efb3afa6f30 -->

# flow

O programa do git flow: ele guarda a tabela de um fluxo (as suas branches permanentes, os tipos de branch de trabalho e
a base de cada um) e responde a partir dela o que pode acontecer com uma branch. A tabela é uma entrada, um arquivo
JSON dado pelo seu caminho: o programa não tem fluxo próprio.

- O tipo de uma branch: `permanent`, o seu tipo de trabalho, ou recusada para um nome sem tipo.
- Se uma branch de trabalho pode ser criada: nunca uma branch permanente ou um nome sem tipo.
- Onde uma branch de trabalho começa: a base do seu tipo e a ponta dessa base, no tracking ref do remoto ou
  localmente.
- Se um commit é aceito: a branch é de trabalho e a sua base registrada é a base do seu tipo.
- Se um push é aceito: nunca forçado e, com os locks, só a própria branch.

Ele responde ao contrato do programa do git flow que o [./workbranch/](../workbranch/README.md) recebe (`common.flow`
ali, encenado nos testes dele por `./workbranch/tests/standins/git_flow.py`). Um chamador que roda o programa com os
cinco comandos desse contrato e sem tabela recebe um launcher: `bind` escreve um, ligado a uma tabela.

Como rodar: [./docs/guide/flow.md](../../../../../components/scripts/docs/guide/flow.md).

## O que contém

| Arquivo | O que é |
| --- | --- |
| `./flow/flow.py` | A entrada: um arquivo, só a biblioteca padrão |
| `./flow/test-flow.sh` | Os testes: cenários num repositório descartável (`billing-api`), e as mesmas chamadas feitas a um launcher ligado e ao stand-in de `./workbranch/` |

## Ainda não atendido

O que as regras de [./docs/architecture.md](../../../../../components/scripts/docs/architecture.md) e
[./docs/components.md](../../../../../components/scripts/docs/components.md) pedem e este componente ainda não faz:

- Um launcher escrito por `bind` guarda os caminhos absolutos da entrada e da tabela: se um deles for movido, não é
  mais encontrado, e o launcher é ligado de novo.
- `--by` e `--kind` são aceitos porque o contrato os fornece; a tabela não tem regra sobre eles.
- O último cenário lê o stand-in de `./workbranch/` ao lado, então falha quando o componente é copiado sem ele.
