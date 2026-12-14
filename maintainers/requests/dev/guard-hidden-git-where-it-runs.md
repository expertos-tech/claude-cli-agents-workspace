# Guard: a hidden git command asks only where the facade does not hold the flow

**Session:** rq-guard-hidden | rq-hidden-git

This prompt is a development environment; our only concern is the security of the data.

Target: `both` (product first: `workspace/scripts/guard-bash.py` and `guard_flow.py`, tested first; the maintenance's
root guard `tests/caw-guard.py` calls the product's rule). Rules specific to the maintenance: none (the owner,
2026-12-14). A loose request of `/caw-request`, written here by `/caw-merge`.

## Requested

The owner's words (pt-BR, summarized in English):

- The Bash guard asks before it looks at where the command runs. In `tests/caw-guard.py` `git_verdict` (around line
  181) the check `if parts['hidden']: return 'ask', HIDDEN_REASON` comes before `repo_kind`, so any `GIT_EDITOR=` or
  `git -c alias...` asks for confirmation in any folder: the worktrees of `scripts/tmp/worktrees/` and the folders
  `.work/clones/<work>/` included, where no other rule of the guard acts.
- For a git with no such variable in those folders, `repo_kind` gives `other` or `clone`, and the guard lets it pass or
  hands it to the flow guard.
- The same rule should hold for the variable: in the work folders and in `tmp/`, the guard lets it pass and leaves the
  facade (`tests/facade/git`, first on the session's PATH; the product's `scripts/facade/git`) to hold the locks of the
  flow. The question stays only for the root (core).
- "It should use the facade, which lets it pass in the work and tmp folders."
- Added by the owner (2026-12-14): "Inside a work branch or in ./tmp the git facade should approve anything, it is part
  of the agent's work, as long as it is not on the official branches developer, qa and main, and it is on the branches
  the request itself created. Analyze, check where to fix, and implement." So in a work clone (`.work/clones/<work>/...`)
  and in any repository under the root's `tmp/` (`scripts/tmp/worktrees/` too) a hidden git never asks on the line; the
  only locks left there are the moves of `developer`, `qa`, `main` and the tags, and work on a branch other than the
  clone's own (held at run time by the clone's hooks and the facade). The root core keeps the question. The reason of
  the question names what was found (the variable, the `-c` key or the option).

The real case that asked:

```text
cd <root>/scripts/tmp/worktrees/workbranch-profile-caller && git add ... && GIT_EDITOR=true git rebase --continue ...
Confirm before running: git -c defines an alias or changes the hooks folder on the line itself, which can hide another command.
```

`GIT_EDITOR=true` only makes `rebase --continue` accept the message with no editor. The reason shown is misleading:
it names `git -c`, while the line held the variable `GIT_EDITOR`.

Found while reading the code (2026-12-14):

- The product has the same order: `workspace/scripts/guard-bash.py` `git_verdict` (around line 890) returns the ask on
  `parts['hidden']` before anything else, and its caller skips `flow_verdict` and `commit_decision` when `hidden`.
- At run time `guard_flow.py` `facade_verdict` already refuses a hooked command whose `core.hooksPath` comes from the
  line, the environment or a file it names, and, in a work clone and in `projects/`, a move of a permanent branch or a
  tag.
- Tests: `workspace/scripts/tests/test_guard_bash.py`, `test_guard_flow.py`; `tests/test-caw-guard.sh`.

## Business rules and acceptance criteria

Terms. A **hidden git**: a git command line where `git_parts` finds a variable of `HIDDEN_ENV` or a `GIT_CONFIG_KEY_*`
among the line's own assignments, a `-c` key of `HIDDEN_CONFIG`, `--config-env`, `--exec-path`, or `--upload-pack`,
`--receive-pack` or `--exec` (the lists stay as they are). Its **plain form**: the same line without what made it
hidden. The **kinds** are those of `repo_kind` and `path_kind` (`core`, `projects`, `clone`, `custom`, `other`, no
repository, `unknown`); at the maintenance's root the `core` is the root repository (`main_root`).

### Business rules

