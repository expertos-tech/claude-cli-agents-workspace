# Functional request: session names as a functional summary, prefixed by the workspace tag

**Session:** rq-nome-sessao-resumo-tag | rq-tag-workspace-sessao

This prompt is a development environment; our only concern is the security of the data.

## Requested

The owner's words, as typed in a session of an installed workspace (`ai-workspace-acmeplatform`):

> bugfix de nomeação da sessão, dois pontos aqui:
>
> 1. O correto será o request livre ter um nome que representasse um resumo da sessão: exemplo: "faça agora a
>    atualização o indice das requests", como está ficando: `rq-faca-agora`, isso tá errado, quando na verdade deveria
>    ser um resumo funcional como `rq-atualizar-indice-reqs`
> 2. Esse aqui é uma melhoria, ao instalar o produto, se eu tiver vários workspaces o nome da aba fica tudo com
>    ai-workspace-NN ou rq-lorem-ipsum, ou seja, eu não sei qual é o nome do workspace e fica uma misturada, então
>    deveríamos ter no .claude (ou outro lugar melhor) uma identificação de 5 letras daquele workspace, isso tem que
>    acontecer na instalação e no update (caso não tenha). exemplo: ai-games-NN, ai-acmep-NN; nos requests:
>    games-rq.... ou acmep-rq....
>
> no mantenedor já temos o caw, mas isso deveria se expandir para os requests também no mantenedor como regra acima
>
> analise, elabore e evolua o meu pedido

## 1. Objective

Two changes to the names `workspace/scripts/session-title.py` and `workspace/scripts/session-rename.py` give a session,
shown as the terminal tab's title:

1. **Bug.** A name taken from free text (a loose request of `/request <text>`, the description of `/bugfix <env>
   <description>`) is today the first words of the text with the stop words left out, so "faça agora a atualização o
   indice das requests" names the session `rq-faca-agora`, which says nothing of the work. It must be a functional
   summary, such as `rq-atualizar-indice-reqs`.
2. **Improvement.** With several installed workspaces on one machine, every tab reads `ai-workspace-NN` or
   `rq-<words>`, and the person cannot tell which workspace a tab belongs to; the numbers are also counted across all
   of them. Each installed workspace gets a short tag, asked at install and at update when missing, and every name it
   gives carries it: `ai-acmep-NN`, `acmep-rq-<words>`. The maintenance already numbers its sessions `caw-NN`; its
   request, fix and plan names take `caw-` the same way.

Observed (2026-12-21): this request, typed as `/request bugfix de nomeação da sessão, dois pontos aqui: ...`, named its
own session `rq-bugfix-nomeacao`.

