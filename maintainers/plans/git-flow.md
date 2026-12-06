# Git flow developer → qa → main, no workspace e no produto

Status: built: maintainers/requests/qa/git-flow.md and maintainers/requests/qa/git-flow-2.md (qa, 2026-12-06). Criticality: high.

## Contexto

- Hoje, aqui e no produto, há duas branches permanentes: `developer` (a base de todo trabalho) e `main` (o release).
  - No produto, `projects/` muda só pelo gate: `aiwp-cmds.sh gate`, `release`, `hotfix`, `hotfix-tag` e `hotfix-down`.
    Um hotfix trabalha em `fix/<slug>` a partir da `main`; o conflito com a `developer`, em `fix/<slug>-developer`; um
    release, em `fix/release-vX-Y-Z`. O `CHANGELOG.md` nomeia a próxima versão como `## [X.Y.Z] - Unreleased`, e
    `/merge --main` data a seção e põe a tag `vX.Y.Z` na `main` (`workspace/rules/docs.md` "CHANGELOG.md").
  - Na manutenção, o mesmo por `/caw-merge`, `/caw-merge --main` e `/caw-merge --hotfix`. A `main` já tem o release
    `v0.1.0`.
  - Não existe branch `qa`, nem versão candidata (`rc`), nem um registro de publicação.
- O dono trouxe dois textos escritos em outro ambiente para o mesmo fluxo:
  - Um pedido funcional de Git Flow `developer → qa → main` (2026-12-03), que valia só para `projects/` e deixava de
    fora o próprio workspace e os POCs e ferramentas.
  - A revisão desse desenho numa sessão revisora (2026-12-04), que o evolui: onde os dois diferem, vale a revisão.
- O dono pede para ajustar os dois à realidade deste workspace, mantendo a regra do fluxo, os requisitos, as promoções e
  os nomes, e diz: "essa regra vale para o nosso workspace e vale para o produto". Isso substitui o alcance dos dois
  textos de origem, que valiam só em `projects/`.
- Os nomes de scripts, regras, registros de decisão, sessões e ambientes de nuvem do outro ambiente não existem aqui:
  ficam fora do plano, e o que eles faziam é dito pelo que é.

## Instruções

### Escopo e princípio

- O fluxo vale para este repositório (a manutenção) e para o produto (todo repositório de `projects/`), sem exceção,
  desde a adoção.
- "o git flow é obrigatório e deve ser determinístico".
- "o próprio script barra isso": o que não pode, o script recusa.
- Fora do fluxo: POCs e ferramentas, que mesmo assim precisam de uma tag; e publicar na nuvem só para testar, que não
  pode ser um ambiente de qa.

### Branches permanentes

- Três branches permanentes, e nenhuma outra: `developer` (código revisado em evolução), `qa` (código liberado para
  homologação) e `main` (código liberado para produção).
- Não há desenvolvimento em `qa`: ela só recebe promoção da `developer` e os `fix-qa/`.
- As três só andam pelo fluxo de revisão, e o que protege as bases hoje protege a `qa` também. Elas só recebem pelos caminhos deste
  plano: o merge de trabalho em `developer`, a promoção para `qa`, a produção, os fixes e as descidas, o fechamento do
  ciclo. Qualquer outro movimento é recusado.
- As transições permitidas (de qual branch para qual, em cada tipo) ficam num único lugar, consultado pelos scripts;
  regras e skills citam esse lugar em vez de repetir a tabela. Entram só os fluxos deste plano, nenhum fluxo genérico
  de Git.

### O tipo da branch vem do nome

- "se ela termina em qa, tem que ser qa / se ela termina em main, tem que ser a main / se ela começa com feat, doc,
  etc, apenas para developer". Prefixo, no mesmo padrão de `feat/`.

| Branch | Nasce de | Entra em |
| --- | --- | --- |
| `feat/`, `docs/`, `fix/`, `refactor/`, `chore/`... | `developer` | só `developer` |
| `fix-qa/<descrição>` | ponta da `qa` | só `qa` |
| `fix-main/<descrição>` | ponta da `main` | só `main` |

- O script trava em três pontos:
  - Criação: o script cria a branch e escolhe a base pelo nome; a sessão não escolhe.
  - Commit: confere se o nome bate com a base.
  - Merge: confere que a branch só traz commits dela mesma, sem nada de outra branch permanente (um `fix-qa/` que
    carregue algo da `developer` é recusado).

### Desenvolvimento normal

- A branch de trabalho sai de `developer`, com as entradas no `Unreleased` e revisão; aprovada, o merge e o push vão
  só para `developer`.
- Um merge nunca leva, por consequência, a merge em `qa` ou `main`, a tag ou a publicação.
- O desenvolvimento normal não ganha nenhum passo.

### Versões e tags

- Cada repositório mantém o formato de versão que já usa; o `rc` dos exemplos é ilustração.
- Em `developer`, as entradas ficam no `Unreleased`, sem número e sem tag.
- A seção `[x.y.z-rcN] - AAAA-MM-DD` nasce na publicação em qa e é renomeada no lugar a cada novo `rcN` do mesmo ciclo.
- Toda publicação de `qa` tem uma tag.
- Uma tag publicada (`vx.y.z-rcN` ou `vx.y.z`) nunca é movida, sobrescrita, apagada ou reaproveitada; uma nova
  publicação da mesma versão candidata recebe um novo `rcN`.
- Vários repositórios: uma publicação nomeia cada repositório que participa, com a versão e a tag de cada um, sem supor
  a mesma versão para todos. Todo repositório cujo código entra no que é publicado (SDKs e bibliotecas inclusive) fica
  com uma tag no commit que entra, no padrão dele: "o que importa aqui nem é o nome, é o hash do commit".
- Versão proporcional à mudança: um projeto sem alteração desde a última versão publicada, incluindo suas dependências
  e configurações relevantes, reutiliza a versão e a tag existentes. Nenhum commit, versão, tag ou artefato
  redundante.

### Publicação em qa

- Ao terminar uma sequência (testes e2e ou evolução de uma aplicação), a sessão pede a revisão com intenção de
  publicação.
- Quando a publicação de um projeto em qa é pedida, todos os projetos de que ele depende sobem para qa junto: libs,
  mods, kits, SDKs etc.
- As dependências, diretas e transitivas, vêm das ferramentas nativas, dos manifestos e das configurações de cada
  tecnologia, cruzadas só com os projetos que existem no workspace. Nenhum cadastro paralelo de dependências. A ordem
  de publicação segue o grafo de dependências.
- No fluxo de revisão, a sessão confere versões, `CHANGELOG.md`, dependências e a compatibilidade entre os repositórios; faz o commit de
  versão (o `Unreleased` vira a seção `rc`); roda a suíte completa; passa pela revisão; faz o push da `developer`;
  promove `developer` para `qa`; cria a tag; faz o push da `qa` e da tag; e guarda o id do commit a publicar. A `main`
  não anda.
- A sessão finaliza sua branch, cria uma nova branch de trabalho para o deploy e faz o deploy em qa a partir desse
  commit; depois roda as conferências e registra a publicação.
- Publicar em qa não homologa a versão: `developer` segue recebendo merges sem mexer na versão em homologação.

### Publicação em produção

- Só com pedido explícito do humano, que confirma qual `rcN` foi homologada. Sem isso, é recusada.
- Parte do commit e da tag dessa `rc`, nunca da ponta da `qa`: o que entrou na `qa` depois fica de fora.
- Tira o sufixo `rc`, consolida o `CHANGELOG.md` em `[x.y.z]` e leva à `main`, pelo fluxo de revisão, só esse código
  mais o commit de versão. Nunca há merge de `developer` para `main`.
- Cria e empurra a tag `vx.y.z`, publica, confere, registra e fecha o ciclo.
- As dependências internas da aplicação que ainda estiverem em `rc` também são promovidas para versões definitivas,
  exatamente nas versões usadas na homologação. Essa promoção:
  - respeita a ordem do grafo de dependências;
  - preserva o código homologado;
  - atualiza as referências e os lockfiles dos projetos dependentes;
  - cria as versões e tags definitivas;
  - publica novos artefatos sem sobrescrever nem remover os anteriores;
  - valida as mudanças de versão e de dependências;
  - pode ser retomada com segurança e é idempotente.
- Primeira produção de um repositório cuja `main` tem código que nunca foi para produção: o conteúdo da `main` fica
  exatamente igual ao homologado mais o commit de versão, provado por comparação de árvore, sem reescrever histórico;
  esse código não se perde (já está em `developer`) e um merge seguinte não o desfaz nem o reaplica por engano. Se a
  única saída for reescrever a `main`, a decisão é do humano.

### Artefatos

- O fluxo contempla projetos que publicam pacotes, bibliotecas ou imagens em repositórios de artefatos, como Azure
  Artifacts, GitHub Packages, GitLab Package Registry, Artifactory, Nexus, AWS CodeArtifact, npm, NuGet, PyPI, Maven
  Central e registries OCI.
- Usa os mecanismos de publicação já configurados em cada projeto, sem impor uma ferramenta.
- Não é um gerenciador genérico de pacotes ou artefatos.

### Fix de qa e de produção

- `fix-qa/` nasce da `qa` (o código publicado em qa); `fix-main/`, da `main`. A revisão é contra o destino, e o merge
  vai só para ele, sem publicar e sem promover.
- A publicação do fix: em qa, novo `rcN`, tag, publicação e conferência; a homologação anterior daquela versão deixa
  de valer, e o fix nunca vai sozinho para produção. Em produção, versão de correção, tag, publicação e conferência, só
  com autorização do humano.
