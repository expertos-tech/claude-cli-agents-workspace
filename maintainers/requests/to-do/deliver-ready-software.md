# The skills that plan and run a request state, at their top, that a request delivers ready software

**Session:** rq-ready-software | rq-delivery-rule

This prompt is a development environment; our only concern is the security of the data.

**What:** Add the block below, verbatim, as the first lines of the body of the product skills `request`, `draft-prompt`
and `new-request` (`workspace/rules/skills/<name>/SKILL.md`), right after the front matter, so the model reads it every
time one of them runs. The maintenance skills `/caw-request`, `/caw-draft-prompt` and `/caw-new-request` get it only
through the product skill they already import (their first line `@workspace/rules/skills/<name>/SKILL.md`), never a
copy in `.claude/`.

```markdown
**MANDATORY, NON-NEGOTIABLE: a request delivers ready software.** It ends with the code, script, configuration, rule
or document it asks for, finished, together with the tests and validations that proved it, kept and documented where
the next change to that same item finds them. Those tests and validations run only while this request builds, changes
or fixes what it asks for, and only on that and on what calls it; they never become a run that a later request, a
merge, a promotion or a fix repeats without changing that item (`rules/quality.md` "Tests"). The execution does what
the request asks, and nothing else.
```

**Where:** `workspace/rules/skills/request/SKILL.md`, `workspace/rules/skills/draft-prompt/SKILL.md`,
`workspace/rules/skills/new-request/SKILL.md`.
**Done when:** the block is the first thing of the body of the three product skills, identical in all three; no file of
`.claude/` repeats it; and no other line of those three skills says otherwise.
**Effort:** medium