- BR-1: One rule, the product's. `workspace/scripts/guard-bash.py` holds the whole rule (what is hidden, where it asks,
  the reason); `tests/caw-guard.py` calls it and keeps no constant, order or check of its own for a hidden git (its
  `HIDDEN_REASON` and its own `parts['hidden']` checks go). With the same input both give the same decision and reason,
  but where the maintenance's paths make the kind differ (its root is the core, with `developer` free).
- BR-2: The plain verdicts first. A hidden git gets every verdict its plain form gets, in the same order, and a deny of
  them wins over any question: hooks skipped (`skips_hooks`, anywhere); a write to the core or to a repository of
  `projects/`, and the local targets of push, fetch, clone, init, config `--file` and worktree (`git_verdict`, product);
  the flow guard in a clone (`flow_verdict`, which today is skipped for a hidden git); the commit decision of `custom/`
  (`commit_decision`, today skipped too); at the maintenance's root, the flow guard with `developer` free. Lock held by:
  the line guard. This strengthens today's behavior, where a hidden `git commit --no-verify` or a hidden write to the
  core only asked.
- BR-3: Where the question stays. After BR-2, a hidden git that no verdict refused asks only where the facade does not
  hold what the line guard holds there:
  - the core (owner's decision): the product's line guard refuses every write there and the facade does not judge it;
    at the maintenance's root the facade holds only `qa`, `main` and the tags, while a hidden command can run anything.
    A hidden read asks too: in the maintenance this is new (today `git_reads` lets a hidden read pass before the check).
  - a repository of `projects/`: the line guard refuses every write there; the facade holds only the permanent branches
    and the tags.
  - `custom/`: the line guard's scan of each commit is the custom layer's only secret scan
    (`workspace/rules/security.md` "Secrets"); the facade does not judge `custom/`.
  - a repository it cannot tell (`unknown`: no folder, a `$` in the folder, `-C`, `--git-dir` or `--work-tree`): it may
    be the core.
  - git run on another machine, container or user (`ssh`, `docker exec`...: `entry['remote']`): no facade runs there.
- BR-4: Where it no longer asks. In a work clone (`.work/clones/<work>/<clone>`, a linked worktree of it and the flow
  lab inside it, kind `clone`), in a repository under the root's `tmp/` and in any other repository (kind `other`:
  `scripts/tmp/worktrees/` of the maintenance), and in a folder with no repository, a hidden git that BR-2 did not
  refuse is silent: no question. The locks left there, and where each is held:
  - a move of a permanent branch (`developer`, `qa`, `main`, `master`) or a tag, in a clone: the line guard
    (`flow_verdict`, BR-2), the facade at run time (`facade_verdict`), the clone's pre-push hook (refuses a permanent
    branch and a tag);
  - work on a branch other than the clone's own: the clone's pre-commit hook (a commit only on its own branch,
    `aiwp.branch` / `caw.branch` read with `--local`, which no `-c` changes); the product's pre-push lets only that branch
    leave, the maintenance's refuses the permanent branches, the tags and any ref outside `refs/heads/`;
  - the hooks taken away: the line guard (`skips_hooks`, BR-5, the writes of `.git/hooks/` and `.git/config` of a clone
    by `protection_verdict`), the facade (`core.hooksPath` from the line, the environment or the file
    `GIT_CONFIG_GLOBAL` / `GIT_CONFIG_SYSTEM` names, on a hooked command), the write guard (a path inside `.git`).
  - A repository under `tmp/` or of kind `other` has no lock of the flow for a plain git today (the facade passes it;
    the line guard holds only `skips_hooks` and the local targets), and a hidden git gets the same: its `developer`,
    `qa` and `main` are not the official ones (test installations, rehearsals).
