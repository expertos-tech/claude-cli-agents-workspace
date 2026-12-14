# Feature: the question skill polished after a test session

**Session:** rq-pontos-sessao | rq-question-polish

This prompt is a development environment; our only concern is the security of the data.

Target: both (the product and the maintenance), with no rule of the maintenance's own (the owner's answers,
2026-12-14): `/caw-question` runs the product's skill and `ask-question-format.py build`, only the command's name differs.

## 1. Objective

Three points the owner found in a test session of `/caw-question`, below in their words.

### Requested

The owner's words (pt-BR), from a test session of `/caw-question`:

> Melhorou mesmo: as cinco passaram pelo hook global sem nenhuma recusa, e o texto saiu inteiro do script, sem nada
> montado à mão.
>
> Se você quiser lapidar mais, vi três pontos no teste:
>
> - O texto da opção na decisão repete o que já está na pergunta. A descrição de cada alternativa é cópia do texto
>   dela ("o serviço assume…"), começa com minúscula e não mostra o resultado. Usar o "Resultado" ali diria mais na
>   hora de escolher.
> - O script agrupa as perguntas em blocos de quatro. Às vezes você quer as perguntas uma de cada vez, como hoje. Uma
>   opção do build para isso evitaria eu fugir do que ele devolve.
> - A resposta da seleção chega com sobra. O item vazio no fim ("…, Playground,  ") poderia ser ignorado por quem
>   interpreta a resposta.

In English: (1) in a decision, each option's description copies the alternative's `what`, which the question text
already shows, starts in lowercase and does not show the result: the result would say more when choosing; (2) `build`
always groups the questions in calls of four, and sometimes the questions should come one at a time: an option of
`build` for that keeps the session from departing from what it returns; (3) the answer of a selection comes with an
empty item at the end ("…, Playground,  "), which whoever reads the answer should ignore.

The code: `workspace/scripts/ask-question-format.py` (mode `build`) and its tests
`workspace/scripts/tests/test_ask_question_format.py`; the skill `workspace/rules/skills/question/SKILL.md`, with the
maintenance's layer `.claude/skills/caw-question/SKILL.md`.

## 3. Business rules

- BR-1: In a `decision`, `build` gives each option the alternative's `result` as its `description`, in place of its
  `what`, with its first character in uppercase when it is a lowercase letter. The label (the `name`, with
  `(Recommended)` after it on the first one), the question text (the Alternatives with `<name>: <what>` and
  `Result: <result>`) and the other four types do not change.
- BR-2: `build` takes one option, `--one-per-call`: each question goes in a call of its own, in order. Without it,
  the calls hold up to four questions, as today. Any other argument after `build` is a usage error (exit 2, nothing on
  stdout).
- BR-3: The skill (step 4) says when to pass `--one-per-call`: the questions are to be asked one at a time (an answer
  may change the next question); otherwise `build` with no option. Step 5 stays "one `AskUserQuestion` call per
  element of `calls`, in order".
- BR-4: The skill (step 5) says how to read a selection's answer: its items separated by commas, each trimmed, an
  empty item (blank or spaces only, as the one after the last comma of `Docs, Playground,` followed by spaces) ignored.
