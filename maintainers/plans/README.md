# Plans

English · [Português (Brasil)](../../i18n/pt-BR/maintainers/plans/README.md) · [Español](../../i18n/es/maintainers/plans/README.md)

The designs behind the requests in `maintainers/requests/`. A plan says what to build and why; its request says what
must be true when it is done. Read the plan before running its request: `bash tests/caw-work.sh index show <request>`
names it, and `index show plan:<name>` gives its path, in the archive too.

## The index

Each plan is a file in the folder of its status and an entry of `index.json`, which only the product's script writes
(`workspace/rules/index.md`, with `maintainers/` for `custom/`); its status, criticality and priority live only
there, never in a status line. Ask it, never this folder: `bash tests/caw-work.sh index list --kind plan`,
`index find <words>`, `index show plan:<name>`.

| Status and folder | What it is | Moved there by |
| --- | --- | --- |
| `planning/` | Being written, or waiting for the owner's answers and `/caw-new-request` | `/caw-draft-prompt`, in a work clone, through `/caw-merge`, which the owner types when the plan is ready |
| `promoted/` | Became a request, which its entry names; from then on the request is the truth | `/caw-new-request`, in the branch of the new request |

A plan in `planning` leaves the work for `maintainers/archive/dropped/` by `/caw-draft-prompt --drop`; a plan in
`promoted` goes to the archive by `/caw-archive`; each a commit of a work clone that enters `developer` by
`/caw-merge`.
