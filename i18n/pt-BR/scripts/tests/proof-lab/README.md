<!-- source: scripts/tests/proof-lab/README.md sha256:076e4fcf5c8ed2d7c3867f25c68dad18213611f4a0dbeef830b032d405955795 -->

# Proof lab: defeitos plantados

Um conjunto fixo de defeitos e um runner que diz, para um comando de prova, quais deles a prova pega e quanto tempo
leva. Responde uma pergunta com uma medição: uma disposição de testes mais rápida ainda pega o que a mais lenta pegava?

- Um **defeito** é uma pequena edição determinística de um arquivo real deste repositório, definida em
  `defects/<id>.json`.
- Uma **prova** é qualquer comando de shell que sai com 0 quando não acha nada errado: uma suíte, um gate, um lint, ou
  vários unidos por `&&`.
- Uma **disposição** é uma prova com um nome, para duas poderem ser comparadas.

O lab nunca muda este repositório: cada defeito é feito e commitado numa cópia descartável sob o `tmp/proof-lab/`
ignorado pelo git, só local, nunca enviada, e as cópias são removidas no fim.

## Os defeitos

`python3 -I -B scripts/tests/proof-lab/defects.py list` os imprime, com o que cada um é e qual check se espera que o
pegue. As classes:

| Classe | O que representa |
| --- | --- |
| `syntax` | Um arquivo que já não passa no parse (bash, python) |
| `logic` | Um script que ainda passa no parse e faz a coisa errada; um cenário ou teste unitário dele deve falhar |
| `layer` | Uma camada de manutenção cujo ponteiro `@` nomeia um arquivo de produto que não existe |
| `settings` | Um registro de hook removido de `.claude/settings.json`, com o JSON ainda válido |
| `docs` | Um documento fora do padrão markdown |
| `rule` | Uma frase acrescentada a uma skill que contradiz as outras regras; nenhum check mecânico a lê |

O defeito `rule` é o controle: espera-se que uma prova feita só de scripts o deixe passar. Ele mostra o que só uma
revisão que lê as regras pega, e uma prova que chama um reviewer pode ser medida como qualquer outra.

## Rodando

Da raiz do clone de trabalho (ou do repositório):

```bash
python3 -I -B scripts/tests/proof-lab/defects.py list --check
python3 -I -B scripts/tests/proof-lab/defects.py run --name syntax --proof 'bash -n scripts/caw-work.sh' --jobs 4
python3 -I -B scripts/tests/proof-lab/defects.py run --name gate --jobs 4 \
  --proof 'bash scripts/check.sh --base origin/developer --i18n-pending'
python3 -I -B scripts/tests/proof-lab/defects.py run --name merge --defect-alone --expect-caught --jobs 4 \
  --proof 'bash scripts/check.sh --merge --proofs --base origin/developer --i18n-pending'
python3 -I -B scripts/tests/proof-lab/defects.py compare --baseline gate
```

A disposição `merge` é a prova da área do gate (`scripts/proofs.json`): com `--defect-alone`, o `origin/developer` de
cada cópia é o commit de onde as cópias começam, então a prova do merge julga cada defeito como uma branch cuja única
mudança é o defeito: as validações da diferença mais as provas da área que o defeito muda, que rodam ali porque uma cópia
não tem registro de execução. Com `--expect-caught` a execução é um passa ou falha, não só uma medição: todo defeito que
não é um controle precisa ser pego, e um deixado passar, que estourou o tempo ou não rodou é nomeado numa linha
`NOT CAUGHT, expected caught: <ids>` e faz a execução sair com 1. Um controle (`"control": true` na definição, o
defeito `rule`) nunca é exigido; pego, também não é falha.

`--help` tem todas as opções. O que o `run` faz:

1. Uma cópia do HEAD deste repositório para a árvore limpa e uma por defeito, em
   `tmp/proof-lab/defects-<timestamp>/<id>/<repository folder>` (`git clone --local`). Em cada cópia,
   `origin/developer`, `origin/qa` e `origin/main` são os commits que este repositório tem para eles, então uma prova que
   compara contra uma base (`--base origin/developer`) funciona; o endereço de push de `origin` é retirado.
2. O defeito é feito e commitado na sua cópia. Toda cópia está pronta antes de qualquer prova começar: uma definição que
   não se aplica para a execução ali, com exit 2.
3. A prova roda em cada cópia, `--jobs` por vez, cada uma sob `--timeout` segundos.
4. A tabela é impressa e a execução é registrada em `tmp/proof-lab/results.json` sob o nome da disposição. Os logs ficam
   em `tmp/proof-lab/defects-<timestamp>/<id>.log`.

