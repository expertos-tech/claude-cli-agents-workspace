<!-- source: scripts/tests/proof-lab/reference/README.md sha256:6bb2236acc3af25d809e787fe1c2136265bd91cd2282ce3fd2af0bc4ecd96e98 -->

# Proof lab: el pedido de referencia

Un pedido pequeño y fijo, ejecutado de extremo a extremo por sesiones headless de Claude Code en una copia desechable de
este repositorio cuyo único remoto es un repositorio bare local. Responde una pregunta con una medición: ¿cuánto tarda
el flujo de un pedido, y cuánto cuesta, con la misma entrada, antes y después de un cambio del flujo (`request-speed`
BR-2)?

- `status-no-fetch.md`: el pedido de referencia, un ajuste de effort medium, típico del trabajo de aquí: un script de
  mantenimiento (`scripts/caw-work.sh`) gana una opción (`status --no-fetch`), con un escenario en su suite y una línea
  en su `--help`. Nunca se ejecuta en el repositorio real; el runner rechaza un árbol que ya lo contiene.
- `status-no-fetch.indexed.md`: el mismo pedido en el formato del índice (`workspace/rules/request-writing.md` "Request
  format"), que el runner usa en un árbol cuyo `maintainers/` tiene el índice, registrado allí con su `type` y
  `keywords`, para que la ejecución no gaste un commit de conversión antes de su trabajo; `status-no-fetch.md` se
  conserva para un árbol más antiguo.
- `../reference.sh`: el runner. `--help` es su referencia.
- `approve.py`: la respuesta del owner a los prompts de permiso de una ejecución headless, un pequeño servidor MCP que
  el runner entrega a `claude --permission-prompt-tool`. Responde allow y registra cada prompt; `AskUserQuestion` se
  deniega.

## Ejecutarlo

Desde la raíz del repositorio (o de un clon de trabajo), en el commit que se va a medir:

```bash
bash scripts/tests/proof-lab/reference.sh --dry-run                   # every step and command, nothing run
bash scripts/tests/proof-lab/reference.sh --smoke                     # the lab and two cheap prompts: 2 cents, 1 minute
bash scripts/tests/proof-lab/reference.sh --keep --max-budget-usd 40  # the real run: /caw-request, then /caw-merge
```

La ejecución real tarda lo que tardan un pedido y su merge (los timeouts son por defecto de 60 y 90 minutos): inícialo
en segundo plano. Para comparar dos disposiciones, ejecútalo una vez en cada commit (`--ref <rev>`, o desde cada
checkout) y compara los dos `run.json`.

## Qué hace

1. Construye el lab en `${TMPDIR:-/tmp}/caw-proof-lab/ref-<timestamp>/` (`PROOF_LAB_DIR` cambia la carpeta):
   `remote.git`, un repositorio bare cuyo `developer` es el commit bajo prueba, con el `main`, el `qa` y los tags que
   este repositorio conoce de su origin, y `claude-cli-agents-workspace/`, un clon de él. Lo que no está commiteado no
   forma parte.
2. Commitea el pedido de referencia en `developer` y lo envía al repositorio bare: en un árbol con el índice de
   `maintainers/`, en `maintainers/requests/to-do/` con su entrada (`workspace/scripts/index.py add request`,
   `ready` true); en un árbol más antiguo, en `maintainers/requests/` con su fila en el README (Status `pending`).
3. Responde las preguntas del inicio de la sesión en la copia: el idioma (`english`), el formato de las preguntas
   (`root`), el modo pilot (`auto`); luego ejecuta a mano los start hooks para comprobar que no preguntan nada.
4. Comprueba que el único remoto de la copia es el repositorio bare, para fetch y para push.
5. Ejecuta `claude -p "/caw-request status-no-fetch.md"` en la copia.
6. Halla el clon de trabajo que abrió la sesión bajo `.work/clones/` de la copia y comprueba también su único remoto.
7. Ejecuta `claude -p "/caw-merge"` en la misma sesión (`--resume`).
8. Lee el resultado del repositorio bare, escribe el registro y elimina el lab (`--keep` lo conserva; una ejecución que
   falló también lo conserva).

## El registro

`tmp/proof-lab/ref-<timestamp>/` de este repositorio (ignorado por git) guarda `run.json`, la salida JSON y el stderr de
cada sesión (`request.json`, `merge.json`, `*.stderr.log`) y los prompts que respondió el aprobador
(`*.approvals.jsonl`). `run.json` contiene:

- `source`: el commit bajo prueba; `options`: el modelo, el permission mode, los timeouts;
- `steps`, uno por llamada de sesión: el id de la sesión, inicio, fin, `wall_seconds`, `exit_code` (124: sin tiempo),
  `cost_usd` y `api_ms` de esa llamada, lo que informó claude (`reported`: costo, duraciones, turnos, uso por modelo),
  `prompts_answered`, y `transcripts` (la carpeta de la sesión bajo `~/.claude/projects/`, con sus subagentes);
- `outcome`: el clon y la rama de trabajo, `developer` antes y después, `request_in_qa`, `merged`;
- `totals`: segundos, costo, tiempo de API, turnos.

Una sesión retomada informa su costo y tiempo de API sumados sobre toda la sesión; `cost_usd` y `api_ms` de un paso son
su propia parte. Una comparación solo vale entre dos ejecuciones cuyo `outcome.merged` es true.

## Por qué está construido así

- **El lab está fuera del repositorio.** Una copia bajo `tmp/` de este repositorio o de un clon de trabajo no es la
  disposición bajo prueba: el `claudeMdExcludes` de `.claude/settings.json` excluye su propio `CLAUDE.md` y sus reglas,
  y la sesión lee el `CLAUDE.md` de las carpetas superiores. Desde una sesión de Claude Code, el facade de git de la raíz
  además rechaza una rama `developer` en cualquier lugar bajo `.work/clones/`. El runner rechaza un lab bajo una carpeta
  con un `CLAUDE.md`.
- **Sin prompts, y sin owner.** Las sesiones corren con `--permission-mode bypassPermissions`. Una regla `ask` sigue
  preguntando en ese modo (el push de `developer` por `/caw-merge`): `approve.py` la responde, y el registro lista cada
  prompt respondido. Se añade una instrucción al system prompt: nadie responde, así que donde el procedimiento
  preguntaría al owner o se detendría por una decisión (un warnings board), toma la opción recomendada y sigue. Ambas
  forman parte de la entrada fija: son iguales en cada ejecución.
- **Nada llega al remoto real.** La copia se clona del repositorio bare, así que su origin, y el origin de los clones de
  trabajo abiertos desde ella, es esa carpeta; el runner lo comprueba antes de cada sesión. Las sesiones además corren
  con git sobre ssh desactivado y una configuración de `gh` vacía.
- **Una sesión propia.** Las variables de la sesión que arranca el runner (`CLAUDECODE`, el id de sesión, el effort) se
  eliminan para las sesiones headless, así que una ejecución iniciada desde una terminal y una iniciada desde una sesión
  son iguales.

## Límites

- La copia es una carpeta que Claude Code no ha marcado como de confianza: ignora las reglas `allow` del
  `.claude/settings.json` de la copia (el stderr lo dice). Con `bypassPermissions` no cambian nada; con otro
  `--permission-mode`, cada llamada que permitirían va al aprobador.
- El modelo, los hooks y los settings del usuario (`~/.claude/`) se aplican a las sesiones headless como a cualquier
  sesión.
- Los transcripts quedan en `~/.claude/projects/` después de eliminar el lab; nada aquí los elimina.
- El pedido de referencia edita `scripts/caw-work.sh`, así que su merge ejecuta la suite de ese script: un cambio en cómo
  se selecciona o ejecuta esa suite se ve en la medida, que es su propósito.
