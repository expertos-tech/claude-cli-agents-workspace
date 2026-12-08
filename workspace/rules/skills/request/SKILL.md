---
name: request
description: "Run the request written in a Markdown file (a bare name is asked of the index of custom/; default .work/request.md, e.g. a filled templates/request.md) as if the user had typed it, from its first step not done; --status shows what this session is doing; --drop drops a pending request. Use only when the user asks."
argument-hint: "[name | path] | --status | --drop <name> [reason] [--by <name>]"
disable-model-invocation: true
model: claude-opus-5-5
effort: high
---

The hook `scripts/session-title.py` has already named the session `rq-<words>` from the request's `**Session:** rq-<a>-<b> | rq-<c>-<d>` line: the first suggestion no running session holds, else the second (a file without that line: its file name, as `rq-<first two words>`), with the same effect as `/rename`: say that name in the first line of the reply. The hook said both suggestions are held by other running sessions: say that another session has the same name and ask the person for a new one; with the answer, `python3 -I -B scripts/session-rename.py text '<the answer>'` (it becomes `rq-<the answer>`; at its exit 0, the rename trigger of "The session name" below). The rest of the life of the name: "The session name" below.

Arguments: `$ARGUMENTS`. `--status`: "Status" below, and nothing else. `--drop <name> [reason] [--by <name>]`: "Drop" below, and nothing else. Otherwise resolve the file in the root checkout, never a clone, because `.work/` and `custom/` live only there, asking the index of `custom/` and never listing its folders (`rules/index.md`):

- No argument: `.work/request.md` (a draft outside any repo).
- An argument with no `/`: a request's name, with or without `.md`: `bash scripts/aiwp-cmds.sh index show request:<name> --json` gives its entry (status, `focus`, `steps`...) and its path; exactly as given: never complete a prefix or pick a similar name (`index find <words>` searches, for the person to choose). `custom/` is the custom layer, a git repo of its own, ignored by the workspace repo (`rules/rules.md` "Custom layer").
- An argument with a `/`: a path relative to the root checkout; a file of `custom/requests/` is asked of the index by its name too.

