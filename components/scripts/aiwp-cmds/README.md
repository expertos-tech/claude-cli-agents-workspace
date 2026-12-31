# aiwp-cmds

The work-branch command: one command line over the components of this folder, the same for every layout. It opens,
runs, pushes, closes and records work branches, starts and drops requests, and asks the index of requests and plans.

- It reads the command line and dispatches. What a component covers is the component's, called by its path: the work
  branch, its record, its hooks and its transition commits are [workbranch](../workbranch/README.md)'s.
- What differs between two callers is a fact of the profile given (`--profile`): where the works are, whether the
  repository is the root or given, where the requests live, which programs answer. Nothing asks who the caller is.
- A command only one side has (its Docker copies, its gate, its publish) is a program the profile names.
- Every place comes from the profile, and each script of one side gets its places as options the profile gives: run
  from any folder, it works on what the profile gives. From its own folder a file finds only its own code. Of the
  session's environment it reads only the variables the profile names (`caller.session_env`, `agent_env`, `locks`).
- The session of a call comes from [session-env](../session-env/README.md), by its path in the profile's components
  folder (`caller.scripts`): its `query --id-env` reads the id in the variable `caller.session_env` names
  (`aiwp-cmds.sh`, `lib/order_bridge.py`, `lib/release.py`), and its `query --env --program` says whether a session
  runs, with the variable and the program of the profile's `locks` (`lib/order_bridge.py`). The command holds no rule
  of a session of its own.

The product runs it through `scripts/aiwp-cmds.sh` of an installation and the maintenance of the repository that holds
this folder through `bash scripts/caw-work.sh`, both with `AIWP_COMPONENTS` naming the components folder.

How to run it: [./docs/guide/aiwp-cmds.md](../docs/guide/aiwp-cmds.md).

## What it holds

| File | What it is |
| --- | --- |
| `./aiwp-cmds/aiwp-cmds.sh` | The entry |
| `./aiwp-cmds/usage.txt` | The usage, with the blocks a fact of the profile turns on |
| `./aiwp-cmds/lib/caller.py` | Reads the profile's `caller` fields: places, repositories, commands of one side, usage |
| `./aiwp-cmds/lib/flow_bridge.py` | The git flow program of a side, `check-push` answered by [flow](../flow/README.md) |
| `./aiwp-cmds/lib/index_bridge.py` | The index program of a side, in the terms `workbranch` asks it |
| `./aiwp-cmds/lib/names_bridge.py`, `scan_bridge.py`, `points.py` | The session names, the secret scan and the points of a side |
| `./aiwp-cmds/lib/side-common.sh`, `side_facts.py` | What the three scripts below share: messages, limits of time, the places of the profile |
| `./aiwp-cmds/aiwp-stack.sh`, `lib/stack-*.sh` | Docker copies, playgrounds, the deploy and rollback of a final stack |
| `./aiwp-cmds/aiwp-notes.sh` | The state lines after an open |
| `./aiwp-cmds/caw-publish.sh`, `lib/publish-parts.sh` | What a change of a repository of tools publishes on this machine |
| `./aiwp-cmds/lib/release.py`, `order_bridge.py`, `pr_bridge.py` | The publications, through [publication](../publication/README.md), the person's orders of a session given to it, and the pull request of a protected branch; `release.py` is the command line of the publications alone, what each one does in the modules beside it ("Libraries") |
| `./aiwp-cmds/lib/release_*.py`, `promote_*.py`, `fix_*.py`, `down_*.py`, `adoption.py` | The libraries of the publications, each usable alone ("Libraries") |
| `./aiwp-cmds/lib/direct.py` | The promotion straight from `developer` to `main` of the repositories of one kind (the product's `custom/`), in one call: its dispatch, its plan, its version commits and their publication (`promote main <target>...`) |
| `./aiwp-cmds/lib/fix_record.py` | The record of a fix with no path, the way down an adoption of `qa` leaves pending, which `bugfix down <work>` takes down |
| `./aiwp-cmds/aiwp-version.sh`, `caw-version.sh`, `caw-plan-qa.sh`, `caw-plan-main.sh`, `caw-plan-fix-qa.sh`, `caw-plan-fix-main.sh`, `caw-plan-down-fix.sh`, `caw-plan-down-main.sh` | The version commit of each side (of `qa` and of `main`, the join of a first production, the tree of a cycle close, a fix) and the maintenance's plans of the proof, a step of a way down resolved in its path among them (of a fix: the validations; of a production's close: with the proofs of the areas of the files adapted) |
| `./aiwp-cmds/lib/down_version.py` | The version of each step of a fix's way down and the merge driver of a changelog, for both sides, by the side's `flow-bugfix.py` |
| `./aiwp-cmds/aiwp-migration.sh` | The migration records of a fix, for both sides, by the side's `flow-migration.py` and its library: at its open, at its version, once published, at each step of its way down and at its end, and `bugfix migration` |
| `./aiwp-cmds/aiwp-documents.sh` | The document proof of a production, for both sides: the place and references of the documents, then their standard |
| `./aiwp-cmds/profiles/<name>.json` | The two profiles: `product` and `maintenance` |
| `./aiwp-cmds/tests/` | The unit tests (`test_command_*.py`, their support `command_support.py` and `scratch.py`) and `test-side-scripts.sh`, the scripts of one side with stubs |

