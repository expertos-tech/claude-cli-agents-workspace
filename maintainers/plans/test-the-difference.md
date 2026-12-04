# Testar só a diferença, e um arquivo por responsabilidade

Status: request: maintainers/requests/test-the-difference.md (2026-12-02). Criticality: high.

## 1. Problema

Um request de 2026-12-02 levou horas a mais do que precisava. Os agentes rodavam, a cada rodada e a cada correção,
os testes de unidade, as suítes de ponta a ponta, o `validate.sh` e depois o `tests/check.sh`, que já roda tudo isso
para o que mudou. No mesmo request, `workspace/scripts/workspace-import.py` foi de 2141 para cerca de 4900 linhas num
arquivo só, e cada correção e cada revisão precisou ler o arquivo inteiro.

As duas regras que teriam evitado isso existem no produto, em `workspace/rules/quality.md`:

- "during the work, run only the tests of what changed ... The full run happens once, at the gate ... NEVER run a whole
  suite after any change" (seção "Tests");
- "One responsibility per module, class and function" (seção "Design").

A manutenção desligou as duas: `.claude/session-index.md` diz "`rules/quality.md`: the maintenance does not follow
it". O que sobrou na manutenção empurra para o contrário:

| Onde | Texto | Efeito |
| --- | --- | --- |
| `.claude/rules/process.md` passo 4 | "implements, tests what it did, fixes and tests again" | sem o que rodar nem quando |
| `.claude/rules/process.md` passo 5 | "Every change: `bash tests/check.sh ...`" | lido como "a cada edição" |
| `.claude/skills/caw-check/SKILL.md` | "Use after every change and before a commit" | o mesmo |
| `.claude/skills/caw-request/SKILL.md` | "Prove each step: `/caw-check`" | o mesmo |
| `.claude/agents/script-engineer.md` | a suíte do que tocou mais o `validate.sh` | duplica o `check.sh` |
| `.claude/rules/scripts.md` | lint via `validate.sh` à mão | duplica o `check.sh` |
| `tests/check.sh` | roda `caw-work`, `caw-layers-tests`, `caw-session-index`, `caw-language` e `review-fixtures` sempre | testa o que não mudou |
| `.claude/skills/caw-merge/SKILL.md` "Release" | `check.sh --all --base <last tag>` | toda suíte, mudada ou não |

Mesmo o produto é mais fraco que a regra do dono. "Only the tests of what changed" inclui as suítes de ponta a ponta
do arquivo alterado durante a implementação. Além disso, "one responsibility per module" não tem limite que se meça,
checagem no gate nem pergunta do reviewer. Já existem vários scripts acima de 2000 linhas.

A correção na sessão foi para a memória do agente: fica fora do repositório, os subagentes não a veem e o produto
instalado não ganha nada.

## 2. O que o dono decidiu

1. Deduplicar: a regra fica no produto, e a manutenção a usa por `@` nos `caw-*` e nas regras. A camada diz só o que
   desliga do produto e o que a manutenção acrescenta.
2. Na branch de trabalho, testar só a diferença, em qualquer linguagem, não só em Python. "Completo" só na `main`, e
   mesmo assim entre aspas: completo por grupos de dependência. O que não mudou e não tem impacto no que mudou não
   precisa de teste, porque, se chegou na `main`, já foi testado antes.
3. A regra de testes e o limite de tamanho entram no produto (`quality.md`), com aviso no gate e pergunta do reviewer.
4. A memória do agente é limpa quando a regra estiver no repositório.

O fluxo do desenvolvedor, nas palavras do dono:

1. entender e validar o pedido;
2. pesquisar;
3. implementar: código e testes de unidade;
4. compilar;
5. executar;
6. terminado tudo: os testes totais, mas só da diferença.

## 3. Opções

