# Git flow developer → qa → main, no workspace e no produto

Status: request: maintainers/requests/git-flow-qa.md (2026-12-04). Criticality: high.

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

Opção C, numa entrega só, com a facade dentro (resposta 14). O pedido é `maintainers/requests/git-flow-qa.md`.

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
