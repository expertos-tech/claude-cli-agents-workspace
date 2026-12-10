---
name: caw-docker-deploy
description: "Update the local tools group (claude-cli-agents-tools) from developer or main of this repository, with the replaced images tagged for rollback and no volume deleted; the tools' configuration comes from the installed workspace. Use only when the owner asks."
argument-hint: "[developer|main]"
disable-model-invocation: true
model: claude-opus-5-5
effort: medium
---

@workspace/rules/skills/docker-deploy/SKILL.md

Read that file in full and follow it as the procedure, with the sections below over it: they win where they differ.

---

## Ignore from the product skill

- `<repo>` and `projects/`: here the final stack is the tools group, `claude-cli-agents-tools`, of `workspace/tools/`.
- `bash scripts/aiwp-cmds.sh deploy` and `rollback`: here `run-tools.sh`, below.
- Step 4's answer 2 for `deploy`, the `playground` run without Docker: here answer 2 publishes nothing ("CAW rules");
  the exit 3 of `rollback`: there is no rollback command here (Mapping).

## Mapping

| Product | Here |
| --- | --- |
| `projects/<repo>` on `developer` | the root of this repository, on `developer` with no change (`git status` clean) |
| a temporary checkout of `main` | `git worktree add --detach .work/deploy-main origin/main` after `git fetch -q origin`, removed afterwards (`git worktree remove .work/deploy-main`) |
| `bash scripts/aiwp-cmds.sh deploy <repo> <branch>` | `bash workspace/scripts/run-tools.sh up <tool>...` from that tree, with `AIWP_CUSTOM_DIR` set to the `custom/` of the installed workspace that holds the tools' configuration (default `$HOME/Development/ai-workspace/custom`) |
| `bash scripts/aiwp-cmds.sh rollback <repo>`, the rollback command of the reply | none here: `run-tools.sh` has no rollback command (its `--help`); the reply names the `<name>:rollback-latest` and `<name>:rollback-<yyyymmdd-hhmmss>` tags `up` wrote, for the owner |

## CAW rules

- First, before anything else: `python3 -I workspace/scripts/docker-network.py guard --point caw-docker-deploy`.
  Exit 3: box C and its two answers as the product's step 4 says: 1,
  `python3 -I workspace/scripts/docker-network.py fix`, then the guard again; 2: nothing is published now.
- The tools to update: the ones `run-tools.sh status` shows `up`; the owner may name others.
- `run-tools.sh up` tags the replaced images for rollback and never removes a volume; never run `docker compose` on
  the tools by hand and never delete a volume here.
- The configuration is read, never copied into this repository: no file of the installed workspace's `custom/` is
  printed or committed (`.claude/rules/security.md`).
