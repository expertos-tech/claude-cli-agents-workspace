# Paths with brackets in the proof of a request

**Session:** rq-caminhos-colchetes | rq-rotas-colchetes

This prompt is a development environment; our only concern is the security of the data.

**What:** a file with brackets in its path, as a route folder like `[...locale]`, stayed untested after the session
named the test that proves it: the flow kept that path and then read it as a search pattern, where the brackets are a
set of letters. A path of the tests config is a pattern only with a `*` or a `?`; without them it names that one file.
**Where:** `components/scripts/execution-flow/execution_flow/tests_config.py`
**Done when:** a kept file with brackets is tested by the test named, and a neighbour of it is not.
**Effort:** low

## Execution

**Done:** 2d6713e8: a path of the tests config without `*` or `?` names one file or folder, whatever else its name
holds, so a kept `[...locale]/index.astro` matches itself and no other file; a pattern of a language, as
`I[A-Z]*.cs`, still works.

**Decisions:** the files already kept by a workspace are read right with no change to them, since the rule is in the
reading.

**Acceptance:** proven: `test_a_file_kept_is_itself_whatever_its_name`, a kept file with brackets and one reason of
none, each matching itself and not a neighbour; its first version failed on the neighbour, which showed the second
defect; `test_tests.py` passes at level 3 with the base `origin/developer`. Not proven: the step of a real request on a
site with such routes.

**Review of the merge:** the qa (claude-opus-5-5, high) found one BLOCKER, fixed in the test commit after 2d6713e8:
no test held the `?` half of the rule; its two fixes in the same commit: a neighbour that holds the kept path, and a
name with no `/` matching a file of that name in a folder. Each of the three, broken in a copy, made the test fail.

**Checks:** ruff check and format of the two files; the validations of the merge on the sha `/caw-merge` judges.

**Left:** none.
