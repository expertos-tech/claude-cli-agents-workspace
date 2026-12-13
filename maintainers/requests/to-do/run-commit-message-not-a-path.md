# The commit message given to run is text, not a path

**Session:** rq-run-message | rq-commit-message

This prompt is a development environment; our only concern is the security of the data.

**What:** `bash tests/caw-work.sh run <work> -- git commit` checks every argument as a path, the value of `-m` and
`--message` included, so a message holding a word that starts with `/` (`/request <text>`) is refused as "a path
outside the clone". The message is text: `-m <text>`, `-m<text>`, `--message <text>`, `--message=<text>` and the
`-m` of a short-option cluster (`-am <text>`) are never checked as a path; `-F` and `--file`, and every other
argument, keep their check.
**Where:** the argument check of `run` in `tests/caw-work.sh`, and its scenarios in `tests/test-caw-work.sh`.
**Done when:** `run <work> -- git commit -m "fix: /request <text> names the session"` commits; `run <work> -- git
commit -F /etc/hostname` and a path outside the clone after `--` are still refused; the proof of the area,
`bash tests/test-caw-work.sh`, passes.
**Effort:** high
