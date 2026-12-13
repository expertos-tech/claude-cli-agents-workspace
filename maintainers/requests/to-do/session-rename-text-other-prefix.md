# A session name given as text keeps a leading word of another kind

**Session:** rq-rename-prefix | rq-text-prefix

This prompt is a development environment; our only concern is the security of the data.

**What:** `session-rename.py text` strips a leading `rq-` or `fix-` from the text whatever its `--kind`, so a name
whose first word is "fix" loses it: `text --kind rq 'fix quando'` records `rq-quando`, while the hook names
`/request [fix] quando ...` `rq-fix-quando`, and `/rename-workspace 'fix login sso'` gives `rq-login-sso`. Only the
prefix of the kind given is stripped, so a text already written as the name does not double it. The maintenance gets
the same through `tests/caw-session-name.py text`, with no code of its own.
**Where:** `workspace/scripts/session-rename.py` and its unit tests; a scenario in `tests/test-caw-session-name.py`.
**Done when:** `text --kind rq 'fix quando'` records `rq-fix-quando`, `text --kind rq 'rq-login sso'` records
`rq-login-sso`, `text --kind fix 'fix-login'` records `fix-login`; the same through `tests/caw-session-name.py text`;
the proofs of the areas, `bash tests/check.sh --part product --base origin/developer --i18n-pending` and
`python3 tests/test-caw-session-name.py`, pass.
**Out of scope:** the suggestions read from a request's `**Session:**` line.
**Effort:** high
