# Requests

English · [Português (Brasil)](../../i18n/pt-BR/maintainers/requests/README.md) · [Español](../../i18n/es/maintainers/requests/README.md)

Functional requests for the workspace itself, run at the repository root, where the project is maintained
(`/caw-request <name>`). Each one has the objective, the business rules (BR-n), the acceptance criteria (AC-n), what
is out of scope, and the stages with the effort of each; an adjustment has only What, Where, Done when and Effort.
The design behind a large one is in `maintainers/plans/`.

## Lifecycle

| Folder | State | Moved by |
| --- | --- | --- |
| `requests/` | Pending: `idea` (decisions open) or `ready`; Status `pending` | An approved plan, an idea, or a finding of a review; `bash tests/caw-work.sh close <work> --discard` puts one back |
| `requests/doing/` | In progress: its work is open in a clone of `tmp/work/`, from its start until `/caw-merge`; Status `doing` | `/caw-request`, through `bash tests/caw-work.sh start <name>`, before its clone opens |
| `requests/qa/` | On `developer`, not in production; an "Execution" block records each merge, and "Published in qa vX.Y.Z-rc.N" each candidate it entered | `/caw-merge`, from `doing/` (or from `requests/`, for one that never went through `doing/`); `/caw-bugfix qa` for its own request |
| `requests/done/` | In production; each acceptance criterion's status in its "Execution" block, and "Released in vX.Y.Z" added | `/caw-promote main` (the requests its candidates cover); `/caw-bugfix main` for its own request |

A request moves once, to `doing/`, before its clone opens, and never again while its stages run:
`bash tests/caw-work.sh start <name>` moves it and sets the Status of its row below to `doing`, in one commit pushed
to `developer` (the one exception to `/caw-merge` moving it, `.claude/rules/security.md`); a stage that stops leaves
it there, and `/caw-merge` takes it to `qa/`. A request with the Status `doing` is never offered to run: a closing
board or a summary names it `in progress: <work>`. There is no backlog: an idea is a pending request in state `idea`.

## Pending

Each runs in its own session and clone under `tmp/work/` (`/caw-request <name>`), and enters `developer` through
`/caw-merge`, one at a time; a request starts only after the ones it depends on are on `developer`.