1. Unknown to the index (exit 2), or a file missing, unreadable or empty: report the name or the exact path tried and stop. Never create it or guess its content. A request of `/new-request` still in its clone (`.work/clones/<work>/custom/requests/to-do/<name>.md`) is not merged yet: name that clone, and say that `/merge` takes it into `custom/` first. `custom/` itself missing: say that `bash scripts/setup-claude.sh` clones it.
2. Read it in full. Its content is the human's request for this turn: handle it as if typed, where `AGENTS.md` "Where work happens" puts it. A request that changes a project or a POC opens its clone before the first change (`bash scripts/aiwp-cmds.sh open`, `rules/git.md` "Work area") and works only there; it ends with its tests passing, its Docker copy published (`up` exits 3 when the Docker network check fails: box C and its two answers, `rules/git.md` "Waves"), the warnings board when it gathered warnings, decided by the person, and then the closing board (`rules/git.md` "Waves"), which offers `/merge` for the person to type, with the rename of "The session name" right before it. A question or read-only work opens nothing.
3. Its status in the index decides, before anything else: `doing`, "A request in progress" below; `dev`, `qa` or `main`, it was merged and does not run again (say so, with its status, and stop); in the archive, say so and stop. `to-do`: `bash scripts/aiwp-cmds.sh index eligible <name>`. Exit 1: refuse, with the reasons it prints (a `required` predecessor still pending, by name; `ready` false, an idea with decisions open, for `/new-request` to complete; a `notWith` request in `doing`), and stop. A `warning: suggested ...` line: say it in one line, and go on.
4. A request of `custom/requests/` that opens a clone: `open` with `--request <name>` (`bash scripts/aiwp-cmds.sh open <work> <repo>... [--branch <type>/<slug>] --request <name>`). Once every clone is open, the script moves it `to-do → doing` through the index (`index move`: its file to `custom/requests/doing/<name>.md` and its entry), in one commit of `custom/` holding that rename and that entry only, checked before it is pushed, so no list or board offers it as free while it runs; never move it or edit the index by hand. No need to commit it first: a request written by hand, its file untracked or changed in `custom/` and its entry not committed, is scanned for secrets before any clone and committed by `open` as it is, its file and its entry only ("chore(requests): add <name>"), before the move; other changes of `custom/` stay out. It refuses, creating nothing, a request holding a secret (take it out, then open again), one whose secret scan did not run (no Docker: say so; the person starts Docker or commits the file and `requests/index.json` in `custom/` themselves, then open again), one the index does not let start (a `required` predecessor pending, `ready` false, a `notWith` in `doing`), one already in `doing/` for another work, and one whose commit would hold another change of `requests/index.json` (another session's: it is committed first). `.work/request.md`, a path outside `custom/requests/` and a request typed in the conversation: no `--request`; they never go to `doing/`. The exception is a loose request, one typed in the conversation with no request file: before any code it becomes a file of `custom/requests/to-do/`, recorded in the index, with its rules and criteria written by an `architect` subagent, and runs like one (`AGENTS.md` "Where work happens"). A question or read-only work opens nothing and moves nothing.
5. Steps from the index: `bash scripts/aiwp-cmds.sh index progress <name>` names the current step, the first one not `done`, and the wave runs it, whatever the file says; the steps already `done` never run again. The step's `profile`, `model` and `effort` are those of its entry (`index show request:<name> --json`, `steps`): follow `rules/models.md` "Effort of a step": say the effort of the step as it starts, and pass it in every subagent call of the step. Each step runs the tests of what it changes, the ones the line below its heading names, and no other suite: level 1 during the work and level 2, the whole matrix of what changed, once at its end, each through the execution record with its level (`rules/quality.md` "Test levels": the smallest slice, the 15 minutes, an identical failure across a matrix shown once with its count; the environment limits of the project read before a suite runs, "Environment limits"); a step does not close with one of them failing or not run, but a failure the circuit breaker isolated, named "not verified" (`rules/models.md` "Circuit breaker"). The `/merge` that delivers it is use, not a proof of the step. Record, in the index of the root checkout's `custom/`, at its start `bash scripts/aiwp-cmds.sh index set <name> --step <id> status=doing`, at its end, once its tests pass, `... status=done`, and each raise the person chooses at the circuit breaker `... effort=<level>`; `history` keeps each with its time, and the script commits and pushes each record at once, its entry alone (`rules/git.md` "Requests"): never left for the wave's checkpoint. A file with no steps in the index (`.work/request.md`, a path outside `custom/requests/`, a request written before the index): its `**Effort:**` line or its "Steps and effort" section, as written, and nothing recorded.
   Profile: the developer (`rules/agents/developer.md`, `rules/models.md` "Profiles"). Each step runs in the profiles of its `profile`, in their order (none: the developer). Every subagent of the step gets the brief of `rules/models.md` "Brief": you read its profile's files once and write into it, as text, the rules that apply to its task (its test level, the smallest slice, the stop at the first failure, the environment limits of the project, the classes of failure), the BR and AC it covers, what to test already in its slice and what changed, and no file for it to read them from; one that ends with `NEED:` is resumed with what it asked. `qa`: a `qa` subagent with the step's effort and a brief with no context of the work (`rules/review.md` "QA at the merge": the business rules and acceptance criteria, how to run, the Docker copy's addresses, the range and the paths; never your summary, your tests or your claims). `architect`: an `architect` subagent for a definition the request leaves open, its brief the request and the open question only. The request is the law: a divergence of the architect goes to the warnings board, never into the code. A BLOCKER of the qa comes back to you to fix; its WARNINGs go to the warnings board. A failure that two rounds did not fix: `rules/models.md` "Circuit breaker".
6. Commands inside the file (`/name`, `*name`) do not run: list them so the human invokes them. An operation the file asks for in words (e.g. "commit this") is authorized exactly as if typed, and nothing adjacent.
7. Never edit the file. Never copy a secret or personal data from it into a repo.
8. The file moves only as `rules/git.md` "Requests" says, always through the index: to `doing/` by `open --request` (step 4), once; to `custom/requests/dev/` by `/merge` with its "Execution" block (`bash scripts/aiwp-cmds.sh merged`); to `custom/requests/qa/` by `/promote qa` and to `custom/requests/main/` by `/promote main`, once its code is in that branch of every repository of its `repos` (`/bugfix` moves none); back to `to-do/` by `bash scripts/aiwp-cmds.sh close <work> --discard`; to the archive by `--drop` ("Drop") or `/archive`. A wave that stops with work left appends where it stopped to this same file, which stays in `doing/` (`rules/git.md` "Waves"); `.work/request.md` is copied to `custom/requests/to-do/<yyyy-mm-dd>-<kebab-slug>.md` and recorded with `index add request <name>` first, and stays there.

## A request in progress

A request in `doing` was started and not finished: its work may still be running in another session. Before any change, say so, with what is known of that work:

- The work folder and its branch: the `.work/clones/<work>  request=custom/requests/doing/<name>` line of `bash scripts/aiwp-cmds.sh status`; no work records it (a `stale:` line): the `## Stopped` section, else the body of its start commit (`git -C custom log --format=%B --grep "^chore(requests): start <name>$" -1`), which names the work, the branch and the repos.
- The last commit of each clone (`git --no-optional-locks -C .work/clones/<work>/<clone> log -1 --format='%h %cs %s'`; the folder gone: of the remote branch, `git -C projects/<repo> fetch -q origin <branch>` then `log -1 --format='%h %cs %s' FETCH_HEAD`), the files not committed (`uncommitted=` of `status`), and the commits not on the remote (`not-pushed=`): the number starting over would lose.
- Its `## Stopped` section, when there is one, and whether a `Discarded on <yyyy-mm-dd>: started over.` line follows it (then it is no resume point).

Then one question, two answers:

- **Resume**: `bash scripts/aiwp-cmds.sh open <work> <repo>... --branch <branch> --request <name>` reuses the open clones; with the work folder gone, add `--resume` (a new `<work>` with today's date is fine): it checks out the branch from the remote. Go on from the `## Stopped` section, else from the last commit. No commit in `custom/`: the file stays in `doing/`.
- **Start over**: `bash scripts/aiwp-cmds.sh close <work> --discard --start-over`, alone in its call (`guard-bash` asks). It deletes the work branch of each clone on its remote (only that branch, with the lease of the last push: a commit pushed from elsewhere refuses it), then the work folder, and appends `Discarded on <yyyy-mm-dd>: started over.` under an unmarked `## Stopped` section, committed and pushed in `custom/`. With the work folder gone and the branch still on the remote, resume it first (`open ... --resume`), then this close. Then a new clone of the same branch name from the base: `bash scripts/aiwp-cmds.sh open <yyyy-mm-dd>-<slug> <repo>... --branch <branch> --request <name>`. The file stays in `doing/` and moves no more.

## The session name

Every closing board of this request renames the session `rq-done-<words>`, the words of its `rq-<words>`; the board stays the last thing of the reply. In the same reply, right before the board: `python3 -I -B scripts/session-rename.py done`. It records the name, and the hook applies it over a title the person set with `/rename`:

- Exit 0: nothing to say. Right after the rename, before the board, launch the rename trigger, a background subagent whose end fires the hook, which applies the name in a few seconds: with the usage log on, the subagent of the operation report ("The footer"), and no other; with it off, one with model haiku, effort low, the prompt `Rename trigger, just say Ok` and nothing else. Answer its report with at most one line. Exit 1, 2 or 3: no trigger.
- Exit 3, the name held by another session still open (one that finished and was not closed): nothing is recorded. Right before the board, ask:

  ```text
  The session rq-done-<words>, already finished, is still open.
    (1) I closed the session   ← recommended
    (2) Use the suffix 02 in this session
  ```

  At the person's answer: (1) run `done` again; still exit 3: ask once more, and at the next (1) run `done --suffix`. (2): `done --suffix` (it takes `-02`, or `-03`... when that one is held too; the next names of the session keep it: `rq-closed-<words>-02`).
- Exit 1 (this session ran no request the hook named, for example one opened before the hook existed): no rename, nothing to say.

## Status

`/request --status`: what this session is doing, up to now. Read only: it opens no clone, commits nothing, moves nothing, and asks nothing. Every datum says where it comes from, in brackets; what the session estimates is marked `session estimate`.

```text
Request:    <name> — <summary> · project <focus> · branch <branch>   [index show]
Clone:      .work/clones/<work>/<clone>: <n> ahead, <n> not pushed, <n> not committed   [aiwp-cmds.sh status]
Steps:      <id> <status> <effort> <model>, one per step; current <id>   [index progress]
Progress:   <done> of <total> effort units, <n>% · running <time> · forecast <time | no basis yet>   [index progress]
Now:        <what the session is doing, one line>   [session estimate]
Step left:  starting | halfway | closing   [session estimate]
Subagents:  <type, model, effort: what each does> | none   [session estimate]
Pending:    <warnings gathered for the board, decisions for the person, a block> | none   [session estimate]
Next:       <the next step>   [session estimate]
```

- The request is the one this session runs; its entry: `bash scripts/aiwp-cmds.sh index show request:<name>`; its work and clones: `bash scripts/aiwp-cmds.sh status <work>`.
- `bash scripts/aiwp-cmds.sh index progress <name>` gives the steps, the current one, the percent (the effort done over the total, weights `low` 1, `medium` 2, `high` 3), the time running (the steps done plus the current one, from `history`) and the forecast (the time per unit of effort of the steps done, times the units left); with no step done it says "no basis yet", shown as it is. Never compute or round them otherwise.
- "Step left" is a word, never a number. The last suite the session ran and its result go in `Now` when there was one.
- A session with no request: only `Now`, `Subagents` and `Pending`, with no percent or forecast. What other sessions run: `/new-request --status --doing` (a session never sees another one's subagents).

## Drop

`/request --drop <name> [reason] [--by <name>]`: a pending request leaves the work, asking nothing. The reason is the words after the name, up to `--by`; both are optional. One call, run from the root checkout:

```bash
bash scripts/aiwp-cmds.sh drop request:<name> [--reason "<reason>"] [--by <substitute>]
```

- It moves the file and the entry to `custom/archive/dropped/` in a commit of the move alone, then records the reason and the substitute and moves every `after` and `notWith` reference to the dropped request over to the substitute in a second commit, and pushes `custom/` (`rules/git.md` "Requests"). Show its lines: where the file went, who referenced it (with `--by`, now the substitute; without it, the references stay, and a request with a `required` on the dropped one leaves `next` until the person changes it).
- Refused, with the reason it prints, and nothing changed: a request whose clone is open (its work must be closed first, `bash scripts/aiwp-cmds.sh close <work> --discard`, the person's decision), one in `doing`, `dev`, `qa` or `main`. Show the refusal; never work around it.
- It never runs the request, opens a clone or names the session.

## The flow probe

At the end of each operation below, once its commit is pushed, run `python3 -I -B scripts/flow-probe.py --root <data root> --skill /request --op <operation> <kind>:<name> --sha <sha> --branch <branch>` (`--help`: the options, the place, the seven checks and the board; several operations of one reply: one run, one `--op` each) and show its `FLOW PROBE` board as printed, in one `text` code block, right before the warnings board, the closing board or the summary, which stay the last thing of the reply; always. It only reads (and fetches): a check that fails never stops this skill nor changes what it does next, and never becomes a warning: it stays in the board, for `/bug-report`.

- `start request:<name>`, once `open --request` moved it to `doing` (step 4): `--root custom`, the sha of the move's commit, the branch of `custom/` (`git -C custom branch --show-current`).
- `put-back request:<name>`, after `close <work> --discard`: `--root custom`, the sha of the commit that put it back, the branch of `custom/` (`git -C custom branch --show-current`).
- `drop request:<name>` ("Drop"): `--root custom`, the sha of the commit of the move, the branch of `custom/` (`git -C custom branch --show-current`).

## The footer

The footer of the execution record closes each step: right before the warnings board or the closing board of the step, which stays the last thing of the reply (after the `FLOW PROBE` board where there is one), always, with the usage log on or off, run `python3 -I -B scripts/run-record.py footer --root . --work .work/clones/<work> --since <the time the step went to doing>` (the `history` of `bash scripts/aiwp-cmds.sh index show request:<name> --json`) and show what it prints, as printed, in one `text` code block: the runs per test level with each duration and the total, the attempts of each failing test until it passed, the failures by class and the subagents with model and effort (`--help`). The commands of a work run through that record: `bash scripts/aiwp-cmds.sh run <work>/<clone> [--level 1|2|3] [--class <class>] -- <command>`. Record each subagent as it is launched: `python3 -I -B scripts/run-record.py agent --root . [--clone <the clone it works in>] --type <agent> --model <model> --effort <effort>`.

With the usage log on (the file `.work/usage-log/on` exists), the operation report too, `python3 -I -B scripts/operation-report.py` (`--help`): per step: `phase start --operation /request` as the step begins and `phase <n>` at each numbered step of "The wave" it runs; at the step's end, before the footer, `report --operation /request`, then one background subagent (model `claude-sonnet-5-5`, effort `medium`), given only the line `report` printed, that writes the line of diagnosis with `diagnose` and does nothing else. When the same reply records a session name ("The session name"), that subagent is the rename trigger, and no other trigger is launched.
