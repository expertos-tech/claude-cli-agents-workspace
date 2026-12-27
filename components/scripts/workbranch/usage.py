"""The usage of the entry, ./workbranch.py: HELP, the text its --help prints, byte for byte.

Used alone, with the folder above ./workbranch/ on sys.path; nothing runs on import:

    from workbranch.usage import HELP

    print(HELP, end='')
"""

HELP = """workbranch.py: a work branch, a branch of a repository checked out at a path, on the layout a profile gives.

Usage:
  workbranch.py --profile <file> [--session <id>] [--dry-run] <command> [<arguments>]

Commands:
  open <type>/<slug> [--work <name>] [--repo <path> | --repos <file>] [--resume]
       [--request <name> [--start-anyway | --new <draft>]] [--local-start]
                    a new work branch path <works>/<work>/<repository name> (the work name: the slug by default,
                    or as the profile's work_name says: the slug, or <yyyy-mm-dd>-<slug> on the local date),
                    cloned from the root (profile repository "root") or from --repo (repository "given"); --resume
                    goes on from the branch the remote has; --request links the work to its request, started first
                    when it is in to do ("Moves of the index" below; --start-anyway: the person's decision for one
                    held only by its order or its concurrency; --new <draft>: a request born in progress, from a
                    draft under requests/ beside the works folder (.work/requests/ when the works are .work/clones),
                    any other place refused before anything is created; a data root that is no git repository:
                    refused before any path opens); the
                    repository name: its folder's, or, with the profile's bases, its path under the first base
                    folder holding it, each "/" written "--" (the root: the root's folder name); --repos: a JSON
                    list of repositories, one path each in the same work, every one checked before any is created;
                    a repository given by a symbolic link of a base folder is named by the link's place there;
                    a path that exists and records that branch is reopened ("path: <path> (already open)"), found by
                    the repository it records as its source, whatever its folder name: hooks,
                    index merge driver, session, language and request recorded again, nothing pushed; with no
                    --work, the work is the one holding a path on that branch;
                    a repository with no remote of the profile's name is its own remote (an attention line): the
                    branch is pushed to it, and close judges the merge on its local base. --local-start: when the
                    remote cannot be fetched, the branch starts from the local base, never for a type that starts
                    from another permanent branch than the default base, or from a version; a base the remote does
                    not have: refused, "<remote> has no <base>, the base of <branch>: create <base> there first,
                    or choose a branch of another type; nothing was created", unless the git flow, asked again on what
                    the remote has, names another one there; a reopen with no --session keeps the
                    session recorded
  open <branch> --by flow --fix <work of the fix> [--carry <sha>] [--resume] [--repo <path>]
                    the path of a way down, a branch only the git flow creates (its check-create --by flow accepts it,
                    --by open refuses it; with merge_refused, a type it names only as "down"; any other branch: exit
                    2, "only the way down of a fix opens with --by flow: ..."): <works>/<fix>-to-<lower>/<repository
                    name>, <lower> the base the git flow gives the branch; the record keeps fix=<work of the fix> and
                    the session; pushed at open; --carry: merge --no-ff --no-commit <sha> started in the path, each
                    file in conflict printed "conflict: <file>", exit 0, the merge left for the session to finish
                    (status: "a merge not committed"); --resume goes on from the branch the remote holds; a path
                    that exists on the branch is reopened (the merge of --carry not started)
  open --release <target> --at <sha> [--work <name>] [--repo <path>] [--set <key>=<value>...]
                    a release path, a checkout where a session completes a version commit: <works>/<work>/<repository
                    name> (the work: release-<target> by default), HEAD detached at <sha> (a commit a branch of the
                    remote holds), no local branch; <target> a permanent branch of the git flow; the record keeps
                    base=<target>, flow=<target>, kind=release and each --set (a key of the profile's record_keys:
                    the tags, the candidate number); a commit goes on the detached HEAD and pushes nothing, a push from
                    it in a session is refused ("a release path pushes nothing: its publication does"); a work that
                    exists: refused, "<work> is open already: publish it or discard it"; status prints "<path>
                    flow=<target> tag=<tags> head=<sha> uncommitted=<n> in-<base>=yes|no"; close checks only that HEAD
                    is in <remote>/<base>, else "<name>: its version commit is not in <remote>/<base>", and deletes
                    nothing on the remote
  status [<work>] [--json]
                    each work (or the one given), each of its paths: its branch, base, commits, owner=<session or none>,
                    "a merge not committed: <sha12>" when one is, "held: <sha12>" when its record holds a held commit
                    (held), then the work's request=<file> (" (missing)": the file is neither in the data root of the
                    root nor, with a data root kept in the work repository, in the one of the work's path that holds
                    it); with none, the requests in doing that no work records; a folder of the works that is no work
                    branch path: "<relative path>  not a work branch path", and status goes on; a path whose record lost
                    its base: "base=?", with ? for what depends on it; a work given that is not there: "no work <work>";
                    exit 0 but a usage error. --json: one JSON list, an object per path (work, path, branch, base,
                    ahead, not_pushed, uncommitted, in_base, session, request, detached, and merging, the sha of a merge
                    not committed, only when one is; held, the held commit, only when the record holds one); the point
                    status is not run, the other lines go to stderr
  stop-check        a Claude Code Stop hook: reads its JSON on stdin (stop_hook_active, session_id); the session's
                    own paths with commits not on the remote: {"decision": "block", "reason": ...}; the paths with no
                    owner and such commits: {"systemMessage": ...} (both: one object); stop_hook_active true:
                    nothing; no fetch (a detached HEAD counts); always exit 0
  run <work>[/<path name>] [--level <n>|production] [--class <k>] -- <command...>
                    runs the command in the work's path (a work of several paths: the one named) through the
                    execution record when the judge of place says it stays there and reaches nothing remote; denied
                    in the wrong place; refused, with the recorded command for the caller's permission system, when
                    it reaches a remote, cannot be told, or deletes the .git of the path (rm -rf ., find . -delete);
                    --level: a whole number of 1 or more, or production,
                    given to the execution record as it is; a git merge that brings an index the index check refuses:
                    exit 1 with the check's own lines, the merge standing; with a data root kept in the work
                    repository, a git merge that stops is completed when it has a message (-m <message>, -m<message>,
                    a group of short flags ending in m, --message <message>, --message=<message>) and stops only on
                    the files of indexed items (as step start completes one: "Moves of the index"), committed with
                    that message, one line "resolved: <kind>:<name> kept as <what was merged in, its remote taken
                    off> has it: <path>" ("as this branch has it", "as the merge left it") per item, exit 0; one it
                    cannot complete stays stopped, the reason on stderr ("the merge in <path> stays stopped: paths
                    left unmerged that are no file of an item of a merged index:" and a line per path), git's exit;
                    with no message: "attention: the merge stopped; with -m <message> the conflicts of the files of
                    the index are completed by the command, else resolve them by hand", git's exit
  push <work>[/<path name>]
                    pushes the work branch of each path, or of the one named alone, never forced, after the checks
                    of what may not leave; the secret scan runs once: in the path's pre-push hook when git runs it as
                    open wrote it, else here; a refusal ends "NOT pushed: <branch> stays only in this path; run:
                    <command> push <work>/<path name>"; a path the work does not hold: refused naming its paths,
                    nothing pushed
  leave <work or path> <sha> --not <ref>...
                    the checks of what may not leave (local env files, the secret scan) on the commits of <sha> not
                    in the refs given, with no remote read (the gate's check of a range at a merge): <work> (a work
                    of several paths: <work>/<path name>) with its record's checks and scanner, as its push; or the
                    absolute path of a repository, with the profile's checks and scanner when it is no work branch
                    path; exit 0 nothing found ("clean: ..."), 1 something found, a scan that did not run, or a sha
                    or ref that names no commit
  close <work>      removes the work when no path would lose anything, and deletes its merged branches on the remote
                    under a lease on the tip judged merged, each with its tracking ref in the repository the path was
                    cloned from; with the profile's work_files, any other entry of the work folder (no path, not its
                    .request, matching none of them) is a loss too: "<name>: not a work branch path"; after
                    "closed:", an attention line when its request is still in doing; close and discard of a work
                    folder that holds no path: removed, exit 0, when it holds nothing but the component's own files,
                    else refused naming each other entry; a link in its place is never followed; a branch still at
                    the commit recorded by held, the held commit in its base: in its base, its commits up to there
                    as on the remote (its remote branch may be gone); a branch that moved since, or a held commit the
                    base does not hold: held is ignored
  held <work>[/<path name>] <sha>
                    records in the path's record the commit of its base that holds its branch's change through
                    another commit, as a squash merge does (held=<sha>), and the commit the branch is at now
                    (held-tip=<sha>), then "held: <path> <sha12>"; <sha> names no commit of the repository: exit 2;
                    a release path: refused; the sha is read as the path knows it, with no fetch
  discard <work>    removes the work whatever it holds, its request put back (with a data root kept in the work
                    repository, by a commit of its branch, pushed first; when <remote>/<base> of its path, as last
                    fetched, holds the request in progress, a start made there before the moves went into the
                    branches: "attention: request:<name> is in <doing> on <remote>/<base> (started there before the
                    moves went into the branches): <base> keeps it in <doing> until a branch holding its put back
                    enters it by the merge"); the branches stay on the remote; what
                    it loses is printed ("lost: ..."); a request that cannot go back (its file in doing while the
                    index says another status, a file of its name in to do already): refused, nothing deleted
  start-over <work> deletes the branch of each path on its remote, under a lease on the sha the path pushed
                    last (refused, nothing deleted, when any remote holds another sha or cannot be read), then
                    removes the work; its request stays in doing, and the next open is printed
  start <name> [--branch <type>/<slug>] [--start-anyway]
                    a data root in a repository of its own only (one kept in the work repository: exit 2, naming open
                    --request): the transition commit that moves a request to doing (--start-anyway: the person's
                    decision for a request held only by its order or its concurrency); --branch: the branch it will
                    run on, checked first as open checks a new branch (the git flow's check-create, then the profile's
                    branch_types, a list the word before the first "/" of the branch must be in: refused, nothing
                    moved), the body line "- in progress on the branch <branch>"; then "request: <file> (in
                    progress); next: <command> open <branch> --request <name>" (<command>: the profile's command,
                    default workbranch.py; <type>/<slug> with no --branch)
  repair <name> --reason <text> [--work <work>]
                    the transition commit "chore(requests): repair <name>", its body "- reason: <text>", that moves
                    a request in the delivered status with a step not done back to the in-progress status (the
                    index program's move --repair), checked by its shape --repair; refused, nothing committed, for
                    a request in another status, every step done, a blank reason, or a check of a transition commit
                    that fails, all read on the remote's copy of the data root; then "next <unit> of
                    request:<name>: <id> (<status>)", the first step not done, <unit> the profile's steps unit ("step"
                    with none; a dry-run names the steps of the remote's copy)
  merged <work>[/<path name>] [--request <name>] [--sha <sha>]
                    records the merge of the work's request (--request: a request in to do, in progress or delivered
                    that the work does not link) at the commit the merge judged (--sha, default HEAD): a commit in
                    its own branch (data root inside the work repository, through the index program of the path's own
                    copy) or a transition commit (data root in a repository of its own, its body "- <repository> at
                    <sha12>, the commit the merge judges"; --sha there must be in <remote>/<base> of the path or of
                    its source, or the source's local <base>), its body naming the work ("- work: <works folder
                    relative to the root>/<work>"); refused, nothing changed: a work with no path, a
                    branch whose flow type the profile's merge_refused names (a fix of a permanent branch, a way
                    down, a release path), a request with a step not done (naming the next step); then, the base
                    (<remote>/<base> of the path, fetched first: one that cannot be fetched refuses, "could not fetch
                    <remote> in <path>; nothing was changed"; a data root of its own: its branch) holding the request
                    delivered or after (data root in the work repository: archived too) with no merged commit there
                    naming this work (a merged commit with no "- work:" line counts as this work's):
                    "request:<name> was delivered by the other work (<status> on <base>[ of <data root>/]): nothing
                    committed; its file and entry stay as <base> has them", exit 0
                    start and merged, with a data root in a repository of its own: a request written by hand and not
                    committed, or, in a start, the edit of the file of a request the branch has, is scanned for
                    secrets and committed alone first ("chore(requests): add <name>"), then the transition, both in
                    one push or neither (the add holds the file and that entry alone, whatever else the index.json
                    on disk holds); in a merged that edit goes in the commit of the move, but for a request in to do,
                    whose file edited is committed alone first, "chore(requests): add <name>" (its body "- written by
                    merged for <works folder>/<work>/<path name>"), both in one push or neither; on a branch with no
                    index
                    yet, the index.json on disk is its first one, made by that add; a request whose entry the branch
                    has and whose file is not tracked: refused
                    every transition commit (the steps' too), with a data root in a repository of its own whose
                    remote it has: "Moves of the index" below
  step start <work> [--request <name>]
                    the next step of a request with several steps: each path clean, its base merged when it has
                    something new (a merge stopped only on the files of indexed items completed, "Moves of the
                    index", one "resolved: ..." line per item; exit 3 on another conflict, nothing recorded), then the
                    step recorded doing with its base
  step done <work> [--request <name>] [--at <path name>=<sha>,...]
                    the step in doing recorded done, with the sha of each path (HEAD, or the --at sha, which a work of
                    one path takes with no name); each path clean, its commits not on the remote pushed first
  step range <work>[/<path name>] [--request <name>] [--json]
                    the commits the review of the step covers, the remote fetched first: review, resolution or
                    skip, then a summary
  index [--work <work>] <arguments...>
                    runs the index program on the data root (with --work, the one inside that work's path); its
                    status is given --works <json> (each work linking a request, through the session_names program)
                    and --language <value> (from the profile's language settings file) when the call gives none; next,
                    eligible and status fetch the remote of the data root first (a data root in the work repository:
                    --prune, saying nothing when it fails; one of its own: every branch into its tracking refs, no
                    tag, "attention: the remote of <data root>/ could not be fetched: the work in progress is read
                    from its refs as they are" when it fails); with a
                    data root in a repository of its own (one with a commit), the three that change the steps of a
                    request, set request:<name> --step <id> <field>=<value>..., set request:<name> steps=<json> and
                    steps-reset request:<name> [--keep <id>...], are each one transition commit, pushed when it has a
                    remote: "chore(requests): step <id> of <name>" (its body the fields), "... steps of <name>", "...
                    reset steps of <name>"; made from what HEAD holds, so a change waiting there stays on disk, not
                    committed; nothing changed: no commit; a bare <name> is request:<name>. steps=<json> takes with it
                    the request's file as it is on disk, scanned for secrets first, and is committed only for a
                    request in progress: in any other status the index program changes the disk alone
  drop [request:|plan:]<name> [--reason <text>] [--substitute <name> | --by <name>] [--work <work>]
                    the transition commit that moves a request in to do, or a plan in its first status, to the status
                    of a drop, through the index program's drop: "chore(requests): drop <name>" ("chore(plans): drop
                    <name>" for a plan), its body the reason and the substitute when given (an empty or blank reason
                    is none), both kept in the history entry of the move (reason, by); a drop into the archive writes
                    its README when there is none; the lines the index program prints (who references the item) are
                    printed, with --dry-run too; a request a work records is refused
  archive [--plans | --requests] [--days <n>] [--work <work>]
                    the transition commit that moves to the archive every request in a final status of the profile
                    (its last released status, dropped) and every plan in promoted or dropped (--plans, --requests:
                    those only; --days: only those older than <n> days in their status), through the index program's
                    archive: "chore(archive): archive <n> requests and <m> plans", its body listing each item; a
                    README written in a collection of the archive that has none (the bytes of the file the profile's
                    archive_readme names, else the component's text; one that cannot be read: exit 2, for drop too);
                    the lines the index program prints are printed, with --dry-run too; nothing to archive: "nothing
                    to archive", exit 0, no commit
  release <status> --at <repository>=<sha>[,...] [--stage <path>] [--check <commit>]
                    the moves of the requests a publication reached: the requests in the status before <status> (one
                    of the profile's released statuses) whose recorded commits every repository named holds (the
                    index program's reached), moved to <status>; each other one "request:<name> stays: <why>". A data
                    root in a repository of its own: one transition commit "chore(requests): promote <n> requests to
                    <status>", its body "- request:<name> <from> -> <status>" each, pushed; with a remote, the commits
                    of the checkout on its branch that the remote lacks are taken first when they change only the
                    files of requests in the statuses the release moves from (delivered, and those before <status>):
                    "with the commits of the checkout of <data root>/ on the files it moves: <n> (git -C <path> log
                    <from>..<to>)", a fast-forward or a merge "Merge the commits of the checkout of <data root>/ into
                    <branch>: the request files the move takes", pushed with the move; one that does not merge
                    refuses, "the commits of the checkout of <data root>/ on the files this move takes do not merge
                    with <branch>: nothing moved". A data root inside the
                    work repository: --stage <path>, a checkout
                    of it (a release path), where the moves are written and staged for the version commit, nothing
                    else written. Nothing reached: exit 3, nothing moved. --check <commit>: moves nothing; refused
                    (exit 1) when the commit changes in its data root anything but exactly those moves, judged on its
                    parent (the index program's shape --root-only), in the --stage path when given
  record <work> [<key>[=<value>]...]
                    prints the record of the work's branch (every key, or the keys named), or sets a key (key=value;
                    key= removes it): only the record's own keys and the profile's record_keys
  language <work>   carries the "language" setting of the profile's settings file into each path of the work
  hook <name> <path> [<git arguments>...]
                    the git hooks of a work branch path call this; never run by hand

Options:
  --profile <file>  the layout and the programs (a JSON file; ./docs/guide/workbranch.md "The profile")
  --session <id>    the session that runs it (none: a terminal); its commits carry the agent marker, unless the
                    profile's agent_env names the variable that says an agent runs it
  --dry-run         runs every check it can and prints what it would do: no file, commit, push or ref changed
  --help            this text

A request (start, repair, open --request, merged --request, drop, drop --substitute | --by) is given as <name>,
<name>.md, request:<name> or request:<name>.md, all the same request; drop also takes plan:<name> (or plan:<name>.md).
start and open --request also take the path of the request's file (absolute, or relative to the current folder) in
the to do or doing folder of the data root, where the index configuration places it; a request the index holds in
another status than that folder: exit 1, "request:<name> is <status> (<path>), not in <folder>/; nothing was created".
Anything else (another kind, a name that is no file name, .md before another suffix, another folder): exit 2.

A data root in a repository of its own whose branch holds commits a person made and did not push: no transition pushes
them; with a remote, it is made on the remote's branch alone and the checkout stays as it was ("Moves of the index").

Programs (the profile's "programs"): git_flow, guard_bash, run_record, index_py and session_names are each a path (a
Python file; session_names any program) or a list, the argv it is started with, this program's arguments added after
it (guard_bash is loaded, not started: the words after its file are its sys.argv while it loads); index_driver_lib is a
path. In every argv of the profile (those lists, "scanner", "points", the program of "locks", "index_args") {root} is
the profile's root and {profile} the absolute path of the profile file, anywhere in a word; the first word is a path
relative to root when it holds a slash, else a name on the PATH; the others are given as they are. An empty list, a
word that is no text or a listed program that does not exist: exit 2, naming the field.

Moves of the index:
  a data root kept in the work repository (data_root in "work"): every move is a commit of a work branch, never of
                    the root or its base branch: the start (open --request, the first commit of a new branch, its
                    checks made on the remote's base, fetched (--prune), before anything is created, with the
                    in-progress view (the branch opened left out): not committed yet, not on the remote's base, not
                    ready, not eligible, in progress on another work branch (the index program's refusal of the move,
                    which names it), held by a notWith in progress there; a refusal names every reason and creates
                    nothing; a request in progress on the remote's base already: no start) and the birth (open --request
                    --new, "chore(requests): add <name>"), the put back (discard, before the folder goes), drop, archive
                    and repair (each in the work of --work, else in a work of its own, docs/drop-<name>,
                    chore/archive-<yyyy-mm-dd> or fix/repair-<name>, opened for it and removed again when it commits
                    nothing; index move <name> <doing> --repair --reason <text> is that repair) and merged (in the
                    work's branch; a request the base holds delivered by another work: "delivered by the other work",
                    nothing committed); each checked by the index program's shape before HEAD moves, pushed after its
                    secret scan; a file of the move with changes not committed in the path of a drop, an archive, a
                    repair or a put back refuses, naming it: "the clone <path> has changes not committed in what the
                    commit would hold (<status lines, ";" between them>): commit or restore them, then drop again"
                    (archive again, the repair again, discard again). The index
                    program runs where the remote's branches are known (index next, eligible and status fetch the
                    remote first; the checks of a start run on a copy that keeps the remote's branches as the root
                    knows them, and the start in the new clone), so its in-progress view counts a request a work
                    branch of the remote holds in progress as in progress; step start, and run of a git merge with a
                    message, complete a merge stopped only on the files of indexed items of collections whose
                    index.json the index merge driver merges, decided by the index paths: an item its index puts at
                    different paths on the two sides is kept where the merged index names it, from the side merged
                    in when that is its path there, from the branch when that is its path here, else from what the
                    merge left there, its other copies removed; one both sides hold at the same path (a content
                    conflict of its text) stays for a person
  a data root in a repository of its own with its remote (data_root "own"): every transition (start, put back,
                    repair, drop, archive, merged, the steps and set steps=, start over, a release) is made in a
                    temporary clone of that remote, on its branch as the remote holds it, and pushed from it, each
                    commit scanned for secrets first (the profile's scanner); the checkout must be on that branch.
                    Nothing of the checkout goes into it but a request written or edited by hand that the move
                    carries (its file and its entry alone: "chore(requests): add <name>" first): never a commit of
                    the checkout's branch the remote lacks, never another session's change not committed (an
                    index.json included), which never stops a transition either. Then the checkout is
                    fast-forwarded, saying nothing, when nothing in it is uncommitted (its own copies of what was
                    pushed set aside first); else it stays, HEAD and files, one attention line: "attention: the
                    checkout of <path> holds commits its remote lacks: it stays as it was, HEAD and files (git -C
                    <path> log <remote>/<branch>..HEAD)", or "... could not fast-forward to the pushed commit
                    (changes not committed in <files>): it stays as it was, HEAD and files; git -C <path> merge
                    --ff-only <remote>/<branch> once it has nothing uncommitted". A remote that cannot be fetched
                    refuses, nothing changed; a refused push undoes everything, exit 1, what a drop or an archive
                    made before still said (open --request: the paths of the work stay open). open --request checks
                    the start before any path opens (the remote fetched with --prune), on a copy of the remote's
                    branch that keeps the in-progress view (a request a work branch of the remote holds in progress,
                    or a notWith in progress there):
                    "request:<name> was not started, nothing was created", each reason, among them "request:<name>
                    starts only with the person's decision: <reasons>; the caller asks it (open <branch> --request
                    <name> --start-anyway)"; with --new, the draft passes the secret scan first, as the file it
                    becomes ("<draft> holds a secret (the scan above): take it out, then run it again; nothing was
                    created", or "the secret scan of <draft> did not run (<why>): ...; nothing was created"); without
                    --new, an index of its requests with a change not committed in the data root here that cannot be
                    read refuses first: "<data root>/<requests>/index.json cannot be read (<why>; <command>
                    index check); nothing was created"; then, for one in to do, what was written of it by hand and
                    not committed is checked before any path opens as its start checks it (a path git ignores, the
                    secret scan of each: "request:<name> was not started, nothing was created", each reason), and its
                    file in progress here already refuses ("<data root>/<file> exists: that request is in progress
                    (the caller resumes it or starts it over); nothing was created"). A start another session made
                    meanwhile is refused; a
                    request the checkout holds only in a commit its remote lacks is refused (start, open --request,
                    merged): "request:<name> is in the checkout of <path> only, not
                    on <remote>/<branch> (a commit not pushed): push it first (...), then run it again". With no
                    remote: the commit is made from what HEAD holds, on the checkout's branch, not pushed; another
                    session's change not committed never stops it and stays on top of it: an index.json merged by the
                    index program's merge-driver, one line "<path> kept its change not committed (another session's?),
                    on top of the moves"; the file of an item the commit moves goes with its edit; one it changes
                    otherwise is left as it was, one attention line

Points (the profile's "points", each an argv, run once per work from its folder, stdin closed, with
<work> <path> <branch> [<path> <branch>...]):
  after_open        after open has opened (or reopened) and recorded every path, right before open prints its
                    last line (given --resume and --request <name> first when they apply; a reopen is no resume); a
                    non-zero exit is an attention line, the open stands
  before_close      after the checks of close, discard or start-over, before the folder is removed; a non-zero exit
                    is an attention line, the folder goes anyway
  status            under the lines of each work in status; its stdout printed once

Exit codes:
  0  done (run: the command's own exit code; stop-check: always; leave: nothing found)
  1  refused: a check failed, the wrong place, what may not leave, something would be lost, a data root that is no
     git repository
  2  a usage or profile error (merged of a work that records no request, with no --request, included)
  3  step start: a conflict to resolve in a path (resolve it, commit, run step start again); release: no request
     reached, nothing moved

Examples:
  workbranch.py --profile flow.json open feat/invoice-total --request invoice-total
  workbranch.py --profile flow.json --session s-1 run invoice-total -- npm test
  workbranch.py --profile flow.json open feat/invoice-total --repos repos.json
  workbranch.py --profile flow.json open fix-qa-0123456789ab/rate --by flow --fix rate --carry 0123456789ab
  workbranch.py --profile flow.json run invoice-total/acme--billing-api -- npm test
  workbranch.py --profile flow.json open --release qa --at 0123456789ab --set tags=v1.2.0-rc.1 --set candidate=1
  workbranch.py --profile flow.json --dry-run close invoice-total
  workbranch.py --profile flow.json held invoice-total 0123456789ab
  workbranch.py --profile flow.json leave invoice-total HEAD --not origin/developer
  workbranch.py --profile flow.json record invoice-total start base
  workbranch.py --profile flow.json repair invoice-total --reason "step2 was never done"
  workbranch.py --profile flow.json status --json
  echo '{"session_id": "s-1"}' | workbranch.py --profile flow.json stop-check
  workbranch.py --profile flow.json step start invoice-total
  workbranch.py --profile flow.json step range invoice-total --json
  workbranch.py --profile flow.json release qa --at billing-api=<sha> --stage ./release
"""
