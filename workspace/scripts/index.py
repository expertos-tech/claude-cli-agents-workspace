"""The index of the requests and plans of a data root: one index.json per collection folder, written only by this
script, which moves each file to the folder of its status in the same operation, answers the queries and checks the
invariants.

Usage: python3 -I -B scripts/index.py --root <data root> [--group-alias <from>=<to>]... [--self-repo <name>]
           [--run-command </command>] [--plan-command </command>] [--works-source <label>]
           [--close-command <command>] [--index-command <command>] <command> [args]
       python3 -I -B <absolute path>/scripts/index.py merge-driver %O %A %B %P     (run by git only)
       python3 -I -B scripts/index.py --help

--root <data root>   the folder holding the collections: custom/ in a workspace (bash scripts/aiwp-cmds.sh index),
                     maintainers/ in the maintenance repository (bash scripts/caw-work.sh index). Given once.
--group-alias <f>=<t> the focus <f> counts as the group <t> in next and list --group (the maintenance passes all=prod).
--self-repo <name>   the name the repos of the requests record for the git repository holding the data root: show and
                     reached find that repository there (git rev-parse --show-toplevel from the data root, when it
                     tracks files of the data root), whatever its folder is named, before any folder of the
                     workspace; a data root outside git, or untracked there, falls back to the workspace. The
                     maintenance passes claude-cli-agents-workspace (the index_args of its profile). Given once.
--run-command </cmd> the command that runs a request, in Next to run of status and its run (default /request; the
                     maintenance passes /caw-request). Given once.
--plan-command </cmd> the command that turns a plan into a request, in Next to run of status (default /new-request;
                     the maintenance passes /caw-new-request). Given once.
--works-source <l>   the source of the open works, in the source fields of status --json (default aiwp-cmds.sh
                     status; the maintenance passes caw-work.sh status). Given once.
--close-command <c>  the command that ends an open work, in Dead sessions of status (default bash scripts/aiwp-cmds.sh
                     close; the maintenance passes bash scripts/caw-work.sh close). Given once.
--index-command <c>  the command of the index, in the repair lines of repairs (default bash scripts/aiwp-cmds.sh
                     index; the maintenance passes bash scripts/caw-work.sh index). Given once.

Collections, under the data root, each with its index.json at its own root ({"version": 1, "items": [...]}), created
by the first write that needs it (a missing index is an empty collection):
  requests/   status folders to-do/ doing/ dev/ qa/ main/
  plans/      status folders planning/ promoted/
  archive/    requests/ and plans/ (status archived, by kind) and dropped/ (status dropped)
An item is a *.md file directly inside a status folder; a file at the root of a collection (README.md) is not one.
The groups file, optional, <data root>/groups.json: the groups of the pending panel (status), a JSON list in display
order, each {"id": <kebab-case, unique>, "title": {"en": <text>, "pt": <text>, "es": <text>}}; the field subject of a
plan or request names one of its ids.
Its entry's path is relative to the folder above the data root (maintainers/requests/doing/x.md). The fields are
those of scripts/index.schema.json, which the script reads and validates (type, enum, required, properties,
additionalProperties, items, pattern, maxItems, minItems, minimum, $ref). history holds one entry per change, in UTC:
{"at": "YYYY-MM-DDTHH:MM:SSZ", "event": "status"|"step"|"effort"|"steps", "from": ..., "to": ..., "step": <id, step and
effort only>, "reason": <text, the status entry of a repair only>}; a creation is {"event": "status", "from": null,
"to": <first status>}; steps: the steps of a request in doing changed (set steps=), from and to the step ids before and
after joined by commas (from null with none before); a start by the person's decision (move --start-anyway) adds
"accepted": [<each reason of eligible it went past>] to its status entry to-do -> doing, the only entry that may hold
it.
A step of a request with more than one step also keeps base, the commit it started from (written when it goes to
doing), and sha, the commit its review approved (needed when it goes to done), each a list of {"name": <repo>, "sha":
<sha>}, one per repository of the work, as repos; the next step, the first one not done, is computed, never stored.

In progress: a request is in progress when this index holds it in doing, or when the index of requests at the tip of a
work branch of origin does (refs/remotes/origin/<branch> as git holds them, with no fetch: the caller fetches first;
developer's too, from a work clone; every branch but qa and main (the permanent ones of scripts/git-flow.json above
developer), HEAD and the branch checked out here, whose state is this index, unless origin holds it at another commit
than HEAD: a checkout behind its remote reads that branch too). next, eligible, status and the start (move
<name> doing) and drop of a request read that view: such a request in to-do here with no later status change here than
the branch's (a put back made after that start makes the branch stale), or not here at all and not in the archive (born
in that branch), counts as doing, with the branch named (status: "branch <branch>"; the start and drop: "doing on the
work branch <branch>"); one in dev or beyond here keeps its status (delivered). The view is never written: list, show
and every write read the indexes as they are.

Names: x, x.md, request:x or plan:x. Without the kind, a name both a plan and a request have is a usage error. A name
is unique per kind across the three collections.

Transitions (anything else is refused, naming the allowed ones):
  request  (new) -> to-do; to-do -> doing | dev | dropped; doing -> to-do | dev; dev -> qa; qa -> main;
           main -> archived; and dev -> main for a request of custom/ alone: one whose repos are all of the kind
           custom of the git flow (scripts/git-flow.json "kinds": custom, custom/pocs/<x>, custom/tools/<x>), which
           has no qa (none of them when git-flow.json is not beside this script); and dev -> doing only by move
           --repair (a request with a step not done, its status entry holding the reason)
  plan     (new) -> planning; planning -> promoted | dropped; promoted -> archived

Commands:
  list [--status <s>[,<s>]] [--kind request|plan] [--group <g>] [--archive] [--json]
        One line per item, "kind:name  status  path  summary", sorted by kind and name; the archive only with
        --archive (or a --status of it). "items: none" when nothing matches. list, find, next and reached on a data
        root with no index file at all (not migrated yet, or nothing added yet) say "no index at <root>/: ..." in place
        of finding nothing (exit 0; --json prints its empty form).
  show <name> [--json]
        The fields of the index, one "field: value" line each, then one "accepted: <reasons, "; ">" line per start by
        the person's decision in its history, then "---" and the file's content. Archived items too.
        A request with repos also gets, read from git and never stored, one "repo: <repo> <sha> tag <tag>|no tag
        yet" line per entry (the oldest version tag holding its sha, as reached reads it), and, in dev or qa, one
        "missing: <repo> (...), ...: it stays in <status> until every one is in <qa|main>" line naming the
        repositories that do not hold it yet (reached; a request of custom/ alone in dev: main). A request with steps
        also gets "next: <the first step not done>" ("next: none (every step done)"), after the fields. --json adds
        "repos": [{name, sha, tag, state}] and, for a request, "next" (the id, or null with no step or every one
        done).
  find <word>... [--archive]
        The items whose name, summary, subject and keywords hold every word (case aside), in the line format of list.
        No hit:
        says so in one line, then searches the content of the indexed files and prints each item whose file holds
        every word, with its first line holding one of them.
  next [<group>] [--all] [--json]
        The request to run next, per group (focus, after --group-alias; no focus: the group -). Eligible: a request in
        to-do, ready true, every required after satisfied (that request in dev, qa or main, or archived; never
        dropped, never missing) and no notWith with a request in doing, whichever side lists the other, across
        groups. Order among the eligible of a group, the one order of next and of the Requests table and Next to run
        of status: round ascending (none last), then criticality high, medium, low, none (an inferred one as its
        level), then priority high, medium, low (none: medium), an item never before a request eligible there too
        that it comes after (required or suggested), then created, then name. Prints "<group>  kind:name  status
        path  summary": the first of each group with a request in to-do ("<group>  none" when none is eligible), of
        <group> alone, or with --all every eligible one in order. Next to run of status offers, of the firsts it
        prints for every group, the first in that order. A request a work branch holds in doing is doing (In
        progress).
  add <kind> <name> [--file <path>] [<field>=<value>...]
        A new item, status to-do (request) or planning (plan), created and since today, its creation in history. The
        file must already be <collection>/<status>/<name>.md, or --file (a file inside the data root) moves there.
  set <name> <field>=<value>... [--step <id>]
        Changes planning and content fields: summary keywords focus subject criticality criticalityInferred priority
        target (both, product or maintenance: where it is built), and for a request ready type round after notWith
        branch plan repos steps, for a plan request; on an archived item only reason and by. subject is an id of the
        groups file (add and set refuse, writing nothing, any other, or any subject with no valid groups file).
        criticalityInferred=true marks a criticality inferred by its impact and effort, not given by the person (shown
        <level>*): refused on an item with no criticality after the write; a criticality set without it in the same
        command removes it, criticality=null removes both, criticalityInferred=false removes it.
        by= on a dropped request also moves every after and notWith reference to it in requests/ to that item, as
        drop --by does (printed as "referenced by:"), so a drop can be the move alone and its reason and substitute a
        write of their own. status, path, since, history, kind, name and created are refused (move, drop and archive
        change them).
        steps= on a request: a step done never changes nor leaves (refused, writing nothing); out of to-do, with more
        than one step before or after, no step changes its status there (a new one comes in pending: the status
        changes by --step only); on a request in doing,
        a change of the step ids (steps added, split, reordered; a request with none gains them) appends one history
        entry {"event": "steps", "from": <ids before>, "to": <ids after>}, the request's "### stepN:" headings
        edited first so check's steps holds (bash scripts/aiwp-cmds.sh commits it, shape --steps).
        --step <id>: status= and effort= of that step, each change appended to history (event step or effort), and
        base= and sha= (a JSON list of {"name", "sha"}; null removes it), with no history entry. In a request with
        more than one step, status=doing needs the step's base (given in the same command, or already there) and
        status=done its sha and its summary, a section "## Stopped — <step id> — <yyyy-mm-dd>" (em dashes, U+2014)
        of the request's file (## Stopped and ## Stopped — <date> name no step), and the base and sha of a step
        done never change (only steps-reset sends it back); one step or none: neither.
        A name a plan and a request both have resolves to the request with --step, or when every field given is a
        request's alone (steps, repos, ready...).
  move <name> <status> [--request <request>] [--start-anyway]
  move <name> doing --repair --reason <text>
        Moves an item within its collection: status, path, since, one history entry, and the file. to-do -> doing
        checks the eligibility of next, as eligible does (In progress: a request a work branch holds in doing is
        refused, naming it): a refusal (ready not true) is refused naming every reason;
        reasons that are only the person's decision (a required after not satisfied, a notWith in doing) are refused
        naming them and --start-anyway, unless --start-anyway is given: then the move is made, its history entry
        holds "accepted": [<each reason>], and a second line "accepted: <reasons, "; ">" is printed; an eligible
        request moves with no accepted. --start-anyway on any move but a request to doing (its start), or with
        --repair: usage error. planning -> promoted needs --request, an existing request, stored in request. dropped
        and archived are refused: drop and archive.
        --repair: a request in dev with a step not done comes back to doing (it was merged with steps pending), the
        reason in its status entry; refused from any other status, with every step done or none, and without
        --reason (usage); bash scripts/aiwp-cmds.sh commits it ("chore(requests): repair <name>", shape --repair).
  drop <name> [--reason <text>] [--by <name>]
        A request in to-do or a plan in planning goes to archive/dropped/: its entry leaves its index for the
        archive's (status dropped), with --reason and --by stored. A request a work branch holds in doing (In
        progress) is refused, naming the branch. Never refused for the items that reference it:
        prints them; with --by every after and notWith reference to it in requests/ moves to that item.
  archive [--plans|--requests] [--days <n>]
        The requests in main and the plans promoted since more than <n> days (default 7) go to archive/requests/ and
        archive/plans/ (status archived); prints them. Nothing to archive: says so and writes nothing.
  progress <name> [--json]
        A request's steps from the index and its history: one line per step "<id>  <status>  <effort>  <model>
        <time>", the time only when history has it (a step done: from its last start, the step event to doing, to its
        done; the step doing: since its start, "so far"), the current step (the one doing, else the first not done),
        the effort done over the total in units (low 1, medium 2, high 3, xhigh 4, max 5: an effort raised at the
        circuit breaker weighs more) and the percent, the next step ("next: <id>", the first one not done; none:
        "next: none (every step done)"; no steps: no line), the time running (the steps done plus the current one),
        and the forecast: the time per unit of the steps done with their start and end in history, times the units
        left; none such: "forecast: no basis yet"; every step done: "forecast: nothing left". Read only. --json adds
        "next".
  eligible <name>
        Whether a request may start now, by the rules of next, its reasons in two kinds (the one place they are told
        apart; callers reuse this command). Refusals: not in to-do, ready not true. The person's decisions: a required
        after not in dev, qa, main or archived ("required <x> is <status>", "required <x> not found"), a notWith in
        doing, whichever side lists the other ("notWith <x>, which is doing"). Prints "eligible: request:<name>"
        (exit 0, no reason); "not eligible: request:<name>: <every reason, refusals first, "; ">" (exit 1, at least one
        refusal); or, with only decisions, "ask: request:<name>: <each reason, "; ">" (exit 3: the person decides; move
        --start-anyway starts it, /request asks; a caller that reads any non-zero exit as a refusal still refuses).
        Before it, one "warning: suggested <x> is <status>: <name> runs out of that order"
        line per suggested after still in to-do or doing, whatever the exit. Read only. A request a work branch holds
        in doing (In progress) is doing, for its own status and for a notWith.
  steps-left <name> [--json]
        Read only: whether the work of a request may enter its base and the request dev. A request with more than one
        step and a step not done: "steps left: request:<name>: <id> <status> (<effort>), ...; next: <id> (<effort>)",
        exit 1, so /merge, the gate's phases 1 and 2 and merged refuse it (scripts/lib/index-driver.sh,
        index_steps_done). Every step done, or one step or none (as before steps had records): "steps left: none:
        request:<name> (<every step done | one step or none>)", exit 0. --json: {name, status, multiStep, left:
        [{id, status, effort}], next}, the same exit.
  steps-reset <name> --at <repo>=<path>[,<repo>=<path>...]
        Each step done of a request whose sha names a repository given and is not an ancestor of HEAD of its path
        (the clone of the work branch: git merge-base --is-ancestor; a commit it does not have is none) goes back to
        pending, its base and sha removed, one history entry "step done -> pending" each; prints "reset: request:<name>
        <id> done -> pending: <repo> <sha> not in the work branch" per step, or "already: no step to reset". A step
        done with no sha (before this record) stays. Refused: a path that is not a git repository with a commit.
        bash scripts/aiwp-cmds.sh open --request runs it with its clones (a work discarded, a new branch from the
        base) and commits it ("chore(requests): steps of <name> reset", shape --reset).
  repairs [--json]
        Read only: each request in dev with a step not done, by name, "request:<name>  dev  <path>  pending: <ids>",
        then "  repair: <--index-command> move <name> doing --repair --reason "<why>"", for the person to decide
        one by one; none: "repairs: none". --json: [{name, status, path, pending, repair}].
  history <name> [--git]
        One line per history entry: "<at>  <event>[ <step>]  <from> -> <to>[  (reason: <reason>)]" (- for null), a
        start by the person's decision ending "  accepted: <reasons, "; ">". --git adds the short sha and date of the
        commit that first held the entry in an index of the data root (read only); outside a git work tree it says so.
  reached qa|main [--at <repo>=<revision>[,...]] [--workspace <dir>] [--json]
        Read only, from git: per request in the status a promotion moves from (dev for qa, qa for main; and for
        main, dev for a request of custom/ alone, whose repositories have no qa: it goes from dev straight to main,
        and reached qa says "request:<name>  stays: no qa, its repositories of custom/ go to main"), sorted by
        name, whether its code is in the branch: "request:<name>  reached <branch>" when the sha of every entry of
        its repos is an ancestor of <branch> of that repository (origin/<branch> or the local one; --at: of the
        revision given for that repository instead, the candidate a production takes), else "request:<name>  stays:
        <repo> (not in <branch> yet | no such repository or commit here), ..." (no repos: "stays: no repos
        recorded"). A repository of repos is the one holding the data root when its name is --self-repo's, else
        projects/<name> under the workspace (default: the folder above the data root), else <name> itself (custom,
        custom/pocs/<x>, custom/tools/<x>); one with no developer or no qa is outside the git flow and neither holds a
        request back nor moves it, so a request needs at least one repository of the flow (for a request of custom/
        alone: developer and main, its flow having no qa; a repository of custom/ in a request with a project is
        outside, as before: the projects move it). /promote qa and /promote main (of projects, and of a target of
        custom/) move the ones reached (scripts/lib/index-driver.sh index_promote_commit). The tag of a repository,
        here and in show, is the oldest version tag holding the sha (<prefix>X.Y.Z or <prefix>X.Y.Z-rc.N, the one
        fewest commits after it): never stored in the index.
  status [--doing | --open | --done | --archive <days>] [--json] [--works <json>] [--language <setting>]
        Read only: one view of /new-request --status, whole, as Markdown (blocks separated by a blank line, the
        tables meant to be shown outside a code block so they render), sorted stably, so the same index, groups file,
        git refs and open works print the same bytes (the clock only by --archive); it writes nothing and runs no
        fetch; a request a work branch holds in doing is doing (In progress), its branch in its row, and in Dead
        sessions with no open work here "in doing on the work branch <branch>, with no open work here" (never
        "index out of date"). Every view starts with one line: "Index: <branch> <short sha> · remote <its upstream, else
        origin/<branch>> <short sha>" as git holds them, with no fetch ("remote none" with neither; outside git "Index:
        not in a git repository"), then the legend of the traffic light: 🔵 running, 🔴 high, 🟡 medium, 🟢 low, ⚪ no
        criticality. The labels, titles and texts are in the language of --language (the Claude Code setting
        language the wrapper reads: portuguese, português, pt-...: Portuguese; spanish, español, es-...: Spanish;
        anything else, or none: English), the criticality words and the word running too; the statuses, summaries,
        names, paths, shas, tags and commands stay as the index and git give them.
          (no view), --open  the pending panel, the active statuses only (requests in to-do and doing, plans in
                      planning). With a valid groups file, one block per group of it holding an item, in its order,
                      opened by "### <its title in the language>"; the items with no subject of it come after, per
                      focus (after --group-alias; none: -), their table titles ending " (group <g>)"; with no groups
                      file, all of them per focus. A groups file that cannot be read or is invalid: one line naming it
                      and the problem after the first line, and the panel groups by focus. Per block, two bold titles
                      and Markdown tables, an empty one left out, the columns "| | Order | Criticality | Path |
                      Summary |": "Requests", the ones in doing by name, then the free ones (eligible by the rules of
                      next) by round (none last), criticality (high, medium, low, none), priority (none: medium),
                      never before a request of the table it comes after (an after, required or suggested), created,
                      name; "Blocked and pending without a request", the requests next leaves out and the plans in
                      planning, by criticality, the requests before the plans at the same one, never before an item
                      of the table it comes after, name. The first cell is the traffic light (🔵 for doing, else by
                      criticality); Order counts each table from 1; Criticality is the level, "*" after it when
                      criticalityInferred, — with none. Path: the file; a request in doing "<name> running: session
                      <session>, step <step>, branch <branch>|-" (the session of its open work in --works, "session
                      unknown" with none, "no open work" with no work; the current step as it is, "every step done",
                      no steps: no step part; no --works: "<name> running: unknown (no --works given)"), never a run
                      command. Summary: the index's, then " — " and its tail joined by "; ": "depends on <x>
                      (<status>|not found), ..." for its afters; per reason of eligible of a blocked request "to
                      decide: its open decisions, by you", "to decide: nothing, it waits for <x> (<status>)", "to
                      decide: nothing, it waits for <x> to leave doing"; "no request" last for a plan. Then "With you":
                      the requests in to-do with ready not true by created, "- <path> — <summary> (asked <created>)"
                      ("- none", "- nenhuma decisão", "- ninguna decisión"); "Dead sessions": each open work of a
                      request in doing whose session is not running ("running": false), with "resume: <run command>
                      <request>, in a new session; end: <close command> <work> --discard", never run; each request in
                      doing no work records and each work whose request is not in doing, "(index out of date)"
                      ("- none", "- nenhuma sessão", "- ninguna sesión"; no --works: "- unknown (no --works given)");
                      last "Next to run": the ones in doing named, the request of next (of the first request next prints
                      for each group, the first in the order of next, whatever subject group it sits in: "<run command>
                      <name>", in a new session; none: said) and the plan in planning of the highest criticality, ties
                      by group order and name ("<plan command> <plan>" turns it into a request, or the architect; none:
                      said). Nothing at all in the groups: one line.
          --doing     one table of the requests in doing, by name, with the columns "| | Name | Path | Summary |
                      Detail |"; Detail: "<work>; branch <branch>|-; clones <clones>|none; <current step>, <done> of
                      <total> effort units, <percent>%" ("every step done"; no steps: "no steps in the index"; the
                      work "no open work" when no work of --works records it).
          --done      one table each of dev, qa and main (an empty one left out), by name, the same columns; Detail:
                      "repo <repo> <sha> tag <tag>|no tag yet" per entry of repos (as show; none: "no sha
                      recorded") and, in dev or qa, the "missing:" of show, joined by "; ".
          --archive <days>  only the archive: a line with the window, then one table of archived and one of
                      dropped, what was archived or dropped in the last <days> days (since), the newest first; Detail:
                      "since <date>", and "reason <reason>" and "by <name>" of a drop. The days are required, a whole
                      number.
        --doing, --done and --archive end with one "Other statuses: ..." line, the count of every active status of
        requests and plans the view does not show (the archive left out); the panel has none.
        --works: the open works, a JSON list of {"work": <work>, "request": <its request, a name or its path>,
        "clones": [<clone>...], "session": <the session name of its request>, "running": true|false}, session and
        running optional (no running: never a dead session), filled by the wrapper from its own status and the store
        of session names. --json: one document {"version": 1, "view", "days", "noIndex", "items": [{"section",
        "group", "order", "kind", "name", "status", "summary", "reason", "source", ...the fields of the view}],
        "counts": {<kind>: {<status>: <n>}}, "run"}, whatever --language says. Refused, one line on stderr and nothing
        on stdout, exit 2: two views at once, --archive with no days or days that are not a whole number, an unknown
        option.
  check
        The invariants, one "FAIL <id>: <detail>" line per failure, else OK:
          entry-file     every entry has its file
          file-entry     every file of a status folder has its entry
          folder-status  the path of an entry is the folder of its status
          unique         kind and name unique across the collections, and every path
          reference      plan, request, after, notWith and by resolve, in the collections or the archive
          schema         the index and each entry are valid against index.schema.json; step only on the events step
                         and effort; accepted only on the status entry to-do -> doing; reason only on the status
                         entry of a repair
          transition     the last status event of history is an allowed transition to the current status (a repair,
                         dev -> doing with a reason, too)
          cycle          no cycle in the required afters
          steps          a request in to-do or doing: the ids of its "### stepN:" headings in the section
                         "11. Steps and effort" are the ids of steps, in order (both none is fine)
          groups         the groups file, when there is one, is valid; the subject of each item in to-do, doing or
                         planning is one of its ids (no groups file: none has a subject)
          inferred       no entry has criticalityInferred true with no criticality
  shape <commit> <name>... [--to <status>] [--set <field>[,<field>...]] [--edited] [--readme]
  shape <commit> <name>... --add [--to doing]
  shape <commit> <name> --step <id>
  shape <commit> <name> --steps | --reset
  shape <commit> <name> --to doing --repair
        Read only: whether a commit of the git repository holding the data root, against its one parent, is the
        operation on those items and nothing else, compared field by field (a commit of an operation is checked
        before it is pushed: bash scripts/aiwp-cmds.sh open --request, close --discard, /merge's merged). Every path
        it changes is an index.json of the data root or a file of a named item; every other entry of every index,
        and each index's fields besides items, is equal. Each named item:
          a move (its status changed): only status, path, since and history differ, the status change an allowed
          transition (to --to when given; dev -> main only for a request of custom/ alone, Transitions), each path
          the folder of its status, since a date, history the parent's
          plus one entry at its end, {"at", "event": "status", "from": <old>, "to": <new>} and nothing else (a start,
          to-do -> doing, may also hold "accepted": a non-empty list of non-empty texts, move --start-anyway's); its
          file renamed from the old path to the new, a regular file both sides with its content 100% equal (the
          same blob);
          --set <fields>: those fields may change too (/merge's repos; reason and by only on an entry of the archive
          on both sides, the record of a drop); --edited: the file's content may change (a commit of content,
          /merge's Execution block), never its mode; with no status change, one of the two is needed and status,
          path, since and history stay as they were; --set with by, a request dropped with a by: the entries of
          requests/index.json may also change by exactly the move of their after and notWith references to it onto
          that by (set's, nothing else);
          --readme: the archive's README.md (archive/README.md of the data root) may be added, a regular file (a
          drop's record or an archive that wrote it);
          --add: a new item, no entry in the parent, its entry in its first status with its creation alone in
          history, its file added at its path (open's commit of a request written by hand); with --to doing, a
          request born in doing (open --new): its entry in doing with its creation and its start (to-do -> doing)
          alone in history, its file added in doing/, never in to-do/;
          --step <id>: a step record of a request (set --step, committed at once by bash scripts/aiwp-cmds.sh index
          set <name> --step <id>): only status, effort, base and sha of that step differ, every other step and field
          as it was, its entry in the same collection, history the parent's plus the entries of the changes of status
          and effort at its end, each {"at", "event": "step"|"effort", "from", "to", "step": <id>}, the last of each
          event giving the step's new value (base and sha have none; with more than one step, never those of a step
          done in the parent); its file unchanged. Goes alone, with one name.
          --steps: the steps of a request in doing changed (set steps=): only steps and history differ, every step
          done of the parent present and identical, history the parent's plus, when the ids changed, the one entry
          {"at", "event": "steps", "from", "to"} of the ids before and after; with more than one step, every step
          keeps its status and a new one is pending; its file may be edited in place (its step headings), a regular
          file. Goes alone, with one name.
          --reset: steps-reset: only steps going from done to pending with their base and sha removed, every other
          step and field as it was, history the parent's plus one {"at", "event": "step", "from": "done", "to":
          "pending", "step"} per step reset, in order; its file unchanged. Goes alone, with one name.
          --repair (with --to doing, one name): the move dev -> doing of move --repair, its status entry also holding
          a reason, with a step not done.
        Prints "shape: ok <sha> (<items>)" (exit 0), or "refused: <sha> is not that operation alone:" and one
        "FAIL shape: <difference>" line per difference (exit 1). A merge commit, or one with no parent, is refused.

The merge driver (git's merge driver aiwp-index, scripts/lib/index-driver.sh):
  merge-driver <base> <ours> <theirs> <path>
        The structured merge of one index.json, run by git (%O %A %B %P) whenever both sides of a merge changed it,
        with or without a text conflict, only with no --root (a wrapper that passes one never reaches it). Declared
        by a .gitattributes line "<index.json> merge=aiwp-index" (this repository: maintainers/requests/, plans/ and
        archive/; the custom layer: requests/, plans/ and archive/, written by aiwp new) and configured in the
        repository's own git config, merge.aiwp-index.name and merge.aiwp-index.driver = python3 -I -B '<absolute
        path of this script>' merge-driver %O %A %B %P: by bash scripts/aiwp-cmds.sh open in every clone, new or
        reused, by scripts/setup-claude.sh in custom/, and by scripts/caw-work.sh open in the maintenance's clones.
        Records match by kind and name, never as lines; only each side's differences apply: an addition, a deletion,
        a field change; a change both sides made alike enters once. It resolves every difference with no question,
        and the order of the items in the file is no criterion (the result is written sorted). A move (status, path,
        since, history) is one unit, entering whole or not at all; the histories of the two sides merge as the base
        plus each side's appended entries, ordered by their at, an entry both appended once. The same move on both
        sides (the same status and path: two works that started the same request) is one result, theirs' since and
        status entry. Where the two sides differ, theirs wins (the commit merged in: in the flows, the base,
        developer, brought into the work branch, the state that entered first): the same field changed two ways
        takes theirs; two different moves of one item, a status change appended on each side that is not the same
        move, or a history whose base entries a side rewrote keep theirs' record whole ("delivered by the other
        work" when theirs is in dev or beyond); a record changed on one side and removed from this index on the other
        (deleted, or moved to another collection: archived, dropped) stays removed, as the index it went to holds it.
        Each resolution is one line on stderr ("<kind>:<name>: ..."), exit 0. The result is written as every write
        (sorted, indented) and must pass what its own file can show of check (schema, unique, transition); the full
        check, files against entries, runs after the merge (below). It stops only on a side that is not an index or a
        result that would fail that check (a side invalid itself): ours left as it was, exit 1 (git marks the path
        conflicted), each failure on stderr.
  Git falls back to a plain text merge, with no error, when the driver is declared and not configured. So the flow
  merges of a work branch (scripts/aiwp-gate.sh phase 1; the maintenance's bash scripts/caw-work.sh run <work> -- git
  merge and its way down) first refuse, merging nothing, when a path changed on either side since the merge base has
  the attribute merge=aiwp-index and merge.aiwp-index.driver is not configured there, naming the configuration and
  the command that writes it; and after the merge they run check on the data root of each such index
  (<data root>/<collection>/index.json) and fail on a failure.

Values of <field>=<value>: JSON when they parse as JSON (lists, objects, numbers, true, false, null), else the text;
null removes the field.

Writes. Every write (add, set, move, drop, archive) computes the new state in memory, checks it with the files where
they would be, and is refused, writing nothing, when the result has a failure the indexes did not have before. An
index is written whole, indented, one field per line, items sorted by kind and name, UTF-8, through a temporary file
and a rename, and only when it still holds what was read: changed meanwhile (another session), the write is refused
and nothing is written (an index already written by it is put back; the archive is written first). A symbolic link
below the data root, as an item file, a folder or an index, is never followed: add, move, drop and archive refuse it.
The indexes are written first, then the files move (on the filesystem only: the caller stages and commits by path;
git is only read, by history --git, show, reached and shape). The same operation run again
completes an interrupted one (an index written and its file not moved, a file moved and its index not written, an
entry in both indexes) without a second history entry; a completed one says "already" and exits 0.

Environment: AIWP_INDEX_NOW=<YYYY-MM-DDTHH:MM:SSZ> replaces the clock (tests).
Exit codes: 0 ok (merge-driver: merged); 1 a refused operation, a failed check, an unreadable index or a merge
stopped on an invalid side; 2 usage error (an unknown or ambiguous name included); 3 eligible only: the request needs
the person's decision (its reasons only a required after or a notWith in doing).

Examples:
  python3 -I -B scripts/index.py --root custom next
  python3 -I -B scripts/index.py --root custom list --status to-do,doing
  python3 -I -B scripts/index.py --root custom find invoice export
  python3 -I -B scripts/index.py --root custom add request invoice-export summary="Export invoices as CSV" \\
      ready=true focus=billing
  python3 -I -B scripts/index.py --root custom move invoice-export doing
  python3 -I -B scripts/index.py --root custom move invoice-pdf doing --start-anyway
  python3 -I -B scripts/index.py --root custom set invoice-export --step step1 status=done
  python3 -I -B scripts/index.py --root custom set invoice-export --step step2 status=doing \\
      base='[{"name": "billing-api", "sha": "1a2b3c4"}]'
  python3 -I -B scripts/index.py --root custom move invoice-export doing --repair --reason "merged after step2"
  python3 -I -B scripts/index.py --root custom repairs
  python3 -I -B scripts/index.py --root custom drop plan:old-export --reason "absorbed" --by invoice-export
  python3 -I -B scripts/index.py --root maintainers --group-alias all=prod next prod --all
  python3 -I -B scripts/index.py --root custom status --doing --works '[{"work": "2026-12-07-x", "request": "x"}]'
"""

