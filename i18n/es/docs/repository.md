<!-- source: docs/repository.md sha256:ac34cada595af62c13d0b3c75c2de202240ad3bdbf7254913f9452c905efb482 -->

# Repositorio

[English](../../../docs/repository.md) · [Português (Brasil)](../../pt-BR/docs/repository.md) · Español

## Estructura del repositorio

| Ruta | Qué es |
| --- | --- |
| `workspace/` | El producto: `AGENTS.md`, `rules/`, `scripts/`, `tools/`, `docker/`, `docs/`, `assets/`, `templates/`, `VERSION`, `CHANGELOG.md`. Es lo que se instala, con `components/scripts/` |
| `components/scripts/` | Los componentes independientes que ejecuta el área de trabajo del producto; un workspace instalado los recibe como `scripts/components/` |
| `CLAUDE.md`, `.claude/` | El mantenimiento del repositorio, en su raíz: el proceso, las reglas, las skills (`.claude/skills/caw-*`) y los agentes de quien mantiene el producto, y la configuración que deja las reglas del producto fuera de esa sesión |
| `docs/` | La documentación del repositorio: cómo usar el workspace, contribuir, mantenerlo y publicar sus releases |
| `CHANGELOG.md` | El historial del repositorio: cada cambio, con los del producto como resúmenes ([releases](releases.md)) |
| `scripts/` | Los scripts propios del mantenimiento: la entrada `caw-work.sh`, los hooks de la raíz, el gate `check.sh`, el mapa de pruebas, el flow lab, `lib/`, `facade/` |
| `scripts/tests/` | Las pruebas de cada script de `scripts/` |
| `tests/` | Las fixtures de revisión y la instalación de prueba (`test-install.sh`) |
| `maintainers/` | El trabajo de quien mantiene el proyecto, a la vista: planes, pedidos (una carpeta por estado, de `to-do/` a `main/`), el archivo, cada uno con su `index.json`, y revisiones |
| `i18n/` | Las traducciones de los documentos y READMEs (`pt-BR`, `es`), con la misma estructura que el repositorio |
| `install.sh` | El instalador |
| `tmp/` | Borrador ignorado por git, borrable en cualquier momento: instalaciones de prueba, ensayos, pruebas |
| `.work/` | Ignorado por git, lo que no existe en ningún otro sitio: los clones de trabajo (`.work/clones/`), `.work/request.md`, pedidos sueltos (`.work/requests/`), notas privadas (`.work/notes/`); y el checkout de `main` desde el que corre `/caw-docker-deploy` (`.work/deploy-main`) |
| `logs/` | Logs del mantenimiento ignorados por git, entre ellos la telemetría local de `scripts/caw-telemetry.py` en `logs/telemetry/` ([mantenimiento](maintenance.md#receptor-local-de-telemetría)) |
