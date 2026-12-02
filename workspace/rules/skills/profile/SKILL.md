---
name: profile
description: "Run one task in exactly one profile, developer, architect, qa or reviewer (rules/agents/<profile>.md), in this session, on its own model, until the task ends; never a gate approval. Use only when the user asks."
argument-hint: "<developer|architect|qa|reviewer> <task>"
disable-model-invocation: true
model: claude-opus-5-5
effort: medium
---

Arguments: `$ARGUMENTS`. The first word is the profile, the rest the task. Reply in the language of the conversation.

1. The profile: `developer` (also `dev`), `architect`, `qa` or `reviewer` (`rules/models.md` "Profiles"). Refuse, doing nothing else, and list the four: no profile; an unknown one; more than one (`architect,qa`, `architect+qa`, or a task whose first word is another profile, `/profile architect qa ...`): one run, one profile. No task: ask for it in one line and stop.
2. Read `rules/agents/<profile>.md` in full and work as it says, in this session (never a subagent of the same profile), on this session's model, for this task only. Its limits hold: the qa and the reviewer never change a file; the developer changes a project or a POC only in a clone (`AGENTS.md` "Where work happens"); the architect proposes and the human decides, and it may ask here. Another profile enters only as a subagent, with a brief that carries none of this session's context (`rules/models.md` "Brief").
3. `reviewer`: the first line of the reply says it is not a gate approval: `/merge` keeps its own review. When this session wrote or changed the code it reviews (an edit or a commit of it in this conversation), the same line says it is not an independent review either, and that a new session gives one.
4. `qa`, in a session that worked on the code it tests: say in one line that its result is not independent, and that a new session gives an independent one.
5. The last line of the reply: profile `<profile>` ended. Before it, one line recommends a new session for the next task. From the next message on the session works as before, with no profile.
