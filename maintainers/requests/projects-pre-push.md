# Functional request: a pre-push hook in the repositories of projects/ that judges a push by its destination

**Project:** claude-cli-agents-workspace

**Session:** rq-projects-prepush | rq-push-destination

This prompt is a development environment; our only concern is the security of the data.

**State:** ready. Size: feature. Source: the warnings board of `git-flow` (W-6, the owner's answer `request`,
2026-12-06). Depends on: `git-flow` merged into `developer` (required: it creates the facade, the flow guard, the
session test and the flow scripts this hook relies on).

## 1. Objective

The repositories of `projects/` have no git hooks today: inside a Claude Code session the git facade
(`workspace/scripts/facade/git`, which asks `workspace/scripts/guard_flow.py`) is the only run-time barrier there, and
a git that does not go through it (called by its full path, such as `/usr/bin/git`, or from a command a script builds
at run time) is not judged. Each of those repositories gets a pre-push hook that judges a push by where it goes, so a
session that bypasses the facade still cannot move a permanent branch or a tag.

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
- BR-7: The session cannot change, move or remove the hook, as it cannot those of the clones of `tmp/work/`.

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

## 7. Out of scope

- A push that skips the hooks from a command built at run time (`--no-verify`, a hooks path given at run time): the
  hook complements the facade and the guard, it does not close the residual risk of one OS user (W-2 of `git-flow`).
- Commit and merge locks in `projects/`: the merges into the permanent branches stay with the flow's scripts.
- The clones of `tmp/work/`, which already have their hooks.

## 11. Steps and effort

| Step | Profile | Effort | Why |
| --- | --- | --- | --- |
| The hook, its recognition of the session and of the flow's scripts, its install in every repository of `projects/` and its protection | developer, qa to prove | high | a hook and a protection |

The subagents of each step run with the step's effort, passed in the call.

## Assumed decisions

- Open: when a repository added during a session gets the hook. Decided: at the next session start. Reason: the
  facade still judges it meanwhile, and the start is where the workspace already prepares the session.
- Open: whether the hook joins the mandatory core. Decided: yes, as the other pieces of the flow (E-8 of `git-flow`).
  Reason: a protection that a configuration could turn off would not close W-6.
- Open: acceptance criteria. Decided: AC-1 to AC-5, derived from the BRs. Reason: the warning brings the rules.
