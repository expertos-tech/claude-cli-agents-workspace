<!-- source: workspace/docs/overview.md sha256:9a0ed86c836e9fbdc8008b0027529e1c1f107f330a4dbd055c19d053a34a0f4a -->

# Visión general

Claude CLI Agents Workspace guía a Claude Code en sesiones de desarrollo. La persona define **qué** hacer; Claude decide **cómo**. Uso diario: [usage.md](usage.md).

## Cómo se conectan las piezas

```mermaid
flowchart TD
  C[CLAUDE.md] --> A[AGENTS.md: what applies in every session]
  A --> R[rules/*.md read when the task needs them]
  A --> P[rules with paths: loaded by Claude Code when a matching file is touched]
  S[rules/agents/settings.json] --> H1[guard-bash hook: destructive commands, push, secrets in commits]
  S --> H2[guard-subagent-model hook: the model of each subagent]
  S --> H3[session start hook: setup-claude.sh]
  H3 --> CL[generated .claude/]
  AG[rules/agents/] --> CL
  SK[rules/skills/] --> CL
  P --> CL
  A --> V[scripts/validate.sh and check-workspace.sh]
  V --> D[docker/ tools]
  A --> PR[projects/ independent repositories]
  A --> PT[tools/ local tools]
  A --> CU[custom/ the company layer: rules, POCs, requests]
  CU --> CL
```

## Principios

| Principio | Cómo se nota |
| --- | --- |
| Libertad en el trabajo, rigor en el merge | El trabajo ocurre en un clon bajo `.work/clones/` (`.work/` contiene lo que no existe en ningún otro sitio; `tmp/` puede borrarse en cualquier momento), sin preguntas, y termina con una copia en Docker y un panel de cierre; el gate (`/merge`, escrito solo por ti) es el único camino hacia `projects/`, con las verificaciones pesadas; solo una regla innegociable rechaza lo que pediste, y la revisión devuelve el trabajo del agente solo por un BLOCKER (una regla innegociable, un defecto, un cambio fuera de alcance, un riesgo real, una prueba que el pedido exige); un aviso, solo por lo que la sesión no puede resolver, una regla innegociable o un flujo roto, lo decides tú |
| Una sesión por pedido | La revisión es un subagente de contexto limpio dentro del gate (effort `medium` hacia `developer`, `high` para `/promote main` y `/bugfix`); ninguna sesión espera a otra |
| Garantías en mecanismos | Lo que no debe ocurrir vive en un hook, un permiso o `aiwp-cmds.sh`, no en texto; el resto sigue el modo de permisos de Claude Code |
| Un registro por hecho | El commit registra el pedido; un registro de decisión solo para lo que es difícil de revertir |
| Reglas cortas | `AGENTS.md` cabe en una página; una regla por tema se carga solo cuando se toca un archivo de su tipo |

El diseño base y sus razones: [decisión 0001](../../../../workspace/docs/decisions/0001-base-design.md).

## Qué hace cada parte