- Não existe tag `fix/<versão>`: a base de um fix seguinte é a tag da publicação dele.

### O fix desce com um salto que leva o sha no nome

- "depois do merge com qa ou main: ele cria uma branch de trabalho e remove o fix da branch pai / branch do fix:
  fix-qa/login-timeout / branch do merge: fix-qa-0df4a5/login-timeout / sem esse re/... estranho / assim resguardamos
  qualquer fragilidade e um erro na main".
- Exemplo: `fix-qa/login-timeout` passa pela revisão e entra na `qa` no merge `0df4a5`; o script cria
  `fix-qa-0df4a5/login-timeout` para levar o fix para a branch de baixo.
- Destinos: um fix de qa desce para `developer`; um fix de produção, para `qa` e `developer`.
- Cada descida sai da ponta atual do destino, leva a correção adaptada onde o código mudou, reconcilia versão e
  `CHANGELOG.md` (as entradas do fix antes das novas; a versão de dev nunca regride), roda os testes e pede uma revisão
  nova; merge e push só no destino. Nunca há merge solto entre branches permanentes.
- Uma descida que muda uma versão em homologação pede `rcN` novo e nova homologação antes da produção. Aprovar a
  descida não autoriza publicar.
- O fix só termina quando todas as descidas estão mergeadas. Uma branch de trabalho por vez: a `fix-*/` até o merge
  dela, depois cada descida, uma de cada vez.

### Fechamento do ciclo

- Depois da produção publicada e conferida, sem novo pedido, roda um passo automático, determinístico e idempotente por
  repositório:
  - as seções `rc` dessa versão em `developer` e na `qa` viram `[x.y.z]`, com exatamente as entradas publicadas;
  - as entradas posteriores, inclusive as já publicadas em qa numa `rc` posterior, voltam para o `Unreleased` do
    próximo ciclo, cuja primeira publicação em qa começa no `rc1`;
  - as referências de versão entre repositórios são atualizadas, quando existirem.
- Exemplo: antes, `main` em `1.4.0`, `qa` em `1.4.1-rc2` homologada, `developer` com entradas novas; depois, `main` em
  `1.4.1`, `qa` com a `[1.4.1]`, `developer` com o `Unreleased` do ciclo `1.4.2`, cujo próximo qa é `1.4.2-rc1`.
- Nada é perdido, duplicado ou marcado como publicado sem ter sido; as tags existentes ficam intactas; nenhuma versão
  regride; nenhuma versão vazia é criada; nenhuma publicação nova acontece. Rodar de novo não muda nada. As mudanças
  entram por branch, revisão e merge.

### Retomada, registro e encerramento

- Antes de agir, cada passo da adoção, da produção e do fechamento confere o estado (se a `qa` já existe, se a tag já
  existe no mesmo commit, se a seção já foi renomeada) e continua de onde parou. Nunca duplica tag nem muda uma versão
  já fechada. Um estado que não bate com nenhum passo para e vai ao humano.
- Cada publicação registra o ambiente, os repositórios, as versões, as tags, os commits, o resultado da publicação e das
  conferências e, em produção, a referência da homologação. Uma publicação que falha nunca é registrada como implantada,
  e uma tag sozinha não prova publicação.
- Ao final de cada operação, todos os commits produzidos estão no remoto, nas branches de origem e de destino que se
  aplicam, e não sobra nada pendente da operação: alteração, commit, tag, artefato ou descida. O encerramento é validado
  de forma determinística.

### Modelo de execução

- Neste workspace não há sessões especializadas permanentes: todo o fluxo acontece na mesma sessão, respeitando os
  mecanismos de revisão, autorização e proteção que já existem. "Revisora" neste plano é o passo de revisão da sessão
  (`/merge`, `/caw-merge`), não outra sessão.
- Nenhuma sessão especializada nova.

### Adoção

- Cada repositório ganha a `qa` no remoto, e o fluxo inteiro vale a partir daí.
- Um repositório com código em qa ganha a `qa` no commit desse código, achado só lendo (tags `rc`, tags de imagem do
  ambiente, branches de fix publicadas) e listado nas notas. Um repositório sem nada em qa ganha a `qa` na ponta da
  `main`.
- As `qa` são criadas e empurradas pelo fluxo de revisão, logo depois do merge desta entrega. A `main` não anda, nenhum histórico é
  reescrito e nenhuma base volta para trás.
- Na mesma entrega, cada regra, skill, agente, script, hook e documento que supõe o fluxo de hoje passa para o novo, e
  o que ficar contraditório ou obsoleto sai.

### O humano nunca é barrado

- "só não pode evitar que eu faça na mão se precisar / eu sempre posso chamar o git na mão em um terminal, isso não
  pode parar de permitir".
- Nenhuma camada recusa o humano fora de uma sessão do Claude Code: a facade entra no PATH só pelo env do Claude Code; o
  guard só existe dentro do Claude Code; os hooks saem na hora quando o comando não vem de uma sessão (no desenho de
  origem, com `CLAUDE_CODE_CHILD_SESSION=1` e com `GIT_GATE_OVERRIDE=human`).
- Um `!` dentro de uma sessão roda no ambiente dela, e aí vale o `GIT_GATE_OVERRIDE=human`.

### Prova, sem publicação real

- Nenhum recurso de nuvem é criado, alterado ou apagado, e não há publicação real. Os fluxos são provados em
  repositórios descartáveis, com um remoto local e um publicador falso.
- Os cenários dos critérios de origem: merge normal (só `developer` anda); primeira publicação em qa; duas publicações
  em qa no mesmo ciclo (`rc1` intacta, seção renomeada); primeira produção com a `main` à frente (comparação de árvore);
  produção com commits na `qa` depois da `rc` homologada; as tentativas recusadas (produção sem homologação, merge de
  `developer` para `main`, merge para `qa` fora de uma promoção, base movida fora do fluxo de revisão, tag publicada
  movida ou apagada); interrupção em cada passo e retomada; fix de qa e de produção; descidas com e sem conflito; os
  casos do fechamento de ciclo e a segunda execução sem mudança; três repositórios em versões diferentes, um SDK sem
  mudança; registro de uma publicação que falha e de uma que passa; busca pelo fluxo antigo sem sobras.

### Plano e divisão do trabalho

- Antes de qualquer mudança, a sessão apresenta ao humano cada componente afetado e o que muda nele, as inconsistências
  e os riscos da transição, a ordem das etapas, e cada oportunidade achada fora do pedido (necessária, débito ou
  melhoria), sem ampliar o escopo; só implementa depois da aprovação.
- Primeiro o fluxo: o tipo pelo nome, os saltos com sha, a `qa` sob demanda e as travas. Depois, separado, a facade,
  porque depende da tabela de tipos; juntos ficariam grandes demais para revisar bem.

## Orientações finais

1. Avalie esta proposta antes de agir sobre ela.
2. Pergunte quando houver dúvida.
3. Pesquise as boas práticas na web só com termos genéricos: nunca o nome de uma empresa, cliente ou projeto, um
   caminho ou uma URL interna numa busca.
4. Não se prenda só a este texto: evolua a ideia e proponha melhorias.
5. As lacunas encontradas:
   - "remove o fix da branch pai": o que se remove, a branch `fix-qa/<descrição>` do remoto depois do merge, ou depois
     da última descida?
   - Um fix de produção desce para `qa` e `developer` em duas descidas a partir da `main` (`fix-main-<sha>/` para cada
     uma), ou em cadeia (`main` → `qa` → `developer`)?
   - A promoção para qa, com push de `developer`, `qa` e tag: o pedido de publicação da sessão já conta como a ordem do
     dono que a regra dura "um merge numa base sem a ordem do dono" exige (`.claude/rules/security.md`, e a do produto),
     ou o dono digita o comando da promoção, como hoje digita `/merge`?
   - Na produção, o artefato definitivo é o mesmo binário ou imagem da `rc` homologada, só com a versão definitiva
     (re-tag), ou um novo build do código homologado?
   - Quais "configurações relevantes" contam como mudança na versão proporcional (arquivos de build, `.env.example`,
     compose, CI)?
   - Qual é o "deploy em qa" de cada lado: neste repositório, que não tem deploy, uma pré-release do produto (tag e
     release do GitHub como pré-release), uma instalação de teste, ou nada; num projeto, o `/docker-deploy` ou outro
     comando?
   - O formato do `rc` aqui: `vX.Y.Z-rc.N` (SemVer) ou `vX.Y.Z-rcN`?
   - A seção `## [X.Y.Z] - Unreleased` de hoje já nomeia a versão: passa a ser um `Unreleased` sem número, como no texto
     de origem, ou fica como está?
   - `/merge --main` e `/caw-merge --main` hoje levam `developer` direto para `main`: viram dois comandos
     (`developer → qa` e `qa → main`), e o `--hotfix` vira o `fix-main/`?
   - Os nomes de hoje (`fix/<slug>` do hotfix, `fix/<slug>-developer`, `fix/release-vX-Y-Z`) saem em favor de
     `fix-main/`, do salto com sha e do commit de versão?
   - A pasta `maintainers/requests/qa/` (e `custom/requests/qa/` no produto) já quer dizer "na `developer`, sem
     release": muda de nome ou de sentido com a branch `qa`?
   - Onde fica o registro de publicação, que não existe aqui: um arquivo no repositório, no `custom/` do produto, ou o
     `CHANGELOG.md`?
   - A "qa sob demanda" e as "travas da seção 6" da revisão não vieram nos textos: o que elas dizem além do que está
     aqui?
   - A facade e o guard de git não existem aqui: entram neste plano como segunda etapa ou num plano à parte?
   - Que tag levam POCs e ferramentas, e por qual comando?
   - Uma dependência sem mudança reutiliza a versão e a tag, mas a branch `qa` dela anda até essa tag, ou fica como
     está?
   - A adoção neste repositório: a `qa` nasce na `main` (`v0.1.0`), já que não há nada em qa?
   - Relação com os pedidos pendentes: `qa-validation-on-developer.md` (o desenho do `--qa`, que espera esta
     discussão), `release-main-sha-check.md`, `merge-main-all-projects.md` e `merge-queue.md` mudam o release e o
     merge; este plano vem antes, depois, ou os absorve?

