# Request mais rápido: cada prova uma vez, no momento certo

Status: draft (2026-12-06). Criticality: high.

## Contexto

O desenvolvimento está lento. A hipótese do dono: as sessões de request, na manutenção e provavelmente no produto,
rodam dezenas de testes desnecessários, mesmo depois de as regras terem sido aliviadas. Uma primeira análise, só de
leitura (regras, skills, transcripts de sessão e telemetria), confirma parte da hipótese e mostra que outra parte já
foi resolvida.

| Medida | Valor | Fonte |
| --- | --- | --- |
| Tempo de Bash gasto em verificação | 18,7 h de 20,5 h (91%) | telemetria, 22 dias |
| Verificação no tempo total das threads | 27% | telemetria |
| Tempo ativo com algum teste rodando | 12h12m de 24h46m (49%) | 16 sessões de request |
| Tempo de modelo dos subagentes | 13h50m (60% do tempo ativo deles) | 16 sessões de request |
| `check.sh` fora do merge | 32 execuções, 3h38m | 16 sessões de request |
| `check.sh` por merge | cerca de 3,2 execuções | 66 sessões |
| Mediana do `check.sh` | 18 s em 17/11, 7m29s em 06/12 | transcripts |
| Repetição sem nenhuma mudança desde a execução anterior | 301 execuções, 1h35m | 16 sessões de request |
| Contexto de um subagente no primeiro turno | 14 mil a 36 mil tokens | 272 transcripts de subagentes |

- A regra "o stage testa só a sua diferença", de 06/12, já funciona: as suítes completas fora do merge caíram de 46
  execuções (4h05m) para 3 (5 s) nas sessões seguintes.
- O que sobra não é a quantidade de testes: é a duração do `check.sh`, as repetições dele no merge, as suítes de
  cenário inteiras (7 a 15 min) dentro dos stages, as repetições sem mudança e o tempo de modelo dos subagentes.
- As regras se contradizem em pelo menos dez pontos na manutenção e em outros no produto. Exemplo: `/caw-commit` exige
  que `/caw-check` tenha passado a cada commit, e `/caw-check` diz "nunca para fechar um stage".
- Todo subagente herda cerca de 10 mil tokens de regras. As regras que o perfil manda seguir quase nunca são lidas:
  `quality.md` não foi aberto em nenhuma das 47 execuções recentes do `developer`.
- A prática já é orquestração (os subagentes fazem a maior parte das edições e dos comandos), mas o texto das skills
  diz que a sessão é o developer. Nenhum subagente reporta progresso.
- As medidas detalhadas ficam fora do repositório, em `tmp/`, que o git ignora.

Tudo o que o dono escreveu é hipótese, salvo o que ele espera das sessões executoras; por isso este plano é uma
investigação: cada frente é testada e medida antes de virar regra.

## Instruções

### O que se espera de um request

- A execução de um request deve garantir que o que foi feito funciona; rodar testes unitários só quando a linguagem
  da modificação os tem, e só no que foi criado, alterado e em quem chama o que foi alterado; garantir que nada foi
  feito além do pedido; não criar contradições entre documentos, instruções, regras e scripts; garantir que o que
  funcionava não parou de funcionar.
- "Não parou de funcionar" tem duas provas diferentes: a carga do repositório inteiro (tudo ainda carrega e se liga;
  nos projetos, o build completo da aplicação) e a execução em `--dry-run` dos scripts alterados. `--help` não é
  prova de funcionamento.
- Ao concluir, `/merge` e `/caw-merge` devem: usar o perfil reviewer em subagentes com instruções, sem o contexto da
  sessão, em opus high salvo pedido em contrário; comparar a branch de trabalho com `developer`; garantir que nada
  foi feito além do pedido; provar com build completo, ou dry-run dos scripts alterados, que a aplicação e os scripts
  funcionam.
- O pedido do humano tem prioridade sobre qualquer regra. Um pedido contra uma regra vira uma pergunta
  (`AskUserQuestion`) que explica a regra e oferece: seguir assim mesmo, ou cancelar e seguir a regra.
- As regras duras existem para evitar erros destrutivos. Também são hipótese: validar, provar e verificar se cada uma
  é realmente necessária.

### O registro de execução

- Ao abrir a branch de trabalho, criar na raiz do clone um arquivo com a identidade dela, ignorado pelo git (algo
  como `.work-branch-hash`), apagado junto com a branch.
- Os scripts registram a execução em `.work/logs/<hash da branch>/`, na raiz, na manutenção e no produto. A pasta
  `.work/` é criada se não existir no início do request. Premissa: no produto ela existe. Isso não depende do
  request `work-folder` nem muda o que ele faz.
