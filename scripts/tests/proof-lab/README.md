# Proof lab: planted defects

A fixed set of defects and a runner that tells, for a proof command, which of them the proof catches and how long it
takes. It answers one question with a measurement: does a faster arrangement of tests still catch what the slower one
caught?

- A **defect** is a small deterministic edit of one real file of this repository, defined in `defects/<id>.json`.
- A **proof** is any shell command that exits 0 when it finds nothing wrong: a suite, a gate, a lint, or several
  joined by `&&`.
- An **arrangement** is a proof with a name, so two of them can be compared.

The lab never changes this repository: each defect is made and committed in a throwaway copy under the git-ignored
`tmp/proof-lab/`, local only, never pushed, and the copies are removed at the end.

## The defects

`python3 -I -B scripts/tests/proof-lab/defects.py list` prints them, with what each one is and which check is expected
to catch it. The classes:

| Class | What it stands for |
| --- | --- |
| `syntax` | A file that no longer parses (bash, python) |
| `logic` | A script that still parses and does the wrong thing; a scenario or unit test of it should fail |
| `layer` | A maintenance layer whose `@` pointer names a product file that does not exist |
| `settings` | A hook registration removed from `.claude/settings.json`, the JSON still valid |
| `docs` | A document out of the markdown standard |
| `rule` | A sentence added to a skill that contradicts the other rules; no mechanical check reads it |

The `rule` defect is the control: a proof made only of scripts is expected to miss it. It shows what only a review
that reads the rules catches, and a proof that calls a reviewer can be measured like any other.

## Running

From the root of the work clone (or of the repository):

```bash
python3 -I -B scripts/tests/proof-lab/defects.py list --check
python3 -I -B scripts/tests/proof-lab/defects.py run --name syntax --proof 'bash -n scripts/caw-work.sh' --jobs 4
python3 -I -B scripts/tests/proof-lab/defects.py run --name gate --jobs 4 \
  --proof 'bash scripts/check.sh --base origin/developer --i18n-pending'
python3 -I -B scripts/tests/proof-lab/defects.py run --name merge --defect-alone --expect-caught --jobs 4 \
  --proof 'bash scripts/check.sh --merge --proofs --base origin/developer --i18n-pending'
python3 -I -B scripts/tests/proof-lab/defects.py compare --baseline gate
```

The `merge` arrangement is the proof of the gate's area (`scripts/proofs.json`): with `--defect-alone`, each copy's
`origin/developer` is the commit the copies start from, so the merge's proof judges each defect as a branch whose
only change is the defect: the validations of the difference plus the proofs of the area the defect changes, which
run there because a copy has no execution record. With `--expect-caught` the run is a pass or a fail, not only a
measurement: every defect that is not a control must be caught, and one missed, timed out or not run is named on a
line `NOT CAUGHT, expected caught: <ids>` and makes the run exit 1. A control (`"control": true` in its definition,
the `rule` defect) is never required; caught, it is no failure either.

`--help` has every option. What `run` does:

1. A copy of this repository's HEAD for the clean tree and one per defect, in
   `tmp/proof-lab/defects-<timestamp>/<id>/<repository folder>` (`git clone --local`). In each copy `origin/developer`,
   `origin/qa` and `origin/main` are the commits this repository holds for them, so a proof that compares against a
   base (`--base origin/developer`) works; the push address of `origin` is taken away.
2. The defect is made and committed in its copy. Every copy is ready before any proof starts: a definition that does
   not apply stops the run there, with exit 2.
3. The proof runs in each copy, `--jobs` at a time, each under `--timeout` seconds.
4. The table is printed and the run is recorded in `tmp/proof-lab/results.json` under the arrangement's name. The logs
   stay in `tmp/proof-lab/defects-<timestamp>/<id>.log`.

Worth knowing:

- The copies hold HEAD only. `--dirty` also brings what is not committed yet (changed, deleted and new files that git
  does not ignore), which is how a proof that is still being written gets measured.
- The copies start with an empty check ledger (`.history/`), so the gate runs cold: no `CACHED` line shortens a proof.
- With `--jobs` above 1 the proofs share the machine and each one takes longer. Compare arrangements run with the same
  `--jobs`; for the time of one proof alone, use `--jobs 1`.
- `--clean-first` runs the proof on the clean copy alone and stops when it fails: use it for an expensive proof that
  may not pass yet.
- A proof that starts containers runs once per copy at the same time; lower `--jobs` when they compete.

## Reading the result

```text
ID                 CLASS   FILE                           RESULT  EXIT  SECONDS
clean              -       -                              pass    0     28.6
01-bash-syntax     syntax  scripts/caw-work.sh              missed  0     28.4
04-product-logic   logic   workspace/scripts/attempts.py  caught  1     0.9
```

- `clean` is the proof on the tree with no defect. It must say `pass`. `fail` or `timeout` there makes the arrangement
  **invalid**: the proof fails on its own, so every `caught` below it means nothing. Fix the proof or the tree first.
- `caught`: the proof exited with a status other than 0 on the copy with the defect. `missed`: it exited 0.
  `timeout`: it was stopped, which is neither.
- `SECONDS` is the time of the proof alone, not of making the copy. The seconds of `clean` are what the arrangement
  costs when nothing is wrong; a caught defect is often faster, because the proof stops at the first failure.
- A `caught` only says that the proof failed. With `--verbose`, or in the log, check once that it failed for the
  defect and not for something else.

The JSON keeps one entry per arrangement: `arrangements.<name>` with `proof`, `valid`, `clean` and `defects`, each
defect with `id`, `class`, `file`, `result`, `caught` (true, false, or null on a timeout), `exit`, `seconds` and
`tail` (the last lines of output, with the paths of the copy and of the repository replaced by `<copy>` and
`<clone>`). A run with a name the file already holds replaces that entry.

`compare` prints one column per arrangement and, for each one, the defects it misses that the baseline catches. That
line is the answer to the question above: a faster arrangement is acceptable when it misses nothing the baseline
catches, and its `clean` seconds say what it saves.

## Adding a defect

One file, `defects/<id>.json`, the id in kebab-case with a number in front to keep the order:

```json
{
  "id": "11-sample",
  "class": "logic",
  "file": "scripts/caw-work.sh",
  "description": "what the defect is, in one line",
  "expect": "the check that should catch it",
  "edits": [
    { "find": "the exact text there today", "replace": "the text with the defect" }
  ]
}
```

- `find` and `replace` are a string, or a list of lines joined by line breaks (end the list with `""` to include the
  last line break, which is how a whole line is removed). `count` is how many times the find text must be in the
  file, 1 when left out; every one is replaced.
- Instead of `edits`, `"patch": "<name>.patch"` names a patch file of `defects/`, applied with `git apply`.
- `"control": true` (optional, false when left out) marks a defect no mechanical check is expected to catch, like the
  `rule` defect: `run --expect-caught` does not require it.
- Pick an edit that is real (a mistake someone could make) and stable (a find text that is unlikely to change), in a
  file one known check judges, and say that check in `expect`.
- A definition fails loudly: when the find text is not in the file the number of times it says, `list --check` and
  `run` stop with exit 2 and name the definition. The file changed: update the find text.
- Invented data only, as everywhere in this repository.
- Run `list --check`, then the defect alone against the check it expects:
  `run --only <id> --proof '<that check>' --verbose`.