---

## Problema

Hoje só existem `developer` e `main`: não há onde homologar uma versão sem que ela já seja a de produção, um hotfix
desce por um merge da `main` inteira, e quase todas as decisões de fluxo (qual base, qual destino, quando pôr tag)
estão em texto de regras e skills que a LLM interpreta. Um fluxo `developer → qa → main` com versões candidatas, fixes
por ambiente e descidas em cadeia precisa nascer determinístico: decidido por scripts e protegido por facade, guard e
hooks, com o humano livre fora da sessão.

## Opções

- **A. Só regras e skills:** a LLM segue a tabela de transições escrita. Barato, mas não determinístico: uma sessão que
  erra a base passa.
- **B. Scripts e gate, sem facade:** os comandos do fluxo decidem e recusam, mas um `git` direto da sessão ainda pode
  mover uma base. Determinístico só para quem usa o script.
- **C. Uma fonte única de transições, consultada por scripts, facade, guard, hooks e skills (recomendada):** toda
  operação de git da sessão passa pela mesma tabela; o humano fora da sessão não é tocado. É o que as respostas pedem
  ("o Git Flow deve nascer com suas proteções operacionais completas").

## Recomendação

Opção C, numa entrega só, com a facade dentro (resposta 14). O pedido é `maintainers/requests/git-flow.md`.

## Desenho

- **Fonte única:** uma tabela de tipos de branch (prefixo, base, destino, descida) e de operações permitidas por base,
  lida por facade, guard, hooks, scripts e skills, no produto e na manutenção (as camadas por `@`).
- **Skills:** `/merge` sem parâmetros (revisa e integra; destino pelo tipo da branch); `/promote qa` (última versão da
  `developer`) e `/promote main` (última versão da `qa`); `/bugfix qa` e `/bugfix main`; correção na `developer` por
  pedido comum, em `fix/`. Na manutenção, `/caw-merge`, `/caw-promote` e `/caw-bugfix` como camadas.
- **Autorização:** branches, commits, merges, pushes e tags andam sozinhos dentro do fluxo; só a publicação efetiva é do
  humano, que pede a promoção pela skill e conclui a publicação a partir da branch de deploy.
- **Testes nas promoções:** `/promote qa`, só build e testes unitários dos projetos envolvidos; `/promote main`, as
  suítes completas do que mudou desde a última produção e do que depende disso, seguindo mesmo quando uma falha, com o
  resultado consolidado; tudo antes da entrega da branch de deploy. Uma regra só, sem duplicação.
- **Alcance:** a manutenção (este repositório) e os projetos de `projects/`; o próprio workspace instalado do produto,
  não. POCs e ferramentas de `custom/` viram repositórios próprios, com tag em cada versão publicada.

## Decisões

- D-1 (resposta 1): toda branch de trabalho é temporária e sai do remoto depois do merge confirmado; a referência
  permanente de uma publicação é a tag; os shas de descida e retomada são registrados antes da remoção.
- D-2 (resposta 2): descida em cadeia, só da correção: fix de qa `qa → developer`; fix de produção
  `main → qa → developer`, cada salto adaptado ao código do destino.
- D-3 (resposta 3): branches, commits, merges e tags automáticos dentro do fluxo, sem autorização intermediária; só a
  publicação efetiva exige o humano, e o pedido de publicação parte dele pela skill. Muda as regras duras de hoje
  (`main`, tag e release confirmados um a um; tag só quando o humano pede) por esta decisão.
- D-4 (resposta 4): um fix que envolve vários projetos é uma unidade de publicação, com branches de mesmo nome em cada
  repositório e descidas de todos; a versão de referência dos artefatos é a da `developer` (reutilizada se já for a
  definitiva da `main`, promovida se não); composição validada antes dos merges; nada muda durante o deploy.
- D-5 (resposta 5): promover é decisão só do humano, mesmo para uma mudança só de documentação; a detecção de mudanças
  só decide quais dependências atualizar.
- D-6 (respostas 6 e 17): a manutenção segue o fluxo (`developer`, `qa`, `main`); o workspace instalado do produto,
  para si, não; os projetos de `projects/`, sim. Mecanismo de publicação de cada projeto, sem deploy universal;
  ambiente temporário não é QA.
- D-7 (resposta 7): o formato de versão já estabelecido, sem convenção nova. (assumido) Como hoje não há `rc`, a forma
  SemVer de pré-release, `vX.Y.Z-rc.N`, aqui e onde o projeto não tiver a sua.
- D-8 (resposta 8): `Unreleased` sem número durante o desenvolvimento; a versão nasce na promoção ou no fix.
- D-9 (resposta 9): `/merge` sem parâmetros; `/promote [qa|main]`; `/bugfix [qa|main]`; nenhuma skill de correção na
  `developer`. A skill de promoção lista os projetos com algo a promover e o humano escolhe quais (resposta 5); as
  dependências entram pelo grafo. (assumido) A branch de deploy chama-se `deploy-qa/<versão>` ou `deploy-main/<versão>`.
- D-10 (resposta 10): nomes incompatíveis substituídos (`--main`, `--hotfix`, `fix/<slug>-developer`,
  `fix/release-vX-Y-Z`); branches e tags históricas intocadas; tipos centralizados.
- D-11 (resposta 11): (assumido) `requests/qa/` mantém o sentido ("integrado, ainda não em produção") e vai para
  `done/` em `/promote main`; nada muda só pela coincidência do nome.
- D-12 (resposta 12): a branch de deploy chega pronta (código, dependências, validações, merges, versões e tags) e não
  recebe código; preservado o mecanismo de publicação e registro de hoje; versão preparada, tagueada e publicada são
  estados distintos.
- D-13 (resposta 13): `qa` sob demanda e as três travas (criação, commit, merge); código já publicado em QA respeitado
  na adoção; humano livre fora da sessão.
- D-14 (resposta 14): facade e guard nesta entrega, com a mesma fonte de verdade. A melhoria I-1 (dividir) sai.
- D-15 (resposta 15): ferramentas do mantenedor seguem o fluxo do mantenedor; POCs e ferramentas de `custom/` viram
  repositórios git próprios, com as exclusões no `.gitignore` do pai, preservando código, histórico e configuração, e
  tag obrigatória em cada versão publicada.
- D-16 (resposta 16): dependência sem mudança reutiliza versão e tag, sem branch andando nem nada redundante; uma
  dependência `rc` promovida atualiza os consumidores.
- D-17 (testes): `/promote qa` só build e unitários; `/promote main` suítes completas proporcionais, sem parar na
  primeira falha (definido pelo dono). (assumido) O mecanismo dessa prova é o do release de `test-the-difference`, que
  vem antes.
- D-18 (resposta 18, confirmada pelo dono em 2026-12-04): `release-main-sha-check` e `merge-queue` ficam e rodam
  antes, e as garantias deles valem em `/merge`, `/promote` e `/bugfix`; o `/merge --sweep` do `merge-queue` vira
  `/merge-sweep` (assumido), porque `/merge` perde os parâmetros. `merge-main-all-projects` é absorvido: a listagem
  dos projetos com escolha, a parada por trabalho pendente ou BLOCKER, a versão por projeto, o script determinístico
  de `projects/`, os conflitos entre projetos e a prova gravada numa instalação de teste entram no pedido.
  `qa-validation-on-developer` é substituído: cada request de `requests/qa/` registra a `rc` em que entrou em QA, e
  `/promote main` registra o estado de cada critério de aceite. Os dois foram para `done/` com uma nota.
- D-19 (aviso W-2 da revisão, 2026-12-04): "A liberação é exclusiva do humano". A sessão nunca usa a liberação, nem
  direta nem indiretamente (comando, variável de ambiente, script, arquivo que ela escreve, subprocesso); o humano
  segue livre num terminal e com `!`.
- D-20 (aviso W-3): a regra da primeira produção (árvore da `main` igual à `rc` homologada mais o commit de versão,
  sem reescrever histórico, reescrita só por decisão do humano) entra no pedido com um critério de aceite.
- As melhorias não aceitas ficam fora: I-1, dividir em dois pedidos e a facade à parte (recusada pela resposta 14);
  I-2, toda produção, não só a primeira, provar por comparação de árvores que a `main` é a `rc` homologada fora os
  arquivos de versão; I-3, promover uma imagem pelo digest (nova tag no mesmo artefato) em vez de um build novo; I-4,
  um status por repositório (pontas das três branches, última `rc`, `rc` homologada, descidas pendentes) como a
  checagem do encerramento; I-5, uma descida pendente bloquear a próxima promoção para qa do repositório.

## Plano de execução

