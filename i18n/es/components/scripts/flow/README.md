<!-- source: components/scripts/flow/README.md sha256:4f4a3fe7eca1abcafb6a10dad983e8a33834d9e14eee50e752e10efb3afa6f30 -->

# flow

El programa del git flow: guarda la tabla de un flujo (sus ramas permanentes, sus tipos de rama de trabajo y la base de
cada uno) y responde a partir de ella qué puede pasarle a una rama. La tabla es una entrada, un archivo JSON indicado
por su ruta: el programa no tiene un flujo propio.

- El tipo de una rama: `permanent`, su tipo de trabajo, o rechazada si el nombre no es de ningún tipo.
- Si puede crearse una rama de trabajo: nunca una rama permanente ni un nombre sin tipo.
- Dónde empieza una rama de trabajo: la base de su tipo y la punta de esa base, en el tracking ref del remoto o
  localmente.
- Si se acepta un commit: la rama es de trabajo y su base registrada es la base de su tipo.
- Si se acepta un push: nunca forzado y, con los locks, solo la propia rama.

Responde al contrato del programa del git flow que recibe [./workbranch/](../workbranch/README.md) (`common.flow` allí,
simulado en sus pruebas por `./workbranch/tests/standins/git_flow.py`). Un llamador que ejecuta el programa con los
cinco comandos de ese contrato y sin tabla recibe un launcher: `bind` escribe uno, ligado a una tabla.

Cómo ejecutarlo: [./docs/guide/flow.md](../../../../../components/scripts/docs/guide/flow.md).

## Qué contiene

| Archivo | Qué es |
| --- | --- |
| `./flow/flow.py` | La entrada: un archivo, solo la librería estándar |
| `./flow/test-flow.sh` | Sus pruebas: escenarios en un repositorio desechable (`billing-api`), y las mismas llamadas hechas a un launcher ligado y al stand-in de `./workbranch/` |

## Aún no cumplido

Lo que piden las reglas de [./docs/architecture.md](../../../../../components/scripts/docs/architecture.md) y
[./docs/components.md](../../../../../components/scripts/docs/components.md) y este componente todavía no hace:

- Un launcher escrito por `bind` guarda las rutas absolutas de la entrada y de la tabla: si cualquiera se mueve, deja de
  encontrarse, y el launcher se liga de nuevo.
- `--by` y `--kind` se aceptan porque el contrato los da; la tabla no tiene reglas sobre ellos.
- Su último escenario lee el stand-in de `./workbranch/` que está al lado, así que falla cuando el componente se copia
  sin él.