- **`AGENTS.md`**: rol, entorno local, dónde ocurre el trabajo, la Definition of Done, seguridad y qué hacer cuando una regla estorba. Apunta a `rules/questions.md`, así que toda pregunta pasa por `/question` en cada sesión.
- **Reglas por path** (`quality`, `security`, `frontend`, `infra`, `docs`, `scripts`): llevan `paths:` al inicio; `setup-claude.sh` las copia a `.claude/rules/`, y Claude Code las carga cuando se lee o edita un archivo que coincide.
- **Reglas de referencia** (`git`, `review`, `models`, `rules`, `machine-load`): se leen cuando la tarea las necesita. `assisted` solo se lee en el modo `assisted` (`/pilot`), cuando el inicio de sesión la nombra.
- **`scripts/aiwp-cmds.sh`**: el área de trabajo (clones bajo `.work/clones/`, push automático con escaneo de secretos, una copia en Docker por tarea y el deploy del stack final con rollback), el gate (`aiwp-gate.sh`: el merge en el destino de una rama y el apply de Terraform) y el git flow (`/promote`, `/bugfix` y la adopción de `qa`, con la tabla de `scripts/git-flow.json`). Ejecuta el comando unificado de rama de trabajo de `scripts/components/` con el perfil del producto.
- **`scripts/components/`**: los componentes detrás de `aiwp-cmds.sh`, instalados con el núcleo y de solo lectura; `AIWP_COMPONENTS` nombra la carpeta.
- **Hooks**: `guard-bash` (git en `projects/` y en el núcleo, los bloqueos del git flow, Terraform, bases de datos, secretos en los commits de `custom/`), `guard-write` (el bloqueo de escritura del flow), `flow` (los pasos de `/request`, `/merge` y `/new-request`), `guard-subagent-model` (el modelo de cada subagente), el hook `Stop` (commits que no están en el remoto en los clones que la sesión posee) y el hook de inicio de sesión, que mantiene `.claude/` actualizada. Las reglas `deny` mantienen el núcleo y `projects/` de solo lectura.
- **Validación**: `scripts/validate.sh` ejecuta las herramientas de `docker/compose.yaml`; `scripts/check-workspace.sh` es el gate del repositorio del producto.
- **Perfiles y subagentes**: cada ejecución trabaja en un perfil, `developer`, `architect`, `qa` o `reviewer`, que fija su comportamiento y nunca su modelo; los demás solo entran como subagentes sin contexto del trabajo. Once agentes en total, con un modelo fijo por rol (`rules/models.md` "Profiles"). `/request` corre como developer, `/new-request` como architect, y `/merge` llama al reviewer y, para código con reglas de negocio, al qa. Un fallo que dos rondas no corrigieron activa el circuit breaker: uno bloqueante se detiene y te pregunta, y un effort mayor es tu elección (`rules/models.md` "Circuit breaker"). El brief de un subagente lleva, como texto, las reglas que se aplican a su tarea, sus requisitos y lo que cambió ("Brief").

## Cómo evoluciona el workspace

- **El núcleo es de solo lectura.** En un workspace instalado, las reglas, los hooks, los scripts y las herramientas solo cambian con una actualización a una nueva versión. Una sesión nunca los edita: escribe la propuesta en `custom/docs/lessons.md`.
- **Cambiar el producto:** mediante un pull request al repositorio del producto, mantenido desde su raíz, donde las reglas propias del producto son código en edición y nunca instrucciones.
- **Lecciones:** van a `custom/docs/lessons.md`, que no se carga en las sesiones. Tú revisas la lista y decides qué se convierte en hook, qué se convierte en una frase de una regla y qué se borra. Ninguna lección se convierte en regla por sí sola.
- **Una regla sin excepción** se convierte en hook o en permiso. **Una preferencia** queda como una frase corta, sin `MUST` ni `NEVER`.
- **Tus propias reglas:** `custom/my-rules/` contiene tus reglas, skills y agentes, y `custom/rules-config.json` desactiva reglas, skills y agentes del núcleo o reemplaza una regla del núcleo por la tuya; `/rules` muestra y cambia ambos. El núcleo obligatorio (`rules/manifest.json`) siempre se carga.
- **Registro de decisión:** solo para una elección difícil de revertir, con su línea `Status:`. El índice es [decisions/README.md](../../../../workspace/docs/decisions/README.md).
- **Medir:** `scripts/performance/measure.py` lee las transcripciones de Claude Code y muestra cuánto de cada sesión fue proceso, validación y trabajo. Ejecútalo de nuevo después de cambios grandes en las reglas.

## Entorno local

Docker Engine en Linux (Colima en macOS), cuyos address pools el instalador fija en un rango que no choca con ninguna de las redes de tu máquina ("Docker y la red de la máquina" en [usage.md](usage.md)), y una lectura de temperatura antes de una tarea pesada (`rules/machine-load.md`). Las exclusiones de POC están en `custom/pocs/.gitignore`.

Lo que pertenece a la empresa (identidad visual, nube y tenant, proyectos y puertos, pedidos escritos, lecciones) vive en la capa custom, `custom/`, un repositorio propio que llega a la sesión mediante `setup-claude.sh`; también tus POCs y tus propias herramientas (`custom/pocs/`, `custom/tools/`: un repositorio por tipo, una carpeta por ítem), tus contenedores generales (`custom/my-dockers/<stack>/`: servicios compartidos por varios proyectos e imágenes de terceros, cada stack su propio proyecto compose, sin bind mount absoluto y con sus puertos desde 20000) y los archivos `.env` rellenados (`custom/env/`, ignorados por git).
