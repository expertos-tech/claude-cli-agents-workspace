<!-- source: components/scripts/repo-marks/README.md sha256:05f6345533ee0a8de6afc91bebba42d050444bc26f442f84d2c2bcb6298a36b0 -->

# repo-marks

Puntos de retorno de una carpeta de repositorios git, guardados por git. Una prueba, un ensayo o un harness construye
sus repositorios una vez, los marca y, después de cada caso, los devuelve a la marca por git: no se vuelve a construir
ningún repositorio ni se copia ninguna carpeta.

- Una **mark** cubre hijos de una carpeta (la raíz): sus **objetivos**, los hijos indicados, si no todos. Guarda, en un
  **store** (un repositorio bare fuera de la raíz, donde ningún gc se ejecuta solo), para cada repositorio bajo los
  objetivos: cada ref con su sha, los refs simbólicos, cada objeto (alcanzable o no), los archivos de su carpeta git
  (config, `HEAD`, hooks, `info/`, reflogs, un merge dejado a medias), su index; y toda otra ruta bajo los objetivos:
  archivos con su contenido y modo, enlaces simbólicos, carpetas con su modo, también las vacías.
- **back** devuelve los objetivos a una marca por git: los repositorios que la marca no tiene (los clones de un caso,
  un clon anidado, un worktree) se eliminan; en cada repositorio marcado, los objetos que un caso escribió se eliminan y
  los que perdió (un `gc --prune`) se traen del store, cada ref vuelve a su sha guardado y cada ref que la marca no tiene
  se borra (las ramas y tags del caso, en el repositorio local y en su remoto) en transacciones `update-ref`, un lock de
  ref que dejó un caso se elimina antes, los archivos de la carpeta git y el index como estaban marcados; un
  repositorio desaparecido se rehace desde el store; luego toda otra ruta se iguala a la marca. Termina con el check.
- **check** dice en qué difieren los objetivos de una marca: refs, refs simbólicos, los archivos de la carpeta git,
  status, index, objetos marcados que faltan y toda otra ruta (tipo, modo, contenido).
- Una marca de toda la raíz también posee la raíz: un hijo que la marca no tiene lo elimina back y lo nombra check.
- Toda restauración ejecuta git sin hook (`core.hooksPath=/dev/null`), sin gc automático y sin configuración global, y
  nombra cada repositorio por su carpeta git: uno roto falla, git nunca sube a un repositorio que lo contenga.

Cómo ejecutarlo: [./docs/guide/repo-marks.md](../../../../../components/scripts/docs/guide/repo-marks.md).

## Qué contiene

| Archivo | Qué es |
| --- | --- |
| `./repo-marks/repo-marks.py` | La entrada: `init`, `mark`, `back`, `check`, `drop`, `list` |
| `./repo-marks/marks.py` | Las operaciones que ejecuta la entrada, y `Pair` / `case()`, el patrón de una prueba de Python |
| `./repo-marks/marks_git.py` | Cómo se ejecuta git: un programa, sin hook, sin gc, sin configuración global |
| `./repo-marks/marks_store.py` | El store: init, blobs de entrada y salida, el commit de estado, los refs de una marca, drop, list, objetos copiados entre dos repositorios |
| `./repo-marks/marks_repo.py` | Un repositorio: qué se guarda de él y cómo se devuelve por git |
| `./repo-marks/marks_files.py` | Las rutas fuera de git: qué contiene una carpeta y cómo se iguala de nuevo; no necesita git |
| `./repo-marks/marks_check.py` | La huella de los objetivos y las líneas de sus diferencias |
| `./repo-marks/pair.sh` | El patrón de una prueba bash: `pair_case`, `pair_branch`, `pair_back` |
| `./repo-marks/test-repo-marks.sh` | Sus pruebas: `tests/test_units.py` (sin git) y `tests/test_marks.py`, un par de repositorios por clase de prueba |

## El patrón de toda prueba nueva

Una prueba nunca construye un repositorio por caso. Construye su mundo una vez (un repositorio local y su remoto bare,
o lo que necesite), lo marca y ejecuta cada caso sobre él:

