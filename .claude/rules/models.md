@workspace/rules/models.md

The sections below win where they differ; its `paths:` do not limit it here.

---

## Ignore from the product rule

- Models, the bullet on `rules/agents/settings.json` and `scripts/guard-subagent-model.sh`, and the hook that asks on
  Fable: no product hook runs here, so nothing sets a model for a call (CAW rules).
- Subagents, the rows of agents this repository does not have: `code-explorer`, `infra-engineer` and the analysts
  of `/normalize-projects`. The agents here are `.claude/agents/`; the four profiles among them are layers over the
  product's (`CLAUDE.md` "Layout").
- Brief, the `VERIFICATION:` line: this repository has no verification mode.

## Mapping

| Product | Here |
| --- | --- |
| the human | the owner |
| `rules/skills/*/SKILL.md` | `.claude/skills/caw-*/SKILL.md` |
| `rules/review.md`, `rules/git.md` "Work area" | `.claude/rules/review.md`, a clone of `bash tests/caw-work.sh open` |
| step, wave | stage (`process.md` step 4) |
| Functional gaps of a request | Gaps of a plan or request |
| Documentation | Docs in English |

## CAW rules

- Every subagent call states its model and its effort. A call that would inherit them is a mistake.
- The brief of the product's "Brief" holds here: the calling session reads, once per profile, the agent's layer of
  `.claude/agents/`, the product's agent file it points at and the layers of `.claude/rules/` that apply, and writes
  into the brief, as text, only what applies to the task: the rules of the maintenance's layer win over the
  product's there, as they do for the session.
- Effort `high` for hooks, the installer, security and risky actions; the effort of the stage otherwise.
- The rows of this repository, over the product's rows of the same agent:

| Task | Agent | Model | Effort |
| --- | --- | --- | --- |
| Scripts, hooks and their tests | `script-engineer` | claude-opus-5-5 | high for hooks and the installer, else medium |
| The pt-BR and es translations, once per cycle (`/caw-promote qa`) | `docs-writer`, one call | claude-sonnet-5-5 | medium |