Vale saber:

- As cópias contêm só o HEAD. `--dirty` também traz o que ainda não foi commitado (arquivos alterados, apagados e novos
  que o git não ignora), que é como se mede uma prova ainda sendo escrita.
- As cópias começam com um check ledger vazio (`.history/`), então o gate roda frio: nenhuma linha `CACHED` encurta uma
  prova.
- Com `--jobs` acima de 1 as provas dividem a máquina e cada uma demora mais. Compare disposições rodadas com o mesmo
  `--jobs`; para o tempo de uma prova sozinha, use `--jobs 1`.
- `--clean-first` roda a prova só na cópia limpa e para quando ela falha: use para uma prova cara que pode não passar
  ainda.
- Uma prova que sobe contêineres roda uma vez por cópia ao mesmo tempo; baixe `--jobs` quando eles competirem.

## Lendo o resultado

```text
ID                 CLASS   FILE                           RESULT  EXIT  SECONDS
clean              -       -                              pass    0     28.6
01-bash-syntax     syntax  scripts/caw-work.sh              missed  0     28.4
04-product-logic   logic   workspace/scripts/attempts.py  caught  1     0.9
```

- `clean` é a prova na árvore sem defeito. Precisa dizer `pass`. `fail` ou `timeout` ali torna a disposição
  **inválida**: a prova falha sozinha, então todo `caught` abaixo não significa nada. Corrija a prova ou a árvore antes.
- `caught`: a prova saiu com um status diferente de 0 na cópia com o defeito. `missed`: saiu com 0. `timeout`: foi
  parada, o que não é nem um nem outro.
- `SECONDS` é o tempo só da prova, não de fazer a cópia. Os segundos de `clean` são o que a disposição custa quando nada
  está errado; um defeito pego costuma ser mais rápido, porque a prova para na primeira falha.
- Um `caught` só diz que a prova falhou. Com `--verbose`, ou no log, confira uma vez que ela falhou por causa do defeito
  e não de outra coisa.

O JSON mantém uma entrada por disposição: `arrangements.<name>` com `proof`, `valid`, `clean` e `defects`, cada defeito
com `id`, `class`, `file`, `result`, `caught` (true, false, ou null num timeout), `exit`, `seconds` e `tail` (as
últimas linhas da saída, com os caminhos da cópia e do repositório trocados por `<copy>` e `<clone>`). Uma execução com
um nome que o arquivo já tem substitui essa entrada.

`compare` imprime uma coluna por disposição e, para cada uma, os defeitos que ela deixa passar e a linha de base pega.
Essa linha é a resposta à pergunta acima: uma disposição mais rápida é aceitável quando não deixa passar nada que a
linha de base pega, e os segundos de `clean` dizem quanto ela economiza.

## Acrescentando um defeito

Um arquivo, `defects/<id>.json`, o id em kebab-case com um número na frente para manter a ordem:

```json
{
  "id": "11-sample",
  "class": "logic",
  "file": "scripts/caw-work.sh",
  "description": "what the defect is, in one line",
  "expect": "the check that should catch it",
  "edits": [
    { "find": "the exact text there today", "replace": "the text with the defect" }
  ]
}
```

- `find` e `replace` são uma string, ou uma lista de linhas unidas por quebras de linha (termine a lista com `""` para
  incluir a última quebra de linha, que é como se remove uma linha inteira). `count` é quantas vezes o texto de find
  precisa estar no arquivo, 1 quando omitido; todos são substituídos.
- Em vez de `edits`, `"patch": "<name>.patch"` nomeia um arquivo de patch de `defects/`, aplicado com `git apply`.
- `"control": true` (opcional, false quando omitido) marca um defeito que nenhum check mecânico se espera pegar, como o
  defeito `rule`: `run --expect-caught` não o exige.
- Escolha uma edição real (um erro que alguém poderia cometer) e estável (um texto de find improvável de mudar), num
  arquivo que um check conhecido julga, e diga esse check em `expect`.
- Uma definição falha alto: quando o texto de find não está no arquivo o número de vezes que ela diz, `list --check` e
  `run` param com exit 2 e nomeiam a definição. O arquivo mudou: atualize o texto de find.
- Só dados inventados, como em todo lugar deste repositório.
- Rode `list --check`, depois o defeito sozinho contra o check que ele espera:
  `run --only <id> --proof '<that check>' --verbose`.
