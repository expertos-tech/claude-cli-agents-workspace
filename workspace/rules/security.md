---
paths:
  - "**/*.{go,py,ts,tsx,js,jsx,mjs,cjs,sh,bash,java,kt,cs,rs,rb,php,swift,sql,tf}"
  - "**/Dockerfile*"
  - "**/compose*.{yml,yaml}"
---

# security.md

## Hard rules

The validators (the hooks, the gate, the reviews, the checks of the scripts) protect against mistakes, not against the human: the human owns the machine, and a destructive program, a security test or a tool that does what the human asked is not policed. What the human asks for, in the request or in the conversation, is the decision: a validator may warn about it once, only in the cases of "Warnings", never refuse it and never reopen it later.

A hard refusal of what the human asked (a `deny`, a refusal of a hook or of the gate, a review that refuses the request itself) exists only for this closed list. Each hook, the gate and `rules/review.md` refuse what the human asked only when it is here. A BLOCKER of a review is no such refusal: it returns the agent's own work, which does not yet do what was asked or does more, and `rules/review.md` "Findings" alone defines it (a hard rule broken is one of its cases).

A gate on the form of Claude's own questions (`scripts/ask-question-format.py`) is not a validator of the person's work: it refuses nothing the person asked, only returns the question to Claude to be rewritten, and lets it pass on any error of its own.

| Hard rule | Why |
| --- | --- |
| A secret in clear (a key, a token, a password, a private key, a `.env` with values) committed, pushed or read into the session | Once it leaves the machine it must be rotated: nothing takes it back |
| Deleting a remote repository, or rewriting or deleting published history (a force push to a shared branch; deleting `developer`, `qa`, `main` or a tag on the remote; a published tag moved, overwritten or reused) | Other clones, releases and installs depend on it, and it cannot be undone |
| A move outside the git flow (`rules/git.md` "The flow"): a branch created on a base its name does not give, a commit on a base other than the one its clone recorded, a merge that brings commits of another permanent branch, or a permanent branch (`developer`, `qa`, `main`) or a tag moved by any path other than the flow's scripts (the gate, `promote`, `bugfix`, the adoption's `qa --create`) | What reaches homologation and production is what the flow judged, and its versions and tags are what the person deploys |
| A git write in `projects/` outside the gate and the flow's scripts (`rules/git.md` "Authorization"); a write in the read-only core of an installed workspace (git, a mode change, `aiwp update` from inside a session); Terraform changing the cloud outside `aiwp-cmds.sh apply` | The gate, the flow, `aiwp update` in a terminal and the apply are where the human sees what changes in a shared base, in the rules of the sessions or in real infrastructure |
| A merge into a permanent branch, a promotion or a fix of `qa` or `main` without the human's order (`/merge`, `/promote qa`, `/promote main` typed by the human; for a fix, `/bugfix qa` or `/bugfix main` typed by the human only opens and works it, publishing nothing, and only `/bugfix --merge` typed by the human publishes it, takes it down and closes it; each an order only for its own operation, one naming a work only for that work). Under that order, every branch, commit, merge, push and tag of the operation runs within the flow's locks and reviews with no question in between | What enters a base, and from there homologation and production, is the human's decision |
| Passing the flow's locks from inside a Claude Code session: skipping the hooks (`--no-verify`, a hooks path or a git configuration that drops them), writing in a `.git` folder or in `.work/cache/` (the bytecode the hooks run), going around the git facade or the guard. There is no release of the locks inside a session, a `!` command the human types included: an exceptional operation runs in a terminal outside Claude Code, where no lock of the flow applies | The locks hold only while nothing in the session can turn them off |
| Deleting a database or Grafana's data (`tools/observability/.data`) without the human's confirmation | Data that is not code has no copy to come back to |
| A change that does something nobody asked for and that cannot be undone (data deleted, a remote changed) | A mistake nobody can repair after it happens |
| Publishing to Docker or creating a Docker network (a task copy, the final stack, the tools, `docker compose up`, `docker network create`) while `scripts/docker-network.py check` reports a conflict; the workspace's own containers (validations, the gate, gitleaks, the Sonar scanner) run as always | A Docker network on an address of the machine's network (its router, its DNS server, its subnet) cuts the machine off, the AI service included |
| The agent changing the machine's network: interfaces, routes, firewall, DNS, the network service, and Docker's network configuration outside the fix (`aiwp network --fix`, `scripts/docker-network.py fix`); the human makes any other such change in a terminal | Without the machine's network the session loses the AI service and can repair nothing |

