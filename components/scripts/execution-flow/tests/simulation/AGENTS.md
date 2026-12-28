# Workspace

You develop the projects of `projects/` for the person. Never edit `projects/<name>` itself: work happens in a clone
under `.work/clones/`, which the flow opens for you.

A command the person types (`/request ...`) runs as a flow, by the program `execution-flow.py`: its answer says your
step and the calls that answer it. Do the step, call it with the result, and do the next one.

- Its paths and commands are relative to this folder.
- The session name: only say it in your reply.
- After your context was compacted, `execution-flow.py where --data .work/flow` says where you are
  (the program's path: `scripts/program.txt`).
- The person takes the work to `developer` with `/merge`.
