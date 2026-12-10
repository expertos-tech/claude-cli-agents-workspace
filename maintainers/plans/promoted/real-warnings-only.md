# Warning só de verdade: fim do loop de confirmações em alterações simples

## Contexto

- Em alterações simples, a sessão entra num loop de warnings: pede várias confirmações de coisas que o dono pediu e que
  já tinham sido fechadas na conversa.
- Mostrar warnings parece ter virado uma obrigação de fim de tarefa, como se fosse preciso mostrar algum, mesmo quando
  é óbvio ou quando o dono já respondeu em alguma etapa.
- Exemplo do dono: pedido "crie um campo no `index.json`"; a sessão mostra um warning dizendo que o campo não existe e
  não passa no validador. É óbvio, e é justamente o que foi pedido para mudar.
- Hoje, nas regras do produto: `workspace/rules/security.md` "Warnings" diz que "tudo o mais que um validador encontra
  é um warning" (boa prática, ideia de hardening, cenário de fuga deliberada), e `workspace/rules/review.md`
  "Findings" diz que WARNING é "todo o resto", inclusive uma possibilidade teórica. Já existem freios parciais:
  `review.md` não repete o que o dono autorizou ou já decidiu, e `workspace/rules/quality.md` diz que a sessão de
  trabalho "nunca persegue erros hipotéticos, extremamente raros". A definição larga e os freios estão em arquivos
  diferentes.

## Instruções

### O que é warning de verdade

- Warning é só:
  1. algo que a sessão não consegue resolver;
  2. algo que vai quebrar uma regra dura;
  3. um pedido que quebra um fluxo.
- Fora disso não há warning: o que é consequência óbvia do próprio pedido (o campo novo que o validador ainda não
  conhece, no exemplo) não é mostrado.
- Mostrar warnings não é obrigação de fim de tarefa: nenhum warning é o resultado normal de uma alteração simples.

### Antes de perguntar

- Revisar o pedido original antes de qualquer pergunta.
- Pedir confirmação só do que pode realmente gerar erro.
- No resto, seguir a regra que foi pedida. A exceção é quando essa regra quebra o produto ou o mantenedor.
- Não perguntar de novo o que o dono já respondeu em alguma etapa.
- Parar de procurar situações raras e altamente hipotéticas.

### Regras e revisão

- Procurar duplicidades da mesma regra (a definição de warning e seus freios espalhados pelas regras, skills e
  agentes).
- Usar subagentes para validar e revisar o que foi feito, seguindo as regras que já existem.

## Orientações finais

1. Avalie esta proposta antes de agir sobre ela.
2. Pergunte quando houver dúvida.
3. Pesquise as boas práticas na web apenas com termos genéricos: nunca um nome de empresa, cliente ou projeto, um
   caminho ou uma URL interna numa busca.
4. Não se prenda só a este texto: evolua a ideia e proponha melhorias.
5. Lacunas encontradas:
   - O "achado do validador" que hoje é warning (boa prática, hardening, risco `LOW` de higiene) deixa de existir,
     vira uma correção feita pela própria sessão, ou vai para outro lugar (uma linha no quadro de fechamento)?
   - Um termo de empresa num repositório público, hoje um warning com confirmação (`.claude/rules/security.md`), entra
     em qual dos três casos, ou fica como exceção nomeada?
   - Os níveis `HIGH`, `MEDIUM`, `LOW` do formato do warning continuam, ou só restam os que cabem nos três casos?
   - "Um pedido que quebra um fluxo": fluxo do git flow, do índice, ou qualquer fluxo do produto e da manutenção?
   - A mudança vale para o produto (`workspace/rules/`) e para a manutenção (`.claude/`) juntos, com a regra no
     produto e a camada só mapeando?
   - O plano `product-use-fixes` (em `planning`) também trata dos quadros de fim de etapa: este plano o complementa,
     ou um absorve o outro?

## Problema

