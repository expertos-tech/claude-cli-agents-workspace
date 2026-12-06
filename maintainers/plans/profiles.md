# Perfis (personas) especializados por execução

Status: request: maintainers/requests/profiles.md (2026-12-02). Criticality: medium.

## 1. Objetivo

Cada execução roda num perfil especializado: **developer**, **architect**, **qa** ou **reviewer**. O perfil define
comportamento, responsabilidades e competências, não o modelo. Ele vale para a tarefa, não para o resto da sessão, no
produto e na manutenção (versões `caw`).

## 2. Premissas

1. Uma execução, um perfil. Outros perfis só entram por subagente.
2. Modelo: a sessão principal executa o perfil no modelo dela. Os subagentes seguem a tabela atual de
   `workspace/rules/models.md`, com os modelos baratos dos utilitários, a regra do Fable e o hook
   `guard-subagent-model` sem mudança.
3. Independência: revisão e QA sempre sem contexto, nunca na sessão que implementou.
4. Nada no código candidato: reviewer e qa não alteram nada. Toda correção volta para a sessão principal (o
   developer), menos o que cai nas regras de WARNING, que vai para o quadro de avisos.
5. Reaproveitar: nenhum mecanismo de delegação, seleção de modelo, revisão, instalação ou observabilidade é refeito.

## 3. Os perfis

| Perfil | Arquivo (produto) | Vem de | Effort inicial | Papel |
| --- | --- | --- | --- | --- |
| developer | `rules/agents/developer.md` | `implementer` (renomeado) | o effort em uso (medium por padrão) | Full stack, qualquer linguagem moderna |
| architect | `rules/agents/architect.md` | `architect` (ampliado) | high | Desenho de solução, qualquer stack, cloud e multi-cloud, síncrono e assíncrono, práticas e convenções de 2026+ |
| qa | `rules/agents/qa.md` | `test-engineer` (renomeado e ampliado) | high | Testa sem ser influenciado pelo dev (seção 7) |
| reviewer | `rules/agents/reviewer.md` | `reviewer` (ampliado) | medium para o `developer`, high para a `main` (como hoje) | O último gate de validação |

- **developer:**
  - foco em qualidade, sem duplicação, componentizado, com bancos de dados e suas estratégias;
  - valida o brief que recebeu e não define a solução;
  - verifica regressão;
  - escreve testes unitários que testam regra de negócio, não só percentual;
  - escreve os testes de AC que faltam: é a capacidade do `test-engineer`, preservada aqui.
- **architect:**
  - trata o pedido como hipótese e sempre propõe a melhor solução, mesmo diferente da pedida;
  - propõe e nunca impõe: o humano decide;
  - grava decision records.
- **qa:**
  - recebe tudo o que precisa: AC, BR, como rodar, onde está a cópia;
  - pode ler código, testa telas, roda ferramentas e devolve resultados;
  - nunca corrige nada.
- **reviewer:**
  - sabe fazer o que dev, qa e arquiteto fazem, mas não desenvolve, não desenha e não testa por conta própria;
  - o foco é segurança, regressão e alteração não pedida;
  - pode pedir qualquer perfil como subagente próprio (seção 6).

Os especialistas continuam como estão: `script-engineer`, `infra-engineer`, `docs-writer`, `code-explorer`,
`verifier`, `web-researcher`, `requirements-analyst`.

## 4. Effort e a escada do developer

Numa seção curta de `models.md`:

| Passo | Regra |
| --- | --- |
| Início | O effort em uso de fato. Quem já começou em `high` não sobe para `high` de novo |
| 2 tentativas de correção do mesmo item falharam | Sobe sozinho: um subagente developer em `high`. O brief leva o item, cada tentativa com a causa e a mudança de abordagem |
| Mais 2 falharam em `high` | Para e pede a aprovação do humano para `xhigh` |
| `xhigh` aprovado e mais 2 falharam | Para de vez: evidências, abordagens tentadas e pedido de intervenção na `## Stopped` |
| `max` | Nunca pela escada |

- Cada tentativa revisa a abordagem; nunca repete a mesma estratégia.
- O contador é do item, não da sessão, do contexto ou do subagente.
- Não consomem tentativa: falha de infraestrutura, serviço fora do ar, falta de recurso e requisito contraditório. Eles
  seguem os limites operacionais de hoje (`quality.md`: classe e evidência, nunca mexer no código para contornar).
- A parada na terceira return review continua, e a escada não pode contorná-la. O primeiro limite atingido para o
  fluxo.