Etapa 1 do pedido `maintainers/requests/qa/git-flow.md` (2026-12-04), escrito sobre o código do clone
`tmp/work/2026-12-04-git-flow/`. O pedido é a lei: o que este plano propõe diferente dele está em "Divergências
(avisos)", no fim, e só vale se o dono aceitar. Nenhum código mudou nesta etapa. Cada afirmação sobre o código de hoje
cita `caminho:linha` lido; as contagens de consumidores vêm de uma busca (Grep) no clone.

### 1. Componentes afetados

#### Produto (`workspace/`)

| Componente | Hoje (código lido) | O que muda | Arquivos |
| --- | --- | --- | --- |
| Fonte única e motor das travas | Não existe. A base sai de `base_of` (`scripts/aiwp-cmds.sh:662`), o nome passa por uma regex genérica `^[a-z]+/...` (`scripts/aiwp-cmds.sh:631`) e as bases protegidas são `developer\|main\|master` (`scripts/aiwp-cmds.sh:198`) | Uma tabela de dados (seção 2) e um CLI que responde às três travas e classifica uma ref; todo o resto lê dele | novos `scripts/git-flow.json`, `scripts/git-flow.py`, `scripts/tests/test_git_flow.py` |
| Hooks git dos clones | `post-commit`, `post-rewrite`, `post-merge`, `pre-push` (`scripts/aiwp-cmds.sh:280-289`). O `pre-push` só recusa `refs/heads/` de `developer\|main\|master` (`scripts/aiwp-cmds.sh:385-389`): uma tag ou outra ref sai, apenas escaneada | `pre-commit` com a trava de commit (nome × base); `pre-push` recusa `qa`, `main`, `developer`, tag, `deploy-*` e qualquer ref que não seja a branch do clone; as travas novas saem na hora fora de uma sessão (BR-6); a varredura de segredos fica como está | `scripts/aiwp-cmds.sh` (`write_hooks`, `cmd_prepush`) |
| `open` | `--from-main` cria `fix/<slug>` a partir da `main` (`scripts/aiwp-cmds.sh:31-36`, `626-628`); base `developer`, senão `main` (`scripts/aiwp-cmds.sh:21`) | A base vem do nome, pelo motor (trava de criação): `fix-qa/` da `rc` mais nova da `qa`, `fix-main/` da última versão da `main`; `--from-main` sai; os prefixos com hífen só entram pelos scripts do fluxo | `scripts/aiwp-cmds.sh` |
| Gate, fases 1 e 2 | A fase 1 julga contra `aiwp.base` e recusa num hotfix um commit da `developer` (`scripts/aiwp-gate.sh:312-329`, `530`); bloqueio de "hotfix pendente" (`scripts/aiwp-gate.sh:271-307`, `509-515`, `711-713`); a fase 2 faz fast-forward e push da base e apaga a branch, menos a da normalização (`scripts/aiwp-gate.sh:721-731`) | Destino pelo tipo da branch; a trava de merge geral ("só commits próprios, nada de outra permanente"), generalizando `require_no_developer_work`; o bloqueio de hotfix sai (a descida em cadeia o substitui); shas registrados antes de apagar a branch (BR-26); checagem de encerramento no fim (BR-27) | `scripts/aiwp-gate.sh` |
| Release e hotfix de hoje | `release`, `hotfix`, `hotfix-tag`, `hotfix-down` (`scripts/aiwp-gate.sh:801-996`), despachados em `scripts/aiwp-gate.sh:1405-1408` e `scripts/aiwp-cmds.sh:1399` | Saem. Entram os passos de `/promote` e `/bugfix` num script novo: promoção, versão, tag no sha julgado, branch de deploy, fechamento de ciclo, descida, adoção (`qa --create`, como `developer --create`, `scripts/aiwp-gate.sh:96-100`), reaproveitando `tag_check` e `tag_publish` (`scripts/aiwp-gate.sh:747-795`) | novo `scripts/aiwp-flow.sh`; `scripts/aiwp-gate.sh`, `scripts/aiwp-cmds.sh` |
| Leitura de `projects/` (BR-37), versões (BR-13 a BR-15) e grafo (BR-16) | `aiwp-project-state.sh` lê o marcador e o "hotfix pendente" (`scripts/aiwp-project-state.sh:34-46`); não há grafo nem motor de changelog | Scripts determinísticos, sem modelo: projetos, repos, repo raiz, versões, `Unreleased`, trabalho pendente, `<project>`; grafo pelas ferramentas nativas cruzado com `projects/`; renomear `Unreleased` → `[X.Y.Z-rc.N]` → `[X.Y.Z]`, numerar `rc.N`. O campo `hotfix` do porcelain vira "descida pendente" num campo novo no fim (o contrato: campos novos só no fim, `scripts/aiwp-project-state.sh:46`) | novos `scripts/flow-projects.py`, `scripts/flow-deps.py`, `scripts/flow-version.py`; `scripts/aiwp-project-state.sh` |
| Guard (`guard-bash`) | Nega git que escreve em `projects/` ou no núcleo (`scripts/guard-bash.py:903-957`); pergunta antes de `release`, `hotfix`, `hotfix-tag`, `hotfix-down` (`scripts/guard-bash.py:984-1015`, `scripts/guard-bash.sh:84-85`); nega mudar `CLAUDECODE`/`CLAUDE_CODE_SESSION_ID` e escrever `.history/merge-orders/` (`scripts/guard-bash.py:2324-2344`) | As perguntas de release e hotfix saem (BR-8); nega `GIT_GATE_OVERRIDE` vindo da sessão em toda forma que o leitor de linha já segue (prefixo, `export`, `env`, `bash -c`, heredoc, arquivo que a linha escreve e roda), no padrão de `SESSION_VARIABLES`; nega o git direto que move `qa`, `main` ou uma tag num clone. A lógica nova num módulo próprio: o arquivo tem 3648 linhas | `scripts/guard-bash.py`, novo `scripts/guard_flow.py`, `scripts/guard-bash.sh` (`--help`) |
| Hook novo de escrita | Não há hook em `Write`/`Edit` (`rules/agents/settings.json:57-79`) | `PreToolUse` `Write\|Edit\|NotebookEdit` que nega conteúdo com `GIT_GATE_OVERRIDE` (AC-4: um arquivo que a sessão escreve e outro comando lê) | novo `scripts/guard-write.sh`; `rules/agents/settings.json` |
| Facade | Não existe; o `env` das settings só tem `CLAUDE_CODE_SUBAGENT_MODEL` (`rules/agents/settings.json:14-16`) | Um `git` de fachada que, só dentro da sessão (`CLAUDECODE`), consulta o motor e recusa o movimento proibido; com `GIT_GATE_OVERRIDE=human`, passa. Entra no `PATH` pelo `setup-claude.sh` do `SessionStart` (`rules/agents/settings.json:80-93`), por `CLAUDE_ENV_FILE`, que também desfaz um `GIT_GATE_OVERRIDE` herdado do terminal | novo `scripts/facade/git`; `scripts/setup-claude.sh` |
| Ordem do humano | O hook grava `/merge` com alvo `work`, `main <project>` ou `hotfix <project>` (`scripts/session-title.py:21-30`, `216-246`); a fase 2 exige a ordem (`scripts/aiwp-gate.sh:621-670`) | `/merge` sem alvo; `/promote` e `/bugfix` também gravam ordem (alvo `qa` ou `main`); os passos sob a ordem não perguntam (BR-8); o aviso de hotfix pendente (`scripts/session-title.py:360-376`) vira "descida pendente" | `scripts/session-title.py`, `scripts/aiwp-gate.sh` |
| Permissões geradas | `core_allow`: `open`, `status`, `push`, `up`, `down` (`scripts/setup-claude.sh:61-68`) | + os subcomandos do fluxo, que já exigem a ordem do humano | `scripts/setup-claude.sh` |
| Skills | `/merge` com `--main` e `--hotfix` (`rules/skills/merge/SKILL.md:3-4`; "Release" `40-78`; "Hotfix" `80-107`) | `/merge` sem parâmetro (só o merge de trabalho, destino pelo tipo); novas `/promote` e `/bugfix`; `/merge-sweep` conforme E-2; `request` (1 menção) e `normalize-projects` (a adoção) | `rules/skills/merge/`, novos `rules/skills/promote/` e `rules/skills/bugfix/`, `rules/skills/request/`, `rules/skills/normalize-projects/` |
| Regras | `git.md`: autorização (`rules/git.md:12`, `14`), área de trabalho (`21`, `25-26`), gate (`39-41`), pedidos (`106-107`, `111`). `security.md`: lista fechada (`rules/security.md:14`), linhas `19` e `21`. `docs.md`: `/merge --main` data a seção, `--hotfix` faz o patch (`rules/docs.md:27-28`) | O fluxo novo apontando para a fonte (sem repetir a tabela); na lista fechada entram as travas do fluxo e a BR-7, e saem as confirmações uma a uma (Autorizações do pedido); `Unreleased` sem número e as seções `rc` | `rules/git.md`, `rules/security.md`, `rules/docs.md`, `rules/review.md` (revisão final por projeto, BR-38), `rules/quality.md` (a regra única dos testes de promoção, BR-20), `AGENTS.md`, `rules/assisted.md` |
| Núcleo obrigatório | `skills: merge, commit, request`; os hooks e scripts listados (`rules/manifest.json:5-9`) | Conforme E-8 | `rules/manifest.json` |
| Camada custom e migração | O esqueleto não fala de `pocs/` nem `tools/` (`scripts/aiwp.sh:1373-1411`); as migrações são aplicadas por `/normalize-projects` (`migrations/README.md:8-16`) | README do esqueleto (o sentido de `qa/` e `done/`; POCs e ferramentas como repos próprios); migração nova: `qa` na adoção, POCs e ferramentas em repos próprios, ignorados pelo pai | `scripts/aiwp.sh`, novo `migrations/<versão>.md`, `migrations/README.md` |
| Instaladores | `install.sh:411` e `scripts/aiwp.sh:245-252`, `269` só aceitam `vX.Y.Z` | Nada no código: uma `rc` nunca é instalada nem oferecida por `aiwp update`; entram testes que provam isso | `scripts/tests/aiwp/` |
| Documentação | `docs/usage.md` (9 menções do fluxo antigo), `README.md` (3), `scripts/README.md` (3), `docs/overview.md` | O fluxo novo; um registro de decisão do git flow | `docs/`, novo `docs/decisions/0006-git-flow.md` |

