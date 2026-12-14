# Script do Sonar pronto e parametrizável, a última etapa antes do merge quando pedido

## Problema

O Sonar do produto existe em peças soltas: `workspace/scripts/sonar.sh` tem `check`, `up`, `status`, `scan --key
--path` e `down`, e quem as encadeia é o `/validate --sonar` (`workspace/rules/skills/validate/SKILL.md` passo 2),
passo a passo, à mão. Cada vez que alguém quer testar com o Sonar, acaba escrevendo um script novo para encadear as
peças, ler o resultado e derrubar a stack.

Quando a máquina não atende o Elasticsearch do Sonar (`sonar.sh check`, exit 4), o script imprime os comandos `sudo
sysctl -w ...` e `sudo prlimit ...` para a pessoa colar no terminal: se o segundo falha, ela não sabe o que o primeiro
já mudou.

## O que não muda (decisão do owner, 2026-12-14)

- O Sonar continua opcional e fora do merge: nenhuma regra de "quando" muda (`workspace/rules/rules.md`,
  `workspace/rules/quality.md` "QA", `workspace/rules/review.md` "When").
- O `/promote` não muda.

## O que muda

1. **Um script do produto, parametrizável e pronto**, numa chamada só, com o caminho e a chave do projeto como
   parâmetros:
   1. confere a máquina;
   2. sobe a stack, se ela estiver parada;
   3. analisa o caminho dado, ou só os arquivos que `execute-before-commit.sh` devolve para a mudança (o teste
      parcial, que todo teste aceita);
   4. devolve o resultado do quality gate como código de saída: `0` passou, `1` o quality gate falhou, `3` a rede do
      Docker bloqueou (`docker-network.py guard`), `4` a máquina não atende;
   5. derruba a stack, se foi ele que a subiu.
   É um teste determinístico: a mesma entrada dá a mesma saída e o mesmo código.
2. **Quando pedido, a última etapa antes de indicar o merge**: no quadro de fechamento de um pedido (`/request`,
   `/caw-request`) e de um fix (`/bugfix`, `/caw-bugfix`), o Sonar roda por último, depois dos testes, e só então o
   quadro indica `/merge`, `/caw-merge` ou `/bugfix --merge`.
3. **O comando entregue à pessoa como arquivo** (BR-4 do pedido `bugfix-flow`): com a máquina sem os limites (exit
   4), os ajustes saem como `bash tmp/<script>.sh`, sem `set -e`, cada ajuste conferido antes de ser aplicado, parando
   no primeiro erro com o que já mudou e podendo rodar de novo. A biblioteca que escreve esse arquivo nasce aqui, com
   este primeiro chamador real, e é ela que prova o AC-4 de `bugfix-flow`.

## Implementação dupla

1. **Produto e manutenção.** O script e a biblioteca ficam no produto (`workspace/scripts/`); a manutenção os chama
   pelo caminho, pela sua camada e pelo Mapping, sem cópia ("the product first, the maintenance by reference").
   `/validate --sonar` passa a chamar o script novo.
2. **Projeto de scripts (`scripts/`).** Recebe só a especificação funcional (entradas, saídas, códigos de saída e o
   comportamento acima, o arquivo entregue à pessoa incluído) e decide como implementar no seu cenário, por um agente
   que lê só aquela pasta.

## Opções

- **A. Um script novo que encadeia o `sonar.sh`** (`sonar-scan.sh` ou um subcomando `sonar.sh run`): o `sonar.sh`
  fica como está, e o novo só orquestra e lê o resultado.
- **B. Reescrever o `sonar.sh`** com a orquestração dentro: um script só, mas a mudança toca o que hoje funciona.

## Recomendação

A, um subcomando `sonar.sh run --key <chave> --path <caminho> [--base <ref>]`: reaproveita as peças que já funcionam,
mantém o `/validate --sonar` e não muda o comportamento de `check`, `up`, `scan` e `down`.

## Decisões

- **D-1, o padrão do recorte.** Recomendado: com `--base`, só os arquivos da diferença (`execute-before-commit.sh`);
  sem `--base`, o caminho inteiro.
- **D-2, o quality gate falhando.** Recomendado: um aviso no quadro de avisos (`workspace/rules/security.md`
  "Warnings"), nunca um BLOCKER, já que o Sonar é opcional.
- **D-3, um projeto sem `sonar-project.properties`.** Recomendado: as exclusões padrão do produto, sem cobertura.

## Steps propostos

| # | Step | Alvo |
| --- | --- | --- |
| 1 | a biblioteca do comando entregue como arquivo e o `sonar.sh run`, com os testes da diferença | produto e manutenção |
| 2 | o Sonar como última etapa, quando pedido, nos quadros de `/request` e `/bugfix` e nas camadas da manutenção | produto e manutenção |
| 3 | a especificação funcional entregue ao projeto de scripts | projeto de scripts |