| Opção | Como | Prós | Contras |
| --- | --- | --- | --- |
| A | Reescrever o ritmo dos testes em cada arquivo da manutenção (`process.md`, `caw-check`, `caw-request`, agentes) | rápido | o texto duplicado volta a divergir; o produto continua fraco |
| B | O produto (`quality.md`) é a fonte única; a manutenção ganha a camada `.claude/rules/quality.md` por `@` e os outros arquivos só apontam para ela | uma regra, um lugar; o produto instalado ganha junto; o check `caw-layers` já valida camadas | mexe no produto e no gate, effort high |

**Recomendação: B.** É a decisão 1 do dono e a forma que o repositório já usa para `git`, `review`, `security`,
`models`, `docs` e `scripts`.

## 4. Desenho

### 4.1 O fluxo do desenvolvedor (produto, `quality.md` "Tests")

Uma subseção "Development flow" substitui a linha "during the work, run only the tests of what changed", valendo para
qualquer linguagem:

| Passo | O que roda | O que nunca roda aqui |
| --- | --- | --- |
| 1. Entender e validar o pedido | nada | |
| 2. Pesquisar | leitura, busca | |
| 3. Implementar | código e os testes de unidade do que mudou | suíte de ponta a ponta, lint em lote, gate, `validate.sh` |
| 4. Compilar | o build ou a checagem de sintaxe da linguagem (`go build`, `tsc --noEmit`, `py_compile`, `bash -n`...) | o mesmo |
| 5. Executar | o que mudou, uma vez, no caminho principal (um script: `--help` e uma chamada real em pasta temporária), conforme "Verification mode" | o mesmo |
| 6. Terminado tudo | uma prova só da diferença: o gate com `--base`, que escolhe as suítes, o lint e o format dos arquivos alterados e do que depende deles | `--all`, prova pesada repetida sem mudança no que ela prova |

Falha no passo 6: roda aquele teste sozinho, corrige e roda o gate mais uma vez. O check ledger reaproveita o que
continua valendo.

### 4.2 Merge da branch de trabalho no `developer`

Já é só a diferença (`--base origin/developer`). Falta o `tests/check.sh` aplicar a mesma regra às suítes dele:
`caw-work`, `caw-layers-tests`, `caw-session-index`, `caw-language` e o juiz de `review-fixtures` passam a rodar só
quando as entradas deles mudaram, como o `suite_inputs` do `check-workspace.sh`, com o mesmo ledger.

### 4.3 Release na `main`: "completo" por dependência

- A release prova a diferença desde a última tag e o que depende dela (`suite_inputs`), não toda suíte. O que já está
  na `main` foi provado quando entrou.
- O `--all` de hoje mistura duas coisas: rodar toda suíte e continuar depois de uma falha. A release precisa só da
  segunda, para mostrar todos os avisos de uma vez. Ela ganha uma opção própria (D-8), e o `--all` fica só para quando
  o dono pedir.
- As traduções continuam estritas na release, como hoje.
- As fixtures do reviewer (chamam o modelo) só rodam na release quando as entradas delas mudaram desde a última tag:
  o reviewer, as regras de revisão, as regras duras de segurança ou as próprias fixtures.
- Fica coerente com a mutation só na diferença da release (`profiles.md` D-10).

### 4.4 Tamanho e responsabilidade (produto, `quality.md` "Design")

- Um arquivo de código, em qualquer linguagem e com testes incluídos (código gerado excluído), acima de 800 linhas é
  um aviso (D-7).
- O gate (`check-workspace.sh`, e o gate de projeto) mostra o aviso só para arquivos alterados na diferença, o que
  mantém a regra 2 do dono: um arquivo grande que ninguém tocou não aparece.
- O reviewer ganha a pergunta: "algum arquivo alterado mistura responsabilidades ou passou do limite?"
- O aviso vai ao quadro de avisos (`fix`, `request`, `accept`), sem bloquear, como em `validators-warn-not-block`.
- Os arquivos grandes que já existem viram aviso quando forem alterados. O primeiro é a divisão planejada do
  `workspace-import.py`.

### 4.5 Deduplicação na manutenção

