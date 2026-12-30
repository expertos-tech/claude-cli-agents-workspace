<!-- source: docs/getting-started.md sha256:87a28a03c71f134bb2795aa20f0719daa4e310dc0eb1eeb531f4059fd6a0b51f -->

# Primeros pasos

[English](../../../docs/getting-started.md) · [Português (Brasil)](../../pt-BR/docs/getting-started.md) · Español

## Requisitos

- **Linux o macOS.** En **Windows, solo mediante WSL2**: instala una distribución Linux (Ubuntu, por ejemplo) y haz todo
  desde dentro de ella, con la misma estructura que en Linux. El workspace, los proyectos, Docker y `claude` viven en el
  sistema de archivos de WSL (`~/...`), nunca en `/mnt/c`. No hay versión nativa para Windows.
- `git`, `bash`, `python3` y Docker.
- Claude Code CLI instalado y con la sesión iniciada: `claude` abre una sesión.
- **Opcional, pero importante: el stack de observabilidad** (`workspace/tools/observability/`, un Grafana local en
  <http://localhost:3000>). Muestra lo que cuesta cada sesión en tokens, tiempo y modelo; sin medición no hay forma de
  saber si un cambio en las reglas mejoró o empeoró el trabajo.
- **Recomendado: [Claude in Chrome](https://claude.com/chrome)**, la extensión que permite a Claude abrir páginas en tu
  Chrome, hacer clic, leer la consola y tomar capturas de pantalla, para validar diseños y flujos de pantalla por sí
  mismo (`/pilot auto`). No funciona dentro de WSL: en Windows, esas pruebas quedan a tu cargo (`/pilot manual`).

## Inicio rápido

### 1. Instala y crea el workspace

```bash
curl -fsSL https://raw.githubusercontent.com/expertos-tech/claude-cli-agents-workspace/main/install.sh | bash
```

`curl | bash` ejecuta lo que el script contenga en ese momento. Para leerlo antes de ejecutarlo:

```bash
curl -fsSL -o install.sh https://raw.githubusercontent.com/expertos-tech/claude-cli-agents-workspace/main/install.sh
less install.sh
bash install.sh
```

El instalador comprueba los requisitos y dice lo que falta. Clona el repositorio en tu carpeta de datos local, en la
etiqueta de la release más reciente, pone el comando `aiwp` en `~/.local/bin` y después crea tu workspace con
`aiwp new` y lo añade al registro de workspaces.

El workspace necesita un engine de Docker. Si ninguno responde, en una terminal el instalador ofrece
`1) Install Docker` (la opción por defecto) o `2) Go on without Docker`; sin terminal solo avisa. Instala Colima,
`docker` y `docker-compose` con Homebrew en macOS, y Docker CE con el script oficial de get.docker.com en Linux y WSL,
que se ejecuta con `sudo` y pide tu contraseña de administrador. Sin Docker la instalación termina, y una función que
necesita Docker lo dice cuando se usa. Si un engine responde, ajusta los address pools de Docker a un rango que no
choque con tu red (`10.213.0.0/16` en bloques `/24`, o el siguiente libre; el último, `192.168.255.0/24` en bloques
`/28`, para una VPN que toma todo `10.0.0.0/8`) y pregunta antes de reiniciar Docker,
porque los contenedores en ejecución se detienen. `sudo` solo se ejecuta para Docker. Por qué: [Docker y la red de la
máquina](../workspace/docs/usage.md#docker-y-la-red-de-la-máquina).

Pregunta dónde va el workspace, en la terminal (funciona con `curl | bash`), según la carpeta en la que se ejecuta:

- **Una carpeta vacía:** `1) Install here` o `2) Give another path`.
- **Una carpeta con contenido:** solo la ruta, de una carpeta nueva o vacía. Una mala respuesta se vuelve a preguntar.

Después `aiwp new` pide la URL de tu repositorio custom: crea un repositorio privado vacío en tu servidor git e indica
su URL. Un repositorio vacío recibe un esqueleto y un primer commit; una respuesta vacía crea un repositorio local.

Luego pregunta tu idioma preferido de comunicación, por su nombre en inglés (`portuguese`, `spanish`): Claude responde
en él en cada sesión del workspace, aun cuando ejecuta un pedido escrito en inglés. Se guarda como el ajuste
`language` de Claude Code en el `.claude/settings.local.json` del workspace, que `aiwp update` nunca toca. Una respuesta
vacía, o una instalación sin terminal, no fija ninguno: entonces Claude responde en el idioma en que escribes.

Por último, pregunta el tag del workspace, de 3 a 5 letras minúsculas o dígitos con los que empiezan los nombres de sus
sesiones (`acmep-rq-login-sso`, `ai-acmep-01`), para que veas de un vistazo a qué workspace pertenece una pestaña. Una
respuesta vacía, o una instalación sin terminal, toma la sugerencia del nombre de la carpeta (`ai-workspace-games` da
`games`); si no hay ninguna, los nombres no llevan tag. Es la única línea de `.claude/workspace-tag`: edítala para
cambiar el tag.

Para saltarte las preguntas, indica la carpeta:

```bash
curl -fsSL https://raw.githubusercontent.com/expertos-tech/claude-cli-agents-workspace/main/install.sh | bash -s -- ~/my-workspace
AIWP_WORKSPACE=~/my-workspace bash install.sh
```

El argumento gana a `AIWP_WORKSPACE`. Sin terminal y sin carpeta, el instalador instala solo la carpeta de datos e
imprime cómo crear un workspace después (`aiwp new <carpeta>`). Volver a ejecutar el instalador actualiza la carpeta de
datos y nunca un workspace: eso lo hace `aiwp update`. Cuando la carpeta de datos ya está instalada, la pregunta
también ofrece solo actualizarla (`3)`, o una ruta vacía).

Para probar el producto aún no publicado, `--developer` hace checkout de la rama `developer` en lugar de la etiqueta de
la release más reciente. Un instalador anterior a 0.2.0 no conoce la opción, así que toma también el instalador de
`developer`:

```bash
curl -fsSL https://raw.githubusercontent.com/expertos-tech/claude-cli-agents-workspace/developer/install.sh | bash -s -- --developer ~/my-workspace
```

La opción va antes o después de la carpeta y gana a `AIWP_REF`. Esa instalación no es una release, y su versión lo
dice: la etiqueta más reciente anterior a ella, los commits posteriores a esa etiqueta y el commit, por ejemplo
`0.2.0-rc.1+12.9cca36d`, en la instalación, en `aiwp list`, `aiwp update`, `aiwp version` y al iniciar la sesión.
`aiwp update` solo la lleva a una release más reciente que su `workspace/VERSION`, nunca a un commit más reciente de
`developer`. El instalador nunca actualiza un workspace, así que seguir `developer` requiere dos pasos, en una terminal
sin ninguna sesión abierta en el workspace: el instalador con `--developer` de nuevo, desde cualquier carpeta,
respondiendo `3)` o una ruta vacía (una ruta crea un workspace nuevo allí), que lleva la carpeta de datos al commit más
reciente de `developer`; luego `aiwp update`, que lleva el workspace al commit de la carpeta de datos:

```bash
curl -fsSL https://raw.githubusercontent.com/expertos-tech/claude-cli-agents-workspace/developer/install.sh | bash -s -- --developer
aiwp update ~/my-workspace
```

Para volver a la release más reciente, ejecuta el instalador sin `--developer` y luego `aiwp update`.

La candidata en homologación vive en la rama `qa`, etiquetada `vX.Y.Z-rc.N` ([releases](releases.md)). El instalador
nunca toma una candidata por sí solo; para probar una, indica su etiqueta en `AIWP_REF` (por ejemplo
`AIWP_REF=v0.2.0-rc.1`), igual que una rama.

### 2. Crea otro workspace

```bash
aiwp new ~/other-workspace
```

Cada workspace es una copia del producto en su propia carpeta, y todos comparten la instalación de la carpeta de datos.

### 3. Ábrelo

```bash
cd ~/my-workspace && aiwp
```

`aiwp` comprueba si hay una release nueva y, cuando la hay, avisa y manda ejecutar `aiwp update`; nunca actualiza.
Después inicia `claude` en la versión actual del workspace. Abre siempre la sesión en la raíz del workspace, incluso
para trabajar en un solo proyecto: ahí es donde valen las reglas y los hooks. Se recomienda el auto mode de Claude
Code: el workspace le deja el juicio sobre lo que es destructivo y guarda en los hooks solo lo que nunca debe ocurrir.

### 4. Trae un proyecto y pide

```bash
git clone <url de tu proyecto> projects/my-app
git -C projects/my-app switch developer
```

Después, en la sesión:

```text
en my-app, crea un endpoint GET /health que responda 200 con la versión de la aplicación
```

Claude pregunta solo lo que impide empezar, abre un clon en `.work/clones/<fecha>-<asunto>/my-app/`, te dice la ruta y
trabaja solo allí, con pruebas. Cada commit va al remoto después de un escaneo de secretos. Cuando termine:

```text
/merge <fecha>-<asunto>/my-app
```

El gate trae la `developer` actualizada, ejecuta la prueba completa de la diferencia y las validaciones, busca secretos,
muestra lo que sale de la base y pide una revisión contra tu pedido. Solo se te pregunta si aparece algo que el pedido
no explica. Para pedidos más grandes, escribe el pedido con `/new-request` y ejecútalo con `/request`. La guía completa
está en [workspace/docs/usage.md](../workspace/docs/usage.md).
