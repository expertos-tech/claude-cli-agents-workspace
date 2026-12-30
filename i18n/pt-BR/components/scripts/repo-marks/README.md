<!-- source: components/scripts/repo-marks/README.md sha256:05f6345533ee0a8de6afc91bebba42d050444bc26f442f84d2c2bcb6298a36b0 -->

# repo-marks

Pontos de retorno de uma pasta de repositórios git, guardados pelo git. Um teste, um ensaio ou um harness constrói os
seus repositórios uma vez, os marca e, depois de cada caso, os devolve à marca pelo git: nenhum repositório é
construído de novo, nenhuma pasta é copiada.

- Uma **mark** cobre filhos de uma pasta (a raiz): os seus **alvos**, os filhos informados, senão todos. Ela guarda,
  num **store** (um repositório bare fora da raiz, onde nenhum gc roda sozinho), para cada repositório abaixo dos
  alvos: cada ref com o seu sha, os refs simbólicos, cada objeto (alcançável ou não), os arquivos da pasta git (config,
  `HEAD`, hooks, `info/`, reflogs, um merge deixado pela metade), o index; e todo outro caminho abaixo dos alvos:
  arquivos com conteúdo e modo, links simbólicos, pastas com o modo, também as vazias.
- **back** devolve os alvos a uma marca pelo git: os repositórios que a marca não tem (os clones de um caso, um clone
  aninhado, um worktree) são removidos; em cada repositório marcado, os objetos que um caso escreveu são removidos e os
  que ele perdeu (um `gc --prune`) são buscados no store, cada ref volta para o seu sha salvo e cada ref que a marca não
  tem é apagado (as branches e tags do caso, no repositório local e no remoto dele) em transações `update-ref`, um lock
  de ref deixado por um caso é removido antes, os arquivos da pasta git e o index como marcados; um repositório que
  sumiu é refeito a partir do store; depois todo outro caminho é igualado à marca. Termina com o check.
- **check** diz como os alvos diferem de uma marca: refs, refs simbólicos, os arquivos da pasta git, status, index,
  objetos marcados faltando e todo outro caminho (tipo, modo, conteúdo).
- Uma marca da raiz inteira também é dona da raiz: um filho que a marca não tem é removido pelo back e nomeado pelo
  check.
- Toda restauração roda o git sem hook (`core.hooksPath=/dev/null`), sem gc automático e sem configuração global, e
  nomeia cada repositório pela sua pasta git: um quebrado falha, o git nunca sobe até um repositório que o contenha.

Como rodar: [./docs/guide/repo-marks.md](../../../../../components/scripts/docs/guide/repo-marks.md).

## O que contém

| Arquivo | O que é |
| --- | --- |
| `./repo-marks/repo-marks.py` | A entrada: `init`, `mark`, `back`, `check`, `drop`, `list` |
| `./repo-marks/marks.py` | As operações que a entrada roda, e `Pair` / `case()`, o padrão de um teste Python |
| `./repo-marks/marks_git.py` | Como o git roda: um programa, sem hook, sem gc, sem configuração global |
| `./repo-marks/marks_store.py` | O store: init, blobs de entrada e saída, o commit de estado, os refs de uma marca, drop, list, objetos copiados entre dois repositórios |
| `./repo-marks/marks_repo.py` | Um repositório: o que é guardado dele, e como é devolvido pelo git |
| `./repo-marks/marks_files.py` | Os caminhos fora do git: o que uma pasta contém e como é igualada de novo; sem precisar de git |
| `./repo-marks/marks_check.py` | A impressão digital dos alvos e as linhas das diferenças |
| `./repo-marks/pair.sh` | O padrão de um teste bash: `pair_case`, `pair_branch`, `pair_back` |
| `./repo-marks/test-repo-marks.sh` | Os testes: `tests/test_units.py` (sem git) e `tests/test_marks.py`, um par de repositórios por classe de teste |

## O padrão de todo teste novo

Um teste nunca constrói um repositório por caso. Ele constrói o seu mundo uma vez (um repositório local e o seu remoto
bare, ou o que precisar), o marca e roda cada caso nele:

1. **Construído uma vez**: o primeiro caso constrói o mundo e o marca; todo caso posterior o encontra na marca.
2. **Sha salvo, branch nova**: o caso guarda o sha de onde começa e trabalha numa branch nova a partir dele, fazendo
   commit e push no remoto local conforme precisar.
3. **De volta pelo git**: depois do caso, cada ref volta para o seu sha salvo e as branches do caso são apagadas, locais
   e remotas; arquivos, config e hooks como marcados; depois o check. Uma diferença que sobrar faz o caso falhar.