import copy
import datetime
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA_FILE = os.path.join(HERE, 'index.schema.json')
EXIT_OK, EXIT_FAILED, EXIT_USAGE = 0, 1, 2
# eligible only: what holds a request back is the person's decision alone (a required after, a notWith in doing).
EXIT_ASK = 3
INDEX = 'index.json'
VERSION = 1
COLLECTIONS = ('requests', 'plans', 'archive')
# The order a write that changes several indexes writes them: the archive first, so an operation stopped between two
# writes leaves an entry in both indexes (the same operation run again completes it), never in neither.
WRITE_ORDER = ('archive', 'requests', 'plans')
KINDS = ('request', 'plan')
ACTIVE = {'request': 'requests', 'plan': 'plans'}
STATUSES = {'request': ('to-do', 'doing', 'dev', 'qa', 'main'), 'plan': ('planning', 'promoted')}
ARCHIVE_STATUSES = ('archived', 'dropped')
ALL_STATUSES = STATUSES['request'] + STATUSES['plan'] + ARCHIVE_STATUSES
INITIAL = {'request': 'to-do', 'plan': 'planning'}
# The active statuses: the ones of the pending panel (status) and of the check of subject.
ACTIVE_STATUSES = ('to-do', 'doing', 'planning')
# The one table of the allowed transitions: from (None: the creation) -> the statuses it may go to.
TRANSITIONS = {
    'request': {
        None: ('to-do',),
        'to-do': ('doing', 'dev', 'dropped'),
        'doing': ('to-do', 'dev'),
        'dev': ('qa',),
        'qa': ('main',),
        'main': ('archived',),
    },
    'plan': {None: ('planning',), 'planning': ('promoted', 'dropped'), 'promoted': ('archived',)},
}
# The status an item has when archive takes it.
ARCHIVE_FROM = {'request': 'main', 'plan': 'promoted'}
# A required after is satisfied by a request in one of these.
SATISFIED = ('dev', 'qa', 'main', 'archived')
DEFS = {
    ('requests', 'request'): 'request',
    ('plans', 'plan'): 'plan',
    ('archive', 'request'): 'archivedRequest',
    ('archive', 'plan'): 'archivedPlan',
}
SETTABLE = {
    'request': ('summary', 'keywords', 'focus', 'subject', 'criticality', 'criticalityInferred', 'priority', 'target',
                'ready', 'type', 'round', 'after', 'notWith', 'branch', 'plan', 'repos', 'steps'),
    'plan': ('summary', 'keywords', 'focus', 'subject', 'criticality', 'criticalityInferred', 'priority', 'target',
             'request'),
}  # fmt: skip
ARCHIVE_SETTABLE = ('reason', 'by')
MOVED = ('status', 'path', 'since', 'history')
FIXED = ('kind', 'name', 'created')
STEP_SETTABLE = {'status': 'step', 'effort': 'effort'}
# The data of a step in a request with more than one step, set with no history entry: the commit the step started from
# (base, written when it goes to doing) and the commit its review approved (sha, needed when it goes to done), each a
# list of {name, sha}, one per repository of the work, as repos.
STEP_DATA = ('base', 'sha')
# The history event of the steps of a running request changed (set steps= on a request in doing).
STEPS_EVENT = 'steps'
# The one transition outside TRANSITIONS: a request in dev with a step not done brought back to doing by move --repair,
# its status entry holding the reason.
REPAIR_FROM, REPAIR_TO = 'dev', 'doing'
FIELD_ORDER = ('kind', 'name', 'path', 'status', 'summary', 'keywords', 'created', 'since', 'history', 'focus',
               'subject', 'criticality', 'criticalityInferred', 'priority', 'target', 'ready', 'type', 'round',
               'after', 'notWith', 'branch', 'plan', 'request', 'repos', 'steps', 'reason', 'by')  # fmt: skip
HISTORY_ORDER = ('at', 'event', 'from', 'to', 'step', 'reason', 'accepted')
# The one status change whose history entry may keep the person's decision (accepted): the start.
START = ('to-do', 'doing')
STEP_ORDER = ('id', 'profile', 'model', 'effort', 'status', 'base', 'sha')
# The fields of a step in a row of progress.
STEP_ROW = ('id', 'profile', 'model', 'effort', 'status')
CHECK_IDS = (
    'entry-file',
    'file-entry',
    'folder-status',
    'unique',
    'reference',
    'schema',
    'transition',
    'cycle',
    'steps',
    'groups',
    'inferred',
)
PRIORITY_RANK = {'high': 0, 'medium': 1, 'low': 2}
# The groups file of a data root (<root>/groups.json): the ordered groups of the pending panel, each an id and a title
# per language; the subject of an item names one.
GROUPS = 'groups.json'
GROUP_ID_RE = re.compile(r'[a-z0-9]+(-[a-z0-9]+)*')
GROUP_LANGUAGES = ('en', 'pt', 'es')
NAME_RE = re.compile(r'(?!.*\.md$)[A-Za-z0-9][A-Za-z0-9._-]*')
SHA_RE = re.compile(r'[0-9a-f]{7,40}')
NOW_RE = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z')
SECTION_RE = re.compile(r'^(#{1,6})\s+11\.\s+Steps and effort\s*$', re.IGNORECASE)
HEADING_RE = re.compile(r'^(#{1,6})\s')
STEP_RE = re.compile(r'^###\s+(step[0-9]+):')
# The summary of a step that stopped, a section of the request's own file: "## Stopped — <step id> — <yyyy-mm-dd>" (em
# dashes, U+2014, with a space on each side). The older forms (## Stopped, ## Stopped — <date>) name no step.
STOPPED_RE = re.compile(r'^## Stopped \u2014 (step[0-9]+) \u2014 ([0-9]{4}-[0-9]{2}-[0-9]{2})\s*$')
DEFAULT_DAYS = 7
# The units of effort of a step, for the progress of a request, in the order of the effort levels (an effort it raises
# weighs more, never less); an effort the index does not know weighs as medium.
EFFORT_WEIGHT = {'low': 1, 'medium': 2, 'high': 3, 'xhigh': 4, 'max': 5}
# The promotions of the git flow: the branch a request reaches -> the status it moves from (to the branch's name).
PROMOTION = {'qa': 'dev', 'main': 'qa'}
# A request of custom/ alone (direct_request) has no qa: its transitions beyond TRANSITIONS, and its promotion.
DIRECT_TRANSITIONS = {'dev': ('main',)}
DIRECT_PROMOTION = {'main': 'dev'}
# The kind of repository of the git flow promoted from developer straight to main (scripts/git-flow.json "kinds"),
# and that table, beside this script.
DIRECT_KIND = 'custom'
FLOW_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'git-flow.json')
FLOW_KIND_PATTERNS = {}
# The permanent branches of the git flow, read once from git-flow.json; the work branches of origin are the others.
PERMANENTS = {}
PERMANENT_DEFAULT = ('developer', 'qa', 'main')
BASE_BRANCH = 'developer'
REMOTE_REFS = 'refs/remotes/origin/'
# The states of a repository that hold a request back from a promotion.
HELD = ('missing', 'not found')
# A version tag of any series: <prefix>X.Y.Z, or a candidate <prefix>X.Y.Z-rc.N.
VERSION_TAG_RE = re.compile(r'[A-Za-z]*(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(-rc\.[0-9]+)?')
# The version of the document of status --json, the contract the skills and the tests read.
STATUS_VERSION = 1
# The names a root uses in the status views (--run-command, --plan-command, --works-source): the product's by default.
RUN_COMMAND, PLAN_COMMAND, WORKS_SOURCE = '/request', '/new-request', 'aiwp-cmds.sh status'
CLOSE_COMMAND = 'bash scripts/aiwp-cmds.sh close'
INDEX_COMMAND = 'bash scripts/aiwp-cmds.sh index'
RUN_COMMAND_RE = re.compile(r'/[a-z0-9][a-z0-9-]*')
WORKS_SOURCE_RE = re.compile(r'[A-Za-z0-9][A-Za-z0-9 ._/-]{0,79}')


class Usage(Exception):
    """A usage error: exit 2."""


class Refused(Exception):
    """A refused operation or a failed check: exit 1."""


class Context:
    """The data root, the clock, the group aliases and the schema of one run."""

    def __init__(self, root, aliases, now, schema, self_repo=None, names=None):
        """Keeps the absolute data root, its folder name and parent, the aliases, now and today, the schema, the
        name repos records for the repository holding the data root (--self-repo), and the names of the status views
        and of repairs (names: {'run': --run-command, 'plan': --plan-command, 'works': --works-source, 'close':
        --close-command, 'index': --index-command})."""
        self.root = os.path.abspath(root)
        self.self_repo = self_repo
        self.run_command = (names or {}).get('run') or RUN_COMMAND
        self.plan_command = (names or {}).get('plan') or PLAN_COMMAND
        self.works_source = (names or {}).get('works') or WORKS_SOURCE
        self.close_command = (names or {}).get('close') or CLOSE_COMMAND
        self.index_command = (names or {}).get('index') or INDEX_COMMAND
        self.works = None
        self.on_branches = None
        self.overlaid = {}
        self._groups = None
        self.top = os.path.basename(self.root)
        self.parent = os.path.dirname(self.root)
        self.aliases = aliases
        self.now = now
        self.today = now[:10]
        self.schema = schema

    def index_file(self, coll):
        """The index file of a collection."""
        return os.path.join(self.root, coll, INDEX)

    def absolute(self, rel):
        """The absolute path of a path relative to the folder above the data root."""
        return os.path.join(self.parent, *rel.split('/'))

    def own_repo(self):
        """(name, folder) of the repository holding the data root, as --self-repo names it; None without the option,
        outside a git work tree, or when that repository tracks nothing of the data root (a copy of it extracted into
        a folder of another repository is not that repository)."""
        if not self.self_repo:
            return None
        top = git(['rev-parse', '--show-toplevel'], self.root)
        if not top or not git(['ls-files', '--', '.'], self.root):
            return None
        return self.self_repo, os.path.realpath(top.strip())

    def groups(self):
        """(groups, problem) of the groups file of the data root, read once: groups None with no file or an invalid
        one (problem: why, None with no file)."""
        if self._groups is None:
            self._groups = read_groups(os.path.join(self.root, GROUPS))
        return self._groups

    def group(self, item):
        """The group of an item: its focus after the aliases, - with none."""
        focus = item.get('focus')
        if not isinstance(focus, str) or not focus:
            return '-'
        return self.aliases.get(focus, focus)


# ---------------------------------------------------------------------------------------------------------------------
# Paths and files


def folder_of(kind, status):
    """The folder of a status, relative to the data root; None for a status the kind does not have."""
    if kind in STATUSES and status in STATUSES[kind]:
        return f'{ACTIVE[kind]}/{status}'
    if kind in ACTIVE and status == 'archived':
        return f'archive/{ACTIVE[kind]}'
    if kind in ACTIVE and status == 'dropped':
        return 'archive/dropped'
    return None


def collection_of(kind, status):
    """The collection an item of that kind and status lives in."""
    return 'archive' if status in ARCHIVE_STATUSES else ACTIVE[kind]


def expected_path(ctx, kind, name, status):
    """The path an item must have, relative to the folder above the data root; None for an unknown status."""
    folder = folder_of(kind, status)
    return None if folder is None else f'{ctx.top}/{folder}/{name}.md'


def status_folders():
    """Every status folder, relative to the data root."""
    folders = [f'{ACTIVE[k]}/{s}' for k in KINDS for s in STATUSES[k]]
    return folders + ['archive/requests', 'archive/plans', 'archive/dropped']


def scan_files(ctx):
    """The item files on disk: {path relative to the folder above the data root: absolute path}."""
    files = {}
    for folder in status_folders():
        directory = os.path.join(ctx.root, *folder.split('/'))
        if os.path.islink(directory) or not os.path.isdir(directory):
            continue
        for entry in os.scandir(directory):
            if entry.name.endswith('.md') and not entry.is_dir(follow_symlinks=False):
                files[f'{ctx.top}/{folder}/{entry.name}'] = entry.path
    return files


def read_text(path):
    """The text of a file, or None when it cannot be read."""
    try:
        with open(path, encoding='utf-8') as handle:
            return handle.read()
    except (OSError, UnicodeDecodeError):
        return None


def read_raw(path):
    """The bytes of a file, None when it does not exist."""
    try:
        with open(path, 'rb') as handle:
            return handle.read()
    except FileNotFoundError:
        return None


# ---------------------------------------------------------------------------------------------------------------------
# The schema subset


def read_groups(path):
    """(groups, problem) of a groups file: a JSON list in display order, each group {"id": <kebab-case, unique>,
    "title": {"en": <text>, "pt": <text>, "es": <text>}}. (None, None) with no file; (None, <why>) when it cannot be
    read or is not that list."""
    if not os.path.lexists(path):
        return None, None
    if os.path.islink(path) or not os.path.isfile(path):
        return None, 'not a regular file'
    try:
        with open(path, encoding='utf-8') as handle:
            data = json.load(handle)
    except (OSError, ValueError) as error:
        return None, f'not valid JSON ({error})'
    if not isinstance(data, list):
        return None, 'not a JSON list of groups'
    seen = set()
    for pos, group in enumerate(data):
        if not isinstance(group, dict) or set(group) != {'id', 'title'}:
            return None, f'group {pos} is not {{"id", "title"}}'
        gid, title = group['id'], group['title']
        if not isinstance(gid, str) or not GROUP_ID_RE.fullmatch(gid):
            return None, f'group {pos}: id {gid!r} is not kebab-case'
        if gid in seen:
            return None, f'id {gid} is given twice'
        seen.add(gid)
        if not isinstance(title, dict) or any(
            not isinstance(title.get(lang), str) or not title[lang].strip() for lang in GROUP_LANGUAGES
        ):
            return None, f'group {gid}: its title needs a text for each of {", ".join(GROUP_LANGUAGES)}'
    return data, None


def json_type(value, name):
    """True when the value has the JSON Schema type name (a bool is never an integer or a number)."""
    checks = {
        'string': lambda v: isinstance(v, str),
        'integer': lambda v: isinstance(v, int) and not isinstance(v, bool),
        'number': lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
        'boolean': lambda v: isinstance(v, bool),
        'array': lambda v: isinstance(v, list),
        'object': lambda v: isinstance(v, dict),
        'null': lambda v: v is None,
    }
    return checks[name](value)


def same_json(a, b):
    """True when two JSON values are equal with the same types (1 is not true)."""
    return type(a) is type(b) and a == b


def resolve_ref(schema, ref):
    """The definition a $ref of the form #/$defs/<name> points to."""
    prefix = '#/$defs/'
    if not ref.startswith(prefix) or ref[len(prefix) :] not in schema.get('$defs', {}):
        raise Refused(f'index.schema.json: unsupported $ref {ref}')
    return schema['$defs'][ref[len(prefix) :]]


def validate(value, rule, schema, where):
    """The errors of the value against the rule, in the subset the script uses; each "<where>: <problem>"."""
    errors = []
    if '$ref' in rule:
        errors += validate(value, resolve_ref(schema, rule['$ref']), schema, where)
    if 'type' in rule:
        names = rule['type'] if isinstance(rule['type'], list) else [rule['type']]
        if not any(json_type(value, n) for n in names):
            return errors + [f'{where}: expected {" or ".join(names)}, got {json.dumps(value, ensure_ascii=False)}']
    if 'enum' in rule and not any(same_json(value, e) for e in rule['enum']):
        allowed = ', '.join(json.dumps(e) for e in rule['enum'])
        errors.append(f'{where}: {json.dumps(value, ensure_ascii=False)} is not one of {allowed}')
    if isinstance(value, str) and 'pattern' in rule and not re.search(rule['pattern'], value):
        errors.append(f'{where}: {json.dumps(value, ensure_ascii=False)} does not match {rule["pattern"]}')
    if json_type(value, 'number') and 'minimum' in rule and value < rule['minimum']:
        errors.append(f'{where}: {value} is below {rule["minimum"]}')
    if isinstance(value, list):
        if 'maxItems' in rule and len(value) > rule['maxItems']:
            errors.append(f'{where}: more than {rule["maxItems"]} items')
        if 'minItems' in rule and len(value) < rule['minItems']:
            errors.append(f'{where}: fewer than {rule["minItems"]} items')
        if 'items' in rule:
            for pos, element in enumerate(value):
                errors += validate(element, rule['items'], schema, f'{where}[{pos}]')
    if isinstance(value, dict):
        errors += [f'{where}: {key} is required' for key in rule.get('required', ()) if key not in value]
        properties = rule.get('properties', {})
        for key, element in value.items():
            if key in properties:
                errors += validate(element, properties[key], schema, f'{where}.{key}')
            elif rule.get('additionalProperties') is False:
                errors.append(f'{where}: {key} is not a field here')
            elif isinstance(rule.get('additionalProperties'), dict):
                errors += validate(element, rule['additionalProperties'], schema, f'{where}.{key}')
    return errors


def load_schema(path=SCHEMA_FILE):
    """The schema the script validates with."""
    text = read_text(path)
    try:
        schema = json.loads(text) if text is not None else None
    except ValueError:
        schema = None
    if not isinstance(schema, dict) or not isinstance(schema.get('$defs'), dict):
        raise Refused(f'cannot read the schema {path}')
    return schema


# ---------------------------------------------------------------------------------------------------------------------
# State: the three indexes


def read_collection(ctx, coll):
    """One index as read: {file, raw (bytes or None), data (parsed or None), error (text or None)}."""
    path = ctx.index_file(coll)
    col = {'file': path, 'raw': None, 'data': None, 'error': None}
    if os.path.islink(path):
        col['error'] = 'is a link'
        return col
    try:
        col['raw'] = read_raw(path)
    except OSError as error:
        col['error'] = f'cannot be read: {error.strerror}'
        return col
    if col['raw'] is None:
        col['data'] = {'version': VERSION, 'items': []}
        return col
    try:
        col['data'] = json.loads(col['raw'].decode('utf-8'))
    except (ValueError, UnicodeDecodeError) as error:
        col['error'] = f'not valid JSON: {error}'
    return col


def items_of(col):
    """The entries of an index that are objects; none when it could not be read."""
    data = col['data']
    if not isinstance(data, dict) or not isinstance(data.get('items'), list):
        return []
    return [item for item in data['items'] if isinstance(item, dict)]


def load_state(ctx, strict=True):
    """The three indexes; strict (every command but check): an index that is not readable as an index fails."""
    state = {coll: read_collection(ctx, coll) for coll in COLLECTIONS}
    if strict:
        for coll, col in state.items():
            data = col['data']
            shaped = isinstance(data, dict) and isinstance(data.get('items'), list)
            if col['error'] or not shaped or not all(isinstance(i, dict) for i in data['items']):
                problem = col['error'] or 'not an index of the form {"version": 1, "items": [{...}]}'
                raise Refused(f'{ctx.top}/{coll}/{INDEX}: {problem} (run check)')
    return state


def no_index(ctx, state):
    """The line a query prints, in place of saying it found nothing, for a data root with no index file at all (not
    migrated yet, or nothing added yet); None when one of the three exists."""
    if any(col['raw'] is not None or col['error'] for col in state.values()):
        return None
    return (f'no index at {ctx.top}/: none of requests/, plans/ or archive/ has its {INDEX} yet (not migrated, or '
            'nothing added: the first add writes one)')  # fmt: skip


def entries(state, colls=COLLECTIONS):
    """(collection, entry) of every entry of the collections given."""
    return [(coll, item) for coll in colls for item in items_of(state[coll])]


def label(item, pos=None):
    """kind:name of an entry, or its position when it has none."""
    kind, name = item.get('kind'), item.get('name')
    if isinstance(kind, str) and isinstance(name, str):
        return f'{kind}:{name}'
    return f'item {pos}' if pos is not None else 'an item with no kind or name'


def is_entry(item):
    """True when an entry has a known kind and a text name and status, the least the invariants read."""
    return item.get('kind') in KINDS and isinstance(item.get('name'), str) and isinstance(item.get('status'), str)


# ---------------------------------------------------------------------------------------------------------------------
# check


def steps_of_file(text):
    """The step ids of the "### stepN:" headings of the section "11. Steps and effort", in order."""
    ids, level = [], None
    for line in text.splitlines():
        if level is None:
            found = SECTION_RE.match(line)
            if found:
                level = len(found.group(1))
            continue
        heading = HEADING_RE.match(line)
        if heading and len(heading.group(1)) <= level:
            break
        step = STEP_RE.match(line)
        if step:
            ids.append(step.group(1))
    return ids


def stopped_steps(text):
    """The step ids that have a section "## Stopped — <step id> — <yyyy-mm-dd>" in a request's file (a real date)."""
    ids = set()
    for line in (text or '').splitlines():
        found = STOPPED_RE.match(line)
        if not found:
            continue
        try:
            datetime.date.fromisoformat(found.group(2))
        except ValueError:
            continue
        ids.add(found.group(1))
    return ids


def steps_list(item):
    """The steps of an entry that are objects, in order."""
    steps = item.get('steps') if isinstance(item.get('steps'), list) else []
    return [s for s in steps if isinstance(s, dict)]


def multi_step(item):
    """True for a request with more than one step: its steps keep base and sha, and a step done needs its summary."""
    return item.get('kind') == 'request' and len(steps_list(item)) > 1


def next_step(item):
    """The id of the first step not done of a request, computed, never stored; None with no step or every one done."""
    return next((s.get('id') for s in steps_list(item) if s.get('status') != 'done'), None)


def joined_ids(steps):
    """The step ids of a list of steps joined by commas, as the history of a steps change holds them; None with none."""
    ids = [str(s.get('id')) for s in steps if isinstance(s, dict)] if isinstance(steps, list) else []
    return ','.join(ids) or None