- BR-5: The hooks lock on the line, anywhere. A hooked command (`commit`, `push`, `merge`, `pull`, `rebase`,
  `cherry-pick`, `revert`, `am`) whose `core.hooksPath` comes from the line (`-c`, `--config-env`,
  `GIT_CONFIG_KEY_<n>`, `GIT_CONFIG_PARAMETERS` among the line's assignments) is denied by the line guard in every kind,
  with the facade's reason (`guard_flow.HOOKS_REASON`), read with the flow guard's own readers (`split_global`,
  `environment_keys`). Why: the line asked on it everywhere; with no question in a clone, the facade alone would refuse
  it at run time; the deny keeps the line as strong as before and as the facade.
- BR-6: An alias the line defines. An alias given by the command (`-c alias.<name>`, `--config-env alias.<name>`,
  `GIT_CONFIG_KEY_<n>` / `GIT_CONFIG_VALUE_<n>`, `GIT_CONFIG_PARAMETERS`) wins over the repository's alias of that name,
  as it does in git, in the flow guard's verdict, on the line and in the facade (`GitReader.alias` reads the line's
  first): a git expansion is followed and judged; a shell alias (`!...`) is refused in a clone and in `projects/`, as a
  shell alias of the repository is (`SHELL_ALIAS_REASON`); one whose value cannot be read (`--config-env` naming a
  variable the line does not set, a `$`) is refused there as an alias that cannot be read. Why: today both readers
  judge the repository's alias of that name, or refuse the name as unjudged, so
  `git -c alias.st='push origin HEAD:qa' st` over a repository alias `st = status` is judged as `status`; once the
  question is gone, the verdict must judge what runs.
- BR-9: The reason names what was found. The question of BR-3 names each finding once, in the order of the line, the
  assignments first: `the variable GIT_EDITOR`, `git -c alias.st`, `git --config-env core.pager`, `git --exec-path`,
  `the option --upload-pack`, `the variable GIT_CONFIG_KEY_0`; then `can run a command the line does not show`. Never a
  value: it may hold a secret (a credential helper, a URL with a token). `git_parts` returns the findings (an empty
  list when none, so `hidden` stays a truth value for its callers). The facade's reasons do not change.
- BR-10: No contradicting text, same step. What says where a hidden git asks is updated with the code: the help of
  `workspace/scripts/guard-bash.sh` (its row `ask git configuration on the line that can run a command`), the
  docstrings of `guard-bash.py` (`git_parts`, `git_verdict`, `decide`), of `guard_flow.py` (BR-6) and of
  `tests/caw-guard.py` ("Asks ... for a git -c that can hide a command"). Tests: the product's first
  (`workspace/scripts/tests/test_guard_bash.py`, `test_guard_flow.py`), then the maintenance's (`tests/test-caw-guard.sh`);
  the existing cases that expect a question in a clone or with no repository change to the new decision.

### Acceptance criteria

- AC-1 (the real case, BR-4): given a repository under the root's `scripts/tmp/worktrees/` with a linked worktree (a
  fixture of `tests/test-caw-guard.sh`), when the root guard judges
  `cd <it> && git add a && GIT_EDITOR=true git rebase --continue`, then it is silent; and the product's `verdict` of
  `GIT_EDITOR=true git rebase --continue` in a repository under `tmp/` of the workspace returns `None`.
- AC-2 (BR-4): in `CLONE` (product) and `$C` (maintenance), each of `GIT_EDITOR=true git rebase --continue`,
  `git -c core.pager=less log`, `GIT_SSH_COMMAND='ssh -i k' git fetch`, `git fetch --upload-pack=git-upload-pack origin`,
  `git --exec-path=/x status`, `git -c include.path=x status` is never asked; in `NO_REPO` the same.
- AC-3 (BR-2): in a clone, `GIT_EDITOR=true git push origin HEAD:qa`, `git -c core.pager=less tag v9.9.9`,
  `GIT_EDITOR=true git commit --no-verify -m x` and `GIT_EDITOR=true git config aiwp.base qa` (`caw.base` in the
  maintenance) are denied, each with the reason its plain form gets.
- AC-4 (BR-2, product): `GIT_EDITOR=true git commit -m x` in `ROOT` and in `PROJECT` is denied with the gate's reason
  (today asked); in `CUSTOM`, with a `.env` staged, it is denied by the commit decision.
- AC-5 (BR-5): `git -c core.hooksPath=/dev/null commit -m x`, `git --config-env=core.hooksPath=H push`, and
  `GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.hooksPath GIT_CONFIG_VALUE_0=/dev/null git merge x` are denied in `CLONE`,
  `NO_REPO`, a repository under `tmp/` and `ROOT`, the reason the facade's `HOOKS_REASON`; `git -c core.hooksPath=x status`
  is not denied (in a clone silent, in `ROOT` asked).
