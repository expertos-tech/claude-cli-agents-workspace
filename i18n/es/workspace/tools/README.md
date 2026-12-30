<!-- source: workspace/tools/README.md sha256:ae53bcb39fc6eecbce0562f35d144d39ed78789067720ad64b4041c9339bb1c1 -->

# tools

Herramientas de soporte para entornos locales, parte del núcleo del workspace. Una carpeta por herramienta. Una herramienta con interfaz de usuario muestra la identidad del proyecto, Claude CLI Agents Workspace: el nombre y el logo o el ícono de `assets/` de la raíz, nunca la identidad de una empresa. En un workspace instalado esta carpeta es de solo lectura: tus propias herramientas viven en la capa custom, en `custom/tools/<name>/` (`bash scripts/init-repo.sh --type tool`), y las POCs en `custom/pocs/`. Una herramienta que admite configuración tiene un `.env.example` al lado; el archivo rellenado es `custom/env/<name>.env` (`/local-env tools/<name>`), que se pasa a compose con `--env-file`.

| Ítem | Tipo | Objetivo |
| --- | --- | --- |
| observability | herramienta | Grafana local y receptor OTLP para la telemetría de Claude Code y los dashboards de los proyectos |
| container-console-docker-ce | herramienta | Consola local en el navegador para observar docker-ce y gestionar contenedores, Compose y Kubernetes, abierta desde un atajo de GNOME |
| container-console-colima | herramienta | Gemela de container-console-docker-ce para macOS: consola local en el navegador para controlar Colima y gestionar contenedores, Compose y Kubernetes, abierta desde un ícono del Dock |
| claude-usage | herramienta | Informe local del uso de Claude Code por día, sesión y modelo, leído de los logs en `~/.claude/projects` |
| telemetry-relay | herramienta | Receptor OTLP local que envía cada ítem, tal como se recibió, a varios destinos, cada uno con una cola y una dead letter propias que sobreviven a un reinicio; un servicio `systemd --user` en Linux o un LaunchAgent en macOS, sin Docker |
| fable-alert | herramienta | Alerta visual (fondo de la terminal y banner) cuando la sesión de Claude Code corre en Fable, con una status line y un registrador de inicio |
| login-simulator | herramienta | Login local en lugar de Auth0: usuarios ficticios fijos, login con un clic, sin internet, siempre activo en Docker |
| azurite-console | herramienta | Página para ver y operar el Azurite local: blobs, colas, tablas y el log de acceso, con su propio compose |
| safe-browsing-simulator | herramienta | Google Safe Browsing local (Lookup v4): URLs peligrosas y una caída leídas de un archivo, sin internet y sin clave real |
| compose.yaml | archivo | El proyecto compose de todas las herramientas en contenedor, `claude-cli-agents-tools`: incluye el `compose.yaml` propio de cada herramienta |

## Cómo iniciar las herramientas

`/run-tools` en una sesión: muestra casillas con las herramientas de esta máquina e inicia las que marques. Por detrás, `bash scripts/run-tools.sh list --json | status | up <tool>... | down <tool>...` (`--help`).

- Las herramientas en contenedor (observability, los dos simuladores, la consola de Azurite) se ejecutan en un solo proyecto compose, `claude-cli-agents-tools`, así que la consola de contenedores las muestra como un grupo. `tools/compose.yaml` incluye el `compose.yaml` de cada herramienta, que todavía inicia esa herramienta sola, para desarrollo. A mano: `docker compose --env-file custom/env/azurite-console.env -f tools/compose.yaml up -d --build [<service>...]`.
- El título, la descripción y la URL de cada herramienta viven en el bloque `x-run-tools` de su servicio principal. Una herramienta nueva en contenedor aparece en `/run-tools` en cuanto `tools/compose.yaml` la incluye.
- La configuración de una herramienta vive en la capa custom: `custom/env/<tool>.env` y `custom/config/<tool>/`. Una herramienta sin ella se lista como "configuration missing" y no arranca; las demás sí.
- De las dos consolas de contenedores, solo aparece la de la máquina: `container-console-docker-ce` en Linux y WSL con Docker Engine, `container-console-colima` en macOS con Colima. Son servicios de la máquina (systemd, launchd), fuera del grupo; `/run-tools` instala una con `make install` o inicia su servicio.
- Cada inicio etiqueta las imágenes que reemplaza como `<name>:rollback-latest`. Desmarcar una herramienta que está en ejecución no detiene nada; `/run-tools --down` detiene.
- Una herramienta que aún se ejecuta en su propio proyecto antiguo (una instalación anterior al grupo) pasa al grupo en su primer inicio: un volumen con nombre se copia al nombre del grupo, y el volumen antiguo se conserva hasta que confirmes su eliminación.

## Puertos del host

Un puerto aparece una sola vez. Proyecto: el convencional cuando está libre, si no otro libre por debajo de 20000. Herramienta: el convencional; si no tiene, desde 20000 hacia arriba. POC y `docker/`: desde 20000 hacia arriba.

| Puerto | Dueño | Tipo | Uso |
| --- | --- | --- | --- |
| 3000 | `tools/observability` | herramienta | Grafana |
| 4317, 4318 | `tools/observability` | herramienta | OTLP gRPC y HTTP |
| 17850 | `tools/container-console-colima` | herramienta | servicio (`CONSOLE_LISTEN`); macOS, agente launchd |
| 27850 | `tools/container-console-docker-ce` | herramienta | servicio (`CONSOLE_LISTEN`); Linux y WSL, `systemd --user` |
| 24317, 24318, 24319 | `tools/telemetry-relay` | herramienta | OTLP gRPC y HTTP del relay (`RELAY_GRPC_LISTEN`, `RELAY_HTTP_LISTEN`) y su pantalla (`RELAY_UI_LISTEN`); Linux (`systemd --user`) o macOS (LaunchAgent) |
| 28080 | `tools/login-simulator` | herramienta | simulador de login en lugar de Auth0; fotos generadas en `172.31.250.10:8080`, red `login-simulator` con la subred fija `172.31.250.0/24` |
| 25174 | `tools/azurite-console` | herramienta | Vite en desarrollo |
| 28090 | `tools/safe-browsing-simulator` | herramienta | simulador de Google Safe Browsing (Lookup v4); red `safe-browsing-simulator` |
| 28091 | `tools/azurite-console` | herramienta | consola |
| 29000 | `docker/sonar` | `docker/` | SonarQube |
| 30000–30002 | `tools/azurite-console` | herramienta | Azurite (blob, queue, table) |

Los puertos de los proyectos están en la capa custom, en `custom/projects.md`.