#### Manutenção

| Componente | Hoje (código lido) | O que muda | Arquivos |
| --- | --- | --- | --- |
| `/caw-merge` | `--main` e `--hotfix` (`.claude/skills/caw-merge/SKILL.md:3-4`); "Release" (`103-173`), com `main`, tag e release do GitHub perguntados um a um (`169-172`); "Blocked" (`175-182`); "Hotfix" (`184-246`) | Sem parâmetro, camada do `/merge` novo; "Release", "Blocked" e "Hotfix" saem; o passo 5 de `release-main-sha-check` (o commit só de achados reroda a suíte, não a revisão) entra aqui (seção 4) | `.claude/skills/caw-merge/SKILL.md` |
| `/caw-promote`, `/caw-bugfix` | Não existem | Camadas sobre `/promote` e `/bugfix`: um produto, sem pergunta de projeto (BR-11) | novos `.claude/skills/caw-promote/`, `.claude/skills/caw-bugfix/` |
| `tests/caw-work.sh` | Tipos fixos em `open` (`tests/caw-work.sh:40`); o `pre-push` recusa `developer`, `main`, tag, ref fora de `refs/heads/` e force (`tests/caw-work.sh:143-149`) | `open` pega a base pelo motor do produto; o `pre-push` também recusa `qa` e `deploy-*`; as travas novas saem fora da sessão | `tests/caw-work.sh`, `tests/test-caw-work.sh` |
| Proteção da raiz | Só os hooks de índice e de idioma (`.claude/settings.json:14-31`); `ask` em `git push *`, `gh release *`, `gh pr merge *` (`.claude/settings.json:55-61`) | Guard da raiz (`PreToolUse` `Bash`) usando o módulo de fluxo do produto; facade pelo `SessionStart` da raiz; o hook de escrita da BR-7; os pushes do fluxo por script, sem pergunta (BR-8); o `ask` de `git push *` fica para o push fora do fluxo | `.claude/settings.json`, novo `tests/caw-guard.py` (fino, chama `workspace/scripts/guard_flow.py`) |
| Regras `.claude/rules/` | `git.md` (Mapping de `--main`/`--hotfix`; "Remote": `developer` e `main`, tags só por `--main`); `security.md` (linhas de `developer`/`main` e das confirmações); `docs.md` e `process.md` (release por `/caw-merge --main`); `review.md` ("at a release"); `models.md` (traduções por release) | `qa` e as skills novas nas linhas e no Mapping; tags e `main` só pelo fluxo | `.claude/rules/*.md` |
| `CLAUDE.md` da raiz | "Only the product is released, through `/caw-merge --main`" ("The maintenance process", passo 6); a lista dos hooks da raiz ("No product hook runs here") | O fluxo novo e os hooks novos da raiz | `CLAUDE.md`, `.claude/assisted.md` (2 menções), `.claude/skills/caw-request/SKILL.md` (1) |
| Documentos e ciclo dos pedidos | `docs/releases.md` (7 menções), `docs/maintenance.md` (3), `docs/getting-started.md` (3), `docs/translations.md` (1); `maintainers/requests/README.md:17` (`done/` por `/caw-merge --main`) | `done/` por `/caw-promote main`; o resto do fluxo | `docs/`, `maintainers/requests/README.md` |
| Testes e fixtures | `tests/check.sh` (1), `tests/review-fixtures.sh`, `tests/review-fixtures/f09.md`, `tests/test-review-fixtures.sh` | Os nomes novos | `tests/` |
| Changelogs | `workspace/CHANGELOG.md:5`: `## [0.2.0] - Unreleased` | `## [Unreleased]`, escrito só pelo `/caw-merge` deste pedido (`CLAUDE.md`, passo 6) | os dois changelogs |
| Adoção deste repositório | Sem `qa` | `qa` em `main` (`v0.1.0`) logo depois do merge, com as notas no bloco "Execution" (BR-30) | — |

### 2. A fonte de verdade

| Item | Decisão |
| --- | --- |
| Formato | JSON só de dados, sem lógica, lido por um CLI Python (`python3 -I`, só biblioteca padrão) |
| Local | `workspace/scripts/git-flow.json` e `workspace/scripts/git-flow.py`; a manutenção lê os mesmos arquivos, presentes na raiz e em todo clone |
| Conteúdo | As permanentes (`developer`, `qa`, `main`) e o que cada uma aceita (merge de qual tipo, promoção, tag `rc` ou final, fechamento de ciclo, descida); os tipos por prefixo, com base, destino e descida: ordinário `^[a-z]+/` (qualquer tipo de commit, base e destino `developer`), `fix-qa/`, `fix-main/`, `fix-qa-<sha>/`, `fix-main-<sha>/`, `deploy-qa/`, `deploy-main/`; o formato padrão `vX.Y.Z-rc.N`; o alcance (repos de `projects/` e este repositório; nunca `custom/`, um POC ou uma ferramenta) |
| O que o CLI responde | `type <branch>`, `base <branch>`, `check-create <branch> <início>`, `check-commit <branch> <base>`, `check-merge <branch> <destino> <faixa>`, `check-ref <ref> <antigo> <novo>` (movimento de permanente ou tag), `table` (a tabela legível, para regras e skills) |
| Quem lê | `aiwp-cmds.sh` (`open`, hooks dos clones), `aiwp-gate.sh` e `aiwp-flow.sh` (merge, promoção, fix, adoção), `guard_flow.py`, `scripts/facade/git`, `tests/caw-work.sh`, o guard da raiz; regras e skills citam `python3 -I scripts/git-flow.py table`, nunca copiam a tabela |
| Quem muda | Só um pedido; o arquivo entra no núcleo obrigatório (E-8) |

### 3. Etapas, em ordem

Todas no mesmo clone e na mesma branch de trabalho, com um único `/caw-merge` no fim (A-1): a `developer` nunca fica com
meio fluxo. Cada etapa fecha com seus testes de unidade e cenários e um `bash tests/check.sh --base origin/developer
--i18n-pending`, depois de trazer a `origin/developer` (sessões paralelas). As provas são sempre em repositórios
descartáveis com remoto local (`git init --bare` numa pasta temporária do teste) e um publicador falso (`AIWP_PUBLISH_CMD`
que só grava a chamada, como `AIWP_GH` já substitui o `gh`, `scripts/aiwp-gate.sh:142`): nenhuma publicação real (AC-15).
A suíte nova é `scripts/tests/git-flow/test-git-flow.sh`, com um grupo de cenários por etapa.