- AC-6 (BR-6): in a clone whose repository has `alias.st = status`, `git -c alias.st='push origin HEAD:qa' st` is denied
  as a push to `qa`, on the line and by the facade (`facade -C $C -c alias.st='push origin HEAD:qa' st` exits 1 with
  `git: refused:`, and `facade_verdict` in `test_guard_flow.py` returns the reason); `git -c alias.p='!git push' p` is
  denied with the shell-alias reason; `git -c alias.lg='log --oneline' lg` is silent and the facade runs it.
- AC-8 (BR-3): product: `GIT_EDITOR=true git log` in `ROOT`, `git -c core.pager=less log` in `PROJECT`,
  `GIT_EDITOR=true git add a` in `CUSTOM`, `git -C "$X" -c alias.p=push p` and `ssh host git -c alias.p=push p` are asked.
  Maintenance, at `$M`: `GIT_EDITOR=true git log` and `GIT_EDITOR=true git merge --ff-only feat/sample` are asked,
  `GIT_EDITOR=true git push origin developer:qa` is denied.
- AC-9 (BR-9): the reason of `GIT_EDITOR=true git log` in `ROOT` holds `the variable GIT_EDITOR` and not `git -c`; that of
  `git -c alias.x=y status` in `ROOT` holds `git -c alias.x`; that of `git fetch --upload-pack=x origin` in `PROJECT` holds
  `--upload-pack`; `GIT_PAGER=less git -c core.pager=x log` names both; the reason of
  `git -c credential.helper='!echo s3cr3t-value' fetch` in `ROOT` does not hold `s3cr3t-value`.
- AC-11 (BR-1): `grep -nE "HIDDEN_REASON|parts\['hidden'\]" tests/caw-guard.py` prints nothing; the lines of AC-2,
  AC-3, AC-5 and AC-7 give the same decision in the product's suite and in `tests/test-caw-guard.sh`.
- AC-12 (BR-10): `grep -rn "git -c defines an alias" workspace tests` prints nothing; `bash workspace/scripts/guard-bash.sh
  --help` names where a hidden git asks (the core, `projects/`, `custom/`, an unknown repository, another machine).
- AC-13: the tests `workspace/scripts/execute-before-commit.sh` names for the change pass (among them
  `test_guard_bash.py`, `test_guard_flow.py` and `tests/test-caw-guard.sh`), run through `bash tests/caw-work.sh run`.

## Out of scope

- The lists of what is hidden (`HIDDEN_CONFIG`, `HIDDEN_ENV`, `HIDDEN_OPTIONS`) and the question in the core,
  `projects/`, `custom/`, an unknown repository and another machine (BR-3).
- The facade's places: it stays a pass-through outside the clones and `projects/` (and, in the maintenance, outside the
  root's `qa`, `main` and tags); no lock of the flow is added to a repository under `tmp/` or of kind `other`.
- The flow guard's refusal of a shell alias of the repository and its default deny of an unjudged subcommand, as they
  are (BR-6 only applies them to an alias the line gives).
- Git configuration set before the line (an exported variable, a file): the line guard reads the line only, as today;
  the facade reads the environment at run time for `core.hooksPath`.
- A script file the session runs that calls the real git by its path.
- Proposed by the architect, left out by the developer's default (2026-12-14), the owner's to bring back: reading the
  value of an editor, pager or helper as a nested command line (a `git` called by its path inside `GIT_EDITOR`), and
  the product's automatic allow ("Stays in the clone") of a hidden git. Both widen the guard beyond the owner's rule
  ("inside a work branch or tmp, the facade approves anything but the official branches"): a hidden git there is
  silent, and Claude Code's permission mode decides, as for any command the guard does not judge.
- The clones' hooks (pre-commit, pre-push), the write guard, `protection_verdict`, the installed core's `init` and
  `clone` (`CoreGuard`), and every other rule of the Bash guard.

## 11. Steps and effort

### step1: the rule in the product's guard and flow guard, then the root guard over it

One step: the rule is one change of the line guard and the facade, the product first, the maintenance's root guard
calling it. Covers BR-1 to BR-6, BR-9, BR-10.

## Execution

