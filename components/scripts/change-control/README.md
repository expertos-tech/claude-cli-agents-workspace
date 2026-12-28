# change-control

From the diff of a change in a git repository, and from it alone, it says the same way every time what the change
needs. A caller that adopts it acts on what it says, not on its own judgment of what the change needs.

- It names the kind of each changed file and the checks of that kind (Markdown, source code, configuration, and the
  kinds nobody listed).
- It decides which tests run, each with why, and says WRITE A TEST for a changed source no test covers.
- It finds where each addition or change is used: its dependents (sections cited, call sites, importers, readers).
- It finds what the change broke: a reference to a deleted or renamed path, section or option.
- It finds the conflicts to read of a new or changed rule (the other rules on the same subject) and of a new or changed
  script (the other scripts of the same name or that define a function it adds).
- It runs before any test of a change; before the commit, when something changed since the last test (a change no
  test ran on); and once before a merge, against the base branch, for all the work of the branch, again after a merge
  conflict is resolved. Once a change's tests and the build pass, that change is committed at once, so the next work
  starts from a committed green state.
- Each test it names runs on its own, as a partial run of the files it returns; nothing it says makes a whole suite
  the only valid proof.

How to run it: [./docs/guide/change-control.md](../docs/guide/change-control.md).

## What it holds

Its entry, `./change-control/change-control.py`, the command line a caller runs by its path, and behind it a Python
package, `change_control`, one module per responsibility ("Libraries"). Standard library only. The package has a folder
of its own beside the entry, `./change-control/change_control/`: the component's folder name holds a hyphen, which no
package name takes, so the entry puts its own folder on `sys.path` and imports `change_control` from there.

| File | What it is |
| --- | --- |
| `./change-control/change-control.py` | The entry: its usage (`--help`), the reading of its arguments, the report printed as text or JSON, the exit codes |
| `./change-control/change_control/` | The libraries, a Python package, each module usable alone ("Libraries") |
| `./change-control/test-change-control.sh` | Its tests: scenarios on throwaway repositories (`acme`, `billing-api`) |

## Libraries

Each module takes what it works on as parameters (a repository, a `tree.Tree`, the changes `changes.read_changes()`
reads, a config dict, the options of a run as a namespace with the names of the command line) and imports only the
modules above it in this table, never the entry. Its docstring says what it does and how to use it alone, with an
example.

| Module | What it does | Main functions |
| --- | --- | --- |
| `common` | The stop on an error (`change-control: <message>`, exit 2) and the git calls | `die`, `git` |
| `patterns` | The regular expressions of what a line names: options, file names, quoted titles, code spans, negations, steps | `OPTION`, `FILE_TOKEN`, `QUOTED`, `CODE_SPAN`, `NEGATION`, `STEPS` |
| `kinds` | The kind of a path (from its name, extension and shebang) and its roles: test, fixture, instructions, manifest, ci, history | `kind_of`, `roles_of`, `CODE_KINDS`, `CONFIG_KINDS`, `TEST_NAME` |
| `tree` | One side of a change: the working tree, or the tree of a commit read from git objects with no checkout | `Tree` (`files`, `has`, `has_dir`, `read`, `grep`) |
| `code_lines` | What the lines of a shell or Python text are: prose or code, the conditions they run under, the options and functions they are about | `prose_lines`, `enclosing_conditions`, `accepted_options`, `definitions`, `enclosing_functions`, `option_refs` |
| `changes` | The changes of a diff (working tree, merge base or one commit), each with its texts, changed lines and changed words | `read_changes`, `Change`, `parse_raw`, `parse_patch`, `word_changes` |
| `markdown` | The structure of a Markdown text: headings, the sections that hold a line, steps, anchors | `headings`, `chain`, `section_names`, `step_of`, `slug` |
| `references` | Paths and the references to them: the name a file is cited by, a name as a whole word, a citation resolved | `unique_suffix`, `boundary`, `resolve`, `windows`, `writes_over` |
| `checks` | The checks run on a changed file (conflict markers, JSON, TOML, Python, shell, Markdown links) and the lint command of each kind | `builtin_checks`, `markdown_links`, `lint_commands` |
| `runners` | The command that runs a test file, and a package's own runner of its Python tests | `test_command`, `runner_of`, `stem_key` |
| `selection` | The tests a change needs, each with why; a source no test covers; the changes that need none | `select_tests`, its steps `change_tests`, `naming_lines`, `naming_tests`, `config_tests`, `merge_only_runs`, `not_run` |
| `mentions` | Where a path is named, the paths never listed, the references to a deleted or renamed path that no longer resolve | `mentions`, `excluded`, `history`, `gone_dependents` |
| `markdown_dependents` | Who cites a changed section or step of a Markdown file, who imports it whole | `markdown_dependents` |
| `interface` | What a change of a code file touched, as its callers see it: options, functions and scope | `interface` |
| `code_dependents` | The code that runs or imports a changed code file, the calls of a changed function, the documents that use its options | `code_dependents`, `go_import_path` |
| `config_dependents` | The code that reads a changed configuration file, and its keys added, removed or changed | `config_dependents`, `changed_keys`, `parse_config` |
| `conflicts` | The conflicts to read of a new or changed rule or script: the candidates by subject, name and function | `conflicts`, `rule_conflicts`, `script_conflicts`, `rule_subjects` |
| `analysis` | Everything the report holds, as plain data: what the command prints | `analyse` |
| `report` | The report as text, in a fixed order, each section a step of its own | `render`, `changes_lines`, `checks_lines`, `tests_lines`, `dependents_lines`, `broken_lines`, `closing_lines` |

