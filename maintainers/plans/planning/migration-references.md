# Referências corrigidas na migração: uma regra só, aplicada pelo `/normalize-projects` e pelo `/import-workspace`

Origem: a revisão do merge do plano `my-docker` (W-3 e W-4).

## 1. Problema

Uma migração muda caminhos e portas, mas nada corrige quem aponta para eles.

- **`/normalize-projects`** só reporta: `rules/rules.md` diz que "a normalization never rewrites code", e o gate
  (`scripts/aiwp-gate.sh`, a lista de arquivos de uma normalização) aceita no branch `feat/ai-workspace-migration` só
  documentação, imagens, `.gitignore` e o `.env` de exemplo. Um caminho do workspace antigo num compose, num config ou
  num script vai para o `AI-WORKSPACE-MIGRATION.md` como gap, e a pessoa precisa pedir outro plano para corrigir.
- **`/import-workspace`** copia os arquivos como estão e não ajusta caminho nenhum.
- **Portas:** uma stack remapeada (`my-docker`, BR-8) deixa para trás quem conectava na porta antiga.

O que a pessoa pediu: a correção acontece na própria migração (ela pode ver antes o que vai mudar), e a regra existe
num lugar só: a do `/normalize-projects` é a principal, e o `/import-workspace` a importa com `@`.

## 2. Opções

### Onde a regra mora

| Opção | Ganho | Custo |
| --- | --- | --- |
| **A. `rules/skills/normalize-projects/references.md`**, dona do `/normalize-projects`; o import aponta para ela com `@` | Segue a decisão da pessoa: o normalize é a regra principal | O import depende de um arquivo de outra skill |
| B. `rules/migration-references.md`, regra geral, as duas skills apontam | Neutra | Contra a decisão: a regra deixa de ser do normalize |

### Como o gate aceita a correção

| Opção | Ganho | Custo |
| --- | --- | --- |
| **A. Substituição pura:** o plano aprovado registra o mapa antigo → novo; o gate aceita, num arquivo fora da lista de hoje, só linhas cuja diferença é trocar um valor do mapa pelo seu novo | A proteção continua: nenhuma lógica muda escondida numa normalização | O gate ganha uma verificação nova, com testes |
| B. O gate aceita qualquer arquivo listado no plano aprovado | Simples | Uma linha aprovada abre o arquivo inteiro |
| C. A correção vai num branch próprio, fora da normalização, por `/merge` comum | Gate intacto | Volta ao problema: um segundo passo |

## 3. Recomendação

Regra A e gate A. A regra de `rules.md` muda de "never rewrites code" para "never rewrites code, except the references
of the approved map".

## 4. Desenho

### A regra (`rules/skills/normalize-projects/references.md`)

- **O mapa:** cada caminho do workspace antigo e o seu novo (a pasta da POC, da ferramenta, da stack, do projeto), e
  cada porta remapeada (`5432 → 25432`).
- **O que é referência:** o valor exato do mapa (caminho absoluto, `host:porta`, `PORT=<n>`) em qualquer arquivo de
  texto versionado: compose, config, `.env.example`, script, documentação.
- **O que nunca muda:** um `.env` com valores (é nomeado, nunca aberto), um segredo, qualquer coisa além do valor
  trocado na linha.
- **Como aparece:** uma linha do plano por arquivo, com cada troca (antes → depois, arquivo e linha), aprovada como as
  outras.

### `/normalize-projects`

- Um analista acha as referências (o analista de conformidade, com o mapa); as trocas entram no plano.
- No estágio 2, depois da aprovação, as trocas viram um commit próprio no branch de normalização.
- O gate verifica a substituição pura (opção A).

### `/import-workspace`

- Lê a regra por uma linha `@rules/skills/normalize-projects/references.md`.
- Aplica ao que ele escreve em `custom/` (POCs, ferramentas, stacks de `my-docker`), mostrando as trocas no plano do
  import.
- Para os projetos, grava o mapa no estado do import (`custom/migrations/import-<data>.json`), e a normalização de cada
  projeto o usa.

### O ponteiro `@` no produto

- `AGENTS.md` define: uma linha que contém só `@<path>`, numa rule, skill ou agent do workspace, manda ler aquele
  arquivo inteiro, com o caminho relativo à raiz do workspace, quando o arquivo que a contém se aplica. Um `@` em
  qualquer outro lugar não é ponteiro.
- É a mesma convenção desta manutenção, levada ao produto.

## 5. Decisões

Já decididas pela pessoa:

- Um plano próprio; a etapa de import do `my-docker` vem depois dele.
- A correção acontece na migração, com as trocas mostradas antes.
- A regra é do `/normalize-projects`; o `/import-workspace` a importa com `@`.
- A convenção `@` entra no produto.

Em aberto:

- **D-1. Onde a regra mora.** Recomendado: `rules/skills/normalize-projects/references.md` (opção A).
- **D-2. Como o gate aceita.** Recomendado: substituição pura do mapa aprovado (opção A).
- **D-3. Quais arquivos.** Recomendado: qualquer arquivo de texto versionado, só o valor do mapa. Alternativa: só
  configuração (compose, config, `.env.example`), nunca código-fonte.
- **D-4. Alcance do `@`.** Recomendado: rules, skills e agents do workspace, incluindo o custom layer
  (`custom/my-rules/`).
