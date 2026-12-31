<!-- source: docs/releases.md sha256:1c6425ea20037801d055584422590cd84e39358202a38e8b76af4c617b7087f5 -->

# Releases

[English](../../../docs/releases.md) · [Português (Brasil)](../../pt-BR/docs/releases.md) · Español

- [Versiones](#versiones)
- [Ramas](#ramas)
- [Los dos changelogs](#los-dos-changelogs)
- [/caw-promote qa](#caw-promote-qa)
- [/caw-promote main](#caw-promote-main)
- [/caw-bugfix](#caw-bugfix)
- [Adopción](#adopción)
- [Instaladores y etiquetas](#instaladores-y-etiquetas)

## Versiones

El producto y el mantenimiento de este repositorio se versionan por separado, cada uno con sus propias etiquetas:

| Serie | Final | Candidata | Qué versiona |
| --- | --- | --- | --- |
| El producto | `vX.Y.Z` | `vX.Y.Z-rc.N` | `workspace/`, `install.sh` y `components/`, `workspace/CHANGELOG.md` |
| El mantenimiento | `vmX.Y.Z` | `vmX.Y.Z-rc.N` | el resto del repositorio, el `CHANGELOG.md` de la raíz |

Un cambio del producto es un cambio en una de las rutas del producto de esta tabla. `components/` es una de ellas: sus
scripts llegan a cada instalación como `scripts/components/`.

Cada serie tiene su propio contador de rc. Cada publicación crea la etiqueta del mantenimiento, ya que el
`CHANGELOG.md` de la raíz la registra; la que cambia el producto crea además la del producto, y el `CHANGELOG.md` de la
raíz registra esa publicación bajo `### Product` de su sección más reciente. Una etiqueta por serie por publicación, en
su versión más reciente ([Los dos changelogs](#los-dos-changelogs)). Ambas etiquetas van en el único push atómico de la
publicación. El instalador lee solo `vX.Y.Z` ([Instaladores y etiquetas](#instaladores-y-etiquetas)).

## Ramas

Este repositorio sigue el git flow del producto, `developer` → `qa` → `main`
(`python3 -I workspace/scripts/git-flow.py table`):

- `developer` es la rama por defecto: todo cambio entra en ella, mediante `/caw-merge`.
- `qa` contiene la candidata en homologación, `vX.Y.Z-rc.N`: solo se mueve con `/caw-promote qa` y `/caw-bugfix qa` (y
  la bajada de un fix de `main`).
- `main` contiene la versión en producción, `vX.Y.Z`: solo se mueve con `/caw-promote main` y `/caw-bugfix main`.

Cada uno es la orden del owner, escrita por el owner; bajo ella, el commit de versión, los pushes y la etiqueta anotada
ocurren sin preguntas en medio, hechos por `bash scripts/caw-work.sh promote` y `bugfix` desde la raíz, después de las
comprobaciones de lo que no puede salir (archivos env locales y el escaneo de secretos, que necesita Docker). La prueba
de cada publicación es `bash scripts/caw-work.sh prove <work> <sha>`, que ejecuta el plan del paso de promoción, fix o
bajada sobre ese commit y registra que pasó. El comando necesita `AIWP_COMPONENTS`
([mantenimiento](maintenance.md#dónde-ocurre-el-trabajo)). En una sesión de Claude Code, el guard de la raíz
(`scripts/caw-guard.sh`), la facade de git (`scripts/facade/git`) y los hooks de los clones de trabajo rechazan
cualquier otro movimiento de `qa`, `main` o de una etiqueta.

## Los dos changelogs

| Archivo | Qué registra |
| --- | --- |
| `CHANGELOG.md` (raíz) | El repositorio: cada cambio. Un cambio de mantenimiento (`CLAUDE.md`, `.claude/`, `scripts/`, `tests/`, `docs/`, `i18n/`, el `README.md` de la raíz) como sus propias entradas; un cambio del producto como una línea `- Product: ...` por cosa que hizo el producto, con un enlace al changelog del producto |
| `workspace/CHANGELOG.md` | El producto: solo un cambio del producto ([Versiones](#versiones)), para quien usa el workspace |

Cada entrada de ambos es un resumen funcional: qué cambió para su lector, en una frase corta, nunca una lista de
archivos ni reglas de negocio en detalle.

Ambos siguen [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) y
[Semantic Versioning](https://semver.org/spec/v2.0.0.html), con `Unreleased` en grupos.

- `/caw-merge` escribe cada cambio en un grupo de `## [Unreleased]`, sin número de versión: `### <título> (minor)` o
  `### <título> (patch)`, un tema cada uno (una capacidad, un flujo, una familia de comandos, una herramienta), con las
  categorías como `####` dentro. Un grupo que añade, cambia cómo alguien usa o elimina una capacidad es un minor;
  fixes, endurecimiento, redacción, docs y pruebas son un patch. Los planes y pedidos no escriben ninguna entrada: el
  índice de `maintainers/` los registra.
- Los dos convergen: un cambio del producto es un grupo con el mismo título, tamaño y orden en ambos; el del producto
  contiene el detalle, el de la raíz lista lo que hizo el producto (`- Product: ...`) y, cuando participó el
  mantenimiento, sus referencias `caw-` (`- Maintenance: ...`). Un cambio solo de mantenimiento es un grupo solo de la
  raíz.
- `/caw-promote qa` convierte cada grupo en una versión propia, numerada por el motor del producto desde el grupo más
  antiguo hacia arriba, cada una incrementada según su tamaño a partir de la versión inferior, empezando por la última
  versión de su serie (`python3 -I workspace/scripts/flow-version.py next --prefix v`, `--prefix vm` para el
  `CHANGELOG.md` de la raíz, lista la versión que tendría cada grupo): desde `0.1.0`, un minor, un patch y un minor
  pasan a ser `0.2.0`, `0.2.1` y `0.3.0`. Un major solo a petición explícita del owner. La primera versión del
  mantenimiento continúa la numeración que el `CHANGELOG.md` de la raíz ya tiene.
- Cada grupo se convierte en una sección `[X.Y.Z-rc.N] - <date>` con su título en negrita; solo la más reciente se
  etiqueta, y las inferiores dicen `Published within <tag>.`. Una nueva candidata del mismo ciclo numera sus grupos
  nuevos por encima de los que ya están en `qa`. El `CHANGELOG.md` de la raíz registra la candidata del producto en su
  sección más reciente.
- `/caw-promote main` hace final cada sección candidata del ciclo, `[X.Y.Z] - <date>`, etiqueta la más reciente (las
  de abajo, y las secciones que `/caw-changelog-update` numeró desde la versión final anterior, dicen
  `Published within <tag>.`), escribe `workspace/VERSION` con la versión más reciente del producto y registra la
  release del producto. `aiwp update` muestra cada sección entre la versión instalada y la nueva.
- Un fix de `qa` o `main` escribe sus entradas `### Fixed` en la forma por categoría, nunca un grupo: el `Unreleased`
  del fix se convierte en una sección propia, el siguiente patch de la versión publicada en su rama (`qa` v1.4.2-rc.4:
  `v1.4.3-rc.1`; `main` v1.4.6: `v1.4.7`), y en la bajada su texto entra en `Fixed` de la versión superior de cada rama
  inferior, con su sección publicada en su sitio.
- Un fix de algo que entró en la misma versión aún no en producción no es un fix: no añade ninguna entrada `### Fixed`.
- La promoción sigue la orden del owner: sin ningún commit fuera del remoto y sin nada pendiente en la raíz, promueve,
  también solo el mantenimiento.

## /caw-promote qa

La última versión de `developer` a `qa`, como la candidata `vmX.Y.Z-rc.N` y, cuando una ruta del producto
([Versiones](#versiones)) cambió desde `qa`, la del producto `vX.Y.Z-rc.N`.

1. `bash scripts/caw-work.sh promote qa --open`: un clon de promoción en `origin/developer`, los changelogs publicados
   como las candidatas, y el plan de la prueba: las validaciones de lo que promueve
   (`scripts/check.sh --validations --base origin/qa --i18n-pending`), nunca una suite ni una instalación de prueba, ya
   que cada área fue probada por el pedido que la cambió. Rechazado, sin nada cambiado: algo pendiente en la raíz,
   todavía no hay `qa` en el remoto ([Adopción](#adopción)), un fix de `qa` sin bajar, nada que promover.
2. Las traducciones: un agente pone al día todas las pendientes.
3. Los pedidos: `--open` ya movió a `qa`, mediante `workspace/scripts/index.py`, cada pedido de `dev` cuyo sha
   registrado está en el commit promovido, preparado para el commit de versión; un commit `chore(release): <tags>`. En
   `maintainers/`, la publicación solo acepta esos movimientos (el índice y renombrados puros de sus archivos).
4. `bash scripts/caw-work.sh prove <work> <sha>`, `<sha>` el commit de versión: ejecuta el plan y registra que ese
   commit lo pasó. Un defecto que encuentre: [un fix en la promoción](#un-fix-en-la-promoción).
5. `bash scripts/caw-work.sh promote qa <work> <sha>`, `<sha>` obligatorio: rechazado, sin mover nada, sin una prueba
   registrada de `<sha>`; luego `developer` y `qa` a `<sha>` y sus etiquetas, en un push atómico; después la
   comprobación de cierre.
6. La revisión de la integración, sobre la candidata publicada: un `reviewer` (effort `medium`) sobre el rango desde la
   `qa` anterior hasta la candidata, ya que cada merge revisó solo su propio trabajo. Un defecto se corrige con
   `/caw-bugfix qa` desde esa candidata: la candidata del siguiente patch, y luego su bajada hasta `developer`.

## /caw-promote main

La candidata homologada de `qa` a producción, como `vmX.Y.Z` y, cuando `qa` contiene una candidata del producto que aún
no está en producción, `vX.Y.Z`.

1. `bash scripts/caw-work.sh promote main --open`: un clon en la candidata más reciente `vmX.Y.Z-rc.N` de `qa` (lo que
   entró en `qa` después queda fuera), los changelogs hechos finales, `workspace/VERSION` escrito con una versión del
   producto, y el plan de la prueba: las validaciones estrictas de lo que recibe `main`, con las traducciones al día
   (`scripts/check.sh --validations --base <newest final tag main holds>`), nunca una suite ni una instalación de
   prueba. El owner confirma la candidata. Un ciclo cuyas versiones tomó un fix se publica en su versión más alta, con
   la sección nombrando las candidatas que reemplaza
   (`Released as v1.4.8: the candidates 1.4.7-rc.1 to 1.4.7-rc.3.`).
2. Los pedidos que cubre la candidata, los que `--open` movió de `qa` a `main` en el clon (su sha registrado está en la
   candidata): cada criterio de aceptación informado como probado, pendiente o fallido en el resumen; un criterio
   fallido detiene la producción, y se quedan en `qa`.
3. Un commit `chore(release): <tags>`, el único commit sobre la candidata, salvo los fixes hechos en la promoción.
4. `bash scripts/caw-work.sh prove <work> <sha>`, `<sha>` el commit de versión: las validaciones del plan, con su
   resultado registrado. Los documentos los juzga la prueba de documentos (paso 6). La ejecución completa
   (`scripts/check.sh --all`), la instalación de prueba y las fixtures de revisión (`tests/review-fixtures/`: cambios
   inventados, uno por regla innegociable, cada uno revisado por un `reviewer`) son herramientas, que se ejecutan
   cuando el owner lo pide.
5. La revisión final de todo desde la última etiqueta final, contra los pedidos del paso 2, effort `high` (las preguntas
   de `.claude/rules/review.md`, con la cuarta sobre los documentos promovidos). Un BLOCKER la retiene: [un fix en la
   promoción](#un-fix-en-la-promoción). Los avisos van al panel numerado de avisos, cada uno respondido con `fix`,
   `request` o `accept`.
6. `bash scripts/caw-work.sh promote main <work> <sha>`, `<sha>` obligatorio: rechazado, sin mover nada, sin una prueba
   registrada de `<sha>` (paso 4); luego la prueba de documentos, los documentos que recibe `main`, del producto y de la
   raíz por igual (cada uno en su sitio, ninguna referencia desde él o hacia él rota:
   `workspace/scripts/flow-docs.py check`; cada uno según su estándar: `workspace/scripts/validate.sh --only markdown`;
   un documento que `main` ya contiene no se juzga de nuevo), un hallazgo la detiene sin mover nada; luego `main`, `qa`
   y `developer` en un push atómico, con las etiquetas, solo sobre el commit que las comprobaciones juzgaron.
7. El cierre del ciclo va en ese mismo push: `qa` y `developer` toman la nueva punta de la rama superior. Un cierre con
   conflicto abre su clon `<work>-to-<lower>`, con el merge iniciado allí: resuélvelo, haz commit,
   `bash scripts/caw-work.sh prove <work>-to-<lower> <sha>`, y de nuevo la publicación del paso 6.
8. La release de GitHub de la versión del producto, hecha por el comando del paso 6 justo después de la publicación (el
   `vmX.Y.Z` del mantenimiento no recibe ninguna), con cada sección del changelog del producto que publicó esta
   publicación (la etiquetada y cada una más antigua hasta la versión final anterior, incluidas las numeradas por
   `/caw-changelog-update`) como notas; una comprobación de que una instalación nueva toma la etiqueta nueva.

## Un fix en la promoción

Un defecto hallado antes de que se publique nada (las validaciones, la prueba de documentos, un BLOCKER de la revisión
final) es una pregunta al owner, con cada hallazgo nombrado:

- **Corregir en la promoción**, la respuesta recomendada. El fix se commitea en el clon de promoción, después del commit
  de versión (nunca un amend, nunca un cambio de `maintainers/`), cada uno con su entrada en la sección que se está
  publicando: de `workspace/CHANGELOG.md` para una ruta del producto, del `CHANGELOG.md` de la raíz para todo lo demás.
  `prove <work> <last commit>` ejecuta el plan de nuevo y rechaza un fix sin entrada; en producción, una revisión de
  retorno (effort `high`) lee esos commits. La publicación toma entonces `<last commit>`: el commit de versión y sus
  fixes van juntos, con las etiquetas en el último. Un fix que cambia el producto en una promoción sin versión del
  producto se rechaza.
- **Cancelar la promoción**. `close <work> --discard`; no se movió nada, y el fix entra en `developer` por una rama de
  trabajo y `/caw-merge` (o, para una candidata, por `/caw-bugfix qa`) antes de la siguiente promoción.

Un defecto hallado después de la publicación, por la revisión de la integración, es un `/caw-bugfix qa`.

## /caw-bugfix

`/caw-bugfix qa` corrige la candidata en homologación (el `rc.1` del siguiente patch, de `v1.4.2-rc.4` a
`v1.4.3-rc.1`); `/caw-bugfix main` corrige producción (el siguiente patch, de `v1.4.6` a `v1.4.7`; una versión que ya
usó una etiqueta final pasa a la siguiente, una candidata de `qa` nunca la bloquea). Cada publicación es una versión, y
el mensaje de su etiqueta final dice qué versión parchea. Sus etiquetas siguen las dos series: la del mantenimiento
siempre, ya que el `CHANGELOG.md` de la raíz registra el fix; la del producto solo cuando el fix cambia `workspace/` o
`install.sh`.

El owner da dos órdenes. `/caw-bugfix qa|main` solo abre y trabaja el fix: entonces no se versiona, etiqueta ni avisa
nada. `/caw-bugfix --merge [<work>]` ejecuta el resto hasta el final sin preguntas en medio (pasos 3 a 7); uno que
nombra un trabajo ordena solo ese trabajo. `bash scripts/caw-work.sh bugfix plan`, `publish` y `down` rechazan en una
sesión sin ella.

1. `bash scripts/caw-work.sh open fix-qa/<slug>` (o `fix-main/<slug>`): un clon desde la última etiqueta de versión de
   `qa` o `main`, nunca desde `developer`.
2. El fix con su prueba y sus entradas `### Fixed`; las pruebas que `workspace/scripts/execute-before-commit.sh` nombra
   durante el trabajo. El fix está listo: el owner escribe `/caw-bugfix --merge <work>`.
3. Bajo `--merge`: las pruebas que `execute-before-commit.sh` nombra con la base `origin/qa` u `origin/main`,
   registradas en su clon; una revisión del fix (effort `high`) antes de cualquier push de `qa` o `main`: un BLOCKER lo
   detiene sin nada publicado; luego el panel de avisos.
4. `bash scripts/caw-work.sh bugfix plan <work>` publica los changelogs del clon del fix como las versiones nuevas y
   registra sus etiquetas; luego el commit `chore(release): <tags>` y `bash scripts/caw-work.sh prove <work> <sha>`, que
   ejecuta la comprobación de un merge contra la punta de `qa` o `main` (`scripts/check.sh --merge --base <tip>`, más
   `--i18n-pending` para `qa`) y registra que pasó.
5. `bash scripts/caw-work.sh bugfix publish <work>`: rechazado sin esa prueba registrada; solo los commits propios del
   fix, luego `qa` o `main`, las etiquetas y la bajada en un push atómico.
6. La bajada, `main` → `qa` → `developer`, sin revisión, aun con un conflicto adaptado. Una rama inferior cambia de
   número solo cuando contiene la versión que tomó el fix (`qa` en `vm1.4.7-rc.3` con el fix `vm1.4.7`: una candidata
   `vm1.4.8-rc.1`, con el mensaje `includes the fix vm1.4.7`, y la homologación se reinicia sobre ella; un ciclo
   cerrado: un fast-forward, sin etiqueta nueva), `developer` nunca recibe una etiqueta de versión, sino una etiqueta
   de bajada anotada por fix, `down/vm1.4.8-rc.1`, en el mismo push que el merge, y cada `CHANGELOG.md` inferior lo
   escribe el flow (el texto del fix en `Fixed` de la versión superior, con su sección publicada sin cambios). Ahí no se
   ejecuta ninguna suite. Un paso con conflicto, o que el registro de migración del fix manda a un clon, queda
   pendiente: `bash scripts/caw-work.sh bugfix down <work>` abre `<work>-to-<lower>` con el merge iniciado allí y
   escribe el paquete de análisis del conflicto (los árboles, `fix.diff`, `lower.diff`, `conflicts.txt`) en
   `.work/way-down/<work>/<lower>/`. Adáptalo conservando el trabajo más nuevo de abajo (la versión de desarrollo nunca
   retrocede), haz commit, ejecuta las pruebas que `execute-before-commit.sh` nombra con la base de la rama inferior, y
   luego `bash scripts/caw-work.sh prove <work>-to-<lower> <sha>` y `bugfix down` de nuevo.
7. El cierre: sin nada pendiente de la bajada, el comando cierra todos los trabajos del fix (el del fix y cada
   `<work>-to-<lower>`), todos o ninguno, tras la comprobación de `bash scripts/caw-work.sh close`: los clones y las
   ramas de trabajo se van, las etiquetas y las ramas permanentes se quedan. Un trabajo que perdería algo (un cambio
   sin commit, un commit fuera del remoto) los conserva todos: el comando nombra qué y dónde, y `bugfix down <work>` se
   ejecuta de nuevo cuando quede resuelto.
8. Una bajada está hecha cuando la rama superior es ancestro de la inferior o existe la etiqueta de bajada de su última
   versión, nunca por contenido. La etiqueta se crea en la rama inferior del par que cierra: en `developer` una vez por
   fix; en una `qa` protegida cuyo pull request del paso se fusionó con squash, por el flow sobre el commit que recibió
   `qa`; y para una bajada hecha fuera del flow (un squash), por orden del owner, con
   `bash scripts/caw-work.sh bugfix regularize <upper> <lower>` (comprueba que fusionar la superior en la inferior no
   cambia nada, y luego hace push solo de la etiqueta).

Un paso rechazado o fallido se detiene ahí y dice qué resolver; el mismo comando continúa desde donde paró. Nada se
fuerza, y una etiqueta nunca se mueve, borra ni reutiliza.

## Adopción

Una sola vez, justo después del merge que lleva el git flow a `developer`: `qa` se crea en el remoto en la punta de
`main` (este repositorio no tiene código publicado en QA, así que `qa` empieza donde está producción). El owner lo
ejecuta en una terminal fuera de Claude Code, en la raíz de este repositorio (en una sesión, el guard de la raíz
rechaza un push de `qa`):

```bash
git fetch -q origin
git ls-remote --exit-code --heads origin qa >/dev/null; rc=$?
case "$rc" in
  0) echo "qa is already on origin: left as it is" ;;
  2) git push origin refs/remotes/origin/main:refs/heads/qa ;;
  *) echo "origin could not be read: nothing pushed" ;;
esac
```

Primero lee el remoto: una `qa` que ya está allí nunca se mueve, y un remoto que no puede leer no recibe ningún push.
`main` no se mueve. A partir de entonces vale el flujo entero: `/caw-promote qa` toma la primera candidata de
`developer`.

## Instaladores y etiquetas

El instalador y `aiwp` solo toman etiquetas finales `vX.Y.Z`, nunca una candidata `vX.Y.Z-rc.N`, una etiqueta de
mantenimiento `vmX.Y.Z` ni una rama: un workspace ejecuta una versión del producto en producción
([cómo funcionan las actualizaciones](commands-and-updates.md)).
