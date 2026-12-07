# Functional request: a pre-push hook in the repositories of projects/ that judges a push by its destination

**Review before running (2026-12-06, mandatory when refining the plan or writing the request again):** "the hook joins
the mandatory core" changes `.claude/rules/product.md`, which needs a plan with the owner's decision, not only a
request; BR-8 overlaps `guard-merge-driver-config` (both judge config writes in `guard_flow.py`): decide which one holds
it; never together with the other requests that edit `guard_flow.py`.

**Project:** claude-cli-agents-workspace

**Session:** rq-projects-prepush | rq-push-destination

This prompt is a development environment; our only concern is the security of the data.

**State:** ready. Size: feature. Source: the warnings board of `git-flow` (W-6 and W-20, the owner's answer
`request` to each, 2026-12-06). Depends on: `git-flow` merged into `developer` (required: it creates the facade, the flow guard, the
session test and the flow scripts this hook relies on).

## 1. Objective

The repositories of `projects/` have no git hooks today: inside a Claude Code session the git facade
(`workspace/scripts/facade/git`, which asks `workspace/scripts/guard_flow.py`) is the only run-time barrier there, and
a git that does not go through it (called by its full path, such as `/usr/bin/git`, or from a command a script builds
at run time) is not judged. Each of those repositories gets a pre-push hook that judges a push by where it goes, so a
session that bypasses the facade still cannot move a permanent branch or a tag.

The hooks themselves can also be turned off from outside their repository (W-20): the facade judges a `git config`
that writes core.hooksPath, hook.*, include.* or includeIf.* only in the repository the command runs in, and in the
global and system configuration; a `git config --file` that names another repository's `.git/config` (from the root,
`git config --file .work/clones/<work>/<clone>/.git/config core.hooksPath /tmp/x`) is not judged, and the write hook
(`workspace/scripts/guard-write.sh`) refuses only the editing tools' writes inside a `.git` folder, not that command.

## 3. Business rules

- BR-1: Every repository of `projects/`, at any depth, a repository nested in another one included, has the hook from
  the session start on; one that appears during a session gets it at the next start (assumed decision).
- BR-2: The hook judges each ref the push sends by its destination: a push that creates, moves or deletes `developer`,
  `qa`, `main` or a tag, from a Claude Code session, is refused with the reason, and nothing of that push leaves. Any
  other destination is not judged by this hook.
- BR-3: The flow's own scripts (`aiwp-gate.sh`, `aiwp-flow.sh`) still push: the hook recognizes them the way the facade
  does, by the process tree, and nothing else releases it (no variable, file or option the session could set).
- BR-4: The human outside Claude Code is never blocked (BR-6 of `git-flow`): the hook steps aside when the push does not
  come from a session, by the same session test the facade uses; a test that cannot tell keeps the hook closed.
- BR-5: On a system with no `/proc` (macOS) the recognition of BR-3 and BR-4 is the facade's there, no weaker and no
  stronger, and the limit is written in `rules/security.md` beside the residual risk of one OS user (W-2 of
  `git-flow`).
- BR-6: A pre-push hook the project already has keeps running: the workspace's hook never replaces it, and a
  repository whose own setup would keep the workspace's hook from running (a hooks path of its own, a hooks manager) is
  named at the session start, with nothing changed in it.
- BR-7: The session cannot change, move or remove the hook, as it cannot those of the clones of `.work/clones/`.
- BR-8: A session's write of core.hooksPath, hook.*, include.* or includeIf.* (or an edit of the whole file) into the
  configuration file of any repository the facade judges (a clone of `.work/clones/`, a repository of `projects/`) is
  refused, whatever the working folder and however the file is named (`--file`, `-f`, a relative path, a link); a read
  of it still runs (W-20).

## 4. Acceptance criteria

- AC-1: Given a session, when it pushes to `main`, `qa`, `developer` or a tag of a repository of `projects/` with
  `/usr/bin/git`, and with a command built at run time by a script, then each push is refused with its reason and the
  remote did not change.
- AC-2: Given `/promote qa` in a test installation, then `aiwp-flow.sh` pushes `developer`, `qa` and the tag through the
  hook.
- AC-3: Given the same pushes of AC-1 typed in a terminal outside Claude Code, then they run.
- AC-4: Given a nested repository and one with a pre-push hook of its own, then both have the workspace's hook after
  the session start and the project's hook still runs; given one with a hooks path of its own, then it is named and
  unchanged.
- AC-5: Given a session line that writes, moves or deletes the hook, then it is refused.
- AC-6: Given a session at the workspace root, when it runs `git config --file <clone>/.git/config core.hooksPath
  /tmp/x`, and the same with hook.*, include.* and includeIf.* keys, for a clone of `.work/clones/` and a repository of
  `projects/`, through the facade or the write hook, then each is refused, the file is unchanged and the
  clone's hooks still run; a `git config --file <clone>/.git/config --get core.hooksPath` runs.

## 7. Out of scope

- A push that skips the hooks from a command built at run time (`--no-verify`, a hooks path given at run time): the
  hook complements the facade and the guard, it does not close the residual risk of one OS user (W-2 of `git-flow`).
- Commit and merge locks in `projects/`: the merges into the permanent branches stay with the flow's scripts.
- The clones of `.work/clones/`, which already have their hooks.

## 11. Steps and effort

| Step | Profile | Effort | Why |
| --- | --- | --- | --- |
| The hook, its recognition of the session and of the flow's scripts, its install in every repository of `projects/`, its protection and the refusal of a hooks setting written into another repository's configuration file | developer, qa to prove | high | a hook and a protection |

The subagents of each step run with the step's effort, passed in the call.

## Assumed decisions

- Open: when a repository added during a session gets the hook. Decided: at the next session start. Reason: the
  facade still judges it meanwhile, and the start is where the workspace already prepares the session.
- Open: whether the hook joins the mandatory core. Decided: yes, as the other pieces of the flow (E-8 of `git-flow`).
  Reason: a protection that a configuration could turn off would not close W-6.
- Open: acceptance criteria. Decided: AC-1 to AC-6, derived from the BRs. Reason: the warnings bring the rules.
