---
name: bug-report
description: "Report a problem of the workspace: what the person says happened, with the time, the session, the operation running, the exact version, the last errors and the operating system, in a Markdown report of the custom layer ready to send to the product, with no secret; --gather <since> [<until>] puts the reports of a period in one document ordered by severity, ready to become a plan. Works with the usage log on or off. Use only when the user asks."
argument-hint: "<what happened> | --gather <since> [<until>]"
disable-model-invocation: true
model: claude-opus-5-5
effort: medium
---

Arguments: `$ARGUMENTS`. `python3 -I -B scripts/bug-report.py` does the work (`--help`: what a report holds, where it goes, how it is cleaned); this skill only talks to the person and calls it. Never write or edit a report by hand, never paste a secret, or a value of `custom/env/` into a command, and never send a report anywhere: the person sends it.

## A report

1. No text: ask what happened, in one question, and stop until the answer.
2. The severity, from the text (ask only when it cannot be told): `critical` (data lost, a secret exposed, every work blocked), `high` (an operation of a skill cannot finish), `medium` (a wrong result with a way around it), `low` (a wording, a slowness, a cosmetic problem).
3. Run `python3 -I -B scripts/bug-report.py write --text '<text>' --severity <severity> [--operation </skill>]`, the text in single quotes (each `'` inside it written `'\''`), `--operation` the skill that was running when it happened, when this session knows it (none: the script reads it from the usage log when it is on). It prints the path of the report. Exit 1: show its message (a report that cannot be read or written).
4. The context: one subagent (model `claude-sonnet-5-5`, effort `medium`; record it first, `python3 -I -B scripts/run-record.py agent --root . --type general-purpose --model claude-sonnet-5-5 --effort medium`) is given the path of the report and what this session knows of the moment, in a few plain lines: what it was doing, the command that failed and its error message as it was shown, the last refusals. It reads the report and adds at most five lines, each with `python3 -I -B scripts/bug-report.py context <path> --line '<line>'` (each line cleaned by the script), and changes nothing else. It never adds a prompt of the person other than the text, a value of a file of `custom/env/`, or a whole output.
5. Read the report for the name of a company, a customer or a project (`rules/security.md` "Warnings", case 1): it leaves the machine when the person sends it. Then reply: the path of the report, its severity and what it holds (one line per section), and that the person sends it to the product as it is, or keeps it for `/bug-report --gather`. The report is the person's: it stays in `custom/bug-reports/` until the person deletes it.

## Gather

`/bug-report --gather <since> [<until>]` (dates `YYYY-MM-DD`; `<until>` default today): run `python3 -I -B scripts/bug-report.py gather --since <since> [--until <until>]` and reply with the path it prints and its table (severity, time, title), or that there is no report in that period. The document is ready to become a plan: `/draft-prompt <its path>`.