- Ação mecânica delegada (rodar suíte, script, busca grande): effort `low`, com o comando exato no brief, como o
  `verifier` já faz. Ler um arquivo continua sendo feito direto na sessão, sem delegar.
- Um effort que o humano pedir no request ou com `/effort` vale por cima disso.

## 5. Fluxo por skill (produto e `caw`)

| Skill | Perfil | Como |
| --- | --- | --- |
| `/draft-prompt`, `/caw-draft-prompt` | nenhum | Sem mudança: só organiza, estrutura e formata, preservando a intenção do humano. Não elabora, não decide, não expande. O texto atual já diz isso ("never decides how something is built") |
| `/new-request`, `/caw-new-request` | architect | Elabora, contesta hipóteses e avalia alternativas. Cada proposta vira I-n ou D-n que o humano decide. O template ganha a coluna **Profile** em "Steps and effort" |
| `/request`, `/caw-request` | developer | Segue a coluna Profile do request (sem ela, o developer). Chama o qa para testar e o architect para uma definição em aberto, com brief sem contexto e explícito. No `/request` o request é lei: uma divergência do architect vai para o quadro de avisos |
| Pedido solto, sem arquivo de request | developer, que chama o architect | O architect (subagente) desenha o pedido e escreve BR e AC claros no arquivo do request (o "Requested" que já existe). Só então o developer implementa. Assim, o qa e o reviewer sempre têm AC para julgar |
| `/merge [--all]`, `/caw-merge` | orquestração; a revisão é do reviewer | O reviewer revisa sem contexto (medium para o `developer`, high para a `main`), com o qa quando se justifica (seção 7). O developer responde cada achado com `fix` ou `contesta` (com evidência). Uma contestação vai para o humano com as duas posições |
| `/profile <perfil> <tarefa>`, `/caw-profile` | o perfil dado | Exatamente um, e um nome inválido é recusado. Vale para a tarefa e termina com "perfil `<x>` encerrado"; recomenda-se uma sessão nova. `/profile reviewer` avisa que não é aprovação de gate e, na sessão que escreveu o código, não é revisão independente |
| `/profile-dev`, `-architect`, `-qa`, `-reviewer` e os `caw-` | o do atalho | Atalhos finos para o `/profile`, com `disable-model-invocation` |

## 6. Revisão (reviewer)

- Uma revisão formal por merge, sem contexto, como hoje: medium para o `developer` (só o range), high para a `main`
  (desde a última tag).
- O reviewer chama outros perfis direto, em subagentes próprios (V-9: um subagente pode abrir subagentes até três
  níveis abaixo da conversa principal). Ele escreve o brief de cada um sem o próprio contexto e fecha o veredito com os
  resultados. Os limites de hoje valem também para esses subagentes: no máximo 4 ao mesmo tempo no total, modelo e
  effort explícitos, o hook `guard-subagent-model`. O qa chamado pelo reviewer não chama outro perfil, para a cadeia
  nunca passar de dois níveis abaixo do `/merge`.