| Etapa | Objetivo | Arquivos principais | Prova (AC, BR) | Esforço | Paralelo |
| --- | --- | --- | --- | --- | --- |
| 2a. Fonte e travas | Primeiro um teste curto, num pty da instalação de teste: se o `PreToolUse` dispara num comando `!` e se o `CLAUDE_ENV_FILE` sobrevive a `resume` e `clear` (R-3, R-4). Depois a tabela, o CLI, a trava de criação em `open`, a de commit (`pre-commit`) e o `pre-push` novo | `git-flow.json`, `git-flow.py`, `aiwp-cmds.sh`, `test_git_flow.py`, cenários `locks` | AC-2 (criação e commit), parte de AC-3; BR-2 a BR-5 | high | — |
| 2b. Facade, guard e liberação humana | Facade no `PATH`, o guard do fluxo, o hook de escrita, `GIT_GATE_OVERRIDE` só do humano, as perguntas de release e hotfix fora | `facade/git`, `guard_flow.py`, `guard-bash.py`, `guard-write.sh`, `settings.json`, `setup-claude.sh` | AC-3, AC-4 (cada forma: prefixo, `export`, script, arquivo escrito e lido depois, `bash -c`, `env`, `subprocess` do Python); BR-6, BR-7; `/caw-test-install` (hook e `setup-claude.sh` mudam) | high | com 3 e 4a (caminhos disjuntos) |
| 3. `/merge` sem parâmetro | Destino pelo tipo, a trava de merge no gate, a branch apagada com os shas registrados, a checagem de encerramento, o bloqueio de hotfix fora, a ordem só de `/merge`, a trava por repositório e o log (E-2), o bloco "Execution" só com o que foi visto (seção 4) | `aiwp-gate.sh`, `session-title.py`, `rules/skills/merge/` | AC-1, AC-10, AC-2 (merge); BR-10, BR-26, BR-27 | high | com 2b e 4a |
| 4a. Leitura determinística | Projetos e repos, versões e `Unreleased`, trabalho pendente, grafo de dependências, motor de versão e changelog; só leitura e cálculo, nenhum git que escreve | `flow-projects.py`, `flow-deps.py`, `flow-version.py` e seus testes | AC-16 (lista e mesma saída duas vezes), parte de AC-5; BR-13, BR-14, BR-16, BR-36, BR-37 | high | desde o fim de 2a, com 2b e 3 |
| 4b. `/promote qa` | Escolha dos projetos, conflitos, build e unitários, versão `rc.N`, tag no sha julgado, `qa` por fast-forward, branch de deploy com commits fixos, entrega ao humano, `Published in qa vX.Y.Z-rc.N` nos pedidos de `qa/` | `aiwp-flow.sh`, `rules/skills/promote/` | AC-5, AC-6, AC-9 (promoção qa), AC-16 (parada por pendência); BR-8, BR-9, BR-11, BR-15, BR-17, BR-19, BR-21, BR-22, BR-28, BR-36, BR-38, BR-39 | high | — |
| 4c. `/promote main` | Suítes completas proporcionais (seção 4), dependências `rc` → final com lockfiles, primeira produção por comparação de árvore, `main` protegida (PR e tag depois), fechamento de ciclo idempotente, revisão final por projeto em paralelo, pedidos `qa/` → `done/` com o estado de cada AC | `aiwp-flow.sh`, `flow-version.py`, `rules/skills/promote/`, `rules/review.md` | AC-7, AC-12, AC-9 (produção e fechamento); BR-18, BR-20, BR-29, BR-31, BR-38, BR-39 | high | — |
| 5. `/bugfix` | `fix-qa/` e `fix-main/` da última versão, merge só no destino, `rc.N` novo ou patch, descida em cadeia por `fix-qa-<sha>/` e `fix-main-<sha>/`, vários projetos como uma unidade | `aiwp-flow.sh`, `rules/skills/bugfix/` | AC-8, AC-9 (fix e descida), AC-2 (linhas de fix e descida); BR-12, BR-23 a BR-25 | high | — |
| 6. Adoção, nomes antigos fora, regras e docs | `qa --create` e a migração aplicada por `/normalize-projects`; regras, `AGENTS.md`, docs, núcleo obrigatório, registro de decisão; a busca do fluxo antigo; a rodada gravada de AC-17 numa instalação de teste | `aiwp-flow.sh`, `migrations/`, `rules/`, `docs/`, `rules/manifest.json` | AC-11 (produto), AC-14 (produto), AC-17; BR-1, BR-30, BR-32, BR-33 | high | — |
| 7. POCs e ferramentas de `custom/` | Cada um vira um repositório com seu histórico (`git subtree split` ou `filter-repo` numa cópia, nunca no original até provado), o pai os ignora, tag obrigatória por versão publicada | `migrations/<versão>.md` (seção própria), `aiwp-project-state.sh`, `aiwp-cmds.sh` (`open` de um POC), `aiwp.sh` (esqueleto) | AC-13; BR-34 | high | com 8 |
| 8. Camadas da manutenção e a `qa` daqui | `/caw-merge` sem parâmetro, `/caw-promote`, `/caw-bugfix`, `caw-work.sh`, guard e facade da raiz, `.claude/rules/`, `CLAUDE.md`, `docs/`, os pedidos pendentes alinhados (só texto); a `qa` deste repositório depois do merge | `.claude/`, `tests/`, `docs/`, `CLAUDE.md`, `maintainers/requests/` | AC-14 (manutenção), AC-11 (este repositório), AC-15 (declaração final); BR-10 a BR-12 na manutenção, BR-30, BR-32, BR-33 | high | com 7 |

Ordem: 1 → 2a → (2b ∥ 3 ∥ 4a) → 4b → 4c → 5 → 6 → (7 ∥ 8) → um `/caw-merge`. Cada linha do quadro "Steps and
effort" do pedido fica coberta: a etapa 2 dele é 2a + 2b, a 4 é 4a + 4b + 4c. Em paralelo só com caminhos disjuntos;
`aiwp-cmds.sh` é tocado por 2a, 7 e uma linha de despacho em 4b: 7 vem depois de 4b.

#### Cobertura BR e AC → etapa

| Item | Etapa | Item | Etapa | Item | Etapa |
| --- | --- | --- | --- | --- | --- |
| BR-1 | 2a, 6, 7, 8 | BR-14 | 4a, 4b, 4c, 6, 8 | BR-27 | 3 (usada por 4b, 4c, 5) |
| BR-2 | 2a (lida por todas) | BR-15 | 4a, 4b | BR-28 | 4b, 4c, 5, 6 |
| BR-3 | 2a | BR-16 | 4a | BR-29 | 4c |
| BR-4 | 2a, 3, 4b, 5 | BR-17 | 4b | BR-30 | 6, 8 |
| BR-5 | 2a, 3 | BR-18 | 4c | BR-31 | 4c |
| BR-6 | 2a, 2b | BR-19 | 4b, 4c | BR-32 | 6, 8 (cada etapa tira o que substitui) |
| BR-7 | 2b | BR-20 | 4b, 4c (seção 4) | BR-33 | 6, 8 |
| BR-8 | 2b, 4b, 5, 6, 8 | BR-21 | 4b, 4c | BR-34 | 7 |
| BR-9 | 4b | BR-22 | 4b | BR-35 | 3, 4b, 4c, 5, 8 (seção 4) |
| BR-10 | 3, 8 | BR-23 | 5 | BR-36 | 4a, 4b |
| BR-11 | 4b, 4c, 8 | BR-24 | 5 | BR-37 | 4a |
| BR-12 | 5, 8 | BR-25 | 5 | BR-38 | 4b, 4c, 6 |
| BR-13 | 4a | BR-26 | 3, 5 | BR-39 | 4b, 4c |
| AC-1 | 3 | AC-7 | 4c | AC-13 | 7 |
| AC-2 | 2a, 3, 5 | AC-8 | 5 | AC-14 | 6, 8 |
| AC-3 | 2a, 2b | AC-9 | 4b, 4c, 5, 6 | AC-15 | todas; declarada em 8 |
| AC-4 | 2b | AC-10 | 3 | AC-16 | 4a, 4b |
| AC-5 | 4b | AC-11 | 6, 8 | AC-17 | 6 |
| AC-6 | 4b | AC-12 | 4c | | |

### 4. As garantias da BR-35 e a prova da BR-20, sem os três pedidos

Os três pedidos que o `git-flow` supõe prontos estão pendentes, e nada deles existe no código: não há `tmp/work/merges/`
(fila ou log) em `workspace/`; o release do produto empurra o `developer` local para a `main` sem comparar com o sha que
o gate julgou nem com o `developer` remoto (`scripts/aiwp-gate.sh:828-832`), e a manutenção empurra `developer:main`
sem comparar com o sha da suíte (`.claude/skills/caw-merge/SKILL.md:169-171`); uma `main` protegida vira pull request e
a tag não é feita por comando nenhum (`scripts/aiwp-gate.sh:840`, `901`; `rules/skills/merge/SKILL.md:75`).

| Garantia | Origem | O que o `git-flow` faz com ela | Opções |
| --- | --- | --- | --- |
| `main` e tag só no sha julgado | `release-main-sha-check` BR-1, BR-2 | O código que essa regra corrigiria (`cmd_release`, `cmd_hotfix`) sai na etapa 4b/5. O motor de promoção grava o sha julgado (como o registro `.gate-<clone>` da fase 1, `scripts/aiwp-gate.sh:593-594`) e só move `qa`, `main` e põe tag nesse sha | E-1 |
| `main` protegida: PR e tag depois do merge | `release-main-sha-check` BR-3 | O passo seguinte de `/promote main` é retomável (BR-28): com o PR mergeado, a tag vai no commit de merge se a árvore for a do sha julgado, senão as checagens rodam de novo nele | E-1 |
| Bloco "Execution" só com resultados vistos | `release-main-sha-check` BR-4, BR-5 | Texto de `/merge` (etapa 3) e de `/caw-merge` (etapa 8) | E-1 |
| Uma operação por vez por repositório, fila, log, retomada, lista dos parados (`/merge-sweep`) | `merge-queue` BR-1 a BR-12 | Nada existe. A BR-28 (retomar pelo estado) e a BR-26 (shas registrados) já pedem parte do log | E-2 |
| Prova de `/promote main` proporcional, sem parar na primeira falha | BR-20; `test-the-difference` BR-3 | Hoje `check-workspace.sh` para na primeira falha, menos com `--all` (`scripts/check-workspace.sh:205-219`); `tests/check.sh` acumula e segue (`tests/check.sh:72-92`, `95-130`); não há prova "por dependência desde a última tag" | E-3 |

- **E-1 (`release-main-sha-check`)**: (1) absorver nas etapas 3, 4b, 4c, 5 e 8, e o pedido vai para `done/` como
  incorporado; consequência: a primeira release do produto (`v0.2.0`) sai já pelo fluxo novo (`/caw-promote qa`, depois
  `main`), depois deste merge; (2) rodá-lo antes, na rodada 0: constrói em `release`, `hotfix` e no "Release" do
  `/caw-merge` código que este pedido apaga, e os dois mudam `rules/skills/merge/SKILL.md` e o `/caw-merge`;
  (3) uma primeira release pelo fluxo antigo, com o defeito conhecido aceito. Recomendado: (1).
