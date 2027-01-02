---
name: merge
description: "Take every ready work of this session's clones in .work/clones/, each into the one permanent branch its branch type gives (an ordinary branch into developer), through the gate, writing the CHANGELOG and moving its request to dev; several works enter one after the other, one review each, and end in one closing board. No parameter. A fix of qa or main (fix-qa/, fix-main/) and its way down are /bugfix's, never /merge's. It never promotes between environments and never deploys: /promote and /bugfix do. Only the person runs it: the model never invokes it, and the gate refuses its phase 2 unless the person typed /merge, alone, in this session."
disable-model-invocation: true
model: claude-opus-5-5
effort: high
---

**Immutable behavior.** Only the person runs it, typed alone, and it is the only way into `projects/`. It never promotes,
never deploys, and never takes a fix of `qa` or `main`: `/promote` and `/bugfix` do.

This command runs as a flow: a hook already started it when the person typed it, and its first step is in your context
(`FLOW`). No step there: `bash scripts/flow.sh where`; with no flow open, `bash scripts/flow.sh start merge -- $ARGUMENTS`.

- Do the step (`DO`) with what it gives (`DATA`), only by what it authorizes (`MAY`), then make the call of `THEN` with
  the true result. The answer is the next step. Go on to the end without stopping: the turn ends only at a question for
  the person, at their wait (they answer that you wait for their next message: `wait`, then `wait-person`), or at the
  end.
- The steps the program did (`DONE`) are done: never do them again, nor by another command.
- A question for the person goes through `/question`, with a recommendation; their answer is the result of that step.
- Refused twice for the same reason, or a step that does not fit the work: tell the person what failed. Never go around it.
- Reply in the person's language, plain and short.
- This flow never goes outside its steps, as the one of `/request` may: what a request left with no proof, or did outside
  its flow, is proven here, or nothing enters.
