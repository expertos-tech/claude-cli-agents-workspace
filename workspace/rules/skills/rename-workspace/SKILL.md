---
name: rename-workspace
description: "Rename this session <tag>-rq-<text> (rq-<text> in a workspace with no tag), the text in lowercase ASCII with no accents and its words joined by hyphens, with -02, -03... when a running session holds that name; it opens nothing, and offers a clone with a branch of the same words. Use only when the user asks."
argument-hint: "<text>"
disable-model-invocation: true
model: claude-opus-5-5
effort: low
---

Arguments: `$ARGUMENTS`, the text of the new name, any number of words (`Ajuste do Login SSO`). Empty: ask for it in one line and stop. Reply in the person's language.

1. Run `python3 -I -B scripts/session-rename.py text '<text>'`, the text in single quotes (each `'` inside it written `'\''`). It records `<tag>-rq-<text normalized>` (`acmep-rq-ajuste-do-login-sso` in the workspace of tag `acmep`; with no tag, `rq-ajuste-do-login-sso`), with `-02`, `-03`... when a running session holds it, and prints `wanted: <name>`; the hook `scripts/session-title.py` applies it, with the same effect as `/rename`. Exit 0: right after it, launch a background subagent (model haiku, effort low, the prompt `Rename trigger, just say Ok` and nothing else); its end fires the hook, which applies the name in a few seconds. Its report gets no answer: the line below already confirms the name. Exit 1 or 2: no trigger. Exit 2: the text has no letter or digit, so ask for another one. Exit 1: say its message; nothing is renamed.
2. It opens nothing: no clone, no branch, no commit, because a rename changes no repository. End with this message, in the person's language, `<name>` the name printed and `<words>` that name without its `<tag>-rq-` (`rq-` with no tag), its suffix included (`ajuste-do-login-sso-02`):

   ```text
   Session renamed to <name>.
   This session created no branch. To go on in a new branch, ask for it, for example: "create a branch".
   I open a clone in .work/clones/ with the branch feat/<words>.
   ```

3. Asked for the branch: open it as `/request` does (`rules/git.md` "Work area"): `bash scripts/aiwp-cmds.sh open <yyyy-mm-dd>-<words> <repo> --branch <type>/<words>` (the same `<words>`, suffix included), `<type>` from what the person asks (`feat` by default), the project from the person or, when it is unclear, one question. From then on the session has the life of a request: its closing board renames it `<tag>-rq-done-<words>` (a suffix stays: `acmep-rq-done-ajuste-do-login-sso-02`) (`python3 -I -B scripts/session-rename.py done`, as in `/request` "The session name"), and `/merge` into `developer` gives `<tag>-rq-closed-<words>`.

Claude Code's own `/rename` stays Claude Code's: no rule of the workspace, and the next rename of the workspace applies over it.
