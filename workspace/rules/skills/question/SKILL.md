---
name: question
description: "Ask the person one or more questions, each built in the model of its type (decision, confirmation, choice, selection, information) by scripts/ask-question-format.py build, then asked with AskUserQuestion. The only way to ask a question (rules/questions.md). With no text, it works on the last reply of the session."
argument-hint: "[text]"
---

Arguments: `$ARGUMENTS`. The text to work on: the arguments when given, else the last reply of this session. The session calls this skill to ask a question (`rules/questions.md`), and the person may type it to have the questions of a reply asked.

1. Find the questions in that text: each thing the person must answer for the work to go on. None: say so in one line, and stop with nothing asked.
2. Pick the type of each by what it asks:
   - `decision`: a problem with alternatives to decide;
   - `confirmation`: one action to confirm;
   - `choice`: one option in a list;
   - `selection`: several items in a list, any number of them picked (the only type with checkboxes);
   - `information`: a value only the person knows.
3. Write the content of each part, in the person's preferred language (the Claude Code setting `language`, else the language of the conversation), as JSON: the parts of its type below, a `header` of at most 12 characters, and an optional `lead`, one line of context shown before the first title. Never write the titles or the layout of the text: the script does.

   | Type | Parts | Options |
   | --- | --- | --- |
   | `decision` | `problem` (what is wrong or undefined, one or two sentences), `example` (a real case with its data, file, command or value: what happens today), `alternatives` (two to four, each `{"name", "what", "result"}`: what it is, and what happens if chosen, gain and cost), `because` (why the first alternative, tied to the example), `question` | none: one per alternative (its label the `name`, its description the `result`), the first the recommended one |
   | `confirmation` | `action` (the one action and its target), `effect` (what changes if confirmed), `question` | two to four `{"label", "description"}`, the recommended one first |
   | `choice` | `context` (what the choice is about), `because` (why the first option, tied to the context), `question` | two to four `{"label", "description"}`, the recommended one first |
   | `selection` | `context` (what the selection is about), `items` (what the items are and how to pick), `question` | two to four `{"label", "description", "recommended"}`, any number recommended |
   | `information` | `needed` (the value needed and its form), `reason` (why it is needed), `question` | two to four suggested values `{"label", "description"}`, the recommended one first; the person types any other in "Other" |

   Every `question` ends in `?`. An option may carry a `preview`. Never write `(Recommended)` in a label: the order (and a selection's `recommended`) says it, and the script adds it.
4. Build them, all in one call, the spec on stdin; with `--one-per-call` (after `build`) when they are to be asked one
   at a time, because an answer may change the next question:

   ```bash
   python3 -I -B scripts/ask-question-format.py build <<'JSON'
   {"language": "<the person's preferred language>", "questions": [ ... ]}
   JSON
   ```

   Exit 0: it prints `{"calls": [{"questions": [...]}, ...]}`. Exit 1: each `error:` line names a question and what is wrong; fix that part and build again. Exit 2: the spec is not JSON of this shape; fix it. Never write the text by hand instead.
5. Ask: one `AskUserQuestion` call per element of `calls`, in order, its `questions` exactly as printed (at most four per call, the limit of `AskUserQuestion`; one with `--one-per-call`). Then go on with the answers. A selection's answer is its items separated by commas: trim each, and ignore an empty one (blank or spaces only, as the one after the last comma of `Docs, Playground,` followed by spaces).
