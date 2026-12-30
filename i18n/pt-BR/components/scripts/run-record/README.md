<!-- source: components/scripts/run-record/README.md sha256:c1d870e780d65d347f1310e5ea2ca8ace4feb6d16b37a66855115eb7e51a5c76 -->

# run-record

O registro de execução de um caminho: ele roda cada comando dado no caminho, com a saída e o exit code repassados,
registra o comando com o resultado sob uma raiz e marca o caminho como registrado. Quem precisa saber o que foi rodado
num caminho, e como terminou, lê o registro dele em vez de confiar no que foi dito.

- `init` marca o caminho como registrado: o marcador `<path>/.work-branch-hash`, mantido fora do git, e o começo do
  seu registro com a base do caminho.
- `run` roda um comando no caminho e acrescenta um passo ao registro: o comando, o exit code, o nível, a classe e o
  script, e o commit e o estado dirty do caminho antes de rodar.
- Ele responde ao contrato do programa `run_record` que o `./workbranch/` recebe
  ([./docs/guide/workbranch.md](../../../../../components/scripts/docs/guide/workbranch.md) "External programs"),
  então o `./workbranch/` pode recebê-lo no lugar do seu stand-in, `./workbranch/tests/standins/run_record.py`.

Como rodar: [./docs/guide/run-record.md](../../../../../components/scripts/docs/guide/run-record.md).

## O que contém

| Arquivo | O que é |
| --- | --- |
| `./run-record/run-record.py` | A entrada: um arquivo, só a biblioteca padrão |
| `./run-record/test-run-record.sh` | Os testes: cenários em repositórios descartáveis (`billing-api`), e as mesmas chamadas no stand-in de `./workbranch/`, respondidas do mesmo jeito |

## Ainda não atendido

O que as regras de [./docs/architecture.md](../../../../../components/scripts/docs/architecture.md) e
[./docs/components.md](../../../../../components/scripts/docs/components.md) pedem e este componente ainda não faz:

- `run` sai com o exit code do próprio comando, como o contrato pede: um `1` ou um `2` ali é do comando, não uma recusa
  nem um erro de uso do script. Só um erro de uso encontrado antes de o comando rodar é com certeza o `2` dele.
- O lock (`fcntl`) existe só no Linux e no macOS.
- O último cenário dos testes lê o stand-in de `./workbranch/` pelo seu caminho; copiado sem ele, esse cenário é
  pulado.
