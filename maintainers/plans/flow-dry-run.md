# `--dry-run` nos comandos do fluxo, sempre antes do comando real

Status: dropped (2026-12-06): the owner had asked for something else. Criticality: high.

## Contexto

- Origem: o aviso W-15 do quadro de avisos de `git-flow` (2026-12-06), nas palavras do dono: "Plano ready para testar
  o que não funciona com `--dry-run` que sempre roda antes dos comandos reais, isso indica antes para a IA que deve
  exibir alguma coisa".
- O `git-flow` trouxe comandos que movem branches permanentes, criam tags e fazem push: a fase 2 do `/merge`
  (`bash scripts/aiwp-cmds.sh gate --merge`), `/promote qa|main` (`aiwp-cmds.sh promote`), `/bugfix` (`aiwp-cmds.sh
  bugfix publish` e `down`), a adoção (`aiwp-cmds.sh qa --create`), `custom-repos.sh apply`, e na manutenção
  `bash tests/caw-work.sh promote`, `bugfix` e `down`, e o push de `developer` pelo `/caw-merge`.
- Parte deles já tem um modo só de leitura, cada um com seu nome e seu alcance: `promote qa|main --plan` (faz fetch e
  lista, sem escrever), `bugfix plan <work>`, `custom-repos.sh plan`. A fase 2 do `/merge`, a adoção e os comandos da
  manutenção não têm.
- Várias peças nunca rodaram numa sessão interativa real, só em testes de cenário e ensaios headless: os hooks da raiz,
  a facade, os passos de revisão que o modelo faz, o fechamento do ciclo por commit.

## Problema

- Um comando real que falha no meio deixa estado parcial; o fluxo retoma de onde parou (BR-28 de `git-flow`), mas uma
  tag publicada nunca volta (BR-15), e um push recusado por proteção do remote só aparece no push.
- O modelo descobre o que mostrar à pessoa (o plano da promoção, o que vai parar, as perguntas) pelo texto da skill,
  não pela saída de um comando: o que a pessoa vê antes depende da leitura do modelo.
- Os modos de leitura que existem não conferem tudo o que o real confere (a trava do repositório, a facade e o guard
  na sessão, o push no remote), e não há um nome único para eles.
- O que nunca rodou de verdade só é exercitado na primeira promoção real.

## Opções

1. **`--dry-run` em cada comando real, no mesmo caminho de código.** O comando roda todas as verificações do real e,
   em vez de escrever, imprime o que faria; toda escrita (commit, ref, tag, push, arquivo) passa por um ponto único que
   no dry-run só registra. Os `--plan`/`plan` atuais viram o mesmo modo.
   - A favor: o dry-run não diverge do real, porque é o real com as escritas desligadas; um nome só para todos.
   - Contra: mexe em todos os scripts do fluxo; o que só o remote decide (uma branch protegida) não se prova sem
     escrever.
2. **Ampliar os `--plan` existentes e criar os que faltam.**
   - A favor: menor mudança.
   - Contra: um segundo caminho de código que confere à parte e diverge com o tempo; continua sem nome único.
3. **Ensaio numa cópia descartável:** o comando real roda numa cópia dos repositórios com remotes locais, e só depois
   no real.
   - A favor: exercita tudo, até as escritas e o fechamento.
   - Contra: lento, não prova o remote real (proteções, permissões) e duplica o estado a manter.

## Recomendação

Opção 1, com a opção 3 uma única vez antes da primeira release, em instalação de teste com remotes locais
(`/caw-test-install`), para as peças que nunca rodaram.

A saída do dry-run tem um formato fixo que diz à IA o que mostrar: linhas `would:` (o que mudaria: branch, tag,
versão, push, arquivo, pedido movido), `stop:` (o que faria o real parar, com projeto e item), `ask:` (o que a pessoa
decide antes do real) e `not checked:` (o que só o real prova, como a proteção de uma branch no remote). Exit 0 quando
o real pode seguir, 1 quando pararia. A skill mostra essas linhas à pessoa e só então roda o real.

## Decisões para o dono

- **D-1. O dry-run é obrigatório por script ou só pelo texto da skill?** (1) Por script: o comando real recusa se não
  houve, nesta sessão, um dry-run com os mesmos argumentos sobre o mesmo estado (os mesmos shas), e diz que rode o
  dry-run antes. (2) Só a skill manda rodar. Recomendado: (1), coerente com o fluxo determinístico de `git-flow`; custa
  uma recusa a mais quando o estado muda entre o dry-run e o real.
- **D-2. Este request entra antes da primeira release do fluxo?** (1) Sim: a primeira `/caw-promote qa` e as
  promoções dos projetos só depois dele, e o ensaio da opção 3 junto. (2) Não: entra na rodada seguinte, e a primeira
  promoção roda com os `--plan` de hoje. Recomendado: (1), porque é na primeira promoção que as peças que nunca rodaram
  aparecem, e uma tag publicada não volta.

## Decisões assumidas (o dono pode mudar)

- A-1. Comandos cobertos: os que movem uma branch permanente, criam ou empurram uma tag, fazem push ou movem um pedido:
  a fase 2 do `/merge`, `promote qa|main`, `bugfix publish` e `down`, `qa --create` e `developer --create`,
  `custom-repos.sh apply`, e na manutenção `tests/caw-work.sh promote`, `bugfix`, `down` e o push do `/caw-merge`. A
  fase 1 do `/merge` já é uma verificação e fica como está.
- A-2. `--plan` e `plan` passam a ser o `--dry-run`; o nome antigo some do produto e da manutenção no mesmo request,
  sem apelido.
- A-3. O dry-run roda dentro da sessão como o real: passa pela facade, pelo guard e pelos hooks, e uma recusa deles
  aparece como `stop:`. Isso exercita as travas antes do real.
- A-4. Rede: o dry-run faz fetch e confere o push com o modo de simulação do próprio git, que não escreve no remote;
  a proteção de uma branch no servidor fica em `not checked:`, sem integração nova com a API de hospedagem.
- A-5. Os passos do modelo (a revisão, o quadro de avisos, as perguntas) não rodam no dry-run: aparecem como `ask:`
  na ordem em que o real os pede.
- A-6. O dry-run não toma a trava do repositório; só diz se ela está livre ou com quem está.
- A-7. As travas de segurança não mudam: nada no dry-run libera o real, e nenhuma regra rígida de
  `.claude/rules/security.md` muda.

## Fora daqui

- A recusa por BLOCKER aberto (request `promote-blocker-check`): o dry-run só a mostra como `stop:` quando ela existir.
- O hook de pre-push dos repositórios de `projects/` (request `projects-pre-push`).
- Simular a publicação de cada projeto (o mecanismo próprio de deploy, BR-22 de `git-flow`).
