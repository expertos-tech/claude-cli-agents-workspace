<!-- source: docs/contributing.md sha256:694659c2a3a928e220aace6f7178fa4b5b5b6bb9afd5b9faa913958c3d8477d8 -->

# Contribuir

[English](../../../docs/contributing.md) · [Português (Brasil)](../../pt-BR/docs/contributing.md) · Español

Este workspace nació del uso diario: de equivocarse, medir y simplificar. Mejora con cada persona que lo usa en un
proyecto real.

¿Encontraste una forma mejor de hacer algo? ¿Corregiste un defecto? ¿Escribiste un hook que ahorra preguntas, una regla
más clara, una herramienta útil? **Compártelo.** Haz un fork del repositorio, haz tu cambio y envía un pull request.

## Cómo enviar un cambio

1. **Bug o idea:** abre un issue con lo que pasó, lo que esperabas y cómo reproducirlo.
2. **Fork** del repositorio y crea una rama desde `developer`, la rama predeterminada, con el nombre
   `<type>/<kebab-description>` (por ejemplo `fix/session-title-prefix`).
3. **Cambio:** pequeño y enfocado, con un commit por cambio lógico en Conventional Commits
   (`type(scope): subject`, en inglés).
4. **Antes de enviar:** las pruebas que indica
   `bash workspace/scripts/execute-before-commit.sh <your clone> <your branch> origin/developer` pasan, y
   `bash scripts/check.sh --merge --base origin/developer --i18n-pending` pasa: el lint, el escaneo de secretos y la
   comprobación que mantiene los datos de empresa fuera del repositorio.
5. **Pull request** a `developer`, que diga el porqué y no solo el qué.

## Qué tener en cuenta

- **Traducciones:** escribe en inglés; las traducciones en `i18n/pt-BR/` y `i18n/es/` se actualizan en el release
  ([traducciones](translations.md)). Enviarlas con tu cambio es bienvenido, no obligatorio.
- **Lo tuyo se queda contigo:** empresa, proyectos, identidad visual y pedidos se quedan en tu capa custom, nunca en el
  pull request.
- **Regla nueva:** prefiere un hook o un script probado a más texto, y di lo que el cambio añade o quita de cada sesión
  (un paso, una pregunta, texto cargado).
- **Mantén desde la raíz del repositorio:** clona este repositorio y abre `claude` en su raíz. El `CLAUDE.md` y la
  `.claude/` de la raíz dan a esa sesión el proceso de mantenimiento (plan, pedido, etapas, pruebas, revisión) y dejan
  las reglas del producto fuera de ella, porque allí son el código que se edita. [Mantenimiento](maintenance.md) lo
  explica.
