<!-- source: maintainers/README.md sha256:1e53628f5129871ffd4a01559dadeeec0ef581041007572006b72a298e7053a5 -->

# maintainers

[English](../../../maintainers/README.md) · Português (Brasil) · [Español](../../es/maintainers/README.md)

O trabalho de quem mantém o produto, às claras. Nada aqui é copiado para um workspace instalado, e nada aqui nomeia uma
empresa, um cliente ou uma pessoa: a evidência privada do uso real fica no `tmp/`, ignorado pelo git. O processo que
escreve estes arquivos está no `CLAUDE.md` da raiz e em `.claude/rules/process.md`. Os pedidos e planos são
indexados: um `index.json` por coleção, escrito só pelo script do produto e consultado por
`bash scripts/caw-work.sh index <command>` (`workspace/rules/index.md`).

| Pasta | O que guarda |
| --- | --- |
| `plans/` | Desenhos: o problema, as opções, uma recomendação e as decisões numeradas para o dono; uma pasta por status (`planning/`, `promoted/`) |
| `requests/` | Pedidos funcionais, uma pasta por status: `to-do/` (rodam com `/caw-request`), `doing/`, `dev/` quando já estão em `developer`, `qa/` e `main/` depois de promovidos. Uma ideia é um pedido em `to-do` com `ready` false; não há backlog |
| `archive/` | Pedidos e planos fora do trabalho: descartados, ou arquivados por `/caw-archive`; lidos só quando o dono pede |
| `reviews/` | Relatórios de revisões independentes (por exemplo, uma revisão final antes de uma release); criada pela primeira |
