# execution-flow: the program that says what a skill does next, and what it must not do

**Session:** rq-criar-execution-flow | rq-execution-flow

This prompt is a development environment; our only concern is the security of the data.

**What:** a Python program in `components/scripts/execution-flow/` that keeps the flow of each skill as JSON (its entries, its steps, what it must not do, when it may end) and tells the AI the next step from the real state of the work; built step by step with the owner, `/request` first, for the product and the maintenance alike. Nobody uses it until the owner authorizes it; wiring it to the skills and hooks comes later.
**Where:** `components/scripts/execution-flow/`
**Done when:** the owner validated each part, each script proven by agents with no context in a simulated real scenario.
**Effort:** medium

**Decided with the owner:**

- A JSON base of the flows comes first, one file per skill, starting with `/request`; it says also what the skill must not do.
- `/request` with free text always runs it; it is only an analysis when the text clearly asks for that, and the AI records the sentence that says so.
- Free text stays free: a draft in `.work/requests/`, no request in the index, no rules, criteria or steps written before the work. The merge records it straight in `dev`, already concluded, with what was done.
- `/new-request` never starts, runs or implements a request.
- The instructions of a request never contradict the rules of the workspace; one that does on purpose is asked to the person.
- The next request offered stays within the group of projects being worked on.
- A test that passed on content that did not change is not run again.
- Each step has a token, and a script runs only when the current step authorizes it. That is a rule of the workspace: it lives in a facade over the standalone scripts, which do not change for it.
- A flow never holds the work: the session asks for a release, the person answers `y` or `n` in a terminal, and the session can never give it to itself.
- The release is for the development only. The merge never uses it: it starts a flow of its own, locked, with its own tokens, whatever was released before (the release of everything for 24 hours included).
- The work is built over the branch `refactor/aiwp-cmds-switch`, merged here, since much of it is what the workspace will use. It enters `developer` after that one.
- The list of tests is closed and comes from a facade over `change-control`, which does not change: what passed on the same content never runs again, and the test of who calls what changed runs, one level only.
