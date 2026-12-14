# Feature: question models by type, checked by the question hook

**Session:** rq-question-models | rq-models-hook

This prompt is a development environment; our only concern is the security of the data.

Built from section 2 of the plan `product-use-fixes`, part 1 of 2; part 2 is the request `question-skill`. Target: the
product and the maintenance, with no rule of the maintenance's own: the maintenance runs the product's hook.

## 1. Objective

Today every question Claude asks with `AskUserQuestion` must follow the decision format. A simple confirmation looks
like a problem, and any checkbox selection outside the header exemptions (`Tools`, `Stacks`, `Round`, `Link`) is
refused: the repository selection of `/changelog-update` fails with "missing titles". Each kind of question gets a model
of its own, checked by the question hook.

## 3. Business rules

- BR-1: Five models, each with its own titles, in this order:
  - decision, the current one: Problem identified, Example, Alternatives, Recommendation, Decision;
  - confirmation of one action: Action, Effect, Confirmation;
  - choice of one option in a list: Context, Options, Recommendation, Choice;
  - selection of several items, the only model of a `multiSelect`: Context, Items, Selection;
  - request for information: Information needed, Reason, Question.
  The titles are recognized in English, Portuguese (Problema identificado, Exemplo, Alternativas, Recomendação, Decisão;
  Ação, Efeito, Confirmação; Contexto, Opções, Escolha; Itens, Seleção; Informação necessária, Motivo, Pergunta) and
  Spanish (assumed decision: Acción, Efecto, Confirmación; Contexto, Opciones, Recomendación, Elección; Elementos,
  Selección; Información necesaria, Motivo, Pregunta). The last title holds the question and ends in `?`.
- BR-2: The question hook recognizes the model by its titles. It refuses a question that fits no model, and a
  `multiSelect` outside the selection model. Its refusal names what is wrong and shows only the template of the model
  recognized; when it recognizes none, it shows the decision template. The reminder on each prompt names the five
  models in one line. No header is exempt: the selections of `/run-tools`, `/my-docker`, `/import-workspace` and
  `/changelog-update` follow the selection model, and the link question of `/import-workspace` follows the choice
  model. Only the ASSISTED boxes stay unchecked.

## 4. Acceptance criteria

- AC-1: Given a question in each of the five models, in English, Portuguese and Spanish, when the hook checks it, then
  it passes. Given a text with the titles of no model, then it is refused with the decision template.
- AC-2: Given a `multiSelect` with the decision titles, when it is checked, then it is refused, naming the selection
  model and showing only its template.
- AC-3: Given the repository selection of `/changelog-update` and the selection of `/run-tools`, both in the selection
  model and with any header, when they are checked, then they pass.

## 7. Out of scope

- The question skill (`/question`, `/caw-question`), its rule, and the end of the hook's session-start and reminder
  modes: the request `question-skill`.
- The other items of the plan `product-use-fixes`.
- The ASSISTED boxes (`rules/assisted.md`), which keep their own procedure.

## 11. Steps and effort

### step1: the five models checked by the hook

Why: a hook, and the procedures' selections must follow it in the same step. Covers: BR-1, BR-2, AC-1, AC-2, AC-3.

## Assumed decisions

- Open: the Spanish titles. Decided: those of BR-1. Reason: the owner approved the English and Portuguese ones.
- Open: the options of each model. Decided: in the decision, choice and confirmation models, the recommended option
  comes first, with "(Recommended)" in its label. In the decision and choice models, the Recommendation starts with
  that option's name. In a selection, any number of items may carry "(Recommended)". In a request for information, the
  options are suggested values, the first one recommended, and the person types anything else in "Other". Reason: the
  rule the decision model has today, extended.
- Open: acceptance criteria. Decided: AC-1 to AC-3, derived from the BRs. Reason: the plan brings only the rules.

## Execution — 2026-12-14, merged into developer

- step1: `6e582eb` feat(scripts): the question hook (`workspace/scripts/ask-question-format.py`) holds the five models
  as data (decision, confirmation, choice, selection, information), recognizes the model by its titles in English,
  Portuguese and Spanish, checks each one's structure and option rule, refuses a `multiSelect` outside the selection
  model and shows only the template of the model it recognized (the decision's when none); the header exemptions are
  gone, only an ASSISTED box passes unchecked; `context`, `remind` and `--help` describe the five models. The
  selections of `/run-tools`, `/my-docker`, `/import-workspace` and `/changelog-update` point at the selection model,
  the link question of `/import-workspace` at the choice model; the hook's description in `docs/hooks.md`,
  `docs/maintenance.md`, `workspace/README.md` and `workspace/scripts/README.md`. `50a3cd3` docs(changelog).
  `5cbc672` fix(scripts), the qa's FIX at the merge: a `multiSelect` whose only title is one the choice and the
  selection models share (Context) is named by the selection titles it misses, not as the choice model.
- Decisions taken while running: the model is the one with the most of its titles present, a tie going to the one
  whose last title is present; a single-select question written in the selection model is not refused (BR-2 refuses
  only a `multiSelect` outside it); a `multiSelect` with no titles is shown the selection template. The maintenance's
  wrapper (`tests/caw-ask-question-format.py`) is unchanged: it loads the product's hook. The translations of
  `docs/hooks.md` wait for `/caw-promote qa` (`.claude/rules/docs.md`).
- Acceptance criteria: AC-1 proven (`test_ask_question_format.py`, `ModelTests`: the five models in three languages
  pass, a text of no model is refused with the decision template); AC-2 proven (`MultiSelectTests`); AC-3 proven
  (`ExemptionTests`: the selections under the headers Tools, Stacks, Round, Repos and Pick pass in the selection model).
- Checks: at the merge, what `execute-before-commit.sh` named with the base `origin/developer`, passed on `50a3cd3`:
  `python3 -I -B -m unittest discover -s workspace/scripts/tests -p test_ask_question_format.py` (60 tests) and its
  call site `python3 -I -B tests/test-caw-ask-question-format.py` (23); after the FIX, the same two passed again on
  its changes (61 and 23 tests), with the Python lint; the lint of the changed Markdown passed in the
  stage; the validations of the merge in phase 1.
- Review: the qa of the merge traced AC-1, AC-2 and AC-3 to tests that fail when the rule breaks, with no finding
  but the FIX above; the reviewer's verdict is in the closing board of `/caw-merge`.
- Warnings: none.
- Left: the request `question-skill` (part 2: the `/question` skill and the end of the hook's `context` and `remind`).