def schema_failures(ctx, state):
    """The schema failures of the three indexes, as (id, detail)."""
    fails = []
    for coll in COLLECTIONS:
        col = state[coll]
        where = f'{ctx.top}/{coll}/{INDEX}'
        if col['error']:
            fails.append(('schema', f'{where}: {col["error"]}'))
            continue
        fails += [('schema', e) for e in validate(col['data'], ctx.schema, ctx.schema, where)]
        data = col['data']
        if not isinstance(data, dict) or not isinstance(data.get('items'), list):
            continue
        for pos, item in enumerate(data['items']):
            if not isinstance(item, dict):
                continue
            name = f'{where}: {label(item, pos)}'
            kind = item.get('kind')
            if kind not in KINDS:
                fails.append(('schema', f'{name}: kind must be request or plan'))
                continue
            if coll != 'archive' and ACTIVE[kind] != coll:
                fails.append(('schema', f'{name}: a {kind} in the {coll} index'))
                continue
            rule = ctx.schema['$defs'][DEFS[(coll, kind)]]
            fails += [('schema', e) for e in validate(item, rule, ctx.schema, name)]
            history = item.get('history') if isinstance(item.get('history'), list) else []
            for at, event in enumerate(history):
                if isinstance(event, dict) and (('step' in event) != (event.get('event') in STEP_SETTABLE.values())):
                    fails.append(('schema', f'{name}.history[{at}]: step goes with the events step and effort only'))
                if isinstance(event, dict) and 'reason' in event and not repair_event(kind, event):
                    fails.append(('schema', f'{name}.history[{at}]: reason goes only with the status entry of a '
                                            f'repair ({REPAIR_FROM} -> {REPAIR_TO}, move --repair)'))  # fmt: skip
                if isinstance(event, dict) and 'accepted' in event and not is_start(event):
                    fails.append(('schema', f'{name}.history[{at}]: accepted goes only with the status change '
                                            f'{START[0]} -> {START[1]}'))  # fmt: skip
    return fails


def is_start(event):
    """True when a history entry is the status change of a start (to-do -> doing), the one that may hold accepted."""
    return event.get('event') == 'status' and (event.get('from'), event.get('to')) == START


def reference_failures(listed, names):
    """The references of the entries that resolve nowhere, as (id, detail)."""
    fails = []

    def need(item, field, kind, target):
        """Records a reference that does not resolve."""
        if isinstance(target, str) and target not in names[kind]:
            fails.append(('reference', f'{label(item)}: {field} {kind}:{target} not found'))

    for _coll, item in listed:
        kind = item['kind']
        if kind == 'request':
            need(item, 'plan', 'plan', item.get('plan'))
            for after in item.get('after') if isinstance(item.get('after'), list) else []:
                if isinstance(after, dict):
                    need(item, 'after', 'request', after.get('name'))
            for other in item.get('notWith') if isinstance(item.get('notWith'), list) else []:
                need(item, 'notWith', 'request', other)
        else:
            need(item, 'request', 'request', item.get('request'))
        need(item, 'by', kind, item.get('by'))
    return fails


def flow_kind_pattern(path=FLOW_FILE):
    """The pattern of the names of the repositories of the kind custom of the git flow, read once from git-flow.json;
    None when the table is not there or has no such kind (then no request is of custom/ alone)."""
    if path not in FLOW_KIND_PATTERNS:
        try:
            with open(path, encoding='utf-8') as handle:
                spec = json.load(handle)['kinds'][DIRECT_KIND]
            FLOW_KIND_PATTERNS[path] = re.compile(spec['pattern'])
        except (OSError, ValueError, KeyError, TypeError, re.error):
            FLOW_KIND_PATTERNS[path] = None
    return FLOW_KIND_PATTERNS[path]


def direct_request(item):
    """True for a request of custom/ alone: at least one entry in repos, each a repository of the kind custom of the
    git flow (custom, custom/pocs/<x>, custom/tools/<x>), whose flow has no qa: it goes from dev straight to main."""
    if not isinstance(item, dict) or item.get('kind') != 'request' or not isinstance(item.get('repos'), list):
        return False
    pattern = flow_kind_pattern()
    names = [r.get('name') for r in item['repos'] if isinstance(r, dict)]
    return pattern is not None and bool(names) and all(isinstance(n, str) and pattern.fullmatch(n) for n in names)


def allowed_transitions(kind, item, source):
    """The statuses an item may go to from source: TRANSITIONS', and dev -> main for a request of custom/ alone."""
    allowed = TRANSITIONS.get(kind, {}).get(source, ())
    if direct_request(item):
        allowed = allowed + DIRECT_TRANSITIONS.get(source, ())
    return allowed


def promotion_source(item, target):
    """The status a request moves from when its code reaches the branch target: PROMOTION's, and for a request of
    custom/ alone dev for main (None for qa: it has none)."""
    if direct_request(item):
        return DIRECT_PROMOTION.get(target)
    return PROMOTION.get(target)


def promotion_branch(item):
    """The branch a request in dev or qa waits for (qa, main), None in another status."""
    status = item.get('status')
    for target in ('qa', 'main'):
        if promotion_source(item, target) == status:
            return target
    return None


def repair_event(kind, event):
    """True for the status entry of a repair (move --repair): a request from dev to doing, with a reason."""
    return (
        kind == 'request'
        and isinstance(event, dict)
        and event.get('event') == 'status'
        and event.get('from') == REPAIR_FROM
        and event.get('to') == REPAIR_TO
        and isinstance(event.get('reason'), str)
        and bool(event['reason'].strip())
    )


def transition_failures(listed):
    """The entries whose last status event is not an allowed transition to their status, as (id, detail)."""
    fails = []
    for _coll, item in listed:
        history = item.get('history') if isinstance(item.get('history'), list) else []
        events = [h for h in history if isinstance(h, dict) and h.get('event') == 'status']
        if not events:
            fails.append(('transition', f'{label(item)}: no status event in history'))
            continue
        last = events[-1]
        source, target = last.get('from'), last.get('to')
        allowed = allowed_transitions(item['kind'], item, source) if isinstance(source, (str, type(None))) else ()
        if target not in allowed and not repair_event(item['kind'], last):
            fails.append(('transition', f'{label(item)}: {source or "null"} -> {target} is not an allowed transition'))
        elif target != item['status']:
            fails.append(('transition', f'{label(item)}: the last status event goes to {target}, status is '
                                        f'{item["status"]}'))  # fmt: skip
    return fails


def required_of(item):
    """The names of the required afters of a request."""
    afters = item.get('after') if isinstance(item.get('after'), list) else []
    return [a['name'] for a in afters if isinstance(a, dict) and a.get('order') == 'required' and 'name' in a]


def cycle_failures(listed):
    """The cycles of the required afters among the requests, each once, as (id, detail)."""
    graph = {}
    for _coll, item in listed:
        if item['kind'] == 'request':
            graph.setdefault(item['name'], []).extend(n for n in required_of(item) if isinstance(n, str))
    fails, seen, done = [], set(), set()

    def visit(node, trail):
        """Walks the required afters from node, recording a cycle the first time it closes."""
        if node in done:
            return
        if node in trail:
            cycle = trail[trail.index(node) :] + [node]
            key = frozenset(cycle)
            if key not in seen:
                seen.add(key)
                fails.append(('cycle', 'required afters: ' + ' -> '.join(cycle)))
            return
        for nxt in graph.get(node, ()):
            visit(nxt, trail + [node])
        done.add(node)

    for node in sorted(graph):
        visit(node, [])
    return fails


def check_state(ctx, state, files):
    """Every failure of the invariants, as (id, detail), in the order of CHECK_IDS."""
    fails = schema_failures(ctx, state)
    listed = [(c, i) for c, i in entries(state) if is_entry(i)]
    names = {k: {i['name'] for _c, i in listed if i['kind'] == k} for k in KINDS}
    counts, paths = {}, {}
    for coll, item in listed:
        counts.setdefault((item['kind'], item['name']), []).append(coll)
        path = item.get('path')
        if isinstance(path, str):
            paths.setdefault(path, []).append(label(item))
    for (kind, name), colls in sorted(counts.items()):
        if len(colls) > 1:
            fails.append(('unique', f'{kind}:{name} is in {len(colls)} entries ({", ".join(colls)})'))
    for path, owners in sorted(paths.items()):
        if len(owners) > 1:
            fails.append(('unique', f'{path} is the path of {", ".join(owners)}'))
    for coll, item in listed:
        path = item.get('path')
        want = expected_path(ctx, item['kind'], item['name'], item['status'])
        if want is not None and collection_of(item['kind'], item['status']) == coll and path != want:
            fails.append(('folder-status', f'{label(item)}: path {path} is not {want} (status {item["status"]})'))
        if isinstance(path, str) and path not in files:
            fails.append(('entry-file', f'{label(item)}: no file {path}'))
    for path in sorted(set(files) - set(paths)):
        fails.append(('file-entry', f'{path} has no entry'))
    fails += reference_failures(listed, names)
    fails += transition_failures(listed)
    fails += cycle_failures(listed)
    for _coll, item in listed:
        if item['kind'] != 'request' or item['status'] not in ('to-do', 'doing') or item.get('path') not in files:
            continue
        text = read_text(files[item['path']])
        steps = item.get('steps') if isinstance(item.get('steps'), list) else []
        index_ids = [s.get('id') for s in steps if isinstance(s, dict)]
        file_ids = steps_of_file(text or '')
        if file_ids != index_ids:
            fails.append(('steps', f'{label(item)}: the file has {", ".join(file_ids) or "no step"}, the index '
                                   f'{", ".join(str(i) for i in index_ids) or "no step"}'))  # fmt: skip
    fails += group_failures(ctx, listed)
    fails += [('inferred', f'{label(i)}: criticalityInferred is true with no criticality')
              for _c, i in listed if i.get('criticalityInferred') is True and i.get('criticality') is None]  # fmt: skip
    return sorted(fails, key=lambda f: CHECK_IDS.index(f[0]))


def group_failures(ctx, listed):
    """The groups file that cannot be read, or else each active item whose subject is not one of its ids (no file:
    any subject), as (id, detail)."""
    groups, problem = ctx.groups()
    where = f'{ctx.top}/{GROUPS}'
    if problem:
        return [('groups', f'{where}: {problem}')]
    ids = [g['id'] for g in groups or []]
    known = f'one of {", ".join(ids)}' if ids else f'there is no {where}'
    return [
        ('groups', f'{label(i)}: subject {i["subject"]} is not a group of {where} ({known})')
        for _c, i in listed
        if i.get('status') in ACTIVE_STATUSES and 'subject' in i and i['subject'] not in ids
    ]


def fail_lines(fails):
    """The lines of failures."""
    return [f'FAIL {fid}: {detail}' for fid, detail in fails]


# ---------------------------------------------------------------------------------------------------------------------
# Writing


def ordered(item):
    """An entry with its fields in the order of the file, its history entries and steps too."""
    out = {k: item[k] for k in FIELD_ORDER if k in item}
    out.update({k: item[k] for k in sorted(item) if k not in out})
    if isinstance(out.get('history'), list):
        out['history'] = [_keys(h, HISTORY_ORDER) for h in out['history']]
    if isinstance(out.get('steps'), list):
        out['steps'] = [_keys(s, STEP_ORDER) for s in out['steps']]
    return out


def _keys(value, order):
    """A dict with the keys of order first, the rest sorted; anything else as it is."""
    if not isinstance(value, dict):
        return value
    out = {k: value[k] for k in order if k in value}
    out.update({k: value[k] for k in sorted(value) if k not in out})
    return out


def dump(items):
    """The text of an index holding the items: indented, sorted by kind and name, UTF-8, a final newline."""
    ordered_items = sorted((ordered(i) for i in items), key=lambda i: (str(i.get('kind')), str(i.get('name'))))
    return json.dumps({'version': VERSION, 'items': ordered_items}, indent=2, ensure_ascii=False) + '\n'


def write_index(ctx, col, items):
    """Writes an index through a temporary file and a rename, only when it still holds what was read. Returns the
    bytes written, None when it already held them."""
    text = dump(items).encode('utf-8')
    current = read_raw(col['file'])
    if current != col['raw']:
        raise Refused(f'{shown(ctx, col["file"])} changed since it was read (another session?): nothing more written; '
                      'run the command again')  # fmt: skip
    if current == text:
        return None
    replace_file(col['file'], text)
    return text


def replace_file(path, data):
    """Writes the bytes of a file through a temporary file in its folder and a rename."""
    directory = os.path.dirname(path)
    os.makedirs(directory, exist_ok=True)
    temporary = os.path.join(directory, f'.{INDEX}.{os.getpid()}.tmp')
    with open(temporary, 'wb') as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


def put_back(col, written):
    """Puts an index back as it was read, only when it still holds the bytes this run wrote (an index that did not
    exist is removed). True when it was put back."""
    if read_raw(col['file']) != written:
        return False
    if col['raw'] is None:
        os.remove(col['file'])
    else:
        replace_file(col['file'], col['raw'])
    return True


def shown(ctx, path):
    """A path of the data root as messages name it: relative to the folder above the data root."""
    return os.path.relpath(path, ctx.parent).replace(os.sep, '/')


def link_below(ctx, rel):
    """The first component below the data root of a path (relative to the folder above the data root) that is a
    symbolic link, as messages name it; None when none is (a component that does not exist is none). The data root
    itself and the folders above it are never looked at."""
    parts = rel.split('/')
    current = ctx.root
    for depth in range(2, len(parts) + 1):
        current = os.path.join(current, parts[depth - 1])
        if os.path.islink(current):
            return '/'.join(parts[:depth])
    return None


def refuse_links(ctx, *paths):
    """Refuses, writing nothing, a path (relative to the folder above the data root) with a symbolic link below the
    data root: an item file or a folder of the data root is never followed."""
    for rel in paths:
        link = link_below(ctx, rel) if isinstance(rel, str) else None
        if link is not None:
            raise Refused(f'{link} is a symbolic link: the index never follows one; nothing written')


def move_file(ctx, source, target):
    """Moves an item file within the data root; refused when the source is a link or the target exists."""
    refuse_links(ctx, source, target)
    src, dst = ctx.absolute(source), ctx.absolute(target)
    if os.path.islink(src) or not os.path.isfile(src):
        raise Refused(f'{source} is not a regular file')
    if os.path.lexists(dst):
        raise Refused(f'{target} exists already')
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    os.rename(src, dst)


def commit(ctx, state, files, changes, moves=(), paths=()):
    """Writes a change: changes {collection: new items}, moves [(source, target)], paths: the item files the change
    records with no move. A symbolic link below the data root on any of those paths or on an index written refuses
    it, writing nothing; so does a result that adds a failure of check to the ones already there (checked with the
    files where they would be). Then the indexes, the archive first (WRITE_ORDER), each only when it still holds what
    was read: one changed meanwhile refuses the rest and puts back the ones written (nothing written), or, changed
    again since, says so (the same operation run again completes it). Then the files."""
    indexes = [f'{ctx.top}/{coll}/{INDEX}' for coll in WRITE_ORDER if coll in changes]
    refuse_links(ctx, *[p for move in moves for p in move], *paths, *indexes)
    future_files = dict(files)
    for source, target in moves:
        future_files[target] = future_files.pop(source)
    future = {coll: dict(col) for coll, col in state.items()}
    for coll, items in changes.items():
        future[coll]['data'] = {'version': VERSION, 'items': items}
        future[coll]['error'] = None
    before = set(check_state(ctx, state, files))
    added = [f for f in check_state(ctx, future, future_files) if f not in before]
    if added:
        raise Refused('\n'.join(['the result would fail check; nothing written:', *fail_lines(added)]))
    for coll in COLLECTIONS:
        if coll in changes and read_raw(state[coll]['file']) != state[coll]['raw']:
            raise Refused(f'{ctx.top}/{coll}/{INDEX} changed since it was read (another session?): nothing written; '
                          'run the command again')  # fmt: skip
    written = []
    try:
        for coll in WRITE_ORDER:
            if coll in changes:
                text = write_index(ctx, state[coll], changes[coll])
                if text is not None:
                    written.append((coll, text))
    except Refused as error:
        kept = [f'{ctx.top}/{coll}/{INDEX}' for coll, text in reversed(written) if not put_back(state[coll], text)]
        if not kept:
            raise Refused(str(error).replace('nothing more written', 'nothing written')) from error
        raise Refused(f'{error}; {", ".join(kept)} changed again since it was written: left as written, and the same '
                      'operation run again completes it') from error  # fmt: skip
    for source, target in moves:
        move_file(ctx, source, target)


def replaced(items, old, new):
    """The items with old (by identity) replaced by new, or removed when new is None."""
    out = []
    for item in items:
        if item is old:
            if new is not None:
                out.append(new)
        else:
            out.append(item)
    return out


# ---------------------------------------------------------------------------------------------------------------------
# Names and values


def parse_name(spec):
    """(kind or None, name) of x, x.md, request:x or plan:x."""
    kind = None
    if ':' in spec:
        kind, spec = spec.split(':', 1)
        if kind not in KINDS:
            raise Usage(f'unknown kind {kind!r}: request or plan')
    if spec.endswith('.md'):
        spec = spec[:-3]
    if not NAME_RE.fullmatch(spec):
        raise Usage(f'not a name: {spec!r}')
    return kind, spec


def resolve(state, spec, kind=None):
    """(kind, name, [(collection, entry)...]) of a name, in the collections and the archive; unknown or ambiguous: a
    usage error."""
    given, name = parse_name(spec)
    if kind and given and given != kind:
        raise Usage(f'{spec}: a {kind} is expected here')
    want = given or kind
    hits = [
        (c, i)
        for c, i in entries(state)
        if i.get('kind') in KINDS and i.get('name') == name and (want is None or i.get('kind') == want)
    ]
    if not hits:
        raise Usage(f'unknown {want or "name"}: {name}')
    kinds = sorted({i.get('kind') for _c, i in hits})
    if len(kinds) > 1:
        raise Usage(f'{name} is both a plan and a request: say plan:{name} or request:{name}')
    return kinds[0], name, hits


def parse_value(text):
    """A value of field=value: JSON when it parses, else the text."""
    try:
        return json.loads(text)
    except ValueError:
        return text


def parse_pairs(pairs):
    """[(field, value)] of field=value arguments."""
    out = []
    for pair in pairs:
        field, sep, text = pair.partition('=')
        if not sep or not field:
            raise Usage(f'expected <field>=<value>, got {pair!r}')
        out.append((field, parse_value(text)))
    return out


def line(item):
    """The one-line form of an entry: kind:name  status  path  summary."""
    return f'{label(item)}  {item.get("status")}  {item.get("path")}  {item.get("summary", "")}'


# ---------------------------------------------------------------------------------------------------------------------
# Queries


def cmd_list(ctx, opts, _args):
    """Prints the items, filtered."""
    state = load_state(ctx)
    statuses = None
    if opts.get('--status'):
        statuses = [s for s in opts['--status'].split(',') if s]
        unknown = [s for s in statuses if s not in ALL_STATUSES]
        if unknown or not statuses:
            raise Usage(f'unknown status {", ".join(unknown) or "(none)"}: one of {", ".join(ALL_STATUSES)}')
    kind = opts.get('--kind')
    if kind is not None and kind not in KINDS:
        raise Usage(f'unknown kind {kind!r}: request or plan')
    archive = '--archive' in opts or any(s in ARCHIVE_STATUSES for s in statuses or ())
    group = opts.get('--group')
    group = ctx.aliases.get(group, group)
    colls = COLLECTIONS if archive else ACTIVE.values()
    found = [
        item
        for _c, item in entries(state, tuple(colls))
        if (statuses is None or item.get('status') in statuses)
        and (kind is None or item.get('kind') == kind)
        and (group is None or ctx.group(item) == group)
    ]
    found.sort(key=lambda i: (str(i.get('kind')), str(i.get('name'))))
    if '--json' in opts:
        print(json.dumps([ordered(i) for i in found], indent=2, ensure_ascii=False))
    elif not found:
        print(no_index(ctx, state) or 'items: none')
    else:
        print('\n'.join(line(i) for i in found))
    return EXIT_OK


def cmd_show(ctx, opts, args):
    """Prints the fields of an item, where its repositories hold it (a request with repos), then its file."""
    state = load_state(ctx)
    _kind, _name, hits = resolve(state, args[0])
    if len(hits) > 1:
        print(f'note: {label(hits[0][1])} is in {len(hits)} entries: run check', file=sys.stderr)
    item = hits[0][1]
    path = expected_path(ctx, item.get('kind'), item.get('name'), item.get('status'))
    text = read_text(ctx.absolute(path)) if path else None
    branch = promotion_branch(item) if item.get('kind') == 'request' else None
    states = repo_states(ctx.parent, item, branch, own=ctx.own_repo()) if item.get('kind') == 'request' else []
    if '--json' in opts:
        shown_item = {'item': ordered(item), 'content': text, 'repos': states}
        if item.get('kind') == 'request':
            shown_item['next'] = next_step(item)
        print(json.dumps(shown_item, indent=2, ensure_ascii=False))
    else:
        for key, value in ordered(item).items():
            shown_value = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
            print(f'{key}: {shown_value}')
        if item.get('kind') == 'request' and steps_list(item):
            print(f'next: {next_step(item) or "none (every step done)"}')
        history = item.get('history') if isinstance(item.get('history'), list) else []
        for accepted in filter(None, (accepted_text(event) for event in history)):
            print(f'accepted: {accepted}')
        for repo in states:
            tag = f'tag {repo["tag"]}' if repo['tag'] else 'no tag yet'
            print(f'repo: {repo["name"]} {str(repo["sha"])[:12]} {tag}')
        missing = [f'{s["name"]} ({state_text(s["state"], branch)})' for s in states if s['state'] in HELD]
        if missing:
            print(f'missing: {", ".join(missing)}: it stays in {item.get("status")} until every one is in {branch}')
        print('---')
        sys.stdout.write(text if text is not None else f'(no file {path})\n')
    return EXIT_OK if text is not None else EXIT_FAILED


def cmd_find(ctx, opts, args):
    """Prints the items whose name, summary, subject and keywords hold every word; else searches their files."""
    state = load_state(ctx)
    words = [w.casefold() for w in args]
    colls = COLLECTIONS if '--archive' in opts else tuple(ACTIVE.values())
    scope = sorted((i for _c, i in entries(state, colls)), key=lambda i: (str(i.get('kind')), str(i.get('name'))))
    if no_index(ctx, state):
        print(no_index(ctx, state))
        return EXIT_OK
    hits = []
    for item in scope:
        keywords = item.get('keywords') if isinstance(item.get('keywords'), list) else []
        fields = [str(item.get('name', '')), str(item.get('summary', '')), str(item.get('subject', ''))]
        text = ' '.join(fields + [str(k) for k in keywords])
        if all(w in text.casefold() for w in words):
            hits.append(item)
    if hits:
        print('\n'.join(line(i) for i in hits))
        return EXIT_OK
    print('no match in name, summary or keywords; searching the content of the indexed files')
    found = False
    for item in scope:
        path = expected_path(ctx, item.get('kind'), item.get('name'), item.get('status'))
        content = read_text(ctx.absolute(path)) if path else None
        if content is None or not all(w in content.casefold() for w in words):
            continue
        found = True
        print(line(item))
        for number, text in enumerate(content.splitlines(), 1):
            if any(w in text.casefold() for w in words):
                print(f'    {number}: {text.strip()}')
                break
    if not found:
        print('no match in the content either')
    return EXIT_OK


# ---------------------------------------------------------------------------------------------------------------------
# In progress: this index, with the requests the work branches of origin hold in doing


def permanent_branches(path=FLOW_FILE):
    """The permanent branches of the git flow (git-flow.json "permanents"), read once; developer, qa and main when the
    table is not there."""
    if path not in PERMANENTS:
        try:
            with open(path, encoding='utf-8') as handle:
                names = tuple(json.load(handle)['permanents'])
        except (OSError, ValueError, KeyError, TypeError):
            names = ()
        PERMANENTS[path] = names or PERMANENT_DEFAULT
    return PERMANENTS[path]


def index_items(raw):
    """The entries (objects) of the bytes of an index; [] when they are none or no index."""
    try:
        data = json.loads(raw.decode('utf-8')) if raw else None
    except ValueError:
        return []
    items = data.get('items') if isinstance(data, dict) else None
    return [i for i in items if isinstance(i, dict)] if isinstance(items, list) else []


def branch_doing(ctx):
    """{name: (branch, entry)} of the requests in doing in the index of requests at the tip of each work branch of
    origin (refs/remotes/origin/<branch> as git holds them: no fetch, the caller fetches), every branch but the
    permanent ones of the git flow above developer (qa, main), HEAD and the branch checked out here (this index is its
    state) while its tip on origin is HEAD (a checkout behind its remote, the checkout of custom/, reads it too):
    developer's index counts in a work clone; a branch whose
    index is missing or unreadable holds none, and the first branch by name wins for a request two of them hold. Read
    once per run; {} outside git or with a data root outside its repository."""
    if ctx.on_branches is not None:
        return ctx.on_branches
    ctx.on_branches = {}
    top = git(['rev-parse', '--show-toplevel'], ctx.root)
    refs = git(['for-each-ref', '--format=%(refname)', REMOTE_REFS], ctx.root) if top else None
    if not refs:
        return ctx.on_branches
    rel = os.path.relpath(os.path.realpath(ctx.index_file('requests')), os.path.realpath(top.strip()))
    rel = rel.replace(os.sep, '/')
    if rel.startswith('../'):
        return ctx.on_branches
    here = (git(['symbolic-ref', '-q', '--short', 'HEAD'], ctx.root) or '').strip()
    skip = {*(b for b in permanent_branches() if b != BASE_BRANCH), 'HEAD'}
    head = (git(['rev-parse', '-q', '--verify', 'HEAD'], ctx.root) or '').strip()
    tip = (git(['rev-parse', '-q', '--verify', f'{REMOTE_REFS}{here}'], ctx.root) or '').strip() if here else ''
    if here and (not tip or tip == head):
        skip.add(here)
    for ref in sorted(refs.split()):
        branch = ref[len(REMOTE_REFS) :]
        if not ref.startswith(REMOTE_REFS) or branch in skip:
            continue
        for item in index_items(git_raw(['cat-file', 'blob', f'{ref}:{rel}'], ctx.root)):
            if item.get('kind') == 'request' and item.get('status') == 'doing' and isinstance(item.get('name'), str):
                ctx.on_branches.setdefault(item['name'], (branch, item))
    return ctx.on_branches


def last_status_at(item):
    """The at of the last status change of an entry's history, '' with none."""
    events = [h for h in item.get('history') or [] if is_status(h)] if isinstance(item.get('history'), list) else []
    return str(events[-1].get('at') or '') if events else ''


def in_progress(ctx, state):
    """What the queries of the work in progress read (next, eligible, status, the start and the drop): the indexes
    as read, with each request a work branch of origin holds in doing (branch_doing) shown as that branch's entry,
    its branch in branch, when this index holds it in to-do with no later status change than the branch's (a put
    back made after that start wins: the branch is stale), or not at all and not in the archive (born in that
    branch); a request here in any other status keeps it (doing: this index says so; dev and beyond: delivered).
    Records the branch of each request shown so in ctx.overlaid. A copy, never written: the writes read the indexes
    as they are."""
    ctx.overlaid = {}
    found = branch_doing(ctx)
    data = state['requests']['data']
    if not found or not isinstance(data, dict) or not isinstance(data.get('items'), list):
        return state
    view = copy.deepcopy(state)
    items = view['requests']['data']['items']
    here = {i.get('name'): pos for pos, i in enumerate(items) if isinstance(i, dict) and i.get('kind') == 'request'}
    archived = {i.get('name') for i in items_of(state['archive']) if i.get('kind') == 'request'}
    for name, (branch, item) in sorted(found.items()):
        shown = {**copy.deepcopy(item), 'branch': branch}
        if name in here:
            local = items[here[name]]
            if local.get('status') != 'to-do' or last_status_at(local) > last_status_at(item):
                continue
            items[here[name]] = shown
        elif name in archived:
            continue
        else:
            items.append(shown)
        ctx.overlaid[name] = branch
    return view


