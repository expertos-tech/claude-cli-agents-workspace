# Functional request: session names that follow the life of a request

**Project:** claude-cli-agents-workspace

This is a development environment; the only concern is data security.

**State:** ready. **Where it runs:** a work clone of this repository; it changes the product
(`workspace/scripts/session-title.py` and its test, the rename, `workspace/rules/agents/settings.json`, the skills
`request`, `merge`, `new-request` and a new `rename-workspace`, `workspace/templates/request.md`, the scripts README,
`docs/hooks.md`, `workspace/CHANGELOG.md`). Design: `maintainers/plans/session-names.md`. Source: the owner,
2026-11-19: the older workspace named its sessions and the import brought no such rule. After
`requests/draft-prompt.md` (same files).

## 1. Objective

The list of sessions shows which session runs which request and where that request is: started, done, merged; and
which one runs the release. A session that runs no request has a numbered name. Only the life of a request and the
release rename a session; Claude Code's `/rename` stays Claude Code's.

## 3. Business rules

- BR-1: a new session (`startup`, `fork`) is named `ai-workspace-NN` at once; a session after `/clear` gets the same
  kind of name at its first prompt; `resume` and `compact` keep the name.
- BR-2: `/request <file>` names the session `rq-<two-words>` with the first of the two suggestions of the request's
  session line that no running session holds, else the second; both held: no rename, the session says so and asks
  for a new name, which becomes `rq-<name>`. The choice is made once, when the name is first given: a session that
  already holds one of the two suggestions keeps it for the life of the request, even when the first one is free
  again (the owner, 2026-12-05, W-5 of the merge's board).
- BR-3: the `/request` skill renames the session to `rq-done-<two-words>` with the closing board; the `/merge` skill
  into `developer`, to `rq-closed-<two-words>`, with the words its request used. The board stays the last thing of
  the reply.
- BR-4: `/merge --main <project>` names the session `ai-workspace-release-<project>` when it starts and
  `ai-workspace-closed-release-<project>` when it ends. Two merges on one repository at once: `merge-queue.md`.
- BR-4a: an end name (`rq-done-`, `rq-closed-`, `ai-workspace-closed-release-`) held by a finished session still
  open: before the rename, the session asks (1) "I closed the session" (recommended) or (2) the suffix `02`; (1) with
  that session still open is asked once more, then `-02`.
- BR-4b: `/merge --hotfix` names the session as a request does, with `fix-` in place of `rq-`: `fix-<two-words>`
  when it starts, `fix-done-<two-words>` with its closing board, `fix-closed-<two-words>` at its end; the words come
  from the request the person names, else from the description.
- BR-5: a name the workspace gives is never the name of another running session.
- BR-6: `/rename` of Claude Code has no rule of the workspace; the next rename of the workspace applies over it.
- BR-7: `/rename-workspace <text>` names the session `rq-<text normalized>`, with `-02`, `-03`... when a running
  session holds it, opens nothing, and ends with the message of the plan; asked for a branch, the session opens a clone
  with the branch `<type>/<name>`, the same words as the session.
- BR-8: `/new-request` writes the session line with two suggestions; a request with no such line takes its two words
  from its file name.
- BR-9: the hook tells the model the name at each rename, and never blocks a prompt: any failure leaves the name as
  it is.

## 4. Acceptance criteria

- AC-1: Given a new session, when it starts, then its name is `ai-workspace-NN`, an `NN` no running session holds.
- AC-2: Given a named session, when the person runs `/clear` and sends a prompt, then the new session is
  `ai-workspace-NN` and does not keep the name of the one before.
- AC-3: Given a request whose first suggestion a running session holds, when `/request` runs it, then the session gets
  the second; given both held, then the name stays and the session asks for a new one.
- AC-4: Given `/request` showing its closing board, then the session is `rq-done-<two-words>` at the latest at the next
  prompt, and the board is the last thing of the reply.
- AC-5: Given `/merge` into `developer` from a session that did not run the request, when it ends, then the session is
  `rq-closed-<two-words>` with the words of that request.
- AC-6: Given `/merge --main billing-api`, then the session is `ai-workspace-release-billing-api` while it runs and
  `ai-workspace-closed-release-billing-api` at its end; given an open session already named
  `ai-workspace-closed-release-billing-api`, then the two options of BR-4a come first.
- AC-7: Given `/rename-workspace Ajuste do Login SSO` and a running session named `rq-ajuste-do-login-sso`, then the
  session is `rq-ajuste-do-login-sso-02`, nothing is opened, and the message offers the branch with that name.
- AC-8: Given a title set with `/rename` during a request, when the closing board is shown, then the session is
  `rq-done-<two-words>`.

## 7. Out of scope

- A name by activity, `-done-` checks of open work, a session board, reviewer and architect sessions.
- The parent session name in subagent labels (`workflow-agent-session-name.md`).
- The maintenance sessions at this root.

## 11. Steps and effort

| Step | Effort | Why |
| --- | --- | --- |
| 1. The hook, the rename, the skills and the request's session line, with `/caw-test-install` | high | a hook of the mandatory core |

The subagents of each step run with the step's effort, passed in the call.

## Execution — 2026-12-05, merged into developer

- **Done:** step 1: `session-title.py` also registered on `SessionStart` (`startup|resume|fork|clear|compact`), with
  a state per session id in `.history/session-names/<id>.json` and the running names from Claude Code's registry plus
  the recent state; the new `scripts/session-rename.py` (`done`, `closed [--request <file>]`, `text`, `--suffix`;
  exit 3 when another running session holds the name) records the rename the skills ask for, applied at the hook's
  next firing; a core allow rule for it in `setup-claude.sh` (b21c2d5). The skills `request`, `merge`, `new-request`
  and the new `rename-workspace`, the `**Session:** rq-<a>-<b> | rq-<c>-<d>` line of `templates/request.md` and
  `rules/request-writing.md` (5df563b); docs (9d7a7bb); the `caw-` layers skip the product renames (7f24e83); the
  dependency recorded in `git-flow` (ca9fcf4); changelogs (51f9af3, 27954dc). The merge's qa found two BLOCKERs,
  fixed in 5bb18ea: after `/clear` the first prompt gave back the same number (Claude Code's registry is one file per
  pid with its `sessionId` rewritten in place; the test registry now mirrors it), and a name given when both
  suggestions were held was lost at `closed --request`. The merge's board, fixed in 47d93e3: `session-rename.py` has
  no `--root` (it writes only `.history/session-names/` of its own workspace); a suffix a name takes stays in every
  next name; `text` keeps the earlier request only when both suggestions were held; `/merge` and `/request` share one
  parser of the typed and the expanded slash-command forms.
- **Decisions:** the rename is a sibling script, not a mode of `session-title.py`, which `guard-bash` keeps out of
  reach because it writes the merge orders; the hook loads it lazily, so its failure loses only the naming. The
  second suggestion taken from a file name or a hotfix description is its first three words. `fix-done-` is applied
  at hotfix step 8 (the owner's OK), the hotfix having no closing board. `rq-done-` is applied at every closing board;
  a `/request` that resumes the request goes back to `rq-<words>`. A session keeps the suggestion it was given for the
  life of the request (BR-2, reworded by the owner on 2026-12-05). A name with a suffix that finds its end name held
  again takes a second suffix (`...-02-02`). The adaptation of the names to `/promote` and `/bugfix` belongs to
  `git-flow` (the owner, 2026-12-04).
- **Deviations:** none beyond the decisions above.
- **Done when:** AC-1 to AC-8 by the scenarios of `test_session_title.py` and `test_session_rename.py` (73 tests),
  AC-4 and AC-7 in their script part (the board as the last thing of the reply, the message and "opens nothing" are
  skill text). In real headless sessions of a test installation: startup → `ai-workspace-01`, `/request` →
  `rq-billing-totals`, `session-rename.py done` → `rq-done-billing-totals` at the next prompt, a fork
  (`--fork-session`) → a new number, two sessions started together → `ai-workspace-02` and `ai-workspace-03`; the
  registry `~/.claude/sessions` lists interactive sessions with their title in `name`. AC-2 (`/clear`) only by its
  scenarios: no interactive session could be driven (no tmux or expect), and no driver was built for it, as the owner
  decided.
- **Checks:** `bash tests/check.sh --base origin/developer --i18n-pending`: pass (repo-terms skipped: no terms list);
  `bash tests/test-install.sh`: all PASS; the Python suites of `workspace/scripts/tests` (728 tests), `setup-claude`,
  `guard-bash` and `aiwp-gate` suites: pass.
- **Warnings:** the stage's board: W-1 (a core allow rule for `scripts/session-rename.py`) accept, its reach judged by
  the merge review; W-2 (`/clear`, fork and the registry not proven in real sessions) fix: fork and simultaneous
  sessions proven in real headless sessions, `/clear` not (no interactive driver); W-3 (the interpretations above)
  accept; W-4 (a session open during an update is numbered at its next prompt, over a `/rename` title) accept; W-5
  (`rules/request-writing.md` changed) accept, the owner updates the instructions of the separate project that writes
  requests. The merge's board: W-1 (the allow rule reached any folder through `--root`) fix in 47d93e3; W-2 (`done`
  dropped a `-02` suffix) fix in 47d93e3; W-3 (`text` kept an earlier request) fix in 47d93e3; W-4 (`/request` only
  as typed) fix in 47d93e3; W-5 (a session keeps the second suggestion when the first is free) accept, BR-2 reworded;
  W-6 (this block was stale) fix: this block.
- **Left:** nothing.
