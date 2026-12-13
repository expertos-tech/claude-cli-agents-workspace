# session-env

The session environment: it puts a git facade first on the `PATH` of a session of an AI agent, so every `git` the
session runs goes through the facade. A git facade is a folder holding an executable named `git`, a wrapper that
stands in for git; both the facade and the session's environment file come as input.

- It appends one line, `export PATH=<facade>:"$PATH"`, to the environment file the session sources before each
  command.
- Once per environment file: a file that already holds the line is left as it is.
- With the facade missing (no folder, or no executable `git` in it), it writes nothing and says so.
- It never changes the shell profile of the machine: it writes only the file it is given, and refuses one named as a
  shell profile (`.bashrc`, `.profile`, `.zshrc`...).

How to run it: [./docs/guide/session-env.md](../docs/guide/session-env.md).

## What it holds

| File | What it is |
| --- | --- |
| `./session-env/session-env.py` | The entry: one file, standard library only |
| `./session-env/test-session-env.sh` | Its tests: scenarios in throwaway folders (an `acme` facade) |

## Not met yet

What the rules of [./docs/architecture.md](../docs/architecture.md) and
[./docs/components.md](../docs/components.md) ask and this component does not do yet:

- Its tests create their throwaway folders with `mktemp -d`, in the system's temporary folder: they stay inside
  `./tmp/` only when the caller sets `TMPDIR` to a folder there.