def on_branch(ctx, name):
    """The work branch of origin whose doing the last in_progress of this run showed for a request, None when none."""
    return ctx.overlaid.get(name)


def eligibility_reasons(state, item):
    """What keeps a request from starting, in two kinds: (refusals, decisions). Refusals: a status other than to-do,
    ready not true; nothing starts it. Decisions of the person: each required after not satisfied (named, or not
    found) and each request in doing that a notWith pairs with it, whichever side lists the other; the person may
    start it anyway (move --start-anyway). Both empty: eligible. The one place the two kinds are told apart."""
    refusals, decisions = [], []
    if item.get('status') != 'to-do':
        refusals.append(f'status is {item.get("status")}, not to-do')
    if item.get('ready') is not True:
        refusals.append('ready is not true')
    requests = [i for _c, i in entries(state) if i.get('kind') == 'request']
    for name in required_of(item):
        other = next((i for i in requests if i.get('name') == name), None)
        if other is None:
            decisions.append(f'required {name} not found')
        elif other.get('status') not in SATISFIED:
            decisions.append(f'required {name} is {other.get("status")}')
    mine = item.get('notWith') if isinstance(item.get('notWith'), list) else []
    for other in requests:
        if other.get('status') != 'doing' or other is item:
            continue
        theirs = other.get('notWith') if isinstance(other.get('notWith'), list) else []
        if other.get('name') in mine or item.get('name') in theirs:
            decisions.append(f'notWith {other.get("name")}, which is doing')
    return refusals, decisions


def eligibility(state, item):
    """What keeps a request from starting, both kinds, the refusals first: [] when it is eligible (next, the panel)."""
    refusals, decisions = eligibility_reasons(state, item)
    return refusals + decisions


def order_group(items):
    """The eligible requests in the one order of next, of the Requests table of the panel and of its Next to run:
    round ascending (none last), criticality, priority (none: medium), never before a request of the list it comes
    after (required or suggested), created, name."""
    return dependency_order(items, free_key)


def next_groups(ctx, state):
    """{group: its eligible requests in the order of next}, every group with a request in to-do (focus, after
    --group-alias), an empty list when none of it is eligible."""
    todo = [i for _c, i in entries(state, ('requests',)) if i.get('kind') == 'request' and i.get('status') == 'to-do']
    groups = {}
    for item in todo:
        groups.setdefault(ctx.group(item), [])
        if isinstance(item.get('name'), str) and not eligibility(state, item):
            groups[ctx.group(item)].append(item)
    return {group: order_group(items) for group, items in groups.items()}


def next_request(ctx, state):
    """The request Next to run offers: of the first request next prints for each group, the first in the order of
    next; None when no request is eligible."""
    firsts = [items[0] for items in next_groups(ctx, state).values() if items]
    return order_group(firsts)[0] if firsts else None


def cmd_next(ctx, opts, args):
    """Prints the next request of each group, of one group, or every eligible one in order, the work branches of
    origin read (in_progress)."""
    state = in_progress(ctx, load_state(ctx))
    groups = next_groups(ctx, state)
    if args:
        wanted = ctx.aliases.get(args[0], args[0])
        groups = {wanted: groups.get(wanted, [])}
    result = []
    for group in sorted(groups):
        ordered_items = groups[group]
        result.append((group, ordered_items if '--all' in opts else ordered_items[:1]))
    if '--json' in opts:
        print(json.dumps([{'group': g, 'items': [ordered(i) for i in its]} for g, its in result], indent=2,
                         ensure_ascii=False))  # fmt: skip
        return EXIT_OK
    if no_index(ctx, state):
        print(no_index(ctx, state))
        return EXIT_OK
    if not result:
        print('next: none (no request in to-do)')
    for group, its in result:
        if not its:
            print(f'{group}  none')
        for item in its:
            print(f'{group}  {line(item)}')
    return EXIT_OK


def history_line(event):
    """One line of a history entry."""
    if not isinstance(event, dict):
        return json.dumps(event, ensure_ascii=False)
    step = f' {event["step"]}' if 'step' in event else ''
    source = event.get('from')
    reason = f'  (reason: {event["reason"]})' if 'reason' in event else ''
    text = (
        f'{event.get("at")}  {event.get("event")}{step}  {source if source is not None else "-"} -> {event.get("to")}'
        f'{reason}'
    )
    accepted = accepted_text(event)
    return f'{text}  accepted: {accepted}' if accepted else text


def accepted_text(event):
    """The reasons a status entry says the person accepted to start the request, joined by "; "; '' for none."""
    accepted = event.get('accepted') if isinstance(event, dict) else None
    if not isinstance(accepted, list):
        return ''
    return '; '.join(str(reason) for reason in accepted)


def git(args, cwd):
    """The output of a read-only git command, or None when it fails."""
    try:
        done = subprocess.run(
            ['git', '-C', cwd, *args],
            capture_output=True,
            check=False,
            env={**os.environ, 'GIT_OPTIONAL_LOCKS': '0'},
        )
    except OSError:
        return None
    return done.stdout.decode('utf-8', 'replace') if done.returncode == 0 else None


def git_commits(ctx, kind, name, history):
    """{position in history: "<short sha> <date>"} of the commit that first held each entry in an index of the data
    root; None outside a git work tree."""
    top = git(['rev-parse', '--show-toplevel'], ctx.root)
    if top is None:
        return None
    top = os.path.realpath(top.strip())
    rels = [os.path.relpath(os.path.realpath(ctx.index_file(c)), top).replace(os.sep, '/') for c in COLLECTIONS]
    log = git(['log', '--reverse', '--format=%H %h %ad', '--date=short', '--', *rels], top) or ''
    wanted = {pos: json.dumps(h, sort_keys=True) for pos, h in enumerate(history)}
    found = {}
    for record in log.splitlines():
        sha, short, date = record.split(' ', 2)
        for rel in rels:
            blob = git(['cat-file', 'blob', f'{sha}:{rel}'], top)
            try:
                data = json.loads(blob) if blob is not None else None
            except ValueError:
                continue
            items = data.get('items') if isinstance(data, dict) and isinstance(data.get('items'), list) else []
            for item in items:
                if isinstance(item, dict) and item.get('kind') == kind and item.get('name') == name:
                    held = {json.dumps(h, sort_keys=True) for h in item.get('history') or [] if isinstance(h, dict)}
                    for pos, key in wanted.items():
                        if pos not in found and key in held:
                            found[pos] = f'{short} {date}'
    return found


def cmd_history(ctx, opts, args):
    """Prints the history of an item, with the commit of each entry with --git."""
    state = load_state(ctx)
    kind, name, hits = resolve(state, args[0])
    history = hits[0][1].get('history') if isinstance(hits[0][1].get('history'), list) else []
    commits = git_commits(ctx, kind, name, history) if '--git' in opts else {}
    if commits is None:
        print(f'git: {ctx.top}/ is not in a git work tree')
        commits = {}
    for pos, event in enumerate(history):
        suffix = ''
        if '--git' in opts:
            suffix = f'  {commits.get(pos, "(not committed)")}'
        print(history_line(event) + suffix)
    if not history:
        print('history: none')
    return EXIT_OK


def cmd_check(ctx, _opts, _args):
    """Prints the failures of the invariants, or OK."""
    fails = check_state(ctx, load_state(ctx, strict=False), scan_files(ctx))
    if fails:
        print('\n'.join(fail_lines(fails)))
        return EXIT_FAILED
    print('OK')
    return EXIT_OK


def parse_at(text):
    """The datetime of a history at (YYYY-MM-DDTHH:MM:SSZ), or None."""
    try:
        return datetime.datetime.strptime(str(text), '%Y-%m-%dT%H:%M:%SZ')
    except ValueError:
        return None


def step_times(history, step_id):
    """(start, end) datetimes of a step from its history: its last start (to doing) and the done after it."""
    start = end = None
    for event in history:
        if not isinstance(event, dict) or event.get('event') != 'step' or event.get('step') != step_id:
            continue
        if event.get('to') == 'doing':
            start, end = parse_at(event.get('at')), None
        elif event.get('to') == 'done':
            end = parse_at(event.get('at'))
    return start, end


def duration(seconds):
    """A duration in whole minutes: 45m, 2h05m."""
    minutes = int(seconds) // 60
    return f'{minutes // 60}h{minutes % 60:02d}m' if minutes >= 60 else f'{minutes}m'


def progress_of(ctx, item):
    """The progress of a request from its steps and history: units by effort, time running and the forecast."""
    history = item.get('history') if isinstance(item.get('history'), list) else []
    steps = [s for s in item.get('steps') or [] if isinstance(s, dict)]
    now = parse_at(ctx.now)
    rows, total, done, basis_units, basis_seconds, running = [], 0, 0, 0, 0, 0
    current = None
    for step in steps:
        units = EFFORT_WEIGHT.get(step.get('effort'), EFFORT_WEIGHT['medium'])
        total += units
        start, end = step_times(history, step.get('id'))
        seconds = None
        if step.get('status') == 'done':
            done += units
            if start and end and end >= start:
                seconds = (end - start).total_seconds()
                basis_units += units
                basis_seconds += seconds
                running += seconds
        elif step.get('status') == 'doing':
            current = current or step.get('id')
            if start and now >= start:
                seconds = (now - start).total_seconds()
                running += seconds
        rows.append({**{k: step.get(k) for k in STEP_ROW}, 'units': units, 'seconds': seconds})
    if current is None:
        current = next((s.get('id') for s in steps if s.get('status') != 'done'), None)
    left = total - done
    forecast = basis_seconds / basis_units * left if basis_units else None
    return {
        'item': label(item),
        'status': item.get('status'),
        'path': item.get('path'),
        'steps': rows,
        'current': current,
        'next': next_step(item),
        'doneUnits': done,
        'totalUnits': total,
        'percent': done * 100 // total if total else None,
        'runningSeconds': running,
        'basisUnits': basis_units,
        'forecastSeconds': forecast,
    }


def cmd_progress(ctx, opts, args):
    """Prints the steps of a request, the effort done, the time running and the forecast."""
    state = load_state(ctx)
    _kind, _name, hits = resolve(state, args[0], kind='request')
    data = progress_of(ctx, hits[0][1])
    if '--json' in opts:
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return EXIT_OK
    print(f'{data["item"]}  {data["status"]}  {data["path"]}')
    if not data['steps']:
        print('steps: none in the index')
    for row in data['steps']:
        time = ''
        if row['seconds'] is not None:
            time = f'  {duration(row["seconds"])}{" so far" if row["status"] == "doing" else ""}'
        print(f'{row["id"]}  {row["status"]}  {row["effort"]}  {row["model"]}{time}')
    print(f'current: {data["current"] or "none (every step done)"}')
    if data['steps']:
        print(f'next: {data["next"] or "none (every step done)"}')
    if data['totalUnits']:
        weights = ', '.join(f'{effort} {units}' for effort, units in EFFORT_WEIGHT.items())
        print(f'done: {data["doneUnits"]} of {data["totalUnits"]} effort units, {data["percent"]}% (weights {weights})')
    print(f'running: {duration(data["runningSeconds"])} (the steps done, plus the current one since its start)')
    left = data['totalUnits'] - data['doneUnits']
    if data['steps'] and not left:
        print('forecast: nothing left')
    elif data['forecastSeconds'] is None:
        print('forecast: no basis yet (no step done with its start and end in history)')
    else:
        per_unit = duration(data['forecastSeconds'] / left)
        print(f'forecast: {duration(data["forecastSeconds"])} for the {left} units left ({per_unit} per unit, from '
              f'the {data["basisUnits"]} units done)')  # fmt: skip
    return EXIT_OK


def cmd_steps_left(ctx, opts, args):
    """Says whether the work of a request may enter its base: with more than one step and a step not done, names the
    steps left and the next one (exit 1); every step done, or one step or none, exit 0. Read only."""
    state = load_state(ctx)
    kind, name, hits = resolve(state, args[0], kind='request')
    hit = active_hit(kind, name, hits)
    item = hit[1] if hit else hits[0][1]
    left = [
        {'id': s.get('id'), 'status': s.get('status'), 'effort': s.get('effort')}
        for s in steps_list(item)
        if s.get('status') != 'done'
    ]
    multi = multi_step(item)
    pending = left if multi else []
    if '--json' in opts:
        data = {'name': name, 'status': item.get('status'), 'multiStep': multi, 'left': pending,
                'next': pending[0]['id'] if pending else None}  # fmt: skip
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return EXIT_FAILED if pending else EXIT_OK
    if not pending:
        why = 'every step done' if multi else 'one step or none'
        print(f'steps left: none: {kind}:{name} ({why})')
        return EXIT_OK
    rows = ', '.join(f'{s["id"]} {s["status"]} ({s["effort"]})' for s in pending)
    print(f'steps left: {kind}:{name}: {rows}; next: {pending[0]["id"]} ({pending[0]["effort"]})')
    return EXIT_FAILED


def cmd_eligible(ctx, _opts, args):
    """Says whether a request in to-do may start now: eligible (0); refused, every reason (1); held only by the
    person's decision (3), "ask:" with those reasons; each suggested order it leaves as a warning line first. The work
    branches of origin are read (in_progress): a request one of them holds in doing is doing."""
    state = in_progress(ctx, load_state(ctx))
    kind, name, hits = resolve(state, args[0], kind='request')
    hit = active_hit(kind, name, hits)
    if hit is None:
        raise Refused(f'{kind}:{name} is {hits[0][1].get("status")} in the archive')
    item = hit[1]
    refusals, decisions = eligibility_reasons(state, item)
    requests = {i.get('name'): i for _c, i in entries(state) if i.get('kind') == 'request'}
    afters = item.get('after') if isinstance(item.get('after'), list) else []
    for after in afters:
        if not isinstance(after, dict) or after.get('order', 'suggested') != 'suggested':
            continue
        other = requests.get(after.get('name'))
        if other is not None and other.get('status') not in SATISFIED:
            print(f'warning: suggested {after.get("name")} is {other.get("status")}: {name} runs out of that order')
    if refusals:
        print(f'not eligible: {kind}:{name}: {"; ".join(refusals + decisions)}')
        return EXIT_FAILED
    if decisions:
        print(f'ask: {kind}:{name}: {"; ".join(decisions)}')
        return EXIT_ASK
    print(f'eligible: {kind}:{name}')
    return EXIT_OK


# ---------------------------------------------------------------------------------------------------------------------
# The promotions: where the code of a request is, read from git (repos), never stored


def repo_location(workspace, name, own=None):
    """The folder of a repository of repos: the one holding the data root when own, (name, folder), names it; else
    below the workspace, projects/<name> (a repository of the git flow), else <name> itself (custom, custom/pocs/<x>,
    custom/tools/<x>), else for custom/pocs/<x> or custom/tools/<x> the repository of its type (custom/pocs) once it
    is one; None when none holds a .git, or for a name that leaves the workspace."""
    if own is not None and name == own[0]:
        return own[1]
    parts = name.split('/') if isinstance(name, str) else []
    if not parts or any(p in ('', '.', '..') for p in parts):
        return None
    rels = [('projects', *parts), tuple(parts)]
    if len(parts) == 3 and parts[0] == 'custom' and parts[1] in ('pocs', 'tools'):
        rels.append(tuple(parts[:2]))
    for rel in rels:
        path = os.path.join(workspace, *rel)
        if os.path.lexists(os.path.join(path, '.git')):
            return path
    return None


def mapped_sha(workspace, name, sha):
    """The commit a sha recorded on a POC or tool that was a repository of its own (custom/<type>/<x>) became in the
    repository of its type: read from the map the migration kept, .work/item-repos/<type>-<x>.map (or -2, -3...:
    lines "<old sha> <new sha>", a sha recorded short matching the start of an old one). The sha itself for any other
    name, or when no map holds it."""
    parts = name.split('/') if isinstance(name, str) else []
    item = len(parts) == 3 and parts[0] == 'custom' and parts[1] in ('pocs', 'tools')
    if not item or not sha or not isinstance(sha, str):
        return sha
    folder = os.path.join(workspace, '.work', 'item-repos')
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return sha
    stem = f'{parts[1]}-{parts[2]}'
    for entry in names:
        if not (entry == f'{stem}.map' or re.fullmatch(re.escape(stem) + r'-[0-9]+\.map', entry)):
            continue
        try:
            with open(os.path.join(folder, entry), encoding='utf-8') as handle:
                for line in handle:
                    old, _sep, new = line.strip().partition(' ')
                    if new and not old.startswith('#') and old.startswith(sha):
                        return new
        except OSError:
            continue
    return sha


def branch_tips(path, branch):
    """The commits of a branch of a repository: its remote-tracking origin/<branch> and its local <branch>, each that
    exists."""
    tips = []
    for ref in (f'refs/remotes/origin/{branch}', f'refs/heads/{branch}'):
        out = git(['rev-parse', '-q', '--verify', f'{ref}^{{commit}}'], path)
        if out and out.strip() not in tips:
            tips.append(out.strip())
    return tips


def tag_scope(workspace, name, path):
    """Which tags of a repository tell the version of a repo entry (oldest_tag): ('item', <x>) for custom/pocs/<x> or
    custom/tools/<x> held by the repository of its type (its tags <x>/<version>), ('type',) for custom/pocs or
    custom/tools (the tags <item>/<version> of its POCs or tools, and plain version tags), None for any other
    repository (plain version tags)."""
    parts = name.split('/') if isinstance(name, str) else []
    if len(parts) < 2 or parts[0] != 'custom' or parts[1] not in ('pocs', 'tools') or path is None:
        return None
    if len(parts) == 2:
        return ('type',)
    if len(parts) == 3 and os.path.normpath(path) == os.path.normpath(os.path.join(workspace, 'custom', parts[1])):
        return ('item', parts[2])
    return None


def oldest_tag(path, sha, scope=None):
    """The oldest version tag holding a commit: the one fewest commits after it (then the name), among the tags that
    look like versions (<prefix>X.Y.Z or <prefix>X.Y.Z-rc.N); None when no tag holds it yet. scope (tag_scope):
    ('item', <x>), only the tags <x>/<version>; ('type',), the tags <item>/<version> and the plain ones, and every
    one of them on the commit of the nearest (one promotion tags its items on one version commit), space separated."""
    out = git(['for-each-ref', '--contains', sha, '--format=%(refname:short)', 'refs/tags'], path) or ''
    found = []
    for tag in out.split():
        head, _sep, rest = tag.rpartition('/')
        if scope is None:
            version = not head and VERSION_TAG_RE.fullmatch(tag)
        elif scope[0] == 'item':
            version = head == scope[1] and VERSION_TAG_RE.fullmatch(rest)
        else:
            version = '/' not in head and VERSION_TAG_RE.fullmatch(rest)
        if not version:
            continue
        count = git(['rev-list', '--count', f'{sha}..refs/tags/{tag}^{{commit}}'], path)
        if count is not None and count.strip().isdigit():
            found.append((int(count), tag))
    if not found:
        return None
    nearest = min(found)[1]
    if scope is None or scope[0] != 'type':
        return nearest
    commit = git(['rev-parse', f'refs/tags/{nearest}^{{commit}}'], path)
    same = [t for _c, t in found if git(['rev-parse', f'refs/tags/{t}^{{commit}}'], path) == commit]
    return ' '.join(sorted(same))


def repo_states(workspace, item, branch=None, at=None, own=None):
    """Per entry of an item's repos: {name, sha, tag, state}. tag: the oldest version tag holding its sha (None: no
    tag yet). state, with a branch: in (the sha is an ancestor of that branch of its repository, origin/<branch> or
    the local one, or of the revision at gives that repository), missing (not there yet), outside (a repository with
    no developer or no qa: outside the git flow, never promoted; for a request of custom/ alone, no developer or no
    main, its flow having no qa) or not found (no such repository, or no such commit in it); None with no branch.
    A sha recorded on a POC or tool that was a repository of its own is looked up in the repository of its type
    through the map the migration kept (mapped_sha).
    own: (name, folder) of the repository holding the data root (--self-repo)."""
    states, other = [], 'main' if direct_request(item) else 'qa'
    for repo in item.get('repos') or []:
        if not isinstance(repo, dict):
            continue
        name, sha = repo.get('name'), repo.get('sha')
        path = repo_location(workspace, name, own)
        here = sha
        known = path is not None and git(['cat-file', '-e', f'{here}^{{commit}}'], path) is not None
        if path is not None and not known and mapped_sha(workspace, name, sha) != sha:
            here = mapped_sha(workspace, name, sha)
            known = git(['cat-file', '-e', f'{here}^{{commit}}'], path) is not None
        state = None
        if branch is not None:
            if not known:
                state = 'not found'
            elif not (branch_tips(path, 'developer') and branch_tips(path, other)):
                state = 'outside'
            else:
                tips = [(at or {})[name]] if name in (at or {}) else branch_tips(path, branch)
                inside = any(git(['merge-base', '--is-ancestor', here, tip], path) is not None for tip in tips)
                state = 'in' if inside else 'missing'
        tag = oldest_tag(path, here, tag_scope(workspace, name, path)) if known else None
        states.append({'name': name, 'sha': sha, 'tag': tag, 'state': state})
    return states


def reach_of(states):
    """True when the states let a request move: at least one repository of the git flow holds it, and every one."""
    flow = [s for s in states if s['state'] != 'outside']
    return bool(flow) and all(s['state'] == 'in' for s in flow)


def state_text(state, branch):
    """The words of a state of a repository that keeps a request back."""
    return {'missing': f'not in {branch} yet', 'not found': 'no such repository or commit here'}.get(state, state)


def cmd_reached(ctx, opts, args):
    """Prints, per request in the status before a promotion (dev for qa, qa for main; dev for main for a request of
    custom/ alone, which reached qa names as having no qa), whether every repository of its repos holds its sha in the
    branch of the promotion."""
    target = args[0]
    if target not in PROMOTION:
        raise Usage(f'reached qa or reached main, not {target!r}')
    source = PROMOTION[target]
    workspace = os.path.abspath(opts.get('--workspace', ctx.parent))
    if not os.path.isdir(workspace):
        raise Usage(f'--workspace {workspace}: not a folder')
    at, own = {}, ctx.own_repo()
    for pair in [p for p in opts.get('--at', '').split(',') if p]:
        repo, sep, rev = pair.partition('=')
        if not sep or not repo or not rev:
            raise Usage(f'--at needs <repo>=<revision>[,...], got {pair!r}')
        at[repo] = rev
    state = load_state(ctx)
    rows, direct = [], set()
    for _c, item in sorted(entries(state, ('requests',)), key=lambda e: str(e[1].get('name'))):
        if item.get('kind') != 'request':
            continue
        if item.get('status') == source and promotion_source(item, target) is None:
            direct.add(item.get('name'))
            rows.append({'name': item.get('name'), 'reached': False, 'repos': repo_states(workspace, item, own=own)})
            continue
        if item.get('status') != promotion_source(item, target):
            continue
        states = repo_states(workspace, item, target, at, own)
        rows.append({'name': item.get('name'), 'reached': reach_of(states), 'repos': states})
    if '--json' in opts:
        print(json.dumps(rows, indent=2, ensure_ascii=False))
        return EXIT_OK
    for row in rows:
        label_ = f'request:{row["name"]}'
        held = [f'{s["name"]} ({state_text(s["state"], target)})' for s in row['repos'] if s['state'] in HELD]
        if row['reached']:
            print(f'{label_}  reached {target}')
        elif row['name'] in direct:
            print(f'{label_}  stays: no {target}, its repositories of custom/ go to main')
        elif not row['repos']:
            print(f'{label_}  stays: no repos recorded')
        elif held:
            print(f'{label_}  stays: {", ".join(held)}')
        else:
            print(f'{label_}  stays: every repository is outside the git flow')
    if not rows:
        print(no_index(ctx, state) or f'requests in {source}: none')
    return EXIT_OK


# ---------------------------------------------------------------------------------------------------------------------
# The status views (/new-request --status): each view whole, from the queries above, in this one process


def parse_works(text):
    """{request name: [{work, clones[, session][, running]}, ...]} of --works, a JSON list of {"work": <work>,
    "request": <its request, a name or a path of doing/>, "clones": [<clone>...], "session": <the session name of its
    request, optional>, "running": <whether that session runs, optional>}; None with no --works. Anything else is a
    usage error."""
    if text is None:
        return None
    try:
        data = json.loads(text)
    except ValueError as error:
        raise Usage(f'status: --works needs a JSON list of {{"work", "request", "clones"}}: {error}') from None
    if not isinstance(data, list):
        raise Usage('status: --works needs a JSON list of {"work", "request", "clones"}')
    works = {}
    for pos, record in enumerate(data):
        clones = record.get('clones', []) if isinstance(record, dict) else None
        if (
            not isinstance(record, dict)
            or not all(isinstance(record.get(k), str) and record.get(k) for k in ('work', 'request'))
            or not isinstance(clones, list)
            or not all(isinstance(c, str) for c in clones)
            or not isinstance(record.get('session', ''), str)
            or not isinstance(record.get('running', False), bool)
        ):
            raise Usage(f'status: --works item {pos} is not {{"work": <text>, "request": <text>, "clones": [<text>], '
                        '"session": <text>, "running": true|false}} (session and running optional)')  # fmt: skip
        name = record['request'].rsplit('/', 1)[-1]
        name = name[:-3] if name.endswith('.md') else name
        work = {'work': record['work'], 'clones': sorted(clones)}
        work.update({k: record[k] for k in ('session', 'running') if record.get(k) not in (None, '')})
        works.setdefault(name, []).append(work)
    for found in works.values():
        found.sort(key=lambda w: w['work'])
    return works


def status_item(ctx, item, section, order, source, reason=()):
    """The fields every item of a view has (the JSON's, and the text's rows)."""
    return {
        'section': section,
        'group': ctx.group(item),
        'order': order,
        'kind': item.get('kind'),
        'name': item.get('name'),
        'status': item.get('status'),
        'summary': str(item.get('summary', '')),
        'reason': list(reason),
        'source': list(source),
    }


def work_text(ctx, name):
    """The open works of a request in doing, as their names, or why there is none to name."""
    if ctx.works is None:
        return 'unknown (no --works given)'
    found = ctx.works.get(name, [])
    return ', '.join(w['work'] for w in found) if found else 'no open work'


def view_next(ctx, state, requests):
    """--status: the requests in to-do by group in the order of next, then the ones next leaves out with why; the
    run line of the request Next to run offers (next_request)."""
    todo = [i for i in requests if i.get('status') == 'to-do' and isinstance(i.get('name'), str)]
    groups = {}
    for item in todo:
        groups.setdefault(ctx.group(item), ([], []))[1 if eligibility(state, item) else 0].append(item)
    items = []
    for group in sorted(groups):
        for pos, item in enumerate(order_group(groups[group][0]), 1):
            row = status_item(ctx, item, 'next', pos, ['index next --all'])
            row.update(next=pos == 1, priority=item.get('priority'), round=item.get('round'))
            items.append(row)
    first = next_request(ctx, state)
    run = f'{ctx.run_command} {first["name"]}' if first else None
    for group in sorted(groups):
        left = sorted(groups[group][1], key=lambda i: i['name'])
        for pos, item in enumerate(left, 1):
            items.append(status_item(ctx, item, 'left out', pos, ['index list', 'index eligible'],
                                     eligibility(state, item)))  # fmt: skip
    return items, run