A definição de warning é larga e está repetida. `workspace/rules/security.md` "Warnings" diz que tudo o mais que um
validador encontra é warning, e `workspace/rules/review.md` "Findings" diz que WARNING é todo o resto, até uma
possibilidade teórica. Os freios (não repetir o decidido, não perseguir o hipotético) estão em outros arquivos:
`review.md` "Not a finding", `quality.md`, `AGENTS.md`, `models.md`, os agentes `qa`, `reviewer` e `architect`,
`git.md` "Waves", `request-writing.md` passo 9 e, na manutenção, `process.md` e as camadas de `security` e `review`.
Com a definição larga, o quadro de warnings virou ritual de fim de tarefa.

## Opções

- A. Uma definição só, estreita, no produto (`security.md` "Warnings"): os três casos, o que não é warning, o que
  fazer antes de perguntar; todo o resto do produto e as camadas da manutenção só apontam para ela. Custo: reescrever
  as passagens que repetem ou alargam a definição.
- B. Só acrescentar os freios onde faltam, mantendo a definição larga. Custo: a contradição continua; o próximo
  arquivo que alargar a definição traz o loop de volta.

## Recomendação

A, porque o problema é a definição larga e repetida, não a falta de mais um freio.

## Desenho

- Warning é só um de três casos: algo que a sessão não consegue resolver sozinha; algo que quebraria uma regra dura;
  um pedido que, como foi pedido, quebra um fluxo definido do produto ou da manutenção.
- Não é warning: a consequência óbvia do próprio pedido; o que o dono pediu ou já respondeu em qualquer etapa; um caso
  raro ou altamente hipotético; uma lacuna que uma proteção existente já cobre. Um defeito pequeno e óbvio, dentro do
  escopo, a sessão corrige e cita no relatório, sem perguntar; o reviewer e o qa o entregam como correção, não como
  warning.
- Nenhum warning é o resultado normal; sem warning, não há quadro de warnings.
- Antes de qualquer pergunta ou quadro: reler o pedido original e as respostas já dadas; perguntar só o que pode
  realmente gerar erro; no resto, seguir a regra pedida, salvo quando ela quebra o produto ou o mantenedor.
- Cada warning diz o seu caso; os níveis `HIGH`, `MEDIUM`, `LOW` saem do formato.
- A definição vive uma vez, no produto; regras, skills, agentes e camadas apontam para ela, sem repetir nem alargar.

## Decisões

- D-1. O achado do validador fora dos três casos (boa prática, hardening, higiene): a sessão corrige quando é pequeno
  e dentro do escopo, e cita no `Done`; senão, é descartado. Decisão assumida.
- D-2. Termo de empresa num repositório público: caso 1 (a sessão não julga sozinha se o nome pode ser público); a
  confirmação continua, perguntada uma vez. Decisão assumida.
- D-3. Os níveis `HIGH`, `MEDIUM`, `LOW` saem; cada warning diz o seu caso. Decisão assumida.
- D-4. "Quebra um fluxo": qualquer fluxo definido do produto ou da manutenção, com sua regra, skill ou script.
  Decisão assumida.
- D-5. Produto e manutenção juntos: a regra no produto, as camadas só mapeiam. Decisão assumida.
- D-6. A linha `WARNING:` que um hook ou script imprime só vai ao quadro quando cai num dos três casos. Decisão
  assumida.
- D-7. `product-use-fixes` complementa este plano (ele cuida de os quadros aparecerem no produto, este do que entra
  neles); nenhum absorve o outro. Decisão assumida.
- D-8. Ordem: depois de `product-urgent-fixes` (em `doing`, muda os mesmos arquivos), sugerida, e nunca ao mesmo tempo
  (`notWith`). Decisão assumida.
- D-9. A etapa das regras do produto roda com effort `high` (toca `security.md`, piso da regra); a das camadas,
  `medium`.
- Respondido pelo dono em 2026-12-09: nenhuma pergunta de confirmação; só warning de verdade.
