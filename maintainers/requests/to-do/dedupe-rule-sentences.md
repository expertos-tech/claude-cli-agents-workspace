# The product rules state each sentence once: the Docker network box, the commit of a move in custom/, the brief line of the agents

**Session:** rq-dedupe-rules | rq-rule-sentences

This prompt is a development environment; our only concern is the security of the data.

Source: the search for duplicates of `product-urgent-fixes` AC-24, at its merge: sentences of 100 characters or more
held by more than one product rule.

**What:** Keep each of these sentences in one place and have the others point at it with a line `@<path>`
(`workspace/AGENTS.md` "Pointers"), or name its section, with nothing of its content lost:

- the Docker network box of `up` (its `fix`, the restart with `--yes`, the command for a terminal outside Claude Code),
  in `workspace/rules/git.md` "Waves" and the skills `docker-deploy`, `my-docker` and `run-tools`;
- the commit of a move in `custom/` (`--root custom`, the sha of the move, the branch of `custom/`), in the skills
  `draft-prompt` and `request`;
- the line "As a subagent, what of them applies to your task comes in your brief as text" in six agents of
  `workspace/rules/agents/`.

**Where:** those files of `workspace/rules/`; the maintenance follows through its layers.
**Done when:** a search of the product rules for a sentence of 100 characters or more held by two files finds none of
these; each place still says what to do, by its pointer.
**Effort:** medium