def view_doing(ctx, requests):
    """--doing: the requests in doing, by name, with their work and clones, branch, current step and percent."""
    items = []
    doing = sorted((i for i in requests if i.get('status') == 'doing'), key=lambda i: str(i.get('name')))
    for pos, item in enumerate(doing, 1):
        row = status_item(ctx, item, 'doing', pos, ['index list', ctx.works_source, 'index progress'])
        found = (ctx.works or {}).get(item.get('name'), [])
        progress = progress_of(ctx, item)
        row.update(
            work=work_text(ctx, item.get('name')),
            works=[w['work'] for w in found],
            clones=sorted({c for w in found for c in w['clones']}),
            branch=item.get('branch'),
            step=progress['current'],
            doneUnits=progress['doneUnits'],
            totalUnits=progress['totalUnits'],
            percent=progress['percent'],
        )
        items.append(row)
    return items


def view_open(ctx, requests):
    """--open: the requests in to-do and doing, by group, then status, then name."""
    rank = {status: pos for pos, status in enumerate(STATUSES['request'])}
    open_ = [i for i in requests if i.get('status') in ('to-do', 'doing')]
    open_.sort(key=lambda i: (ctx.group(i), rank[i['status']], str(i.get('name'))))
    items = []
    for pos, item in enumerate(open_, 1):
        doing = item['status'] == 'doing'
        row = status_item(ctx, item, 'open', pos, ['index list'] + ([ctx.works_source] if doing else []))
        row['work'] = work_text(ctx, item.get('name')) if doing else None
        items.append(row)
    return items


def view_done(ctx, requests):
    """--done: dev, qa and main, one block each, by name, with the tag of each repository of repos (read from git)
    and the repositories a request in dev or qa still waits for."""
    own, items = ctx.own_repo(), []
    for status in ('dev', 'qa', 'main'):
        done = sorted((i for i in requests if i.get('status') == status), key=lambda i: str(i.get('name')))
        for pos, item in enumerate(done, 1):
            branch = promotion_branch(item)
            states = repo_states(ctx.parent, item, branch, own=own)
            row = status_item(ctx, item, status, pos, ['index list', 'git'])
            missing = [f'{s["name"]} ({state_text(s["state"], branch)})' for s in states if s['state'] in HELD]
            row['repos'] = [{'name': s['name'], 'sha': s['sha'], 'tag': s['tag']} for s in states]
            row['missing'] = (
                f'{", ".join(missing)}: it stays in {status} until every one is in {branch}' if missing else None
            )
            items.append(row)
    return items


def view_archive(ctx, state, days):
    """--archive <days>: what was archived or dropped in the last <days> days (its since), the newest first."""
    archive = [i for i in items_of(state['archive']) if i.get('status') in ARCHIVE_STATUSES]
    recent = []
    for item in archive:
        age = days_since(ctx, item.get('since'))
        if age is not None and 0 <= age <= days:
            recent.append(item)
    recent.sort(key=lambda i: (str(i.get('kind')), str(i.get('name'))))
    recent.sort(key=lambda i: str(i.get('since')), reverse=True)
    items = []
    for pos, item in enumerate(recent, 1):
        row = status_item(ctx, item, 'archive', pos, ['index list --archive'])
        row.update(since=item.get('since'), dropReason=item.get('reason'), by=item.get('by'))
        items.append(row)
    return items


def other_counts(state, shown):
    """{kind: {status: count}} of the active statuses a view does not show, every one with its count (0 too)."""
    active = [(i.get('kind'), i.get('status')) for _c, i in entries(state, tuple(ACTIVE.values()))]
    counts = {}
    for kind in KINDS:
        statuses = [s for s in STATUSES[kind] if s not in shown]
        if statuses:
            counts[kind] = {s: active.count((kind, s)) for s in statuses}
    return counts


# The labels and titles of the status views, by language (status --language). Summaries, names, paths and the
# reasons of eligible stay as the index and the queries give them.
LABELS = {
    'en': {
        'code': 'en',
        'index': 'Index',
        'remote': 'remote',
        'no git': 'not in a git repository',
        'none': 'none',
        'no remote': 'none',
        'no decision': 'none',
        'no dead session': 'none',
        'detached': 'detached',
        'legend': '🔵 running · 🔴 high · 🟡 medium · 🟢 low · ⚪ no criticality',
        'levels': {'high': 'high', 'medium': 'medium', 'low': 'low'},
        'running': 'running',
        'requests': 'Requests',
        'blocked': 'Blocked and pending without a request',
        'with you': 'With you',
        'dead': 'Dead sessions',
        'group': 'group',
        'columns': ('', 'Order', 'Criticality', 'Path', 'Summary'),
        'by status': ('', 'Name', 'Path', 'Summary', 'Detail'),
        'no request': 'no request',
        'next': 'Next to run',
        'in progress': 'In progress',
        'request': 'Request',
        'plan': 'Plan',
        'new session': 'in a new session',
        'no eligible': 'none eligible',
        'no plan': 'none in planning',
        'plan next': '`{command} {plan}` turns it into a request (or the architect)',
        'nothing': 'Nothing to show.',
        'other': 'Other statuses',
        'kinds': {'request': 'requests', 'plan': 'plans'},
        'titles': {'doing': 'In progress', 'archived': 'Archived', 'dropped': 'Dropped'},
        'window': 'The last {days} days (since {first} or later)',
        'texts': {
            'no open work': 'no open work',
            'unknown works': 'unknown (no --works given)',
            'session': 'session {name}',
            'session unknown': 'session unknown',
            'branch': 'branch {branch}',
            'depends': 'depends on {items}',
            'missing item': 'not found',
            'decide ready': 'to decide: its open decisions, by you',
            'decide wait': 'to decide: nothing, it waits for {name} ({status})',
            'decide not with': 'to decide: nothing, it waits for {name} to leave doing',
            'asked': 'asked {date}',
            'dead': '{work} ({request}): {session} is not running — resume: {run} {request}, in a new '
            'session; end: {close} {work} --discard',
            'doing no work': '{request} ({path}): in doing with no open work (index out of date)',
            'doing on branch': '{request} ({path}): in doing on the work branch {branch}, with no open work here',
            'work not doing': '{work} ({request}): its request is {status}, not doing (index out of date)',
            'work no request': '{work} ({request}): its request is not in the index (index out of date)',
            'groups': '{file}: {problem}; the panel groups by focus',
            'every step done': 'every step done',
            'no steps': 'no steps in the index',
            'units': '{done} of {total} effort units, {percent}%',
            'no tag': 'no tag yet',
            'no sha': 'no sha recorded',
            'stays': 'missing: {repos}: it stays in {status} until every one is in {branch}',
            'not in branch': 'not in {branch} yet',
            'not found': 'no such repository or commit here',
            'since': 'since {date}',
            'reason': 'reason {text}',
            'by': 'by {name}',
            'ready': 'ready is not true',
            'required missing': 'required {name} not found',
            'required status': 'required {name} is {status}',
            'not with': 'notWith {name}, which is doing',
            'not to-do': 'status is {status}, not to-do',
            'no index': 'no index at {top}/: none of requests/, plans/ or archive/ has its index.json yet (not '
            'migrated, or nothing added: the first add writes one)',
        },
    },
    'pt': {
        'code': 'pt',
        'index': 'Índice',
        'remote': 'remoto',
        'no git': 'fora de um repositório git',
        'none': 'nenhum',
        'no remote': 'nenhum',
        'no decision': 'nenhuma decisão',
        'no dead session': 'nenhuma sessão',
        'detached': 'detached',
        'legend': '🔵 em execução · 🔴 alta · 🟡 média · 🟢 baixa · ⚪ sem criticidade',
        'levels': {'high': 'alta', 'medium': 'média', 'low': 'baixa'},
        'running': 'em execução',
        'requests': 'Requests',
        'blocked': 'Bloqueios e pendências sem request',
        'with you': 'Com você',
        'dead': 'Sessões mortas',
        'group': 'grupo',
        'columns': ('', 'Ordem', 'Criticidade', 'Caminho', 'Sumário'),
        'by status': ('', 'Nome', 'Caminho', 'Resumo', 'Detalhe'),
        'no request': 'sem request',
        'next': 'Próximo a rodar',
        'in progress': 'Em andamento',
        'request': 'Request',
        'plan': 'Plano',
        'new session': 'numa sessão nova',
        'no eligible': 'nenhuma elegível',
        'no plan': 'nenhum em planning',
        'plan next': '`{command} {plan}` o transforma em request (ou o architect)',
        'nothing': 'Nada a mostrar.',
        'other': 'Outros status',
        'kinds': {'request': 'requests', 'plan': 'planos'},
        'titles': {'doing': 'Em andamento', 'archived': 'Arquivados', 'dropped': 'Descartados'},
        'window': 'Os últimos {days} dias (desde {first})',
        'texts': {
            'no open work': 'nenhum trabalho aberto',
            'unknown works': 'desconhecido (sem --works)',
            'session': 'sessão {name}',
            'session unknown': 'sessão desconhecida',
            'branch': 'branch {branch}',
            'depends': 'depende de {items}',
            'missing item': 'não encontrado',
            'decide ready': 'a decidir: as decisões em aberto, por você',
            'decide wait': 'a decidir: nada, espera {name} ({status})',
            'decide not with': 'a decidir: nada, espera {name} sair de doing',
            'asked': 'perguntado em {date}',
            'dead': '{work} ({request}): a {session} não está em execução — retomar: {run} {request}, numa '
            'sessão nova; encerrar: {close} {work} --discard',
            'doing no work': '{request} ({path}): em doing sem trabalho aberto (índice desatualizado)',
            'doing on branch': '{request} ({path}): em doing no branch de trabalho {branch}, sem trabalho aberto aqui',
            'work not doing': '{work} ({request}): sua request está em {status}, não em doing (índice desatualizado)',
            'work no request': '{work} ({request}): sua request não está no índice (índice desatualizado)',
            'groups': '{file}: {problem}; o painel agrupa por focus',
            'every step done': 'todos os steps concluídos',
            'no steps': 'sem steps no índice',
            'units': '{done} de {total} unidades de esforço, {percent}%',
            'no tag': 'sem tag ainda',
            'no sha': 'nenhum sha registrado',
            'stays': 'falta: {repos}: fica em {status} até todos estarem em {branch}',
            'not in branch': 'ainda não está em {branch}',
            'not found': 'repositório ou commit inexistente aqui',
            'since': 'desde {date}',
            'reason': 'motivo {text}',
            'by': 'por {name}',
            'ready': 'ready não é true',
            'required missing': 'required {name} não encontrado',
            'required status': 'required {name} está em {status}',
            'not with': 'notWith {name}, que está em doing',
            'not to-do': 'status é {status}, não to-do',
            'no index': 'sem índice em {top}/: nenhum de requests/, plans/ ou archive/ tem seu index.json ainda (não '
            'migrado, ou nada adicionado: o primeiro add cria um)',
        },
    },
    'es': {
        'code': 'es',
        'index': 'Índice',
        'remote': 'remoto',
        'no git': 'fuera de un repositorio git',
        'none': 'ninguno',
        'no remote': 'ninguno',
        'no decision': 'ninguna decisión',
        'no dead session': 'ninguna sesión',
        'detached': 'detached',
        'legend': '🔵 en ejecución · 🔴 alta · 🟡 media · 🟢 baja · ⚪ sin criticidad',
        'levels': {'high': 'alta', 'medium': 'media', 'low': 'baja'},
        'running': 'en ejecución',
        'requests': 'Requests',
        'blocked': 'Bloqueos y pendientes sin request',
        'with you': 'Contigo',
        'dead': 'Sesiones muertas',
        'group': 'grupo',
        'columns': ('', 'Orden', 'Criticidad', 'Ruta', 'Resumen'),
        'by status': ('', 'Nombre', 'Ruta', 'Resumen', 'Detalle'),
        'no request': 'sin request',
        'next': 'Siguiente a ejecutar',
        'in progress': 'En curso',
        'request': 'Request',
        'plan': 'Plan',
        'new session': 'en una sesión nueva',
        'no eligible': 'ninguna elegible',
        'no plan': 'ninguno en planning',
        'plan next': '`{command} {plan}` lo convierte en request (o el architect)',
        'nothing': 'Nada que mostrar.',
        'other': 'Otros status',
        'kinds': {'request': 'requests', 'plan': 'planes'},
        'titles': {'doing': 'En curso', 'archived': 'Archivados', 'dropped': 'Descartados'},
        'window': 'Los últimos {days} días (desde {first})',
        'texts': {
            'no open work': 'ningún trabajo abierto',
            'unknown works': 'desconocido (sin --works)',
            'session': 'sesión {name}',
            'session unknown': 'sesión desconocida',
            'branch': 'branch {branch}',
            'depends': 'depende de {items}',
            'missing item': 'no encontrado',
            'decide ready': 'por decidir: sus decisiones abiertas, por ti',
            'decide wait': 'por decidir: nada, espera a {name} ({status})',
            'decide not with': 'por decidir: nada, espera a que {name} salga de doing',
            'asked': 'preguntado el {date}',
            'dead': '{work} ({request}): la {session} no está en ejecución — retomar: {run} {request}, en una '
            'sesión nueva; terminar: {close} {work} --discard',
            'doing no work': '{request} ({path}): en doing sin trabajo abierto (índice desactualizado)',
            'doing on branch': '{request} ({path}): en doing en la rama de trabajo {branch}, sin trabajo abierto aquí',
            'work not doing': '{work} ({request}): su request está en {status}, no en doing (índice desactualizado)',
            'work no request': '{work} ({request}): su request no está en el índice (índice desactualizado)',
            'groups': '{file}: {problem}; el panel agrupa por focus',
            'every step done': 'todos los steps terminados',
            'no steps': 'sin steps en el índice',
            'units': '{done} de {total} unidades de esfuerzo, {percent}%',
            'no tag': 'sin tag todavía',
            'no sha': 'ningún sha registrado',
            'stays': 'falta: {repos}: sigue en {status} hasta que todos estén en {branch}',
            'not in branch': 'todavía no está en {branch}',
            'not found': 'repositorio o commit inexistente aquí',
            'since': 'desde {date}',
            'reason': 'motivo {text}',
            'by': 'por {name}',
            'ready': 'ready no es true',
            'required missing': 'required {name} no encontrado',
            'required status': 'required {name} está en {status}',
            'not with': 'notWith {name}, que está en doing',
            'not to-do': 'status es {status}, no to-do',
            'no index': 'sin índice en {top}/: ninguno de requests/, plans/ o archive/ tiene su index.json todavía (no '
            'migrado, o nada añadido: el primer add crea uno)',
        },
    },
}
# The English texts the queries give (the reasons of eligible, the missing of show, the works of --works), as a
# pattern and the key of LABELS[lang]['texts'] that says them in a view.
SAID = (
    (re.compile(r'ready is not true'), 'ready'),
    (re.compile(r'required (?P<name>\S+) not found'), 'required missing'),
    (re.compile(r'required (?P<name>\S+) is (?P<status>\S+)'), 'required status'),
    (re.compile(r'notWith (?P<name>\S+), which is doing'), 'not with'),
    (re.compile(r'status is (?P<status>\S+), not to-do'), 'not to-do'),
    (re.compile(r'not in (?P<branch>\S+) yet'), 'not in branch'),
    (re.compile(r'no such repository or commit here'), 'not found'),
    (re.compile(r'no open work'), 'no open work'),
    (re.compile(r'unknown \(no --works given\)'), 'unknown works'),
)
# The traffic light of a row: a request in doing, else its criticality (none: no criticality).
LIGHTS = {'doing': '🔵', 'high': '🔴', 'medium': '🟡', 'low': '🟢', None: '⚪'}


def language_code(value):
    """en, pt or es of the Claude Code setting language the wrapper passes (portuguese, português, pt-BR...:
    pt; spanish, español, castellano, es...: es; anything else, or none: en)."""
    value = str(value or '').strip().lower()
    if 'portug' in value or re.match(r'pt([-_ ]|$)', value):
        return 'pt'
    if any(word in value for word in ('spanish', 'español', 'espanol', 'castellano')) or re.match(
        r'es([-_ ]|$)', value
    ):
        return 'es'
    return 'en'


def say(lab, text):
    """An English text of the queries (a reason of eligible, a state of a repository, the work of a request in doing)
    in the language of the labels, when it is one of SAID whole; any other text as it is."""
    for pattern, key in SAID:
        found = pattern.fullmatch(text)
        if found:
            return lab['texts'][key].format(**found.groupdict())
    return text


def light(item):
    """The traffic light of an item: 🔵 for a request in doing, else by its criticality."""
    if item.get('status') == 'doing':
        return LIGHTS['doing']
    return LIGHTS.get(item.get('criticality'), LIGHTS[None])


def md_cell(text):
    """A text as one Markdown table cell: its line breaks as spaces, its pipes escaped."""
    return re.sub(r'\s*\n\s*', ' ', str(text)).replace('|', '\\|')


def md_row(cells):
    """One Markdown table row; an empty cell is one space."""
    return '|' + '|'.join(f' {md_cell(c)} ' if c != '' else ' ' for c in cells) + '|'


def md_table(title, header, rows):
    """A bold title and its Markdown table, a blank line between them; nothing for no rows."""
    if not rows:
        return []
    lines = [md_row(header), '|' + '|'.join(' --- ' for _ in header) + '|'] + [md_row(r) for r in rows]
    return [f'**{title}**', '\n'.join(lines)]


def index_line(ctx, lab):
    """The first line of every view: the branch of the index and its short sha, the short sha of its remote branch
    as git holds it (no fetch), and the legend of the traffic light."""
    if git(['rev-parse', '--show-toplevel'], ctx.root) is None:
        return f'{lab["index"]}: {lab["no git"]} · {lab["legend"]}'
    branch = (git(['symbolic-ref', '-q', '--short', 'HEAD'], ctx.root) or '').strip()
    sha = (git(['rev-parse', '--short=7', 'HEAD'], ctx.root) or '').strip() or '-'
    upstream = (git(['rev-parse', '--abbrev-ref', '--symbolic-full-name', '@{u}'], ctx.root) or '').strip()
    if not upstream and branch and git(['rev-parse', '-q', '--verify', f'refs/remotes/origin/{branch}'], ctx.root):
        upstream = f'origin/{branch}'
    remote = lab['no remote']
    if upstream:
        remote = f'{upstream} {(git(["rev-parse", "--short=7", upstream], ctx.root) or "").strip() or "-"}'
    return f'{lab["index"]}: {branch or lab["detached"]} {sha} · {lab["remote"]} {remote} · {lab["legend"]}'


def step_label(step):
    """A step id as the views name it: stepN as it is, any other id as "step <id>"."""
    return step if re.fullmatch(r'step[0-9]+', step) else f'step {step}'


def running_text(ctx, item, lab):
    """The Path cell of a request in doing: "<name> running: session <session>, step <step>, branch <branch>" in the
    language of the labels (no --works: "unknown (no --works given)" after running:; no open work records it: "no open
    work" for the session; a work with no session name: "session unknown"; every step done: "every step done"; no
    steps: no step part), never a command."""
    texts = lab['texts']
    head = f'{item.get("name")} {lab["running"]}: '
    if ctx.works is None:
        return head + texts['unknown works']
    found = ctx.works.get(item.get('name'), [])
    session = next((w['session'] for w in found if w.get('session')), None)
    if not found:
        parts = [texts['no open work']]
    else:
        parts = [texts['session'].format(name=session) if session else texts['session unknown']]
    progress = progress_of(ctx, item)
    if progress['totalUnits']:
        current = progress['current']
        parts.append(step_label(current) if current else texts['every step done'])
    parts.append(texts['branch'].format(branch=item.get('branch') or '-'))
    return head + ', '.join(parts)


def after_names(item):
    """The names of every after of a request (required or suggested)."""
    afters = item.get('after') if isinstance(item.get('after'), list) else []
    return [a['name'] for a in afters if isinstance(a, dict) and isinstance(a.get('name'), str)]


def dependency_order(items, key):
    """The items by key, never one before an item of the list it comes after (an after, required or suggested); a
    cycle among them: the key order breaks it."""
    rest = sorted(items, key=key)
    names = {i['name'] for i in rest if i.get('kind') == 'request'}
    placed, out = set(), []
    while rest:
        for item in rest:
            if not (set(after_names(item)) & names) - placed:
                break
        else:
            item = rest[0]
        rest.remove(item)
        if item.get('kind') == 'request':
            placed.add(item['name'])
        out.append(item)
    return out


def criticality_rank(item):
    """high 0, medium 1, low 2, none 3 (an inferred criticality ranks as its level)."""
    return PRIORITY_RANK.get(item.get('criticality'), len(PRIORITY_RANK))


def free_key(item):
    """The order of the free requests of the panel: round ascending (none last), criticality, priority (none:
    medium), created, name."""
    rnd = item.get('round')
    has_round = isinstance(rnd, int) and not isinstance(rnd, bool)
    return (0 if has_round else 1, rnd if has_round else 0, criticality_rank(item),
            PRIORITY_RANK.get(item.get('priority'), 1), str(item.get('created', '')), item['name'])  # fmt: skip


def blocked_key(item):
    """The order of the blocked table: criticality, the requests before the plans, name."""
    return (criticality_rank(item), 0 if item.get('kind') == 'request' else 1, item['name'])


def criticality_cell(item, lab):
    """The Criticality cell: the level in the language of the labels, * when inferred; — with none."""
    level = item.get('criticality')
    if level not in lab['levels']:
        return '—'
    return lab['levels'][level] + ('*' if item.get('criticalityInferred') is True else '')


def summary_cell(state, item, lab, reasons=()):
    """The Summary cell: the index's summary, then " — " and its tail in the language of the labels: what it depends
    on (every after, with its status), what is left to decide and who decides (a blocked request, per reason of
    eligible), and "no request" for a plan."""
    texts = lab['texts']
    statuses = {i.get('name'): i.get('status') for _c, i in entries(state) if i.get('kind') == 'request'}
    parts = []
    names = after_names(item)
    if names:
        parts.append(texts['depends'].format(
            items=', '.join(f'{n} ({statuses.get(n) or texts["missing item"]})' for n in names)))  # fmt: skip
    for reason in reasons:
        wait = re.fullmatch(r'required (\S+) (?:is (\S+)|not found)', reason)
        other = re.fullmatch(r'notWith (\S+), which is doing', reason)
        if reason == 'ready is not true':
            parts.append(texts['decide ready'])
        elif wait:
            parts.append(texts['decide wait'].format(name=wait.group(1), status=wait.group(2) or texts['missing item']))
        elif other:
            parts.append(texts['decide not with'].format(name=other.group(1)))
        else:
            parts.append(say(lab, reason))
    if item.get('kind') == 'plan':
        parts.append(lab['no request'])
    summary = str(item.get('summary', ''))
    return ' — '.join(p for p in (summary, '; '.join(parts)) if p)


def panel_sections(ctx, items, lab):
    """[(heading or None, table suffix, items)] of the panel: with a valid groups file, one per group of it holding an
    item (its title in the language of the labels, the items whose subject is its id), in the file's order; then
    the items with no subject of it by focus (after --group-alias; none: -), as the panel did before groups."""
    groups = ctx.groups()[0] or []
    ids = {g['id'] for g in groups}
    sections = []
    for group in groups:
        mine = [i for i in items if i.get('subject') == group['id']]
        if mine:
            sections.append((group['title'][lab['code']], '', mine))
    rest = [i for i in items if i.get('subject') not in ids]
    for focus in sorted({ctx.group(i) for i in rest}):
        sections.append((None, f' ({lab["group"]} {focus})', [i for i in rest if ctx.group(i) == focus]))
    return sections


def dead_lines(ctx, state, doing, lab):
    """The lines of Dead sessions: each open work of a request in doing whose session is not running (running false),
    with the commands that resume or end it, never run; each request in doing no open work records, and each open
    work whose request is not in doing, as the index out of date."""
    texts = lab['texts']
    if ctx.works is None:
        return [f'- {texts["unknown works"]}']
    statuses = {i.get('name'): i.get('status') for _c, i in entries(state) if i.get('kind') == 'request'}
    names = {i['name'] for i in doing}
    lines = []
    for name in sorted(names & set(ctx.works)):
        for work in ctx.works[name]:
            if work.get('running') is False:
                session = texts['session'].format(name=work['session']) if work.get('session') else None
                session = session or texts['session unknown']
                lines.append(texts['dead'].format(work=work['work'], request=name, run=ctx.run_command,
                                                  close=ctx.close_command, session=session))  # fmt: skip
    for item in doing:
        if item['name'] not in ctx.works:
            branch = on_branch(ctx, item['name'])
            said = texts['doing on branch'] if branch else texts['doing no work']
            lines.append(said.format(request=item['name'], path=item.get('path') or '-', branch=branch))
    for name in sorted(set(ctx.works) - names):
        for work in ctx.works[name]:
            said = texts['work not doing'] if statuses.get(name) else texts['work no request']
            lines.append(said.format(work=work['work'], request=name, status=statuses.get(name)))
    return [f'- {line}' for line in lines] or [f'- {lab["no dead session"]}']


def panel(ctx, state, requests, lab):
    """The pending panel (status and --open), the active statuses only: per group, the tables Requests (the ones in
    doing, then the free ones) and Blocked and pending without a request (the blocked requests, then the plans in
    planning); then With you, Dead sessions and Next to run."""
    texts = lab['texts']
    named = [i for i in requests if isinstance(i.get('name'), str)]
    todo = [i for i in named if i.get('status') == 'to-do']
    doing = sorted((i for i in named if i.get('status') == 'doing'), key=lambda i: i['name'])
    plans = [
        i
        for _c, i in entries(state, ('plans',))
        if i.get('kind') == 'plan' and i.get('status') == 'planning' and isinstance(i.get('name'), str)
    ]
    reasons = {i['name']: eligibility(state, i) for i in todo}
    blocks, running, best_plan = [], [], None
    for rank, (heading, suffix, mine) in enumerate(panel_sections(ctx, todo + doing + plans, lab)):
        first = [i for i in doing if i in mine]
        running += first
        free = order_group([i for i in mine if i in todo and not reasons[i['name']]])
        second = dependency_order([i for i in mine if (i in todo and reasons[i['name']]) or i in plans], blocked_key)
        for plan in (i for i in mine if i in plans):
            key = (criticality_rank(plan), rank, plan['name'])
            best_plan = min(best_plan, (key, plan['name'])) if best_plan else (key, plan['name'])
        rows = [(i, running_text(ctx, i, lab), summary_cell(state, i, lab)) for i in first]
        rows += [(i, i.get('path') or '-', summary_cell(state, i, lab)) for i in free]
        tables = []
        for title, table in (
            (lab['requests'], rows),
            (lab['blocked'], [(i, i.get('path') or '-', summary_cell(state, i, lab, reasons.get(i['name'], ())
                                                                    if i.get('kind') == 'request' else ()))
                              for i in second]),
        ):  # fmt: skip
            cells = [[light(i), str(pos), criticality_cell(i, lab), path, summary]
                     for pos, (i, path, summary) in enumerate(table, 1)]  # fmt: skip
            tables += md_table(title + suffix, lab['columns'], cells)
        if tables:
            blocks += ([f'### {heading}'] if heading else []) + tables
    if not blocks:
        blocks.append(lab['nothing'])
    waiting = sorted((i for i in todo if i.get('ready') is not True), key=lambda i: (str(i.get('created', '')),
                                                                                     i['name']))  # fmt: skip
    with_you = [f'- {i.get("path") or "-"} — {i.get("summary", "")} ({texts["asked"].format(date=i.get("created"))})'
                for i in waiting] or [f'- {lab["no decision"]}']  # fmt: skip
    first = next_request(ctx, state)
    run = first['name'] if first else None
    bullets = [f'- `{running_text(ctx, i, lab)}`' for i in running]
    bullets.append(
        f'- {lab["request"]}: `{ctx.run_command} {run}`, {lab["new session"]}' if run
        else f'- {lab["request"]}: {lab["no eligible"]}'
    )  # fmt: skip
    bullets.append(f'- {lab["plan"]}: ' + (lab['plan next'].format(command=ctx.plan_command, plan=best_plan[1])
                                           if best_plan else lab['no plan']))  # fmt: skip
    return blocks + [
        f'**{lab["with you"]}**',
        '\n'.join(with_you),
        f'**{lab["dead"]}**',
        '\n'.join(dead_lines(ctx, state, doing, lab)),
        f'**{lab["next"]}**',
        '\n'.join(bullets),
    ]


