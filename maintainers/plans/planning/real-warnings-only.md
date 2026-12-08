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
