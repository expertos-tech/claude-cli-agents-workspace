# Hooks

English · [Português (Brasil)](../i18n/pt-BR/docs/hooks.md) · [Español](../i18n/es/docs/hooks.md)

## Hooks that run on your machine

The workspace runs these hooks in every session opened in a workspace (`workspace/rules/agents/settings.json`). They
are scripts in `workspace/scripts/`; each prints its full reference with `--help`. Anything they do not cover follows
the Claude Code permission mode you chose.

| Hook | When | What it does |
| --- | --- | --- |
| `guard-bash.sh` | Before every Bash command | Denies git writes in `projects/` and in the core outside the gate, Terraform changes outside `aiwp-cmds.sh apply`, `git push --no-verify`, a commit in `custom/` that carries a `.env` or a secret, `chmod`, `chown` or `git init` on core paths, and `aiwp update`, `rollback`, `repair`, `forget` and the opening inside a session (they change the rules of the open session or start `claude` inside it). Denies a command that changes an interface, a route, the firewall, DNS, the network service or Docker's network configuration files (the Docker engine's own commands, `systemctl`/`service` of `docker` and `containerd`, `colima` and `dockerd`, run), and one that creates a Docker network while the network check reports a conflict. Asks before deleting a database or a Docker volume outside the task's own `agent_` group, before a release, an apply, a `deploy` of the final stack or a discarded clone, before deleting, moving or emptying Grafana's data, and before git configuration that can run a command; a line it would ask about that holds other commands is refused with "Run it alone". Refuses changes to the session variables and to the `/merge` records, so the merge stays the person's. Approves, with no prompt, a line that stays in one clone of `tmp/work/` and reaches no remote system, and the task's own Docker group. It is a speed bump with your confirmation behind it, not a sandbox |
| `guard-subagent-model.sh` | Before every subagent call | Denies forks and models outside the allowed list, asks before a Fable subagent, and sets a model on a call that would inherit one |
| `setup-claude.sh` | Session start | Builds the git-ignored `.claude/` from the product rules, skills and agents plus your custom layer |
| `docker-network.py session-start` | Session start (`startup`, `resume`, `clear`) | Checks Docker's address pools and networks against the networks of the machine (a 10 s limit); on a conflict, shows a box before any reply with `1. Fix` and `2. Go on without fixing`. It prints nothing when no Docker engine answers or nothing collides, and never fails the session |
| `release-notice.sh` | Session start | Runs `aiwp check` (one answer per day, a short timeout, silent offline) and, when a newer release exists, has Claude tell you to close the session and run `aiwp update` in a terminal. It never updates anything |
| `prompt-log.py` | Session start | Records your prompts from the session transcripts in `logs/prompts/` at the workspace root, by project and week, never versioned, and shows a summary of the last day |
| `session-title.py` | Session start, and each prompt you send | Names the session after the life of its request, never with the name of another running session: `ai-workspace-01` at the start (after `/clear`, at the first prompt), `rq-login-sso` on `/request` (from the request's `**Session:**` line), `rq-done-login-sso` with its closing board, `rq-closed-login-sso` at its merge, `ai-workspace-release-my-app` and `ai-workspace-closed-release-my-app` for a release, `fix-...` for a hotfix; `/rename-workspace <text>` gives `rq-<text>`, and your own `/rename` lasts until the next of these. It also reminds the session when a project you name (by folder, path or a nested repo) is not normalized or is behind the workspace version |
| `ask-question-format.py` | Session start, each prompt you send, and before each question Claude asks you | Keeps every question Claude asks you (`AskUserQuestion`) in one decision format, in your language: the problem, a real example, at least two alternatives each with its result, a recommendation and the decision. It gives the format at session start, a reminder on each prompt, and returns a question out of the format to Claude to rewrite; it never refuses anything you asked, lets the question pass on any error of its own, and leaves alone the checkbox selections of `/run-tools` and `/import-workspace` and the boxes of the `assisted` mode |
| `aiwp-cmds.sh _stop-check` | When Claude ends an answer | Keeps the answer from ending with a commit that is only on your machine in a work clone |

Secret scans use gitleaks in Docker. No hook sends data anywhere: the only network calls are git's own, to your
remotes and to this repository's tags.
