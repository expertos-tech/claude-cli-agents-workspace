@workspace/rules/security.md

The sections below win where they differ; its `paths:` do not limit it here.

---

## Ignore from the product rule

- Hard rules, the row of `projects/`, the read-only core and Terraform: no such thing here; its place is taken by the
  row of `developer`, `qa` and `main` below.
- Hard rules, the row of a database or Grafana's data: this repository has none.
- Secrets, the bullet on automatic detection (gitleaks in a clone's pre-push hook, the gate, `guard-bash` in
  `custom/`): no product hook runs here. A work clone's hooks scan company terms, and `tests/check.sh` runs the
  product gate on `workspace/`.

## Mapping

| Product | Here |
| --- | --- |
| the human | the owner |
| the validators (the hooks, the gate, the reviews, the checks of the scripts) | the hooks of a work clone, `tests/caw-work.sh`, `tests/check.sh`, the reviews |
| `/merge` typed by the human | the push of `developer` by `/caw-merge`, which the owner types |
| `/promote`, `/bugfix` typed by the human | `/caw-promote qa\|main`, `/caw-bugfix qa\|main` typed by the owner (recorded by `tests/caw-order.py`); under it their pushes and tags ask nothing; the GitHub release only when the owner asks |
| the warnings board of a wave or of `/merge`, `/new-request` | the warnings board of a stage (`process.md` step 6) or of `/caw-merge`, `/caw-new-request` |
| the `deny` rules of `rules/agents/settings.json` | the `deny` rules of `.claude/settings.json`, which also cover the other secret files (`~/.ssh`, cloud credentials) |

## CAW rules

This repository is public. Everything committed, including `maintainers/`, can be read by anyone.

### Hard rules here

The closed list is the product's, with these rows over its rows of the same subject:

| Hard rule | Why |
| --- | --- |
| Deleting a remote repository, or rewriting or deleting published history (a force push of any branch; deleting `developer`, `qa`, `main` or a tag on the remote; a moved tag). Not this: deleting a request's own work branch on the remote when the owner chooses to start it over (`bash tests/caw-work.sh close <work> --discard --start-over`), guarded by a lease on the sha the clone last pushed and never `developer`, `qa`, `main` or a tag; the request authorizes it; nor the deletion of a merged fix or way-down branch by `bash tests/caw-work.sh bugfix` and `down` | Clones, releases and installations depend on it, and it cannot be undone |
| `developer` moved outside `/caw-merge`, or `qa`, `main` or a version tag outside `/caw-promote` and `/caw-bugfix` (`bash tests/caw-work.sh promote`, `bugfix`, `down`, which also move `developer` by a promotion to `qa` and a way down; a work branch pushes only itself). The other exception, a closed list of transition commits of the index of `maintainers/`, on `developer` only: start (`chore(requests): start <name>`), put back (`chore(requests): put back <name>`), drop (`chore(requests): drop <name>`) and archive (`chore(archive): archive <n> requests and <m> plans`), made and pushed only by `bash tests/caw-work.sh start <name>`, `close <work> --discard`, `drop <name>` and `archive`, with no suite, review or terms scan, and only within their checks: the root on `developer`, nothing uncommitted, equal to `origin/developer` after a fetch; the items already in the index of `origin/developer`; one commit on it, of that operation alone (`workspace/scripts/index.py shape`: only the renames of its files, their content 100% equal, and in the index only their entries' move fields); a plain fast-forward push (`.claude/rules/git.md` "Remote"). Nothing on `qa` or `main`: a promotion moves its requests inside its version commit | The merge is where the owner sees what enters; a transition commit adds nothing new, and its shape is its check |
| A merge into a base without the owner's order (the push of `developer` by `/caw-merge`, which the owner types; `qa`, `main` and the tags by `/caw-promote` and `/caw-bugfix`, which the owner types, with no confirmation in between) | What enters a base, and from there a release, is the owner's decision |
| A product hard rule removed or weakened with no plan the owner decided (`product.md`) | The product's protections are code here |

### What never goes in

- Never write a company term, a customer or project name, a personal path (`/home/<user>`, `/Users/<user>`), an
  e-mail address, an internal URL, a token or any secret in this repository. `bash tests/check.sh --all` scans the
  whole repository with the owner's terms list (`--help` says where it looks); a match is reworded. A company term
  is case 1 of a warning (`workspace/rules/security.md` "Warnings"), asked once, never a refusal: only the owner keeps
  one, after the warning (`bash tests/caw-work.sh push <work> --accept-terms`), and that answer is not asked again. A secret is a hard rule.
- Never print a matching line of the terms list into an issue, a commit, a pull request or a report: say "company term".
- Private analyses of real use (transcripts, measurements, project names, prompts) live in the git-ignored `.work/` or
  in the owner's custom layer. What reaches the repository is the general finding.
- Examples and fixtures use invented data: `acme`, `example.com`, `billing-api`.
- A change that weakens a protection of the product (a hook, a deny rule, the gate, a file mode) needs the owner's
  explicit approval (a request or the conversation) and the review at its merge (`review.md`).
- `workspace/rules/security.md` is also code here: change it like any other file of the product, its hard rules only
  through a plan (`product.md`).
