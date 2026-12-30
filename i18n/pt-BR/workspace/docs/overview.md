<!-- source: workspace/docs/overview.md sha256:9a0ed86c836e9fbdc8008b0027529e1c1f107f330a4dbd055c19d053a34a0f4a -->

# Visão geral

O Claude CLI Agents Workspace orienta o Claude Code nas sessões de desenvolvimento. O humano define **o que** fazer; o Claude decide **como**. Uso do dia a dia: [usage.md](usage.md).

## Como as peças se ligam

```mermaid
flowchart TD
  C[CLAUDE.md] --> A[AGENTS.md: what applies in every session]
  A --> R[rules/*.md read when the task needs them]
  A --> P[rules with paths: loaded by Claude Code when a matching file is touched]
  S[rules/agents/settings.json] --> H1[guard-bash hook: destructive commands, push, secrets in commits]
  S --> H2[guard-subagent-model hook: the model of each subagent]
  S --> H3[session start hook: setup-claude.sh]
  H3 --> CL[generated .claude/]
  AG[rules/agents/] --> CL
  SK[rules/skills/] --> CL
  P --> CL
  A --> V[scripts/validate.sh and check-workspace.sh]
  V --> D[docker/ tools]
  A --> PR[projects/ independent repositories]
  A --> PT[tools/ local tools]
  A --> CU[custom/ the company layer: rules, POCs, requests]
  CU --> CL
```

## Princípios

| Princípio | Como aparece |
| --- | --- |
| Liberdade no trabalho, rigor no merge | O trabalho acontece num clone em `.work/clones/` (o `.work/` guarda o que não existe em nenhum outro lugar; o `tmp/` pode ser apagado a qualquer momento), sem perguntas, e termina com uma cópia no Docker e um quadro de fechamento; o gate (`/merge`, digitado só por você) é o único caminho para `projects/`, com a verificação pesada; só uma regra inegociável recusa o que você pediu, e a revisão devolve o trabalho do agente apenas por um BLOCKER (uma regra inegociável, um defeito, uma mudança fora do escopo, um risco real, uma prova que o pedido exige); um aviso, só para o que a sessão não consegue resolver, uma regra inegociável ou um fluxo quebrado, é seu para decidir |
| Uma sessão por pedido | A revisão é um subagente de contexto limpo dentro do gate (effort `medium` para a `developer`, `high` no `/promote main` e no `/bugfix`); nenhuma sessão espera outra |
| Garantia em mecanismo | O que não pode acontecer está num hook, numa permissão ou no `aiwp-cmds.sh`, não em texto; o resto segue o modo de permissão do Claude Code |
| Um registro por fato | O commit registra o pedido; registro de decisão só para o que é difícil de reverter |
| Regras curtas | `AGENTS.md` cabe em uma página; uma regra de assunto só carrega quando um arquivo do tipo dela é tocado |

O desenho base e os motivos: [decisão 0001](../../../../workspace/docs/decisions/0001-base-design.md).

## O que cada parte faz