- Nova camada `.claude/rules/quality.md`: `@workspace/rules/quality.md`, e depois "Ignore from the product rule" (o que
  é só de projeto: unit tests obrigatórios por módulo de projeto, test seed, a cobertura do gate de projeto, a captura
  de mensagem real), "Mapping" (o gate → `/caw-merge`, `check-workspace.sh` → `tests/check.sh`) e "CAW rules" só com
  o que a manutenção acrescenta.
- `.claude/session-index.md`: sai a linha que exclui o `quality.md`; o índice passa a pedi-lo ao mexer em código,
  testes ou script.
- O texto de ritmo duplicado sai e vira referência à regra: `process.md` passos 4 e 5, a descrição e o passo 1 do
  `caw-check`, o "Prove each step" do `caw-request`, o `script-engineer.md` (dos dois lados, produto e manutenção) e a
  linha de lint de `.claude/rules/scripts.md`.
- Os agentes de `.claude/agents/` repetem os de `workspace/rules/agents/` (`reviewer`, `verifier`, `script-engineer`,
  `docs-writer`, `requirements-analyst`, `web-researcher`). Eles viram camadas (D-6), com só o que difere do
  produto, e uma execução real prova que cada subagente lê o arquivo do produto e segue todas as instruções dele que
  se aplicam.

### 4.6 Memória do agente

Depois do merge: apagar `one-proof-per-round` e corrigir `merge-developer-before-testing`, que hoje manda fazer merge
"before any test (unit, ...)", para "merge só antes da prova do passo 6". Fica fora do repositório, no fechamento do
request.

## 5. Decisões

| # | Decisão | Situação |
| --- | --- | --- |
| D-1 | A regra fica no produto; a manutenção a usa por camada `@`, só com o que desliga e o que acrescenta | decidida pelo dono |
| D-2 | O fluxo do desenvolvedor da seção 4.1, para qualquer linguagem; só a diferença na branch de trabalho | decidida pelo dono |
| D-3 | Release "completa" por dependência desde a última tag, não toda suíte | decidida pelo dono |
| D-4 | Regra de testes e limite de tamanho no `quality.md` do produto, aviso no gate e pergunta do reviewer | decidida pelo dono |
| D-5 | Limpar a memória do agente depois do merge | decidida pelo dono |
| D-6 | Os agentes de `.claude/agents/` também viram camadas sobre `workspace/rules/agents/`, estendendo a definição do ponteiro (`CLAUDE.md` "Layout") e o check `caw-layers` | decidida pelo dono (2026-12-04), com a prova por execução real de que o subagente carrega o arquivo do produto |
| D-7 | Limite de 800 linhas, com testes, sem código gerado, aviso só para arquivo alterado | assumida; o dono pode mudar |
| D-8 | A release ganha uma opção "continuar depois de falha" separada do `--all` | assumida |
| D-9 | "Executar" é rodar o que mudou uma vez, no caminho principal, conforme "Verification mode" | assumida |

## 6. Ordem e conflitos

- `profiles` (em `doing/`) renomeia `implementer` e `test-engineer`, mexe nos agentes e cita o `quality.md`. Este plano
  roda depois do merge dele.
- `import-workspace-code-folders` (em `doing/`) é a origem dos achados; a divisão planejada do `workspace-import.py` é
  o primeiro caso do limite.
- `rules-size-budget` e `final-review`: este plano tira texto duplicado da manutenção. O texto que entra no produto
  fica no `quality.md`, que tem `paths:` e não carrega em toda sessão.

## 7. Fora do escopo

- Dividir os scripts grandes que já existem: um request por arquivo, quando o aviso aparecer.
- Mudar o gate de cobertura de 85%.

## 8. Etapas previstas

| Etapa | O que | Effort |
| --- | --- | --- |
| 1 | `quality.md` do produto (fluxo, limite), aviso de tamanho e opção de release no `check-workspace.sh`, pergunta do reviewer | high (gate) |
| 2 | Camada `.claude/rules/quality.md`, índice da sessão, remoção do texto duplicado, seleção por entrada no `tests/check.sh` | high (gate e hook) |
| 3 | Release do `/caw-merge` sem `--all`, fixtures por entrada; os agentes como camadas (D-6), com a prova por execução real | high |