def doing_detail(item, lab):
    """The Detail cell of --doing: the work, the branch, the clones, the step and the percent."""
    texts = lab['texts']
    if item['totalUnits']:
        step = step_label(item['step']) if item['step'] else texts['every step done']
        units = texts['units'].format(done=item['doneUnits'], total=item['totalUnits'], percent=item['percent'])
        step += f', {units}'
    else:
        step = texts['no steps']
    clones = ', '.join(item['clones']) or lab['none']
    return f'{say(lab, item["work"])}; branch {item["branch"] or "-"}; clones {clones}; {step}'


def done_detail(item, lab):
    """The Detail cell of --done: the tag of each repository of repos, and what a request in dev or qa waits for."""
    texts = lab['texts']
    parts = [f'repo {r["name"]} {str(r["sha"])[:12]} ' + (f'tag {r["tag"]}' if r['tag'] else texts['no tag'])
             for r in item['repos']] or [texts['no sha']]  # fmt: skip
    missing = item['missing'] and re.fullmatch(r'(.*): it stays in (\S+) until every one is in (\S+)', item['missing'])
    if missing:
        repos = re.sub(r'\(([^()]*)\)', lambda m: f'({say(lab, m.group(1))})', missing.group(1))
        parts.append(texts['stays'].format(repos=repos, status=missing.group(2), branch=missing.group(3)))
    elif item['missing']:
        parts.append(f'missing: {item["missing"]}')
    return '; '.join(parts)


def archive_detail(item, lab):
    """The Detail cell of --archive: since, and the reason and by of a drop."""
    texts = lab['texts']
    parts = [texts['since'].format(date=item['since'])]
    if item['dropReason'] is not None:
        parts.append(texts['reason'].format(text=item['dropReason']))
    if item['by'] is not None:
        parts.append(texts['by'].format(name=item['by']))
    return '; '.join(parts)


def by_status(items, statuses, lab):
    """--doing, --done and --archive: one table per status, an empty one left out."""
    blocks = []
    for status in statuses:
        rows = [i for i in items if i['status'] == status]
        if status == 'doing':
            detail = doing_detail
        elif status in ARCHIVE_STATUSES:
            detail = archive_detail
        else:
            detail = done_detail
        cells = [[i['light'], i['name'], i['path'] or '-', i['summary'], detail(i, lab)] for i in rows]
        blocks += md_table(lab['titles'].get(status, status), lab['by status'], cells)
    return blocks or [lab['nothing']]


def counts_line(counts, lab):
    """The last line of every view: the other statuses of requests and plans, counted."""
    parts = [f'{lab["kinds"][kind]} ' + ', '.join(f'{s} {n}' for s, n in by.items()) for kind, by in counts.items()]
    return f'{lab["other"]}: {"; ".join(parts)}'


def cmd_status(ctx, opts, _args):
    """Prints a view of /new-request --status whole, as Markdown: --status and --open the pending panel; --doing,
    --done and --archive <days> one table per status; --json, the items of the view as one document."""
    views = [v for v in ('--doing', '--open', '--done', '--archive') if v in opts]
    if len(views) > 1:
        raise Usage(f'status: one view at a time, not {" and ".join(views)}: status [--doing | --open | --done | '
                    '--archive <days>] [--json]')  # fmt: skip
    days = None
    if views == ['--archive']:
        if not re.fullmatch(r'[0-9]{1,5}', opts['--archive']):
            raise Usage(f'status: --archive needs the days, a whole number, got {opts["--archive"]!r}: the whole '
                        'archive is never listed')  # fmt: skip
        days = int(opts['--archive'])
    ctx.works = parse_works(opts.get('--works'))
    state = in_progress(ctx, load_state(ctx))
    requests = [i for _c, i in entries(state, ('requests',)) if i.get('kind') == 'request']
    view = views[0][2:] if views else 'status'
    run = None
    if view == 'status':
        items, run = view_next(ctx, state, requests)
        shown = ('to-do',)
    elif view == 'doing':
        items, shown = view_doing(ctx, requests), ('doing',)
    elif view == 'open':
        items, shown = view_open(ctx, requests), ('to-do', 'doing')
    elif view == 'done':
        items, shown = view_done(ctx, requests), ('dev', 'qa', 'main')
    else:
        items, shown = view_archive(ctx, state, days), ()
    missing = no_index(ctx, state)
    if '--json' in opts:
        document = {'version': STATUS_VERSION, 'view': view, 'days': days, 'noIndex': missing, 'items': items,
                    'counts': other_counts(state, shown), 'run': run if view == 'status' else None}  # fmt: skip
        print(json.dumps(document, indent=2, ensure_ascii=False))
        return EXIT_OK
    lab = LABELS[language_code(opts.get('--language'))]
    blocks = [index_line(ctx, lab)]
    problem = ctx.groups()[1] if view in ('status', 'open') else None
    if problem:
        blocks.append(lab['texts']['groups'].format(file=f'{ctx.top}/{GROUPS}', problem=problem))
    blocks += [lab['texts']['no index'].format(top=ctx.top)] if missing else []
    if view in ('status', 'open'):
        print('\n\n'.join(blocks + panel(ctx, state, requests, lab)))
        return EXIT_OK
    found = {i.get('kind') + ':' + str(i.get('name')): i for _c, i in entries(state)}
    rows = [{**i, 'path': found.get(f'{i["kind"]}:{i["name"]}', {}).get('path'),
             'light': light(found.get(f'{i["kind"]}:{i["name"]}', i))} for i in items]  # fmt: skip
    if view == 'archive':
        first = datetime.datetime.strptime(ctx.today, '%Y-%m-%d').date() - datetime.timedelta(days=days)
        blocks.append(lab['window'].format(days=days, first=first.isoformat()))
        statuses = ARCHIVE_STATUSES
    else:
        statuses = shown
    blocks += by_status(rows, statuses, lab)
    blocks.append(counts_line(other_counts(state, shown), lab))
    print('\n\n'.join(blocks))
    return EXIT_OK


# ---------------------------------------------------------------------------------------------------------------------
# Writes


def status_event(ctx, source, target, accepted=()):
    """A history entry of a status change; accepted (a start only): the reasons the person decided to start past."""
    event = {'at': ctx.now, 'event': 'status', 'from': source, 'to': target}
    if accepted:
        event['accepted'] = list(accepted)
    return event


def moved_entry(ctx, item, target, accepted=()):
    """A copy of an entry moved to the target status: status, path, since and one history entry (with accepted, the
    person's decision of a start)."""
    new = copy.deepcopy(item)
    history = new.get('history') if isinstance(new.get('history'), list) else []
    new['history'] = history + [status_event(ctx, item.get('status'), target, accepted)]
    new['status'] = target
    new['path'] = expected_path(ctx, item['kind'], item['name'], target)
    new['since'] = ctx.today
    return new


def active_hit(kind, name, hits):
    """The one entry of an item in its active collection, or None; two are refused."""
    active = [(c, i) for c, i in hits if c != 'archive']
    if len(active) > 1:
        raise Refused(f'{kind}:{name} has {len(active)} entries: run check')
    return active[0] if active else None


def planned_fields(ctx, kind, name, new, given):
    """The subject and criticalityInferred of an item about to be written (new, the fields given in this command):
    criticalityInferred false is left out, and a criticality given without it in the same command removes it (the
    person gave the level). Refuses, writing nothing, a subject given that is not an id of the groups file of the
    data root (or any subject when it has no valid one), and criticalityInferred true with no criticality."""
    if new.get('criticalityInferred') is False or ('criticality' in given and 'criticalityInferred' not in given):
        new.pop('criticalityInferred', None)
    if new.get('criticalityInferred') is True and new.get('criticality') is None:
        raise Refused(f'{kind}:{name}: criticalityInferred=true needs a criticality (give criticality=<level> in the '
                      'same command); nothing written')  # fmt: skip
    if given.get('subject') is None:
        return
    groups, problem = ctx.groups()
    where = f'{ctx.top}/{GROUPS}'
    if groups is None:
        why = f'{where} {problem}' if problem else f'there is no {where}'
        raise Refused(f'{kind}:{name}: subject {given["subject"]} needs a group of {where}, and {why}; nothing written')
    ids = [g['id'] for g in groups]
    if given['subject'] not in ids:
        raise Refused(f'{kind}:{name}: subject {given["subject"]} is not a group of {where}: one of {", ".join(ids)}; '
                      'nothing written')  # fmt: skip


def cmd_add(ctx, opts, args):
    """Adds an item in its first status."""
    kind = args[0]
    if kind not in KINDS:
        raise Usage(f'unknown kind {kind!r}: request or plan')
    given, name = parse_name(args[1])
    if given and given != kind:
        raise Usage(f'{args[1]}: a {kind} is expected here')
    fields = {}
    for field, value in parse_pairs(args[2:]):
        if field not in SETTABLE[kind]:
            raise Usage(f'unknown field {field} for a {kind}: one of {", ".join(SETTABLE[kind])}')
        if value is not None:
            fields[field] = value
    state = load_state(ctx)
    files = scan_files(ctx)
    status = INITIAL[kind]
    target = expected_path(ctx, kind, name, status)
    refuse_links(ctx, target)
    source = None
    if '--file' in opts:
        source = given_file(ctx, opts['--file'])
        if source == target:
            source = None
    has_source = source is not None and os.path.isfile(ctx.absolute(source))
    if has_source and source not in files:
        files = {**files, source: ctx.absolute(source)}
    existing = [(c, i) for c, i in entries(state) if i.get('kind') == kind and i.get('name') == name]
    if existing:
        item = existing[0][1]
        same = item.get('status') == status and all(same_json(item.get(f), v) for f, v in fields.items())
        if not same:
            raise Refused(f'{kind}:{name} exists already ({item.get("status")}, {item.get("path")}): set changes it')
        if target in files and not has_source:
            print(f'already: {kind}:{name} {status} {target}')
            return EXIT_OK
        if not has_source or target in files:
            raise Refused(f'{kind}:{name} is indexed but neither {target} nor --file holds its file alone')
        commit(ctx, state, files, {}, [(source, target)])
        print(f'completed: {kind}:{name} {status} {target}')
        return EXIT_OK
    moves = []
    if source is not None:
        if not has_source:
            raise Refused(f'no file {source}')
        if target in files:
            raise Refused(f'{target} exists already')
        moves = [(source, target)]
    elif target not in files:
        raise Refused(f'no file {target}: write it there, or give --file <path>')
    planned_fields(ctx, kind, name, fields, fields)
    item = {'kind': kind, 'name': name, 'path': target, 'status': status, **fields, 'created': ctx.today,
            'since': ctx.today, 'history': [status_event(ctx, None, status)]}  # fmt: skip
    coll = ACTIVE[kind]
    commit(ctx, state, files, {coll: items_of(state[coll]) + [item]}, moves, [target])
    print(f'added: {kind}:{name} {status} {target}')
    return EXIT_OK


def given_file(ctx, text):
    """The --file of add as a path relative to the folder above the data root: a regular *.md file inside the data
    root, or an item file of a status folder."""
    path = os.path.abspath(text)
    real_root = os.path.realpath(ctx.root)
    real = os.path.realpath(path)
    if os.path.islink(path) or not real.startswith(real_root + os.sep):
        raise Refused(f'--file {text}: not a file inside {ctx.top}/')
    probe = path
    while os.path.dirname(probe) != probe:
        parent = os.path.realpath(os.path.dirname(probe))
        if parent != real_root and not parent.startswith(real_root + os.sep):
            break
        if os.path.islink(probe):
            raise Refused(f'--file {text}: {shown(ctx, probe)} is a symbolic link: the index never follows one; '
                          'nothing written')  # fmt: skip
        probe = os.path.dirname(probe)
    if not real.endswith('.md'):
        raise Refused(f'--file {text}: not a .md file')
    rel = f'{ctx.top}/' + os.path.relpath(real, real_root).replace(os.sep, '/')
    if os.path.exists(path) and not os.path.isfile(path):
        raise Refused(f'--file {text}: not a regular file')
    return rel


def set_name_kind(opts, pairs):
    """The kind set resolves a name a plan and a request both have as: request for --step, or when every field given
    is a request's alone (steps, repos...); None otherwise (a usage error, as before)."""
    if '--step' in opts:
        return 'request'
    fields = [field for field, _value in pairs]
    if fields and all(f in SETTABLE['request'] and f not in SETTABLE['plan'] for f in fields):
        return 'request'
    return None


def set_step(ctx, kind, name, item, new, coll, step_id, pairs):
    """Applies set --step to new (a copy of item): base= and sha= with no history entry, then status= and effort=,
    each change one history entry. In a request with more than one step a step goes to doing with its base and to
    done with its sha and its summary, a section "## Stopped — <step id> — <yyyy-mm-dd>" of the request's file.
    The base and sha of a step already done never change there. Returns the changes, as "<step> <field>"."""
    if kind != 'request' or coll == 'archive':
        raise Refused(f'{kind}:{name}: only a request of the collection has steps to set')
    steps = new.get('steps') if isinstance(new.get('steps'), list) else []
    step = next((s for s in steps if isinstance(s, dict) and s.get('id') == step_id), None)
    if step is None:
        raise Usage(f'{kind}:{name} has no step {step_id}')
    for field, _value in pairs:
        if field not in STEP_SETTABLE and field not in STEP_DATA:
            raise Usage(f'--step sets status, effort, base and sha only, not {field}')
    changed = []
    final = multi_step(item) and step.get('status') == 'done'
    for field, value in pairs:
        if field in STEP_DATA and not same_json(step.get(field), value):
            if final:
                raise Refused(f'{kind}:{name}: {step_id} is done: its {field} never changes (a step done is final but '
                              'for steps-reset); nothing written')  # fmt: skip
            if value is None:
                step.pop(field, None)
            else:
                step[field] = value
            changed.append(f'{step_id} {field}')
    moved_to = None
    for field, value in pairs:
        if field in STEP_SETTABLE and not same_json(step.get(field), value):
            new['history'] = list(new.get('history') or []) + [
                {
                    'at': ctx.now,
                    'event': STEP_SETTABLE[field],
                    'from': step.get(field),
                    'to': value,
                    'step': step_id,
                }  # fmt: skip
            ]
            step[field] = value
            changed.append(f'{step_id} {field}')
            moved_to = value if field == 'status' else moved_to
    if not multi_step(item):
        return changed
    example = '\'[{"name": "<repo>", "sha": "<sha>"}]\''
    if moved_to == 'doing' and not step.get('base'):
        raise Refused(f'{kind}:{name}: {step_id} goes to doing with its base, the commit it starts from: give '
                      f'base={example} in the same command; nothing written')  # fmt: skip
    if moved_to == 'done':
        if not step.get('sha'):
            raise Refused(f'{kind}:{name}: {step_id} goes to done with its sha, the commit its review approved: give '
                          f'sha={example} in the same command; nothing written')  # fmt: skip
        path = item.get('path')
        text = read_text(ctx.absolute(path)) if isinstance(path, str) else None
        if step_id not in stopped_steps(text):
            heading = f'## Stopped \u2014 {step_id} \u2014 <yyyy-mm-dd>'
            raise Refused(f'{kind}:{name}: {step_id} goes to done with its summary, a section "{heading}" of {path}, '
                          'and the file has none; nothing written')  # fmt: skip
    return changed


def steps_guarded(status, olds, news):
    """True when steps= may not change the status of a step: a request out of to-do (the writing of a request) with
    more than one step before or after; a request with one step or none, and one in to-do, as before."""
    return status != 'to-do' and max(len(olds), len(news)) > 1


def status_changes(olds, news):
    """[(id, status before or None for a new step, status after)] of each step of news whose status steps= may not
    write: a step of olds keeps its status, a new one comes in pending (the status changes by set --step only)."""
    before = {s.get('id'): s.get('status') for s in olds}
    bad = []
    for step in news:
        want = before[step.get('id')] if step.get('id') in before else 'pending'
        if step.get('status') != want:
            bad.append((step.get('id'), before.get(step.get('id')), step.get('status')))
    return bad


def set_steps(ctx, kind, name, item, new, value):
    """The steps of a request changed by set steps= (added, split or reordered while it runs): refused when a step done
    is missing or differs in the new list, and, out of to-do with more than one step, when a step changes its status
    (a new one comes in pending); in doing, a change of the ids appends one history entry, event steps, from and to
    the ids joined by commas."""
    olds = steps_list(item)
    news = [s for s in value if isinstance(s, dict)] if isinstance(value, list) else []
    by_id = {s.get('id'): s for s in news}
    if steps_guarded(item.get('status'), olds, news):
        for step_id, was, now in status_changes(olds, news):
            what = f'from {was} to {now}' if was is not None else f'a new step, {now} and not pending'
            raise Refused(f'{kind}:{name}: steps= changes the status of {step_id} ({what}): a step keeps its '
                          'status and a new one comes in pending; the status changes by set --step; nothing '
                          'written')  # fmt: skip
    for step in olds:
        if step.get('status') != 'done':
            continue
        other = by_id.get(step.get('id'))
        if other is None or canonical(other) != canonical(step):
            what = 'removes' if other is None else 'changes'
            raise Refused(f'{kind}:{name}: the new steps {what} {step.get("id")}, a step done: a step done never '
                          'changes; nothing written')  # fmt: skip
    before, after = joined_ids(item.get('steps')), joined_ids(value)
    if item.get('status') == 'doing' and before != after:
        event = {'at': ctx.now, 'event': STEPS_EVENT, 'from': before, 'to': after or ''}
        new['history'] = list(new.get('history') or []) + [event]


def cmd_set(ctx, opts, args):
    """Changes fields of an item, or the status, effort, base and sha of one of its steps."""
    state = load_state(ctx)
    pairs = parse_pairs(args[1:])
    try:
        kind, name, hits = resolve(state, args[0])
    except Usage:
        if set_name_kind(opts, pairs) is None:
            raise
        kind, name, hits = resolve(state, args[0], kind=set_name_kind(opts, pairs))
    if len(hits) > 1:
        raise Refused(f'{kind}:{name} has {len(hits)} entries: run the drop or archive that was interrupted again')
    coll, item = hits[0]
    new = copy.deepcopy(item)
    changed = []
    if '--step' in opts:
        changed = set_step(ctx, kind, name, item, new, coll, opts['--step'], pairs)
    else:
        allowed = ARCHIVE_SETTABLE if coll == 'archive' else SETTABLE[kind]
        for field, value in pairs:
            if field in MOVED:
                raise Refused(f'{field} changes only by move, drop or archive')
            if field in FIXED:
                raise Refused(f'{field} never changes')
            if field not in allowed:
                raise Usage(f'unknown field {field} here: one of {", ".join(allowed)}')
            if field == 'by' and isinstance(value, str):
                value = resolve(state, value, kind=kind)[1]
            if field == 'steps' and kind == 'request' and not same_json(item.get('steps'), value):
                set_steps(ctx, kind, name, item, new, value)
            if value is None:
                new.pop(field, None)
            else:
                new[field] = value
            changed.append(field)
        if coll != 'archive':
            planned_fields(ctx, kind, name, new, dict(pairs))
    changes = {coll: replaced(items_of(state[coll]), item, new)}
    refs = []
    by = new.get('by') if coll == 'archive' and new.get('status') == 'dropped' and kind == 'request' else None
    if isinstance(by, str) and by != name:
        refs = [(r, f) for r, f in references_to(state, kind, name) if f in ('after', 'notWith')]
        if refs:
            changes['requests'] = [
                rewritten(i, name, by) if any(i is r for r, _f in refs) else i for i in items_of(state['requests'])
            ]
    if new == item and not refs:
        print(f'already: {kind}:{name} has those values')
        return EXIT_OK
    files = scan_files(ctx)
    commit(ctx, state, files, changes)
    print(f'set: {kind}:{name} {", ".join(changed)}')
    for ref, field in refs:
        print(f'referenced by: {label(ref)} ({field}), now {by}')
    return EXIT_OK


def leftover(ctx, files, kind, name, target):
    """The one file of an item in another status folder of its collection, or None."""
    paths = [expected_path(ctx, kind, name, s) for s in STATUSES[kind] if s != target]
    found = [p for p in paths if p in files]
    return found[0] if len(found) == 1 else None


def cmd_move(ctx, opts, args):
    """Moves an item to another status of its collection."""
    state = load_state(ctx)
    kind, name, hits = resolve(state, args[0])
    target = args[1]
    if target in ARCHIVE_STATUSES:
        raise Refused(f'{target}: use {"drop" if target == "dropped" else "archive"}')
    if target not in STATUSES[kind]:
        raise Usage(f'unknown status {target!r} for a {kind}: one of {", ".join(STATUSES[kind])}')
    if '--request' in opts and not (kind == 'plan' and target == 'promoted'):
        raise Usage('--request goes only with a plan to promoted')
    repair = '--repair' in opts
    if '--reason' in opts and not repair:
        raise Usage('--reason goes only with --repair')
    if repair and not (kind == 'request' and target == REPAIR_TO):
        raise Usage(f'--repair brings a request back to {REPAIR_TO} only')
    if repair and not opts.get('--reason', '').strip():
        raise Usage('--repair needs --reason "<why the request comes back to doing>"')
    if '--start-anyway' in opts and (repair or not (kind == 'request' and target == 'doing')):
        raise Usage('--start-anyway goes only with a request to doing (its start), never with --repair')
    hit = active_hit(kind, name, hits)
    if hit is None:
        raise Refused(f'{kind}:{name} is {hits[0][1].get("status")} in the archive: it does not move')
    coll, item = hit
    files = scan_files(ctx)
    current = item.get('status')
    target_path = expected_path(ctx, kind, name, target)
    if current == target:
        if target_path in files:
            print(f'already: {kind}:{name} {target} {target_path}')
            return EXIT_OK
        source = leftover(ctx, files, kind, name, target)
        if source is None:
            raise Refused(f'{kind}:{name} is {target}, but no file {target_path} nor one other file to move there')
        commit(ctx, state, files, {}, [(source, target_path)])
        print(f'completed: {kind}:{name} file moved to {target_path}')
        return EXIT_OK
    allowed = allowed_transitions(kind, item, current)
    if repair:
        if current != REPAIR_FROM:
            raise Refused(f'{kind}:{name} is {current}: --repair brings back to {REPAIR_TO} a request in {REPAIR_FROM} '
                          'only')  # fmt: skip
        if next_step(item) is None:
            raise Refused(f'{kind}:{name}: every step is done (or it has none): nothing to repair; it stays in '
                          f'{current}')  # fmt: skip
    elif target not in allowed:
        raise Refused(f'{kind}:{name} cannot go from {current} to {target}; allowed: {", ".join(allowed) or "none"}')
    accepted = []
    if kind == 'request' and (current, target) == START:
        view = in_progress(ctx, state)
        branch = on_branch(ctx, name)
        if branch is not None:
            raise Refused(f'{kind}:{name} is doing on the work branch {branch} (origin/{branch}): in progress there, '
                          'it does not start again')  # fmt: skip
        accepted = start_decisions(item, *eligibility_reasons(view, item), '--start-anyway' in opts)
    new = moved_entry(ctx, item, target, accepted)
    if repair:
        new['history'][-1]['reason'] = opts['--reason'].strip()
    if kind == 'plan' and target == 'promoted':
        if '--request' not in opts:
            raise Usage('a plan goes to promoted with --request <request>')
        new['request'] = resolve(state, opts['--request'], kind='request')[1]
    source = expected_path(ctx, kind, name, current)
    refuse_links(ctx, source, target_path)
    if source in files and target_path in files:
        raise Refused(f'both {source} and {target_path} exist')
    if source not in files and target_path not in files:
        raise Refused(f'no file {source}')
    moves = [(source, target_path)] if source in files else []
    commit(ctx, state, files, {coll: replaced(items_of(state[coll]), item, new)}, moves, [source, target_path])
    pending = [str(s.get('id')) for s in steps_list(item) if s.get('status') != 'done']
    note = f' (repair; pending: {", ".join(pending)})' if repair else ''
    print(f'moved: {kind}:{name} {current} -> {target} {target_path}{note}')
    if accepted:
        print(f'accepted: {"; ".join(accepted)}')
    return EXIT_OK


def parse_repo_paths(text):
    """{repo: absolute path} of --at <repo>=<path>[,<repo>=<path>...] of steps-reset; each path a git work tree."""
    at = {}
    for pair in [p for p in (text or '').split(',') if p]:
        repo, sep, path = pair.partition('=')
        if not sep or not repo or not path:
            raise Usage(f'--at needs <repo>=<path>[,...], got {pair!r}')
        at[repo] = os.path.abspath(path)
    if not at:
        raise Usage('steps-reset needs --at <repo>=<path>[,...]: the clones of the work branch')
    for repo, path in at.items():
        if git(['rev-parse', '-q', '--verify', 'HEAD^{commit}'], path) is None:
            raise Refused(f'--at {repo}={path}: not a git repository with a commit; nothing written')
    return at


def outside_head(step, at):
    """[(repo, sha)] of the entries of a step's sha whose repository is given in at and whose commit is not an ancestor
    of HEAD there (a commit the repository does not have is not one)."""
    found = []
    for entry in step.get('sha') if isinstance(step.get('sha'), list) else []:
        if not isinstance(entry, dict) or entry.get('name') not in at or not isinstance(entry.get('sha'), str):
            continue
        if (
            not SHA_RE.fullmatch(entry['sha'])
            or git(['merge-base', '--is-ancestor', entry['sha'], 'HEAD'], at[entry['name']]) is None
        ):
            found.append((entry['name'], entry['sha']))
    return found


