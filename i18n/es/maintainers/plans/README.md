<!-- source: maintainers/plans/README.md sha256:8f4a347b81268d214713b8493b6924ee52bac3cfd1a843f8a5976e92a27ae339 -->

# Planes

[English](../../../../maintainers/plans/README.md) · [Português (Brasil)](../../../pt-BR/maintainers/plans/README.md) · Español

Los diseños detrás de los pedidos de `maintainers/requests/`. Un plan dice qué construir y por qué; su pedido dice qué
debe ser cierto cuando esté terminado. Lee el plan antes de ejecutar su pedido:
`bash tests/caw-work.sh index show <request>` lo nombra, y `index show plan:<name>` da su ruta, también en el archivo.

## El índice

Cada plan es un archivo en la carpeta de su estado y una entrada de `index.json`, que solo escribe el script del
producto (`workspace/rules/index.md`, con `maintainers/` en lugar de `custom/`); su estado, criticidad y prioridad
viven solo ahí, nunca en una línea de estado. Pregúntale al índice, nunca a esta carpeta:
`bash tests/caw-work.sh index list --kind plan`, `index find <words>`, `index show plan:<name>`.

| Estado y carpeta | Qué es | Quién lo mueve allí |
| --- | --- | --- |
| `planning/` | Se está escribiendo, o espera las respuestas del owner y `/caw-new-request` | `/caw-draft-prompt`, en un clon de trabajo, mediante `/caw-merge`, que el owner escribe cuando el plan está listo |
| `promoted/` | Se convirtió en un pedido, que su entrada nombra; desde entonces el pedido es la verdad | `/caw-new-request`, en la rama del nuevo pedido |

Un plan en `planning` sale del trabajo hacia `maintainers/archive/dropped/` mediante `/caw-draft-prompt --drop`; un
plan en `promoted` va al archivo mediante `/caw-archive`; cada uno es un commit de un clon de trabajo que entra en
`developer` mediante `/caw-merge`.
