# repo-marks.py

What it is and why: [./repo-marks/README.md](../../repo-marks/README.md). Its full usage is its `--help`.

## Run it

```sh
python3 -I ./repo-marks/repo-marks.py init --store <store> [--git <git>] [--dry-run]
python3 -I ./repo-marks/repo-marks.py mark --store <store> --root <root> --name <mark> [--only <child>...] \
  [--git <git>] [--dry-run] [--quiet]
python3 -I ./repo-marks/repo-marks.py back --store <store> --root <root> --name <mark> [--only <child>...] \
  [--time <seconds>] [--git <git>] [--dry-run] [--quiet]
python3 -I ./repo-marks/repo-marks.py check --store <store> --root <root> --name <mark> [--only <child>...] [--git <git>]
python3 -I ./repo-marks/repo-marks.py drop --store <store> --name <mark> [--git <git>] [--dry-run]
python3 -I ./repo-marks/repo-marks.py list --store <store> [--prefix <text>] [--git <git>]
```

| Command | What it does |
| --- | --- |
| `init` | Makes the store, a bare repository with `gc.auto=0`, when it is missing; a path that holds something else is refused |
| `mark` | Marks the targets of the root under the name: every repository below them (refs, symbolic refs, every object, the files of its git folder, its index) and every other path (content, mode, links, folders); a mark of the same name is replaced; the store is made when missing |
| `back` | Brings the targets back to the mark by git (repositories the mark lacks removed, refs moved back and the others deleted, objects fetched from the store, a repository gone made again, the git folders' files, the index and every other path as marked, their times set), then checks them |
| `check` | Says how the targets differ from the mark, one line per difference |
| `drop` | Deletes the refs of a mark; its objects stay in the store |
| `list` | The names of the marks, one per line, sorted |

| Option | What it is |
| --- | --- |
| `--store <store>` | The store: a bare repository, outside the root |
| `--root <root>` | The folder whose children are marked; `back` makes it when it is missing |
| `--name <mark>` | The mark: parts of letters, digits, `.`, `_` and `-`, each starting with a letter or a digit, joined by `/` (`area/key`) |
| `--only <child>...` | `mark`: only these children of the root (else every child, and the mark owns the root: a child it lacks is removed by `back` and named by `check`); `back`, `check`: only these targets of the mark |
| `--time <seconds>` | `back`: the time every path below the targets gets; default: when `back` runs |
| `--git <git>` | The git program, a name on `PATH` or a path; default `git` |
| `--dry-run` | Changes nothing: `init` and `mark` say what they would make, `back` says what differs, `drop` whether the mark is there |
| `--quiet` | `mark`, `back`: print only what fails |

## What it prints

- `mark`: `marked: <mark>: <n> repositories, <m> other paths (<targets>)`, then one indented `repository: <path>` line each.
- `back`: one `re-made: <path>` line per repository made again from the store, then
  `back: <mark>: <n> repositories, <m> other paths as marked`; a difference left after it:
  `back: <mark>: the targets still differ from the mark:` and one line per difference.
- `check`: `same: <mark>`, or `differs: <mark>: <n> differences` and one indented line per difference, such as
  `acme: ref refs/heads/case-1: not in the mark`, `acme/notes.txt: content changed`,
  `acme.git: the marked repository is missing`.

## What it writes

In the store, a mark `<mark>` is:

- `refs/marks/<mark>/_state`: a commit whose tree holds `manifest.json` (what the mark keeps of each repository and of
  every other path) and `blobs/<id>`, every blob it names;
- `refs/marks/<mark>/_r<n>/<ref>`: every ref of the n-th repository marked, without its `refs/`; `_h<n>`: its HEAD when
  detached;
- every object of every repository marked, reachable or not.

Below the root, `mark`, `check`, `list` and `--dry-run` write nothing; `back` writes only below its targets (and
removes the children a mark of the whole root lacks).

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Done; `check`: equal to the mark |
| `1` | `check`, `back`: a difference left; `back`, `check`, `drop`: no such mark |
| `2` | A usage error (an option, a name, a store inside the root, a child that is not there), or an environment error (a git command that fails, a file that cannot be read) |

## Examples

```sh
python3 -I ./repo-marks/repo-marks.py mark --store /tmp/world.marks.git --root /tmp/world --name base
python3 -I ./repo-marks/repo-marks.py back --store /tmp/world.marks.git --root /tmp/world --name base --quiet
python3 -I ./repo-marks/repo-marks.py check --store /tmp/world.marks.git --root /tmp/world --name base --only acme
python3 -I ./repo-marks/repo-marks.py list --store /tmp/world.marks.git --prefix area/
```

## External programs

| Program | Contract |
| --- | --- |
| `python3` | 3.9 or later, standard library only |
| `git` | 2.25 or later, the program `--git` names; run with none of the caller's `GIT_*` variables but `GIT_CEILING_DIRECTORIES`, no global or system configuration, `core.hooksPath=/dev/null`, `gc.auto=0`. On a repository: `for-each-ref`, `cat-file`, `status`, `ls-files`, `diff-index`, `rev-parse`, `pack-objects`, `index-pack`, `update-ref --stdin`, `symbolic-ref`, `read-tree --reset`, `update-index --refresh`, `init`; on the store: `init --bare`, `config`, `hash-object -w`, `mktree`, `commit-tree`, `update-ref --stdin`, `cat-file`, `pack-objects`, `index-pack` |
