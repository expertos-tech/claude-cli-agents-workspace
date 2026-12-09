# The skills that plan and run a request state, at their top, that a request delivers ready software

**Session:** rq-ready-software | rq-delivery-rule

This prompt is a development environment; our only concern is the security of the data.

**MANDATORY for this request (the maintenance's rule `product-first-maintenance-rule`, until it exists):** build it in
the product, never copy into the maintenance what the product has, test the product first and then the maintenance.
Target of this request: `both` (assumed decision; the index has no field for it yet). Rules specific to the
maintenance: none.

**What:** Add the block below, verbatim, as the first lines of the body of the product skills `request`, `draft-prompt`
and `new-request` (`workspace/rules/skills/<name>/SKILL.md`), right after the front matter, so the model reads it every
time one of them runs. The maintenance skills `/caw-request`, `/caw-draft-prompt` and `/caw-new-request` get it only
through the product skill they already import (their first line `@workspace/rules/skills/<name>/SKILL.md`), never a
copy in `.claude/`.

```markdown
**MANDATORY, NON-NEGOTIABLE: a request delivers ready software.** It ends with the code, script, configuration, rule
or document it asks for, finished, together with the tests and validations that proved it, kept and documented where
the next change to that same item finds them. Those tests and validations are development, never part of running what
was delivered: they run only while a request creates, changes or fixes that item, on it and on what calls it. So:

- a script's tests never run before, after or inside a run of that script;
- a skill that calls a script (a merge, a promotion, a fix, an install) runs the script, never its tests;
- a hook's tests never run when the hook fires;
- a project's tests never run because its build, deploy or a merge of another project is used; they run when a request
  changes that project;
- a rule, a skill or a document checked while written is not checked again each time it is read or run.

What refuses at execution is a guard or a deterministic validation of the state it acts on, never a test of the
delivered item run again (`rules/quality.md` "Tests"). Every script a request creates or changes carries this whole
block, verbatim, in its header comment, followed by the path of its tests. The execution does what the request asks,
and nothing else.
```

**Where:** `workspace/rules/skills/request/SKILL.md`, `workspace/rules/skills/draft-prompt/SKILL.md`,
`workspace/rules/skills/new-request/SKILL.md`; and the lines of `workspace/rules/quality.md` "Tests" that say
otherwise (its "Promotions" runs suites of repos a promotion or a fix does not change), aligned with the block.
**Done when:** the block is the first thing of the body of the three product skills, identical in all three; no file of
`.claude/` repeats it; and no line of those three skills or of `workspace/rules/quality.md` "Tests" says otherwise.
**Out of scope:** the headers of the scripts that exist today: only a script a request creates or changes from now on
gets the block (assumed decision).
**Effort:** medium
