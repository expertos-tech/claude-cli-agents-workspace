# Functional request: name the session of a request typed as text

**Session:** rq-loose-request-name | rq-loose-request-session

This prompt is a development environment; our only concern is the security of the data.

## 1. Objective

A session that runs `/request` (`/caw-request` here) with a request typed as text, a loose request, is named
`rq-<words>` from that text when the prompt is sent, as one given a request file is, and keeps that life to its end:
`rq-done-<words>` at its closing board and `rq-closed-<words>` at the merge. The fix lives in the product's
`workspace/scripts/session-title.py`, reusing the words `/bugfix` already takes from a description; the maintenance
gets it through `tests/caw-session-name.py` with no code of its own.

The owner asked, as a loose request of `/caw-request`: when `/request` (in the maintenance, `/caw-request`) receives direct text instead of a request name or
file, the session is not renamed when the execution starts.

Observed: `/caw-request <that text>` left the session that ran it as `caw-01` (the
numbered name), not `rq-<words>`.

Found in the code: `request_argument` of `workspace/scripts/session-title.py` returns `None` for an argument of more
than one word, so `request_life` gives no life and the hook falls back to the numbered name. `/bugfix` already names a
session from a description (`fix_life`, `session-rename.py description_suggestions`). The maintenance calls the same
code through `tests/caw-session-name.py` with its profile (`caw-request`).

## 3. Business rules

- BR-1. What the argument of `/request` is, decided by the hook on the prompt (typed, or the expanded form with its
  `<command-args>`):
  - none: `.work/request.md`, as today;
  - one word: a request name or a path, as today (found: named from the file; not found: no rename, since the skill
    reports it and stops);
  - two words or more, the first starting with `-` (`--drop <name> [reason] [--by <name>]`, any option): an option,
    never text: no rename;
  - two words or more, the first a request the skill resolves (a name of the index, a file of the profile's
    `request_places`, a path with `/`): named from that file, the rest of the words ignored by the name;
  - otherwise two words or more: text, a loose request.
- BR-2. A loose request is named like `/bugfix` names a fix from a description: the product's
  `session-rename.py description_suggestions` of the whole text (normalized to lowercase ASCII, the `STOP_WORDS` left
  out, the first two words, then the first three), each `rq-<words>`, with the choice of a request file: the first
  suggestion no other running session holds, the one the session already has first. The life recorded is kind `rq`,
  those words, and no request file.
- BR-3. Text that gives no words (only stop words, punctuation or symbols): no life, so the session keeps its name, as
  `/bugfix` does.