- Classificação de risco: a semântica de BLOCKER e WARNING continua igual.
  - Avaliar probabilidade, impacto técnico e de negócio, evidência concreta, requisitos, condições reais e
    consequência de não corrigir.
  - Possibilidade teórica: WARNING.
  - Caso raro com cenário concreto e impacto grave (perda de dados, vulnerabilidade, duplicidade financeira,
    comprometimento grave): BLOCKER, dentro dos itens que já existem ("defeito de correção", "risco de segurança que
    um engano alcança"). A lista fechada de `review.md` não muda; só entram esses critérios de avaliação.
- Não repetir nada que já tenha evidência válida para o mesmo estado do código, da configuração e do ambiente (o check
  ledger e "never re-runs a check that passed", que já existem).

## 7. QA

Sem contexto, de propósito. O brief do qa leva:

- os BR e AC do request;
- como rodar;
- os endereços da cópia Docker;
- o range e os caminhos.

O brief não leva o resumo do developer, a lista de testes que ele escreveu nem o que ele diz ter provado.

Quando entra:

- Durante o `/request`: quando a coluna Profile indica.
- No merge para o `developer`: quando o range altera código com regra de negócio ou os testes dele. Só documentação ou
  configuração, não. A sessão diz no resumo por que rodou ou não.
- No merge para a `main`: sempre que o release tiver código com regra de negócio.

| Merge | QA |
| --- | --- |
| Para o `developer` | Lê os testes das regras alteradas e diz se protegem a regra. Sem mutation |
| Para a `main` | Mutation só na diferença do release (o que entrou e o que mudou desde a última tag), nas regras de negócio mais importantes; o que já está na `main` já foi validado. Sonar, Bruno e telas quando o projeto tem |

Ferramentas: conhece todas e usa as que servem; nenhuma é obrigatória sempre. Primeiro usa o que o projeto já tem.

| Ferramenta | Como roda |
| --- | --- |
| Mutation: Stryker (JS/TS/C#), PIT (Java/Kotlin), mutmut (Python), gremlins (Go), cargo-mutants (Rust) | Pelo toolchain do projeto, sempre numa cópia temporária da clone, descartada no fim: o que a ferramenta instalar ou escrever ali (dependência de dev, configuração, relatório) morre com a cópia, e nenhum arquivo da clone muda. Limitado à diferença: nativo no Stryker.NET (`--since`), no gremlins (`--diff`) e no cargo-mutants (`--in-diff`); nos outros, um script determinístico tira a lista do `git diff` (linhas no Stryker JS com `--mutate file:linhas`, classes no PIT com `targetClasses`, módulos no mutmut) |
| Bruno CLI | Na estação, não no Docker: é um utilitário leve, e um container gastaria memória e CPU do Docker à toa. Usa o `bru` que já estiver instalado em versão compatível; sem ele, instala com a autorização do humano (instalação global com npm, a forma documentada), sob demanda, quando o projeto tem coleção |
| Sonar | SonarQube Community Build local num container, iniciado quando necessário e parado depois; opcional. O scanner (`sonarsource/sonar-scanner-cli`) lê a cópia temporária, nunca a clone (ele escreve na pasta montada), com tudo por `-D`, sem arquivo no projeto. Sem ele, a validação segue com WARNING, a não ser que o projeto exija. Nunca SonarCloud nem outro serviço externo com código privado |
| Telas | Claude in Chrome na sessão interativa. Sem ele (headless), ver no navegador vira um check do humano (`quality.md` "Verification mode") |

- Instalação das ferramentas:
  - sob demanda, no primeiro uso, só para a pilha do projeto;
  - com a autorização do humano, pelo mesmo padrão do `install.sh` do `docker-network-guard`;
  - nunca reinstala uma versão compatível que já existe;
  - nada de container de QA ligado sem uso.
- Docker com conflito de rede (bloqueio duro do `docker-network-guard`): a ferramenta em container fica indisponível
  e vira WARNING. Qualquer outra falha do Docker é falha de infraestrutura e segue as regras de hoje.
- Requisitos do Sonar na máquina (V-4): no Linux, `vm.max_map_count` >= 524288, `fs.file-max` >= 131072 e os
  `ulimit` (`-n` >= 131072, `-u` >= 8192), sem forma oficial de pular a checagem; pelo menos 4 GB de RAM livres. O
  agente nunca muda a máquina: faltando algo, o Sonar fica de fora com WARNING e o comando `sysctl` que o humano roda
  num terminal fora do Claude (vale até o próximo boot). Rust, Ruby e Scala não têm analisador no Community Build.
- Saída do qa: resultados e evidências, nunca uma correção. O que for BLOCKER volta para o developer; o resto vai para
  o quadro de avisos.

## 8. Migração (`aiwp update`)

- `custom/rules-config.json`: `implementer`→`developer` e `test-engineer`→`qa`, preservando as exclusões e as
  configurações.
- Idempotente: rodar duas vezes dá o mesmo resultado.
- Nome antigo e novo juntos: o update junta os dois e avisa.
- Um agente próprio com o nome novo gera um aviso de conflito, e o arquivo do humano nunca é sobrescrito.
- Os arquivos antigos dos agentes saem do workspace instalado. O core obrigatório continua com `reviewer` e
  `verifier`.
- Requests antigos, sem a coluna Profile, rodam com o developer.
- Prova: instalação limpa e atualização de uma instalação da versão anterior.

## 9. Manutenção (`caw`)

- Os agentes `.claude/agents/{developer,architect,qa,reviewer}.md` viram camadas: a primeira linha manda ler
  `workspace/rules/agents/<x>.md`, depois vêm Mapping e CAW rules, com o check caw-layers estendido. Isso acaba com a
  duplicação do reviewer de hoje.
- As skills `caw-profile*` são camadas sobre as do produto, como as outras `caw-`.
- A paridade funcional continua, respeitando as diferenças de permissão: na manutenção, push só pelo `/caw-merge`.

## 10. O que é preservado

- implementer, agora developer:
  - o modo refactor, com comportamento idêntico;
  - nunca editar `CHANGELOG`;
  - só os arquivos do brief;
  - só os testes do que tocou.
- test-engineer: a rastreabilidade AC-n → teste (agora no developer, e o qa aponta a lacuna).
- architect: os decision records.
- reviewer: nunca edita e respeita as autorizações.
- Delegação e modelos:
  - no máximo 4 subagentes ao mesmo tempo;
  - subagente nunca faz commit, merge ou push;
  - `verifier` em `low`;
  - a tabela de modelos, a regra do Fable e o hook.
- Testes: o gate de cobertura de 85%; mutation e a leitura dos testes complementam o gate.
- Revisão: uma revisão independente por merge; a parada da terceira return review; o quadro de avisos (`fix`,
  `request`, `accept`); o check ledger.
- Skills: o `/draft-prompt` só organiza, e o `/new-request` elabora.

## 11. Conflitos com as regras atuais

Resolvidos:

| # | Conflito | Como ficou |
| --- | --- | --- |
| C-1 | Effort acima de `high` (`models.md`) | `xhigh` só com aprovação do humano na hora; `max` nunca |
| C-2 | Modelo dos subagentes e Fable | Tabela, regra do Fable e hook intocados |
| C-3 | Custo do reviewer | Medium para o `developer`, high para a `main`, como hoje |
| C-4 | O padrão "um agente, sem subagente" e "uma revisão por merge" | O qa e os perfis entram por subagente; a revisão formal continua única |
| C-5 | Architect contra as decisões do humano | Só no `/new-request`: propõe, o humano decide |
| C-6 | Escada contra a parada da terceira return review | A escada não contorna a return review |
| C-7 | Gate de cobertura | Mantido; mutation complementa |
| C-12 | BLOCKER de caso raro contra a lista fechada de `review.md` | Dentro dos itens que já existem, com cenário concreto |
| C-14 | Ferramentas de mutation que mexem no projeto | Nada é alterado no projeto: mutation roda numa cópia |
| C-15 | Containers de QA e o bloqueio duro do Docker | WARNING só no conflito de rede |

Tratados pelo desenho, com prova no request:

- C-8: rename e migração (`rules-config.py`, `manifest.json`, skills, regras, agentes próprios).
- C-9: agentes `caw` como camadas.
- C-13: perfil restrito à tarefa, com fim explícito.

Ainda abertos:

- C-10: requests pendentes nos mesmos arquivos (`release-main-sha-check`, `merge-main-all-projects`, `merge-queue`,
  `final-review`, `rules-size-budget`). Resolvido pela rodada (D-11).

Resolvido pela validação:

- C-16: o reviewer chamar perfis em subagentes próprios. V-9 confirmou que um subagente abre subagentes (até três
  níveis), então não há ponte pela sessão do `/merge`.

## 12. Escopo

| Item | Classificação |
| --- | --- |
| 4 perfis, escada, contador por item, `/profile`, integrações em `/new-request`, `/request` e `/merge`, regras de QA, migração | Necessário |
| Agentes `caw` como camadas | Débito técnico (texto duplicado hoje) |
| Atalhos `/profile-*` | Melhoria pedida pelo owner |
| Fallback com Playwright no headless | Melhoria, fora: vira um check do humano |
| Checagem das ferramentas no `aiwp update` | Melhoria, fora: só sob demanda |

## 13. Decisões

As recomendações abaixo foram aprovadas com o plano em 2026-12-02; o owner pode mudar qualquer uma até o request.

| # | Decisão |
| --- | --- |
| D-1 | Escada: `high` sozinho; `xhigh` só com aprovação do humano na hora; `max` nunca |
| D-2 | Renomear `implementer`→`developer` e `test-engineer`→`qa` |
| D-3 | Subagentes seguem a tabela de modelos atual |
| D-4 | Regra do Fable e hook `guard-subagent-model` sem mudança |
| D-5 | Reviewer medium para o `developer`, high para a `main` |
| D-6 | `/profile` aceita exatamente um perfil |
| D-7 | `/draft-prompt` sem perfil: só organiza |
| D-8 | Sonar local e opcional |
| D-9 | Telas no headless viram um check do humano, sem Playwright |
| D-10 | Mutation só no merge para a `main`, só na diferença do release |
| D-11 | Rodada 1, depois do primeiro release |
| D-12 | Atalhos com `disable-model-invocation` |
| N-1 | O contador fica num registro em `tmp/work/<work>/`: sobrevive à troca de sessão, zera no recomeço e é copiado para a `## Stopped` ao parar |
| N-2 | O developer escreve os testes de AC que faltam; o qa aponta a lacuna e produz evidência extra |
| N-3 | O qa entra no merge para o `developer` só quando há código com regra de negócio ou os testes dele |
| N-4 | BLOCKER de caso raro dentro da lista que já existe, com cenário concreto |
| N-5 | Agentes `caw` como camadas, com o check caw-layers estendido |
| N-6 | O `/profile` roda na sessão principal com fim explícito (o architect precisa conversar com o humano; `context: fork` não conversa) |
| N-7 | Ferramentas de QA sob demanda, com a autorização do humano |
| N-8 | Pedido solto: as AC do architect ficam no arquivo do request e aparecem para o humano antes da implementação; no trabalho autônomo, a implementação segue e elas vão para o quadro de fechamento |

## 14. Validação técnica antes do request

Resultado de 2026-12-02, na documentação do Claude Code:

- V-1, confirmado (`code.claude.com/docs/en/skills.md`): com `disable-model-invocation: true` a descrição da skill não
  entra no contexto do modelo, e o humano ainda a chama. D-12 fica.
- V-2, confirmado (`skills.md`, `sub-agents.md`): uma skill com `context: fork` roda num subagente que não vê a
  conversa, e um subagente não tem `AskUserQuestion`. N-6 fica: o `/profile` roda na sessão principal.
- V-3, confirmado (`skills.md`): `${CLAUDE_EFFORT}` dá o nível ativo (`low` a `max`), não o `effort` do frontmatter da
  skill. É a base da escada.
- V-7, não documentado: a página do Chrome não fala de subagentes. A etapa 6 prova na prática. Fatos da página: o
  Chrome exige a extensão, login por `/login` (não por chave de API), e não roda em WSL; sem ele, a tela vira um check
  do humano (D-9).
- V-9, confirmado (`sub-agents.md`): "By default, a subagent can spawn subagents of its own, up to three layers below
  the main conversation." A seção 6 usa isso.

Na documentação de cada ferramenta (versões de 2026-12-02; a etapa 2 confirma as versões na hora):

- V-4 (`docs.sonarsource.com`, Community Build 26.11): exige os limites do Linux da seção 7, sem forma oficial de
  pular; 4 GB de RAM para subir; o scanner roda sem arquivo no projeto (`-Dsonar.projectKey`, `-Dsonar.sources`) e
  escreve na pasta montada; C#, Kotlin e Go cobertos, Rust não.
- V-5 (`docs.usebruno.com`, CLI 4.4.0, MIT, Node 18 ou maior): a documentação mostra a instalação global com npm. Há
  imagem oficial `usebruno/cli`, mas o owner decidiu (2026-12-02) o Bruno na estação, não no Docker, para não gastar
  memória e CPU do Docker com um utilitário leve.
- V-6: Stryker JS 10.1.1 (Node >= 22, sandbox `.stryker-tmp`, sem modo git); Stryker.NET 5.2.0 (.NET 10, `--since`);
  PIT 1.30.2 (a análise por git saiu do PIT livre e ficou num add-on comercial: por isso a lista de classes);
  mutmut 3.10.0 (escreve em `mutants/`, sem modo git); gremlins 0.7.0 (`--diff`); cargo-mutants 27.1.0 (cópia
  temporária por padrão, `--in-diff`). Onde a documentação não diz como a ferramenta isola a mutação (PIT, gremlins,
  Stryker.NET), a cópia temporária da seção 7 garante o isolamento.

## 15. Etapas do request (prévia)

| Etapa | Profile | Effort | Por quê |
| --- | --- | --- | --- |
| 1. Os 4 perfis, a escada e o contador em `models.md`, o rename nas referências | developer | medium | Texto de regras e agentes |
| 2. QA: regras de `quality.md`, mutation numa cópia temporária limitada à diferença (o script que tira a lista do `git diff`), Bruno e Sonar sob demanda | developer, com qa para provar | high | Isolamento e nada no projeto |
| 3. Skills: `/profile` e os atalhos, `/new-request` (architect e coluna Profile), `/request` (subagentes e pedido solto), `/merge` (reviewer chamando perfis, qa, resposta aos achados) | developer | high | O `/merge` é ação de risco |
| 4. Migração no `aiwp update` e `rules-config` | developer | high | Instalador |
| 5. Paridade `caw`: agentes como camadas, check caw-layers, skills `caw-profile*` | developer | medium | Escopo claro |
| 6. Prova: instalação limpa e atualização, `/profile`, pedido solto, `/merge` com o reviewer chamando perfis, em execuções headless; o Chrome num subagente de uma sessão interativa (V-7) | qa | high | Prova de ponta a ponta |
