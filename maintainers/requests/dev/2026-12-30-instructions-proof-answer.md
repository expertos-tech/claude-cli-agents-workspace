# The proof of the instructions answers as every proof

**Session:** rq-instructions-proof-answer | rq-proof-answer

This prompt is a development environment; our only concern is the security of the data.

**What:** `/request <name>` followed by words stopped at its first step, the reading of the instructions: the flow
refused every reading, even a right one, because the new proof `instructions-quoted` returned the answer the program
builds (`{'ok': ...}`) instead of the reason or nothing, as every proof does. The proof now returns the reason, or
nothing when proven, and its test reads the answer through the program, as the machine reads it.

**Where:** `components/scripts/execution-flow/execution_flow/request_actions.py`,
`components/scripts/execution-flow/tests/test_workspace.py`
**Done when:** the tests of `Instructions` pass, and fail with the old answer of the proof.
**Effort:** low

## Execution

**Done:** a0a4ca3d: `instructions_quoted` returns the reason, or nothing when proven, as every proof of the flow
does (the program wraps it as `{'ok': not why, 'why': why}`); it returned that answer already wrapped, so the machine
read `{'ok': True}` as a reason and refused every reading of the instructions. Its test now runs the proof through
the program's answer (`workspace-flow.py` `_actions`), as the machine reads it.


**Review of the merge:** the qa (claude-opus-5-5, high) found the rule protected and one FIX: no test held the form of
the answer of the other proofs. Answered for every proof in one place: the program refuses an answer that is not
text, naming the proof (a clear error, never a refusal of the step), with its test; the whole test file of the program
passed.

**Decisions:** no changelog entry: the fix corrects what entered the same `Unreleased`, whose entry ("Instructions
after a request's name") already says the behaviour.

**Acceptance:** proven: the tests of `Instructions` and `Flows` pass at level 3 with the base `origin/developer`;
with the old answer put back in a temporary copy, three cases of the test fail. Not proven: a whole run of
`/request <name> (step2, medium)` in a real workspace.

**Checks:** ruff check and format of the two files; the validations of the merge on the sha `/caw-merge` judges.

**Left:** none.