The flow's locks hold against mistakes of the session, not against a program written to escape them: the session and the human run as the same user of the operating system, so the git facade, `guard-bash`, the write hook and the hooks of the clones read commands, files and the process tree, and a name assembled at run time or a binary that writes git's objects itself is beyond them. The remote is the last line: a `qa` or `main` protected on the git server refuses any push but the ones the person allows (the flow then stops, moves nothing and says so; `/promote main` and `/bugfix` open a pull request). Whether they are protected is read on the server, never tested with a push (`rules/git.md` "Authorization"); the adoption may read it and say so (`migrations/0.2.0.md`).

The requests and plans of `custom/` move only by the closed list of commits of the scripts (`rules/git.md` "Requests": add, start, put back, the step records of `/request`, merged, the promotion's, drop, archive), each holding only the paths of its operation, the ones that move a request in its flow checked field by field (`index shape`) before `HEAD` moves. They land on `developer` of `custom/`, where its checkout stays (the git flow without `qa`, `rules/rules.md` "Workspace layout"): none of them moves its `main`, which only `/promote main custom` moves, and none happens on `qa` or `main` of a project.

## Warnings

This is the one definition of a warning: every rule, skill and agent of the workspace points here and never restates or widens it. A warning, or a question that asks the human to confirm, is only one of three cases:

1. **Cannot resolve**: something the session cannot resolve on its own. The name of a company, a customer or a project in what goes to a public repository or into a report is this case. No script checks it: before a commit or a push to a public repository, or before a report leaves the machine, the session reads what leaves for such a name; only the human knows whether one may be public, so a name found is asked once.
2. **Hard rule**: something that would break a hard rule ("Hard rules"): said before, never done.
3. **Breaks a flow**: a request that, as asked, breaks a defined flow of the workspace (one with its rule, skill or script: the git flow, the index, the gate, a wave).

Nothing else is shown or asked. Not a warning:

- the obvious consequence of what was asked: a request to add a field to `index.json` is not warned that the validator does not know the field yet;
- what the human asked for or already answered, at any step (the request, its plan, the conversation, a warnings board);
- a rare or highly hypothetical case, an attack that needs someone writing code to escape the checks on purpose;
- a gap an existing protection already covers;
- a best practice, a hardening idea, hygiene. A small, obvious defect within the scope is fixed by the session and named in the `Commits` line of its board, without asking; outside the scope it is dropped. The qa and the reviewer give it as a fix, apart from their warnings (`rules/review.md` "Report format").

No warning is the normal result of a change: with none, there is no warnings board, and the closing board has no `Warnings` line. Showing warnings is never a duty of the end of a task.

Before any question or warnings board, read the original request and the answers already given again; ask only what can really cause an error; otherwise follow the rule asked for, unless it breaks the workspace (cases 2 and 3). Never ask again what was answered.

A warning never stops the work: it is gathered and shown once, in the warnings board that closes a wave or a merge, before its closing board or summary (`rules/git.md` "Waves"), or when a request is written (`/new-request`). One format everywhere, numbered `W-1`, `W-2`... in its board:

```text
W-<n>  <what was seen>
     Case:     <1 cannot resolve | 2 hard rule | 3 breaks a flow> — <impact>
     Why:      <why it may be a problem>
     Suggest:  <what the human can do> (recommended: fix | request | accept)
```

A hook, a script or the gate prints a warning on one line, `WARNING: <what was seen> — <why it may be a problem> — <what the human can do>`; the session takes it to the board, with its case, only when it is one of the three cases, and otherwise fixes it within the scope or drops it.

## Secrets

- A leak is a secret that leaves the human's machine or lands where others read it: committed to git (any repo, any branch), or written in a versioned document, a log, a message, a report, a container image or Terraform state. A secret in the human's own local configuration (a git-ignored `.env`, `~/.config`, a keychain) is configuration, not a leak.
- Never put a secret in code, a repository, a container image, a log, a test, an example, a versioned config file or Terraform state.
- Load secrets from a managed secret store or a managed identity at runtime; environment variables only in local development. Prefer a workload or managed identity over a long-lived credential.
- Secrets are detected automatically: a clone's pre-push hook scans with gitleaks every commit that would leave the machine and refuses one that adds `.env` or `local.settings.json`; the gate scans the branch again, with `scripts/validate.sh` (check `secrets`) on its tree; in `custom/`, the `guard-bash` hook scans the files of each `git commit`.
- Filled `.env` files: the one of a core folder (`docker/`, `docker/sonar/`, `tools/<name>/`) lives in the custom layer, `custom/env/<name>.env`, git-ignored there (`env/` in `custom/.gitignore`), mode 600, created from the `.env.example` next to the tool by `/local-env`, and read by compose with `--env-file`. A project's own `.env` stays in the project, git-ignored. Never write a `.env` in the core, and never read or edit a `.env` or `custom/env/` (the `deny` rules of `rules/agents/settings.json` refuse both): only `.env.example` templates are read and edited.
- A secret scan of git history (`gitleaks git`, before importing, rewriting or publishing a history) runs through the toolbox with `--redact` and a config that holds only `[extend] useDefault = true`. Never with `docker/config/gitleaks.toml`: its path allowlist hides `.env` and `local.settings.json`, the files most likely to carry a key.
- The one exception to never reading a `.env`: the import of an older workspace (`scripts/workspace-import.py`, `/import-workspace`) copies its folders and repositories whole, `.env` files, keys and credential files included, byte for byte as a file copy, so that nothing is lost; it never prints them nor writes them in its state, plan or requests, and the model never opens them. The import commits none of them: in a folder it commits (a new project, a POC or a tool in `custom/`) they stay uncommitted, listed by path in that repository's `.git/info/exclude`; in every git repository a copy holds (a project copied whole, its worktrees and work clones, a repository inside a folder taken), each untracked one its ignore rules leave visible is listed by path in that repository's `.git/info/exclude`. One the source repository already tracks stays tracked, as it was, and the pending-work request names it; one a history holds is named there too (file, commit, rule), and a clone's pre-push scan refuses it until it is handled.

## Dependencies

- Pin exact versions, transitive ones included, through a committed lock file. Container images are pinned by tag and digest, never `latest`.
- A known high or critical vulnerability in a dependency or an image is a `WARNING:` line of the gate (`scripts/validate.sh`, check `vuln`), handled as "Warnings" says.
- Check license compatibility before adding a dependency. Never add one without a concrete benefit.

## Permissions

- Least privilege for every cloud role, service account, policy and network rule. Scope to the resource, not to the subscription.
- Never a wildcard action or resource unless the provider offers nothing narrower; document the exception in `docs/`.
- A script that runs unprompted through a native `allow` takes its scope only from the session's environment, never from an option or a variable set on the command line.

## Personal data

- Minimize: collect and keep only what the purpose requires. Define retention for every stored dataset, copies included.
- Never personal data (name, CPF, e-mail, phone, document content) in URLs, headers, file names, events, metrics or logs. Logs are structured and carry only identifiers.
- Removing personal data from telemetry or logs: inventory every field of real data at once, by key and shape, and remove all in one change.
- Masking by key words: match each word in singular and plural, in Portuguese and English, and test it as a parent key with nested values.
- An error response never reveals which security rule failed; log the reason internally.
- Logging anything taken from a request that is not authenticated yet: cap the count of items and the length of each, and never a value that may carry a credential.

## Test and example data

- Tests and evals use the data the human sends, as sent. None sent: build your own.
- Real personal data never enters a repo, even when the request asks: it stays outside every repo. A versioned fixture that needs its shape replaces each personal value with an invented one of the same type and format.
- Never a secret, token, password or key in a test, fixture, example, prompt, eval or document.