def cmd_steps_reset(ctx, opts, args):
    """Sends back to pending each step done of a request whose sha is not in the work branch (not an ancestor of HEAD
    of the clone of its repository): its base and sha removed, one history entry each."""
    at = parse_repo_paths(opts.get('--at'))
    state = load_state(ctx)
    kind, name, hits = resolve(state, args[0], kind='request')
    hit = active_hit(kind, name, hits)
    if hit is None:
        raise Refused(f'{kind}:{name} is {hits[0][1].get("status")} in the archive: its steps do not change')
    coll, item = hit
    new = copy.deepcopy(item)
    reset = []
    for step in steps_list(new):
        if step.get('status') != 'done':
            continue
        missing = outside_head(step, at)
        if not missing:
            continue
        step['status'] = 'pending'
        for field in STEP_DATA:
            step.pop(field, None)
        new['history'] = list(new.get('history') or []) + [
            {'at': ctx.now, 'event': 'step', 'from': 'done', 'to': 'pending', 'step': step.get('id')}
        ]
        reset.append((step.get('id'), missing))
    if not reset:
        print('already: no step to reset')
        return EXIT_OK
    commit(ctx, state, scan_files(ctx), {coll: replaced(items_of(state[coll]), item, new)})
    for step_id, missing in reset:
        where = ', '.join(f'{repo} {sha[:12]}' for repo, sha in missing)
        print(f'reset: {kind}:{name} {step_id} done -> pending: {where} not in the work branch')
    return EXIT_OK


def repairs_of(state):
    """The requests in dev with a step not done, by name, each with the ids of those steps."""
    rows = []
    for _c, item in sorted(entries(state, ('requests',)), key=lambda e: str(e[1].get('name'))):
        if item.get('kind') != 'request' or item.get('status') != REPAIR_FROM:
            continue
        pending = [str(s.get('id')) for s in steps_list(item) if s.get('status') != 'done']
        if pending:
            rows.append((item, pending))
    return rows


def cmd_repairs(ctx, opts, _args):
    """Lists, read only, each request in dev with a step not done, its pending steps and the command of its repair."""
    state = load_state(ctx)
    rows = []
    for item, pending in repairs_of(state):
        command = f'{ctx.index_command} move {item.get("name")} {REPAIR_TO} --repair --reason "<why>"'
        rows.append({'name': item.get('name'), 'status': item.get('status'), 'path': item.get('path'),
                     'pending': pending, 'repair': command})  # fmt: skip
    if '--json' in opts:
        print(json.dumps(rows, indent=2, ensure_ascii=False))
        return EXIT_OK
    if not rows:
        print(no_index(ctx, state) or 'repairs: none')
    for row in rows:
        print(f'request:{row["name"]}  {row["status"]}  {row["path"]}  pending: {", ".join(row["pending"])}')
        print(f'  repair: {row["repair"]}')
    return EXIT_OK


def start_decisions(item, refusals, decisions, anyway):
    """The reasons a start records as the person's decision (accepted): refused for any refusal, and for a decision
    reason without anyway (--start-anyway), naming the reasons and the option; [] for an eligible start."""
    label_text = f'request:{item.get("name")}'
    if refusals:
        raise Refused(f'{label_text} cannot start: {"; ".join(refusals + decisions)}')
    if decisions and not anyway:
        raise Refused(f'{label_text} cannot start: {"; ".join(decisions)}: it starts only with the person\'s '
                      'decision, move with --start-anyway')  # fmt: skip
    return decisions


def references_to(state, kind, name):
    """[(entry, field)] of the active entries that reference an item."""
    refs = []
    for _c, item in entries(state, tuple(ACTIVE.values())):
        if item.get('name') == name and item.get('kind') == kind:
            continue
        if kind == 'request' and item.get('kind') == 'request':
            if name in [a.get('name') for a in item.get('after') or [] if isinstance(a, dict)]:
                refs.append((item, 'after'))
            if name in (item.get('notWith') or []):
                refs.append((item, 'notWith'))
        if kind == 'plan' and item.get('kind') == 'request' and item.get('plan') == name:
            refs.append((item, 'plan'))
        if kind == 'request' and item.get('kind') == 'plan' and item.get('request') == name:
            refs.append((item, 'request'))
    return refs


def rewritten(item, old, by):
    """A copy of a request with its after and notWith references to old moved to by (never to itself, never twice:
    a required one wins)."""
    new = copy.deepcopy(item)
    if isinstance(new.get('after'), list):
        afters = []
        for after in new['after']:
            if isinstance(after, dict) and after.get('name') == old:
                after = {**after, 'name': by}
            if isinstance(after, dict) and after.get('name') == new.get('name'):
                continue
            twin = next((a for a in afters if isinstance(a, dict) and a.get('name') == after.get('name')), None)
            if twin is None:
                afters.append(after)
            elif after.get('order') == 'required':
                twin['order'] = 'required'
        new['after'] = afters
    if isinstance(new.get('notWith'), list):
        others = []
        for other in new['notWith']:
            other = by if other == old else other
            if other != new.get('name') and other not in others:
                others.append(other)
        new['notWith'] = others
    return new


def cmd_drop(ctx, opts, args):
    """Drops a request in to-do or a plan in planning into archive/dropped/."""
    state = load_state(ctx)
    kind, name, hits = resolve(state, args[0])
    files = scan_files(ctx)
    target = expected_path(ctx, kind, name, 'dropped')
    archived = next((i for c, i in hits if c == 'archive'), None)
    hit = active_hit(kind, name, hits)
    if archived is not None:
        if archived.get('status') != 'dropped':
            raise Refused(f'{kind}:{name} is {archived.get("status")} in the archive')
        changes, moves = {}, []
        if hit is not None:
            changes[hit[0]] = replaced(items_of(state[hit[0]]), hit[1], None)
        if target not in files:
            events = [h for h in archived.get('history') or [] if isinstance(h, dict) and h.get('event') == 'status']
            source = expected_path(ctx, kind, name, events[-1].get('from')) if events else None
            if source in files:
                moves.append((source, target))
        if not changes and not moves:
            print(f'already: {kind}:{name} dropped {target}')
            return EXIT_OK
        commit(ctx, state, files, changes, moves)
        print(f'completed: {kind}:{name} dropped {target}')
        return EXIT_OK
    coll, item = hit
    status = item.get('status')
    if 'dropped' not in TRANSITIONS[kind].get(status, ()):
        raise Refused(f'{kind}:{name} is {status}: only a request in to-do or a plan in planning is dropped')
    in_progress(ctx, state)
    branch = on_branch(ctx, name) if kind == 'request' else None
    if branch is not None:
        raise Refused(f'{kind}:{name} is doing on the work branch {branch} (origin/{branch}): a request in progress is '
                      'not dropped')  # fmt: skip
    by = None
    if '--by' in opts:
        by = resolve(state, opts['--by'], kind=kind)[1]
        if by == name:
            raise Usage('--by names another item')
    refs = references_to(state, kind, name)
    new = moved_entry(ctx, item, 'dropped')
    if '--reason' in opts:
        new['reason'] = opts['--reason']
    if by is not None:
        new['by'] = by
    active = replaced(items_of(state[coll]), item, None)
    changes = {'archive': items_of(state['archive']) + [new], coll: active}
    if by is not None and kind == 'request':
        changes[coll] = [
            rewritten(i, name, by) if any(i is r for r, f in refs if f in ('after', 'notWith')) else i for i in active
        ]
    source = expected_path(ctx, kind, name, status)
    refuse_links(ctx, source, target)
    if source in files and target in files:
        raise Refused(f'both {source} and {target} exist')
    if source not in files and target not in files:
        raise Refused(f'no file {source}')
    moves = [(source, target)] if source in files else []
    commit(ctx, state, files, changes, moves, [source, target])
    print(f'dropped: {kind}:{name} {status} -> dropped {target}')
    for ref, field in refs:
        moved = by is not None and field in ('after', 'notWith')
        print(f'referenced by: {label(ref)} ({field}){f", now {by}" if moved else ""}')
    return EXIT_OK


def days_since(ctx, date):
    """Whole days from a YYYY-MM-DD date to today; None when it is not a date."""
    try:
        then = datetime.datetime.strptime(str(date), '%Y-%m-%d').date()
    except ValueError:
        return None
    return (datetime.datetime.strptime(ctx.today, '%Y-%m-%d').date() - then).days


def cmd_archive(ctx, opts, _args):
    """Archives the requests in main and the plans promoted for more than N days."""
    if '--plans' in opts and '--requests' in opts:
        raise Usage('--plans or --requests, not both')
    days = DEFAULT_DAYS
    if '--days' in opts:
        if not re.fullmatch(r'[0-9]+', opts['--days']):
            raise Usage(f'--days needs a whole number, got {opts["--days"]!r}')
        days = int(opts['--days'])
    kinds = ('plan',) if '--plans' in opts else ('request',) if '--requests' in opts else KINDS
    state = load_state(ctx)
    files = scan_files(ctx)
    archive = list(items_of(state['archive']))
    changes, moves, done = {}, [], []
    for kind in kinds:
        coll, source_status = ACTIVE[kind], ARCHIVE_FROM[kind]
        active = list(items_of(state[coll]))
        archived = {a.get('name'): a for a in archive if a.get('kind') == kind and a.get('status') == 'archived'}
        for item in list(active):
            if item.get('kind') != kind or item.get('status') != source_status or not is_entry(item):
                continue
            if item['name'] in archived:  # interrupted: the archive written, its collection not
                done.append(archived[item['name']])
            else:
                age = days_since(ctx, item.get('since'))
                if age is None or age <= days:
                    continue
                new = moved_entry(ctx, item, 'archived')
                archive.append(new)
                done.append(new)
            active.remove(item)
            changes[coll] = active
            changes['archive'] = archive
        for item in archive:
            if item.get('kind') != kind or item.get('status') != 'archived' or not is_entry(item):
                continue
            source = expected_path(ctx, kind, item['name'], source_status)
            target = expected_path(ctx, kind, item['name'], 'archived')
            if source in files and target not in files:  # interrupted: the indexes written, the file not moved
                moves.append((source, target))
                if not any(item is d for d in done):
                    done.append(item)
    if not done:
        print('nothing to archive')
        return EXIT_OK
    paths = [expected_path(ctx, i['kind'], i['name'], s) for i in done for s in (ARCHIVE_FROM[i['kind']], 'archived')]
    commit(ctx, state, files, changes, moves, paths)
    for item in sorted(done, key=lambda i: (i['kind'], i['name'])):
        print(f'archived: {label(item)} {item.get("path")}')
    return EXIT_OK


# ---------------------------------------------------------------------------------------------------------------------
# The shape of a commit

ITEM_MODE = '100644'


def git_raw(args, cwd):
    """The bytes a read-only git command prints, or None when it fails."""
    try:
        done = subprocess.run(
            ['git', '-C', cwd, *args],
            capture_output=True,
            check=False,
            env={**os.environ, 'GIT_OPTIONAL_LOCKS': '0'},
        )
    except OSError:
        return None
    return done.stdout if done.returncode == 0 else None


def commit_changes(top, parent, sha):
    """{path: (old mode, new mode, old blob, new blob)} of every path a commit changes against its parent, renames
    seen as a deletion and an addition (an absent side: mode 000000)."""
    raw = git_raw(['diff-tree', '-r', '-z', '--no-renames', '--raw', parent, sha], top)
    if raw is None:
        raise Refused(f'git cannot read the changes of {sha[:12]}')
    fields = raw.decode('utf-8', 'surrogateescape').split('\0')
    changes = {}
    for pos in range(0, len(fields) - 1, 2):
        old_mode, new_mode, old_blob, new_blob, _status = fields[pos].lstrip(':').split(' ')
        changes[fields[pos + 1]] = (old_mode, new_mode, old_blob, new_blob)
    return changes


def tree_records(top, rev, prefix):
    """({(kind, name): (collection, entry)}, {collection: the index without its items}, [failures]) of the indexes of
    the data root at a commit (prefix: the data root's path in the repository, with its final /)."""
    records, docs, fails = {}, {}, []
    for coll in COLLECTIONS:
        rel = f'{prefix}{coll}/{INDEX}'
        blob = git_raw(['cat-file', 'blob', f'{rev}:{rel}'], top)
        if blob is None:
            docs[coll] = None
            continue
        try:
            data = json.loads(blob.decode('utf-8'))
        except (ValueError, UnicodeDecodeError) as error:
            fails.append(f'{rel} at {rev[:12]}: not valid JSON ({error})')
            continue
        if not isinstance(data, dict) or not isinstance(data.get('items'), list):
            fails.append(f'{rel} at {rev[:12]}: not an index')
            continue
        docs[coll] = {k: v for k, v in data.items() if k != 'items'}
        for item in data['items']:
            if not is_named(item):
                fails.append(f'{rel} at {rev[:12]}: an item with no kind and name')
                continue
            key = (item['kind'], item['name'])
            if key in records:
                fails.append(f'{rel} at {rev[:12]}: {label(item)} is there twice')
            records[key] = (coll, item)
    return records, docs, fails


def is_named(item):
    """True when an entry is an object with a text kind and name."""
    return isinstance(item, dict) and isinstance(item.get('kind'), str) and isinstance(item.get('name'), str)


def appended(history, before, event):
    """True when a history is the one before plus one entry at its end: the event given and an at of the clock's
    form, nothing else."""
    if not isinstance(history, list) or not isinstance(before, list) or len(history) != len(before) + 1:
        return False
    last = history[-1]
    if not isinstance(last, dict) or not NOW_RE.fullmatch(str(last.get('at'))):
        return False
    return same_json(history[:-1], before) and same_json(last, {'at': last['at'], **event})


def shape_accepted(history, source, target):
    """{"accepted": <reasons>} when the move is a start and the last history entry holds a valid accepted (a non-empty
    list of non-empty texts: the person's decision), so the appended entry may carry it; else {}."""
    last = history[-1] if isinstance(history, list) and history else None
    accepted = last.get('accepted') if isinstance(last, dict) else None
    if (source, target) != START or not isinstance(accepted, list) or not accepted:
        return {}
    if not all(isinstance(reason, str) and reason.strip() for reason in accepted):
        return {}
    return {'accepted': accepted}


def shape_key(spec, old, new):
    """The (kind, name) a name of shape names among the entries of the two sides; unknown or ambiguous: usage."""
    given, name = parse_name(spec)
    keys = sorted({k for k in (*old, *new) if k[0] in KINDS and k[1] == name and given in (None, k[0])})
    if not keys:
        raise Usage(f'shape: no entry {spec} in the commit or its parent')
    if len(keys) > 1:
        raise Usage(f'{name} is both a plan and a request: say plan:{name} or request:{name}')
    return keys[0]


def item_file(ctx, prefix, path):
    """The repository path of an entry's path (relative to the folder above the data root), or None for a path
    outside the data root."""
    if not isinstance(path, str) or not path.startswith(f'{ctx.top}/'):
        return None
    return prefix + path[len(ctx.top) + 1 :]


def shape_item(ctx, prefix, key, old, new, changes, opts):
    """The failures of one item of the operation: its entry and its file. Returns (failures, its repository paths)."""
    who = f'{key[0]}:{key[1]}'
    if '--add' in opts:
        if old is not None:
            return [f'{who}: already in the indexes of the parent, not an addition'], set()
        if new is None:
            return [f'{who}: no entry in the commit'], set()
        _coll, entry = new
        fails = []
        status = INITIAL[key[0]]
        history = entry.get('history')
        if opts.get('--to') == START[1]:
            status = START[1]
            if key[0] != 'request':
                return [f'{who}: only a request is born in {status}'], set()
            if entry.get('status') != status:
                fails.append(f'{who}: an addition born in {status} is {status}, not {entry.get("status")}')
            created = history[:1] if isinstance(history, list) else None
            born = appended(created, [], {'event': 'status', 'from': None, 'to': START[0]})
            if not born or not appended(history, created, {'event': 'status', 'from': START[0], 'to': status}):
                fails.append(f'{who}: the history of an addition born in {status} is its creation and its start alone')
        else:
            if entry.get('status') != status:
                fails.append(f'{who}: an addition is {status}, not {entry.get("status")}')
            if not appended(history, [], {'event': 'status', 'from': None, 'to': status}):
                fails.append(f'{who}: the history of an addition is its creation alone')
        path = item_file(ctx, prefix, entry.get('path'))
        if path is None or entry.get('path') != expected_path(ctx, key[0], key[1], status):
            fails.append(f'{who}: path {entry.get("path")} is not the folder of {status}')
            return fails, set()
        change = changes.get(path)
        if change is None or change[0] != '000000' or change[1] != ITEM_MODE:
            fails.append(f'{who}: its file {path} is not added, as a regular file, by the commit')
        return fails, {path}
    if old is None:
        return [f'{who}: no entry in the parent: an addition is shape --add'], set()
    if new is None:
        return [f'{who}: its entry left the indexes'], set()
    if '--step' in opts:
        return shape_step(ctx, prefix, who, old, new, changes, opts['--step'])
    if '--steps' in opts:
        return shape_steps(ctx, prefix, who, old, new, changes)
    if '--reset' in opts:
        return shape_reset(ctx, prefix, who, old, new, changes)
    (old_coll, before), (new_coll, after) = old, new
    fails = []
    extra = set(opts.get('--set', '').split(',')) - {''}
    archived = old_coll == new_coll == 'archive'
    for field in sorted(set(before) | set(after)):
        if field in MOVED or (field in extra and (field not in ARCHIVE_SETTABLE or archived)):
            continue
        if not same_json(before.get(field, MISSING), after.get(field, MISSING)):
            was, now = shown_value(before.get(field, MISSING)), shown_value(after.get(field, MISSING))
            fails.append(f'{who}: field {field} changed ({was} -> {now}), not a field of this operation')
    source, target = before.get('status'), after.get('status')
    old_path, new_path = item_file(ctx, prefix, before.get('path')), item_file(ctx, prefix, after.get('path'))
    if source == target:
        for field in MOVED:
            if not same_json(before.get(field, MISSING), after.get(field, MISSING)):
                fails.append(f'{who}: {field} changed with no status change')
        if '--to' in opts and target != opts['--to']:
            fails.append(f'{who}: is {target}, not {opts["--to"]}')
        if not extra and '--edited' not in opts:
            fails.append(f'{who}: its status did not change: not a move')
        change = changes.get(old_path) if old_path else None
        if change is not None and ('--edited' not in opts or change[0] != ITEM_MODE or change[1] != ITEM_MODE):
            fails.append(f'{who}: its file {old_path} changed (content or mode), not part of this operation')
        return fails, {old_path} if old_path else set()
    allowed = allowed_transitions(key[0], before, source)
    history = after.get('history') if isinstance(after.get('history'), list) else []
    last = history[-1] if history else None
    repair = '--repair' in opts and isinstance(last, dict) and 'reason' in last
    if '--repair' in opts:
        if (source, target) != (REPAIR_FROM, REPAIR_TO):
            fails.append(f'{who}: {source} -> {target} is not a repair ({REPAIR_FROM} -> {REPAIR_TO})')
        elif not repair_event(key[0], last):
            fails.append(f'{who}: the status entry of a repair holds its reason, and this one has none')
        if next_step(after) is None:
            fails.append(f'{who}: every step is done (or it has none): not a request to repair')
    elif target not in allowed:
        fails.append(f'{who}: {source} -> {target} is not an allowed transition')
    if '--to' in opts and target != opts['--to']:
        fails.append(f'{who}: moved to {target}, not {opts["--to"]}')
    if target not in ALL_STATUSES or new_coll != collection_of(key[0], target):
        fails.append(f'{who}: its entry is in {new_coll}/{INDEX}, not the collection of {target}')
    for side, item, status in (('parent', before, source), ('commit', after, target)):
        if item.get('path') != expected_path(ctx, key[0], key[1], status):
            fails.append(f'{who}: path {item.get("path")} in the {side} is not the folder of {status}')
    if not isinstance(after.get('since'), str) or not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', after['since']):
        fails.append(f'{who}: since {shown_value(after.get("since"))} is not a date')
    event = {'event': 'status', 'from': source, 'to': target, **shape_accepted(after.get('history'), source, target)}
    if repair:
        event['reason'] = last['reason']
    if not appended(after.get('history'), before.get('history'), event):
        event = f'{{"at", "event": "status", "from": {shown_value(source)}, "to": {shown_value(target)}}}'
        extra = ' (with "accepted": [<reasons>] on a start, to-do -> doing)' if (source, target) == START else ''
        fails.append(f'{who}: history must gain exactly one entry, {event}{extra}, and keep the others as they were')
    if old_path is None or new_path is None or old_path == new_path:
        return fails, set()
    gone, came = changes.get(old_path), changes.get(new_path)
    if gone is None or gone[1] != '000000' or came is None or came[0] != '000000':
        fails.append(f'{who}: its file does not move from {old_path} to {new_path} in the commit')
    elif gone[0] != ITEM_MODE or came[1] != ITEM_MODE:
        fails.append(f'{who}: its file is not a regular file on both sides ({gone[0]} -> {came[1]})')
    elif gone[2] != came[3] and '--edited' not in opts:
        fails.append(f'{who}: its file {old_path} -> {new_path} is not a pure rename: its content changed')
    return fails, {old_path, new_path}


def shape_step(ctx, prefix, who, old, new, changes, step_id):
    """The failures of a step record of one request (set --step): only that step's status, effort, base and sha
    changed, and history gained the entries of the changes of status and effort alone (base and sha have none);
    nothing else of the entry, and not its file."""
    (old_coll, before), (new_coll, after) = old, new
    fails = []
    if old_coll != new_coll:
        fails.append(f'{who}: its entry went from {old_coll} to {new_coll}: not a step record')
    for field in sorted(set(before) | set(after)):
        if field in ('steps', 'history'):
            continue
        if not same_json(before.get(field, MISSING), after.get(field, MISSING)):
            was, now = shown_value(before.get(field, MISSING)), shown_value(after.get(field, MISSING))
            fails.append(f'{who}: field {field} changed ({was} -> {now}), not a field of a step record')
    olds, news = before.get('steps'), after.get('steps')
    changed, data_changed = {}, False
    if not isinstance(olds, list) or not isinstance(news, list) or len(olds) != len(news):
        fails.append(f'{who}: its steps changed in number: not a step record')
    else:
        found = False
        for one, two in zip(olds, news):
            if not isinstance(one, dict) or not isinstance(two, dict) or one.get('id') != two.get('id'):
                fails.append(f'{who}: its steps changed their ids or order: not a step record')
                break
            if one.get('id') != step_id:
                if not same_json(one, two):
                    fails.append(f'{who}: step {one.get("id")} changed, not step {step_id}')
                continue
            found = True
            for field in sorted(set(one) | set(two)):
                if same_json(one.get(field, MISSING), two.get(field, MISSING)):
                    continue
                if field in STEP_SETTABLE:
                    changed[STEP_SETTABLE[field]] = two.get(field, MISSING)
                elif field in STEP_DATA:
                    data_changed = True
                    if one.get('status') == 'done' and multi_step(before):
                        fails.append(f'{who}: {field} of step {step_id} changed, and the step is done: it never '
                                     'changes')  # fmt: skip
                else:
                    fails.append(f'{who}: field {field} of step {step_id} changed, not a step record')
        if not found:
            fails.append(f'{who}: has no step {step_id}')
    was, now = before.get('history'), after.get('history')
    was = was if isinstance(was, list) else []
    kept = isinstance(now, list) and len(now) >= len(was) and same_json(now[: len(was)], was)
    gained = now[len(was) :] if kept else []
    if not kept or (not gained and not data_changed):
        fails.append(f'{who}: history must keep its entries and gain those of the step record at its end')
    else:
        last = {}
        for event in gained:
            if (
                not isinstance(event, dict)
                or set(event) != {'at', 'event', 'from', 'to', 'step'}
                or event.get('step') != step_id
                or event.get('event') not in STEP_SETTABLE.values()
            ):
                fails.append(f'{who}: history gained {shown_value(event)}, not an entry of step {step_id}')
                continue
            last[event['event']] = event.get('to')
        for event, value in sorted(changed.items()):
            if event not in last or not same_json(last[event], value):
                fails.append(f'{who}: the change of {event} of step {step_id} has no history entry ending in it')
        for event in sorted(set(last) - set(changed)):
            fails.append(f'{who}: history records a change of {event} of step {step_id} the step does not hold')
    path = item_file(ctx, prefix, before.get('path'))
    if path is not None and path in changes:
        fails.append(f'{who}: its file {path} changed, not part of a step record')
    return fails, set()


def same_but_steps(who, before, after, what):
    """The failures of the fields of an entry besides steps and history that changed, in an operation on its steps."""
    fails = []
    for field in sorted(set(before) | set(after)):
        if field in ('steps', 'history'):
            continue
        if not same_json(before.get(field, MISSING), after.get(field, MISSING)):
            was, now = shown_value(before.get(field, MISSING)), shown_value(after.get(field, MISSING))
            fails.append(f'{who}: field {field} changed ({was} -> {now}), not a field of {what}')
    return fails


def gained_entries(who, before, after):
    """(entries history gained at its end, failures): history must keep the parent's entries as they were."""
    was, now = before.get('history'), after.get('history')
    was = was if isinstance(was, list) else []
    if not isinstance(now, list) or len(now) < len(was) or not same_json(now[: len(was)], was):
        return [], [f'{who}: history must keep its entries as they were']
    return now[len(was) :], []


def shape_steps(ctx, prefix, who, old, new, changes):
    """The failures of a steps change of a running request (set steps= on a request in doing): only its steps and
    history changed, every step done of the parent present and identical, history the parent's plus, when the ids
    changed, one entry {"at", "event": "steps", "from", "to"} of the ids before and after; with more than one step, no
    step changes its status (a new one is pending); its file may be edited in place (its "### stepN:" headings), as a
    regular file."""
    (old_coll, before), (new_coll, after) = old, new
    fails = [f'{who}: its entry went from {old_coll} to {new_coll}: not a steps change'] if old_coll != new_coll else []
    fails += same_but_steps(who, before, after, 'a steps change')
    if after.get('status') != 'doing':
        fails.append(f'{who}: is {after.get("status")}: a steps change is of a request in doing')
    if same_json(before.get('steps', MISSING), after.get('steps', MISSING)):
        fails.append(f'{who}: its steps did not change: not a steps change')
    by_id = {s.get('id'): s for s in steps_list(after)}
    if steps_guarded(after.get('status'), steps_list(before), steps_list(after)):
        for step_id, was, now in status_changes(steps_list(before), steps_list(after)):
            what = f'from {was} to {now}' if was is not None else f'a new step, {now} and not pending'
            fails.append(f'{who}: step {step_id} changed its status ({what}): in a steps change a step keeps its '
                         'status and a new one comes in pending')  # fmt: skip
    for step in steps_list(before):
        if step.get('status') == 'done' and canonical(by_id.get(step.get('id'))) != canonical(step):
            fails.append(f'{who}: step {step.get("id")} is done in the parent and changed or left: a step done never '
                         'changes')  # fmt: skip
    gained, history_fails = gained_entries(who, before, after)
    fails += history_fails
    ids = (joined_ids(before.get('steps')), joined_ids(after.get('steps')))
    expected = [{'event': STEPS_EVENT, 'from': ids[0], 'to': ids[1] or ''}] if ids[0] != ids[1] else []
    if not history_fails and (
        len(gained) != len(expected) or not all(appended([event], [], want) for event, want in zip(gained, expected))
    ):
        want = f'one entry {{"at", "event": "steps", "from": {shown_value(ids[0])}, "to": {shown_value(ids[1] or "")}}}'
        fails.append(f'{who}: history must gain {want if expected else "no entry (the ids did not change)"}, and '
                     'nothing else')  # fmt: skip
    path = item_file(ctx, prefix, before.get('path'))
    change = changes.get(path) if path else None
    if change is not None and (change[0] != ITEM_MODE or change[1] != ITEM_MODE):
        fails.append(f'{who}: its file {path} is not edited in place as a regular file')
    return fails, {path} if path else set()