- Um log por script, identificando as etapas.
- Um arquivo JSON na mesma pasta (algo como `request-steps.json`) guarda o andamento, as etapas e onde está o
  resultado de cada coisa, com tudo o que for preciso para acesso rápido e determinístico.
- Uma etapa não roda de novo, a não ser que seja necessário por algo não ter passado.
- Evoluções propostas: gravar em cada etapa o commit em que ela rodou, para que só seja pulada sem nada alterado
  desde então; o nome da sessão dentro do JSON, não no nome da pasta, porque muda ao longo do request e um request
  pode ter várias sessões; só scripts escrevem o registro, nunca o modelo.

### Subagentes e a sessão executora

- Subagentes têm regras duras e regras de como executar a tarefa, mas nunca precisam ler as regras do workspace ou
  do mantenedor.
- O briefing traz informação clara: o que fazer, como fazer e as regras que se aplicam só àquela tarefa.
- Um arquivo ou instrução de que o subagente precisa é passado por caminho, para não carregar o contexto da sessão
  executora.
- Subagentes passam orientações periódicas da execução para a sessão executora.
- A sessão executora trabalha, na maior parte das vezes, como orquestradora.
- O alvo: manter a autonomia já alcançada, com segurança e validações determinísticas, e chegar o mais perto
  possível de uma sessão simples em que o usuário faz pedido por pedido.

### A investigação

- O plano vira um request de investigação. Cada etapa tem uma hipótese, um experimento, uma medida contra a linha de
  base acima e uma decisão do dono: sair do "eu acho" para evidências, com scripts de exemplo e cenários simulados,
  decidindo onde vale afrouxar uma regra e onde vale movê-la para uma etapa final.
- Etapas propostas:
  1. Instrumento: a linha de base, os scripts de medição no repositório e o registro de execução em protótipo.
  2. Pular o que já passou: `check.sh` por suíte, simulando um merge com um commit de documentação depois.
  3. A duração do `check.sh`: por que cresceu, a seleção pelo que mudou, um cenário em vez da suíte inteira.
  4. "Ainda funciona": a carga do repositório inteiro e o dry-run em scripts de exemplo, com defeitos plantados,
     para saber qual prova pega cada defeito e em quanto tempo.
  5. O merge: reviewer medium contra high sobre merges já feitos; o que o qa do merge e a return review dupla
     encontraram; changelog e bloco Execution antes da rodada.
  6. Os subagentes: briefing autocontido, pacote de regras por tipo de tarefa, início sem os `CLAUDE.md`, regras
     duras injetadas por hook, progresso pelo registro de execução.
  7. As regras: uma tabela única de provas por momento (stage, merge, promoção), a lista de contradições e as regras
     duras, uma a uma.
  8. Fecho: o relatório com as decisões e a economia medida.
- Corrigir o máximo possível na mesma sessão e na mesma branch, com um único `/caw-merge` no final. O que puder
  ficar para depois, sem prioridade, vira um request novo para cada item.
- Investigar na manutenção e levar ao produto o que for decidido.
- Os requests pendentes `test-the-difference` e `fast-suites` saem da fila: este plano os substitui. Seguir as
  regras que estão hoje em `developer`; a migração do `index-json` cuida do arquivo depois.
- Nesta sessão, menos automação e mais interação com o dono; todos os subagentes em Fable.
- A telemetria das sessões (Grafana) complementa a análise.

## Orientações finais

1. Avalie esta proposta antes de agir sobre ela.
2. Pergunte quando houver dúvida.
3. Pesquise as boas práticas na web só com termos genéricos: nunca um nome de empresa, cliente ou projeto, um
   caminho ou uma URL interna em uma busca.
4. Não se prenda a este texto: evolua a ideia e proponha melhorias.
5. Lacunas encontradas:
   - Como `test-the-difference` e `fast-suites` saem da fila pelas regras de hoje, e o que acontece com o plano
     `test-the-difference.md`?
   - O que entra no hash da branch de trabalho: o nome dela, o commit em que nasceu, os dois?
   - O registro cobre também os comandos que a sessão roda fora de `caw-work.sh run`, como o `check.sh` do merge?
   - Quando os registros de `.work/logs/` de um trabalho encerrado são apagados?
   - Este request roda na própria branch antes do merge, como `index-json-part-2`, ou precisa de outra forma?
   - Que evidência basta para retirar ou afrouxar uma regra dura?
   - Como este plano se ordena com `merge-queue` e `final-review`, que também mudam `/caw-merge`, e com
     `rules-size-budget` e `measure-quality-indicators`, do mesmo assunto?
   - Os requests em andamento `index-json` e `work-folder` mudam os mesmos scripts e pastas: quem entra primeiro em
     `developer`?
   - O tempo de modelo dos subagentes é o maior bloco medido: qual etapa o ataca (modelo, esforço, tamanho do stage)?