4. **Outra máquina** é um commit escrito no remoto por `commit-tree` e `update-ref`, nunca um segundo clone.
5. Um mundo por classe de teste (Python) ou por suíte (bash), nunca um por teste.

Numa suíte bash, com `./repo-marks/pair.sh` (o store é `<root>.marks.git`, ao lado da raiz):

```bash
. components/scripts/repo-marks/pair.sh
W="$WORK/world" R="$WORK/world/acme" O="$WORK/world/acme.git"   # constants: the builder only builds
build_pair() {
  git init -q --bare -b main "$O" && git init -q -b main "$R" && echo one >"$R/a.txt" &&
    git -C "$R" add a.txt && git -C "$R" commit -qm one &&
    git -C "$R" remote add origin "$O" && git -C "$R" push -q -u origin main
}
pair_case "$W" base build_pair     # built and marked the first time; later, back by git to the mark
pair_branch "$R" "case-$CASE"      # PAIR_SHA: the saved sha; the case's branch, pushed with its upstream
# ... the case
pair_back "$W" base                # every ref to its saved sha, the case's branches gone, checked
```

Num teste Python, com `marks.Pair` e `marks.case()` (esta pasta no `sys.path`):

```python
import marks

class BillingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pair = marks.Pair(os.path.join(cls.base, 'world'), build)  # build(root) makes acme and acme.git

    def test_push(self):
        marks.case(self, self.pair)   # at the mark; brought back when the test ends, passed or failed
        saved = self.pair.branch(os.path.join(self.pair.root, 'acme'), 'case-push')
        ...                           # the case
```

## As bibliotecas, cada uma usável sozinha

Ponha esta pasta no `sys.path` e importe o módulo; cada um recebe os seus lugares e programas como argumentos.

| Módulo | Use sozinho para | Funções |
| --- | --- | --- |
| `marks` | As operações, como a entrada as roda | `init`, `mark`, `back`, `check`, `drop`, `names`; `Pair` (`ready`, `branch`, `back`), `case` |
| `marks_files` | Snapshots de pastas simples, sem git: ler uma pasta em entradas, igualá-la a elas de novo com os blobs guardados em qualquer lugar (um dict serve) | `blob_id`, `scan`, `listing`, `describe`, `apply`, `remove_tree`, `touch` |
| `marks_store` | Um store de blobs e refs num repositório bare; objetos copiados de um repositório para outro | `init_store`, `write_blobs`, `blobs`, `write_state`, `read_state`, `names`, `drop`, `copy_objects`, `lacking` |
| `marks_repo` | Ler um repositório (refs, objetos, os arquivos da pasta git, index, status) e devolver os seus refs numa transação | `find_repos`, `read_refs`, `read_repo`, `observe`, `restore_refs`, `restore`, `remake` |
| `marks_check` | Comparar duas impressões digitais, sem git | `fingerprint`, `differences` |
| `marks_git` | Rodar o git sem hook, sem gc, sem configuração global | `Git` (`run`, `out`, `ok`), `MarkError` |

```python
import marks_files

entries = marks_files.describe(top, marks_files.listing(top))           # a folder read
data = {e[2]: marks_files.content(f'{top}/{r}', e[0]) for r, e in entries.items() if e[2]}
...                                                                      # the folder changed
now = marks_files.describe(top, marks_files.listing(top))
marks_files.apply(top, entries, now, lambda ids: {i: data[i] for i in ids})  # equal again
```

## Ainda não atendido

O que as regras de [./docs/architecture.md](../../../../../components/scripts/docs/architecture.md) e
[./docs/components.md](../../../../../components/scripts/docs/components.md) pedem e este componente ainda não faz, e os
seus limites:

- As bibliotecas foram feitas para ser importadas sozinhas, como acima;
  [./docs/components.md](../../../../../components/scripts/docs/components.md) diz que a biblioteca de um componente
  nunca é importada de fora dele.
- Uma pasta com um arquivo `.git` (um worktree ligado, o work tree de um submodule) não é um repositório para uma
  marca: os arquivos dela, o `.git` entre eles, são guardados como arquivos comuns.
- Um ref simbólico cujo alvo não existe não é visto (`for-each-ref` o omite). Repositórios no formato reftable não são
  suportados; um mundo sha256 precisa de um store sha256.
- Os arquivos de objeto de um repositório não são guardados exatamente: o back remove os que a marca não tem e traz os
  objetos marcados que faltam ao repositório num pack novo, então depois de um `gc` os arquivos diferem enquanto cada
  objeto marcado está lá.
- Um caminho que contém uma quebra de linha não pode ser marcado.
