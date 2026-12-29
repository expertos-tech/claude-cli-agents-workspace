# Requests

English · [Português (Brasil)](../../i18n/pt-BR/maintainers/requests/README.md) · [Español](../../i18n/es/maintainers/requests/README.md)

Functional requests for the workspace itself, run at the repository root, where the project is maintained
(`/caw-request <name>`). Each one has the objective, the business rules (BR-n), the acceptance criteria (AC-n), what
is out of scope, and the stages; an adjustment has only What, Where, Done when and Effort. The design behind a large
one is in `maintainers/plans/`.

## The index

Each request is a file in the folder of its status and an entry of `index.json`, which only the product's script
writes (`workspace/rules/index.md`, with `maintainers/` for `custom/`). Its status, order, dependencies and steps live
only there. Ask it, never this folder: `bash scripts/caw-work.sh index next` for the request to run next,
`index list`, `index find <words>`, `index show <name>` (`python3 -I -B workspace/scripts/index.py --help` gives every
command).

## Lifecycle

| Status and folder | Where its code is | Moved there by |
| --- | --- | --- |
| `to-do/` | Nowhere yet: `ready`, or an idea with decisions open (`ready` false) | `/caw-new-request`, in a work clone, through `/caw-merge`; `bash scripts/caw-work.sh close <work> --discard` puts one back |
| `doing/` | On its work branch, in a clone of `.work/clones/`, from its start until `/caw-merge` | `/caw-request`, through `bash scripts/caw-work.sh open <type>/<slug> --request <name>`: the first commit of the work branch (a loose request is born there with `--new`) |
| `dev/` | On `developer`, with an "Execution" block of each merge | `/caw-merge` (`bash scripts/caw-work.sh merged`), in the work branch |
| `qa/` | In a candidate of `qa` | `/caw-promote qa`, in its version commit |
| `main/` | In a final of `main` | `/caw-promote main`, in its version commit |

A request moves once, to `doing/`, as the first commit of its work branch, and never again while its stages run: a
stage that stops leaves it there. Until `/caw-merge`, `developer` holds it in `to-do` (a loose request born in `doing`
by `open --new`: not at all), and a request a work branch of
`origin` holds in `doing` counts as `doing` (`bash scripts/caw-work.sh index status`). A request in `doing` is never
offered to run: a closing board or a summary names it
`<name> in progress: <work>`. A request leaves the work for `maintainers/archive/` by a drop
(`/caw-request --drop`, a request in `to-do`) or by `/caw-archive` (in `main` for more than N days). There is no
backlog: an idea is a request in `to-do` with `ready` false.

Every move, the start, put back, drop, archive and repair included, is a commit of a work branch made and pushed only
by `bash scripts/caw-work.sh` within its checks (`.claude/rules/git.md` "Remote"); it enters `developer`, like every
other change, a new request or a field included, through `/caw-merge`.
