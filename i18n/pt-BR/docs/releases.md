<!-- source: docs/releases.md sha256:1c6425ea20037801d055584422590cd84e39358202a38e8b76af4c617b7087f5 -->

# Releases

[English](../../../docs/releases.md) · Português (Brasil) · [Español](../../es/docs/releases.md)

- [Versões](#versões)
- [Branches](#branches)
- [Os dois changelogs](#os-dois-changelogs)
- [/caw-promote qa](#caw-promote-qa)
- [/caw-promote main](#caw-promote-main)
- [/caw-bugfix](#caw-bugfix)
- [Adoção](#adoção)
- [Instaladores e tags](#instaladores-e-tags)

## Versões

O produto e a manutenção deste repositório são versionados à parte, cada um com as suas próprias tags:

| Série | Final | Candidata | O que versiona |
| --- | --- | --- | --- |
| O produto | `vX.Y.Z` | `vX.Y.Z-rc.N` | `workspace/`, `install.sh` e `components/`, `workspace/CHANGELOG.md` |
| A manutenção | `vmX.Y.Z` | `vmX.Y.Z-rc.N` | o resto do repositório, o `CHANGELOG.md` da raiz |

Uma mudança do produto é uma mudança num dos caminhos do produto desta tabela. O `components/` é um deles: os scripts
dele chegam a toda instalação como `scripts/components/`.

Cada série tem o seu próprio contador de rc. Toda publicação cria a tag da manutenção, já que o `CHANGELOG.md` da raiz
a registra; uma que muda o produto cria também a do produto, e o `CHANGELOG.md` da raiz registra essa publicação em
`### Product` da sua seção mais nova. Uma tag por série por publicação, na versão mais nova dela
([Os dois changelogs](#os-dois-changelogs)). As duas tags vão no único push atômico da publicação. O instalador lê só
`vX.Y.Z` ([Instaladores e tags](#instaladores-e-tags)).

## Branches

Este repositório segue o git flow do produto, `developer` → `qa` → `main`
(`python3 -I workspace/scripts/git-flow.py table`):

- `developer` é a branch padrão: toda mudança entra nela, pelo `/caw-merge`.
- `qa` guarda a candidata em homologação, `vX.Y.Z-rc.N`: só se move por `/caw-promote qa` e `/caw-bugfix qa` (e pela
  descida de um fix da `main`).
- `main` guarda a versão em produção, `vX.Y.Z`: só se move por `/caw-promote main` e `/caw-bugfix main`.

Cada um é a ordem do dono, digitada pelo dono; sob ela, o commit de versão, os pushes e a tag anotada acontecem sem
pergunta no meio, feitos por `bash scripts/caw-work.sh promote` e `bugfix` a partir da raiz, depois das verificações do
que não pode sair (arquivos env locais e a varredura de segredos, que precisa do Docker). A prova de cada publicação é
`bash scripts/caw-work.sh prove <work> <sha>`, que roda o plano da etapa de promoção, fix ou descida naquele commit e
registra o sucesso dele. O comando precisa de `AIWP_COMPONENTS`
([manutenção](maintenance.md#onde-o-trabalho-acontece)). Numa sessão do Claude Code, o guard da raiz
(`scripts/caw-guard.sh`), a facade do git (`scripts/facade/git`) e os hooks dos clones de trabalho recusam qualquer
outro movimento de `qa`, `main` ou de uma tag.

## Os dois changelogs

| Arquivo | O que registra |
| --- | --- |
| `CHANGELOG.md` (raiz) | O repositório: toda mudança. Uma mudança da manutenção (`CLAUDE.md`, `.claude/`, `scripts/`, `tests/`, `docs/`, `i18n/`, o `README.md` da raiz) como entradas próprias; uma mudança do produto como uma linha `- Product: ...` por coisa que o produto fez, com um link para o changelog do produto |
| `workspace/CHANGELOG.md` | O produto: só uma mudança do produto ([Versões](#versões)), para quem usa o workspace |

Toda entrada dos dois é um resumo funcional: o que mudou para o leitor, numa frase curta, nunca uma lista de arquivos
nem regras de negócio em detalhe.

Os dois seguem o [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) e o
[Semantic Versioning](https://semver.org/spec/v2.0.0.html), com `Unreleased` em grupos.

- O `/caw-merge` escreve cada mudança num grupo de `## [Unreleased]`, sem número de versão: `### <título> (minor)` ou
  `### <título> (patch)`, um assunto cada (uma capacidade, um fluxo, uma família de comandos, uma ferramenta), com as
  categorias como `####` dentro. Um grupo que acrescenta, muda como alguém usa ou remove uma capacidade é um minor;
  fixes, endurecimento, redação, docs e testes são um patch. Planos e pedidos não escrevem entrada: o índice de
  `maintainers/` os registra.
- Os dois convergem: uma mudança do produto é um grupo com o mesmo título, tamanho e ordem em ambos; o do produto
  guarda o detalhe, o da raiz lista o que o produto fez (`- Product: ...`) e, quando a manutenção participou, as suas
  referências `caw-` (`- Maintenance: ...`). Uma mudança só da manutenção é um grupo só da raiz.
- O `/caw-promote qa` torna cada grupo uma versão própria, numerada pelo motor do produto do grupo mais antigo para
  cima, cada uma incrementada pelo seu tamanho a partir da versão abaixo dela, começando na última versão da sua série
  (`python3 -I workspace/scripts/flow-version.py next --prefix v`, `--prefix vm` para o `CHANGELOG.md` da raiz, lista a
  versão que cada grupo teria): de `0.1.0`, um minor, um patch e um minor viram `0.2.0`, `0.2.1` e `0.3.0`. Um major só
  a pedido explícito do dono. A primeira versão da manutenção continua a numeração que o `CHANGELOG.md` da raiz já tem.
- Cada grupo vira uma seção `[X.Y.Z-rc.N] - <date>` com o título em negrito; só a mais nova ganha tag, e as de baixo
  dizem `Published within <tag>.`. Uma nova candidata do mesmo ciclo numera os seus grupos novos acima dos que já estão
  em `qa`. O `CHANGELOG.md` da raiz registra a candidata do produto na sua seção mais nova.
- O `/caw-promote main` torna final toda seção candidata do ciclo, `[X.Y.Z] - <date>`, cria a tag da mais nova (as
  de baixo, e as seções que o `/caw-changelog-update` numerou desde a versão final anterior, dizem
  `Published within <tag>.`), escreve o `workspace/VERSION` com a versão mais nova do produto e registra a release do
  produto. O `aiwp update` mostra toda seção entre a versão instalada e a nova.
- Um fix de `qa` ou `main` escreve as suas entradas `### Fixed` na forma por categoria, nunca um grupo: o `Unreleased`
  do fix vira uma seção própria, o próximo patch da versão publicada na branch dele (`qa` v1.4.2-rc.4: `v1.4.3-rc.1`;
  `main` v1.4.6: `v1.4.7`), e na descida o texto entra em `Fixed` da versão do topo de cada branch de baixo, com a
  seção lançada dele ficando no lugar.
- Um fix de algo que entrou na mesma versão ainda não em produção não é um fix: não acrescenta entrada `### Fixed`.
- A promoção segue a ordem do dono: sem commit fora do remoto e sem nada pendente na raiz, ela promove, também só a
  manutenção.

## /caw-promote qa

A última versão de `developer` para `qa`, como a candidata `vmX.Y.Z-rc.N` e, quando um caminho do produto
([Versões](#versões)) mudou desde `qa`, a do produto `vX.Y.Z-rc.N`.

1. `bash scripts/caw-work.sh promote qa --open`: um clone de promoção em `origin/developer`, os changelogs lançados como
   candidatas e o plano da prova: as validações do que ele promove
   (`scripts/check.sh --validations --base origin/qa --i18n-pending`), nunca uma suíte nem uma instalação de teste, já
   que cada área foi provada pelo pedido que a mudou. Recusado, sem nada mudado: algo pendente na raiz, ainda sem `qa`
   no remoto ([Adoção](#adoção)), um fix de `qa` não descido, nada para promover.
2. As traduções: um agente atualiza todas as pendentes.
3. Os pedidos: o `--open` já moveu para `qa`, pelo `workspace/scripts/index.py`, todo pedido de `dev` cujo sha
   registrado está no commit promovido, em stage para o commit de versão; um commit `chore(release): <tags>`. Em
   `maintainers/`, a publicação aceita só esses movimentos (o índice e renomeações puras dos arquivos deles).
4. `bash scripts/caw-work.sh prove <work> <sha>`, `<sha>` o commit de versão: roda o plano e registra o sucesso
   daquele commit. Um defeito que ele acha: [um fix na promoção](#um-fix-na-promoção).
5. `bash scripts/caw-work.sh promote qa <work> <sha>`, `<sha>` obrigatório: recusado, nada movido, sem uma prova
   registrada de `<sha>`; então `developer` e `qa` para `<sha>` e as suas tags, num push atômico; depois a
   verificação de fechamento.
6. A revisão da integração, na candidata publicada: um `reviewer` (effort `medium`) no intervalo da `qa` anterior até a
   candidata, já que cada merge revisou só o próprio trabalho. Um defeito é corrigido por `/caw-bugfix qa` a partir
   dessa candidata: a candidata do próximo patch, depois a sua descida até `developer`.

## /caw-promote main

A candidata homologada de `qa` para produção, como `vmX.Y.Z` e, quando `qa` guarda uma candidata do produto ainda não
em produção, `vX.Y.Z`.

1. `bash scripts/caw-work.sh promote main --open`: um clone na candidata mais nova `vmX.Y.Z-rc.N` de `qa` (o que entrou
   em `qa` depois dela fica de fora), os changelogs tornados finais, o `workspace/VERSION` escrito com uma versão do
   produto e o plano da prova: as validações estritas do que a `main` recebe, com as traduções em dia
   (`scripts/check.sh --validations --base <newest final tag main holds>`), nunca uma suíte nem uma instalação de
   teste. O dono confirma a candidata. Um ciclo cujas versões um fix tomou é lançado na sua versão mais alta, com a
   seção nomeando as candidatas que ela substitui (`Released as v1.4.8: the candidates 1.4.7-rc.1 to 1.4.7-rc.3.`).
2. Os pedidos que a candidata cobre, os que o `--open` moveu de `qa` para `main` no clone (o sha registrado deles está
   na candidata): cada critério de aceite relatado como provado, pendente ou falho no resumo; um critério falho para a
   produção, e eles ficam em `qa`.
3. Um commit `chore(release): <tags>`, o único commit sobre a candidata, salvo os fixes feitos na promoção.
4. `bash scripts/caw-work.sh prove <work> <sha>`, `<sha>` o commit de versão: as validações do plano, com o sucesso
   registrado. Os documentos são julgados pela prova de documentos (passo 6). A execução completa
   (`scripts/check.sh --all`), a instalação de teste e as fixtures de revisão (`tests/review-fixtures/`: mudanças
   inventadas, uma por regra inegociável, cada uma revisada por um `reviewer`) são ferramentas, rodadas quando o dono
   pede.
5. A revisão final de tudo desde a última tag final, contra os pedidos do passo 2, effort `high` (as perguntas de
   `.claude/rules/review.md`, com a quarta sobre os documentos promovidos). Um BLOCKER a segura: [um fix na
   promoção](#um-fix-na-promoção). Os avisos vão para o quadro numerado de avisos, cada um respondido com `fix`,
   `request` ou `accept`.
6. `bash scripts/caw-work.sh promote main <work> <sha>`, `<sha>` obrigatório: recusado, nada movido, sem uma prova
   registrada de `<sha>` (passo 4); então a prova de documentos, os documentos que a `main` recebe, do produto e da
   raiz igualmente (cada um no seu lugar, nenhuma referência dele ou para ele quebrada:
   `workspace/scripts/flow-docs.py check`; cada um no seu padrão: `workspace/scripts/validate.sh --only markdown`; um
   documento que a `main` já guarda não é julgado de novo), um achado a para sem nada movido; então `main`, `qa` e
   `developer` num push atômico, com as tags, só no commit que as verificações julgaram.
7. O fechamento do ciclo vai nesse mesmo push: `qa` e `developer` pegam a nova ponta da branch de cima. Um fechamento
   que conflita abre o clone `<work>-to-<lower>`, com o merge iniciado ali: resolva, faça commit,
   `bash scripts/caw-work.sh prove <work>-to-<lower> <sha>`, depois a publicação do passo 6 de novo.
8. A release do GitHub da versão do produto, feita pelo comando do passo 6 logo após a publicação (o `vmX.Y.Z` da
   manutenção não ganha nenhuma), com cada seção do changelog do produto que esta publicação lançou (a marcada e cada
   uma mais antiga até a versão final anterior, incluídas as numeradas pelo `/caw-changelog-update`) como notas; uma
   conferência de que uma instalação nova pega a tag nova.

## Um fix na promoção

Um defeito achado antes de qualquer coisa ser publicada (as validações, a prova de documentos, um BLOCKER da revisão
final) é uma pergunta ao dono, com cada achado nomeado:

- **Corrigir na promoção**, a resposta recomendada. O fix é commitado no clone de promoção, depois do commit de versão
  (nunca um amend, nunca uma mudança de `maintainers/`), cada um com a sua entrada na seção que está sendo publicada: do
  `workspace/CHANGELOG.md` para um caminho do produto, do `CHANGELOG.md` da raiz para todo o resto.
  `prove <work> <last commit>` roda o plano de novo e recusa um fix sem entrada; na produção, uma revisão de retorno
  (effort `high`) lê esses commits. A publicação então pega `<last commit>`: o commit de versão e os seus fixes vão
  juntos, com as tags no último. Um fix que muda o produto numa promoção sem versão do produto é recusado.
- **Cancelar a promoção**. `close <work> --discard`; nada se moveu, e o fix entra em `developer` por uma branch de
  trabalho e `/caw-merge` (ou, para uma candidata, por `/caw-bugfix qa`) antes da próxima promoção.

Um defeito achado depois da publicação, pela revisão da integração, é um `/caw-bugfix qa`.

## /caw-bugfix

`/caw-bugfix qa` corrige a candidata em homologação (o `rc.1` do próximo patch, de `v1.4.2-rc.4` para
`v1.4.3-rc.1`); `/caw-bugfix main` corrige a produção (o próximo patch, de `v1.4.6` para `v1.4.7`; uma versão que uma
tag final já usou passa para a seguinte, uma candidata de `qa` nunca a bloqueia). Cada publicação é uma versão, e a
mensagem da tag final diz qual versão ela corrige. As tags seguem as duas séries: a da manutenção sempre, já que o
`CHANGELOG.md` da raiz registra o fix; a do produto só quando o fix muda `workspace/` ou `install.sh`.

O dono dá duas ordens. O `/caw-bugfix qa|main` só abre e trabalha o fix: nada é versionado, marcado nem avisado então.
O `/caw-bugfix --merge [<work>]` roda o resto até o fim sem pergunta no meio (passos 3 a 7); um que nomeia um trabalho
ordena só aquele trabalho. `bash scripts/caw-work.sh bugfix plan`, `publish` e `down` recusam numa sessão sem ela.

1. `bash scripts/caw-work.sh open fix-qa/<slug>` (ou `fix-main/<slug>`): um clone a partir da última tag de versão de
   `qa` ou `main`, nunca de `developer`.
2. O fix com o seu teste e as entradas `### Fixed`; os testes que `workspace/scripts/execute-before-commit.sh` nomeia
   durante o trabalho. O fix está pronto: o dono digita `/caw-bugfix --merge <work>`.
3. Sob `--merge`: os testes que `execute-before-commit.sh` nomeia com a base `origin/qa` ou `origin/main`, registrados
   no clone dele; uma revisão do fix (effort `high`) antes de qualquer push de `qa` ou `main`: um BLOCKER o para sem
   nada publicado; depois o quadro de avisos.
4. `bash scripts/caw-work.sh bugfix plan <work>` lança os changelogs do clone do fix como as novas versões e registra
   as suas tags; depois o commit `chore(release): <tags>` e `bash scripts/caw-work.sh prove <work> <sha>`, que roda a
   verificação de um merge contra a ponta de `qa` ou `main` (`scripts/check.sh --merge --base <tip>`, mais
   `--i18n-pending` para `qa`) e registra o sucesso.
5. `bash scripts/caw-work.sh bugfix publish <work>`: recusado sem essa prova registrada; só os commits do próprio fix,
   depois `qa` ou `main`, as tags e a descida num push atômico.
6. A descida, `main` → `qa` → `developer`, sem revisão, mesmo com um conflito adaptado. Uma branch de baixo só muda de
   número quando guarda a versão que o fix tomou (`qa` em `vm1.4.7-rc.3` com o fix `vm1.4.7`: uma candidata
   `vm1.4.8-rc.1`, com a mensagem `includes the fix vm1.4.7`, e a homologação recomeça nela; um ciclo fechado: um
   fast-forward, sem tag nova), `developer` nunca ganha uma tag de versão, mas uma tag de descida anotada por fix,
   `down/vm1.4.8-rc.1`, no mesmo push do merge, e cada `CHANGELOG.md` de baixo é escrito pelo flow (o texto do fix em
   `Fixed` da versão do topo, com a seção lançada dele sem mudança). Nenhuma suíte roda ali. Um passo que conflita, ou
   que o registro de migração do fix manda para um clone, fica pendente: `bash scripts/caw-work.sh bugfix down <work>`
   abre `<work>-to-<lower>` com o merge iniciado ali e grava o pacote de análise do conflito (as árvores, `fix.diff`,
   `lower.diff`, `conflicts.txt`) em `.work/way-down/<work>/<lower>/`. Adapte-o, mantendo o trabalho mais novo de
   baixo (a versão de desenvolvimento nunca volta atrás), faça commit, rode os testes que `execute-before-commit.sh`
   nomeia com a base da branch de baixo, depois `bash scripts/caw-work.sh prove <work>-to-<lower> <sha>` e
   `bugfix down` de novo.
7. O fechamento: sem nada que falte na descida, o comando fecha todo trabalho do fix (o do fix e cada
   `<work>-to-<lower>`), todos ou nenhum, depois da verificação de `bash scripts/caw-work.sh close`: os clones e as
   branches de trabalho vão embora, as tags e as branches permanentes ficam. Um trabalho que perderia algo (uma
   mudança sem commit, um commit fora do remoto) mantém todos: o comando nomeia o quê e onde, e `bugfix down <work>`
   roda de novo depois de resolvido.
8. Uma descida está feita quando a branch de cima é ancestral da de baixo ou a tag de descida da sua última versão
   existe, nunca pelo conteúdo. A tag é criada na branch de baixo do par que ela encerra: em `developer` uma vez por
   fix; numa `qa` protegida cujo pull request do passo foi mesclado por squash, pelo flow no commit que a `qa` recebeu;
   e, numa descida feita fora do flow (um squash), por ordem do dono, com `bash scripts/caw-work.sh bugfix regularize
   <upper> <lower>` (ele confere que mesclar a de cima na de baixo não muda nada e então faz push só da tag).

Um passo recusado ou falho para ali e diz o que resolver; o mesmo comando continua de onde parou. Nada é forçado, e uma
tag nunca é movida, apagada ou reutilizada.

## Adoção

Uma vez, logo depois do merge que leva o git flow para a `developer`: a `qa` é criada no remoto na ponta da `main`
(este repositório não tem código publicado em QA, então a `qa` começa onde está a produção). O dono a roda num terminal
fora do Claude Code, na raiz deste repositório (numa sessão, o guard da raiz recusa um push de `qa`):

```bash
git fetch -q origin
git ls-remote --exit-code --heads origin qa >/dev/null; rc=$?
case "$rc" in
  0) echo "qa is already on origin: left as it is" ;;
  2) git push origin refs/remotes/origin/main:refs/heads/qa ;;
  *) echo "origin could not be read: nothing pushed" ;;
esac
```

Ele lê o remoto primeiro: uma `qa` que já está lá nunca é movida, e um remoto que ele não consegue ler não recebe push
nenhum. A `main` não se move. Daí em diante vale o fluxo inteiro: o `/caw-promote qa` pega a primeira candidata da
`developer`.

## Instaladores e tags

O instalador e o `aiwp` só pegam tags finais `vX.Y.Z`, nunca uma candidata `vX.Y.Z-rc.N`, uma tag de manutenção
`vmX.Y.Z` nem uma branch: um workspace roda uma versão do produto em produção
([como funcionam as atualizações](commands-and-updates.md)).
