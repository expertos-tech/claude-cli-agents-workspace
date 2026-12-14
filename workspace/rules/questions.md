# questions.md

How every question to the person is asked. `AGENTS.md` points at this file, so it applies in every session.

- Every question goes through the question skill, `/question`: the session gives it the type of each question and the content of each part, and the skill builds the text in the model of that type, in the person's preferred language, and asks it. Never call `AskUserQuestion` directly, and never write the models' titles by hand.
- A rule, a skill or an agent that says to ask a question in a model (a decision, a confirmation, a choice, a selection, an information question) means: ask it through `/question`, with that type.
- More than four questions at once: the skill asks them in calls of at most four, in order.
- The guard: the hook `scripts/ask-question-format.py check` refuses an `AskUserQuestion` out of its model and names `/question`; build the question again through the skill.
- The one exception: the boxes of the `assisted` mode (`rules/assisted.md`), which keep their own procedure.
