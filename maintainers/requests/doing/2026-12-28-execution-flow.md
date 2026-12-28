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