## Libraries

Every Python module of `./aiwp-cmds/lib/` is a library usable alone, the bridges and programs among them. A program
(`--help`) runs by its path; a library runs nothing on import. Each takes what it works on as parameters: the profile
(`caller.Profile`), and, for the publications, the context of one call, `ctx`. Its docstring says what it does and how
to use it alone, with an example.

| Module | What it does | Main functions |
| --- | --- | --- |
| `caller` | The profile's `caller` fields: places, repositories, the commands of one side, the usage | `Profile`, `settings`, `repositories`, `usage_text`, `Usage`, `Refused` |
| `flow_bridge` | The git flow program of a side, `check-push` answered by [flow](../flow/README.md) (a program) | `main` |
| `index_bridge` | The index program of a side, in the terms `workbranch` asks it (a program) | `Bridge`, `entries_of`, `shape` |
| `names_bridge`, `scan_bridge`, `points` | The session names, the secret scan of a range and the points of a side (programs) | `main`, `words_of` |
| `side_facts` | The facts of a profile the scripts of one side need (a program) | `settings`, `final`, `base_of` |
| `order_bridge` | The person's orders of a session given to publication as its order file, spent once it says so | `check`, `run`, `spent`, `session_env` |
| `pr_bridge` | The pull request of a protected branch, by the program the profile names (a program) | `main`, `body` |
| `fix_record` | The record of a fix with no path, the way down an adoption of `qa` leaves pending | `record`, `read`, `folder` |
| `down_version` | The version of each step of a fix's way down and the merge driver of a changelog (a program) | `down`, `driver`, `step` |
| `direct` | The promotion straight from `developer` to `main` of the repositories of one kind | `is_direct`, `promote`, `listing`, `no_qa` |
| `release_basics` | `Exit` and `refuse`, a git call, the run of a program, the fetch, the tip of a remote's branch, the date by the profile's clock (`caller.publication.date`) | `git`, `rev`, `shows`, `captured`, `refuse`, `fetch`, `remote_tip`, `today`, `repo_word` |
| `release_context` | The context of one call: the profile, the publication section, the argvs of the programs it runs, the lock folder, logs and flow file of a repository, the route of a protected branch, the order check | `CallContext`, `lock_folder` |
| `release_log` | The logs of a publication as the promotions read them: the version commit logged, the proof of a commit, a pass in the cycle still open, the commit a pull request carried | `read_log`, `logged`, `version_logged`, `main_version_logged`, `version_under`, `built_on`, `proven`, `merged_ref`, `passed_in_cycle`, `proof_target` |
| `release_plans` | The plan of a proof (a file from a `--test` command, or the profile's program), the rows of a release plan, the version program's `key=value` lines | `write_plan`, `plan_program`, `plan_rows`, `plan_commands`, `version_lines` |
| `release_programs` | What a publication is given for one repository: its close program, merge drivers, down program, series carried; the document proof and the lockfile commands | `close_program`, `merge_config`, `down_program`, `fix_merge_config`, `carried_series`, `documents`, `lock_commands` |
| `release_steps` | One publication run with the session's order, a dry run's halfway refusal, the stop at open pull requests, the requests moved | `publish_step`, `resumes`, `left_pending`, `release_requests`, `index_in` |
| `release_closing` | The closing check once published, as the commands of today close one | `promotion_closing`, `flow_closing`, `production_closing`, `session_closing` |
| `fix_work` | The fix of a work: its paths and repositories, the merge lock of its branch, what it decided and its log, its tags | `fix_paths`, `fix_state`, `fix_keep`, `fix_log`, `fix_tags`, `own_commits`, `recorded_fix` |
| `fix_migration` | The migration records of a fix at each point of `bugfix`, which never stop it | `migration_point`, `migration_argv`, `HOLD` |
| `down_paths` | The paths of a way down: the step a publication stopped at, the steps waiting, a path opened and proven | `waiting_steps`, `way_down_paths`, `conflict_in`, `open_path`, `path_entry`, `path_prove` |
| `down_steps` | The way down of a published fix step by step, the fix done; `bugfix analyze`, `migration`, `regularize` | `run_down`, `down_repo`, `way_down_rest`, `fix_done`, `bugfix_analyze`, `bugfix_regularize` |
| `promote_program` | `promote qa`, `prove` and `--plan` where the version is by `program`: the repositories, the release plan, the version commits, their proof and publication | `program_open`, `program_prove`, `program_publish`, `program_listing`, `program_plan`, `program_repos` |
| `promote_main` | `promote main` where the version is by `program`: the version commits of main, then each published with the close of its cycle, one function per step | `program_open_main`, `program_publish_main`, `production_rows`, `production_dry_runs`, `production_requests` |
| `promote_session` | `promote qa\|main` and `prove` where the version is by `session`: the release path, its proof, its publication | `session_open`, `session_prove`, `session_publish`, `release_entry` |
| `release_fix` | The fixes made inside a promotion, on its version commit: the release path of a repository given (`--fix`), what they must hold (the changelog, no data root), the commit a promotion publishes | `fix_open`, `fix_ready`, `standing`, `changelog_entries`, `data_root_untouched`, `resumed_fixes` |
| `github_release` | The release a production leaves on GitHub, one per final tag of a series the profile names, its notes the changelog's sections of that publication; never a refusal | `releases`, `notes`, `previous_final`, `changelog_of` |
| `fix_publication` | The pieces of a fix's publication: its version, its proof, whether it is published, the secret scan, the argv of publication's `fix` | `fix_version_line`, `fix_prove`, `fix_tagged`, `scan_leaving`, `fix_words`, `published_point` |
| `fix_publish` | `bugfix plan`, `bugfix publish` and `bugfix down`, by `program` and by `session` | `program_fix_plan`, `program_fix_publish`, `session_fix_plan`, `session_fix_publish`, `bugfix_down` |
| `adoption` | `qa <repo>`: the adoption of `qa`, and the way down it leaves pending recorded as a fix with no path | `adopt`, `adoption_down` |
| `release` | The entry of the publications: their command line, the dispatch, the exit codes; `Context`, the call with the run of that same call under the locks (`under_locks`); the few names `direct` takes from it (`captured`, `refuse`, `publish_step`...) imported by name | `main`, `promote`, `prove`, `bugfix`, `Context` |

The shell libraries, sourced, never run: `side-common.sh` (what the scripts of one side share), `stack-*.sh` (the
parts of `aiwp-stack.sh`) and `publish-parts.sh` (of `caw-publish.sh`).

The modules of the publications, from `release_basics` to `adoption`, import only the modules above them in the table,
never `release.py`. To use one alone, put `./aiwp-cmds/lib/` on `sys.path` and import it; a function prints, runs git
and the programs of the profile, and refuses (`release_basics.Exit`, its reason said) as it does under the entry:

```python
import sys

sys.path.insert(0, '/opt/scripts/aiwp-cmds/lib')
import caller
import release_closing
import release_context
import release_log

ctx = release_context.CallContext(caller.Profile('/srv/ws/profile.json'), '', False, True)
try:
    src = '/srv/ws/projects/billing-api'
    proof = release_log.proven(ctx.log(src, 'qa'), 'c0ffee0123456789c0ffee0123456789c0ffee01')
    missing = release_closing.flow_closing(ctx, [('projects/billing-api', src)], ('qa', 'developer'), True)
finally:
    ctx.close()
```

A function that takes the locks of the repositories (`program_open`, `program_publish_main`, `session_publish`,
`program_fix_publish`, `bugfix_down`, `adopt` with `--create`...) runs that same call of `release.py` again under them
(`Context.under_locks`), so it needs `release.Context`; made with `held` true, a call already under the locks, it runs
where it is. `release_context.CallContext` serves every function that takes no lock.

## Not done here

- `down`, `migration` and `regularize` are forms of `bugfix` now (`bugfix down`, `bugfix migration`,
  `bugfix regularize`): each says so, exit `2`.
- `--dry-run` of the scripts of one side (`aiwp-stack.sh`, `aiwp-notes.sh`, `caw-publish.sh`): the entry refuses it for
  the commands that call them.
- The merge driver of the migration records in a new path (`merge.aiwp-migration`), which comes with those publications.
- The index is the one each side has today (`caller.programs.index`), behind `index_bridge.py`: the component
  [index](../index/README.md) does not read the data of those indexes.
- `caw-publish.sh` takes the installed workspace from the variable its `--installed-env` names when it is set, else
  from `--installed` (`~/` the home folder), and the program of a test installation from the variable of
  `--test-install-env`: places given by a variable, as the maintenance's command of today does.
- The plans of the proof of the maintenance (`caw-plan-*.sh`) run `scripts/check.sh` and `scripts/proofs.py` of the
  worktree they are given, and `caw-plan-main.sh` names the series `vm` and `v`: a plan is one executable
  (`caller.publication.plans`), which takes no options.
- The names of the flow's chain (`developer`, `qa`, `main`) are the grammar of the publications (`promote qa|main`,
  `bugfix`, `deploy developer|main`, the lower branches of a fix of `main`), the chain of `caller.publication.flow`.