- BR-5: The script's docstring (`--help`) states BR-1 and BR-2; the maintenance's layer `caw-question` changes only if
  its Mapping row of `build` must name the option (it carries over as the product's command does).

## 4. Acceptance criteria

- AC-1: Given a `decision` spec with the alternatives `{"name": "Merge", "what": "the branch takes developer now",
  "result": "the branch gets the fixes of developer today"}` and `{"name": "Wait", "what": "the branch stays as it
  is", "result": "the fixes arrive at the next merge"}`, when `build` runs, then the options are
  `{"label": "Merge (Recommended)", "description": "The branch gets the fixes of developer today"}` and
  `{"label": "Wait", "description": "The fixes arrive at the next merge"}`, and the question text still holds
  `Merge: the branch takes developer now` followed by `Result: the branch gets the fixes of developer today`.
- AC-2: Given a `decision` whose `result` starts with a non-letter or an uppercase letter (`"3 files change"`,
  `"Ölçü stays"`), when `build` runs, then the description is the result unchanged.
- AC-3: Given a `choice` spec with an option `{"label": "Postgres", "description": "keeps the data on disk"}`, when
  `build` runs, then that option's description is `keeps the data on disk` (unchanged).
- AC-4: Given a spec of 5 questions, when `build` runs with no option, then `calls` holds 2 calls of 4 and 1
  questions, in order; when `build --one-per-call` runs on it, then `calls` holds 5 calls of 1 question each, in the
  spec's order, each question identical to the one built without the option.
- AC-5: Given `build --one-per-call` on a spec with an invalid question, then the exit is 1 with its `error:` line on
  stderr, nothing on stdout (as without the option).
- AC-6: Given `build --two-per-call` or `build --one-per-call extra`, when it runs, then the exit is 2, an `error:`
  line naming the unknown argument on stderr, nothing on stdout.
- AC-7: Given `ask-question-format.py --help`, when it runs, then the text names `--one-per-call` and says a
  decision's option description is its result.
- AC-8: Given `workspace/rules/skills/question/SKILL.md`, when read, then step 4 names `--one-per-call` and when to use
  it (BR-3), and step 5 says a selection's answer is split by commas with empty items ignored (BR-4).
- AC-9: The unit tests of `workspace/scripts/tests/test_ask_question_format.py` cover AC-1 to AC-6 and pass.

## 7. Out of scope

- Any change to `check`, the five models, their titles, the Alternatives text or the option rules of the hook.
- A mode or option of the script that parses answers: the answer is read by the session, by the skill's rule.
- A group size other than 4 or 1 (`--per-call <n>`).
- The rules of when to ask (`rules/questions.md`).

## 11. Steps and effort

### step1: the three points in the builder and the skill

Why: one small delivery in one script and one skill. Covers: BR-1 to BR-5, AC-1 to AC-9.

## Assumed decisions

- AD-1: Open: the description of a decision's option is the result alone, or the what with the result. Decided: the
  result alone. Reason: the owner says the what is already in the question text and the result says more when
  choosing.
- AD-2: Open: how the lowercase start is fixed. Decided: the builder uppercases the first character of the
  description, only in a decision's options. Reason: the owner named the decision's options; the other types'
  descriptions are the session's text as written.
- AD-3: Open: the form of the "one at a time" option. Decided: a command-line option of `build`,
  `--one-per-call`, not a field of the spec. Reason: the owner asked for "an option of the build"; it is how the
  call is grouped, not the content of a question.
- AD-4: Open: where the empty item of a selection's answer is ignored. Decided: in the skill's reading of the answer
  (step 5). Reason: the owner says "whoever reads the answer"; the script only builds the questions and never sees
  the answer.

## Execution

### step1: the three points in the builder and the skill (done)

- `5901c20` feat(scripts): `build` gives a decision's option the alternative's result as its description, its first
  letter in uppercase (`capitalized`, which leaves a letter whose uppercase is two characters as it is);
  `build --one-per-call` puts each question in a call of its own, any other argument after `build` exits 2; the
  skill's step 4 passes the option for questions asked one at a time, and its step 5 reads a selection's answer by
  commas, each item trimmed, an empty one ignored; the parts table and `workspace/scripts/README.md` name the result
  as a decision's description.
- `ff49c04` docs(changelog): the original `/question` entry of the group "Question models" of
  `workspace/CHANGELOG.md` adjusted, since that group is still unreleased (the root's edit undone after the review).
- `09e77f5` fix(scripts): the qa's findings: a decision whose result holds a capital past its first letter
  (`the API stays` gives `The API stays`), so a `.capitalize()` fails the tests; the usage error of `build` names only
  the unknown argument.

### Decisions while running

- The rules and criteria of this loose request were written by an `architect` subagent from the owner's words; the
  owner answered the target (`both`) and that the maintenance has no rule of its own. `.claude/skills/caw-question/`
  did not change: its Mapping row of `build` carries the option over (BR-5).
- The example of the empty item in the skill is written in words, since a code span cannot end in spaces (MD038).

### Deviations

- None.

### Acceptance criteria

- AC-1 to AC-6: proven by the unit tests `test_a_decision_option_describes_its_result`,
  `test_one_per_call_puts_each_question_in_its_own_call` and `test_another_build_argument_is_a_usage_error`, and the
  golden decision test updated to the results.
- AC-7: proven by the same usage test, which reads the help text.
- AC-8: proven by reading the skill: step 4 names `--one-per-call` and when, step 5 the reading of a selection.
- AC-9: proven: 85 unit tests passed.

### Checks

- `execute-before-commit.sh` on the stage's changes, then at level 1: the unit tests of `ask_question_format` (85),
  the scenarios of `caw-ask-question-format` (24), ruff and markdownlint of the changed files: passed.
- `execute-before-commit.sh` with the base `origin/developer`, then at level 3: `ask_question_format` (85) and
  `caw-ask-question-format` (24): passed.
- The qa of the merge (effort `high`, 12 mutants, 9 killed): one BLOCKER (no test that only the first letter
  changes; a `.capitalize()` mutant survived) and two FIXes; the BLOCKER and the usage-error FIX fixed in `09e77f5`,
  then the unit tests (85) and ruff of the fix passed; the default `per_call` of `build()`, which the command line
  never uses, left as it is.
- The review of the merge (effort `medium`): APPROVED, no BLOCKER and no WARNING; its FIX (product detail repeated
  in the root `CHANGELOG.md`) applied, the root's line back to its wording; its second FIX is the qa's unused
  default, left.
- The validations of `/caw-merge` (`tests/check.sh --merge`) run on the commit holding this block; their result is in
  the closing board.

### Warnings

- None.

### Left

- Nothing.