- BR-4. Every suggestion held by another running session: the held case of a request file, unchanged: no rename, the
  state records kind `rq` with no words, and the model tells the person and asks for a new name
  (`session-rename.py text`, which then becomes the session's words).
- BR-5. After the start, the life is the session's: `done` gives `rq-done-<words>`, `closed` with no `--request` gives
  `rq-closed-<words>`, both from the store, with no request file needed.
- BR-6. The request file a loose request becomes (the product's `custom/requests/to-do/<name>.md` before any code; the
  maintenance's `.work/requests/<file>` and then the `maintainers/requests/` file `/caw-merge` writes from it) carries a
  `**Session:**` line whose first suggestion is the name the session has (`rq-<words>`, with its suffix when it took
  one), so `closed --request <name>` at the merge gives the same `rq-closed-<words>` from any session. The skills that
  write that file say so: `workspace/rules/skills/request/SKILL.md` (its first paragraph, which today speaks only of a
  request file, and the loose request of step 4), `.claude/skills/caw-request/SKILL.md` "A loose request" and the step
  of `/caw-merge` that writes the request from it.
- BR-7. The maintenance behaves exactly as the product with its profile: `/caw-request <text>` gives the same
  `rq-<words>` as `/request <text>`, through `tests/caw-session-name.py`; `/request` typed in the maintenance names
  nothing, as today. No `caw-` script or rule is added.
- BR-8. The docstrings that describe the names (`session-title.py`, its `request_argument` and `request_life`;
  `tests/caw-session-name.py`) say the text case, in the same change.

## 4. Acceptance criteria

- AC-1 (`test_session_title.py`). `/request [fix] quando um request recebe um texto direto ele não muda o nome do
  request quando inicia a execução`, with no session holding it, renames the session `rq-fix-quando` and records kind
  `rq`, words `fix-quando`, no request; the expanded form with the same `<command-args>` gives the same.
- AC-2 (`test_session_title.py`). With `rq-fix-quando` held by another running session, the same prompt gives
  `rq-fix-quando-request`; with both held, no title, the held note in the context, and the state kind `rq` with no
  words.
- AC-3 (`test_session_title.py`). `/request` with no argument, with a bare name of the index, with a path, and with one
  word that is no request behave as before (the existing tests pass unchanged; the last renames nothing).
- AC-4 (`test_session_title.py`). `/request --drop add-login no longer needed` and `/request --status` rename nothing.
- AC-5 (`test_session_title.py`). `/request add-login please resume`, `add-login` a request of the index with a
  `**Session:**` line, takes the name of that line, not of the text.
- AC-6 (`test_session_title.py`). `/request a the de` (no word left) renames nothing and records no life.
- AC-7 (`test_session_rename.py`). A session whose state is kind `rq`, words `fix-quando`, no request: `done` records
  `rq-done-fix-quando`, `closed` records `rq-closed-fix-quando`; `closed --request <file>` of a file whose
  `**Session:**` line starts with `rq-fix-quando`, from another session, records `rq-closed-fix-quando`.
- AC-8 (`tests/test-caw-session-name.py`). `/caw-request The login fails on Safari` names the session
  `rq-login-fails` through the wrapper; its `done` and `closed` give `rq-done-login-fails` and `rq-closed-login-fails`;
  `/request The login fails on Safari` in the maintenance renames nothing.

## 7. Out of scope

- Other words for a name than `/bugfix`'s (a leading tag such as `[fix]` kept as a word; no new stop words).
- Writing, moving or indexing the loose request's file beyond its `**Session:**` line (the skills' flow stays as it
  is).
- The `works` lookup (`index status` showing the session of a request) for a session whose life has no request file.
- `/bugfix`, `/promote`, `/draft-prompt`, `/new-request` and the numbered names.

## 11. Steps and effort

### step1: the session name of a request typed as text

The product's naming, its tests, the maintenance's wrapper scenario, and the skills and docs that write the loose
request's `**Session:**` line. Covers BR-1 to BR-8 and AC-1 to AC-8.

## Execution — 2026-12-10, merged into developer (this merge)

- **Done:** step 1: `request_life` of `workspace/scripts/session-title.py` names a `/request <text>` from the words of
  the text with `description_suggestions`, as `/bugfix` does; an option, a request followed by text and a text with
  no words keep their behavior; the docstrings of `session-title.py` and `tests/caw-session-name.py`; the product's
  `/request` skill, `/caw-request` and `/caw-merge` write the `**Session:**` line of the loose request's file; the
  usage and maintenance docs name the text case (1908647, which holds the code too under a `docs(skills)` title: the
  first commit's message was refused by `caw-work.sh run`, which read `/request <text>` as a path, and a pushed
  commit is never amended); the changelogs (73a2bd7); `request-format.py` takes two words or more in each
  suggestion of the `**Session:**` line, since this very file carries first the name its session took (6230762).
- **Decisions taken while running:** the case `/request a.md and more` left the list of prompts that name nothing in
  `test_session_title.py`: by BR-1 a request followed by text takes the request's name (AC-5); `text --kind rq` strips
  a leading `fix-` of the text given (pre-existing `strip_kind`), so this session took `rq-loose-request-name` by
  hand, the bug having left it `caw-01`; from the qa of the merge, a first word that names a file (a `/` or `.md`)
  and is not found, with text after it, names nothing, as `/request` reports that path missing and stops (BR-1
  left it open), and AC-1's expanded form is proven through the hook.
- **Deviations:** a first word that names a file (a `/` or `.md`) and is not found, with text after it, names nothing
  (the qa's decision above; BR-1 left it open); the docstring of `request_argument` (BR-8) is unchanged: it still
  says what that function returns, and the text case lives in `request_life`, whose docstring says it.
- **Acceptance criteria:**
  - AC-1, AC-2: proven by `test_a_request_typed_as_text_names_the_session_from_its_words`
    (`test_session_title.py`).
  - AC-3: proven: the existing tests of `test_session_title.py` pass, the one case above moved to AC-5.
  - AC-4, AC-5, AC-6: proven by `test_a_request_argument_of_one_word_an_option_or_no_words_is_no_text`.
  - AC-7: proven by `test_a_loose_request_ends_with_the_words_of_its_text` (`test_session_rename.py`).
  - AC-8: proven by `test_a_request_typed_as_text_names_the_session_to_its_end` (`tests/test-caw-session-name.py`).
- **Checks:** recorded through `bash tests/caw-work.sh run`, on the last code (4b314b1): on b0f1231,
  `python3 tests/test-caw-session-name.py` (hook-session-name) and
  `bash tests/check.sh --part product --base origin/developer --i18n-pending` (product-scripts); on a13bf11,
  `bash tests/test-install.sh` (installer, run by the owner); the product's unit tests `test_session_*.py` (118) and
  `test_request_format.py` (12).
- **Warnings:** none.
- **Left:** nothing.
