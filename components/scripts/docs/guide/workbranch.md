# workbranch

What it is and what it holds: [./workbranch/README.md](../../workbranch/README.md).

## Run it

It has no command-line entry yet ([./workbranch/README.md](../../workbranch/README.md) "Not met yet"): today its
operations are functions of the package, reached only by importing it with the folder above `./workbranch/` on
`sys.path`. Each function takes every place and program as a parameter; its docstring is its full contract. A
refused operation raises `common.Refused` (exit `1` for an entry), a wrong call `common.Usage` (exit `2`).

| Operation | Function |
| --- | --- |
| Open a work branch at a new path (new, or resumed from the remote) | `life.open(source, url, branch, path, *, kind, git_flow, hook_command, remote, session, resume, checks, scanner, env_files_from, index_driver, local_start)` |
| Its status | `life.status(path, remote)` |
| What closing it would lose | `life.close(path, remote, *, base_in)` |
| Delete it on the remote for a start over | `life.start_over(path, remote, git_flow)` |
| Install its git hooks | `hooks.install(path, command)` |
| The hooks themselves | `hooks.pre_commit`, `hooks.post`, `hooks.pre_push` |
| Push it, never forced | `push.push(path, remote, git_flow)` |
| What may not leave in a push | `leave.check(path, remote, local_sha, checks, scanner, also)` |
| Judge where a command line runs | `place.judge(command_line, cwd, own_path, branch_paths, session, git_flow, guard_bash)` |
| Run a command through the execution record | `run.run(path, argv, session, branch_paths, main_root, run_record, git_flow, guard_bash, ...)` |
| Read or write its record | `record.read(path)`, `record.write(path, **fields)` |
| The request a work folder records | `link.check`, `link.record`, `link.stale` |
| Commit and push a move of an index of requests | `transition.commit(repo, data_root, branch, remote, title, operation, index_py, ...)` |
| The checks and moves of requests | `requests.start_problems`, `requests.move_operation`, `requests.merged_in_branch` |
| Carry the `language` setting into a path | `settings.copy_language(source, path, rel, label)` |

## External programs

Each is given by its path; the docstring of the module named holds its full contract.

| Program | Contract | Module |
| --- | --- | --- |
| `git_flow` | A Python file: `type`, `check-create`, `start`, `check-commit`, `check-push`; exit `0` yes, `1` refused (`refused: <reason>` on stderr), `2` usage | `common.py` |
| `guard_bash` | A Python file loaded as a module: `walk(line, cwd, shared=...)` and the helpers and constants `place.py` lists | `place.py` |
| `run_record` | A Python file: `init --root --clone --base` and `run --root --clone [--script] [--level] [--class] -- <command>`; the product's `./run-record/run-record.py` answers it ([./docs/guide/run-record.md](run-record.md)) | `run.py` |
| `index_py` | A Python file run with `--root <data root>`: `show`, `shape`, `move`, `set`, `eligible` | `transition.py`, `requests.py` |
| `index_driver_lib` | A bash library: `index_driver_configure`, `index_driver_require`, `index_check_changed` | `life.py`, `run.py` |
| `scanner` | An argv run with the path and a range: exit `0` nothing found, `1` a secret found, anything else not run | `leave.py` |
| `git`, `bash`, `python3` | On the `PATH` | `common.py` |

## Its tests

```sh
TMPDIR="$PWD/tmp" bash ./workbranch/tests/test-workbranch.sh [--only <name>]  # from the root of the folder or of a worktree
```

The whole run takes about five minutes; `--only <name>` runs the tests whose name holds `<name>`.
