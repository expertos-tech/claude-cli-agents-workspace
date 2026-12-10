# Importação de workspace e inclusão de projetos: o que o uso real ensinou

## Contexto

- Origem: a mesma de `product-urgent-fixes` e `product-use-fixes`. Uma importação real de um workspace anterior, a
  normalização de 18 repositórios (cerca de 5 horas) e o import das POCs e tools, entre 2026-12-07 e 2026-12-08.
- É o último dos três planos: o fluxo já foi feito, e não há outra migração prevista tão cedo.
- Planos ligados, ainda em `planning`:
  - `migration-references`: referências corrigidas na migração;
  - `index-everywhere`: o padrão `index.json` em `custom/`, inclusive para projetos, POCs e tools.

## Instruções

### 1. Modelo de POCs e tools

- **Um repositório por tipo, não por item.** Hoje o core cria um repositório por POC ou tool. A ideia do dono era um
  repositório para `custom/pocs/` e um para `custom/tools/`, com uma pasta por item. Mudam:
  - o `custom/.gitignore`;
  - as tags, com prefixo do item (`<item>/vX.Y.Z`);
  - o `open`, que abre o repositório do tipo, e o gate, que confere que o diff ficou na pasta do item;
  - um remote por tipo;
  - cada repositório segue o fluxo dos projetos sem `qa` (branch, testes do que mudou, `/merge` para `developer`,
    promoção para `main`), definido em `product-urgent-fixes`, item 5.

  O `aiwp update` funde os repositórios antigos com o histórico. O modelo atual está espalhado em regras, docs e
  scripts (`custom-repos.sh`, `init-repo.sh`, `aiwp-cmds.sh`, `aiwp-gate.sh`, `workspace-import.py` e outros).
- **Índice de projetos em `custom/my-projects/index.json`:**
  - Hoje as regras dependem de `custom/projects.md`, que nenhum passo cria.
  - O índice guarda nome, caminho, remote, objetivo, idioma das docs, portas, repositórios irmãos, consumidores e
    serviços.
  - O README é gerado por script a partir do JSON.
  - O script confere que nenhuma porta se repete.
  - Os metadados gravados pela normalização em regras próprias por repositório vão para o índice.
  - A regra própria de Docker passa a apontar para ele.

### 2. Migração adaptativa

- Invariantes fixas: segredo nunca lido, escrita só pelas primitivas, plano aprovado antes do apply, hard rules.
- Descoberta livre: a sessão analisa a origem, confronta com receitas e exemplos e cria scripts da rodada (dry-run
  primeiro).
- Um script bom vira receita, e uma decisão da pessoa vira exemplo.
- Exemplos de importações reais no core (sem nomes) e no `custom/`, para sugerir, nunca decidir.
- Modo de migração ligado só pela pessoa (`/migration-mode on <rodada>`, gravado por hook):
  - relaxa as recusas por ambiguidade dentro do diff aprovado;
  - nunca relaxa hard rules, Terraform, rede e core;
  - cada comando que passou vira um teste do `guard-bash`.

### 3. Normalização mais automática

- `/normalize-projects --all [path]` com três toques da pessoa:
  1. o comando;
  2. uma aprovação do plano consolidado, em que só as exceções aparecem uma a uma;
  3. um `/merge` que percorre todos os clones prontos.
- Gate em modo de normalização:
  - só olha o diff da migração;
  - trata cada aviso pela origem (erro da migração: fix; melhoria: segue a recomendação; o que já existia no projeto:
    request para depois);
  - não abre quadro de decisão.
- Docs mínimas na migração: tirar resíduos e acrescentar o que o contrato exige. A revisão completa vira um request por
  projeto. Quase todos os 34 avisos de uma rodada vieram da reescrita das docs.
- O gate não acha os repositórios irmãos no clone (`replace ../` do `go.mod`): 7 de 11 merges foram `--untested`.
- O checkpoint exige checkout limpo: comparar com o remote e listar o resíduo com o comando pronto.
- `## How to test` no idioma das docs, ou com um marcador.

### 4. Resíduos, pendências e histórico

- Receita com ação padrão para os resíduos conhecidos do workspace anterior (marcadores de indexação, referências
  antigas, rótulos de decisão). As decisões da rodada valem para todos.
- O `history.txt`:
  - as pendências e os riscos que ainda valem viram plano ou request;
  - passar o scan de segredos antes de mantê-lo (houve um achado do gitleaks), e decidir se ele fica no repositório.
- Tags só locais, a `qa` nascendo além da última evidência de QA e a descida herdada: sempre listadas na análise.
- As lacunas de código dos relatórios de migração viram requests de ideia no índice.
- Caminhos do layout antigo em compose e Makefile: a troca é uma linha padrão, e a dependência ausente é apontada logo no
  começo.
- Skill `normalize-backlog`, que classifica o que foi executado, o que está em execução, o que está pendente e o que é
  só plano, a partir de:
  - `prompts/`, `plans/`, `to-do/`;
  - layouts de requests com `dev/` e `main/`;
  - `.work/request.md`, `history.txt`;
  - handoffs em branches.

### 5. `/import-workspace`

- Filtros `--pocs`, `--tools`, `--projects`, combináveis.
- Import incremental: pula o que já veio e reconhece o que entrou por outro caminho.
- Histórico de POC e tool que viviam dentro do repositório do workspace: o plano gerado dizia "um commit só", e centenas
  de commits seriam perdidos. Achar a causa e escolher entre:
  - consolidado com classificação determinística dos commits;
  - `git subtree split`.
- Tool do core com outro nome: comparar também prefixo, README e imagem.
- Link quebrado: `remove` como padrão.
- Toda pergunta sobre um resíduo diz o que ele é, onde vive e para onde vai em cada opção.

## Orientações finais

1. Avalie esta proposta antes de agir.
2. Pergunte em caso de dúvida.
3. Pesquise as boas práticas na web só com termos genéricos: nunca um nome de empresa, cliente ou projeto, um caminho ou
   uma URL interna numa busca.
4. Não fique preso a este texto: evolua a ideia e proponha melhorias.
5. Lacunas encontradas:
   - Item 1: quais os nomes dos remotes dos repositórios de POCs e de tools?
   - Item 1: o índice de projetos entra pelo plano `index-everywhere` ou por este?
   - Item 2: a migração adaptativa absorve o plano `migration-references`?
   - Item 4: o `history.txt`, depois de extraídas as pendências e passado o scan, fica no repositório compartilhado ou
     sai dele?
   - Item 4: a referência com `@` funciona dentro de um `SKILL.md`?
   - Item 5: qual a causa do "um commit só" no plano do import de POCs e tools?
   - O plano é grande: vira um request por item, ou por grupo?

## Requests escritos a partir deste plano

- `pocs-tools-type-repos` (2026-12-10): item 1, primeiro tópico, um repositório por tipo para POCs e tools, com a
  melhoria I-1 aceita pelo dono (o gate testa cada item que o diff toca, em vez de recusar um diff fora da pasta do
  item). O plano continua em `planning` pelos outros itens.