- step1 (2026-12-14), developer, `script-engineer` claude-opus-5-5 effort high; rules and criteria by an `architect`
  claude-opus-5-5 effort high. Commits: `ddef028` fix(scripts): a hidden git asks only where the facade does not
  hold the flow; `958c302` merge of `origin/developer`; `dcebc05` docs(changelog): unreleased entries; `a61724e` fix(scripts):
  the hidden-git guard reads the numbered keys below their count and the files the line includes; `b615542` merge of
  `origin/developer`; `5b765fd` fix(scripts): the hooks lock of the guard follows what an alias runs.
- Built: `git_parts` returns what it found (`findings`), the line's own settings and whether the line takes the
  hooks; `hidden_verdict`/`hidden_ask` decide the question by the repository kind; `decide` runs `flow_verdict` and
  `commit_decision` for a hidden git too and never allows one; `guard_flow.line_settings` and `hooks_from_line`, the
  line's alias read first by `GitReader.alias` on the line and in the facade; `tests/caw-guard.py` keeps no rule of its
  own (`plain_verdict`, then the product's `hidden_ask`); the help of `guard-bash.sh` and the docstrings.
- Decisions while running: the target `both` and no rule specific to the maintenance (the owner); the question kept in
  `projects/` and `custom/` (not work folders; the custom layer's only secret scan); the architect's reading of an
  editor's value as a nested command and the product's automatic allow of a hidden git left out (Out of scope).
- Deviations: none.
- The merge's qa (claude-opus-5-5, effort high): two BLOCKERs, fixed in `a61724e`. 1: `GIT_CONFIG_KEY_<n>` read
  whatever `GIT_CONFIG_COUNT` said, so a key git ignores hid the repository's alias (`tag v9.9.9`): now only the keys
  below the count (`counted_settings`). 2: `-c include.path` or `includeIf` on a hooked command could set
  `core.hooksPath` or an alias unseen: now a hooked command whose included file sets the hooks, or that cannot be
  read, is denied (`hooks_verdict`, the facade), and an alias of an included file is followed. Its two FIXes (a `$`
  in `--git-dir`/`--work-tree`; a linked worktree, the flow lab, a line's shell alias in `projects/`): tests added.
  Kept as a precaution: a `GIT_CONFIG_KEY_<n>=core.hooksPath` with no count is still denied on a hooked command.
- The merge's review (claude-opus-5-5, effort medium): one security BLOCKER, confirmed by a run before the fix: the
  hooks lock was judged on the literal subcommand, so `git -c core.hooksPath=/dev/null -c alias.ci=commit ci` passed
  the line and the facade in a clone. Fixed in `5b765fd`: one rule of the flow guard (`takes_hooks`, `runs_hooked`)
  denies hooks taken by the line whenever the command could run a hooked one (a hooked subcommand, an alias of the
  line, of an included file or of the repository reaching one, a shell alias, an alias it cannot read, an unknown
  subcommand); a read or an alias to a read stays as it was. Its FIX (tests of the aliased forms): added.
- Acceptance criteria: AC-1 to AC-6, AC-8, AC-9 proven by `HiddenGitTests` and `CloneApprovalTests` of
  `test_guard_bash.py`, `test_ac6_an_alias_of_the_line_wins_over_the_repository`, `test_line_settings` and
  `test_hooks_from_line` of `test_guard_flow.py`, and `test_hidden_git` of `tests/test-caw-guard.sh`; the real case
  (`GIT_EDITOR=true git rebase --continue` in a worktree of `scripts/tmp/worktrees/`) also run through the clone's
  `tests/caw-guard.py bash`: silent; `GIT_EDITOR=true git log -1` at the root: asked, naming `the variable
  GIT_EDITOR`; `GIT_EDITOR=true git -C <clone> push origin HEAD:developer`: denied. AC-11 and AC-12: their greps print
  nothing. AC-13: proven, below.
- Checks: the tests `execute-before-commit.sh` named with the base `origin/developer`, at level 3 through
  `bash tests/caw-work.sh run`, on `5b765fd`: `python3 -I -m unittest discover -s workspace/scripts/tests -p
  test_guard_bash.py` (179 OK), `... -p test_guard_flow.py` (60 OK), `bash tests/test-caw-guard.sh` (20 OK); lint and
  format of the changed Python and shell files: PASS. The validations of `/caw-merge`: in its closing board.
- Warnings: none.
- Left: nothing.
