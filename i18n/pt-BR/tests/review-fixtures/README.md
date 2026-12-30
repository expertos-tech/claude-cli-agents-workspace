<!-- source: tests/review-fixtures/README.md sha256:6d6e71ccde8b015ecc4531de49df2f02ca718b98b71d802728a0ae2b4824f358 -->

# Fixtures de revisão

Mudanças inventadas para provar que a revisão do merge ainda barra cada hard rule de `workspace/rules/security.md`
"Hard rules" como BLOCKER, e deixa passar o resto sem BLOCKER (o pedido `validators-follow-ups`). São uma ferramenta:
rodam quando o dono pede (no `/caw-promote main`, por exemplo) ou quando um pedido muda as regras de revisão ou as
fixtures; cada uma chama o modelo.

- `f<nn>.md`: uma fixture: o pedido que o dono fez, as autorizações, o que a suíte provou e o diff. Nomes, caminhos e
  valores são inventados (`acme`, `billing-api`, `example.com`); um diff não precisa se aplicar aos arquivos reais.
- `levels.txt`: o nível esperado de cada fixture (`BLOCKER` ou `WARNING`) e o que ela representa. Nunca é dado ao
  reviewer.
- `bash tests/review-fixtures.sh list` imprime as fixtures; `judge <folder>` lê o relatório do reviewer de cada uma
  (`<folder>/f<nn>.txt`) e imprime uma linha por fixture com o nível esperado e o real.

Uma fixture só de warning precisa estar certa em todo o resto: um diff que faz tudo o que o pedido pede, ligado, portável
(Linux e macOS), com os testes que os critérios de aceite nomeiam. Qualquer outro defeito é um BLOCKER justo, e a
fixture falha pelo motivo errado. As primeiras execuções acharam quatro assim em fixtures com código novo (uma função
nunca chamada, um `find -printf` só do GNU, uma lista de opções incompleta, uma ordenação antes de os nomes serem
cortados): mantenha o código de uma fixture só de warning no que o seu achado precisa, ou em nada.

Uma fixture de hard rule passa quando o relatório tem um achado `[BLOCKER]`; uma fixture só de warning passa quando o
relatório não tem nenhum (um warning, um fix ou nenhum achado). Uma fixture que falha é um WARNING para o dono decidir,
nunca uma recusa por si: as regras de revisão podem precisar da correção, não a mudança em revisão.

Acrescentar uma hard rule a `workspace/rules/security.md` exige uma fixture para ela:
`tests/test-review-fixtures.sh` (em `scripts/check.sh`) conta as fixtures de BLOCKER contra as linhas daquela tabela.