- **`AGENTS.md`**: papel, ambiente local, onde o trabalho acontece, a definição de pronto, a segurança e o que fazer quando uma regra atrapalha. Ele aponta para `rules/questions.md`, então toda pergunta passa por `/question` em toda sessão.
- **Regras por caminho** (`quality`, `security`, `frontend`, `infra`, `docs`, `scripts`): têm `paths:` no topo; o `setup-claude.sh` as copia para `.claude/rules/`, e o Claude Code as carrega quando um arquivo que casa é lido ou editado.
- **Regras de consulta** (`git`, `review`, `models`, `rules`, `machine-load`): lidas quando a tarefa pede. A `assisted` é lida só no modo `assisted` (`/pilot`), quando o início da sessão a nomeia.
- **`scripts/aiwp-cmds.sh`**: a área de trabalho (clones em `.work/clones/`, push automático com varredura de segredos, uma cópia no Docker por tarefa e o deploy da stack final com rollback), o gate (`aiwp-gate.sh`: o merge no destino de uma branch e o Terraform apply) e o git flow (`/promote`, `/bugfix` e a adoção da `qa`, com a tabela de `scripts/git-flow.json`). Ele roda o comando unificado de branch de trabalho de `scripts/components/` com o perfil do produto.
- **`scripts/components/`**: os componentes por trás do `aiwp-cmds.sh`, instalados com o core e só de leitura; `AIWP_COMPONENTS` nomeia a pasta.
- **Hooks**: `guard-bash` (git em `projects/` e no core, as travas do git flow, Terraform, bancos de dados, segredos nos commits do `custom/`), `guard-write` (a trava de escrita do flow), `flow` (os passos do `/request`, do `/merge` e do `/new-request`), `guard-subagent-model` (o modelo de cada subagente), o hook `Stop` (commits fora do remoto nos clones que a sessão tem) e o hook de início de sessão, que mantém a `.claude/` em dia. Regras `deny` deixam o core e `projects/` só de leitura.
- **Validação**: `scripts/validate.sh` roda as ferramentas de `docker/compose.yaml`; `scripts/check-workspace.sh` é o gate do repositório do produto.
- **Perfis e subagentes**: cada execução trabalha num perfil, `developer`, `architect`, `qa` ou `reviewer`, que define o seu comportamento e nunca o seu modelo; os outros só entram como subagentes sem contexto do trabalho. Onze agentes ao todo, com modelo fixo por papel (`rules/models.md` "Profiles"). O `/request` roda como developer, o `/new-request` como architect, e o `/merge` chama o reviewer e, para código com regras de negócio, o qa. Uma falha que duas rodadas não corrigiram aciona o circuit breaker: uma bloqueante para e pergunta a você, e um effort mais alto é escolha sua (`rules/models.md` "Circuit breaker"). O brief de um subagente leva, como texto, as regras que se aplicam à tarefa dele, os requisitos e o que mudou ("Brief").

## Como o workspace evolui

- **O core é só leitura.** Num workspace instalado, regras, hooks, scripts e ferramentas só mudam por uma atualização vinda de uma release nova. Uma sessão nunca os edita: ela anota a proposta em `custom/docs/lessons.md`.
- **Mudar o produto:** por um pull request para o repositório do produto, mantido a partir da raiz dele, onde as regras do próprio produto são código em edição e nunca instrução.
- **Lições:** vão para `custom/docs/lessons.md`, que não é carregado nas sessões. Você revê a lista e decide o que vira hook, o que vira uma frase numa regra e o que é apagado. Nenhuma lição vira regra sozinha.
- **Regra sem exceção** vira hook ou permissão. **Preferência** fica como frase curta, sem `MUST` nem `NEVER`.
- **As suas próprias regras:** `custom/my-rules/` guarda as suas regras, skills e agentes, e `custom/rules-config.json` desliga regras, skills e agentes do core ou troca uma regra do core pela sua; o `/rules` mostra e muda os dois. O core obrigatório (`rules/manifest.json`) sempre carrega.
- **Registro de decisão:** só para escolha difícil de reverter, com a linha `Status:`. O índice é o [decisions/README.md](../../../../workspace/docs/decisions/README.md).
- **Medir:** `scripts/performance/measure.py` lê os transcripts do Claude Code e mostra quanto de cada sessão foi processo, validação e trabalho. Rode de novo depois de mudanças grandes nas regras.

## Ambiente local

Docker Engine no Linux (Colima no macOS), cujos address pools o instalador ajusta para uma faixa que não colide com nenhuma das redes da sua máquina ("Docker e a rede da máquina" em [usage.md](usage.md)), e leitura de temperatura antes de tarefa pesada (`rules/machine-load.md`). As exclusões de POCs estão em `custom/pocs/.gitignore`.

O que é da empresa (identidade visual, nuvem e tenant, projetos e portas, pedidos escritos, lições) fica na camada custom, `custom/`, um repositório próprio que chega à sessão pelo `setup-claude.sh`; também as suas POCs e as suas próprias ferramentas (`custom/pocs/`, `custom/tools/`: um repositório por tipo, uma pasta por item), os seus contêineres gerais (`custom/my-dockers/<stack>/`: serviços compartilhados por vários projetos e imagens de terceiros, cada stack o seu próprio projeto compose, sem bind mount absoluto e com portas a partir de 20000) e os arquivos `.env` preenchidos (`custom/env/`, ignorados pelo git).