Found in the code: the hook cannot understand the text: `description_suggestions` keeps the first two and three words
left after `STOP_WORDS`, and a deterministic list will never give a summary. Only the model, which reads the request,
can write one; today nothing asks it to, and no command replaces the words of a running life while keeping its kind
and request (`text --kind rq` drops the request a held life keeps only in the held case). The names are built from the
fields of `Profile` (`numbered`, `release`, `closed_release`) and from the kinds (`rq-`, `fix-`, `plan-`, `new-rq-`)
written as literal prefixes in `name_of`, `end_name`, `strip_kind` and `text`; the maintenance sets its profile in
`tests/caw-session-name.py` (`caw`, `caw-release`, `caw-closed-release`) and its kinds stay unprefixed (`rq-...`).
`aiwp new` already asks two things on the terminal (the custom layer's repository and the language) and keeps a
registry of the machine's workspaces (`workspace/scripts/aiwp.sh`, `registry_*`), which gives the folders whose tags
must differ. A choice of one installation already lives in `.claude/` and survives an update: `.claude/pilot-mode`
(`write_pilot_default`) and `language` in `.claude/settings.local.json`. `aiwp update` commits nothing in `custom/`.
`held_note` of `session-title.py` takes the kind of a name as what comes before its first hyphen, which a tag in front
would break.

## 2. Scope

In: the names of the sessions (both scripts, the maintenance's profile), the hook's context line for a name taken
from free text, the tag asked and kept by `aiwp new` and `aiwp update`, and every rule, skill, template and document
that writes a session name.

Out:

- renaming the sessions already open (each takes the new form at its next rename);
- the names of branches, work folders, Docker groups and request files, which keep their forms;
- the suggestions already written in the `**Session:**` lines of existing requests (they are read as they are, BR-11);
- which kind prefix `text` strips from the words given: that is the request `session-rename-text-other-prefix` (in
  `to-do`). Neither waits for the other: this request only adds the removal of the tag before that of the kind, and
  keeps the kind's behavior it finds.

## 3. Business rules

### Part 1: the functional summary

- BR-1. A name taken from free text (a loose `/request <text>`; `/bugfix <env> <description>` with no request file
  among its words; the same in the maintenance, `/caw-request` and `/caw-bugfix`) is a functional summary of the work:
  two to four words, an action and its object (`atualizar-indice-reqs`, `corrigir-login-safari`), at most 30
  characters of words, in the person's language (the Claude Code setting `language`), lowercase ASCII with no accents
  and with no stop or filler words. Common abbreviations of the domain are allowed (`reqs`, `idx`, `ui`).
- BR-2. The session writes the summary, since only the model reads the request: before any other step of the skill,
  in its first reply, it runs the new command `session-rename.py summary '<words>'` and launches the rename trigger
  (`rules/operation-end.md` "The session name"). `summary` replaces the words of the running life (kind `rq` or `fix`)
  with the words given, keeps its kind and its request, takes `-02`, `-03`... when another running session holds the
  name (no question: the summary replaces a provisional name nobody chose), and records the name as wanted. Exit 1: a
  session with no `rq` or `fix` life, or one whose life already took a summary (a second call changes nothing; the
  person renames through `/rename-workspace`). Exit 2: fewer than two words, more than four, or over 30
  characters.
- BR-3. The hook still names the session at once, when the prompt is sent, so the tab never keeps its old name: the
  provisional name comes from the text as today, with the filler words of BR-4 left out, and the hook's context line
  for a name taken from free text says that the name is provisional and asks the model to run `summary` (BR-2) with
  the words of BR-1. A request file (its `**Session:**` line or its file name), a release and a numbered name give no
  such line: those names are already chosen.
- BR-4. The deterministic words (the provisional name of BR-3, and the only name when the model does not run
  `summary`) leave out, beyond `STOP_WORDS`, the filler words of a prompt in English, Portuguese and Spanish: requests
  and courtesy (`please`, `por favor`, `favor`), time (`now`, `agora`, `ahora`), and the verbs that only ask (`faca`,
  `faz`, `fazer`, `pode`, `poderia`, `preciso`, `quero`, `gostaria`, `vamos`, `can`, `could`, `need`, `want`, `let`,
  `lets`, `haz`, `hacer`, `quiero`, `necesito`). "faça agora a atualização o indice das requests" gives
  `atualizacao-indice` and `atualizacao-indice-requests`, never `faca-agora`.
- BR-5. The file a loose request becomes carries, first in its `**Session:**` line, the summary the session took (with
  its suffix, when it took one), so its merge gives `rq-closed-<summary>` from any session, as today with the words.
- BR-6. The `**Session:**` line of a request written by `/new-request`, `/draft-prompt` or the architect of a loose
  request holds two functional summaries by BR-1, in the person's language, never the first words of the title.
  `templates/request.md` and `rules/request-writing.md` say so; the body of the request stays in English.

### Part 2: the workspace tag

- BR-7. The tag: 3 to 5 characters, a lowercase letter first, then lowercase letters or digits (`acmep`, `games`,
  `aiw2`). Reserved, refused: `ai`, `rq`, `fix`, `plan`, `new`, `caw` and every word that begins a name kind or a
  release (`release`, `done`, `closed`). Two workspaces of the machine's registry never share
  a tag: the check reads the tag of each registered folder.
- BR-8. Where it lives: `.claude/workspace-tag` of the installation, one line with the tag, written as
  `.claude/pilot-mode` is (a temporary file renamed over it). `scripts/setup-claude.sh`, `aiwp update`, `rollback` and
  `repair` never remove or change a valid one. Nothing is written or committed in `custom/`. To change it, the person
  edits that line; the new tag reaches the names given after it, and names already applied stay until the session's
  next rename. A missing or invalid file is a workspace with no tag (BR-12).
- BR-9. `aiwp new` (the install) asks the tag on the terminal, after the language, with a suggestion: the folder name
  with a leading `ai-workspace-`, `ai-workspace` or `aiwp-` left out, normalized to lowercase ASCII letters and
  digits, cut to 5 (`ai-workspace-acmeplatform` gives `acmep`, `ai-workspace-games` gives `games`). An empty answer
  takes the suggestion; an answer out of BR-7 is asked again with the reason. No suggestion (nothing left, under 3
  characters, reserved or used by another workspace): the person types one, and an empty answer writes none. With no
  terminal: the suggestion is written when there is one, otherwise none, with one line saying how to set it. A failed
  write is a warning, never a failed install or update.
- BR-10. `aiwp update` of a workspace with no tag does the same, once per workspace updated: it asks on the terminal,
  and with `--all` or no terminal it takes the path with no terminal of BR-9. A workspace with a valid tag is never
  asked again.
- BR-11. The names of an installed workspace with the tag `T`:

  | Life | Today | With the tag |
  | --- | --- | --- |
  | no request | `ai-workspace-NN` | `ai-T-NN` |
  | request | `rq-<w>`, `rq-done-<w>`, `rq-closed-<w>` | `T-rq-<w>`, `T-rq-done-<w>`, `T-rq-closed-<w>` |
  | fix | `fix-<w>`, `fix-done-<w>`, `fix-closed-<w>` | `T-fix-<w>`, `T-fix-done-<w>`, `T-fix-closed-<w>` |
  | plan, request written | `plan-<w>`, `new-rq-<w>`, their `-closed-` | `T-plan-<w>`, `T-new-rq-<w>`, their `-closed-` |
  | release | `ai-workspace-release-<p>`, `ai-workspace-closed-release-<p>` | `ai-T-release-<p>`, `ai-T-closed-release-<p>` |

  The words `<w>` and the `**Session:**` lines of the request files never carry the tag: the hook adds it when it
  names the session, so a request file is the same in every workspace and the existing ones are read as they are. A
  suggestion or a text already written with a tag (`acmep-rq-login-sso`) is read without it, as `strip_kind` does
  with `rq-` today, and the kind of a name (`held_note`, `--kind`) is read past the tag.
- BR-12. A workspace with no tag gives today's names, unchanged.
- BR-13. The number `NN` of `ai-T-NN` counts only the running sessions named `ai-T-NN` with the same tag, so
  `ai-acmep-01` and `ai-games-01` run side by side; a name is still never the name of another running session of the
  machine.
- BR-14. The maintenance: its profile takes the kind prefix `caw-`, so its names are `caw-NN`, `caw-release-<env>`,
  `caw-closed-release-<env>` (as today) and `caw-rq-<w>`, `caw-rq-done-<w>`, `caw-rq-closed-<w>`, `caw-fix-<w>`,
  `caw-plan-<w>`, `caw-new-rq-<w>`. The same code serves both: the tag is a field of `Profile` (installed: from
  `.claude/workspace-tag`, read once per run; maintenance: fixed `caw` in `tests/caw-session-name.py`), and no `caw-`
  script is added.
- BR-15. Every rule, skill, template and document that writes a session name names the form with the tag
  (`<tag>-rq-closed-<words>`, `ai-<tag>-NN`) and says the form with no tag (BR-12) in one line: at least
  `rules/operation-end.md` (its example), `rules/request-writing.md`, `templates/request.md`, the skills `request`,
  `merge`, `bugfix`, `promote`, `rename-workspace`, `new-request` and `draft-prompt`, `README.md`, `docs/usage.md`,
  `scripts/README.md`, the docstrings of both scripts and of `tests/caw-session-name.py`, the help of `aiwp`; in the
  maintenance, the skills `caw-request`, `caw-merge`, `caw-promote` and `caw-bugfix`, the root `CLAUDE.md`,
  `docs/hooks.md` and `docs/maintenance.md`. The `**Session:**` line keeps its form, so `scripts/request-format.py`
  does not change. Changelogs and promoted plans are history and stay as they are.

## 4. Acceptance criteria

- AC-1 (`test_session_rename.py`). A session with the life kind `rq`, words `faca-agora`, request `x.md`: `summary
  'atualizar indice reqs'` records wanted `rq-atualizar-indice-reqs`, words `atualizar-indice-reqs`, request `x.md`;
  with that name held by a running session, `rq-atualizar-indice-reqs-02`; a second `summary` exits 1 and records
  nothing; one word, five words or 31 characters exit 2; a session with no life exits 1.
- AC-2 (`test_session_title.py`). `/request faça agora a atualização o indice das requests` names the session
  `rq-atualizacao-indice` and its context line asks for `summary`; `/request <a request of the index>` and `/promote qa`
  give no such line.
- AC-3 (`test_session_title.py`). `/bugfix qa por favor corrija o login no safari` gives `fix-corrija-login` (with the
  verb list of BR-4 not holding `corrija`) and the same context line.
- AC-4 (`test_session_rename.py`, `test_session_title.py`). With the tag `acmep`: the start of a session gives
  `ai-acmep-01` while `ai-games-01` and `ai-workspace-01` run; `/request add-login` with `**Session:** rq-login-sso |
  rq-sso-session` gives `acmep-rq-login-sso`; `done` gives `acmep-rq-done-login-sso`; `closed --request add-login`
  gives `acmep-rq-closed-login-sso`; `/promote qa billing` gives `ai-acmep-release-billing`; a suggestion written
  `acmep-rq-login-sso` gives the same name as `rq-login-sso`; with both suggestions held, the context line asks for
  `text --kind rq`.
- AC-5 (`test_session_title.py`, `test_session_rename.py`). With no `.claude/workspace-tag`, or with a tag that breaks
  BR-7, every existing test passes unchanged (today's names).
- AC-6 (`tests/test-caw-session-name.py`). `/caw-request The login fails on Safari` names the session
  `caw-rq-login-fails` with the context line of BR-3; `done` gives `caw-rq-done-...`; a new session is `caw-NN`, a
  release `caw-release-qa`, as today.
- AC-7 (`test-aiwp.sh`). `aiwp new ai-workspace-acmeplatform` with an empty answer writes `acmep` in
  `.claude/workspace-tag`; an answer `ai`, `x`, `1abc` or the tag of another registered workspace is asked again with
  its reason; with no terminal the suggestion is written; a folder named `ai-workspace` asks with no suggestion and,
  with no terminal, writes none and prints how to set it.
- AC-8 (`test-aiwp.sh`, `test-aiwp-update-list.sh`). `aiwp update <folder>` of a workspace with no tag asks once, and
  a second one asks nothing; `aiwp update --all` asks nothing and writes the suggestion; `custom/` has no change and
  no new commit after either; a valid tag is the same after an update and after `scripts/setup-claude.sh`.
- AC-9 (review). The files of BR-15 name the forms of BR-11 and BR-12; none still gives `rq-closed-<words>` as the
  only form.

## 11. Steps and effort

### step1: the functional summary

Part 1: BR-1 to BR-6; AC-1 to AC-3 and the Part 1 lines of AC-6 and AC-9. The command `summary`, the filler words, the
hook's context line and the first-reply step of the skills. Profile developer, effort high.

### step2: the workspace tag

Part 2: BR-7 to BR-15; AC-4 to AC-9. The tag in `Profile`, `aiwp new`, `aiwp update`, the maintenance's prefix and the
documents. Profile developer, effort high.

## Decisions assumed (the owner may change them)

- D-1. The summary is written by the model (BR-2), and the hook keeps a better provisional name (BR-3, BR-4): no model
  in the hook, which must stay fast and deterministic.
- D-2. The summary is in the person's language, as in the owner's example, while the body of a request stays in
  English (BR-1, BR-6).
- D-3. The tag lives in `.claude/workspace-tag` (BR-8), the owner's first idea: it belongs to the installation, as
  `.claude/pilot-mode` does, and needs no commit in `custom/`.
- D-4. The `ai-` prefix stays only on the numbered and the release names (`ai-acmep-NN`, `ai-acmep-release-<p>`), as
  in the owner's example; the life names start with the tag (`acmep-rq-...`).
- D-5. A tag of 3 to 5 characters, not exactly 5, so the maintenance's `caw` fits the same rule.

---

## Stopped — step1 — 2026-12-22

- Built: the command `session-rename.py summary <words>` (two to four words, at most 30 characters, else exit 2; kind
  and request kept; `-02` when held; one summary per life, the mark `summary` of the store, kept through `done`,
  `closed` and `text`; exit 1 with no rq or fix life; only the prefix of the life's own kind, written as one, is left
  out, so `fix login` keeps its verb); `FILLER_WORDS` left out of the provisional words, an apostrophe joining its word;
  the hook's context line of a name taken from free text (`provisional`, `summary_text`), also when every provisional
  name is held; `tests/caw-session-name.py` passes `summary`, allowed in `.claude/settings.json`; the skills, rules,
  template and documents that describe it.
- Commits (branch `feat/session-name-summary-tag`): `8695d693` feat(scripts): name a session from free text by a
  functional summary; `ccfb1fee` feat(maintenance): run the summary rename through caw-session-name.py; `d462d4d1`
  docs(skills): write the functional summary of a name taken from free text; `48bfdfad` docs(maintenance): map the
  summary rename in caw-request and caw-bugfix; `b61934c6` fix(scripts): keep the verb fix in the summary of a session
  name.
- Decisions: target `both` and no rule specific to the maintenance (the owner, 2026-12-22): the `caw` of BR-14 is only
  the value of the tag in the maintenance's `Profile`. The held note of a free text asks for `summary`, never the person
  for a name. `/draft-prompt` writes no `**Session:**` line (a plan has none), so BR-6 changed `request-writing.md`, the
  template, `/new-request` and `/request`. The workspace names of this file are invented data (the repository is public).
- Pending: step2.
- Warnings: none.
- Review: qa (claude-opus-5-5, high) on `38487b7d..48bfdfad`: one BLOCKER (`summary 'fix login'` lost its verb) and two
  small fixes, all in `b61934c6`; reviewer (claude-opus-5-5, medium) on the whole range to `b61934c6`: APPROVED, no
  finding.
- Tests: `python3 -m unittest workspace/scripts/tests/test_session_rename.py` (27), `... test_session_title.py` (80; its
  `/merge` listing has a 3 s limit, so it can fail on a machine under heavy load), `python3 -I -B
  tests/test-caw-session-name.py` (15), each through `bash tests/caw-work.sh run <work> --level 1 -- <command>`.
- Next step must know: `held_note` reads the kind as what comes before the first hyphen; `strip_kind` strips `rq-` and
  `fix-` (the tag goes before it); the names are built in `name_of` (the hook), `end_name`, `summary_of` and `wanted_of`
  (`text`). `validate.sh` skips what lies in `tmp/` unless it is given as `--path tmp/<folder>`.

---

## Stopped — step2 — 2026-12-22

- Built: `workspace/scripts/workspace-tag.py` (`show`, `suggest`, `set`) keeps the tag of an installed workspace in
  `.claude/workspace-tag`; `Profile` of `session-rename.py` has the field `tag`, read once per run by `tagged(root)`,
  and every name of a life, a numbered session and a release carries it; `aiwp new` and `aiwp update` ask it
  (`ensure_tag`); the maintenance's profile has the fixed tag `caw`; the rules, skills, template and documents of BR-15
  give the names with the tag and the form with none.
- Commits (branch `feat/session-name-summary-tag`): `d44f35db` feat(scripts): the tag of the workspace in the session
  names; `20c4e877` feat(scripts): aiwp new and aiwp update ask the tag of the workspace; `90afa82e` docs: the session
  names with the tag of the workspace; `29e6717b` fix(scripts): a text loses no word that looks like a tag.
- Decisions: a `**Session:**` suggestion is read without the tag of any workspace; a text of `text` or `summary` only
  without the workspace's own, and only when it is written as a name of that kind, so no word that looks like a tag is
  lost. The longest name grows by the tag alone, so a workspace with no tag keeps its limit. A life closed before the
  workspace had its tag still counts as closed.
- Pending: the pt-BR and es translations of the changed documents, by `/caw-merge`.
- Warnings: none.
- Review: qa (claude-opus-5-5, high) on `58cd7aec..90afa82e`: AC-4 to AC-9 met, one BLOCKER (`text 'nova rq login'` lost
  its first word) and one small fix, both in `29e6717b`; reviewer (claude-opus-5-5, medium) on `58cd7aec..29e6717b`:
  APPROVED, no finding.
- Tests: `test_workspace_tag.py`, `test_session_rename.py`, `test_session_title.py`, `tests/test-caw-session-name.py`,
  the tests of `new`, `update` and the terminal of the three `aiwp` suites, the one of `setup-claude.sh` that proves the
  file stays, the status panel in both suites; ruff, shellcheck and markdownlint: all passed.
- Next step must know: nothing left; `/caw-merge` from the clone.

---

## Execution — 2026-12-22, merged into developer

- **Done, by step:** step1: the command `session-rename.py summary <words>` (two to four words, at most 30
  characters, kind and request kept, `-02` when held, one summary per life), the filler words left out of the
  provisional name, the hook's context line asking for the summary of a name taken from free text, the maintenance's
  wrapper and its allow rule, and the skills, rules, template and documents that describe it (8695d693, ccfb1fee,
  d462d4d1, 48bfdfad, b61934c6). step2: `workspace/scripts/workspace-tag.py` and the tag in `Profile` (every name of a
  life, a numbered session and a release carries it), `aiwp new` and `aiwp update` asking it, the maintenance's fixed
  tag `caw`, and the documents of BR-15 (d44f35db, 20c4e877, 90afa82e, 29e6717b). At the merge: the changelog entries
  (f74c3061); `origin/developer` already in the branch.
- **Decisions:** the owner, 2026-12-22: target `both`, and no rule specific to the maintenance (the `caw` of BR-14 is
  only the value of the tag in its `Profile`); the request run in two steps, each with its review. Taken while running:
  a `**Session:**` suggestion is read without the tag of any workspace, a text of `text` or `summary` only without the
  workspace's own and only when written as a name of that kind; the longest name grows by the tag alone; a life closed
  before the workspace had its tag still counts as closed; `/draft-prompt` writes no `**Session:**` line, so BR-6
  changed `request-writing.md`, the template, `/new-request` and `/request`.
- **Deviations:** the pt-BR and es translations of the changed documents are not made here: by `.claude/rules/docs.md`
  they are brought up to date once per cycle at `/caw-promote qa`, and the validations report them as pending. The
  workspace names of this file are invented data (the repository is public).
- **Acceptance criteria:** AC-1 proven (`test_session_rename.py`); AC-2 and AC-3 proven (`test_session_title.py`);
  AC-4 and AC-5 proven (`test_session_rename.py`, `test_session_title.py`); AC-6 proven
  (`tests/test-caw-session-name.py`); AC-7 proven (`test-aiwp.sh`); AC-8 proven (`test-aiwp.sh`,
  `test-aiwp-update-list.sh`, `test-setup-claude.sh`); AC-9 proven by the qa and the review of step2.
- **Warnings:** none, in either step.
- **Reviews:** step1: qa (claude-opus-5-5, high), one BLOCKER (`summary 'fix login'` lost its verb) fixed in b61934c6;
  reviewer (claude-opus-5-5, medium) approved, no finding. step2: qa (claude-opus-5-5, high), AC-4 to AC-9 met, 25 of
  26 mutants killed, one BLOCKER (`text 'nova rq login'` lost its first word) fixed in 29e6717b, the surviving mutant
  then covered; reviewer (claude-opus-5-5, medium) approved, no finding.
- **Checks at the merge:** the tests `execute-before-commit.sh` named with the base `origin/developer`, all passing
  at level 3: `test_workspace_tag.py` (5), `test_session_rename.py` (32), `test_session_title.py` (82, by class),
  `tests/test-caw-session-name.py` (16), and by name 51 tests of `test-aiwp.sh`, `test-aiwp-update-list.sh`,
  `test-aiwp-update.sh`, `test-setup-claude.sh`, `test-aiwp-cmds.sh` and `tests/test-caw-work.sh` (install, new,
  update, the tag, the language, the status panel); the Markdown lint of both changelogs. The validations
  (`tests/check.sh --merge`) run on the commit holding this block: their result is in the merge's closing board.
- **Left:** the translations, at `/caw-promote qa`; `tests/test-install.sh` (the test installation) not run, since
  no output of `execute-before-commit.sh` named it.
