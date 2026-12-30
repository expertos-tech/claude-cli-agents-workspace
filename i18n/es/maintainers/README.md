<!-- source: maintainers/README.md sha256:1e53628f5129871ffd4a01559dadeeec0ef581041007572006b72a298e7053a5 -->

# maintainers

[English](../../../maintainers/README.md) · [Português (Brasil)](../../pt-BR/maintainers/README.md) · Español

El trabajo de quien mantiene el producto, a la vista. Nada de esto se copia jamás a un workspace instalado, y nada de
esto nombra una empresa, un cliente ni una persona: la evidencia privada del uso real se queda en `tmp/`, ignorado por
git. El proceso que escribe estos archivos está en el `CLAUDE.md` de la raíz y en `.claude/rules/process.md`. Los
pedidos y planes se indexan: un `index.json` por colección, escrito solo por el script del producto y consultado con
`bash scripts/caw-work.sh index <command>` (`workspace/rules/index.md`).

| Carpeta | Qué guarda |
| --- | --- |
| `plans/` | Diseños: el problema, las opciones, una recomendación y las decisiones numeradas para el owner; una carpeta por estado (`planning/`, `promoted/`) |
| `requests/` | Pedidos funcionales, una carpeta por estado: `to-do/` (se ejecutan con `/caw-request`), `doing/`, `dev/` una vez en `developer`, `qa/` y `main/` una vez promovidos. Una idea es un pedido en `to-do` con `ready` en false; no hay backlog |
| `archive/` | Pedidos y planes fuera del trabajo: descartados, o archivados por `/caw-archive`; se leen solo cuando el owner lo pide |
| `reviews/` | Informes de revisiones independientes (por ejemplo una revisión final antes de un release); la crea la primera |