To use one alone, put `./change-control/` on `sys.path` and import the module: only the modules it needs load, and
nothing runs on import. A function reads git as it does under the entry, and writes nothing:

```python
import sys
from argparse import Namespace

sys.path.insert(0, '/opt/scripts/change-control')  # the folder that holds ./change_control/
from change_control.analysis import analyse
from change_control.changes import read_changes
from change_control.conflicts import conflicts
from change_control.report import tests_lines

repo = '/srv/acme'  # the top folder of the repository
label, old, new, changes = read_changes(repo, Namespace(commit=None, base='origin/main'), {})
for change in changes:
    found = conflicts(change, new, {}, []) if change.status != 'D' else None
    if found:
        print(change.path, len(found['rows']), 'conflicts to read')
report = analyse(repo, Namespace(commit=None, base='origin/main', exclude=None), {})
print('\n'.join(tests_lines(report)))
```

A module that calls git stops the process with exit `2` on a git failure, as the entry does (`common.die`, a
`SystemExit` a caller may catch). Copied elsewhere, the component is its folder: the entry and `./change_control/`
together.

## Its requirements

The requirements it was built to, each checked against the code and its tests.

1. A logical lock: whoever acts on a change acts on what it says, not on its own judgment. Met: `NOTHING ELSE`.
2. The kind of each change and the checks of the platform that run on it: Markdown, source code, configuration, and
   the kinds nobody listed. Met: `CHANGES` (kind and roles), `CHECKS` (the checks it runs, the lint command of each
   kind, `checks` of `--config`).
3. Which tests run, returned as instructions. Met: `TESTS`, each with why, `WRITE A TEST`, the package's own runner.
4. Where each addition or change is used: its dependents. Met: `DEPENDENTS`.
5. A new or changed rule: its conflicts with the other rules; a new or changed script: the same. Met in part: the
   conflicts to read at the end of `DEPENDENTS`, the candidates found by subject, name and function ("Not met yet").
6. Deterministic and precise, so that a model neither forgets something nor tests more than it needs. Met: sorted
   output with no clock or environment; the scenario `deterministic`.
7. It runs during the work, before any test and before a commit of what no test ran on, and says what to test.
   Met: the default mode, the working tree against `HEAD`; the moments are stated in its `--help` and at the end of
   its report.
8. At a merge it runs first, once, against the base branch, and again after a conflict is resolved. Met:
   `--base <ref>` and the check of conflict markers.
9. The deterministic intelligence of every session, like an IDE. Met as a program any session calls with one line;
   nothing in this folder wires it into a session.
10. Built alone, as an external program independent of any workspace, proven by crossing real changes of a
    repository, as one single script. Met: one entry a caller runs by its path, standard library only, its logic in
    the package beside it, small libraries each usable alone ("Libraries"); not met: the proof on real changes is not
    recorded in this folder ("Not met yet").
11. Agents are told to call it with one short line. Not met here: no rule of the repository
    that holds this folder tells an agent to call it.

## Not met yet

What the rules of [./docs/architecture.md](../docs/architecture.md) and
[./docs/components.md](../docs/components.md) and its requirements ask and this component does not do yet:

- Requirement 5: it finds the candidates of a conflict, not the conflict itself. Two rules on the same subject are
  listed, with a mark when one line negates and the other does not; whether they contradict is read by a person or an
  agent. A script's conflicts are only those of a file name and of a top-level function it adds.
- Requirement 10: its proof on real commits of a repository (`--commit <rev>` over a range of a real history, each
  report checked) is not recorded in this folder.
