# Orquestração por Workflow: produto primeiro, maintainer por importação

## Contexto

- O Claude Code tem a tool `Workflow`: um script em JavaScript que orquestra subagents de forma determinística
  (`agent()`, `pipeline()`, `parallel()`, `phase()`), roda em background e devolve um resultado ao fim.
- `agent()` aceita `model`, `effort` e `agentType`, o que atende a regra de modelo e esforço explícitos em toda chamada
  de subagent (`workspace/rules/models.md`) e permite usar os perfis do produto (`reviewer`, `developer`, `qa`).
- O `Workflow` só roda com opt-in explícito; uma skill cujas instruções mandam chamá-lo conta como esse opt-in, então
  digitar a skill basta.
- Na conversa que originou este plano, os pontos de encaixe levantados foram:
  - a revisão do merge: o `reviewer` levanta os achados e um BLOCKER de segurança só conta confirmado por uma segunda
    revisão de contexto limpo (`review.md`), o padrão "find → verify" da tool;
  - a avaliação do uso real: leitores em paralelo de transcripts, prompt log e medições, cada um por um ângulo;
  - as etapas de um request, em parte: etapas em paralelo só em caminhos disjuntos, com as provas da etapa.
- E os pontos em que não encaixa: o que depende da pessoa no meio (o push do `/merge`, o `AskUserQuestion`, o quadro de
  avisos), a `isolation: 'worktree'` (a área de trabalho é o clone de `.work/clones/`, com seus hooks), e
  promoção, bugfix e tradução, que não rodam suítes.

## Instruções

### Regra mandatória: produto primeiro, sem cópia

- A orquestração nasce no produto (`workspace/`) e o maintainer só a importa, nunca a copia.

### Etapa 1: produto

- A orquestração por `Workflow` entra nas skills do produto (`workspace/rules/skills/`) onde encaixa.

### Etapa 2: maintainer

- As skills `caw-` correspondentes passam a usá-la só pelo que já importam do produto: a primeira linha
  `@workspace/rules/skills/<name>/SKILL.md` e as seções "Ignore from the product skill", "Mapping" e "CAW rules".
- Nada da lógica ou do script do workflow é repetido em `.claude/`.

## Orientações finais

1. Avalie esta proposta antes de agir sobre ela.
2. Pergunte em caso de dúvida.
3. Pesquise as boas práticas na web só com termos genéricos: nunca o nome de uma empresa, cliente ou projeto, um
   caminho ou uma URL interna numa busca.
4. Não se prenda só a este texto: evolua a ideia e proponha melhorias.
5. Lacunas encontradas:
   - Quais skills do produto entram na etapa 1: só a revisão do `/merge`, ou também a avaliação e as etapas do
     `/request`?
   - O script do workflow vive onde no produto: inline no `SKILL.md`, num arquivo de `workspace/scripts/` chamado por
     `scriptPath`, ou como workflow salvo e nomeado?
   - Os subagents de um workflow passam pelos hooks da sessão (no produto `guard-bash` e `guard-subagent-model`; aqui
     `tests/caw-guard.sh` e o formato de pergunta)? Precisa ser provado antes de confiar neles.
   - Como o mapping de modelo e esforço do maintainer (`.claude/rules/models.md`) chega a um script importado do
     produto: por `args`, ou o script lê os perfis de `agentType`?
   - Qual o teto de agentes e de custo por execução (a diretriz da sessão é menos de 10)?
   - Como o workflow se encaixa no request `final-review` (`to-do`), que é uma revisão, e no `merge-queue` (`to-do`),
     que limita um merge por vez?
   - Um workflow que falha no meio: retoma com `resumeFromRunId` ou volta ao fluxo atual sem workflow?
