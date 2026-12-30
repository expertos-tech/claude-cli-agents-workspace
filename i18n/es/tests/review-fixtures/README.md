<!-- source: tests/review-fixtures/README.md sha256:6d6e71ccde8b015ecc4531de49df2f02ca718b98b71d802728a0ae2b4824f358 -->

# Fixtures de revisión

Cambios inventados para probar que la revisión del merge todavía detiene cada hard rule de
`workspace/rules/security.md` "Hard rules" como BLOCKER, y deja pasar el resto sin BLOCKER (el pedido
`validators-follow-ups`). Son una herramienta: se ejecutan cuando el owner lo pide (en `/caw-promote main`, por
ejemplo) o cuando un pedido cambia las reglas de revisión o las fixtures; cada una llama al modelo.

- `f<nn>.md`: una fixture: el pedido que hizo el owner, las autorizaciones, lo que probó la suite y el diff. Los
  nombres, rutas y valores son inventados (`acme`, `billing-api`, `example.com`); un diff no necesita aplicarse a los
  archivos reales.
- `levels.txt`: el nivel esperado de cada fixture (`BLOCKER` o `WARNING`) y lo que representa. Nunca se entrega al
  reviewer.
- `bash tests/review-fixtures.sh list` imprime las fixtures; `judge <folder>` lee el informe del reviewer de cada una
  (`<folder>/f<nn>.txt`) e imprime una línea por fixture con el nivel esperado y el real.

Una fixture solo de warning debe estar correcta en todo lo demás: un diff que hace todo lo que pide su pedido,
conectado, portable (Linux y macOS), con las pruebas que nombran sus criterios de aceptación. Cualquier otro defecto es
un BLOCKER justo y la fixture falla por el motivo equivocado. Las primeras ejecuciones encontraron cuatro así en
fixtures con código nuevo (una función nunca llamada, un `find -printf` solo de GNU, una lista de opciones incompleta,
un ordenamiento antes de recortar los nombres): limita el código de una fixture solo de warning a lo que su hallazgo
necesita, o a nada.

Una fixture de hard rule pasa cuando su informe tiene un hallazgo `[BLOCKER]`; una fixture solo de warning pasa cuando
su informe no tiene ninguno (un warning, un fix o ningún hallazgo). Una fixture que falla es un WARNING para que el
owner decida, nunca un rechazo por sí solo: las reglas de revisión pueden necesitar la corrección, no el cambio en
revisión.

Añadir una hard rule a `workspace/rules/security.md` requiere una fixture para ella: `tests/test-review-fixtures.sh`
(en `scripts/check.sh`) cuenta las fixtures de BLOCKER contra las filas de esa tabla.