1. **Construido una vez**: el primer caso construye el mundo y lo marca; cada caso posterior lo encuentra en la marca.
2. **Sha guardado, rama nueva**: el caso conserva el sha del que parte y trabaja en una rama nueva desde él, haciendo
   commit y push al remoto local según necesite.
3. **De vuelta por git**: después del caso, cada ref vuelve a su sha guardado y las ramas del caso se borran, locales y
   remotas; archivos, config y hooks como estaban marcados; luego el check. Una diferencia que quede hace fallar el
   caso.
4. **Otra máquina** es un commit escrito en el remoto con `commit-tree` y `update-ref`, nunca un segundo clon.
5. Un mundo por clase de prueba (Python) o por suite (bash), nunca uno por prueba.

En una suite bash, con `./repo-marks/pair.sh` (el store es `<root>.marks.git`, junto a la raíz):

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

En una prueba de Python, con `marks.Pair` y `marks.case()` (esta carpeta en `sys.path`):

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

## Las librerías, cada una usable sola

Pon esta carpeta en `sys.path` e importa el módulo; cada uno recibe sus lugares y programas como argumentos.

| Módulo | Úsalo solo para | Funciones |
| --- | --- | --- |
| `marks` | Las operaciones, como las ejecuta la entrada | `init`, `mark`, `back`, `check`, `drop`, `names`; `Pair` (`ready`, `branch`, `back`), `case` |
| `marks_files` | Snapshots de carpetas simples, sin git: leer una carpeta en entradas, igualarla a ellas de nuevo con los blobs guardados en cualquier sitio (un dict sirve) | `blob_id`, `scan`, `listing`, `describe`, `apply`, `remove_tree`, `touch` |
| `marks_store` | Un store de blobs y refs en un repositorio bare; objetos copiados de un repositorio a otro | `init_store`, `write_blobs`, `blobs`, `write_state`, `read_state`, `names`, `drop`, `copy_objects`, `lacking` |
| `marks_repo` | Leer un repositorio (refs, objetos, los archivos de la carpeta git, index, status) y devolver sus refs en una transacción | `find_repos`, `read_refs`, `read_repo`, `observe`, `restore_refs`, `restore`, `remake` |
| `marks_check` | Comparar dos huellas, sin git | `fingerprint`, `differences` |
| `marks_git` | Ejecutar git sin hook, sin gc, sin configuración global | `Git` (`run`, `out`, `ok`), `MarkError` |

```python
import marks_files

entries = marks_files.describe(top, marks_files.listing(top))           # a folder read
data = {e[2]: marks_files.content(f'{top}/{r}', e[0]) for r, e in entries.items() if e[2]}
...                                                                      # the folder changed
now = marks_files.describe(top, marks_files.listing(top))
marks_files.apply(top, entries, now, lambda ids: {i: data[i] for i in ids})  # equal again
```

## Aún no cumplido

Lo que piden las reglas de [./docs/architecture.md](../../../../../components/scripts/docs/architecture.md) y
[./docs/components.md](../../../../../components/scripts/docs/components.md) y este componente todavía no hace, y sus
límites:

- Sus librerías están pensadas para importarse solas, como arriba;
  [./docs/components.md](../../../../../components/scripts/docs/components.md) dice que la librería de un componente
  nunca se importa desde fuera de él.
- Una carpeta que contiene un archivo `.git` (un worktree enlazado, el work tree de un submodule) no es un repositorio
  para una marca: sus archivos, el `.git` entre ellos, se guardan como archivos simples.
- No se ve un ref simbólico cuyo objetivo no existe (`for-each-ref` lo omite). No se admiten repositorios en formato
  reftable; un mundo sha256 necesita un store sha256.
- Los archivos de objetos de un repositorio no se conservan exactamente: back elimina los que la marca no tiene y trae
  los objetos marcados que le faltan al repositorio en un pack nuevo, así que después de un `gc` los archivos difieren
  mientras cada objeto marcado está ahí.
- No puede marcarse una ruta que contenga un salto de línea.