- **E-2 (`merge-queue`)**: (1) uma costura: o motor do fluxo pega uma trava por repositório em toda operação que escreve
  uma base (merge, promoção, fix, descida, fechamento) e escreve o log no formato da BR-5 dele
  (`tmp/work/merges/<repo>/<type>_<branch>.log`), que a retomada da BR-28 já usa; `merge-queue` vem depois, reescrito
  para o fluxo novo (tipos `developer`, `qa`, `main`, `fix`), e traz a fila, o BLOQUEIO em vermelho no hook, a sessão
  morta e `/merge-sweep`; consequência: até ele, a segunda operação simultânea é recusada pela trava, mas sem a tela da
  fila nem a varredura dos parados; (2) absorver tudo: mais três etapas `high` e a linha nova da lista fechada já
  decidida pelo dono; (3) esperar: o `git-flow` para até `merge-queue` existir, e `merge-queue` construiria `--main` e
  `--hotfix`, que saem. Recomendado: (1).
- **E-3 (`test-the-difference`, BR-20)**: (1) uma costura: o motor chama uma entrada única "a prova de produção de um
  repositório". Nos projetos, a proporcionalidade é por repositório, pelo grafo da etapa 4a (repos mudados desde a
  última versão de produção e os que dependem deles), cada suíte rodada em separado e consolidada. Nesta manutenção,
  até `test-the-difference`, `tests/check.sh --all --base <última tag de produção>`, que segue depois de uma falha e
  consolida, mas roda mais do que o necessário (nunca menos); `test-the-difference` troca só essa entrada;
  (2) absorver as etapas 2 e 3 dele (mais duas etapas `high`); (3) esperar. Recomendado: (1).

### 5. Inconsistências e riscos da transição

- **R-1, um merge só no fim.** As etapas são commits na mesma branch; `developer` só recebe tudo junto (A-1). Entre
  etapas, a branch de trabalho pode estar sem release (o fluxo antigo sai em 3, o novo chega em 4b): por isso nenhuma
  etapa entra sozinha. Cada etapa tira os testes do que tira e fecha com a suíte verde.
- **R-2, o merge deste pedido usa o fluxo novo.** Uma sessão no clone lê o `.claude/` do clone: o `/caw-merge` que
  integra este pedido já é o sem parâmetro, e depois da etapa 8 as sessões do clone sobem com o guard e a facade novos
  da raiz. A prova da etapa 8 inclui um ensaio desse merge em repositórios descartáveis, e o merge real só integra em
  `developer` (o comportamento de hoje, BR-10).
- **R-3, o `!` e o `PreToolUse`.** Não há documentação clara se um comando `!` passa pelo `PreToolUse`. Se passar, o
  guard não distingue o humano da sessão e negaria a liberação humana dentro da sessão (BR-6). A etapa 2a começa por
  esse teste num pty; o desenho de 2b depende do resultado (E-4).
- **R-4, `CLAUDE_ENV_FILE`.** Há relatos de falhas em `resume` e `clear`. Por isso nenhuma trava depende só da facade:
  guard e hooks dos clones seguram tudo sozinhos, e os testes provam cada trava com a facade fora do `PATH`.
- **R-5, liberação humana por texto.** O guard lê o texto da linha e diz de si mesmo que é "a speed bump ..., not a
  sandbox" (`scripts/guard-bash.py:28`); sessão e humano rodam com o mesmo usuário e o mesmo ambiente. Um nome montado em
  tempo de execução (concatenado, codificado) escapa da leitura. Mitigação: o guard de linha, o hook de escrita, o
  `SessionStart` que apaga uma liberação herdada, e a facade e os hooks recusando qualquer movimento que o motor não
  reconheça. O resto é risco residual (E-4).
- **R-6, `session-names` em andamento** muda `session-title.py`, a skill `merge` e `rules/agents/settings.json`, os
  mesmos arquivos das etapas 2b e 3: trazer a `origin/developer` antes de cada etapa, e a etapa 3 depois do merge dele,
  quando possível.
- **R-7, workspaces instalados no meio de um hotfix.** Uma `main` fora da `developer` (`scripts/aiwp-gate.sh:280-300`)
  na adoção vira uma descida pendente `fix-main-<sha>/` (A-6), porque `hotfix-down` não existe mais.
- **R-8, clones abertos no fluxo antigo** na hora do `aiwp update` (`fix/<slug>` de hotfix com base `main`,
  `fix/release-vX-Y-Z`): o gate novo os recusa com o motivo e o caminho (`close --discard` e abrir de novo; os commits
  ficam na branch remota) (A-7).
- **R-9, changelogs numerados.** `workspace/CHANGELOG.md:5` e os projetos que já usam `## [X.Y.Z] - Unreleased` (o
  `/merge` de hoje escreve assim, `rules/docs.md:25`): o motor lê os dois formatos e escreve só o novo (A-5).
- **R-10, a ordem do humano.** A lista fechada recusa "um merge numa base sem a ordem do humano"
  (`rules/security.md:21`). As Autorizações do pedido trocam só as confirmações uma a uma; `/merge` continua digitado
  pelo humano, e `/promote` e `/bugfix` passam a ser a ordem dos merges em `qa` e `main` e das descidas (A-3).
- **R-11, arquivos grandes.** `guard-bash.py` (3648 linhas), `aiwp.sh` (2193), `aiwp-gate.sh` (1415) e `aiwp-cmds.sh`
  (1414) só recebem a ligação; a lógica nova vai para arquivos novos de uma responsabilidade cada (A-8).
- **R-12, testes que mudam junto.** `scripts/tests/aiwp-gate/test-aiwp-gate.sh` tem 45 menções do fluxo antigo,
  `test_session_title.py` 10, `test_guard_bash.py` 7: saem na mesma etapa do código que testam.

### 6. Oportunidades fora do pedido

| # | Classe | O que | Onde |
| --- | --- | --- | --- |
| O-1 | necessária | O `pre-push` dos clones do produto deixa sair uma tag ou qualquer ref fora de `refs/heads/` (`scripts/aiwp-cmds.sh:385-389`), o que o da manutenção já recusa (`tests/caw-work.sh:143-149`). Cabe na BR-5 ("tag fora dos caminhos é recusada") | etapa 2a |
| O-2 | necessária | Testes de que nenhum instalador oferece ou instala uma `rc` (`install.sh:411`, `scripts/aiwp.sh:248`, `269`): hoje é verdade, mas sem teste | etapa 6 |
| O-3 | necessária | Os pedidos pendentes que citam `--main`, `--hotfix` ou `[X.Y.Z] - Unreleased` (`merge-queue`, `test-the-difference`, `final-review`, `import-from-fork`, `release-main-sha-check` conforme E-1) alinhados só no texto; os de `doing/` ficam com a sessão deles | etapa 8 |
| O-4 | débito | O campo `hotfix` do porcelain de `aiwp-project-state.sh` (`scripts/aiwp-project-state.sh:43-46`) perde o sentido: um campo novo no fim e `hotfix` sempre `-` | etapa 4a |
| O-5 | débito | Os quatro scripts grandes (R-11): dividir fica para um pedido por arquivo, como diz `test-the-difference` | fora |
| O-6 | melhoria | `aiwp update --rc` para testadores instalarem a candidata (hoje só `AIWP_REF`) | fora |
| O-7 | melhoria | A adoção ler, sem testar com push, se `qa` e `main` estão protegidas no remoto (`rules/git.md:16`) e dizer | fora |
| O-8 | melhoria | Terraform só aplica da `main` (`scripts/aiwp-gate.sh:127-134`): uma infraestrutura de qa a partir da `qa` | fora |
| O-9 | melhoria | Uma checagem do gate que acuse a tabela de tipos copiada fora de `git-flow.json` (prefixos com hífen em regras e skills), para a BR-2 não voltar a quebrar | etapa 6, se aceita |

### 7. Decisões para o dono

- **E-1, E-2, E-3**: na seção 4.
- **E-4, a liberação humana dentro da sessão.** (1) Como o pedido diz: `GIT_GATE_OVERRIDE=human` com `!`, a sessão
  barrada pelo guard de linha, pelo hook de escrita e pela limpeza no `SessionStart`, com o risco residual de R-5
  escrito em `rules/security.md`; (2) sem liberação dentro da sessão: o humano usa um terminal fora do Claude Code
  (a primeira parte da BR-6 já garante), e nada dentro da sessão passa as travas: fecha R-3 e R-5 de vez, mas diverge
  da BR-6 (aviso W-1). Recomendado: (1), e (2) se o teste de R-3 mostrar que o `PreToolUse` dispara no `!`.
- **E-5, a vida da branch de deploy e o registro da publicação.** (1) A skill espera, na mesma sessão, o humano dizer
  "publicado" ou "falhou"; registra (BR-21: preparado, tagueado, publicado são estados distintos) e então apaga a branch;
  uma operação seguinte no repositório que acha uma branch de deploy pendente pergunta antes; (2) a branch fica até o
  fechamento do ciclo; (3) a branch sai na entrega e o registro fica só na tag. Recomendado: (1).
- **E-6, o que é publicar este repositório.** (1) Em qa: a tag `vX.Y.Z-rc.N` pelo fluxo e uma pré-release do GitHub
  que o dono cria a partir da `deploy-qa/<versão>`; em produção: a tag `vX.Y.Z` pelo fluxo e a release do GitHub pelo
  dono; (2) em qa só a tag, sem pré-release; (3) a sessão roda `gh release create` com a palavra do dono, como hoje
  (conflita com a BR-8: o humano conclui a publicação). Recomendado: (1).
