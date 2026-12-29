# The commit message given to run is text, not a path

**Session:** rq-run-message | rq-commit-message

This prompt is a development environment; our only concern is the security of the data.

**What:** `bash scripts/caw-work.sh run <work> -- git commit` checks every argument as a path, the value of `-m` and
`--message` included, so a message that starts with `/` or `~`, or whose `..` climbs out of the clone, is refused as
"a path outside the clone": a second paragraph `-m "/request <text> names the session"` is. The message is text:
`-m <text>`, `-m<text>`, `--message <text>`, `--message=<text>` and the `-m` of a short-option cluster
(`-am <text>`) are never checked as a path; `-F` and `--file`, and every other argument, keep their check.
**Where:** the argument check of `run` in `scripts/caw-work.sh`, and its scenarios in `tests/test-caw-work.sh`.
**Done when:** `run <work> -- git commit -m "fix: x" -m "/request <text> names the session"` and
`run <work> -- git commit -m "~ and ../../x"` commit; `run <work> -- git commit -F /etc/hostname` and a path outside
the clone after `--` are still refused; the tests `workspace/scripts/execute-before-commit.sh` names for its changes
pass.
**Effort:** high
