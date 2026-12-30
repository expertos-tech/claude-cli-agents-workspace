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