def shape_reset(ctx, prefix, who, old, new, changes):
    """The failures of a reset of steps (steps-reset): only steps going from done to pending with their base and sha
    removed, every other field and step as it was, history the parent's plus one entry {"at", "event": "step",
    "from": "done", "to": "pending", "step"} per step reset; its file unchanged."""
    (old_coll, before), (new_coll, after) = old, new
    fails = [f'{who}: its entry went from {old_coll} to {new_coll}: not a reset'] if old_coll != new_coll else []
    fails += same_but_steps(who, before, after, 'a reset of steps')
    olds, news = before.get('steps'), after.get('steps')
    reset = []
    if not isinstance(olds, list) or not isinstance(news, list) or joined_ids(olds) != joined_ids(news):
        fails.append(f'{who}: its steps changed their ids, number or order: not a reset')
    else:
        for one, two in zip(olds, news):
            if same_json(one, two):
                continue
            want = {k: v for k, v in one.items() if k not in STEP_DATA} if isinstance(one, dict) else None
            if want is not None and one.get('status') == 'done':
                want['status'] = 'pending'
            if want is None or one.get('status') != 'done' or canonical(two) != canonical(want):
                fails.append(f'{who}: step {shown_value(one.get("id") if isinstance(one, dict) else one)} changed, '
                             'not a step done going back to pending with its base and sha removed')  # fmt: skip
            else:
                reset.append(one.get('id'))
        if not reset and not fails:
            fails.append(f'{who}: no step went back to pending: not a reset')
    gained, history_fails = gained_entries(who, before, after)
    fails += history_fails
    expected = [{'event': 'step', 'from': 'done', 'to': 'pending', 'step': step_id} for step_id in reset]
    if not history_fails and (
        len(gained) != len(expected) or not all(appended([g], [], e) for g, e in zip(gained, expected))
    ):
        fails.append(f'{who}: history must gain one entry {{"at", "event": "step", "from": "done", "to": "pending", '
                     '"step"}} per step reset, in order, and nothing else')  # fmt: skip
    path = item_file(ctx, prefix, before.get('path'))
    if path is not None and path in changes:
        fails.append(f'{who}: its file {path} changed, not part of a reset')
    return fails, set()


def dropped_by(keys, old, new, opts):
    """[(name, by)] of the named requests a commit of shape --set with by records as dropped with a by: the after and
    notWith references to each may move onto its by (set's rewrite)."""
    if 'by' not in opts.get('--set', '').split(','):
        return []
    moved = []
    for key in keys:
        before, after = old.get(key), new.get(key)
        if key[0] != 'request' or before is None or after is None or before[0] != 'archive' or after[0] != 'archive':
            continue
        by = after[1].get('by')
        if after[1].get('status') == 'dropped' and isinstance(by, str) and by != key[1]:
            moved.append((key[1], by))
    return moved


def cmd_shape(ctx, opts, args):
    """Says whether a commit of the repository holding the data root is the operation on the items given and nothing
    else."""
    if '--add' in opts and (opts.get('--to', START[1]) != START[1] or '--set' in opts or '--readme' in opts):
        raise Usage(f'shape: --add goes alone, or with --to {START[1]} (a request born in {START[1]})')
    others = ('--add', '--to', '--set', '--edited', '--readme', '--repair')
    alone = [option for option in ('--step', '--steps', '--reset') if option in opts]
    if alone and (len(args) != 2 or len(alone) > 1 or any(option in opts for option in others)):
        what = {'--step': 'a step record', '--steps': 'a steps change', '--reset': 'a reset of steps'}[alone[0]]
        raise Usage(f'shape: {alone[0]} goes alone, with one name ({what} of one request)')
    if '--repair' in opts and (len(args) != 2 or opts.get('--to') != REPAIR_TO or '--add' in opts or '--set' in opts):
        raise Usage(f'shape: --repair goes with --to {REPAIR_TO} and one name (a repair of one request)')
    for field in opts.get('--set', '').split(','):
        settable = SETTABLE['request'] + SETTABLE['plan'] + ARCHIVE_SETTABLE
        if field and (field in MOVED or field in FIXED or field not in settable):
            raise Usage(f'shape --set: {field} is not a field set by set')
    if '--to' in opts and opts['--to'] not in ALL_STATUSES:
        raise Usage(f'shape --to: unknown status {opts["--to"]!r}')
    top = git(['rev-parse', '--show-toplevel'], ctx.root)
    if top is None:
        raise Refused(f'{ctx.top}/ is not in a git work tree')
    top = os.path.realpath(top.strip())
    prefix = os.path.relpath(os.path.realpath(ctx.root), top).replace(os.sep, '/')
    prefix = '' if prefix == '.' else prefix + '/'
    revs = (git(['rev-list', '--parents', '-n', '1', f'{args[0]}^{{commit}}', '--'], top) or '').split()
    if not revs:
        raise Usage(f'shape: not a commit: {args[0]}')
    if len(revs) != 2:
        raise Refused(f'{revs[0][:12]} has {len(revs) - 1} parents: a commit of an operation has one')
    sha, parent = revs
    old, old_docs, fails = tree_records(top, parent, prefix)
    new, new_docs, new_fails = tree_records(top, sha, prefix)
    fails += new_fails
    keys = [shape_key(spec, old, new) for spec in args[1:]]
    moved = dropped_by(keys, old, new, opts)
    for coll in COLLECTIONS:
        before, after = old_docs.get(coll), new_docs.get(coll)
        if before is not None and after is not None and not same_json(before, after):
            fails.append(f'{prefix}{coll}/{INDEX}: its fields besides items changed')
    for key in sorted(set(old) | set(new)):
        if key in keys:
            continue
        before, after = old.get(key), new.get(key)
        if before is None or after is None or before[0] != after[0]:
            fails.append(f'{key[0]}:{key[1]}: its entry changed, and it is not an item of this operation')
            continue
        expected = before[1]
        if moved and before[0] == 'requests':
            for name, by in moved:
                expected = rewritten(expected, name, by)
        if canonical(before[1]) != canonical(after[1]) and canonical(expected) != canonical(after[1]):
            fails.append(f'{key[0]}:{key[1]}: its entry changed, and it is not an item of this operation')
    changes = commit_changes(top, parent, sha)
    allowed = {f'{prefix}{coll}/{INDEX}' for coll in COLLECTIONS}
    if '--readme' in opts:
        readme = f'{prefix}archive/README.md'
        change = changes.get(readme)
        if change is not None and (change[0] != '000000' or change[1] != ITEM_MODE):
            fails.append(f'{readme}: not added as a regular file by the commit')
        allowed.add(readme)
    for key in keys:
        item_fails, paths = shape_item(ctx, prefix, key, old.get(key), new.get(key), changes, opts)
        fails += item_fails
        allowed |= paths
    for path in sorted(changes):
        if path not in allowed:
            fails.append(f'{path}: changed by the commit, and not a file of this operation')
        elif path.endswith(f'/{INDEX}') and changes[path][1] not in (ITEM_MODE, '000000'):
            fails.append(f'{path}: not a regular file')
    if fails:
        lines = fail_lines([('shape', f) for f in fails])
        raise Refused('\n'.join([f'{sha[:12]} is not that operation alone:', *lines]))
    print(f'shape: ok {sha[:12]} ({", ".join(f"{k}:{n}" for k, n in keys)})')
    return EXIT_OK


# ---------------------------------------------------------------------------------------------------------------------
# The merge driver


class Conflict(Exception):
    """An index merge that stops: a side that is no index, or a result its file shows failing check."""

    def __init__(self, lines):
        """Keeps one line per conflict."""
        super().__init__('\n'.join(lines))
        self.lines = lines


def canonical(value):
    """A JSON value as comparable text: keys sorted, types kept (1 is not true)."""
    return json.dumps(value, sort_keys=True, ensure_ascii=False)


def read_side(path, side):
    """The entries of one side of a merge, {(kind, name): entry}: an empty or missing file is an empty index (git
    gives an empty base when both sides added the file). Unreadable, not an index or a duplicated record: Conflict."""
    raw = read_raw(path)
    text = raw.decode('utf-8', 'replace') if raw is not None else ''
    if not text.strip():
        return {}
    try:
        data = json.loads(text)
    except ValueError as error:
        raise Conflict([f'{side}: not valid JSON ({error})']) from error
    if not isinstance(data, dict) or not isinstance(data.get('items'), list) or data.get('version') != VERSION:
        raise Conflict([f'{side}: not an index of the form {{"version": {VERSION}, "items": [...]}}'])
    records = {}
    for pos, item in enumerate(data['items']):
        if not isinstance(item, dict) or not isinstance(item.get('kind'), str) or not isinstance(item.get('name'), str):
            raise Conflict([f'{side}: item {pos} has no kind and name'])
        key = (item['kind'], item['name'])
        if key in records:
            raise Conflict([f'{side}: {label(item)} is there twice'])
        records[key] = item
    return records


MISSING = object()


def pick(base, ours, theirs):
    """The merge of one value of three: (True, value) when at most one side changed it or both changed it alike;
    (False, None) when the two sides changed it two ways. MISSING stands for an absent field or record."""
    if pick_same(ours, theirs):
        return True, ours
    if pick_same(ours, base):
        return True, theirs
    if pick_same(theirs, base):
        return True, ours
    return False, None


def pick_same(a, b):
    """True when two values (or MISSING) are equal."""
    if a is MISSING or b is MISSING:
        return a is b
    return canonical(a) == canonical(b)


def shown_value(value):
    """A value as a conflict line names it."""
    if value is MISSING:
        return '(none)'
    return value if isinstance(value, str) else canonical(value)


def merge_history(base, ours, theirs):
    """The history of a record both sides changed: the base, then the entries each side appended, ordered by their at
    (ours first at the same second), an entry both appended once; the status entries ours appended are left out when
    theirs appended its own (the same move made on both sides: one result, theirs'). None when a side did not keep
    the base history (its record is then theirs whole)."""
    base_list = base if isinstance(base, list) else []
    lists = {'ours': ours if isinstance(ours, list) else [], 'theirs': theirs if isinstance(theirs, list) else []}
    appended = {}
    for side, values in lists.items():
        if [canonical(v) for v in values[: len(base_list)]] != [canonical(v) for v in base_list]:
            return None
        appended[side] = values[len(base_list) :]
    if any(is_status(e) for e in appended['theirs']):
        appended['ours'] = [e for e in appended['ours'] if not is_status(e)]
    mine = [canonical(v) for v in appended['ours']]
    rest = list(appended['ours'])
    for entry in appended['theirs']:
        key = canonical(entry)
        if key in mine:
            mine.remove(key)
        else:
            rest.append(entry)
    order = sorted(range(len(rest)), key=lambda i: (str(rest[i].get('at')) if isinstance(rest[i], dict) else '', i))
    return base_list + [rest[i] for i in order]


def is_status(entry):
    """True for a history entry of a status change."""
    return isinstance(entry, dict) and entry.get('event') == 'status'


def merge_transition(base, ours, theirs):
    """The fields of a move (status, path, since, history) of a record both sides changed, as one unit: {field:
    value or MISSING}. The same move on both sides (the same status and path) is one result, theirs' since and status
    entry; None when the two sides moved it two ways, when both appended a status change but did not make the same
    move, or when a side rewrote the base history: the record is then theirs whole (merge_record)."""

    def unit(record):
        """The status fields of a record, MISSING for an absent one."""
        return {f: record.get(f, MISSING) for f in MOVED}

    units = {'base': unit(base), 'ours': unit(ours), 'theirs': unit(theirs)}
    if all(canonical_unit(units[s]) == canonical_unit(units['base']) for s in ('ours', 'theirs')):
        return units['base']
    status_fields = [f for f in MOVED if f != 'history']
    moved = {s: any(not pick_same(units[s][f], units['base'][f]) for f in status_fields) for s in ('ours', 'theirs')}
    alike = moved['ours'] and moved['theirs'] and all(pick_same(units['ours'][f], units['theirs'][f])
                                                      for f in ('status', 'path'))  # fmt: skip
    if moved['ours'] and moved['theirs'] and not alike:
        return None
    lists = [units[s]['history'] for s in ('base', 'ours', 'theirs')]
    appended = [h[len(lists[0]) if isinstance(lists[0], list) else 0 :] if isinstance(h, list) else [] for h in lists]
    if not alike and any(is_status(e) for e in appended[1]) and any(is_status(e) for e in appended[2]):
        return None
    history = merge_history(*lists)
    if history is None:
        return None
    source = units['theirs'] if alike or not moved['ours'] else units['ours']
    result = {f: source[f] for f in status_fields}
    absent = all(units[s]['history'] is MISSING for s in units)
    result['history'] = MISSING if absent else history
    return result


def canonical_unit(unit):
    """The status fields of a record as comparable text."""
    return canonical({f: ('\0missing' if v is MISSING else v) for f, v in unit.items()})


def merge_record(key, base, ours, theirs):
    """The merge of one record both sides changed, two ways, with no question: the move as one unit
    (merge_transition), every other field on its own; what the two sides changed two ways is theirs' (the commit
    merged in: in the flows, the base, developer, brought into the work branch: the state that entered first). A move
    made two ways keeps theirs' record whole. Returns (the record, the notes of what was resolved)."""
    name = f'{key[0]}:{key[1]}'
    base = base if base is not MISSING else {}
    unit = merge_transition(base, ours, theirs)
    if unit is None:
        statuses = [shown_value(r.get('status', MISSING)) for r in (base, ours, theirs)]
        note = (f'{name}: moved two ways ({statuses[0]} -> {statuses[1]} in ours, -> {statuses[2]} in theirs): theirs '
                'kept whole')  # fmt: skip
        if statuses[1] != statuses[2] and theirs.get('status') in SATISFIED:
            note += f', delivered by the other work ({statuses[2]})'
        return dict(theirs), [note]
    notes, result = [], {f: v for f, v in unit.items() if v is not MISSING}
    for field in sorted({*base, *ours, *theirs} - set(MOVED)):
        b, o, t = base.get(field, MISSING), ours.get(field, MISSING), theirs.get(field, MISSING)
        ok, value = pick(b, o, t)
        if not ok:
            value = t
            notes.append(f'{name}: field {field} changed two ways ({shown_value(b)} -> {shown_value(o)} in ours, -> '
                         f'{shown_value(t)} in theirs): theirs kept')  # fmt: skip
        if value is not MISSING:
            result[field] = value
    return result, notes


def merge_indexes(base, ours, theirs):
    """The merged entries of one index from its three states ({(kind, name): entry} each), with no question: what
    changed on one side only is applied, a change both made alike enters once, a record both changed is merged field
    by field (merge_record: theirs' where they differ); a record changed on one side and removed from this index on
    the other (deleted, or moved to another collection: archived, dropped) stays removed, as the other index of that
    collection holds it. The order of the items is no criterion: the result is written sorted. Returns (the items,
    the notes of what was resolved)."""
    notes, items = [], []
    for key in sorted({*base, *ours, *theirs}):
        b, o, t = (side.get(key, MISSING) for side in (base, ours, theirs))
        ok, value = pick(b, o, t)
        if ok:
            if value is not MISSING:
                items.append(value)
            continue
        if o is MISSING or t is MISSING:
            kept, gone = ('theirs', 'ours') if o is MISSING else ('ours', 'theirs')
            notes.append(f'{key[0]}:{key[1]}: changed in {kept} and removed from this index in {gone} (deleted, or '
                         'moved to another collection: archived or dropped): removed')  # fmt: skip
            continue
        record, said = merge_record(key, b, o, t)
        items.append(record)
        notes += said
    return items, notes


def merged_failures(schema, rel, items):
    """The failures of a merged index that its own file can show (the files and the other indexes are the full check's,
    after the merge): the schema, kind and name unique and every path once, the last status change an allowed
    transition. rel is the index's path in the repository (<data root>/<collection>/index.json)."""
    coll = os.path.basename(os.path.dirname(rel))
    if coll not in COLLECTIONS:
        return [('schema', f'{rel}: not the index of a collection ({", ".join(COLLECTIONS)})')]
    top = os.path.basename(os.path.dirname(os.path.dirname(rel))) or '.'
    ctx = Context(os.path.join(os.sep, 'merge', top), {}, '', schema)
    state = {
        c: {'file': '', 'raw': None, 'data': {'version': VERSION, 'items': []}, 'error': None} for c in COLLECTIONS
    }
    state[coll]['data'] = json.loads(dump(items))
    fails = schema_failures(ctx, state)
    listed = [(coll, i) for i in items_of(state[coll]) if is_entry(i)]
    keys, paths = {}, {}
    for _c, item in listed:
        keys[(item['kind'], item['name'])] = keys.get((item['kind'], item['name']), 0) + 1
        if isinstance(item.get('path'), str):
            paths.setdefault(item['path'], []).append(label(item))
    fails += [('unique', f'{k}:{n} is there {c} times') for (k, n), c in sorted(keys.items()) if c > 1]
    fails += [('unique', f'{p} is the path of {", ".join(o)}') for p, o in sorted(paths.items()) if len(o) > 1]
    fails += transition_failures(listed)
    return fails


def merge_driver(argv, schema_file=SCHEMA_FILE):
    """git's merge driver of an index: merge-driver <base> <ours> <theirs> <path> (%O %A %B %P). Resolves every
    difference of the two sides with no question (merge_indexes), writes the merged index into <ours>, names on stderr
    each record it resolved, and returns 0. Only a side that is no index, or a result its file shows failing check (a
    side that was itself invalid), stops it: <ours> left as it was, each failure on stderr, 1 (git marks the path
    conflicted)."""
    if len(argv) != 4:
        raise Usage('merge-driver <base> <ours> <theirs> <path> (git gives %O %A %B %P)')
    base_file, ours_file, theirs_file, rel = argv
    rel = rel.replace(os.sep, '/')
    try:
        sides = [read_side(f, s) for f, s in ((base_file, 'base'), (ours_file, 'ours'), (theirs_file, 'theirs'))]
        items, notes = merge_indexes(*sides)
        fails = merged_failures(load_schema(schema_file), rel, items)
        if fails:
            raise Conflict(['the merged index would fail check:', *fail_lines(fails)])
    except (Conflict, Refused) as error:
        lines = error.lines if isinstance(error, Conflict) else [str(error)]
        print(f'index merge: {rel}: STOPPED, a side is not a valid index:', file=sys.stderr)
        for text in lines:
            print(f'  {text}', file=sys.stderr)
        print(f'  ours (HEAD) is left as it was in {rel}; theirs is the commit merged in. Fix the invalid side with '
              'scripts/index.py check, then merge again.', file=sys.stderr)  # fmt: skip
        return EXIT_FAILED
    if notes:
        print(f'index merge: {rel}: resolved with no question (theirs is the commit merged in):', file=sys.stderr)
        for text in notes:
            print(f'  {text}', file=sys.stderr)
    text = dump(items).encode('utf-8')
    with open(ours_file, 'wb') as handle:
        handle.write(text)
    return EXIT_OK


# ---------------------------------------------------------------------------------------------------------------------
# Command line

# Per command: its options (name -> takes a value) and its number of arguments (least, most or None).
COMMANDS = {
    'list': ({'--status': True, '--kind': True, '--group': True, '--archive': False, '--json': False}, 0, 0),
    'show': ({'--json': False}, 1, 1),
    'find': ({'--archive': False}, 1, None),
    'next': ({'--all': False, '--json': False}, 0, 1),
    'add': ({'--file': True}, 2, None),
    'set': ({'--step': True}, 2, None),
    'move': ({'--request': True, '--repair': False, '--reason': True, '--start-anyway': False}, 2, 2),
    'steps-reset': ({'--at': True}, 1, 1),
    'repairs': ({'--json': False}, 0, 0),
    'drop': ({'--reason': True, '--by': True}, 1, 1),
    'archive': ({'--plans': False, '--requests': False, '--days': True}, 0, 0),
    'history': ({'--git': False}, 1, 1),
    'progress': ({'--json': False}, 1, 1),
    'eligible': ({}, 1, 1),
    'steps-left': ({'--json': False}, 1, 1),
    'check': ({}, 0, 0),
    'shape': (
        {
            '--to': True,
            '--add': False,
            '--set': True,
            '--edited': False,
            '--readme': False,
            '--step': True,
            '--steps': False,
            '--reset': False,
            '--repair': False,
        },
        2,
        None,
    ),
    'reached': ({'--at': True, '--workspace': True, '--json': False}, 1, 1),
    'status': (
        {
            '--doing': False,
            '--open': False,
            '--done': False,
            '--archive': True,
            '--json': False,
            '--works': True,
            '--language': True,
        },
        0,
        0,
    ),
}
# What a value is, for the refusal of an option given with none.
VALUE_OF = {
    ('status', '--archive'): 'the days, a whole number: the whole archive is never listed',
    ('status', '--works'): 'a JSON list of {"work", "request", "clones"}',
    ('status', '--language'): 'the Claude Code setting language, as the wrapper reads it',
}
HANDLERS = {
    'list': cmd_list,
    'show': cmd_show,
    'find': cmd_find,
    'next': cmd_next,
    'add': cmd_add,
    'set': cmd_set,
    'move': cmd_move,
    'steps-reset': cmd_steps_reset,
    'repairs': cmd_repairs,
    'drop': cmd_drop,
    'archive': cmd_archive,
    'history': cmd_history,
    'progress': cmd_progress,
    'eligible': cmd_eligible,
    'steps-left': cmd_steps_left,
    'check': cmd_check,
    'shape': cmd_shape,
    'reached': cmd_reached,
    'status': cmd_status,
}


def parse_command(command, tokens):
    """(options, arguments) of a command; -- ends the options."""
    if command not in COMMANDS:
        raise Usage(f'unknown command: {command}')
    spec, least, most = COMMANDS[command]
    opts, args = {}, []
    pos = 0
    while pos < len(tokens):
        token = tokens[pos]
        pos += 1
        if token == '--':
            args += tokens[pos:]
            break
        if token.startswith('--'):
            option, sep, value = token.partition('=')
            if option not in spec:
                raise Usage(f'{command}: unknown option {option}')
            if option in opts:
                raise Usage(f'{command}: {option} given twice')
            if spec[option] and not sep:
                if pos >= len(tokens):
                    raise Usage(f'{command}: {option} needs {VALUE_OF.get((command, option), "a value")}')
                value = tokens[pos]
                pos += 1
            elif not spec[option] and sep:
                raise Usage(f'{command}: {option} takes no value')
            opts[option] = value
        else:
            args.append(token)
    if len(args) < least or (most is not None and len(args) > most):
        raise Usage(f'{command}: wrong number of arguments (python3 -I -B scripts/index.py --help)')
    return opts, args


def clock():
    """Now in UTC, YYYY-MM-DDTHH:MM:SSZ, from AIWP_INDEX_NOW when it is set."""
    given = os.environ.get('AIWP_INDEX_NOW')
    if given is None:
        return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    if not NOW_RE.fullmatch(given):
        raise Usage(f'AIWP_INDEX_NOW must be YYYY-MM-DDTHH:MM:SSZ, got {given!r}')
    return given


def parse_global(argv):
    """(root, aliases, self repo, names of the status views, rest) of the options before the command."""
    root, aliases, own, names = None, {}, None, {}
    pos = 0
    options = (
        '--root',
        '--group-alias',
        '--self-repo',
        '--run-command',
        '--plan-command',
        '--works-source',
        '--close-command',
        '--index-command',
    )
    while pos < len(argv) and argv[pos] in options:
        if pos + 1 >= len(argv):
            raise Usage(f'{argv[pos]} needs a value')
        option, value = argv[pos], argv[pos + 1]
        pos += 2
        if option == '--root':
            if root is not None:
                raise Usage('--root given twice')
            root = value
            continue
        if option == '--self-repo':
            if own is not None:
                raise Usage('--self-repo given twice')
            parts = value.split('/')
            if not NAME_RE.fullmatch(parts[-1]) or any(p in ('', '.', '..') for p in parts):
                raise Usage(f'--self-repo needs the name repos records, got {value!r}')
            own = value
            continue
        if option in ('--run-command', '--plan-command', '--works-source', '--close-command', '--index-command'):
            key, rule = {
                '--run-command': ('run', RUN_COMMAND_RE),
                '--plan-command': ('plan', RUN_COMMAND_RE),
                '--works-source': ('works', WORKS_SOURCE_RE),
                '--close-command': ('close', WORKS_SOURCE_RE),
                '--index-command': ('index', WORKS_SOURCE_RE),
            }[option]
            if key in names:
                raise Usage(f'{option} given twice')
            if not rule.fullmatch(value):
                what = (
                    'a /command' if rule is RUN_COMMAND_RE else 'a short label' if key == 'works' else 'a short command'
                )
                raise Usage(f'{option}: {value!r} is not {what}')
            names[key] = value
            continue
        source, sep, target = value.partition('=')
        if not sep or not source or not target:
            raise Usage(f'--group-alias needs <from>=<to>, got {value!r}')
        aliases[source] = target
    if root is None:
        raise Usage('--root <data root> is required')
    if not os.path.isdir(root):
        raise Usage(f'--root {root}: not a folder')
    return root, aliases, own, names, argv[pos:]


def main(argv=None, schema_file=SCHEMA_FILE):
    """Runs one command; returns the exit code."""
    argv = sys.argv[1:] if argv is None else list(argv)
    if not argv:
        print(__doc__, file=sys.stderr)
        return EXIT_USAGE
    if argv[0] in ('--help', '-h') or '--help' in argv or '-h' in argv:
        print(__doc__)
        return EXIT_OK
    try:
        if argv[0] == 'merge-driver':
            return merge_driver(argv[1:], schema_file)
        root, aliases, own, names, rest = parse_global(argv)
        if not rest:
            raise Usage('a command is required (python3 -I -B scripts/index.py --help)')
        if rest[0] == 'merge-driver':
            # Only git runs it, with no data root: the wrappers that pass --root never reach it.
            raise Usage('merge-driver takes no --root: git runs it (python3 -I -B scripts/index.py --help)')
        opts, args = parse_command(rest[0], rest[1:])
        ctx = Context(root, aliases, clock(), load_schema(schema_file), own, names)
        return HANDLERS[rest[0]](ctx, opts, args)
    except Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return EXIT_USAGE
    except Refused as error:
        print(f'refused: {error}', file=sys.stderr)
        return EXIT_FAILED
    except OSError as error:
        print(f'error: {error}', file=sys.stderr)
        return EXIT_FAILED


if __name__ == '__main__':
    sys.exit(main())
