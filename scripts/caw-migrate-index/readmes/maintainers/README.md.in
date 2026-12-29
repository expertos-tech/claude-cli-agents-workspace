# maintainers

English · [Português (Brasil)](../i18n/pt-BR/maintainers/README.md) · [Español](../i18n/es/maintainers/README.md)

The work of whoever maintains the product, in the open. Nothing here is ever copied into an installed workspace, and
nothing here names a company, a customer or a person: private evidence from real use stays in the git-ignored `tmp/`.
The process that writes these files is in the root `CLAUDE.md` and `.claude/rules/process.md`. The requests and plans
are indexed: one `index.json` per collection, written only by the product's script and asked through
`bash scripts/caw-work.sh index <command>` (`workspace/rules/index.md`).

| Folder | What it holds |
| --- | --- |
| `plans/` | Designs: the problem, the options, a recommendation and the numbered decisions for the owner; one folder per status (`planning/`, `promoted/`) |
| `requests/` | Functional requests, one folder per status: `to-do/` (run with `/caw-request`), `doing/`, `dev/` once on `developer`, `qa/` and `main/` once promoted. An idea is a request in `to-do` with `ready` false; there is no backlog |
| `archive/` | Requests and plans out of the work: dropped, or archived by `/caw-archive`; read only when the owner asks |
| `reviews/` | Reports of independent reviews (for example a final review before a release); created by the first one |