- **E-7, a branch da normalização.** Hoje ela fica no remoto como registro (`scripts/aiwp-gate.sh:727-729`); a BR-26 diz
  que toda branch de trabalho sai. (1) Sai, com o sha registrado; as tags de checkpoint (`rules/git.md:14`) seguem como
  registro; (2) fica, como exceção (aviso W-2). Recomendado: (1).
- **E-8, o núcleo obrigatório** (`rules/manifest.json:5-9`; `.claude/rules/product.md` pede a decisão do dono).
  (1) Entram `promote`, `bugfix`, `git-flow.json`, `git-flow.py`, `aiwp-flow.sh`, a facade e o hook de escrita: uma
  configuração não desliga uma proteção; (2) só os scripts e hooks; as skills configuráveis. Recomendado: (1).

#### Decisões do dono (2026-12-04)

O plano foi aprovado, com A-1 a A-13 e W-3 (a sessão nunca integra sem o `/merge` do dono).

- E-1: absorver `release-main-sha-check` nas etapas 3, 4b, 4c, 5 e 8; o pedido vai para `done/` como incorporado
  (etapa 8).
- E-2: costura para `merge-queue`: trava por repositório e log agora; fila, BLOQUEIO e `/merge-sweep` no `merge-queue`
  reescrito depois.
- E-3: costura para a BR-20: uma entrada única "prova de produção de um repositório".
- E-4: a liberação humana como o pedido diz, e "sem liberação na sessão" se o teste da etapa 2a mostrar o
  `PreToolUse` disparando no `!`.
- E-5 e E-6, nas palavras do dono: "Quando o humano chamar promote o framework só faz o trabalho de promover e criar
  a tag, tudo com push do ambiente anterior, nada é apagado, merge do código com ff (esse tem que ser direto, não pode
  falhar). Fez tudo, retorna: processo de promoção concluído, nome da tag e hash do commit. Se for uma sessão de
  aplicação que vai pro Azure, ou AWS ou qualquer lugar, a sessão pega o resultado, apaga a branch de trabalho que já
  subiu para developer e cria outra com o mesmo nome para executar o deploy. Se não for uma sessão de publicar uma
  aplicação, a sessão indica que está concluída e termina." Daí:
  - `/promote` só promove por fast-forward, cria a tag e faz o push do ambiente de destino e da tag; não apaga nada;
    termina com "promoção concluída", o nome da tag e o sha do commit.
  - Não há branch `deploy-qa/<versão>` nem `deploy-main/<versão>`: a decisão assumida do pedido sobre o nome da branch
    de deploy (BR-4, última linha) cai. Numa sessão que publica uma aplicação, a sessão apaga a sua branch de trabalho
    (já em `developer`) e cria outra de mesmo nome, no commit da tag, para o deploy, pelo mecanismo do projeto
    (BR-22); essa branch não recebe código (BR-21).
  - Este repositório não publica uma aplicação: depois de `/caw-promote`, a sessão diz que concluiu e termina; a
    publicação aqui é a tag (`vX.Y.Z-rc.N` em qa, `vX.Y.Z` em produção), que é o que os instaladores leem. A sessão
    não cria release do GitHub.
  - A-13 cai (não há branch de deploy no remoto pelo fluxo).
  - Decorrência assumida (A-14), que o dono pode derrubar: como o fast-forward "não pode falhar", o fluxo mantém sempre
    a base de cima ancestral da de baixo (`main` ⊂ `qa` ⊂ `developer`). Cada descida (`fix-qa-<sha>/`,
    `fix-main-<sha>/`) faz merge do commit `<sha>` da base de cima, que só traz a correção e o commit de versão
    (BR-24), adaptando o conflito no destino; a primeira produção de uma `main` com código não homologado (BR-31)
    junta a `main` à `rc` com uma árvore igual à da `rc` mais o commit de versão (comparação de árvores), sem
    reescrever histórico, e só então a `main` anda por fast-forward. Um fast-forward impossível é um estado que não
    bate com nenhum passo: para e vai ao dono (BR-28).
- E-7: a branch da normalização sai do remoto, com o sha registrado; as tags de checkpoint seguem como registro.
- E-8: entram no núcleo obrigatório `promote`, `bugfix`, `git-flow.json`, `git-flow.py`, `aiwp-flow.sh`, a facade e o
  hook de escrita.

#### Decisões do dono no quadro de avisos das etapas 2b, 3 e 4a (2026-12-05)

- W-1: a E-4 muda para a opção (2). Não há liberação humana dentro do Claude Code, nem por comandos `!`; uma operação
  excepcional o dono roda num terminal externo. Não se investe em heurísticas novas de leitura textual da variável de
  liberação: o código que só existia para ela sai. Diverge da BR-6 ("com `!` ... pela liberação humana") e da BR-7,
  que perdem o objeto, por decisão do dono.
- W-2: aceito. O risco residual da execução sob o mesmo usuário do sistema operacional fica documentado (estágio 6),
  com as travas atuais e a O-7.
- W-3: a origem inconclusiva de um processo mantém as travas; nunca as desliga.
- W-4: a convenção de versão existente fica, e as demais decisões assumidas do 4a valem; a IA só incrementa patch e
  minor; o major exige pedido explícito do humano, e um breaking change não o autoriza sozinho.
- W-5: a heurística de conteúdo da trava de merge fica como proteção complementar, não como garantia de origem.
- W-6, W-7: aceitos.
- W-8: pedido `split-guard-flow` (separar as responsabilidades de `guard_flow.py`, comportamento intacto).
- Fora deste pedido: `new-request-split-parts` (o `/new-request` propõe dividir um pedido em partes encadeadas, pelo
  `index-json`), registrado como pedido; não entra na entrega do git flow.

#### Decisões assumidas (o dono pode derrubar)

- A-1: Um `/caw-merge` só, no fim; as etapas são commits da mesma branch.
- A-2: Tipo ordinário é qualquer `^[a-z]+/` que não seja um prefixo reservado: a tabela não lista os tipos de commit, e
  o `style` da manutenção passa sem regra própria.
- A-3: `/merge` segue digitado pelo humano; `/promote` e `/bugfix` gravam a ordem pelo hook e cobrem seus passos
  (merges, pushes, tags, descidas) sem pergunta intermediária (BR-8).
- A-4: Entram na lista fechada de `rules/security.md` as travas do fluxo (D-13) e a liberação exclusiva do humano
  (D-19); saem as confirmações uma a uma (Autorizações do pedido). O mesmo em `.claude/rules/security.md`, com `qa` nas
  linhas de `developer` e `main`.
- A-5: O motor lê `## [X.Y.Z] - Unreleased` como `Unreleased` e escreve só `## [Unreleased]`.
- A-6: Na adoção, uma `main` fora da `developer` vira uma descida pendente `fix-main-<sha>/`.
- A-7: Um clone do fluxo antigo é recusado com o caminho de saída; nada é convertido sozinho.
- A-8: Lógica nova em arquivos novos, até 800 linhas cada; os arquivos grandes só ganham a ligação.
- A-9: Fora de uma sessão, só as travas novas saem na hora; a varredura de segredos e a de termos ficam como estão
  (não são travas do fluxo).
- A-10: A adoção nos workspaces instalados é uma migração aplicada por `/normalize-projects`, com `qa --create`
  confirmado pelo humano como `developer --create` hoje.
- A-11: Nesta manutenção: traduções em `/caw-promote qa`; suíte estrita, fixtures de revisão e revisão final em
  `/caw-promote main`; "build e unitários" de `/caw-promote qa` é `tests/check.sh --base <tag mais nova>`.
- A-12: A raiz se protege com guard e facade da raiz e com os hooks dos clones; nenhum hook é instalado no `.git` da
  raiz (a configuração git do dono fica intocada).
- A-13: As branches de deploy vão para o remoto, para o humano ou a CI publicar a partir delas.

#### Divergências (avisos)

- W-1 (E-4, opção 2): tirar a liberação dentro da sessão diverge da BR-6. Risco `HIGH` se ficar: R-5.
- W-2 (E-7, opção 2): manter a branch da normalização diverge da BR-26. Risco `LOW`.
- W-3: a tabela de usuários do pedido diz que a sessão "integra (`/merge`)"; a lista fechada exige `/merge` digitado
  pelo humano (`rules/security.md:21`), e as Autorizações não mudam isso: o plano mantém a ordem (A-3). Risco `MEDIUM`
  se o dono quis outra coisa.

### 8. Resultado do teste de R-3 e R-4 (etapa 2a, 2026-12-05)

Sessão interativa do Claude Code 2.1.337 num pty, numa pasta descartável com hooks `PreToolUse`, `PostToolUse`,
`UserPromptSubmit` e `SessionStart` que só registram o que recebem; o `SessionStart` escreve uma marca no
`CLAUDE_ENV_FILE`.

- R-3: um comando `!` não dispara `PreToolUse`, `PostToolUse` nem `UserPromptSubmit`: o guard só vê comandos da
  sessão. Pela E-4 vale a opção (1), a liberação humana como a BR-6 diz. O comando `!` roda com `CLAUDECODE=1`: a facade
  e os hooks dos clones não distinguem o humano por essa variável, só por `GIT_GATE_OVERRIDE=human`, e quem impede a
  sessão de usá-la é o guard (etapa 2b).
- R-4: o `CLAUDE_ENV_FILE` vale para os comandos `!` e é recriado em `startup`, `clear` e `resume` (um `SessionStart` com
  o `source` de cada um). A regra continua: nenhuma trava depende só da facade.
