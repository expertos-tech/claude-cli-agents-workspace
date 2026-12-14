# Feature: question models by type, asked through one question skill

**Session:** rq-question-skill | rq-question-models

This prompt is a development environment; our only concern is the security of the data.

Built from section 2 of the plan `product-use-fixes`. Target: the product and the maintenance, with no rule of the
maintenance's own: the maintenance runs the product's hook and skill, and only the command's name differs.

## 1. Objective

Today every question Claude asks with `AskUserQuestion` must follow the decision format. A simple confirmation looks
like a problem, and any checkbox selection outside the header exemptions (`Tools`, `Stacks`, `Round`, `Link`) is
refused: the repository selection of `/changelog-update` fails with "missing titles". Each kind of question gets a model
of its own. Every question is asked through one skill, `/question` in the product and `/caw-question` in the
maintenance, which builds the text in its model, so the format never depends on the model's writing.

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
  recognized; when it recognizes none, it shows the decision template. No header is exempt: the selections of
  `/run-tools`, `/my-docker`, `/import-workspace` and `/changelog-update` follow the selection model, and the link
  question of `/import-workspace` follows the choice model. Only the ASSISTED boxes stay unchecked.
- BR-3: The question skill. The session calls it to ask a question, and the person may type it. It works on the text
  it is given. With no text, it works on the last reply of the session. It finds the questions in that text; when it
  finds none, it says so in one line and stops. For each question, the session gives the type and the content of each
  part. The skill builds the text in the model of that type and in the person's preferred language, then calls
  `AskUserQuestion`.
- BR-4: The rule: the product and the maintenance never call `AskUserQuestion` directly, and every question goes
  through the question skill. One rule file of the product holds it, and the product's `AGENTS.md` points at it with
  `@`. The root `CLAUDE.md` points at the maintenance's layer of that rule, which only maps `/question` to
  `/caw-question`. Every skill, rule, agent and hook text of the product and of the maintenance that tells the session
  to call `AskUserQuestion` names the question skill instead. This includes the maintenance's session-start questions
  about the language and about root or global.
- BR-5: The hook no longer puts the format in the context at session start, nor the reminder on each prompt: the rule
  of BR-4 and the skill replace them. Its check stays as the guard. Its refusal names the question skill of the
  installation: `/question` in a workspace and `/caw-question` at the maintenance root. The `global` copy in the user
  settings names none, because other projects have no skill (assumed decision).

## 4. Acceptance criteria

- AC-1: Given a question in each of the five models, in English, Portuguese and Spanish, when the hook checks it, then
  it passes. Given a text with the titles of no model, then it is refused with the decision template.
- AC-2: Given a `multiSelect` with the decision titles, when it is checked, then it is refused, naming the selection
  model and showing only its template.
- AC-3: Given the repository selection of `/changelog-update` and the selection of `/run-tools`, both in the selection
  model and with any header, when they are checked, then they pass.
- AC-4: Given a reply of the session that ends with two questions in prose, when the person types `/question`, then one
  `AskUserQuestion` call shows both, each in the model of its type, and the hook lets it pass.
- AC-5: Given a reply with no question, when `/question` runs, then it says so in one line and asks nothing.
- AC-6: Given a new session in an installed workspace or at the maintenance root, when it starts and the person
  prompts, then the hook adds nothing to the context, and the rule is reached from `AGENTS.md` or from the root
  `CLAUDE.md`.
- AC-7: Given the same input, when `/question` and `/caw-question` build the question, then the text is identical.
- AC-8: Given `workspace/` and `.claude/`, when they are searched for an instruction to call `AskUserQuestion`, then
  none is found outside the question skill, its rule and the ASSISTED boxes.

## 7. Out of scope

- The other items of the plan `product-use-fixes`: the session name, `guard-bash`, the other fixes, the user experience
  and the improvements of `custom/`.
- The ASSISTED boxes (`rules/assisted.md`), which keep their own procedure.

## 11. Steps and effort

### step1: the five models checked by the hook

Why: a hook, and the procedures' selections must follow it in the same step. Covers: BR-1, BR-2, AC-1, AC-2, AC-3.

### step2: the question skill and its rule

Why: the last stage, on top of the models; it changes every text that asks and the hook's modes. Covers: BR-3,
BR-4, BR-5, AC-4, AC-5, AC-6, AC-7, AC-8.

## Assumed decisions

- Open: the Spanish titles. Decided: those of BR-1. Reason: the owner approved the English and Portuguese ones.
- Open: the options of each model. Decided: in the decision, choice and confirmation models, the recommended option
  comes first, with "(Recommended)" in its label. In the decision and choice models, the Recommendation starts with
  that option's name. In a selection, any number of items may carry "(Recommended)". In a request for information, the
  options are suggested values, the first one recommended, and the person types anything else in "Other". Reason: the
  rule the decision model has today, extended.
- Open: more than four questions in one reply. Decided: asked in calls of at most four, in order. Reason: the limit of
  `AskUserQuestion`.
- Open: the refusal of the `global` copy. Decided: the template only, with no skill named. Reason: outside this
  repository, a session has no question skill.
- Open: acceptance criteria. Decided: AC-1 to AC-8, derived from the BRs. Reason: the plan brings only the rules.

## Authorizations

- Authorized: the question hook loses its session-start and per-prompt modes, and its check stays. Reason: the owner
  moved the rule into the question skill and into `AGENTS.md` and `CLAUDE.md`.
