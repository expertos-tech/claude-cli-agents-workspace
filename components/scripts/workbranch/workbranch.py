#!/usr/bin/env python3
"""The command line of the work branch component: open, status, run, push, leave, close, held, discard, start over,
start, repair, merged, index, drop, archive, release, language, the stop check of a session and the git hooks of a work
branch path, on the layout a profile gives.

Every place and program comes from the profile given (--profile, a JSON file) and from the arguments, never from the
caller's name, the current folder or the environment (but for a variable the profile itself names: agent_env, locks):
callers differ only by the profile they pass. From its own folder it finds only its own code: the workbranch
package beside it. Its full usage is HELP below (--help).
"""

import argparse
import contextlib
import datetime
import fnmatch
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.realpath(__file__))
# The package is this file's own folder, imported from the folder above it; the entry's own folder never shadows it.
sys.path[:] = [p for p in sys.path if os.path.realpath(p or os.curdir) != HERE]
sys.path.insert(0, os.path.dirname(HERE))

from workbranch import (  # noqa: E402  # noqa: E402
    common,
    driver,
    hooks,
    inbranch,
    leave,
    life,
    link,
    place,
    points,
    push,
    record,
    requests,
    run,
    settings,
    steps,
    transition,
)

ENTRY = os.path.realpath(__file__)
# The exit of release when no request is reached (nothing moved, nothing committed or staged).
EXIT_NOTHING = 3
NAME = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]*$')
PROGRAMS = ('git_flow', 'guard_bash', 'run_record', 'index_py', 'index_driver_lib', 'session_names')
# The global options of the index program that take a value: the words before its command are skipped by them.
INDEX_VALUED = ('--root', '--config', '--group', '--repo-name', '--hint')
PROFILE_KEYS = ('root', 'works', 'repository', 'remote', 'kind', 'branch_types', 'programs', 'scanner', 'data_root',
                'requests', 'index_config', 'index_args', 'env_files', 'language', 'home', 'locks',
                'local_start', 'bases', 'record_keys', 'legacy_record', 'kinds', 'points', 'work_files',
                'merge_refused', 'steps', 'command', 'test_points', 'work_name', 'agent_env',
                'archive_readme')  # fmt: skip
# What a work type of the flow may be that merged refuses (the profile's merge_refused, a work type to one of these),
# as its refusal names it.
# The index commands that read the in-progress view: a fetch of the data root's remote comes first.
VIEWS = ('next', 'eligible', 'status')
MERGE_REFUSED = {'fix': 'a fix of a permanent branch', 'down': 'a way down',
                 'release': 'a release path (a checkout where a version commit is made)'}  # fmt: skip
# The caller key open --by flow keeps in the record of a way down: the work of the fix it belongs to, written even
# when the profile's record_keys do not name it (record prints and sets it only when they do).
FIX_KEY = 'fix'
# How a point names the HEAD of a release path, which has no branch, in its <path> <branch> pairs.
RELEASE_HEAD = 'HEAD'
# The fields a profile may hold that workbranch never reads: "caller", any JSON value, for the program that calls it,
# so one profile file serves both.
IGNORED_KEYS = ('caller',)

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


class Profile:
    """The layout and programs of a profile file, every path resolved: root against the profile's folder, the others
    against root."""

    def __init__(self, file):
        """Reads and checks the profile; raises common.Usage for a file that cannot be read or a wrong field."""
        self.file = os.path.abspath(file)
        try:
            with open(self.file, encoding='utf-8') as handle:
                data = json.load(handle)
        except (OSError, ValueError) as error:
            raise common.Usage(f'the profile cannot be read: {file}: {error}') from error
        if not isinstance(data, dict):
            raise common.Usage(f'the profile is not a JSON object: {file}')
        unknown = sorted(set(data) - set(PROFILE_KEYS) - set(IGNORED_KEYS))
        if unknown:
            raise common.Usage(f'not a field of a profile: {", ".join(unknown)}')
        self.data = data
        self.root = os.path.normpath(os.path.join(os.path.dirname(self.file), self.text('root', '.')))
        self.works = self.path(self.text('works'))
        self.repository = self.text('repository', 'root')
        if self.repository not in ('root', 'given'):
            raise common.Usage('the profile repository is "root" or "given"')
        self.bases = data.get('bases')
        if self.bases is not None and (
            not isinstance(self.bases, list) or not all(isinstance(b, str) and b for b in self.bases)
        ):
            raise common.Usage('the profile bases is a list of folders')
        self.remote = self.text('remote')
        self.kind = self.text('kind')
        self.kinds = data.get('kinds')
        if self.kinds is not None and (
            not isinstance(self.kinds, dict)
            or not all(isinstance(k, str) and k and isinstance(v, str) and v for k, v in self.kinds.items())
            or self.bases is None
            or set(self.kinds) - set(self.bases)
        ):
            raise common.Usage('the profile kinds is an object from a base folder of the profile bases to a kind')
        self.merge_refused = data.get('merge_refused') or {}
        if not isinstance(self.merge_refused, dict) or not all(
            isinstance(t, str) and t and v in MERGE_REFUSED for t, v in self.merge_refused.items()
        ):
            raise common.Usage(f'the profile merge_refused is an object from a work type of the flow to one of: '
                               f'{", ".join(MERGE_REFUSED)}')  # fmt: skip
        self.types = data.get('branch_types')
        if self.types is not None and (
            not isinstance(self.types, list) or not all(isinstance(t, str) and t for t in self.types)
        ):
            raise common.Usage('the profile branch_types is a list of names')
        programs = data.get('programs') or {}
        if not isinstance(programs, dict) or set(programs) - set(PROGRAMS):
            raise common.Usage(f'the profile programs is an object of: {", ".join(PROGRAMS)}')
        self.programs = {name: self.read_program(name, programs.get(name)) for name in PROGRAMS}
        if not self.programs['git_flow']:
            raise common.Usage('the profile names no git_flow program')
        self.scanner = self.argv('scanner')
        # How the "next:" lines name the program a caller runs (the caller's own command); default this program's name.
        self.command = self.text('command', os.path.basename(ENTRY))
        self.points = self.read_points(data.get('points'))
        self.test_points = self.read_test_points(data.get('test_points'))
        # The globs of the files that may sit beside the paths in a work folder; None (absent): close judges only
        # the paths, and removes whatever else the folder holds.
        self.work_files = data.get('work_files')
        if self.work_files is not None and (
            not isinstance(self.work_files, list) or not all(isinstance(g, str) and g for g in self.work_files)
        ):
            raise common.Usage('the profile work_files is a list of globs (non-empty strings)')
        # The index program's global options: --config <the profile's index_config, resolved against root> first,
        # then the profile's index_args, given before each of its commands.
        config = self.path(data['index_config']) if data.get('index_config') is not None else None
        self.index_config = config
        self.index_args = (['--config', config] if config else []) + self.filled(self.words('index_args'))
        self.env_files = data.get('env_files') is True
        self.local_start = data.get('local_start') is True
        self.home = self.path(data['home']) if data.get('home') else None
        self.locks = self.read_locks(data.get('locks', True))
        self.language = data.get('language')
        if self.language is not None and (not isinstance(self.language, dict) or set(self.language) != {'from', 'to'}):
            raise common.Usage('the profile language is {"from": "<settings file>", "to": "<its place in a path>"}')
        self.statuses = requests.Statuses.of(data['requests']) if data.get('requests') is not None else None
        self.steps = steps.Words.of(data['steps']) if data.get('steps') is not None else None
        self.data_root = self.read_data_root(data.get('data_root'))
        self.record_keys = self.words('record_keys')
        self.work_name = self.read_work_name(data.get('work_name'))
        # The variable that says an agent runs the command (set and not empty); None: --session says it.
        self.agent_env = self.text('agent_env') if data.get('agent_env') is not None else None
        # The file whose bytes an archive or a drop writes as the README of the archive; None: the component's text.
        self.archive_readme = self.path(self.text('archive_readme')) if data.get('archive_readme') is not None else None
        self.legacy_record = data.get('legacy_record')
        if self.legacy_record is not None and (
            not isinstance(self.legacy_record, dict)
            or not {'section', 'keys'} <= set(self.legacy_record) <= {'section', 'keys', 'default_base', 'release'}
        ):
            raise common.Usage('the profile legacy_record is {"section": "<prefix>", "keys": {"<old key>": "<new key>"}'
                               ', "default_base": "<base>", "release": "<old key>"}, the last two '
                               'optional')  # fmt: skip

    @staticmethod
    def read_work_name(value):
        """The work_name field: {'pattern': a compiled regex or None, 'source': its text, 'default': 'date-slug' or
        'slug'}; absent: no pattern and the slug, today's behavior."""
        if value is None:
            return {'pattern': None, 'source': None, 'default': 'slug'}
        shape = 'the profile work_name is {"pattern": "<regex>", "default": "date-slug" | "slug"}'
        if not isinstance(value, dict) or not set(value) <= {'pattern', 'default'}:
            raise common.Usage(shape)
        source = value.get('pattern')
        default = value.get('default', 'slug')
        if (source is not None and (not isinstance(source, str) or not source)) or default not in ('date-slug', 'slug'):
            raise common.Usage(shape)
        try:
            pattern = re.compile(source) if source is not None else None
        except re.error as error:
            raise common.Usage(f'the profile work_name pattern is no regex: {source}: {error}') from error
        return {'pattern': pattern, 'source': source, 'default': default}

    def text(self, key, default=None):
        """A field that is a non-empty string (default when absent; common.Usage when absent with no default)."""
        value = self.data.get(key, default)
        if not isinstance(value, str) or not value:
            raise common.Usage(f'the profile needs {key}: a non-empty string')
        return value

    def words(self, key):
        """A field that is a list of strings ([] when absent)."""
        value = self.data.get(key) or []
        if not isinstance(value, list) or not all(isinstance(word, str) for word in value):
            raise common.Usage(f'the profile {key} is a list of strings')
        return value

    def filled(self, words):
        """The words of an argv of the profile, {root} replaced by the profile's root and {profile} by the absolute
        path of the profile file, anywhere in a word; any other {name} stays as it is."""
        places = {'{root}': self.root, '{profile}': self.file}
        return [re.sub(r'\{(?:root|profile)\}', lambda found: places[found[0]], word) for word in words]

    def command_words(self, words):
        """An argv of the profile as it is started: its words filled, then the first one, when it holds a slash, a path
        resolved against root (a bare name is looked up on the PATH); the other words as they are."""
        first, *rest = self.filled(words)
        return [self.path(first) if '/' in first else first, *rest]

    def argv(self, key):
        """A command (a list of strings: command_words), or None when absent."""
        value = self.words(key)
        return self.command_words(value) if value else None

    def read_program(self, name, value):
        """A program of the profile: a path, resolved against root (None when absent), or, but for index_driver_lib (a
        library that is sourced), a list, the argv it is started with (command_words). common.Usage, naming the
        field, for an empty list, a word that is no text and a program that does not exist: its first word (guard_bash,
        a Python file loaded as a module, is not started) and, after an interpreter, its file."""
        if not isinstance(value, list):
            return self.path(value) if value else None
        field = f'the profile programs {name}'
        if name == 'index_driver_lib':
            raise common.Usage(f'{field} is a path (a bash library that is sourced), never an argv')
        if not value or not all(isinstance(word, str) and word for word in value):
            raise common.Usage(f'{field} is a path or an argv (a list of non-empty strings)')
        words = self.command_words(value)
        at = common.program_at(words)
        if name == 'guard_bash':
            if at is None:
                raise common.Usage(f'{field} names no Python file to load: {shlex.join(words)}')
        elif shutil.which(words[0]) is None:
            raise common.Usage(f'{field} names a program that cannot be run: {words[0]}')
        if (at or name == 'guard_bash') and not os.path.isfile(words[at]):
            raise common.Usage(f'{field} names a program that does not exist: {words[at]}')
        return words

    def read_points(self, value):
        """The programs of the points: {point: argv} (command_words); {} when the profile has none. common.Usage for
        anything else."""
        if value is None:
            return {}
        if (
            not isinstance(value, dict)
            or set(value) - set(points.POINTS)
            or not all(
                isinstance(words, list) and words and all(isinstance(word, str) and word for word in words)
                for words in value.values()
            )
        ):
            raise common.Usage(f'the profile points is an object of: {", ".join(points.POINTS)}, each an argv '
                               '(a list of non-empty strings)')  # fmt: skip
        return {name: self.command_words(words) for name, words in value.items()}

    def read_test_points(self, value):
        """The test points of a transition commit: {moment: shell command line}; {} when the profile has none (a real
        profile). common.Usage for anything else, an unknown moment included."""
        if value is None:
            return {}
        if (
            not isinstance(value, dict)
            or set(value) - set(points.TEST_POINTS)
            or not all(isinstance(line, str) and line.strip() for line in value.values())
        ):
            raise common.Usage(f'the profile test_points is an object of: {", ".join(points.TEST_POINTS)}, each a '
                               'shell command line (a non-empty string)')  # fmt: skip
        return dict(value)

    def read_locks(self, value):
        """The locks: true, false, {"env": <name>} or {"env": <name>, "program": <argv>} (command_words). common.Usage
        for anything else."""
        if isinstance(value, bool):
            return value
        program = value.get('program') if isinstance(value, dict) else None
        if not (
            isinstance(value, dict)
            and set(value) in ({'env'}, {'env', 'program'})
            and isinstance(value['env'], str)
            and value['env']
            and (
                program is None
                and 'program' not in value
                or isinstance(program, list)
                and program
                and all(isinstance(word, str) and word for word in program)
            )
        ):
            raise common.Usage('the profile locks is true, false, {"env": "<name>"} or {"env": "<name>", "program": '
                               '<argv>} (a list of non-empty strings)')  # fmt: skip
        if program is None:
            return {'env': value['env']}
        return {'env': value['env'], 'program': self.command_words(program)}

    def path(self, value):
        """A path of the profile: absolute, or relative to root."""
        if not isinstance(value, str) or not value:
            raise common.Usage(f'a path of the profile is a non-empty string: {value!r}')
        return os.path.normpath(os.path.join(self.root, value))

    def read_data_root(self, value):
        """The data root: {'in', 'repo', 'rel', 'abs', 'branch', 'remote'}, or None when the profile has none."""
        if value is None:
            return None
        if not isinstance(value, dict) or value.get('in') not in ('work', 'own'):
            raise common.Usage('the profile data_root is an object whose "in" is "work" or "own"')
        if value['in'] == 'work':
            if self.repository != 'root' or 'repository' in value:
                raise common.Usage('a data root "in" the work repository needs the profile repository "root" and no '
                                   'data_root repository of its own')  # fmt: skip
            repo = self.root
        else:
            if not value.get('repository'):
                raise common.Usage('a data root "own" names its repository')
            repo = self.path(value['repository'])
        rel = value.get('path', '.')
        branch = value.get('branch')
        # A data root of its own may name no branch: the one checked out in it when a command runs (data_branch).
        unnamed = branch is None and value['in'] == 'own'
        if not isinstance(rel, str) or not (unnamed or isinstance(branch, str) and branch):
            raise common.Usage('the profile data_root needs path (a string) and branch')
        remote = value.get('remote', self.remote if value['in'] == 'work' else None)
        if remote is not None and (not isinstance(remote, str) or not remote):
            raise common.Usage('the profile data_root remote is a name or null')
        return {'in': value['in'], 'repo': repo, 'rel': rel, 'abs': os.path.normpath(os.path.join(repo, rel)),
                'branch': branch, 'remote': remote}  # fmt: skip

    def program(self, name):
        """A program of the profile (read_program: a path or an argv); common.Usage when the profile names none."""
        if not self.programs.get(name):
            raise common.Usage(f'the profile names no {name} program')
        return self.programs[name]

    def readme_text(self):
        """The bytes of the file archive_readme names, or None with no such field; common.Usage when it cannot be
        read."""
        if self.archive_readme is None:
            return None
        try:
            with open(self.archive_readme, 'rb') as handle:
                return handle.read()
        except OSError as error:
            raise common.Usage(f'the profile archive_readme cannot be read: {self.archive_readme}: '
                               f'{error.strerror}; nothing was changed') from error  # fmt: skip

    def requests_layout(self):
        """(the data root, the statuses, the index program); common.Usage when the profile lacks one."""
        if self.data_root is None or self.statuses is None:
            raise common.Usage('the profile names no data_root and requests')
        return self.data_root, self.statuses, self.program('index_py')

    def locked(self):
        """Whether the flow locks of a session apply to the hooks: the profile's locks, or, for {"env": <name>},
        whether that variable is set and not empty (the variable named by the profile, the caller's choice). With a
        "program" too, the variable empty or unset: the program is run from root, stdin closed, its stdout dropped;
        exit 1 says surely no session and releases them, any other exit or a program that cannot run holds them."""
        if isinstance(self.locks, bool):
            return self.locks
        if os.environ.get(self.locks['env']):
            return True
        if 'program' not in self.locks:
            return False
        try:
            done = subprocess.run(self.locks['program'], cwd=self.root, stdin=subprocess.DEVNULL,
                                  stdout=subprocess.DEVNULL, check=False)  # fmt: skip
        except OSError:
            return True
        return done.returncode != 1


def kept_line(path):
    """The line of an index file whose change not committed (another session's) stays on disk on top of the moves of
    a transition commit."""
    return f"{path} kept its change not committed (another session's?), on top of the moves"


class Entry:
    """One run of the command line: the profile, the session, dry-run, and where its lines go."""

    def __init__(self, profile, session, dry_run):
        """Keeps what the run works on."""
        self.profile, self.session, self.dry_run = profile, session or None, dry_run
        # While open runs: its last stdout line so far, held back (None: nothing held), so the point after_open runs
        # before open prints its last line.
        self.held_back = None
        # Whether the line of a data root whose repository lacks its remote was said (committed).
        self.said_local = False
        # Whether a transition commit of this run was made: it sent what waited in the data root, or said why not.
        self.wrote = False
        # Whether the data root is, for now, that of a temporary clone of its remote (own_clone), and (that clone, the
        # checkout it stands for) while it is.
        self.in_clone, self.shown = False, None
        # What by_hand brought from the checkout of a data root of its own into the commits (carry): {path: the blob
        # of the checkout's file}; and the index files a transition set aside while it commits from what HEAD holds
        # (set_aside): {path: (the bytes on disk, the bytes the commit starts from)}.
        self.carried, self.aside = {}, {}
        # Whether an agent runs this command, so its commits end with the agent's line: the variable of the profile's
        # agent_env set and not empty; with no agent_env, a session given.
        self.agent = bool(os.environ.get(profile.agent_env) if profile.agent_env else self.session)
        record.configure(
            profile.record_keys, profile.legacy_record, write=not dry_run, say=self.warn, scanner=profile.scanner
        )

    def say(self, line):
        """A line of what happened, on stdout. While open holds its last line (self.held_back a list), the line held
        before is printed and this one held instead."""
        line = self.shown_path(line)
        if self.held_back is None:
            print(line, flush=True)
            return
        for before in self.held_back:
            print(before, flush=True)
        self.held_back = [line]

    def warn(self, line):
        """An attention or progress line, on stderr."""
        print(self.shown_path(line), file=sys.stderr, flush=True)

    def say_lines(self, lines):
        """The lines a program printed, on stdout as they are."""
        for line in lines:
            self.say(line)

    @contextlib.contextmanager
    def saying(self, told):
        """Runs the body, then prints the lines the index program printed into told (say_lines), also when the body is
        refused once its operation ran (a push refused, the move undone): what the operation made before it was
        undone is said all the same."""
        try:
            yield
        finally:
            self.say_lines(told)

    # The works: <works>/<work>/<repository name>.

    def work_folder(self, work):
        """The folder of a work; common.Usage for a name that is no work name."""
        if not NAME.fullmatch(work or ''):
            raise common.Usage(f'not a work name: {work!r}')
        return os.path.join(self.profile.works, work)

    def check_work_name(self, work):
        """common.Usage for a work name the profile's work_name pattern does not match (none: nothing checked). Only
        for a name a caller gives or open makes: a folder found in the works is listed whatever its name."""
        rule = self.profile.work_name
        if rule['pattern'] is not None and not rule['pattern'].fullmatch(work or ''):
            raise common.Usage(f'<work> must match {rule["source"]}: {work}')

    def given_work(self, args):
        """Checks the <work> a command is given against the profile's work_name pattern, before the command runs:
        the work part of <work>/<path name>, index --work, and the target of leave when it is no absolute path."""
        work = getattr(args, 'work', None)
        if args.command == 'leave' and not os.path.isabs(args.target):
            work = args.target
        if work and args.command != 'open':
            self.check_work_name(work.partition('/')[0])

    def default_work(self, branch):
        """The work name of open with no --work: the branch's slug ("/" written "-"), with the local date before it
        (<yyyy-mm-dd>-<slug>) when the profile's work_name default is date-slug."""
        slug = branch.split('/', 1)[-1].replace('/', '-')
        if self.profile.work_name['default'] == 'date-slug':
            return f'{time.strftime("%Y-%m-%d")}-{slug}'
        return slug

    def work_paths(self, work):
        """The work branch paths of a work, in name order: the folders of it holding a .git; common.Refused when it
        has none."""
        folder = self.work_folder(work)
        if not os.path.isdir(folder):
            raise common.Refused(f'no work {work} in {self.profile.works}')
        found = [os.path.join(folder, name) for name in sorted(os.listdir(folder))
                 if os.path.lexists(os.path.join(folder, name, '.git'))]  # fmt: skip
        if not found:
            raise common.Refused(f'{folder} holds 0 work branch paths, one is expected')
        return found

    def work_path(self, spec):
        """The one work branch path a command names: <work>, for a work of one path, or <work>/<path name>.
        common.Usage for <work> when the work holds several paths (naming them); common.Refused when the work or the
        path named is not there."""
        work, _, name = spec.partition('/')
        found = self.work_paths(work)
        if name:
            if not NAME.fullmatch(name):
                raise common.Usage(f'not a path name: {name!r}')
            path = os.path.join(self.work_folder(work), name)
            if path not in found:
                raise common.Refused(f'no path {name} in the work {work}')
            return path
        if len(found) > 1:
            names = ', '.join(os.path.basename(path) for path in found)
            raise common.Usage(f'the work {work} holds several paths ({names}): name one, {work}/<path name>')
        return found[0]

    def base_of(self, repo):
        """The first base folder of the profile holding the repository (the folder itself included), or None."""
        return self.place_of(repo)[0]

    def place_of(self, repo, itself=True):
        """Where a repository is under the profile's bases: (the first base folder holding it, its path relative to
        that folder), or (None, None). itself: a base folder holds itself, as "."; False: only what is inside. The
        place it was given at counts first (a symbolic link of a base folder is there, wherever it points), then its
        real path."""
        bases = self.profile.bases or []
        for given, resolve in ((os.path.abspath(repo), os.path.abspath), (os.path.realpath(repo), os.path.realpath)):
            for base in bases:
                rel = os.path.relpath(given, resolve(self.profile.path(base)))
                if rel == os.pardir or rel.startswith(os.pardir + os.sep) or (rel == os.curdir and not itself):
                    continue
                return base, rel
        return None, None

    def remote_url(self, repo):
        """The URL of the profile's remote in a repository, and the attention line of a repository with none: (url,
        line). With no remote of that name the remote is the repository itself, its physical path, so its branch is
        pushed to it and judged on its local branches; line None when it has the remote."""
        url = common.out(repo, 'remote', 'get-url', self.profile.remote, check=False)
        if url:
            return url, None
        return common.physical(repo), (f'attention: {repo} has no remote; the branch is pushed to {repo} itself, not '
                                       f'off the machine')  # fmt: skip

    def kind_of(self, repo):
        """The kind the git flow is given for a repository: the profile's kinds for the first base folder holding
        it, else the profile's kind."""
        kinds = self.profile.kinds or {}
        return kinds.get(self.base_of(repo), self.profile.kind) if kinds else self.profile.kind

    def path_name(self, repo):
        """The name of the work branch path of a repository. With no bases in the profile: the name of its real
        path. With bases: the root itself is named by the root's folder name; another repository by the place it was
        given at, relative to the first base folder that holds it (inside it, not the folder itself; place_of), each
        "/" written "--"; common.Refused when no base folder holds it."""
        real = os.path.realpath(repo)
        bases = self.profile.bases
        if bases is None or real == os.path.realpath(self.profile.root):
            return os.path.basename(real)
        rel = self.place_of(repo, itself=False)[1]
        if rel:
            return rel.replace(os.sep, '--')
        raise common.Refused(f'refused: {repo} is under no base folder of the profile ({", ".join(bases)})')

    def path_in(self, folder, repo):
        """The path of a repository in a work folder: the one there whose record names it as its source (a legacy
        record adopted first), whatever its folder name (the one of path_name first, when several do); with none, the
        path of path_name, which may not exist yet. common.Refused as path_name."""
        wanted = os.path.join(folder, self.path_name(repo))
        try:
            found = self.work_paths(os.path.basename(folder))
        except common.Refused:
            return wanted
        for path in sorted(found, key=lambda path: path != wanted):
            try:
                source = record.read(path).get('source')
            except common.Refused:
                continue
            if source and os.path.realpath(source) == os.path.realpath(repo):
                return path
        return wanted

    def check_source(self, path, repo):
        """With bases in the profile: common.Refused when the path exists and its record names another repository
        (its source) than repo; nothing is changed."""
        if self.profile.bases is None or not os.path.lexists(os.path.join(path, '.git')):
            return
        try:
            source = record.read(path).get('source')
        except common.Refused:
            return
        if source and os.path.realpath(source) != os.path.realpath(repo):
            raise common.Refused(f'refused: {os.path.basename(path)} is the path of {source}, not of {repo}')

    def works(self):
        """The work branch paths of the folder of the works, sorted by work, then by path name: [(work, path)]."""
        if not os.path.isdir(self.profile.works):
            return []
        found = []
        for name in sorted(os.listdir(self.profile.works)):
            if not NAME.fullmatch(name) or not os.path.isdir(os.path.join(self.profile.works, name)):
                continue
            try:
                found += [(name, path) for path in self.work_paths(name)]
            except common.Refused:
                continue
        return found

    def request_prefix(self):
        """The prefix a work records its request under (<data root name>/<requests>/<doing>), or None with no
        requests in the profile."""
        if self.profile.data_root is None or self.profile.statuses is None:
            return None
        statuses = self.profile.statuses
        return f'{os.path.basename(self.profile.data_root["abs"])}/{statuses.requests}/{statuses.doing}'

    def request_of(self, work):
        """The name of the request a work records, or None."""
        prefix = self.request_prefix()
        line = link.recorded(self.work_folder(work), prefix) if prefix else None
        return os.path.splitext(os.path.basename(line))[0] if line else None

    # The data root and its transition commits.

    def data_top(self):
        """(the physical top of the repository holding the data root, the data root's path relative to it);
        common.Refused when that repository is no git repository: nothing of the index can move."""
        data = self.profile.data_root
        try:
            return transition.locate(data['repo'], data['abs'])
        except transition.NotARepository as error:
            raise common.Refused(f'{data["abs"]} is not a git repo: the request cannot move ({error}); nothing '
                                 'was changed') from error  # fmt: skip

    def checkout_top(self):
        """data_top of the checkout of the data root's repository: while a temporary clone stands for it (own_clone),
        that checkout, the one a person writes in."""
        top, rel = self.data_top()
        return (self.shown[1], rel) if self.in_clone else (top, rel)

    def data_problems(self, problems):
        """Runs problems(copy) on a copy of the data root at what this repository knows of its branch (no fetch, a
        temporary folder of its own, removed): the checks a transition commit would run, for --dry-run. On a data root
        of its own with a remote, the remote's branch as last fetched, where the transition is made (a commit of the
        branch the remote lacks never goes with it); with none, the branch as it is here."""
        data, _, _ = self.profile.requests_layout()
        top, rel = self.data_top()
        branch = self.data_branch()
        remote = self.data_remote()
        local = f'refs/heads/{branch}'
        ref = f'refs/remotes/{remote}/{branch}' if remote else local
        if data['in'] == 'own' and common.rev(top, ref) is None:
            ref = local
        tmp, copy = transition.remote_copy(top, common.rev(top, ref), rel, os.path.basename(data['abs']))
        try:
            return problems(copy) if copy else [f'{ref} holds no data root at {rel}']
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def branch_copy(self, problems):
        """data_problems on the branch of the data root where a transition is made, its remote fetched first when it
        has one (not with --dry-run, which reads it as last fetched; a fetch that fails reads it so too: the
        transition then refuses, naming why)."""
        remote = self.data_remote()
        if self.profile.data_root['in'] == 'own' and remote and not self.dry_run:
            top, _ = self.data_top()
            common.git(top, 'fetch', '-q', remote, check=False, timeout=120)
        return self.data_problems(problems)

    def data_branch(self):
        """The branch of the data root: the profile's, else (a data root of its own whose profile names none) the one
        checked out in its repository now; common.Refused for a detached HEAD there."""
        data = self.profile.data_root
        if data['branch']:
            return data['branch']
        top, _ = self.data_top()
        branch = common.out(top, 'symbolic-ref', '-q', '--short', 'HEAD', check=False)
        if not branch:
            raise common.Refused(f'the data root {top} is on a detached HEAD, and the profile names no data_root '
                                 'branch: check out its branch there; nothing was changed')  # fmt: skip
        return branch

    def data_remote(self):
        """The remote of the data root, or '' for none: the profile's, but for a data root of its own whose repository
        has no remote of that name (git remote get-url, no network), which is as one whose profile names none."""
        data = self.profile.data_root
        if not data['remote']:
            return ''
        if data['in'] == 'own':
            found = common.git(data['repo'], 'remote', 'get-url', data['remote'], check=False)
            if found.returncode != 0:
                return ''
        return data['remote']

    def where(self):
        """How the refusals name the branch of the data root."""
        remote, branch = self.data_remote(), self.data_branch()
        return f'{remote}/{branch}' if remote else branch

    def transition(self, title, operation, checks, body='', edited=(), nothing=None, first=None):
        """One transition commit on the data root (pushed when it has a remote); prints its line. edited: the paths,
        relative to its repository, of the files the caller edited that it carries, scanned for secrets first.
        nothing: the line printed when there is nothing to move (default: "nothing to move: <title>"). first: the
        commit made right before it and pushed with it (add_by_hand), or None. On a data root of its own, a file of
        the data root with changes not committed (another session's: an index file, the file of an item) is set aside
        while the commit is made from what HEAD holds, then put back on top of it (set_aside, back_on_top). In a
        temporary clone of the remote (own_clone) a push that fails is undone and refused."""
        data, _, index_py = self.profile.requests_layout()
        top, rel = self.data_top()
        hook, at_push = self.test_hooks(top)
        remote = self.data_remote()
        own = data['in'] == 'own'
        carried = {*edited, *(first.edited if first is not None else ())}
        old = common.rev(top, 'HEAD')
        if own:
            self.set_aside(top, rel, carried)
        done, kept = None, []
        try:
            done = transition.commit(
                top, rel, self.data_branch(), remote, title, operation, index_py, body=body, checks=checks,
                agent_marker=self.agent, say=self.warn, on='remote' if remote else 'head',
                index_args=self.profile.index_args, edited=edited, scanner=self.profile.scanner,
                pending=self.pending(top, rel), tell=self.say, clean='own' if own else 'repo',
                shape_line=True, hook=hook, at_push=at_push, first=first, hand=own, stays=not self.in_clone,
            )  # fmt: skip
        finally:
            if own:
                kept = self.back_on_top(top, old, done)
        done = self.committed(done, nothing or f'nothing to move: {title}')
        self.say_lines(kept)
        return done

    def set_aside(self, top, rel, carried):
        """Before a transition commit on a data root of its own: each file of the data root git tracks whose bytes on
        disk are not what HEAD holds (another session's change, not committed: an index file, the file of an item),
        and not one the commit carries (carried: paths relative to the repository), set aside: its bytes kept in
        self.aside and the file put as HEAD holds it, so the commit is made from what HEAD holds and the change never
        stops it; back_on_top brings it back. One set aside already (carry: an entry written by hand alone) is written
        as the commit starts from."""
        for path, (mine, start) in self.aside.items():
            if self.bytes_of(os.path.join(top, path)) == mine:
                with open(os.path.join(top, path), 'wb') as handle:
                    handle.write(start)
        status = transition.status_map(top)
        for path in sorted(status):
            if path in carried or path in self.aside or not transition.under(path, rel) or 'M' not in status[path]:
                continue
            head, mine = self.blob_bytes(top, f'HEAD:{path}'), self.bytes_of(os.path.join(top, path))
            if head is None or mine is None or head == mine:
                continue
            self.aside[path] = (mine, head)
            common.git(top, 'checkout', '-q', 'HEAD', '--', path)

    @staticmethod
    def blob_bytes(repo, name):
        """The bytes of the blob <commit>:<path> (name) in the repository, or None when it names none."""
        done = subprocess.run(['git', '-C', repo, 'cat-file', 'blob', name], capture_output=True, check=False,
                              env=dict(os.environ, **common.GIT_ENV), timeout=120)  # fmt: skip
        return done.stdout if done.returncode == 0 else None

    def back_on_top(self, top, old, done):
        """After a transition commit (done, what transition.commit returned; None, or an exception raised, when nothing
        was committed): each file set aside (set_aside, carry) gets its change back. Committed: an index file's change
        merged on top of what the commit holds by the index program (merge-driver <what the commit started from> <the
        change> <what it holds>), and the line "<path> kept its change not committed (another session's?), on top of
        the moves" returned when something of it stays; a merge that fails leaves the file as the person had it, one
        attention line; any other file as file_on_top says. Not committed: the file as the person had it. Returns those
        lines."""
        saved, self.aside = self.aside, {}
        made = done is not None and common.rev(top, 'HEAD') != old
        _, _, index_py = self.profile.requests_layout()
        lines = []
        for path, (mine, start) in sorted(saved.items()):
            full = os.path.join(top, path)
            if made and not path.endswith('/index.json'):
                lines += self.file_on_top(top, path, mine, start, old)
                continue
            now = self.bytes_of(full)
            if not made or now is None or mine == start:
                if not made or now is None:
                    self.restore_aside(top, {path: mine})
                continue
            why = self.merged_on_top(full, mine, start, now, index_py)
            if why:
                self.restore_aside(top, {path: mine})
                self.warn(f'attention: {path} on disk stays as it was: its change not committed cannot be merged with '
                          f'the moves ({why})')  # fmt: skip
            elif self.bytes_of(full) != now:
                lines.append(kept_line(path))
        return lines

    def file_on_top(self, top, path, mine, start, old):
        """After a transition commit from old to HEAD: the change a person left not committed in a file of the data
        root that is no index file (path; mine, its bytes; start, HEAD's at old), set aside for the commit, given back:
        a file the commit left as it was, at its path; a file the commit moved unchanged (gone from its path, the same
        bytes added at another), at its new path, moved with its edit; any other, at its path as the person had it, one
        attention line naming it. Returns the lines."""
        full = os.path.join(top, path)
        now = self.blob_bytes(top, f'HEAD:{path}')
        if now == start:
            self.restore_aside(top, {path: mine})
            return []
        if now is None and not os.path.lexists(full):
            added = common.out(top, 'diff', '--name-only', '--no-renames', '--diff-filter=A', old, 'HEAD', check=False)
            for to in added.splitlines():
                if self.blob_bytes(top, f'HEAD:{to}') == start and self.bytes_of(os.path.join(top, to)) == start:
                    self.restore_aside(top, {to: mine})
                    return []
        self.restore_aside(top, {path: mine})
        return [
            f"attention: {path} holds a change not committed (another session's?): it was left as it was; the "
            f'moves are committed (git -C {top} diff -- {path})'
        ]

    @staticmethod
    def merged_on_top(full, mine, start, now, index_py):
        """Writes into the file full the index program's merge of an index file: the change from start to mine (the
        person's bytes) on top of now (what the commit holds), all three bytes; None, or why it could not (the file
        left as it is)."""
        folder = tempfile.mkdtemp(prefix='workbranch-aside.')
        try:
            files = []
            for name, data in (('base', start), ('ours', mine), ('theirs', now)):
                files.append(os.path.join(folder, name, 'index.json'))
                os.makedirs(os.path.dirname(files[-1]))
                with open(files[-1], 'wb') as handle:
                    handle.write(data)
            done = transition.index_run(index_py, folder, 'merge-driver', *files)
            if done.returncode != 0:
                lines = [line for line in (done.stdout + done.stderr).splitlines() if line.strip()]
                return '; '.join(line.removeprefix('conflict: ') for line in lines) or f'exit {done.returncode}'
            with open(files[1], 'rb') as handle:
                merged = handle.read()
            with open(full, 'wb') as handle:
                handle.write(merged)
            return None
        except OSError as error:
            return str(error)
        finally:
            shutil.rmtree(folder, ignore_errors=True)

    def transition_from_head(self, title, spec, operation_on, body='', nothing=None, with_file=False, named=False):
        """One transition commit of the entry of spec in its index file, on a data root of its own, made from what HEAD
        holds and pushed when it has a remote, whatever is not committed there; prints its line. operation_on(data): the
        operation on the data root at data; spec None: the moves of the items the operation names, their files with
        their entries (a release); with_file: the item's file goes with it as it is on disk
        (transition.commit_from_head); named: its line names the branch pushed. With no remote, a file of the data root
        another session changed and did not commit is set aside while the commit is made, then given back on top of it
        (set_aside, back_on_top)."""
        data, _, index_py = self.profile.requests_layout()
        top, rel = self.data_top()
        hook, at_push = self.test_hooks(top)
        # With no remote, in place: another session's change not committed is set aside and comes back on top.
        here = data['in'] == 'own' and not self.in_clone and not self.dry_run and not self.data_remote()
        old, kept, done = common.rev(top, 'HEAD'), [], None
        if here:
            item = transition.item_in(index_py, data['abs'], spec, self.profile.index_args) if with_file else None
            parts = str((item or {}).get('path', '')).split('/')
            self.set_aside(top, rel, {transition.prefix_of(rel) + '/'.join(parts[1:])} if len(parts) > 2 else set())
        waiting = set(transition.index_files(transition.status_map(top), rel))
        try:
            done = transition.commit_from_head(
                top, rel, self.data_branch(), self.data_remote(), title, spec, operation_on, index_py, body=body,
                agent_marker=self.agent, say=self.warn, index_args=self.profile.index_args,
                scanner=self.profile.scanner, pending=self.pending(top, rel), tell=self.say, hook=hook,
                at_push=at_push, with_file=with_file, stays=not self.in_clone,
            )  # fmt: skip
        finally:
            if here:
                kept = self.back_on_top(top, old, done)
        done = self.committed(done, nothing or f'nothing changed: no commit {title}', named=named)
        self.say_lines(kept)
        head = common.rev(top, 'HEAD')
        if done is not None and waiting and head != old:
            changed = set(common.out(top, 'diff', '--name-only', '--no-renames', old, head).splitlines())
            left = transition.status_map(top)
            self.say_lines([kept_line(path) for path in sorted(waiting & changed) if path in left])
        return done

    def committed(self, done, nothing, named=False):
        """Prints the line of a transition commit (done, what transition.commit or commit_from_head returned), after
        the line of the commit made before it and before those of the commits it sat on, or nothing when it made none;
        returns done. named: the line names the branch pushed. The first commit of a run in a data root whose
        repository has no remote of the profile's name says it, one attention line."""
        if done is None:
            self.say(nothing)
            return None
        self.wrote = True
        state = 'pushed' if done.get('pushed', True) else 'committed, not pushed (no remote)'
        if done.get('kept'):
            state = 'committed, not pushed'
        if named and state == 'pushed':
            state = f'pushed to {self.data_branch()}'
        for made in (done.get('first'), done):
            if made and made['sha']:
                self.say(f'{made["title"]}: {made["sha"][:12]} {state}')
        if done['sha'] is None:
            self.say(nothing)
        for line in done.get('under', ()):
            self.say(line)
        data = self.profile.data_root
        if data['remote'] and not self.said_local and not self.data_remote():
            self.said_local = True
            self.warn(f'attention: {os.path.basename(data["abs"])} has no remote {data["remote"]}: the commit stays '
                      'local')  # fmt: skip
        return done

    def test_hooks(self, top):
        """The seams transition.commit is given for the profile's test_points, (hook, at_push): hook runs the line of
        after_checks, after_operation, before_commit and before_push at their moments, at_push the line of at_push
        while the push runs, each from top (the repository holding the data root). (None, None) with no test_points,
        so nothing runs."""
        lines = self.profile.test_points
        if not lines:
            return None, None

        def hook(moment):
            """Runs the line of a moment, when the profile gives one (at_push has its own seam)."""
            line = lines.get(moment.lower()) if moment != 'AT_PUSH' else None
            if line:
                points.run_line(line, top)

        def at_push(_moment):
            """Runs the line of at_push."""
            points.run_line(lines['at_push'], top)

        return (hook if set(lines) - {'at_push'} else None), (at_push if 'at_push' in lines else None)

    def pending(self, top, rel):
        """The judge transition.commit is given of a commit a stopped run left unpushed on the data root's branch:
        pending(parent, sha, title), the shape of the transition its title names (requests.pending_shape, given the
        commit's body), each item read on a copy of the data root at that commit (removed after)."""
        data, statuses, index_py = self.profile.requests_layout()
        name = os.path.basename(data['abs'])

        def item_at(commit, spec):
            """The item of the index of the data root at commit, or None."""
            tmp, copy = transition.remote_copy(top, commit, rel, name)
            try:
                code, item, _ = requests.show(index_py, copy, spec, self.profile.index_args) if copy else (2, None, '')
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
            return item if code == 0 else None

        def pending(parent, sha, title):
            """The shape of the transition the title names, or None."""
            body = common.out(top, 'log', '-1', '--format=%b', sha, check=False)
            return requests.pending_shape(title, statuses, item_at, parent, sha, body=body)

        return pending

    def show(self, spec, root=None):
        """The item of the index of the data root (or root) for spec; common.Refused when the index has none."""
        data, _, index_py = self.profile.requests_layout()
        code, item, said = requests.show(index_py, root or data['abs'], spec, self.profile.index_args)
        if code != 0:
            raise common.Refused(f'{spec}: {said}')
        return item

    # The points: the programs the profile names at fixed points of a command.

    def point(self, name, work, pairs, options=()):
        """Runs the profile's program of the point name for a work (pairs: [(path, branch)] of its paths), from the
        work's folder; prints its stdout as it is. Returns its exit code, 0 when the profile names none; with
        --dry-run, says what it would run and returns 0. A program that cannot start is an attention line, exit 1."""
        command = self.profile.points.get(name)
        if not command:
            return 0
        words = points.argv(command, work, pairs, options)
        if self.dry_run:
            self.say(f'dry-run: would run {name} {shlex.join(words)}')
            return 0
        code, said = points.run(words, self.work_folder(work))
        if code is None:
            self.warn(f'attention: {name}: it could not run: {said}')
            return common.EXIT_REFUSED
        if said:
            sys.stdout.write(said if said.endswith('\n') else said + '\n')
            sys.stdout.flush()
        return code

    def after_open(self, work, pairs, resumed, request, release=None):
        """The point after_open, given --resume when the open resumed, --request <name> when it links one and
        --release <target> for a release path; a non-zero exit is an attention line, the open stands. Its output is
        printed at once, before the line open holds (open prints it last)."""
        options = (['--resume'] if resumed else []) + (['--request', request] if request else [])
        options += ['--release', release] if release else []
        held, self.held_back = self.held_back, None
        try:
            code = self.point('after_open', work, pairs, options)
        finally:
            self.held_back = held
        if code:
            self.warn(f'attention: after_open: exit {code}')

    def before_close(self, work, pairs):
        """The point before_close; a non-zero exit is an attention line, the folder is removed anyway."""
        code = self.point('before_close', work, pairs)
        if code:
            self.warn(f'attention: before_close: exit {code} (above); the folder goes anyway')

    # The commands.

    def open(self, args):
        """open: a new work branch path, linked to its request when one is given; a path that exists on the branch
        reopened (nothing pushed); --repos: one per repository. Its last stdout line is held back and printed last,
        after the point after_open (which every way of opening runs last), also when it is refused. A commit the
        checkout of a data root of its own holds and its remote lacks is never sent: no move of the index pushes it."""
        self.held_back = []
        try:
            return self.open_any(args)
        finally:
            held, self.held_back = self.held_back, None
            for line in held:
                self.say(line)

    def open_any(self, args):
        """open, its last stdout line held by open."""
        profile = self.profile
        if args.release is not None:
            return self.open_release(args)
        for given, option in ((args.at, '--at'), (args.fields, '--set')):
            if given is not None:
                raise common.Usage(f'{option} opens a release path: open --release <target> --at <sha>')
        if args.branch is None:
            raise common.Usage('open needs a branch, <type>/<slug>, or --release <target> --at <sha>')
        if args.by is not None or args.fix is not None or args.carry is not None:
            return self.open_way_down(args)
        if args.request:
            args.request = self.given_request(args.request)
        if args.repos is not None:
            if args.repo:
                raise common.Usage('open takes --repos or --repo, not both')
            return self.open_several(args)
        repo = self.repository_given(args)
        kind = self.kind_of(repo)
        work = args.work or self.work_on(args.branch) or self.default_work(args.branch)
        self.check_work_name(work)
        folder = self.work_folder(work)
        path = self.path_in(folder, repo)
        self.check_source(path, repo)
        reopen = os.path.lexists(path) and self.open_record(path, repo, args.branch) is not None
        url, attention = self.remote_url(repo)
        request, moves, draft = None, None, None
        self.request_options(args)
        if args.request:
            data, statuses, _ = profile.requests_layout()
            prefix = self.request_prefix()
            request = f'{prefix}/{args.request}.md'
            link.check(folder, request, profile.works, prefix)
            draft = self.draft_of(args.new) if args.new is not None else None
            if data['in'] == 'work':
                moves = 'work'
            else:
                # Before any path opens: a data root that is no repository moves nothing.
                self.data_top()
                moves = self.own_open_move(args.request, draft, args.branch, args.start_anyway)
        if reopen:
            self.reopen(path, repo)
            if moves == 'work':
                self.start_in_reopened(path, work, args.branch, args.request, args.start_anyway, draft)
            elif moves == 'own':
                self.start_own(args.request, args.branch, args.start_anyway, draft)
            if request:
                self.record_request(folder, request)
            if profile.language:
                self.carry_language(path)
            self.after_open(work, [(path, args.branch)], False, args.request)
            return 0
        if attention:
            self.say(attention)
        if moves == 'work':
            self.check_branch(args.branch, kind)
            moves = 'work' if self.start_checked(args.request, args.branch, args.start_anyway, draft) else None
        if self.dry_run:
            if moves != 'work':
                self.check_branch(args.branch, kind)
            self.say(f'dry-run: would open {args.branch} at {path}, cloned from {repo} ({profile.remote} {url})')
            if moves == 'work':
                title = 'add' if draft else 'start'
                self.say(f'dry-run: would commit chore(requests): {title} {args.request} as the first commit of '
                         f'{args.branch}, when it is not in progress there')  # fmt: skip
            elif moves == 'own':
                self.say(f'dry-run: would commit chore(requests): {"add" if draft else "start"} {args.request} on '
                         f'{self.where()}')  # fmt: skip
            if request:
                self.say(f'dry-run: would record {request} in {folder}')
            self.after_open(work, [(path, args.branch)], args.resume, args.request)
            return 0
        result = life.open(
            repo, url, args.branch, path, kind=kind, git_flow=profile.programs['git_flow'],
            hook_command=self.hook_command(),
            remote=profile.remote, session=self.session, resume=args.resume, checks=leave.CHECKS,
            scanner=profile.scanner, env_files_from=repo if profile.env_files else None,
            index_driver=self.index_driver(), local_start=args.local_start or profile.local_start,
            types=profile.types, again=self.push_command(path), push_first=moves != 'work',
        )  # fmt: skip
        record.write(path, source=repo)
        if moves == 'work':
            result['lines'] += self.start_first(path, folder, work, args, draft, result)
        self.say(f'opened: {result["branch"]} at {path}')
        self.say(f'base: {result["base"]} ({result["start"][:12]}, {result["from"]})')
        for line in result['lines']:
            self.say(line)
        if moves == 'own':
            self.start_own(args.request, args.branch, args.start_anyway, draft)
        if request:
            link.record(folder, request)
            self.say(f'request: {request}')
            self.reset_steps(args.request, [path])
        if profile.language:
            self.carry_language(path)
        self.after_open(work, [(path, result['branch'])], result['resumed'], args.request)
        return 0

    # The moves of open --request: the start (or the birth, --new) of the request.

    @staticmethod
    def request_options(args):
        """common.Usage for --start-anyway or --new with no --request, and for both together."""
        new, anyway = getattr(args, 'new', None), getattr(args, 'start_anyway', False)
        if (new is not None or anyway) and not args.request:
            raise common.Usage('--start-anyway and --new go only with --request <name>')
        if new is not None and anyway:
            raise common.Usage('--new makes a new request, eligible by birth: no --start-anyway with it')

    def draft_of(self, text):
        """The physical path of the draft of open --new: a file under the drafts folder, requests/ beside the works
        folder (<works>/../requests/: the root's .work/requests/ when the works are .work/clones), a regular file (no
        symbolic link) with a "# <title>" line, the summary of the request; common.Refused for anything else, nothing
        created."""
        after = 'nothing was created'
        drafts = os.path.realpath(os.path.join(os.path.dirname(self.profile.works), 'requests'))
        folder = os.path.realpath(os.path.dirname(os.path.abspath(text)))
        if not os.path.join(folder, os.path.basename(text)).startswith(drafts + os.sep):
            shown = os.path.relpath(drafts, self.profile.root)
            raise common.Refused(f'--new: the draft is a file under {shown}/: {text}; {after}')
        draft = os.path.realpath(text)
        if os.path.islink(text) or not os.path.isfile(draft):
            raise common.Refused(f'--new: the draft is not a regular file: {text}; {after}')
        try:
            with open(draft, encoding='utf-8', errors='replace') as handle:
                title = requests.draft_title(handle.read())
        except OSError as error:
            raise common.Refused(f'--new: the draft cannot be read: {text}: {error.strerror}; {after}') from error
        if not title:
            raise common.Refused(f'--new: the draft has no "# <title>" line, the summary of the request: {text}; '
                                 f'{after}')  # fmt: skip
        return draft

    def not_pushed(self, name, root):
        """With a data root of its own that has a remote: the refusal of request:<name> when the index of root (the
        remote's branch: its temporary clone, or a copy of it) has no entry of it and the checkout's HEAD has one (a
        commit its remote lacks): a move is made on the remote's branch alone, so it never moves such a request; None
        otherwise (on the remote's branch, written by hand and not committed, or in neither)."""
        data, _, index_py = self.profile.requests_layout()
        spec, options = f'request:{name}', self.profile.index_args
        if data['in'] != 'own' or not self.data_remote() or requests.show(index_py, root, spec, options)[0] != 2:
            return None
        top, rel = self.checkout_top()
        tmp, copy = transition.remote_copy(top, common.rev(top, 'HEAD'), rel, os.path.basename(data['abs']))
        try:
            code = requests.show(index_py, copy, spec, options)[0] if copy else 2
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        if code == 2:
            return None
        remote, branch = self.data_remote(), self.data_branch()
        return (
            f'{spec} is in the checkout of {top} only, not on {remote}/{branch} (a commit not pushed): push it '
            f'first (git -C {top} push {remote} {branch}), then run it again'
        )

    def own_open_move(self, name, draft=None, branch=None, anyway=False):
        """With a data root of its own, what open --request does for the request, read where its transition is made
        (the branch as the remote holds it, branch_copy; a request the branch lacks, written by hand: the data root as
        it is here): 'own' (a start, made once the work's paths are open) for one in to do whose start checks pass on
        the in-progress view (start_viewed; branch: the branch opened, anyway: --start-anyway); None for one in
        progress; common.Refused for any other status, for an index of the requests changed here that cannot be read
        (disk_index_read), for one in to do whose copy written by hand its start would refuse (hand_checked) or whose
        file in progress is here already (doing_absent), and for a request the checkout holds only in a commit its
        remote lacks (not_pushed). With
        draft (--new): 'own' (its birth in progress, born_own) when that branch has no item of its name, no file of its
        name waits or runs and the draft passes the secret scan (draft_scanned); common.Refused otherwise. Refused:
        nothing created."""
        _, statuses, index_py = self.profile.requests_layout()
        if draft is not None:
            files = requests.file_templates(statuses, self.profile.index_config)
            problems = self.branch_copy(lambda copy: requests.birth_problems(
                index_py, copy, name, where=self.where(), files=files, statuses=statuses,
                index_args=self.profile.index_args))  # fmt: skip
            if problems:
                raise transition.refusal(f'request:{name} was not added, nothing was created', problems)
            self.draft_scanned(name, draft)
            return 'own'
        self.disk_index_read(statuses)
        spec = f'request:{name}'
        found = self.branch_copy(lambda copy: [requests.show(index_py, copy, spec, self.profile.index_args),
                                               self.not_pushed(name, copy)])  # fmt: skip
        if len(found) > 1 and found[1]:
            raise common.Refused(f'{found[1]}; nothing was created')
        code, item, _ = found[0] if isinstance(found[0], tuple) else (1, None, '')
        by_hand = not (code == 0 and item)
        item = self.show(spec) if by_hand else item
        status = item.get('status')
        if status == statuses.to_do:
            self.hand_checked(name)
            self.doing_absent(name, statuses)
            self.start_viewed(name, branch, anyway, item if by_hand else None)
            return 'own'
        if status != statuses.doing:
            raise common.Refused(f'request:{name} is in {status}, not {statuses.to_do} or {statuses.doing}: open '
                                 f'--request starts a request in {statuses.to_do}; nothing was created')  # fmt: skip
        return None

    def disk_index_read(self, statuses):
        """open --request with a data root of its own, before any path opens: the index of its requests with a change
        not committed here (its bytes on disk not HEAD's) read as JSON with a list of items; common.Refused naming it
        when it cannot be, nothing created, as the command of today refuses: a start would commit beside an index no
        one can read, then fail on it. The index as HEAD holds it, and a data root that is no repository, are left to
        the checks of the start."""
        data = self.profile.data_root
        rel = os.path.join(statuses.requests, 'index.json')
        raw = self.bytes_of(os.path.join(data['abs'], rel))
        try:
            top, data_rel = self.data_top()
        except common.Refused:
            return
        inside = f'{transition.prefix_of(data_rel)}{statuses.requests}/index.json'
        if raw is None or not raw.strip() or raw == self.blob_bytes(top, f'HEAD:{inside}'):
            return
        try:
            items = json.loads(raw.decode('utf-8')).get('items', [])
            if not isinstance(items, list):
                raise ValueError('its items are no list')
        except (ValueError, AttributeError) as error:
            shown = f'{os.path.basename(data["abs"])}/{rel}'.replace(os.sep, '/')
            raise common.Refused(f'{shown} cannot be read ({error}; {self.profile.command} index check); nothing was '
                                 'created') from error  # fmt: skip

    def hand_checked(self, name):
        """open --request with a data root of its own and the request in to do, before any path opens: what a person
        wrote or edited of it by hand and did not commit (hand_found), checked as its start checks it, so that a
        refusal creates nothing, as the command of today refuses: a path git ignores; each path scanned for secrets
        as it is on disk against the checkout's HEAD (leave.scan_files, the profile's scanner; with no scanner, or
        --dry-run, no scan). common.Refused naming every reason, nothing created."""
        found = self.hand_found(name)
        if found is None:
            return
        top, paths = found[0], found[5] or found[6]
        problems = [f'{path} is ignored by git: a transition commit never carries it' for path in paths
                    if common.git(top, 'check-ignore', '-q', '--', path, check=False).returncode == 0]  # fmt: skip
        head = common.rev(top, 'HEAD')
        if paths and not problems and self.profile.scanner and not self.dry_run and head:
            _, problems = leave.scan_files(top, head, paths, self.profile.scanner, self.warn)
        if problems:
            raise transition.refusal(f'request:{name} was not started, nothing was created', problems)

    def doing_absent(self, name, statuses):
        """open --request with a data root of its own and the request in to do, before any path opens: common.Refused,
        nothing created, when the file of request:<name> in progress is in the data root here already (written by
        hand, or left by a start not committed), as the command of today refuses: its start could only fail on it once
        the work's paths are open."""
        files = requests.file_templates(statuses, self.profile.index_config)
        data = self.profile.data_root['abs']
        rel = files[statuses.doing].replace('{name}', name)
        if os.path.lexists(os.path.join(data, rel)):
            shown = f'{os.path.basename(data)}/{rel}'.replace(os.sep, '/')
            raise common.Refused(f'{shown} exists: that request is in progress (the caller resumes it or starts it '
                                 'over); nothing was created')  # fmt: skip

    def start_viewed(self, name, branch, anyway, hand=None):
        """open --request with a data root of its own and the request in to do, before any path opens: the checks of
        its start (requests.start_problems: in to do, ready, eligible; held only by the person's decision, refused
        without anyway, --start-anyway) on a copy of the data root at what the remote's branch holds that keeps the
        in-progress view (view_checked; the remote fetched again with --prune first, so a branch deleted there holds
        nothing), so a request a work branch of the remote holds in progress, or a notWith in
        progress there, refuses here; hand: the entry of a request written by hand that the branch lacks, put in the
        copy first (with_hand_entry). The warnings are left to the start itself. common.Refused naming every reason,
        nothing created."""
        data, statuses, index_py = self.profile.requests_layout()
        top, rel = self.data_top()
        remote, where = self.data_remote(), self.where()
        local = f'refs/heads/{self.data_branch()}'
        if remote and not self.dry_run:
            # The tracking refs pruned: a branch deleted on the remote holds nothing in progress (a clone would not
            # have it); a fetch that fails leaves them as they are, as branch_copy read them.
            common.git(top, 'fetch', '-q', '--prune', remote, check=False, timeout=120)
        ref = f'refs/remotes/{remote}/{self.data_branch()}' if remote else local
        ref = ref if common.rev(top, ref) else local

        def checks(copy):
            """The checks of the start on the copy."""
            if copy is None:
                return [f'{where} holds no data root {rel}/']
            if hand is not None:
                self.with_hand_entry(copy, hand)
            return requests.start_problems(
                index_py, copy, name, repo=top, data_rel=rel, where=where, run_command='the caller',
                statuses=statuses, index_args=self.profile.index_args, anyway=anyway,
                hint=f'open {branch} --request {name}',
            )  # fmt: skip

        problems = self.view_checked(top, ref, rel, remote, checks)
        if problems:
            raise transition.refusal(f'request:{name} was not started, nothing was created', problems)

    def view_checked(self, top, ref, rel, remote, checks, leave=()):
        """checks(copy) on a copy of the data root at ref of the repository top that keeps the in-progress view
        (transition.view_copy: top's tracking refs of remote, but those of the branches in leave), copy None when ref
        names nothing or holds no data root rel; returns what checks returned. The copy removed after."""
        tmp, copy = transition.view_copy(top, common.rev(top, ref), rel, remote, leave)
        try:
            return checks(copy)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def with_hand_entry(self, copy, item):
        """Writes into a copy of the data root the entry of item, a request written by hand in the data root here that
        the copy's branch lacks, alone beside the copy's own entries (entry_alone), and its file: the checks of a start
        read it there as its transition will (by_hand, carry). Nothing for an item with no path."""
        parts = str(item.get('path', '')).split('/')
        if len(parts) < 3:
            return
        index, own = os.path.join(parts[1], 'index.json'), os.path.join(*parts[1:])
        data = self.profile.data_root['abs']
        target = os.path.join(copy, index)
        alone, _ = self.entry_alone(self.bytes_of(target) or b'', self.bytes_of(os.path.join(data, index)) or b'', item)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, 'wb') as handle:
            handle.write(alone)
        if os.path.isfile(os.path.join(data, own)):
            os.makedirs(os.path.dirname(os.path.join(copy, own)), exist_ok=True)
            shutil.copyfile(os.path.join(data, own), os.path.join(copy, own))

    def draft_scanned(self, name, draft):
        """open --request <name> --new <draft> with a data root of its own, before any path opens: the secret scan of
        the draft, as the file of the request in progress it becomes, on the data root's HEAD, by the profile's
        scanner (leave.scan_source; no scanner: none, as the push of a transition with none). common.Refused, naming
        the draft as shown from the root and never what it holds, for a secret found (what the scanner printed on
        stderr first) or a scan that cannot run: nothing created. With --dry-run: the scan named, not run."""
        scanner = self.profile.scanner
        if not scanner:
            return
        if self.dry_run:
            self.say(f'dry-run: would scan {os.path.relpath(draft, self.profile.root)} for secrets before anything is '
                     'created')  # fmt: skip
            return
        _, statuses, _ = self.profile.requests_layout()
        top, rel = self.data_top()
        head = common.rev(top, 'HEAD')
        files = requests.file_templates(statuses, self.profile.index_config)
        target = transition.prefix_of(rel) + files[statuses.doing].replace('{name}', name)
        shown = os.path.relpath(draft, self.profile.root)
        _, secret, why = leave.scan_source(top, head, target, draft, scanner, self.warn) if head else (None, False, '')
        if secret:
            raise common.Refused(f'{shown} holds a secret (the scan above): take it out, then run it again; nothing '
                                 'was created')  # fmt: skip
        if why:
            raise common.Refused(f'the secret scan of {shown} did not run ({why}): a new request is committed only '
                                 'after the scan passes; run it again once the scan runs; nothing was '
                                 'created')  # fmt: skip

    def remove_if_empty(self, folder):
        """Removes a work folder an open left empty."""
        try:
            os.rmdir(folder)
        except OSError:
            pass

    def start_first(self, path, folder, work, args, draft, result):
        """open --request with a data root kept in the work repository, in the path just opened (not pushed yet): the
        start (or the birth) as the first commit of its branch, then the branch pushed with it; returns the lines of
        that push. Refused, or its push failing: the path removed, nothing left on the remote, common.Refused naming
        why."""
        name = args.request
        try:
            self.start_in_path(path, work, args.branch, name, args.start_anyway, draft)
            lines = life.first_push(path, self.profile.remote, self.profile.programs['git_flow'], result['branch'],
                                    result['resumed'], self.hook_command(), self.push_command(path))  # fmt: skip
            if record.read(path)['pushed'] is None:
                raise common.Refused('\n'.join([*lines, f'{args.branch} could not be pushed: a start another session '
                                                         'cannot see is no start']))  # fmt: skip
        except (common.Refused, common.Usage) as error:
            life.remove_folder(path)
            self.remove_if_empty(folder)
            raise common.Refused(f'{error}\nrequest:{name} was not started; nothing was created') from error
        return lines

    def start_checks(self, index_py, name, where, branch, anyway, draft, say=None):
        """checks(copy) of open --request on a copy of a data root kept in the work repository: those of the birth
        (draft given: no item of its name yet) or of the start (in to do, ready, eligible; --start-anyway for one held
        only by its order or its concurrency); where: how they name the branch read; say: where a warning goes (a
        suggested predecessor out of order), None for none."""
        data, statuses, _ = self.profile.requests_layout()
        options = self.profile.index_args
        if draft is not None:
            files = requests.file_templates(statuses, self.profile.index_config)

            def born(copy):
                """The checks of the birth on the copy."""
                return requests.birth_problems(index_py, copy, name, where=where, files=files, statuses=statuses,
                                               index_args=options)  # fmt: skip

            return born
        command = f'{self.profile.command} open {branch} --request {name}'

        def started(copy):
            """The checks of the start on the copy."""
            return requests.start_problems(
                index_py, copy, name, repo=self.profile.root, data_rel=data['rel'], where=where,
                run_command='the caller', statuses=statuses, index_args=options, say=say, anyway=anyway,
                hint=command, again=command,
            )  # fmt: skip

        return started

    def start_checked(self, name, branch, anyway, draft):
        """open --request with a data root kept in the work repository, before anything is created: the checks of the
        start (or of the birth, draft) on the data root as <remote>/<its branch> holds it, fetched now with --prune
        (not with --dry-run; the root's remote refs alone move: never its files or branches; a branch deleted on the
        remote holds nothing in progress), on a copy that keeps the in-progress view (view_checked;
        the branch opened left out, its own state being the start's), so a request another work branch of the remote
        holds in progress refuses here, by the index program's refusal of the move on that copy, which names the
        branch (requests.in_progress_refusal), and a notWith in progress there holds it. Whether a start is to be made:
        False for a
        request in progress there already (a start made on that branch before the moves went into the work branches),
        said. common.Refused naming every reason, nothing created."""
        data, statuses, index_py = self.profile.requests_layout()
        root, remote = self.profile.root, data['remote'] or self.profile.remote
        after = f'request:{name} was not started; nothing was created'
        prune = [] if self.dry_run else ['--prune']
        done = common.git(root, 'fetch', '-q', *prune, remote, check=False, timeout=120)
        if done.returncode != 0:
            raise common.Refused(f'could not fetch {remote} of {root} ({" ".join(done.stderr.split())}): {after}')
        where = f'{remote}/{data["branch"]}'

        def checked(copy):
            """None for a request in progress on that branch already, else the problems of the checks on the copy."""
            code, item, _ = (
                requests.show(index_py, copy, f'request:{name}', self.profile.index_args) if copy else (2, None, '')
            )
            if draft is None and code == 0 and item.get('status') == statuses.doing:
                return None
            if not copy:
                return [f'{where} holds no data root {data["rel"]}/']
            problems = self.start_checks(index_py, name, where, branch, anyway, draft, say=self.warn)(copy)
            if draft is not None:
                return problems
            options = self.profile.index_args
            return requests.in_progress_refusal(index_py, copy, name, problems, statuses=statuses, index_args=options)

        problems = self.view_checked(root, f'refs/remotes/{where}', data['rel'], remote, checked, leave=(branch,))
        if problems is None:
            self.say(f'request:{name} is in {statuses.doing} on {where} already (started there): no start')
            return False
        if problems:
            raise transition.refusal(f'request:{name} was not started, nothing was created', problems)
        return True

    def start_in_path(self, path, work, branch, name, anyway, draft):
        """The start of request:<name> (draft: its birth in progress, open --new) as a commit of the work branch at
        path, read on the index that branch holds; nothing when it is in progress there already. Pushed by the path's
        hooks, or by the caller. Returns the commit made, or None. common.Refused with every reason, nothing
        written."""
        data, statuses, _ = self.profile.requests_layout()
        index_py = self.path_index(path, 'nothing was created')
        spec, options = f'request:{name}', self.profile.index_args
        root = os.path.normpath(os.path.join(path, data['rel']))
        code, item, _ = requests.show(index_py, root, spec, options)
        if code == 0 and item.get('status') == statuses.doing:
            self.say(f'request:{name} is in {statuses.doing} in {branch} already: no start')
            return None
        checks = self.start_checks(index_py, name, branch, branch, anyway, draft)
        body = f'- in progress: {work}, branch {branch}'
        if draft is not None:
            files = requests.file_templates(statuses, self.profile.index_config)
            operation = requests.birth_operation(index_py, root, name, draft, files=files, statuses=statuses,
                                                 index_args=options)  # fmt: skip
            title = f'chore(requests): add {name}'
            body += f'\n- born in {statuses.doing}, from {os.path.basename(draft)}'
        else:
            operation = requests.move_operation(index_py, root, spec, statuses.doing, options, anyway=anyway)
            title = f'chore(requests): start {name}'
        done = self.branch_move(path, title, operation, checks, body, index_py)
        if done is not None:
            self.say_request(name, statuses.doing, 'in progress)')
        return done

    def start_in_reopened(self, path, work, branch, name, anyway, draft):
        """start_in_path in a path that was open already, after a fetch of its remote, its commit pushed (a push that
        fails: an attention line, the commit stays in the path)."""
        why = life.unfetched(path, self.profile.remote)
        if why:
            raise common.Refused(f'{path}: {self.profile.remote} could not be fetched: {why}; request:{name} was not '
                                 f'started; nothing was changed')  # fmt: skip
        if self.start_in_path(path, work, branch, name, anyway, draft) is not None:
            self.send_or_say(path)

    def send_or_say(self, path):
        """Pushes a work branch path; a push that fails is an attention line naming the push to run."""
        try:
            self.send(path)
            self.say(f'pushed: {record.branch_of(path)}')
        except common.Refused as error:
            self.warn(f'{error}\nattention: committed in {path}, not pushed: {self.push_command(path)}')

    def branch_move(self, path, title, operation, checks, body, index_py, nothing=None, again=None):
        """One move of the index of a data root kept in the work repository, a commit of the work branch at path
        (inbranch.commit), its lines printed. again: the command a person runs again once the files of the move not
        committed in the path are committed or restored; its refusal then names the path (as shown, relative to the
        root). Returns what inbranch.commit returned."""
        data = self.profile.data_root
        branch = record.branch_of(path)
        place = (self.relative(path), again) if again else None
        done = inbranch.commit(path, data['rel'], branch, title, operation, index_py, body=body, checks=checks,
                               agent_marker=self.agent, index_args=self.profile.index_args, say=self.warn,
                               place=place)  # fmt: skip
        if done is None:
            self.say(nothing or f'nothing to move: {title}')
            return None
        self.wrote = True
        if done['said']:
            self.say(done['said'])
        self.say(f'{done["title"]}: {done["sha"][:12]} committed in {branch}')
        return done

    def operation_path(self, given, branch):
        """The work branch path a move of a data root kept in the work repository is committed in, as (path, opened):
        the work given (--work; a path of the root, on a branch of a work type the profile's merge_refused does not
        name); else the work that holds a path on branch; else a new work opened on branch, not pushed (opened True:
        a refusal removes it). An open path is fetched first. common.Refused when it cannot."""
        after = 'nothing was changed'
        if given:
            path = self.work_path(given)
        else:
            work = self.work_on(branch)
            path = self.work_path(work) if work else None
        if path is None:
            root = self.profile.root
            work = self.default_work(branch)
            self.check_work_name(work)
            folder = self.work_folder(work)
            path = self.path_in(folder, root)
            url, _ = self.remote_url(root)
            life.open(
                root, url, branch, path, kind=self.kind_of(root), git_flow=self.profile.programs['git_flow'],
                hook_command=self.hook_command(), remote=self.profile.remote, session=self.session,
                checks=leave.CHECKS, scanner=self.profile.scanner, index_driver=self.index_driver(),
                types=self.profile.types, push_first=False,
            )  # fmt: skip
            record.write(path, source=root)
            self.say(f'opened: {branch} at {path}')
            return path, True
        rec = record.read(path)
        if rec['branch'] is None:
            raise common.Refused(f'{path} is {MERGE_REFUSED["release"]}: a move of the index goes in a work branch; '
                                 f'{after}')  # fmt: skip
        self.merge_type_refused(rec['branch'], after)
        if not os.path.isdir(os.path.join(path, self.profile.data_root['rel'])):
            raise common.Refused(f'{path} holds no data root {self.profile.data_root["rel"]}/: a move of the index '
                                 f'goes in a path of {self.profile.root}; {after}')  # fmt: skip
        why = life.unfetched(path, self.profile.remote)
        if why:
            raise common.Refused(f'{path}: {self.profile.remote} could not be fetched: {why}; {after}')
        return path, False

    def drop_opened(self, path):
        """Removes a path opened for a move of the index that committed nothing (nothing was pushed from it)."""
        folder = os.path.dirname(path)
        life.remove_folder(path)
        self.remove_if_empty(folder)
        self.warn(f'removed: {path} (opened for it, nothing pushed)')

    def move_in_path(self, given, branch, title, build, body='', nothing=None, again=None):
        """A move of a data root kept in the work repository (a drop, an archive, a repair) in the path operation_path
        gives: build(index_py, data) -> (operation, checks) on that path's data root; then pushed, with the path and
        the next step said. again: as branch_move's. A refusal removes a path opened for it (nothing was pushed).
        Returns what inbranch.commit returned."""
        path, opened = self.operation_path(given, branch)
        index_py = self.path_index(path, 'nothing was changed')
        operation, checks = build(index_py, os.path.normpath(os.path.join(path, self.profile.data_root['rel'])))
        try:
            done = self.branch_move(path, title, operation, checks, body, index_py, nothing, again)
        except (common.Refused, common.Usage):
            if opened:
                self.drop_opened(path)
            raise
        if opened and done is None:
            self.drop_opened(path)
            return None
        if opened:
            branch_now = record.branch_of(path)
            for line in life.first_push(path, self.profile.remote, self.profile.programs['git_flow'], branch_now,
                                        False, self.hook_command(), self.push_command(path)):  # fmt: skip
                self.say(line)
        elif done is not None:
            self.send_or_say(path)
        self.say(f'path: {self.relative(path)}')
        if done is not None:
            self.say(f'next: take {record.branch_of(path)} into its base through the merge (the base holds it only '
                     f'then)')  # fmt: skip
        return done

    def repository_given(self, args):
        """The repository open clones: the root (profile repository "root", no --repo) or --repo (repository
        "given"); common.Usage otherwise, or for a repository that is not there."""
        profile = self.profile
        if profile.repository == 'root':
            if args.repo:
                raise common.Usage('the profile clones the root itself: open takes no --repo')
            repo = profile.root
        else:
            if not args.repo:
                raise common.Usage('the profile clones a repository given: open needs --repo <path>')
            repo = profile.path(args.repo)
        if common.physical(repo) is None:
            raise common.Usage(f'no such repository: {repo}')
        return repo

    def way_down(self, branch, kind, repo):
        """The branch a way down goes into (its lower branch): the base the git flow gives the branch. Only a branch
        the git flow creates and open does not (check-create --by flow accepts it, --by open refuses it), whose type
        the profile's merge_refused names as a way down when it names it; common.Usage for any other branch,
        common.Refused when the git flow gives no base."""
        git_flow = self.profile.programs['git_flow']
        code, _, why = common.flow(git_flow, 'check-create', '--by', 'flow', '--kind', kind, branch)
        if code == common.EXIT_USAGE:
            raise common.Usage(why)
        refused = None
        if code != 0:
            refused = f'the git flow refuses it ({why})'
        elif common.flow(git_flow, 'check-create', '--by', 'open', '--kind', kind, branch)[0] == 0:
            refused = 'open creates it: open it with no --by'
        else:
            kind_of = push.flow_type(git_flow, branch)
            named = self.profile.merge_refused.get(kind_of, 'down')
            if named != 'down':
                refused = f"it is {MERGE_REFUSED[named]} (the flow's type {kind_of})"
        if refused:
            raise common.Usage(f'only the way down of a fix opens with --by flow: {branch}: {refused}')
        for remote in (self.profile.remote, ''):
            code, said, why = common.flow(git_flow, 'start', '--repo', repo, '--remote', remote, '--kind', kind,
                                          branch)  # fmt: skip
            if code == 0 and said:
                return said.split()[0]
        raise common.Refused(f'the git flow gives no base for {branch}: {why}; nothing was created')

    def open_way_down(self, args):
        """open <branch> --by flow --fix <work> [--carry <sha>] [--resume]: the path of a way down, a branch only the
        git flow creates, in the work <fix>-to-<lower>; its record keeps fix=<work>; pushed at open; --carry starts
        the merge of the sha there, never committed, its conflicts printed. A path that exists on the branch is
        reopened as open reopens one (the merge of --carry not started)."""
        profile = self.profile
        if args.by != 'flow':
            if args.by is None:
                raise common.Usage('--fix and --carry open the way down of a fix: open <branch> --by flow --fix <work>')
            raise common.Usage(f'open --by takes flow, not {args.by!r}')
        if not args.fix:
            raise common.Usage('open --by flow needs --fix <work of the fix>')
        if not NAME.fullmatch(args.fix):
            raise common.Usage(f'not a work name: {args.fix!r}')
        self.check_work_name(args.fix)
        for given, option in ((args.repos, '--repos'), (args.work, '--work'), (args.request, '--request')):
            if given is not None:
                raise common.Usage(f'open --by flow takes no {option}: the way down of a fix opens one path in the '
                                   f'work <fix>-to-<lower>, linked to no request')  # fmt: skip
        repo = self.repository_given(args)
        kind = self.kind_of(repo)
        lower = self.way_down(args.branch, kind, repo)
        work = f'{args.fix}-to-{lower}'
        # The name is built here: the profile's pattern must take it too, or the way down is refused before any write.
        self.check_work_name(work)
        folder = self.work_folder(work)
        path = self.path_in(folder, repo)
        self.check_source(path, repo)
        sha = None
        if args.carry is not None:
            sha = common.rev(repo, args.carry) if args.carry else None
            if sha is None:
                raise common.Refused(f'--carry {args.carry} is no commit of {repo}; nothing was created')
        reopen = os.path.lexists(path) and self.open_record(path, repo, args.branch) is not None
        url, attention = self.remote_url(repo)
        if reopen:
            self.reopen(path, repo)
            self.record_fix(path, args.fix)
            if profile.language:
                self.carry_language(path)
            if sha:
                self.warn(f'attention: --carry {sha[:12]} is not started: {self.relative(path)} was open already')
            self.after_open(work, [(path, args.branch)], False, None)
            return 0
        if attention:
            self.say(attention)
        if self.dry_run:
            self.say(f'dry-run: would open {args.branch} at {path}, cloned from {repo} ({profile.remote} {url}), the '
                     f'way down of {args.fix} into {lower}')  # fmt: skip
            self.record_fix(path, args.fix)
            if sha:
                self.say(f'dry-run: would start the merge of {sha[:12]} (--no-ff --no-commit), left for the session')
            self.after_open(work, [(path, args.branch)], args.resume, None)
            return 0
        result = life.open(
            repo, url, args.branch, path, kind=kind, git_flow=profile.programs['git_flow'],
            hook_command=self.hook_command(),
            remote=profile.remote, session=self.session, resume=args.resume, checks=leave.CHECKS,
            scanner=profile.scanner, env_files_from=repo if profile.env_files else None,
            index_driver=self.index_driver(), local_start=args.local_start or profile.local_start,
            types=profile.types, by='flow', again=self.push_command(path),
        )  # fmt: skip
        record.write(path, source=repo)
        self.say(f'opened: {result["branch"]} at {path}')
        self.say(f'base: {result["base"]} ({result["start"][:12]}, {result["from"]})')
        for line in result['lines']:
            self.say(line)
        self.record_fix(path, args.fix)
        if profile.language:
            self.carry_language(path)
        if sha:
            self.carry_merge(path, sha)
        self.after_open(work, [(path, result['branch'])], result['resumed'], None)
        return 0

    def open_release(self, args):
        """open --release <target> --at <sha> [--work <w>] [--set <key>=<value>...]: a release path, a checkout of the
        repository with HEAD detached at sha and no local branch, where a session completes a version commit; its
        record (the release section) keeps base and flow=<target>, kind=release and the fields given (keys of the
        profile's record_keys). Pushes nothing. Refused when the work exists."""
        profile = self.profile
        target, at = args.release, args.at
        if args.branch is not None:
            raise common.Usage('open --release takes no branch: a release path has none')
        if not at:
            raise common.Usage('open --release needs --at <sha>, the commit to publish')
        for given, option in ((args.by, '--by'), (args.fix, '--fix'), (args.carry, '--carry'), (args.repos, '--repos'),
                              (args.request, '--request')):  # fmt: skip
            if given is not None:
                raise common.Usage(f'open --release takes no {option}: a release path is one checkout, linked to no '
                                   f'request')  # fmt: skip
        for flag, option in ((args.resume, '--resume'), (args.local_start, '--local-start')):
            if flag:
                raise common.Usage(f'open --release takes no {option}')
        if not NAME.fullmatch(target) or push.flow_type(profile.programs['git_flow'], target) != 'permanent':
            raise common.Usage(f'open --release takes a permanent branch of the git flow: {target!r}')
        fields = self.release_fields(args.fields or [])
        repo = self.repository_given(args)
        work = args.work or f'release-{target}'
        self.check_work_name(work)
        folder = self.work_folder(work)
        if os.path.lexists(folder):
            raise common.Refused(f'{work} is open already: publish it or discard it')
        path = os.path.join(folder, self.path_name(repo))
        url, attention = self.remote_url(repo)
        if attention:
            self.say(attention)
        if self.dry_run:
            self.say(f'dry-run: would open a release path at {path}, cloned from {repo} ({profile.remote} {url}), '
                     f'HEAD detached at {at}, for {target}')  # fmt: skip
            self.say(f'dry-run: would record flow={target} kind={record.RELEASE_KIND}'
                     + ''.join(f' {key}={value}' for key, value in fields.items()))  # fmt: skip
            self.after_open(work, [(path, RELEASE_HEAD)], False, None, release=target)
            return 0
        result = life.open_release(
            repo, url, at, path, target=target, hook_command=self.hook_command(), remote=profile.remote,
            session=self.session, checks=leave.CHECKS, scanner=profile.scanner,
            env_files_from=repo if profile.env_files else None, index_driver=self.index_driver(), fields=fields,
        )  # fmt: skip
        record.write(path, source=repo)
        self.say(f'opened: a release path for {target} at {path}')
        self.say(f'head: {result["sha"]} (detached, no branch; it pushes nothing: its publication does)')
        for line in result['lines']:
            self.say(line)
        for key, value in fields.items():
            self.say(f'recorded: {key}={value}')
        if profile.language:
            self.carry_language(path)
        self.after_open(work, [(path, RELEASE_HEAD)], False, None, release=target)
        return 0

    def release_fields(self, words):
        """The fields --set gives a release path: {key: value} from <key>=<value> words, each key one of the
        profile's record_keys, given once, with a value; common.Usage otherwise."""
        fields = {}
        for word in words:
            key, eq, value = word.partition('=')
            if key not in self.profile.record_keys:
                named = ', '.join(self.profile.record_keys) or 'none'
                raise common.Usage(f"--set takes a key of the profile's record_keys ({named}), not {key!r}")
            if key in record.KEYS or key in record.RELEASE_KEYS:
                raise common.Usage(f'--set {key}: open --release records it itself')
            if not eq or not value:
                raise common.Usage(f'--set {key} needs a value: --set {key}=<value>')
            if key in fields:
                raise common.Usage(f'--set {key} is given twice')
            fields[key] = value
        return fields

    def record_fix(self, path, fix):
        """Records the work of the fix a way down belongs to (fix=<work>, a caller key, the profile's record_keys
        or not); dry-run: says it would."""
        if self.dry_run:
            self.say(f'dry-run: would record fix={fix}')
            return
        profile = self.profile
        if FIX_KEY not in record.keys():
            record.configure((*profile.record_keys, FIX_KEY), profile.legacy_record, write=True, say=self.warn,
                             scanner=profile.scanner)  # fmt: skip
        record.write(path, **{FIX_KEY: fix})
        self.say(f'fix: {fix}')

    def carry_merge(self, path, sha):
        """Starts the merge of sha in the path, never committed, and prints it and its conflicts; common.Refused,
        the path left open, when the merge could not start."""
        try:
            conflicts = life.carry(path, sha)
        except common.Refused as error:
            raise common.Refused(f'{error}; {self.relative(path)} is open, with no merge started') from error
        self.say(f'carry: {sha[:12]} merged, not committed: the session finishes the merge in {self.relative(path)}')
        for name in conflicts:
            self.say(f'conflict: {name}')

    def check_branch(self, branch, kind):
        """The checks of a new work branch before anything is created or moved: the git flow's check-create (by open,
        for the kind), then the profile's branch_types on the word before the first "/" of the name; raises
        common.Usage or common.Refused with the reason."""
        git_flow = self.profile.programs['git_flow']
        code, _, why = common.flow(git_flow, 'check-create', '--by', 'open', '--kind', kind, branch)
        if code != 0:
            raise (common.Usage if code == common.EXIT_USAGE else common.Refused)(why)
        refused = life.type_refused(branch, self.profile.types)
        if refused:
            raise common.Refused(refused)

    def hook_command(self):
        """The command the git hooks of a work branch path exec: this entry's hook, with the profile."""
        return [sys.executable, '-I', '-B', ENTRY, '--profile', self.profile.file, 'hook']

    def push_command(self, path):
        """The command that pushes one work branch path, as a refused push names it: push <work>/<path name>, the
        profile's command before it."""
        folder, name = os.path.split(path)
        return f'{self.profile.command} push {os.path.basename(folder)}/{name}'

    def send(self, path):
        """push.push of a work branch path: the sha pushed."""
        return push.push(path, self.profile.remote, self.profile.programs['git_flow'], self.hook_command(),
                         self.push_command(path))  # fmt: skip

    def index_driver(self):
        """(the index driver library, the index program) of the profile, or None when it names either not."""
        index_py, driver = self.profile.programs['index_py'], self.profile.programs['index_driver_lib']
        return (driver, index_py) if driver and index_py else None

    def work_on(self, branch):
        """The one work holding a path on the branch (its record read, a legacy record adopted first), or None when no
        work does; common.Usage naming them when several do."""
        found = []
        for work, path in self.works():
            try:
                held = record.branch_of(path)
            except common.Refused:
                continue
            if held == branch and work not in found:
                found.append(work)
        if len(found) > 1:
            raise common.Usage(f'{branch} is open in several works ({", ".join(found)}): name one, --work <name>')
        return found[0] if found else None

    def open_record(self, path, repo, branch):
        """The record of a path that exists, for a reopen of branch from repo (a record kept under the profile's
        legacy_record adopted first). common.Refused when it is no work branch path made by open, or is open on another
        branch or from another source; nothing is changed."""
        if not os.path.lexists(os.path.join(path, '.git')):
            raise common.Refused(f'{path} exists already: a work branch is opened in a new path')
        rec = record.read(path)
        if rec['branch'] is None:
            raise common.Refused(f'{path} is a release path, not {branch}: use another <work>')
        if rec['branch'] != branch:
            raise common.Refused(f'{path} is open already on {rec["branch"]}, not {branch}: use another <work>')
        if not rec.get('base'):
            raise common.Refused(f'{path} exists already and {branch} records no base there: not a work branch path '
                                 f'made by open')  # fmt: skip
        source = rec.get('source')
        if source and os.path.realpath(source) != os.path.realpath(repo):
            raise common.Refused(f'{path} is open already on {branch} from {source}, not {repo}: use another <work>')
        return rec

    def relative(self, path):
        """A path as it is shown: relative to the profile's root."""
        return os.path.relpath(path, self.profile.root)

    def reopen(self, path, repo):
        """Reopens a work branch path that exists, open_record having accepted it: the hooks and the index merge
        driver installed again, the source and the profile's scanner recorded, and the session when one is given (with
        none, the one recorded stays); nothing pushed. Prints its line."""
        shown = self.relative(path)
        if self.dry_run:
            self.say(f'dry-run: would reopen {path}: the hooks and the index merge driver installed again, the session '
                     f'recorded')  # fmt: skip
            self.say(f'path: {shown} (already open)')
            return
        hooks.install(path, self.hook_command())
        if self.index_driver():
            life.configure_index_driver(path, *self.index_driver())
        given = {'session': self.session, 'scanner': self.profile.scanner}
        record.write(path, source=repo, **{key: value for key, value in given.items() if value})
        self.say(f'path: {shown} (already open)')

    def record_request(self, folder, request):
        """Records the request in the work folder (dry-run: says it would)."""
        if self.dry_run:
            self.say(f'dry-run: would record {request} in {folder}')
            return
        link.record(folder, request)
        self.say(f'request: {request}')

    def read_repos(self, file):
        """The repositories of a --repos file: a JSON list of paths (absolute, or relative to the profile's root), at
        least one, no duplicate; common.Usage otherwise."""
        try:
            with open(file, encoding='utf-8') as handle:
                data = json.load(handle)
        except (OSError, ValueError) as error:
            raise common.Usage(f'the repositories file cannot be read: {file}: {error}') from error
        if not isinstance(data, list) or not data or not all(isinstance(p, str) and p for p in data):
            raise common.Usage(f'the repositories file is a JSON list of at least one path: {file}')
        repos = [self.profile.path(p) for p in data]
        seen = set()
        for repo in repos:
            real = os.path.realpath(repo)
            if real in seen:
                raise common.Usage(f'a repository is given twice: {repo}')
            seen.add(real)
        return repos

    def check_repo(self, branch, repo, folder, names, resume, local_start):
        """The checks of one repository of open --repos, nothing created: (plan, problems), plan {'repo', 'kind',
        'url', 'path', 'attention', 'reopen'} (attention: the line of a repository with no remote, else None; reopen:
        its path exists, open on the branch from the repository), problems the reasons it is refused ([] when it may
        open). local_start: a remote that cannot be read is no problem, as for the open of one repository: the branch
        starts from the local base, but for a type that waits for the remote (life.stale_start)."""
        profile, git_flow = self.profile, self.profile.programs['git_flow']
        if common.physical(repo) is None:
            return None, ['no such repository']
        kind = self.kind_of(repo)
        problems = []
        code, _, why = common.flow(git_flow, 'check-create', '--by', 'open', '--kind', kind, branch)
        refused = why if code != 0 else life.type_refused(branch, profile.types)
        if refused:
            problems.append(refused)
        path, reopen = None, False
        try:
            path = self.path_in(folder, repo)
            name = os.path.basename(path)
            self.check_source(path, repo)
            if name in names:
                problems.append(f'its path name {name} is the path name of another repository given')
            elif os.path.lexists(path):
                reopen = self.open_record(path, repo, branch) is not None
            names.add(name)
        except common.Refused as error:
            problems.append(str(error).removeprefix('refused: '))
        url, attention = self.remote_url(repo)
        done = common.git(repo, 'ls-remote', '--heads', url, check=False, timeout=60)
        plan = {'repo': repo, 'kind': kind, 'url': url, 'path': path, 'attention': attention, 'reopen': reopen}
        if done.returncode != 0:
            if not local_start:
                return None, [*problems, f'the remote {profile.remote} ({url}) cannot be read']
            if not refused and not reopen:
                try:
                    base, _, origin, _ = life.flow_start(git_flow, repo, '', kind, branch)
                    stale = life.stale_start(repo, profile.remote, kind, git_flow, branch, base, origin)
                    problems += [stale] if stale else []
                except common.Refused as error:
                    problems.append(f'the git flow gives no base for {branch}: {error}')
            return plan, problems
        heads = {line.partition('\t')[2] for line in done.stdout.splitlines()}
        if not refused and not reopen:
            base = None
            for remote in (profile.remote, ''):
                code, said, why = common.flow(git_flow, 'start', '--repo', repo, '--remote', remote, '--kind', kind,
                                              branch)  # fmt: skip
                if code == 0 and said:
                    base = said.split()[0]
                    break
            if base is None or f'refs/heads/{base}' not in heads:
                # The branches of the repository may be older than the remote's: asked again on what the remote has.
                try:
                    life.base_on_remote(repo, url, profile.remote, kind, git_flow, branch)
                except common.Refused as error:
                    lacks = str(error) == life.no_base(profile.remote, base, branch)
                    problems.append(f'the git flow gives no base for {branch}: {why}' if base is None else
                                    f'the base {base} is not on {profile.remote} ({url}), the base of {branch}: create '
                                    f'{base} there first, or choose a branch of another type' if lacks else
                                    str(error))  # fmt: skip
            if f'refs/heads/{branch}' in heads and not resume:
                problems.append(f'{branch} is on {profile.remote} already: choose another slug (or resume it)')
        return plan, problems

    def open_several(self, args):
        """open --repos: every repository checked before anything is created, then each opened in the order of the
        file (a path that exists on the branch reopened); no branch pushed until every path exists; a failure removes
        what this call created."""
        profile = self.profile
        if profile.repository == 'root':
            raise common.Usage('the profile clones the root itself: open takes no --repos')
        repos = self.read_repos(args.repos)
        work = args.work or self.work_on(args.branch) or self.default_work(args.branch)
        self.check_work_name(work)
        folder = self.work_folder(work)
        refusals, plans, names = [], [], set()
        for repo in repos:
            plan, problems = self.check_repo(args.branch, repo, folder, names, args.resume,
                                             args.local_start or profile.local_start)  # fmt: skip
            refusals += [f'refused: {repo}: {problem}' for problem in problems]
            plans.append(plan)
        request, moves, draft = None, None, None
        self.request_options(args)
        readable = bool(args.request)
        if args.request:
            try:
                draft = self.draft_of(args.new) if args.new is not None else None
                # Before any path opens: a data root that is no repository moves nothing.
                self.data_top()
            except common.Refused as error:
                refusals.append(
                    f'refused: {str(error).removeprefix("refused: ").removesuffix("; nothing was created")}'
                )
                readable = False
        if readable:
            try:
                moves = self.own_open_move(args.request, draft, args.branch, args.start_anyway)
                prefix = self.request_prefix()
                request = f'{prefix}/{args.request}.md'
                link.check(folder, request, profile.works, prefix)
            except common.Refused as error:
                reason = str(error).removeprefix('refused: ').removesuffix('; nothing was created')
                named = reason if reason.startswith(f'request:{args.request}') else f'request:{args.request}: {reason}'
                refusals.append(f'refused: {named}')
        if refusals:
            raise common.Refused('\n'.join([*refusals, 'nothing was created']))
        for plan in plans:
            if plan['attention'] and not plan['reopen']:
                self.say(plan['attention'])
        if self.dry_run:
            for plan in plans:
                if plan['reopen']:
                    self.reopen(plan['path'], plan['repo'])
                    continue
                self.say(f'dry-run: would open {args.branch} at {plan["path"]}, cloned from {plan["repo"]} '
                         f'({profile.remote} {plan["url"]}, kind {plan["kind"]})')  # fmt: skip
            if moves:
                self.say(f'dry-run: would commit chore(requests): {"add" if draft else "start"} {args.request} on '
                         f'{self.where()}')  # fmt: skip
            if request:
                self.say(f'dry-run: would record {request} in {folder}')
            self.after_open(work, [(plan['path'], args.branch) for plan in plans], args.resume, args.request)
            return 0
        made_folder = not os.path.isdir(folder)
        opened = []
        for plan in plans:
            try:
                if plan['reopen']:
                    self.reopen(plan['path'], plan['repo'])
                    continue
                result = life.open(
                    plan['repo'], plan['url'], args.branch, plan['path'], kind=plan['kind'],
                    git_flow=profile.programs['git_flow'], hook_command=self.hook_command(),
                    remote=profile.remote, session=self.session, resume=args.resume, checks=leave.CHECKS,
                    scanner=profile.scanner, env_files_from=plan['repo'] if profile.env_files else None,
                    index_driver=self.index_driver(), local_start=args.local_start or profile.local_start,
                    types=profile.types, push_first=False,
                )  # fmt: skip
                record.write(plan['path'], source=plan['repo'])
            except (common.Refused, common.Usage, OSError, subprocess.SubprocessError) as error:
                if not plan['reopen'] and os.path.lexists(plan['path']):
                    opened.append((plan, None))
                self.warn(f'refused: {plan["repo"]}: {str(error).removeprefix("refused: ")}')
                for done, _ in opened:
                    life.remove_folder(done['path'])
                    self.say(f'removed: {done["path"]}')
                if made_folder:
                    try:
                        os.rmdir(folder)
                    except OSError:
                        pass
                raise common.Refused('nothing was pushed') from error
            opened.append((plan, result))
            self.say(f'opened: {result["branch"]} at {plan["path"]}')
            self.say(f'base: {result["base"]} ({result["start"][:12]}, {result["from"]})')
            for line in result['lines']:
                self.say(line)
        for plan, result in opened:
            for line in life.first_push(plan['path'], profile.remote, profile.programs['git_flow'], result['branch'],
                                        result['resumed'], self.hook_command(),
                                        self.push_command(plan['path'])):  # fmt: skip
                self.say(f'{plan["path"]}: {line}')
        if moves:
            self.start_own(args.request, args.branch, args.start_anyway, draft)
        if request:
            link.record(folder, request)
            self.say(f'request: {request}')
            self.reset_steps(args.request, [plan['path'] for plan, _ in opened])
        if profile.language:
            for plan in plans:
                self.carry_language(plan['path'], label=plan['path'])
        # Every path of the file, reopened or opened, in its order; resumed only when an open resumed.
        self.after_open(work, [(plan['path'], args.branch) for plan in plans],
                        any(result['resumed'] for _, result in opened), args.request)  # fmt: skip
        return 0

    def survey(self, work=None):
        """The folders of the works (or the one work given), in name order: [(work, [path...], problem)]. A work
        with its work branch paths (the folders of it holding a .git) has problem None; a folder of the works that
        is no work holding a path (no work name, or no folder of it holding a .git) is ([], its path relative to the
        folder of the works). Folders whose name starts with a dot are none; a work given that is not there: []."""
        if work is not None:
            names = [work] if os.path.isdir(self.work_folder(work)) else []
        elif os.path.isdir(self.profile.works):
            names = [name for name in sorted(os.listdir(self.profile.works))
                     if not name.startswith('.') and os.path.isdir(os.path.join(self.profile.works, name))]  # fmt: skip
        else:
            names = []
        found = []
        for name in names:
            folder = os.path.join(self.profile.works, name)
            children = sorted(os.listdir(folder)) if NAME.fullmatch(name) else []
            paths = [
                os.path.join(folder, child)
                for child in children
                if os.path.lexists(os.path.join(folder, child, '.git'))
            ]
            found.append((name, paths, None if paths else name))
        return found

    def request_line(self, work, paths=()):
        """The request a work records and whether its file is missing: (line or None, missing). The file counts as there
        in the data root of the root, or, with a data root kept in the work repository, in the one of the work's path
        that holds it (step_data; paths: the work's paths), where a request in progress lives until its merge."""
        prefix = self.request_prefix()
        line = link.recorded(self.work_folder(work), prefix) if prefix else None
        if not line:
            return None, False
        top = os.path.dirname(self.profile.data_root['abs'])
        if os.path.isfile(os.path.join(top, line)):
            return line, False
        if not paths or not self.in_work():
            return line, True
        data, _ = self.step_data(list(paths))
        return line, not os.path.isfile(os.path.join(data, line.split('/', 1)[1]))

    def path_states(self, work, paths, refresh):
        """The status of each path of a work: [(path, life.status dict or None, the line of a path that is no work
        branch path or None)]."""
        found = []
        for path in paths:
            try:
                found.append((path, life.status(path, self.profile.remote, refresh=refresh), None))
            except common.Refused:
                found.append((path, None, f'{os.path.relpath(path, self.profile.works)}  not a work branch path'))
        return found

    def status(self, args):
        """status: each work, or the one given; with none, the requests in doing no work records. A folder of the
        works that is no work branch path is said and status goes on; a work given that is not there: "no work
        <work>". --json: one JSON list of the paths (no point is run; the other lines go to stderr)."""
        as_json = getattr(args, 'json', False)
        other = self.warn if as_json else self.say
        surveyed = self.survey(args.work)
        if args.work and not surveyed:
            other(f'no work {args.work}')
        elif not args.work and not any(paths for _, paths, _ in surveyed):
            other(f'no work in {self.profile.works}')
        listed = []
        for work, paths, problem in surveyed:
            if problem:
                other(f'{problem}  not a work branch path')
                continue
            states = self.path_states(work, paths, refresh=not self.dry_run)
            line, missing = self.request_line(work, paths)
            pairs, several = [], len([got for _, got, _ in states if got]) > 1
            for path, got, bad in states:
                if bad:
                    other(bad)
                    continue
                release = got['branch'] is None
                pairs.append((path, RELEASE_HEAD if release else got['branch']))
                if as_json:
                    listed.append({'work': work, 'path': path, 'branch': got['branch'], 'base': got['base'],
                                   'ahead': got['ahead'], 'not_pushed': got['not_pushed'],
                                   'uncommitted': got['uncommitted'], 'in_base': got['in_base'],
                                   'session': got['session'], 'request': line,
                                   'detached': got['detached']})  # fmt: skip
                    if got['merging']:
                        listed[-1]['merging'] = got['merging']
                    if not release and got['held']:
                        listed[-1]['held'] = got['held']
                    if release:
                        listed[-1].update(release=True, flow=got['flow'], head=got['head'],
                                          tags=self.release_tags(got['record']))  # fmt: skip
                    continue
                if release:
                    self.say(self.release_line(path, got))
                    continue
                ahead = 'unknown' if got['ahead'] is None else got['ahead']
                known = '' if got['fetched'] else ', as of the last fetch'
                # A work of several paths names the path on each of its lines.
                named = f'{os.path.basename(path)}: ' if several else ''
                self.say(f'{work}: {got["branch"]} at {path}')
                if got['base']:
                    self.say(f'  {named}base {got["base"]}, ahead {ahead}, not pushed {got["not_pushed"]}, uncommitted '
                             f'{got["uncommitted"]}, in {self.profile.remote}/{got["base"]}: '
                             f'{"yes" if got["in_base"] else "no"}{known}')  # fmt: skip
                else:
                    self.say(f'  {named}base=?, ahead ?, not pushed {got["not_pushed"]}, uncommitted '
                             f'{got["uncommitted"]}, in its base: ?{known}')  # fmt: skip
                self.say(f'  {named}owner={got["session"] or "none"}')
                if got['merging']:
                    self.say(f'  {named}a merge not committed: {got["merging"][:12]} (finish it: commit, or git merge '
                             f'--abort)')  # fmt: skip
                if got['held']:
                    self.say(f'  {named}held: {got["held"][:12]}')
            if as_json or not pairs:
                continue
            self.say(f'  request={line or "none"}{" (missing)" if missing else ""}')
            code = self.point('status', work, pairs)
            if code:
                self.warn(f'attention: status: {work}: exit {code}')
        prefix = self.request_prefix()
        if not args.work and prefix:
            data, statuses, _ = self.profile.requests_layout()
            doing = os.path.join(data['abs'], statuses.requests, statuses.doing)
            for line in link.stale(self.profile.works, doing, prefix):
                other(f'stale: {line} is in {statuses.doing} and no work records it')
        if as_json:
            self.say(json.dumps(listed, indent=2, sort_keys=True))
        return 0

    @staticmethod
    def release_tags(rec):
        """The tags a release path records: its record key tags, else tag (keys of the profile's record_keys), or
        None."""
        return rec.get('tags') or rec.get('tag') or None

    def release_line(self, path, got):
        """The status line of a release path: "<path>  flow=<target> tag=<tags> head=<sha> uncommitted=<n>
        in-<base>=yes|no" (tag=none when it records none; ", as of the last fetch" when it could not fetch)."""
        known = '' if got['fetched'] else ', as of the last fetch'
        return (
            f'{path}  flow={got["flow"]} tag={self.release_tags(got["record"]) or "none"} head={got["head"]} '
            f'uncommitted={got["uncommitted"]} in-{got["base"]}={"yes" if got["in_base"] else "no"}{known}'
        )

    def stop_check(self, args):
        """stop-check: the JSON of a Claude Code Stop hook on stdin; the session's own paths with commits not on the
        remote block the stop, the paths with no owner and such commits are a system message. Always exit 0."""
        try:
            given = json.loads(sys.stdin.read() or '{}')
        except ValueError:
            given = {}
        if not isinstance(given, dict) or given.get('stop_hook_active') is True:
            return 0
        session = given.get('session_id') if isinstance(given.get('session_id'), str) else None
        session = session or self.session
        own, unowned = [], []
        for work, paths, problem in self.survey():
            if problem:
                continue
            for path, got, bad in self.path_states(work, paths, refresh=False):
                # A release path pushes nothing: its publication does; its version commit is never asked to be pushed.
                if bad or not got['not_pushed'] or got['branch'] is None:
                    continue
                head = 'a detached HEAD' if got['detached'] else got['branch']
                said = (f'{path} ({head}): {got["not_pushed"]} commit{"s" if got["not_pushed"] != 1 else ""} not on '
                        f'{self.profile.remote}; push them: push {work}')  # fmt: skip
                if session and got['session'] == session:
                    own.append(said)
                elif not got['session']:
                    unowned.append(said)
        answer = {}
        if own:
            answer.update(decision='block', reason='Commits of this session are not on the remote:\n' + '\n'.join(own)
                          + '\nPush them before you stop, or say why they stay.')  # fmt: skip
        if unowned:
            answer['systemMessage'] = 'Work branch paths with no owner hold commits not on the remote:\n' + '\n'.join(
                unowned
            )
        if answer:
            self.say(json.dumps(answer, sort_keys=True))
        return 0

    def run(self, args):
        """run: a command in the work's path, as the judge of place decides, through the execution record."""
        if not args.argv:
            raise common.Usage('run needs a command after --')
        profile = self.profile
        path = self.work_path(args.work)
        paths = [p for _, p in self.works()]
        run_record = profile.program('run_record')
        guard = profile.program('guard_bash')
        if self.dry_run:
            verdict = place.judge(shlex.join(args.argv), path, path, paths, self.session,
                                  profile.programs['git_flow'], guard, home=profile.home)  # fmt: skip
            for warning in verdict.warnings:
                self.warn(f'warning: {warning}')
            if verdict.outcome != place.RUN:
                raise common.Refused(verdict.reason if verdict.outcome == place.DENY else f'refused: {verdict.reason}')
            self.say(f'dry-run: would run in {path} through the execution record: {shlex.join(args.argv)}')
            return 0
        return run.run(
            path, args.argv, self.session, paths, profile.root, run_record, profile.programs['git_flow'], guard,
            level=args.level, klass=args.klass, index_py=profile.programs['index_py'],
            index_driver_lib=profile.programs['index_driver_lib'], own_path=path, home=profile.home,
            resolve=self.merge_resolver(path),
        )  # fmt: skip

    def push(self, args):
        """push: the work branch of each path of the work, never forced; a work of several paths pushes every path it
        can, exit 1 when any refused. <work>/<path name>: that path alone."""
        paths = [self.push_named(args.work)] if '/' in args.work else self.work_paths(args.work)
        if len(paths) == 1:
            self.push_path(paths[0], '')
            return 0
        code = 0
        for path in paths:
            try:
                self.push_path(path, f' at {path}')
            except common.Refused as error:
                self.warn(f'refused: {path}: {str(error).removeprefix("refused: ")}')
                code = common.EXIT_REFUSED
        return code

    def push_named(self, spec):
        """The path push is given as <work>/<path name>, resolved as run's (work_path); common.Refused naming the
        paths of the work when it does not hold the one named."""
        work, _, name = spec.partition('/')
        names = [os.path.basename(path) for path in self.work_paths(work)]
        if NAME.fullmatch(name) and name not in names:
            raise common.Refused(f'no path {name} in the work {work} ({", ".join(names)}): nothing pushed')
        return self.work_path(spec)

    def push_path(self, path, where):
        """Pushes the work branch of one path (dry-run: says it would); where ends its line."""
        if self.dry_run:
            rec = push.work_branch_of(path, self.profile.programs['git_flow'])
            self.say(f'dry-run: would push {rec["branch"]} from {path} to {self.profile.remote}')
            return
        sha = self.send(path)
        self.say(f'pushed: {record.branch_of(path)} {sha[:12]}{where}')

    def leave(self, args):
        """leave: the checks of what may not leave on the commits of a sha not in the refs given, in a work's path
        (its record's checks and scanner, as push) or in the repository at an absolute path (the record's when it is
        a work branch path, else the profile's); read-only, so --dry-run runs it as usual."""
        if os.path.isabs(args.target):
            path = args.target
            if common.git(path, 'rev-parse', '--git-dir', check=False).returncode != 0:
                raise common.Refused(f'not a repository: {path}: the range cannot be read')
            rec = self.range_record(path)
        else:
            path = self.work_path(args.target)
            rec = record.read(path)
        checks = rec['leave'] if isinstance(rec['leave'], list) else list(leave.CHECKS)
        problems = leave.check_range(path, args.sha, args.refs, checks, rec['scanner'])
        if problems:
            raise common.Refused('\n'.join(problems))
        self.say(f'clean: the commits of {args.sha} not in {" ".join(args.refs)} ({", ".join(checks) or "no check"})')
        return 0

    def range_record(self, path):
        """The checks and scanner of leave in the repository at an absolute path: its record's when exactly one of
        its local branches records a base, or, with none, another key of the record (a work branch path), else the
        profile's. Never adopts a legacy record:
        nothing is written in a repository it only reads."""
        names = common.out(path, 'for-each-ref', '--format=%(refname:short)', 'refs/heads', check=False).splitlines()
        names = [name for name in names if name]
        if len(record.recorded_branches(path, names) or record.keyed_branches(path, names)) == 1:
            return record.read(path)
        return {'leave': None, 'scanner': self.profile.scanner}

    def delete_merged(self, folder):
        """Deletes the merged branches a close left to do beside the folder, the pushes made from the source of each
        URL (the repository its path was cloned from, kept with them; none known, or no longer there: the root), and,
        once a branch is gone from the remote, its tracking ref in that source; returns whether all went."""
        all_gone = True
        sources = life.pending_sources(folder)
        for url, branch, sha in life.pending_deletions(folder):
            if self.dry_run:
                self.say(f'dry-run: would delete {branch} on the remote (merged at {sha[:12]})')
                continue
            source = sources.get(url)
            if not source or not os.path.isdir(source):
                source = self.profile.root
            deleted, line = life.delete_remote_branch(source, url, branch, self.profile.programs['git_flow'], sha=sha)
            self.say(line)
            failed = life.delete_tracking_ref(source, url, self.profile.remote, branch) if deleted else None
            if failed:
                self.warn(f'attention: {self.profile.remote}/{branch} could not be deleted in {source}: it stays; run '
                          f'the close again:\n{failed}')  # fmt: skip
                deleted = False
            all_gone = all_gone and deleted
        if all_gone and not self.dry_run:
            life.forget_deletions(folder)
        return all_gone

    def folder_losses(self, work, paths):
        """The entries of a work folder a removal would lose beside its paths, in name order, each "<name>: not a
        work branch path": with the profile's work_files, every entry that is no path of the work, not its .request
        and matches none of the globs; [] with no work_files in the profile."""
        globs = self.profile.work_files
        if globs is None:
            return []
        folder = self.work_folder(work)
        own = {os.path.basename(path) for path in paths} | {link.RECORD}
        return [f'{name}: not a work branch path' for name in sorted(os.listdir(folder))
                if name not in own and not any(fnmatch.fnmatchcase(name, glob) for glob in globs)]  # fmt: skip

    @staticmethod
    def holds_no_path(folder):
        """Whether a work folder that is there holds no work branch path (what an open cut short leaves)."""
        return os.path.isdir(folder) and not any(
            os.path.lexists(os.path.join(folder, name, '.git')) for name in os.listdir(folder)
        )

    def remove_empty(self, work, word):
        """close and discard of a work folder with no work branch path: removed, its line "<word>: <work>", with no
        point run, when it holds only the component's own .request and files of the profile's work_files;
        common.Refused naming each other entry, with or without work_files, and for a link in the place of the folder,
        which is never followed."""
        folder = self.work_folder(work)
        if os.path.islink(folder):
            raise common.Refused(f'{folder} is a link, not a work folder: it is not followed; {work} was not {word}')
        globs = self.profile.work_files or []
        beside = [name for name in sorted(os.listdir(folder)) if name != link.RECORD
                  and not any(fnmatch.fnmatchcase(name, glob) for glob in globs)]  # fmt: skip
        if beside:
            raise common.Refused('\n'.join([f'refused: {work} was not {word}: {folder} holds no work branch path, and '
                                            'this would be lost:', *(f'  - {name}' for name in beside)]))  # fmt: skip
        if word == 'discarded':
            self.put_back_or_stop(work, self.to_put_back(work))
        # Read before the folder, and its .request, go.
        request = self.request_of(work)
        if self.dry_run:
            self.say(f'dry-run: would remove {folder}')
        elif not life.remove_folder(folder):
            raise common.Refused(f'{folder} could not be removed in full: run the command again')
        else:
            self.say(f'{word}: {work}')
        attention = self.still_in_progress(request) if word == 'closed' else None
        if attention:
            self.warn(attention)
        if life.pending_deletions(folder):
            return 0 if self.delete_merged(folder) else 1
        return 0

    def still_in_progress(self, name):
        """The attention line of a closed work whose request is still in doing, or None (no request, no requests in
        the profile, or an index that cannot say)."""
        if not name:
            return None
        try:
            _, statuses, _ = self.profile.requests_layout()
            status = self.show(f'request:{name}').get('status')
        except (common.Refused, common.Usage):
            return None
        if status != statuses.doing:
            return None
        return (f'attention: request:{name} is still in progress ({statuses.doing}): merged records its merge; until '
                'then status lists it as stale')  # fmt: skip

    def close(self, args):
        """close: the work removed when nothing would be lost, its merged branch deleted on the remote, with its
        tracking ref in the repository it was cloned from."""
        folder = self.work_folder(args.work)
        if not os.path.isdir(folder):
            if life.pending_deletions(folder):
                self.delete_merged(folder)
                return 0
            raise common.Refused(f'no work {args.work} in {self.profile.works}')
        if self.holds_no_path(folder):
            return self.remove_empty(args.work, 'closed')
        paths = self.work_paths(args.work)
        gots = [(path, life.close(path, self.profile.remote, refresh=not self.dry_run)) for path in paths]
        beside = self.folder_losses(args.work, paths)
        if beside or any(got['lose'] for _, got in gots):
            lines = [f'refused: closing {args.work} would lose (nothing was closed):']
            for path, got in gots:
                if len(paths) == 1:
                    lines += [f'  - {reason}' for reason in got['lose']]
                elif got['lose']:
                    lines += [f'  {path}:', *(f'    - {reason}' for reason in got['lose'])]
            lines += [f'  - {reason}' for reason in beside]
            raise common.Refused('\n'.join(lines))
        pairs = [(path, record.judged(path) or RELEASE_HEAD) for path in paths]
        # Read before the folder, and its .request, go.
        request = self.request_of(args.work)
        if self.dry_run:
            self.before_close(args.work, pairs)
            self.say(f'dry-run: would remove {folder}')
            for _, got in gots:
                for _, branch in got['delete']:
                    self.say(f'dry-run: would delete {branch} on the remote (it is merged)')
            attention = self.still_in_progress(request)
            if attention:
                self.warn(attention)
            return 0
        sources, deletions = {}, []
        for path, got in gots:
            source = record.read(path).get('source')
            for url, branch in got['delete']:
                sources[url] = source
                deletions.append((url, branch, got['sha']))
        if deletions and not life.remember_deletions(folder, deletions, sources):
            raise common.Refused(f'the deletions to do could not be kept beside {folder}: nothing was closed')
        self.before_close(args.work, pairs)
        if not life.remove_folder(folder):
            raise common.Refused(f'{folder} could not be removed in full: run close again')
        self.say(f'closed: {args.work}')
        attention = self.still_in_progress(request)
        if attention:
            self.warn(attention)
        return 0 if self.delete_merged(folder) else 1

    def held(self, args):
        """held: records in the record of the path named the commit of its base that holds its branch's change
        through another commit (a squash merge), and the commit the branch is at now: close counts the branch in its
        base while it stays there (life.held_tip). common.Usage for a sha that names no commit of the repository;
        common.Refused for a release path (no branch)."""
        path = self.work_path(args.work)
        branch = record.branch_of(path)
        if branch is None:
            raise common.Refused(f'{path} is a release path: it has no branch a base could hold')
        sha = None if args.sha.startswith('-') else common.rev(path, args.sha)
        if not sha:
            raise common.Usage(f'not a commit of the repository at {path}: {args.sha}')
        tip = common.rev(path, f'refs/heads/{branch}')
        if self.dry_run:
            self.say(f'dry-run: would record held: {path} {sha[:12]} ({branch} at {tip[:12]})')
            return 0
        record.write(path, **{'held': sha, 'held-tip': tip})
        self.say(f'held: {path} {sha[:12]}')
        return 0

    def to_put_back(self, work):
        """The request of a work a discard puts back, judged before anything is deleted, or None: no request, or one
        whose file is no longer in the doing folder (it moved on, or was moved or deleted by hand), left as it is, one
        line. common.Refused, naming the file and the index status, when its file is in that folder and the index does
        not say doing, or a file of its name is in the to do folder already: nobody could put it back once its work is
        gone."""
        name = self.request_of(work)
        if not name:
            return None
        data, statuses, index_py = self.profile.requests_layout()
        code, item, said = requests.show(index_py, data['abs'], f'request:{name}', self.profile.index_args)
        status = item.get('status') if code == 0 else None
        held = f'is in {status} in the index' if code == 0 else f'is not in the index ({said})'
        files = requests.file_templates(statuses, self.profile.index_config)
        file, back = (files[key].replace('{name}', name) for key in (statuses.doing, statuses.to_do))
        top = os.path.basename(data['abs'])
        if not os.path.lexists(os.path.join(data['abs'], file)):
            if code == 0 and status != statuses.doing:
                self.say(f'request:{name} is in {status}: left as it is')
            else:
                self.warn(f'attention: request:{name} {held}, and {top}/{file} is not there: left as it is')
            return None
        if status != statuses.doing:
            raise common.Refused(f'request:{name} {held}, and its file is still in {statuses.doing}: {top}/{file}: it '
                                 f'cannot be put back; make the two agree first\n{work} was not deleted')  # fmt: skip
        if os.path.lexists(os.path.join(data['abs'], back)):
            raise common.Refused(f'request:{name} {held} ({top}/{file}), and {top}/{back} exists already: it cannot be '
                                 f'put back; move one of the two away first\n{work} was not deleted')  # fmt: skip
        return name

    def in_work(self):
        """Whether the profile's data root is kept in the work repository (in work)."""
        data = self.profile.data_root
        return data is not None and data['in'] == 'work' and self.profile.statuses is not None

    def put_back_in_branch(self, work, paths):
        """With a data root kept in the work repository: the request the work links, in progress in the index of
        its branch, put back to to do by a commit of that branch, pushed, before anything is deleted. Nothing when the
        work links none or its branch does not hold it in progress (said). common.Refused, saying the work was not
        deleted, when the commit or its push is refused."""
        name = self.request_of(work)
        if not name:
            return
        data, statuses, _ = self.profile.requests_layout()
        holders = [path for path in paths if os.path.isdir(os.path.join(path, data['rel']))
                   and record.branch_of(path) is not None]  # fmt: skip
        if not holders:
            self.warn(f'attention: request:{name}: no path of {work} holds {data["rel"]}/: left as it is')
            return
        path = holders[0]
        spec = f'request:{name}'
        index_py = self.path_index(path, f'{work} was not deleted')
        root = os.path.normpath(os.path.join(path, data['rel']))
        code, item, said = requests.show(index_py, root, spec, self.profile.index_args)
        branch = record.branch_of(path)
        if code != 0 or item.get('status') != statuses.doing:
            held = f'is in {item.get("status")}' if code == 0 else f'is not in the index ({said})'
            self.say(f'request:{name} {held} in {branch}: left as it is')
            return
        title = f'chore(requests): put back {name}'
        if self.dry_run:
            self.say(f'dry-run: would commit {title} in {branch} and push it')
            return

        def checks(copy):
            """The checks of a put back on the copy of the branch's data root."""
            return requests.put_back_problems(index_py, copy, name, where=branch, statuses=statuses,
                                              index_args=self.profile.index_args)  # fmt: skip

        operation = requests.move_operation(index_py, root, spec, statuses.to_do, self.profile.index_args)
        try:
            self.branch_move(path, title, operation, checks, f'- discarded: {work}', index_py, again='discard')
            self.send(path)
        except (common.Refused, common.Usage) as error:
            raise common.Refused(f'{error}\nrequest:{name} was not put back; {work} was not deleted') from error
        self.say(f'pushed: {branch}')
        self.say_request(name, statuses.to_do, f'{statuses.to_do} again, in {branch}; its base gets it with that '
                                               f'branch)')  # fmt: skip
        self.say_base_doing(path, name, index_py)

    def say_base_doing(self, path, name, index_py):
        """After the put back of request:<name> in the work branch at path: the attention line, on stdout, when
        <remote>/<base> of the path (as last fetched) holds it in progress, read by index_py (the path's): a start made
        there before the moves went into the work branches, which the base keeps until a branch holding the put back
        enters it."""
        data, statuses, _ = self.profile.requests_layout()
        base, remote = record.read(path)['base'], self.profile.remote
        tip = common.rev(path, f'refs/remotes/{remote}/{base}') if base else None
        tmp, copy = transition.remote_copy(path, tip, data['rel'], os.path.basename(data['abs']))
        try:
            code, item, _ = (
                requests.show(index_py, copy, f'request:{name}', self.profile.index_args) if copy else (2, None, '')
            )
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        if code == 0 and item.get('status') == statuses.doing:
            self.say(f'attention: request:{name} is in {statuses.doing} on {remote}/{base} (started there before the '
                     f'moves went into the branches): {base} keeps it in {statuses.doing} until a branch holding its '
                     f'put back enters it by the merge')  # fmt: skip

    def put_back_or_stop(self, work, name):
        """put_back (in a temporary clone of the remote of a data root of its own, own_clone); its refusal says that the
        work was not deleted, and names the file of the request. No request: nothing."""
        if not name:
            return
        try:
            with self.own_clone():
                self.put_back(name)
        except (common.Refused, common.Usage) as error:
            raise common.Refused(f'{error}\nrequest:{name} was not put back ({self.request_prefix()}/{name}.md); '
                                 f'{work} was not deleted') from error  # fmt: skip

    def put_back(self, name):
        """Puts request:<name> (to_put_back; None: nothing) back to to do, a transition commit."""
        if not name:
            return
        data, statuses, index_py = self.profile.requests_layout()

        def checks(copy):
            """The checks of a put back on the copy of the data root."""
            return requests.put_back_problems(index_py, copy, name, where=self.where(), statuses=statuses,
                                              index_args=self.profile.index_args)  # fmt: skip

        if self.dry_run:
            problems = self.data_problems(checks)
            if problems:
                raise transition.refusal(f'chore(requests): put back {name}: nothing would be committed', problems)
            self.say(f'dry-run: would commit chore(requests): put back {name} on {self.where()}')
            return
        operation = requests.move_operation(index_py, data['abs'], f'request:{name}', statuses.to_do,
                                            self.profile.index_args)  # fmt: skip
        if self.transition(f'chore(requests): put back {name}', operation, checks) is not None:
            self.say_request(name, statuses.to_do, f'{statuses.to_do} again)')

    def discard(self, args):
        """discard: the work removed whatever it holds, its request put back; its branch stays on the remote."""
        folder = self.work_folder(args.work)
        if self.holds_no_path(folder):
            return self.remove_empty(args.work, 'discarded')
        paths = self.work_paths(args.work)
        try:
            branches = [(path, record.judged(path) or RELEASE_HEAD) for path in paths]
        except common.Refused as error:
            raise common.Refused(f'{error}\n{args.work} was not deleted') from error
        if self.in_work():
            self.put_back_in_branch(args.work, paths)
            name = None
        else:
            name = self.to_put_back(args.work)
        released = {path for path in paths if record.branch_of(path) is None}
        for path in paths:
            named = f'{path}: ' if len(paths) > 1 else ''
            for reason in life.close(path, self.profile.remote, refresh=not self.dry_run)['lose']:
                self.say(f'{"dry-run: would lose" if self.dry_run else "lost"}: {named}{reason}')
        for reason in self.folder_losses(args.work, paths):
            self.say(f'{"dry-run: would lose" if self.dry_run else "lost"}: {reason}')
        self.put_back_or_stop(args.work, name)
        self.before_close(args.work, branches)
        if self.dry_run:
            self.say(f'dry-run: would remove {folder}')
            return 0
        if not life.remove_folder(folder):
            raise common.Refused(f'{folder} could not be removed in full: run discard again')
        if len(paths) == 1 and not released:
            branch = branches[0][1]
            self.say(f'discarded: {args.work}; {branch} stays on the remote when it is there (open {branch} --resume)')
            return 0
        self.say(f'discarded: {args.work}')
        for path, branch in branches if len(paths) > 1 else []:
            if path in released:
                self.say(f'  {path}: a release path, nothing on the remote')
                continue
            self.say(f'  {path}: {branch} stays on the remote when it is there')
        return 0

    def start_over(self, args):
        """start-over: every path checked (the remote holds its branch at the sha it pushed last, or no longer holds
        it) and the request line one that can be committed (start_over_ready, a data root of its own), then each
        branch deleted on its remote under a lease on that sha, the line written, the work removed; the request stays
        in doing. Nothing is deleted unless every path passes."""
        paths = self.work_paths(args.work)
        git_flow, remote = self.profile.programs['git_flow'], self.profile.remote
        several = len(paths) > 1
        found, refusals = [], []
        for path in paths:
            try:
                record.judged(path)
                found.append((path, life.start_over(path, remote, git_flow)))
            except common.Refused as error:
                said = str(error).removeprefix('refused: ')
                refusals.append(f'refused: {path}: {said}' if several else said)
        if refusals:
            raise common.Refused('\n'.join(refusals + ['nothing was deleted on any remote; the work stays']))
        name = self.request_of(args.work)
        marks = bool(name) and self.start_over_marks(name)
        # The line of the request is a transition: with a data root of its own, made in a temporary clone of its
        # remote, cloned before anything is deleted.
        with self.own_clone() if marks else contextlib.nullcontext():
            return self.start_over_paths(args, found, name, marks)

    def start_over_paths(self, args, found, name, marks):
        """start_over once every path passed (found: [(path, life.start_over's answer)]): the request line checked
        (marks), each branch deleted on its remote under its lease, the line written, the work removed."""
        folder = self.work_folder(args.work)
        paths = [path for path, _ in found]
        remote = self.profile.remote
        several = len(paths) > 1
        if marks:
            self.start_over_ready(name)
        for path in paths:
            named = f'{path}: ' if several else ''
            for reason in life.close(path, remote, refresh=not self.dry_run)['lose']:
                self.say(f'{"dry-run: would lose" if self.dry_run else "lost"}: {named}{reason}')
        if self.dry_run:
            for path, got in found:
                named = f'{path}: ' if several else ''
                if got['held']:
                    self.say(f'dry-run: would delete {named}{got["branch"]} on the remote (lease {got["held"][:12]})')
                else:
                    self.say(f'{named}not on the remote: {got["branch"]}')
            if marks:
                self.say(f'dry-run: would commit chore(requests): start over {name} on {self.where()}')
            self.before_close(args.work, [(path, got['branch']) for path, got in found])
            self.say(f'dry-run: would remove {folder}')
            return 0
        for path, got in found:
            named = f'{path}: ' if several else ''
            branch = got['branch']
            if not got['held']:
                self.say(f'{named}not on the remote: {branch}')
            elif life.leased_deletion(path, remote, branch, got['held']):
                self.say(f'{named}deleted on the remote: {branch} (lease {got["held"][:12]})')
            else:
                raise common.Refused(
                    f'{named}{branch} moved on the remote during the start over, or its deletion failed: it stays; '
                    f'the work stays; run the start over again to see why'
                )
        if marks:
            self.started_over(name)
        self.before_close(args.work, [(path, got['branch']) for path, got in found])
        if not life.remove_folder(folder):
            raise common.Refused(f'{folder} could not be removed in full: run start-over again')
        branch = found[0][1]['branch']
        slug = branch.partition('/')[2]
        command = f'open {branch}'
        # Under a dated default, open with no --work would name another work: the work is always given then.
        if args.work != slug or self.profile.work_name['default'] == 'date-slug':
            command += f' --work {args.work}'
        if several:
            command += ' --repos <file>'
        if name:
            command += f' --request {name}'
        state = f'; request:{name} stays in progress' if name else ''
        self.say(f'started over: {args.work}{state}')
        self.say(f'next: {command}')
        return 0

    def start_over_marks(self, name):
        """Whether a start over writes its line in the file of request:<name>: a data root of its own, and a
        "## Stopped" section with no such line after it. A request the index cannot show: True, so start_over_ready
        says why."""
        if not self.profile.data_root or self.profile.data_root['in'] != 'own':
            return False
        data, _, index_py = self.profile.requests_layout()
        code, item, _ = requests.show(index_py, data['abs'], f'request:{name}', self.profile.index_args)
        if code != 0:
            return True
        return requests.awaits_discarded_line(os.path.join(os.path.dirname(data['abs']), item.get('path', '')))

    def start_over_ready(self, name):
        """common.Refused before any deletion when the commit of started_over could not be made: the data root on no
        branch, the request not in its index, an index.json or the file of the request with changes not committed in
        the checkout (checkout_top)."""
        data, _, index_py = self.profile.requests_layout()
        self.data_branch()
        top, rel = self.checkout_top()
        spec = f'request:{name}'
        code, _, said = requests.show(index_py, data['abs'], spec, self.profile.index_args)
        problems = [f'{spec}: {said}'] if code != 0 else []
        changed = transition.status_map(top)
        files = {*transition.index_files(changed, rel),
                 *transition.own_paths(top, rel, [spec], index_py, None, self.profile.index_args)}  # fmt: skip
        dirty = sorted(files & {*changed})
        problems += [f'{path} has changes not committed: commit it by path first' for path in dirty]
        if problems:
            problems.append('nothing was deleted on any remote; the work stays')
            raise transition.refusal(f'chore(requests): start over {name}: nothing would be committed', problems)

    def started_over(self, name):
        """The transition commit "chore(requests): start over <name>" on a data root of its own: the line
        "Discarded on <date>: started over." written into the request file after its last "## Stopped" section."""
        data, _, index_py = self.profile.requests_layout()
        spec = f'request:{name}'
        line = f'Discarded on {datetime.date.today().isoformat()}: started over.'

        def operation(move):
            """Writes the line into the request file; its shape: the item, edited, not moved."""
            move.items = [spec]
            code, item, said = requests.show(index_py, data['abs'], spec, self.profile.index_args)
            if code != 0:
                raise common.Refused(f'{spec}: {said}')
            file = os.path.join(os.path.dirname(data['abs']), item.get('path', ''))
            requests.add_discarded_line(file, line)
            move.shape = [spec, '--edited']

        self.transition(f'chore(requests): start over {name}', operation, None)

    def by_hand(self, name):
        """What a person wrote or edited by hand of request:<name> and did not commit, on a data root of its own, read
        in its checkout (checkout_top): (new, edited), paths relative to its repository. new: the request's file and
        the index.json of its collection, when HEAD has no entry of the request (they go in the commit add_by_hand
        makes: the file and, of the index, that entry alone); edited: the request's file, when HEAD has its entry and
        the file is changed (a start commits it first, add_by_hand too; a merged takes it in the move itself). Both made
        ready for the commit (carry). ([], []) for a data root inside the work repository, or nothing of the request
        uncommitted. A branch with no index yet has no entry: the index.json written by hand is its first one. Any
        other change of the index.json, of another entry or of the entry of a request HEAD has, may be another
        session's: it never stops the move and never goes into its commit. common.Refused, nothing written, for a
        request whose entry HEAD has and whose file it does not (it is committed by path first)."""
        found = self.hand_found(name)
        if found is None:
            return [], []
        top, spec, file, index, item, new, edited = found
        if (new or edited) and not self.dry_run:
            self.carry(top, spec, file, index if new else None, item)
        return new, edited

    def hand_found(self, name):
        """What by_hand reads, nothing set aside: None for a data root inside the work repository or a request with
        no path; else (the checkout's repository, the spec, the request's file, the index.json of its collection, its
        entry as the index here holds it or None, new, edited), paths relative to that repository. common.Refused as
        by_hand, nothing written."""
        data, _, index_py = self.profile.requests_layout()
        if data['in'] != 'own':
            return None
        spec, options = f'request:{name}', self.profile.index_args
        top, rel = self.checkout_top()
        name_of = os.path.basename(data['abs'])
        tmp, copy = transition.remote_copy(top, common.rev(top, 'HEAD'), rel, name_of)
        try:
            code, was, _ = requests.show(index_py, copy, spec, options) if copy else (2, None, '')
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        known = code != 2  # 1: an entry whose file HEAD does not have
        code, now, _ = requests.show(index_py, os.path.normpath(os.path.join(top, rel)), spec, options)
        item = now if code == 0 else was if known else None
        parts = str((item or {}).get('path', '')).split('/')
        if len(parts) < 3:
            return None
        prefix = transition.prefix_of(rel)
        file, index = prefix + '/'.join(parts[1:]), f'{prefix}{parts[1]}/index.json'
        status = transition.status_map(top)
        if known and file in status and common.git(top, 'cat-file', '-e', f'HEAD:{file}', check=False).returncode != 0:
            raise common.Refused(f'{file} is not committed: commit it by path first; nothing was changed')
        changed = file in status or common.git(top, 'check-ignore', '-q', '--', file, check=False).returncode == 0
        if known:
            new, edited = [], [file] if changed else []
        else:
            new, edited = ([file, index] if changed or index in status else []), []
        return top, spec, file, index, (now if code == 0 else None), new, edited

    def add_by_hand(self, name, paths, known=False, body=None):
        """The commit "chore(requests): add <name>" made right before the move of a request written by hand (paths, from
        by_hand): its file and its index entry alone, or, known to the branch, its edited file alone; scanned for
        secrets first, checked by the index program's shape (--add, --edited). body: its body (None: the line saying
        which). A transition.Written, or None when there is nothing to add."""
        if not paths:
            return None
        spec = f'request:{name}'

        def operation(move):
            """Writes nothing: the person's files are the move; its shape."""
            move.items = [spec]
            move.shape = [spec, '--edited' if known else '--add']

        if body is None:
            written = '- the request file and its index entry, written by hand, scanned for secrets first'
            body = requests.EDITED if known else written
        return transition.Written(f'chore(requests): add {name}', operation, body, tuple(paths))

    def say_by_hand(self, name, new, edited):
        """The dry-run lines of what by_hand found: new, what goes in a commit of its own first; edited, what goes in
        the commit of the move."""
        if new:
            self.say(f'dry-run: would scan {", ".join(new)} for secrets and commit chore(requests): add {name} on '
                     f'{self.where()}')  # fmt: skip
        if edited:
            self.say(f'dry-run: would scan {", ".join(edited)} for secrets, its edit in the commit of the move')

    def start(self, args):
        """start: the transition commit that moves a request to doing (after the commit of its file and index entry
        written by hand, with a data root of its own). --branch: the branch the request will run on, checked as open
        checks a new one before anything moves, named in the body, and the open to run next printed."""
        data, statuses, index_py = self.profile.requests_layout()
        name = self.given_request(args.name)
        if data['in'] == 'work':
            raise common.Usage(f'a request of a data root kept in the work repository starts in its work branch, '
                               f'never on {data["branch"]}: {self.profile.command} open <type>/<slug> --request '
                               f'{name} [--start-anyway]')  # fmt: skip
        if args.branch:
            self.check_branch(args.branch, self.kind_of(self.profile.root))
        with self.own_clone():
            return self.start_request(name, args.branch, args.start_anyway)

    def start_request(self, name, branch, anyway, then=True):
        """The transition commit of a start of request:<name> (start, open --request with a data root of its own);
        branch: the branch it runs on, named in the body, or None. then: the open to run next printed."""
        data, statuses, index_py = self.profile.requests_layout()
        body = f'- in progress on the branch {branch}' if branch else ''
        top, rel = self.data_top()
        problem = self.not_pushed(name, data['abs']) if self.in_clone else None
        if problem:
            raise common.Refused(f'{problem}; nothing was changed')
        new, edited = self.by_hand(name)
        if self.dry_run:
            self.say_by_hand(name, new or edited, [])
        if self.dry_run and new:
            self.say(f'dry-run: would commit chore(requests): start {name} on {self.where()}')
            self.next_open(name, branch)
            return 0

        def checks(copy):
            """The checks of a start on the copy of the data root."""
            return requests.start_problems(
                index_py, copy, name, repo=top, data_rel=rel, where=self.where(), run_command='the caller',
                statuses=statuses, index_args=self.profile.index_args, say=self.warn, anyway=anyway,
                hint=f'start {name}' if then else f'open {branch} --request {name}',
            )  # fmt: skip

        title = f'chore(requests): start {name}'
        if self.dry_run:
            problems = self.data_problems(checks)
            if problems:
                raise transition.refusal(f'{title}: nothing would be committed', problems)
            self.say(f'dry-run: would commit {title} on {self.where()}')
            self.next_open(name, branch)
            return 0
        operation = requests.move_operation(index_py, data['abs'], f'request:{name}', statuses.doing,
                                            self.profile.index_args, anyway=anyway)  # fmt: skip
        first = self.add_by_hand(name, new or edited, known=bool(edited))
        if self.transition(title, operation, checks, body=body, first=first) is not None and then:
            self.next_open(name, branch)
        return 0

    def start_own(self, name, branch, anyway, draft=None):
        """open --request with a data root of its own and the request in to do: its start, a transition commit made
        in a temporary clone of the data root's remote (own_clone), once the work's paths are open; with draft (--new),
        its birth in progress instead (born_own). Refused: exit 1, the paths stay open, the request is not linked,
        nothing of the data root changed."""
        try:
            with self.own_clone():
                if draft is not None:
                    self.born_own(name, branch, draft)
                else:
                    self.start_request(name, branch, anyway, then=False)
        except common.Refused as error:
            done = 'added' if draft is not None else 'started'
            raise common.Refused(f'{error}\nrequest:{name} was not {done}: the paths of the work stay open; run the '
                                 f'same open --request again') from error  # fmt: skip
        self.say_request(name, self.profile.statuses.doing, 'in progress)')

    def born_own(self, name, branch, draft):
        """The birth of request:<name> in progress from draft (open --request --new) on a data root of its own: one
        transition commit "chore(requests): add <name>" that adds its file and its entry straight in progress, never
        through to do, pushed when the data root has a remote; branch: the branch it runs on, named in the body."""
        data, statuses, index_py = self.profile.requests_layout()
        files = requests.file_templates(statuses, self.profile.index_config)
        options = self.profile.index_args

        def checks(copy):
            """The checks of the birth on the copy of the data root."""
            return requests.birth_problems(index_py, copy, name, where=self.where(), files=files, statuses=statuses,
                                           index_args=options)  # fmt: skip

        operation = requests.birth_operation(index_py, data['abs'], name, draft, files=files, statuses=statuses,
                                             index_args=options)  # fmt: skip
        body = '\n'.join([*([f'- in progress on the branch {branch}'] if branch else []),
                          f'- born in {statuses.doing}, from {os.path.basename(draft)}'])  # fmt: skip
        self.transition(f'chore(requests): add {name}', operation, checks, body=body)

    # A data root of its own with a remote: every transition in a temporary clone of that remote.

    @contextlib.contextmanager
    def own_clone(self):
        """With a data root of its own whose repository has the remote, and no --dry-run: the body runs with the data
        root of a temporary clone of that remote, on its branch as the remote holds it (own_clone_of), so every
        transition commit is made and pushed from there, and nothing of it stays when it is refused; then, when one was
        made, the checkout follows (follow_checkout). Nothing of the checkout goes into the clone, neither a commit the
        remote lacks nor a change not committed, but what a person wrote by hand of the request moved (by_hand,
        carry). Anything else: the body runs on the data root as it is. Nested calls clone once."""
        data = self.profile.data_root
        if self.in_clone or self.dry_run or data is None or data['in'] != 'own' or not self.data_remote():
            yield
            return
        top, rel = self.data_top()
        branch, remote = self.data_branch(), self.data_remote()
        head = common.out(top, 'symbolic-ref', '-q', '--short', 'HEAD', check=False) or 'a detached HEAD'
        if head != branch:
            raise common.Refused(f'{top}: the repository is on {head}, not {branch}: a transition of its data root '
                                 f'goes on {branch}, checked out there; nothing was changed')  # fmt: skip
        tmp, clone = self.own_clone_of(top, branch, remote)
        self.profile.data_root = {**data, 'repo': clone, 'abs': os.path.normpath(os.path.join(clone, rel)),
                                  'branch': branch}  # fmt: skip
        self.in_clone, self.shown, self.carried = True, (clone, top), {}
        settled = {}
        try:
            yield
            left = transition.status_map(clone)
            settled = {path: blob for path, blob in self.carried.items() if path not in left}
        except common.Usage as error:
            raise common.Usage(self.shown_path(str(error))) from error
        except common.Refused as error:
            raise common.Refused(self.shown_path(str(error))) from error
        finally:
            self.profile.data_root, self.in_clone, self.shown, self.carried = data, False, None, {}
            shutil.rmtree(tmp, ignore_errors=True)
        if self.wrote:
            self.follow_checkout(top, branch, remote, settled)

    def shown_path(self, text):
        """text with the temporary clone of the data root (own_clone) written as the checkout it stands for, so a
        line printed from inside it names a path that stays."""
        return text.replace(self.shown[0], self.shown[1]) if self.shown else text

    def own_clone_of(self, top, branch, remote):
        """A temporary clone of the remote of the data root's repository top, on branch as the remote holds it, inside
        top's git folder, named as top, its remote of the same name, that runs top's own git hooks and ignores what
        top's info/exclude ignores too. Nothing of top goes into it: the commits of branch the remote lacks stay in top
        alone, never pushed by a transition, and so do its changes not committed (carry brings a request a person wrote
        by hand). Returns (the folder, the clone). common.Refused when the remote cannot be cloned or the clone
        prepared: nothing was changed."""
        url = common.out(top, 'remote', 'get-url', remote)
        if not re.match(r'^[A-Za-z][A-Za-z0-9+.-]*://', url) and not os.path.isabs(url) and ':' not in url:
            url = os.path.normpath(os.path.join(top, url))
        gitdir = common.out(top, 'rev-parse', '--absolute-git-dir')
        tmp = tempfile.mkdtemp(prefix='workbranch-moves.', dir=gitdir)
        clone = os.path.join(tmp, os.path.basename(top))
        done = common.git(tmp, 'clone', '-q', '--no-local', '-o', remote, '-b', branch, '--', url, clone, check=False,
                          timeout=300)  # fmt: skip
        if done.returncode != 0:
            shutil.rmtree(tmp, ignore_errors=True)
            why = ' '.join((done.stderr or done.stdout).split()) or f'exit {done.returncode}'
            raise common.Refused(f'could not fetch {remote}/{branch} of {top} ({why}): nothing was changed')
        try:
            hooks = common.out(top, 'rev-parse', '--path-format=absolute', '--git-path', 'hooks')
            common.git(clone, 'config', 'core.hooksPath', hooks)
            exclude = common.out(top, 'rev-parse', '--path-format=absolute', '--git-path', 'info/exclude')
            if os.path.isfile(exclude):
                target = common.out(clone, 'rev-parse', '--path-format=absolute', '--git-path', 'info/exclude')
                os.makedirs(os.path.dirname(target), exist_ok=True)
                shutil.copyfile(exclude, target)
        except (common.Refused, OSError) as error:
            shutil.rmtree(tmp, ignore_errors=True)
            raise common.Refused(f'the temporary clone of {top} could not be prepared ({error}): nothing was '
                                 f'changed') from error  # fmt: skip
        return tmp, clone

    def carry(self, top, spec, file, index=None, item=None):
        """What a person wrote by hand of a request in the checkout top of a data root of its own (by_hand), made ready
        for its commit. Inside a temporary clone (own_clone): its file, when it is not committed as it is, copied there
        as it is, once the clone's HEAD holds its path as the checkout's HEAD does; with index (a request HEAD has no
        entry of) and item (its entry on disk), that entry alone in the clone's index file (entry_alone): another change
        of that file stays in the checkout. Each path so brought is kept in self.carried with the blob of the checkout's
        file (the index only when it holds no other change), so the checkout takes them as its own copy of what was
        committed (follow_checkout). On the checkout itself (no remote): only the index file, when it holds another
        change: set aside (self.aside) and written with that entry alone, so the commit holds no other change and
        back_on_top brings it back on top. common.Refused, nothing committed: the file or the index changed on the
        remote since this checkout, or the entry does not merge there."""
        after = 'nothing was changed'
        clone = self.shown[0] if self.in_clone else None
        if clone and (file in transition.status_map(top)
                      or common.git(top, 'check-ignore', '-q', '--', file, check=False).returncode == 0):  # fmt: skip
            source = os.path.join(top, file)
            here = common.out(top, 'hash-object', '--', file) if os.path.isfile(source) else ''
            if here and not os.path.islink(source) and here != self.blob_at(clone, file):
                if self.blob_at(clone, file) != self.blob_at(top, file):
                    raise common.Refused(
                        f'{file} changed on {self.where()} since this checkout: bring it in first '
                        f'(git -C {top} merge --ff-only {self.where()}), then run it again; {after}'
                    )
                target = os.path.join(clone, file)
                os.makedirs(os.path.dirname(target), exist_ok=True)
                shutil.copy2(source, target)
                self.carried[file] = here
        if index is None or item is None:
            return
        disk = os.path.join(top, index)
        mine, head = self.bytes_of(disk), self.blob_bytes(top, f'HEAD:{index}')
        target = os.path.join(clone, index) if clone else disk
        if mine is None:
            return
        if head is None:
            # The first index of the branch: the file written by hand, whole.
            if clone and os.path.lexists(target):
                raise common.Refused(
                    f'{index} changed on {self.where()} since this checkout: bring it in first '
                    f'(git -C {top} merge --ff-only {self.where()}), then run it again; {after}'
                )
            if clone:
                os.makedirs(os.path.dirname(target), exist_ok=True)
                shutil.copyfile(disk, target)
                self.carried[index] = common.out(top, 'hash-object', '--', index)
            return
        alone, others = self.entry_alone(head, mine, item)
        if not clone and not others:
            return
        ours = self.bytes_of(target) if clone else head
        if ours is None:
            raise common.Refused(
                f'{index} changed on {self.where()} since this checkout: bring it in first '
                f'(git -C {top} merge --ff-only {self.where()}), then run it again; {after}'
            )
        merged = os.path.join(tempfile.mkdtemp(prefix='workbranch-entry.'), 'index.json')
        try:
            with open(merged, 'wb') as handle:
                handle.write(ours)
            _, _, index_py = self.profile.requests_layout()
            why = self.merged_on_top(merged, alone, head, ours, index_py)
            if why:
                raise common.Refused(f'the entry of {spec} in {index} does not merge with the index of {self.where()} '
                                     f'({why}): {after}')  # fmt: skip
            if not clone:
                # Written by set_aside, inside the transition that puts it back.
                self.aside[index] = (mine, self.bytes_of(merged))
                return
            if not others:
                self.carried[index] = common.out(top, 'hash-object', '--', index)
            shutil.copyfile(merged, target)
        finally:
            shutil.rmtree(os.path.dirname(merged), ignore_errors=True)

    @staticmethod
    def entry_alone(head, mine, item):
        """(the bytes of the index file head, HEAD's, with the entry of item as mine, the one on disk, holds it, as
        JSON; whether mine holds another change than that entry). The index file: {"items": [...]}, each item with its
        kind and name."""
        key = (item.get('kind'), item.get('name'))

        def items(data):
            """The items of the bytes of an index file, [] for none."""
            try:
                found = json.loads(data.decode('utf-8')) if data.strip() else {}
            except (ValueError, UnicodeDecodeError):
                return []
            return [one for one in found.get('items', []) if isinstance(one, dict)] if isinstance(found, dict) else []

        def others(found):
            """The entries of the other items, comparable."""
            return sorted(json.dumps(one, sort_keys=True) for one in found if (one.get('kind'), one.get('name')) != key)

        try:
            whole = json.loads(head.decode('utf-8')) if head.strip() else {}
        except (ValueError, UnicodeDecodeError):
            whole = {}
        whole = whole if isinstance(whole, dict) else {}
        mine_items = [one for one in items(mine) if (one.get('kind'), one.get('name')) == key] or [item]
        kept = [one for one in items(head) if (one.get('kind'), one.get('name')) != key]
        text = json.dumps({**whole, 'items': kept + mine_items[:1]}, indent=2) + '\n'
        return text.encode('utf-8'), others(items(head)) != others(items(mine))

    @staticmethod
    def blob_at(repo, path, commit='HEAD'):
        """The blob of path at the commit in the repository, '' when it holds none there."""
        return common.out(repo, 'rev-parse', '-q', '--verify', f'{commit}:{path}', check=False)

    def follow_checkout(self, top, branch, remote, settled=None):
        """After a transition pushed from a temporary clone: the checkout top fast-forwarded to <remote>/<branch> when
        nothing in it is uncommitted, its own copies of what was pushed set aside first: a file identical to what the
        tip holds at its path (or gone from both), and one carried into the clone and committed there, unchanged since
        (settled: their blobs, '' for one deleted); nothing printed. Otherwise it stays, HEAD and files as they were,
        one attention line naming why: commits of its own the remote lacks ("holds commits its remote lacks"), files
        not committed ("could not fast-forward to the pushed commit (changes not committed in <files>)"), another
        branch checked out, a remote that cannot be fetched."""
        settled = settled or {}
        stays = f'attention: the checkout of {top}'
        again = f'git -C {top} merge --ff-only {remote}/{branch} once it has nothing uncommitted'
        done = common.git(top, 'fetch', '-q', remote, check=False, timeout=120)
        if done.returncode != 0:
            self.warn(f'{stays} stays as it was, HEAD and files: {remote} could not be fetched: '
                      f'{" ".join(done.stderr.split())}')  # fmt: skip
            return
        tip = common.rev(top, f'refs/remotes/{remote}/{branch}')
        head = common.rev(top, 'HEAD')
        if tip is None or head == tip:
            return
        if common.out(top, 'symbolic-ref', '-q', '--short', 'HEAD', check=False) != branch:
            self.warn(f'{stays} stays as it was, HEAD and files: it is not on {branch}')
            return
        if not common.is_ancestor(top, head, tip):
            self.warn(f'{stays} holds commits its remote lacks: it stays as it was, HEAD and files (git -C {top} log '
                      f'{remote}/{branch}..HEAD)')  # fmt: skip
            return
        aside, left = {}, []
        for path in sorted(transition.status_map(top)):
            full = os.path.join(top, path)
            here = common.out(top, 'hash-object', '--', path, check=False) if os.path.isfile(full) else ''
            if here == self.blob_at(top, path, tip) or (path in settled and here == settled[path]):
                aside[path] = self.bytes_of(full)
            else:
                left.append(path)
        if left:
            self.warn(f'{stays} could not fast-forward to the pushed commit (changes not committed in '
                      f'{", ".join(left)}): it stays as it was, HEAD and files; {again}')  # fmt: skip
            return
        tracked = set(common.out(top, 'ls-files', '--', *aside).splitlines()) if aside else set()
        for path in aside:
            if path in tracked:
                common.git(top, 'checkout', '-q', 'HEAD', '--', path)
            elif os.path.lexists(os.path.join(top, path)):
                os.remove(os.path.join(top, path))
        moved = common.git(top, 'merge', '-q', '--ff-only', tip, check=False)
        if moved.returncode != 0:
            self.restore_aside(top, aside)
            self.warn(f'{stays} could not fast-forward to the pushed commit ({" ".join(moved.stderr.split())}): it '
                      f'stays as it was, HEAD and files; {again}')  # fmt: skip

    @staticmethod
    def restore_aside(top, saved):
        """Writes back the files follow_checkout set aside (saved: {path: its bytes, None for none})."""
        for path, data in saved.items():
            full = os.path.join(top, path)
            if data is None:
                continue
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, 'wb') as handle:
                handle.write(data)

    @staticmethod
    def bytes_of(full):
        """The bytes of a regular file, None for a path that holds none."""
        if not os.path.isfile(full) or os.path.islink(full):
            return None
        with open(full, 'rb') as handle:
            return handle.read()

    def next_open(self, name, branch):
        """After a start: "request: <file> (in progress); next: <command> open <branch> --request <name>", the command
        the profile's (else this program's name), <type>/<slug> for a start with no --branch; "dry-run: next: ..." with
        --dry-run."""
        then = self.open_line(name, branch)
        if self.dry_run:
            self.say(f'dry-run: {then}')
            return
        self.say_request(name, self.profile.statuses.doing, f'in progress); {then}')

    def open_line(self, name, branch=None):
        """The open a request in doing runs next: "next: <command> open <branch> --request <name>"."""
        return f'next: {self.profile.command} open {branch or "<type>/<slug>"} --request {name}'

    def say_request(self, name, status, note):
        """Prints where a move left the request's file: "request: <file> (<note>" (the note closes its bracket)."""
        folder = f'{os.path.basename(self.profile.data_root["abs"])}/{self.profile.statuses.requests}'
        self.say(f'request: {folder}/{status}/{name}.md ({note}')

    def repair(self, args):
        """repair: the transition commit that moves a request in the delivered status with a step not done back to the
        in-progress status, its reason in the body and in the history entry of the move; then its next step."""
        data, statuses, index_py = self.profile.requests_layout()
        name = self.request_name(args.name)
        reason = ' '.join((args.reason or '').split())
        if not reason:
            raise common.Usage('repair needs --reason <text>: why the request goes back to work')
        spec = f'request:{name}'
        title = f'chore(requests): repair {name}'
        if data['in'] == 'work':
            return self.repair_in_branch(name, reason, args.work)
        if args.work:
            raise common.Usage('--work: only a data root kept in the work repository moves in a work')

        def checks(copy):
            """The checks of a repair on the copy of the data root."""
            return requests.repair_problems(index_py, copy, name, where=self.where(), statuses=statuses,
                                            index_args=self.profile.index_args)  # fmt: skip

        if self.dry_run:
            problems = self.data_problems(checks)
            if problems:
                raise transition.refusal(f'{title}: nothing would be committed', problems)
            self.say(f'dry-run: would commit {title} on {self.where()}: {spec} {statuses.delivered} -> '
                     f'{statuses.doing}')  # fmt: skip
            return 0
        operation = requests.repair_operation(index_py, data['abs'], spec, statuses.doing, reason,
                                              self.profile.index_args)  # fmt: skip
        if self.transition(title, operation, checks, body=f'- reason: {reason}') is None:
            return 0
        self.say(f'repaired: {spec} {statuses.delivered} -> {statuses.doing}')
        _, left, said = requests.steps_left(index_py, data['abs'], spec, self.profile.index_args)
        if left:
            step_id, _, status = left[0].partition(' ')
            self.say(
                f'next {self.profile.steps.unit if self.profile.steps else "step"} of {spec}: {step_id} ({status})'
            )
        else:
            self.warn(f'attention: the next step of {spec} cannot be read: {said or "no step left"}')
        self.say_request(name, statuses.doing, f'in progress again); {self.open_line(name)}, a new work branch')
        return 0

    def repair_in_branch(self, name, reason, given):
        """repair with a data root kept in the work repository: the commit of the repair in a work branch (--work, else
        the work of fix/repair-<name>), pushed; the base gets it with that branch's merge."""
        _, statuses, _ = self.profile.requests_layout()
        spec, title = f'request:{name}', f'chore(requests): repair {name}'
        branch = f'fix/repair-{item_slug(name)}'
        if self.dry_run:
            self.say(f'dry-run: would commit {title} in {given or branch}: {spec} {statuses.delivered} -> '
                     f'{statuses.doing}')  # fmt: skip
            return 0
        found = {}

        def build(index_py, data):
            """The repair's operation and checks on the data root of the path."""
            found.update(index_py=index_py, data=data)

            where = inbranch.head_branch(data) or 'the work branch'

            def checks(copy):
                """The checks of a repair on the copy of the branch's data root."""
                return requests.repair_problems(index_py, copy, name, where=where, statuses=statuses,
                                                index_args=self.profile.index_args)  # fmt: skip

            operation = requests.repair_operation(index_py, data, spec, statuses.doing, reason,
                                                  self.profile.index_args)  # fmt: skip
            return operation, checks

        if self.move_in_path(given, branch, title, build, body=f'- reason: {reason}', again='the repair') is None:
            return 0
        self.say(f'repaired: {spec} {statuses.delivered} -> {statuses.doing}')
        _, left, said = requests.steps_left(found['index_py'], found['data'], spec, self.profile.index_args)
        if left:
            step_id, _, status = left[0].partition(' ')
            unit = self.profile.steps.unit if self.profile.steps else 'step'
            self.say(f'next {unit} of {spec}: {step_id} ({status})')
        else:
            self.warn(f'attention: the next step of {spec} cannot be read: {said or "no step left"}')
        self.say_request(name, statuses.doing, f'in progress again, once that branch is merged); '
                                               f'{self.open_line(name)}, a new work branch')  # fmt: skip
        return 0

    def merged(self, args):
        """merged: the merge of the work's request (or of --request) recorded at the commit the merge judged (--sha,
        default HEAD), in its own branch or by a transition commit; every check before anything is changed."""
        data, statuses, _ = self.profile.requests_layout()
        path = self.work_path(args.work)
        work = args.work.partition('/')[0]
        rec = record.read(path)
        repo = os.path.basename(path)
        after = 'nothing was changed'
        if rec['branch'] is None:
            raise common.Refused(f'{path} is {MERGE_REFUSED["release"]}: merged records the merge of a work branch '
                                 f'only; {after}')  # fmt: skip
        self.merge_type_refused(rec['branch'], after)
        if not rec['base']:
            raise common.Refused(f'{path}: {rec["branch"]} records no base: what it was merged into is unknown; '
                                 f'{after}')  # fmt: skip
        name = self.request_name(args.request) if args.request else self.request_of(work)
        if not name:
            raise common.Usage(f'the work {work} records no request: give it with --request <name>')
        if data['in'] == 'work':
            index_py = self.path_index(path, after)
            sha = self.judged_sha(path, rec, args.sha, after)
            requests.item_in_branch(path, data['rel'], index_py, name, statuses.requests, self.profile.index_args)
            self.steps_refused(index_py, os.path.join(path, data['rel']), name, after)
            other = self.delivered_by_other(path, rec, index_py, name, work)
            if other:
                self.say(other)
                return 0
            if self.dry_run:
                self.say(f'dry-run: would commit chore(requests): merged {name} into {rec["base"]} in {path}')
                return 0
            done = requests.merged_in_branch(path, data['rel'], index_py, name, repo, rec['base'], statuses=statuses,
                                             index_args=self.profile.index_args, agent_marker=self.agent,
                                             sha=sha if args.sha else None, work=self.work_line(work))  # fmt: skip
            if done['already']:
                self.say(f'request:{name} is recorded merged already ({done["sha"][:12]})')
                return 0
            if done['output']:
                self.say(done['output'])
            self.say(f'merged: request:{name} recorded in {rec["branch"]} ({done["commit"][:12]})')
            self.say_request(name, statuses.delivered, f'{statuses.delivered}; {repo} at {done["sha"][:12]})')
            return 0
        index_py = self.profile.program('index_py')
        sha = self.judged_sha(path, rec, args.sha, after, work if args.sha is not None else None)
        problem = self.not_pushed(name, data['abs']) if self.in_clone else None
        if problem:
            raise common.Refused(f'{problem}; {after}')
        self.steps_refused(index_py, self.steps_root(name), name, after)
        other = self.delivered_on_own(index_py, name, work)
        if other:
            self.say(other)
            return 0
        title = f'chore(requests): merged {name} into {rec["base"]}'
        new, edited = self.by_hand(name)
        written = self.written_in_to_do(name, edited)
        if self.dry_run:
            self.say_by_hand(name, new or written, [] if written else edited)
            self.say(f'dry-run: would commit {title} on {self.where()}')
            return 0

        def checks(copy):
            """The step check of the merge on the copy of the data root."""
            left = self.steps_problem(index_py, copy, name)
            return [left] if left else []

        operation = requests.merged_operation(index_py, data['abs'], name, repo, sha, statuses,
                                              self.profile.index_args)  # fmt: skip
        first = self.add_by_hand(name, new)
        if written:
            # A request in to do whose file was changed by hand: that file committed first, alone, in its own commit.
            body = f'- written by merged for {requests.work_place(self.profile.works, self.profile.root, work)}/{repo}'
            first, edited = self.add_by_hand(name, written, known=True, body=body), []
        body = requests.with_line(f'- {repo} at {sha[:12]}, the commit the merge judges', self.work_line(work))
        body = requests.with_line(body, requests.EDITED if edited else '')
        if self.transition(title, operation, checks, body=body, edited=edited, first=first) is not None:
            self.say_request(name, statuses.delivered, f'{statuses.delivered}; {repo} at {sha[:12]})')
        return 0

    def work_line(self, work):
        """The body line of a merged commit naming the work (requests.work_line, the profile's works folder relative to
        its root)."""
        return requests.work_line(self.profile.works, self.profile.root, work)

    def written_in_to_do(self, name, edited):
        """The paths of edited (by_hand's: the request's file, changed by hand) when that file is the request's file in
        to do, as the profile's file templates name it: a merged commits it first, in a commit of its own (add_by_hand);
        [] otherwise (a request in progress or delivered: its file goes in the move itself)."""
        if not edited:
            return []
        _, statuses, _ = self.profile.requests_layout()
        _, rel = self.checkout_top()
        files = requests.file_templates(statuses, self.profile.index_config)
        waiting = transition.prefix_of(rel) + files[statuses.to_do].replace('{name}', name)
        return list(edited) if list(edited) == [waiting] else []

    def delivered_status(self, index_py, data, name):
        """The status of request:<name> in the index of the data root at data when its code entered the base: delivered
        or a status after it (statuses.merged), or a status in a collection other than the requests' that is not
        dropped (archived after its release); None otherwise, or when the index holds no such request."""
        _, statuses, _ = self.profile.requests_layout()
        code, item, _ = requests.show(index_py, data, f'request:{name}', self.profile.index_args)
        if code != 0:
            return None
        status = item.get('status')
        if status in statuses.merged:
            return status
        archived = requests.collection_of(item.get('path')) not in (None, statuses.requests)
        return status if archived and status != statuses.dropped else None

    def delivered_on_own(self, index_py, name, work):
        """With a data root of its own: the line saying request:<name> was delivered by the other work, when its branch
        (the remote's, in a temporary clone of it; else as it is here) holds it delivered or after (statuses.merged) and
        no merged commit there names this work (requests.merged_by_work); else ''. Nothing is committed then."""
        data, statuses, _ = self.profile.requests_layout()
        code, item, _ = requests.show(index_py, data['abs'], f'request:{name}', self.profile.index_args)
        status = item.get('status') if code == 0 else None
        if status not in statuses.merged:
            return ''
        top, _ = self.data_top()
        if requests.merged_by_work(top, 'HEAD', name, self.work_line(work)):
            return ''
        branch, shown = self.data_branch(), os.path.basename(data['abs'])
        return (f'request:{name} was delivered by the other work ({status} on {branch} of {shown}/): nothing '
                f'committed; its file and entry stay as {branch} has them')  # fmt: skip

    def delivered_by_other(self, path, rec, index_py, name, work):
        """With a data root kept in the work repository: the line saying request:<name> was delivered by the other
        work, when <remote>/<base> of the path, fetched now (with --dry-run: as last fetched), holds it delivered or
        after, or archived (delivered_status), and no merged commit there names this work (requests.merged_by_work);
        else ''. Nothing is committed then: the rest of the branch enters with its merge. common.Refused when the
        remote cannot be fetched: nothing was changed."""
        data, _, _ = self.profile.requests_layout()
        remote, base = self.profile.remote, rec['base']
        if not self.dry_run:
            try:
                fetched = common.git(path, 'fetch', '-q', '--prune', remote, check=False).returncode == 0
            except common.Refused:
                fetched = False
            if not fetched:
                raise common.Refused(f'could not fetch {remote} in {path}; nothing was changed')
        ref = f'refs/remotes/{remote}/{base}'
        tmp, copy = transition.remote_copy(path, common.rev(path, ref), data['rel'], os.path.basename(data['abs']))
        try:
            status = self.delivered_status(index_py, copy, name) if copy else None
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        if status is None or requests.merged_by_work(path, ref, name, self.work_line(work)):
            return ''
        return (f'request:{name} was delivered by the other work ({status} on {base}): nothing committed; its file and '
                f'entry stay as {base} has them')  # fmt: skip

    def merge_type_refused(self, branch, after):
        """common.Refused when the git flow types the branch as a work type the profile's merge_refused names."""
        if not self.profile.merge_refused:
            return
        kind = push.flow_type(self.profile.program('git_flow'), branch)
        what = self.profile.merge_refused.get(kind)
        if what:
            raise common.Refused(f'{branch} is {MERGE_REFUSED[what]} (the flow\'s type {kind}): merged records the '
                                 f'merge of a work branch only; {after}')  # fmt: skip

    def path_index(self, path, after):
        """The index program of a work branch path: its own copy of the profile's index program when that program
        lies in the root (the code the merge judges); the profile's otherwise. Of an argv, the program's file alone
        (common.program_at) is the path's own, its other words as they are. common.Refused when the path holds no such
        copy."""
        index_py = self.profile.program('index_py')
        at = None if isinstance(index_py, str) else common.program_at(index_py)
        file = index_py if isinstance(index_py, str) else index_py[at] if at is not None else ''
        if not os.path.isabs(file) or not common.inside(file, self.profile.root):
            return index_py
        rel = os.path.relpath(os.path.realpath(file), os.path.realpath(self.profile.root))
        own = os.path.join(path, rel)
        if not os.path.isfile(own):
            raise common.Refused(f'{path} holds no copy of the index program ({rel}); {after}')
        return own if at is None else [*index_py[:at], own, *index_py[at + 1 :]]

    def judged_sha(self, path, rec, given, after, in_base_for=None):
        """The full sha of the commit the merge judged: given (a revision) or HEAD of the path. in_base_for: the work
        its refusal names, when the commit must be
        in <remote>/<base> of the path or of its source, or in the source's local <base> (the source: the record's,
        else the root). common.Refused when it names no commit or the base does not hold it."""
        source = rec.get('source') or self.profile.root
        base, remote = rec['base'], self.profile.remote
        if given is None:
            return common.rev(path, 'HEAD')
        sha = common.rev(path, given) or common.rev(source, given)
        if not sha:
            raise common.Refused(f'--sha {given} names no commit in {path} or {source}; {after}')
        if in_base_for is None:
            return sha
        places = ((path, f'refs/remotes/{remote}/{base}'), (source, f'refs/remotes/{remote}/{base}'),
                  (source, f'refs/heads/{base}'))  # fmt: skip
        if any(common.rev(repo, ref) and common.is_ancestor(repo, sha, ref) for repo, ref in places):
            return sha
        raise common.Refused(f'the work {in_base_for} ({path}): {base} does not hold {sha[:12]} yet: it is in neither '
                             f'{remote}/{base} nor the local {base} of {source}; merge it first; {after}')  # fmt: skip

    def steps_problem(self, index_py, data, name, told=False):
        """The refusal of a request run in several steps (steps.multi, the test of step start) with a step not done
        (index_py steps-left exit 1), naming the next step in the profile's word of a step; None otherwise (a request
        of one step or none, every step done). Steps the index cannot tell: a refusal too with told, else None (the
        copy of a remote that does not hold the request yet)."""
        spec = f'request:{name}'
        unit = self.profile.steps.unit if self.profile.steps else 'step'
        code, item, _ = requests.show(index_py, data, spec, self.profile.index_args)
        try:
            if code == 0 and not steps.multi(item):
                return None
        except common.Refused:
            pass
        code, left, said = requests.steps_left(index_py, data, spec, self.profile.index_args)
        if told and code != 0 and not (code == 1 and left):
            return f'the index could not say whether {spec} has {unit}s left: {said}'
        if code != 1 or not left:
            return None
        step_id, _, status = left[0].partition(' ')
        return (
            f'{spec} has a {unit} not done: its next {unit} is {step_id} ({status}); merged records a request '
            f'whose {unit}s are all done'
        )

    def steps_root(self, name):
        """The data root whose index the step check of merged reads before the move: the data root; inside a temporary
        clone of its remote (own_clone) whose index has no entry of request:<name> (a request written by hand, which
        goes there only with its move, by_hand), the checkout's, where the person wrote it."""
        data, _, index_py = self.profile.requests_layout()
        if not self.in_clone:
            return data['abs']
        code, _, _ = requests.show(index_py, data['abs'], f'request:{name}', self.profile.index_args)
        if code != 2:
            return data['abs']
        top, rel = self.checkout_top()
        return os.path.normpath(os.path.join(top, rel))

    def steps_refused(self, index_py, data, name, after):
        """common.Refused for a request with a step not done, or whose steps the index cannot tell, on the data root
        given."""
        problem = self.steps_problem(index_py, data, name, told=True)
        if problem:
            raise common.Refused(f'{problem}; {after}')

    def index(self, args):
        """index: the index program on the data root, its output and exit code passed through; a command that changes
        the steps of a request, on a data root of its own, in one transition commit (index_steps)."""
        data, _, index_py = self.profile.requests_layout()
        root = data['abs']
        arguments = list(args.arguments)
        at = index_command_at(arguments)
        repair = self.repair_words(arguments[at:]) if at is not None and data['in'] == 'work' else None
        if repair:
            return self.repair_in_branch(*repair, args.work)
        if args.work:
            if data['in'] != 'work':
                raise common.Usage('--work: only a data root inside the work repository is in a work')
            root = os.path.join(self.work_path(args.work), data['rel'])
        if at is not None and arguments[at] in VIEWS and not self.dry_run and '--root' not in arguments[:at]:
            self.fetch_view(root)
        if at is not None and arguments[at] == 'status':
            arguments += self.status_options(arguments[at + 1 :])
        change = steps.change_of(arguments[at:]) if at is not None else None
        if change:
            arguments[at:] = change.words
            change = change if self.steps_committed(arguments, at, change) else None
        command = common.program_argv(index_py, '--root', root, *self.profile.index_args, *arguments)
        if self.dry_run:
            where = f' on {self.where()}' if change else ''
            self.say(f'dry-run: would run {shlex.join(command)}')
            if change:
                self.say(f'dry-run: would commit {change.title}{where}, when it changes something')
            return 0
        if change:
            return self.index_steps(arguments, change)
        return subprocess.run(command, stdin=subprocess.DEVNULL, check=False).returncode

    def repair_words(self, words):
        """(name, reason) when the index words are move <name> <doing> --repair --reason <text> (with a data root
        kept in the work repository, the repair of a request in a work branch); else None. common.Usage for a repair
        with no reason."""
        statuses = self.profile.statuses
        if len(words) < 4 or words[0] != 'move' or words[2] != statuses.doing or '--repair' not in words[3:]:
            return None
        rest = words[3:]
        reason = rest[rest.index('--reason') + 1] if '--reason' in rest[:-1] else ''
        reason = ' '.join(reason.split())
        if not reason:
            raise common.Usage('move --repair needs --reason <text>: why the request goes back to work')
        return self.request_name(words[1]), reason

    def fetch_view(self, root):
        """Fetches the remote of the repository holding the data root at root (its refs only, its files and branches
        never move), so the in-progress view of the index program (a request a work branch of the remote holds in
        progress counts as in progress) reads what the remote holds now. A data root kept in the work repository:
        --prune, 60 s, a fetch that fails saying nothing. One of its own: every branch of the remote into its tracking
        refs, no tag, 30 s, a fetch that fails saying so in one attention line. Either way a fetch that fails leaves
        the view on the refs as they are; no remote, no fetch."""
        data = self.profile.data_root
        remote = self.profile.remote if data['in'] == 'work' else self.data_remote()
        top = common.out(root if os.path.isdir(root) else data['repo'], 'rev-parse', '--show-toplevel', check=False)
        if not remote or not top:
            return
        if data['in'] == 'work':
            common.git(top, 'fetch', '-q', '--prune', remote, check=False, timeout=60)
            return
        try:
            done = common.git(top, 'fetch', '-q', '--no-tags', remote, f'+refs/heads/*:refs/remotes/{remote}/*',
                              check=False, timeout=30)  # fmt: skip
            fetched = done.returncode == 0
        except common.Refused:
            fetched = False
        if not fetched:
            self.warn(f'attention: the remote of {os.path.basename(data["abs"])}/ could not be fetched: the work in '
                      'progress is read from its refs as they are')  # fmt: skip

    def steps_committed(self, arguments, at, change):
        """Whether the index arguments that change the steps of a request (change), their command at the position at,
        are committed: a data root of its own, in a git repository with a commit. Not when they name another data root
        (--root) or write nothing (--dry-run), nor when they set the whole list of a request not in progress (its
        plan, still being written): the index program just runs."""
        data, statuses, index_py = self.profile.requests_layout()
        if data['in'] != 'own' or '--root' in arguments[:at] or '--dry-run' in arguments:
            return False
        try:
            top, _ = transition.locate(data['repo'], data['abs'])
        except common.Usage:
            return False
        if common.rev(top, 'HEAD') is None:
            return False
        if not change.whole:
            return True
        item = transition.item_in(index_py, data['abs'], change.spec, self.profile.index_args)
        return item is not None and item.get('status') == statuses.doing

    def index_steps(self, arguments, change):
        """Runs the index arguments that change the steps of a request as one transition commit of the data root, made
        from what HEAD holds (with the request's file as it is on disk, scanned for secrets, when the whole list is
        set), then prints what the index program printed. A command the index program refuses: its
        output and its exit code, nothing committed; one that changes nothing: no commit; a request HEAD does not hold
        yet, on disk only: the index program run there, not committed, one attention line."""
        data, _, index_py = self.profile.requests_layout()
        options = self.profile.index_args
        told = {}

        def operation_on(root):
            """The command on the data root at root."""
            return steps.change_operation(index_py, root, change.spec, arguments, told, options)

        try:
            with self.own_clone():
                if change.whole:
                    self.carry_file(change.spec)
                self.transition_from_head(change.title, change.spec, operation_on, body=change.body,
                                          with_file=change.whole)  # fmt: skip
        except common.Refused:
            if 'done' not in told or told['done'].returncode == 0:
                raise
            if not told['held'] and transition.item_in(index_py, data['abs'], change.spec, options) is not None:
                self.warn(f'attention: {change.spec} is not committed yet: its steps change on disk only, and enter '
                          'the commit that adds it')  # fmt: skip
                told['done'] = transition.index_run(index_py, data['abs'], *options, *arguments)
        done = told['done']
        sys.stdout.write(done.stdout)
        sys.stdout.flush()
        sys.stderr.write(done.stderr)
        return done.returncode

    def carry_file(self, spec):
        """Inside a temporary clone (own_clone): the file of the item spec, as the clone's index names it, brought
        there from the checkout when it is not committed as it is there (carry), so a commit that takes it with its
        entry (commit_from_head with_file) holds the person's edit. Nothing outside a clone, or for an item the clone's
        index does not have."""
        if not self.in_clone:
            return
        data, _, index_py = self.profile.requests_layout()
        item = transition.item_in(index_py, data['abs'], spec, self.profile.index_args)
        parts = str((item or {}).get('path', '')).split('/')
        if len(parts) < 3:
            return
        top, rel = self.checkout_top()
        self.carry(top, spec, transition.prefix_of(rel) + '/'.join(parts[1:]))

    def status_options(self, given):
        """The options index status is given beside the call's (given, the words after status): --works <json> when
        given has none, --language <value> when given has none and the profile's language settings file holds a
        value."""
        added = []
        if '--works' not in given:
            added += ['--works', self.session_names(self.index_works())]
        if '--language' not in given and self.profile.language:
            value = settings.language_of(self.profile.path(self.profile.language['from']))
            if value:
                added += ['--language', value]
        return added

    def index_works(self):
        """The JSON of the works that link a request, in name order: [{"work", "request" (request:<name>), "clones"
        (the paths of the work holding a .git)}]."""
        entries = []
        for work, paths, problem in self.survey():
            name = None if problem else self.request_of(work)
            if name:
                entries.append({'work': work, 'request': f'request:{name}', 'clones': paths})
        return json.dumps(entries, sort_keys=True)

    def session_names(self, text):
        """The works JSON passed through the profile's session_names program (the JSON on its stdin, its stdout the
        JSON returned; a Python file runs with the interpreter running the entry, an argv as it is), text itself when
        the profile names none. A program that cannot start, exits non-zero or prints no JSON: an attention line, text
        itself."""
        program = self.profile.programs.get('session_names')
        if not program:
            return text
        # A path that is no Python file is started by itself: an argv of one word.
        words = common.program_argv([program] if isinstance(program, str) and not program.endswith('.py') else program)
        if self.dry_run:
            self.say(f'dry-run: would pass the works through {shlex.join(words)}')
            return text
        try:
            done = subprocess.run(words, cwd=self.profile.root, input=text, stdout=subprocess.PIPE, text=True,
                                  errors='replace', check=False)  # fmt: skip
        except OSError as error:
            self.warn(f'attention: session_names: it could not run: {error}; the works go as they are')
            return text
        if done.returncode != 0:
            self.warn(f'attention: session_names: exit {done.returncode}; the works go as they are')
            return text
        try:
            json.loads(done.stdout)
        except ValueError:
            self.warn('attention: session_names: its output is not JSON; the works go as they are')
            return text
        return done.stdout.strip()

    def drop(self, args):
        """drop: the transition commit that moves a request in to do, or a plan in its first status, to the status of a
        drop, through the index program's drop, its reason and substitute (both optional) in its body and in the
        history entry of the move (reason, by)."""
        data, statuses, index_py = self.profile.requests_layout()
        if not statuses.dropped:
            raise common.Usage('the profile requests name no dropped status')
        kind, name = requests.item_form(
            args.name, ('request', 'plan'),
            unknown=f'drop takes a request or a plan (request:<name>, plan:<name>): {args.name!r}',
        )  # fmt: skip
        if kind == 'plan' and not statuses.planning:
            raise common.Usage('the profile requests name no planning status: plans are not dropped')
        readme = self.profile.readme_text()
        reason = ' '.join((args.reason or '').split())
        by = self.request_name(args.substitute) if args.substitute else ''
        body = '\n'.join([*([f'- reason: {reason}'] if reason else []), *([f'- substitute: {by}'] if by else [])])
        spec = f'{kind}:{name}'
        if data['in'] != 'work':
            if args.work:
                raise common.Usage('--work: only a data root kept in the work repository moves in a work')
            self.data_top()
        if kind == 'request':
            works = link.recording(self.profile.works, f'{self.request_prefix()}/{name}.md')
            if works:
                work = works[0]
                raise common.Refused(f'request:{name} is recorded by the work {work}: a drop never deletes the work '
                                     f'of a session: close its work first (discard {work}), then drop')  # fmt: skip

        def checks(copy):
            """The checks of a drop on the copy of the data root."""
            return requests.drop_problems(index_py, copy, spec, where=self.where(), close_hint='discard <work>',
                                          archive_command='an archive', statuses=statuses,
                                          index_args=self.profile.index_args)  # fmt: skip

        title, told = f'chore({kind}s): drop {name}', []
        if data['in'] == 'work':
            if self.dry_run:
                self.say(f'dry-run: would commit {title} in {args.work or f"docs/drop-{item_slug(name)}"}')
                return 0

            def build(index_py, root):
                """The drop's operation and checks on the data root of the path."""

                def in_branch(copy):
                    """The checks of a drop on the copy of the branch's data root."""
                    return requests.drop_problems(index_py, copy, spec, where='the work branch',
                                                  close_hint='discard <work>', archive_command='an archive',
                                                  statuses=statuses, index_args=self.profile.index_args)  # fmt: skip

                operation = requests.drop_operation(index_py, root, spec, statuses.dropped, reason, by,
                                                    self.profile.index_args, readme, told)  # fmt: skip
                return operation, in_branch

            with self.saying(told):
                self.move_in_path(args.work, f'docs/drop-{item_slug(name)}', title, build, body=body, again='drop')
            return 0

        def tried(copy):
            """The checks of a drop, then the index program's own dry run of it, both on the copy."""
            problems = checks(copy)
            if not problems:
                told[:], problems = requests.drop_dry_run(index_py, copy, spec, reason, by, self.profile.index_args)
            return problems

        if self.dry_run:
            problems = self.data_problems(tried)
            if problems:
                raise transition.refusal(f'{title}: nothing would be committed', problems)
            self.say(f'dry-run: would commit {title} on {self.where()}')
            self.say_lines(told)
            return 0
        operation = requests.drop_operation(index_py, data['abs'], spec, statuses.dropped, reason, by,
                                            self.profile.index_args, readme, told)  # fmt: skip
        with self.saying(told):
            self.transition(title, operation, checks, body=body)
        return 0

    def archive(self, args):
        """archive: the transition commit that moves to the archive the requests and plans in a final status."""
        data, statuses, index_py = self.profile.requests_layout()
        options = ['--plans'] if args.plans else ['--requests'] if args.requests else []
        if args.days is not None and args.days < 0:
            raise common.Usage(f'archive --days: a whole number of days: {args.days}')
        readme = self.profile.readme_text()
        if data['in'] == 'work':
            return self.archive_in_branch(args, options, readme)
        if args.work:
            raise common.Usage('--work: only a data root kept in the work repository moves in a work')
        self.data_top()
        if self.dry_run:
            days = ['--days', str(args.days)] if args.days is not None else []
            done = transition.index_run(index_py, data['abs'], *self.profile.index_args, '--dry-run', 'archive',
                                        *options, *days)  # fmt: skip
            if done.returncode != 0:
                said = (done.stdout + done.stderr).strip().removeprefix('refused: ').removeprefix('error: ')
                raise common.Refused(f'index archive refused: {said}')
            moves = requests.archive_moves(done.stdout, requests.archive_finals(statuses))
            if not moves:
                self.say('dry-run: nothing to archive')
                return 0
            counts = [sum(1 for spec, *_ in moves if spec.startswith(f'{kind}:')) for kind in ('request', 'plan')]
            self.say(f'dry-run: would commit {requests.archive_title(*counts)} on {self.where()}, from what this '
                     'repository holds:')  # fmt: skip
            for spec, was, now, _ in moves:
                self.say(f'  {spec} {was} -> {now}')
            self.say_lines(requests.lines_said(done.stdout))
            return 0
        told = []
        operation = requests.archive_operation(index_py, data['abs'], statuses, options, args.days,
                                               self.profile.index_args, readme, told)  # fmt: skip
        with self.saying(told):
            self.transition('chore(archive): archive', operation, None, nothing='nothing to archive')
        return 0

    def archive_in_branch(self, args, options, readme):
        """archive with a data root kept in the work repository: its commit in a work branch (--work, else the work
        of chore/archive-<yyyy-mm-dd>), pushed; the base gets it with that branch's merge."""
        _, statuses, _ = self.profile.requests_layout()
        branch = f'chore/archive-{datetime.date.today().isoformat()}'
        if self.dry_run:
            self.say(f'dry-run: would commit chore(archive): archive in {args.work or branch}')
            return 0
        told = []

        def build(index_py, data):
            """The archive's operation on the data root of the path (no checks: it archives what it finds)."""
            operation = requests.archive_operation(index_py, data, statuses, options, args.days,
                                                   self.profile.index_args, readme, told)  # fmt: skip
            return operation, None

        with self.saying(told):
            self.move_in_path(args.work, branch, 'chore(archive): archive', build, nothing='nothing to archive',
                              again='archive')  # fmt: skip
        return 0

    def release(self, args):
        """release: the moves of the requests a publication reached (--at), to a released status of the profile: a
        transition commit (a data root of its own), the moves staged in a release path (--stage, a data root inside
        the work repository), or the check of a commit that carries them (--check). Exit 3 when nothing is reached."""
        data, statuses, index_py = self.profile.requests_layout()
        status = args.status
        if status not in statuses.released:
            raise common.Usage(f'release takes a status after {statuses.delivered} of the profile: '
                               f'{", ".join(statuses.released) or "none"}; not {status}')  # fmt: skip
        if args.stage and data['in'] == 'own':
            raise common.Usage('--stage: the data root is in a repository of its own, where release commits the '
                               'moves itself')  # fmt: skip
        if args.check:
            return self.release_check(args, data, index_py, status)
        if data['in'] == 'own':
            return self.release_commit(args, data, index_py, status)
        if not args.stage:
            raise common.Usage('the data root is inside the work repository: release stages the moves in a release '
                               'path, --stage <path>')  # fmt: skip
        return self.release_stage(args, data, index_py, status)

    def release_stage_path(self, given):
        """(the top of the checkout --stage names, its index program): the path's own copy of the profile's index
        program when that program lies in the root, as merged reads a path; common.Usage for a path that is no top of a
        git work tree or holds no data root."""
        data = self.profile.data_root
        top, _ = transition.locate(os.path.abspath(given), os.path.join(os.path.abspath(given), data['rel']))
        return top, self.path_index(top, 'nothing was staged')

    def release_left(self, left):
        """Prints the line of each request that stays."""
        for spec, why in left:
            self.say(f'{spec} stays: {why}')

    def release_commit(self, args, data, index_py, status):
        """release with a data root in a repository of its own: one transition commit of the moves alone, made from
        what HEAD holds (transition_from_head), another session's change not committed there kept on disk; pushed."""
        nothing = f'nothing reached: no request moves to {status}'
        if self.dry_run:
            specs, left = requests.reached(index_py, data['abs'], status, args.at, self.profile.index_args)
            self.release_left(left)
            if not specs:
                self.say(f'dry-run: {nothing}')
                return EXIT_NOTHING
            self.say(f'dry-run: would commit {requests.release_title(len(specs), status)} on {self.where()}, from '
                     'what this repository holds:')  # fmt: skip
            for spec in specs:
                self.say(f'  {spec} -> {status}')
            return 0
        told = {'left': [], 'moved': []}

        def operation_on(copy):
            """The moves made on a copy of the data root at the commit they sit on, reached read there."""
            return requests.release_operation(index_py, copy, status, args.at, told, self.profile.index_args,
                                              read=data['abs'])  # fmt: skip

        title = f'chore(requests): promote requests to {status}'
        if self.in_clone:
            statuses = self.profile.statuses
            before = [statuses.delivered, *statuses.released[: statuses.released.index(status)]]
            prefix = f'{transition.prefix_of(self.data_top()[1])}{statuses.requests}'
            self.take_checkout(self.shown[0], self.shown[1], self.data_branch(), [f'{prefix}/{s}/*.md' for s in before])
        done = self.transition_from_head(title, None, operation_on, nothing=nothing)
        self.release_left(told['left'])
        if done is None:
            return EXIT_NOTHING
        for spec, was in told['moved']:
            self.say(f'promoted: {spec} {was} -> {status}')
        return 0

    def take_checkout(self, clone, top, branch, patterns):
        """Before a release made in a temporary clone of the remote (own_clone, clone): the commits of the checkout top
        on branch that the clone lacks, taken into it when every path they change matches one of patterns (globs
        relative to the repository: the files of the requests the release moves), so the move carries the person's
        edits of those files: fetched from top, then a fast-forward, or a merge "Merge the commits of the checkout of
        <data>/ into <branch>: the request files the move takes" with the profile's index merge driver; one line saying
        how many. Anything else takes nothing (top on another branch, nothing the clone lacks, a path of another file).
        common.Refused when they do not merge: the merge undone, nothing moved."""
        name = os.path.basename(self.profile.data_root['abs'])
        if common.out(top, 'symbolic-ref', '-q', '--short', 'HEAD', check=False) != branch:
            return
        head = common.rev(top, 'HEAD')
        if head is None or common.git(clone, 'fetch', '-q', '--no-tags', top, f'refs/heads/{branch}',
                                      check=False).returncode != 0:  # fmt: skip
            return
        before = common.rev(clone, 'HEAD')
        if common.rev(clone, head) is None or common.is_ancestor(clone, head, before):
            return
        base = common.out(clone, 'merge-base', before, head, check=False)
        changed = common.out(clone, 'diff', '--name-only', base, head, check=False).splitlines() if base else ['']
        if not all(any(fnmatch.fnmatchcase(path, pattern) for pattern in patterns) for path in changed):
            return
        if common.is_ancestor(clone, before, head):
            done = common.git(clone, 'merge', '-q', '--ff-only', head, check=False)
        else:
            if self.index_driver():
                life.configure_index_driver(clone, *self.index_driver())
            message = f'Merge the commits of the checkout of {name}/ into {branch}: the request files the move takes'
            done = common.git(clone, 'merge', '-q', '-m', message, head, check=False)
        if done.returncode != 0:
            common.git(clone, 'merge', '--abort', check=False)
            raise common.Refused(f'the commits of the checkout of {name}/ on the files this move takes do not merge '
                                 f'with {branch}: nothing moved')  # fmt: skip
        count = common.out(clone, 'rev-list', '--count', f'{before}..{head}')
        self.say(f'with the commits of the checkout of {name}/ on the files it moves: {count} (git -C {top} log '
                 f'{before}..{head})')  # fmt: skip

    def release_stage(self, args, data, index_py, status):
        """release --stage <path>: the moves written and staged in the release path, for its version commit."""
        path, index_py = self.release_stage_path(args.stage)
        root = os.path.join(path, data['rel'])
        if self.dry_run:
            specs, left = requests.reached(index_py, root, status, args.at, self.profile.index_args)
            self.release_left(left)
            if not specs:
                self.say(f'dry-run: nothing reached: no request moves to {status}')
                return EXIT_NOTHING
            for spec in specs:
                self.say(f'dry-run: would stage {spec} -> {status} in {path}')
            return 0
        moved, left = requests.stage_release(path, data['rel'], index_py, status, args.at, self.profile.index_args)
        self.release_left(left)
        if not moved:
            self.say(f'nothing reached: no request moves to {status}; nothing was staged')
            return EXIT_NOTHING
        for spec, was in moved:
            self.say(f'staged: {spec} {was} -> {status}')
        self.say(f'{requests.release_title(len(moved), status)}: staged in {path} for its version commit')
        return 0

    def release_check(self, args, data, index_py, status):
        """release --check <commit>: refused unless the commit changes in its data root exactly the moves of the
        requests reached on its parent."""
        if args.stage:
            path, index_py = self.release_stage_path(args.stage)
            root = os.path.join(path, data['rel'])
        else:
            root = data['abs']
        sha = common.rev(root, args.check)
        if not sha:
            raise common.Usage(f'--check: not a commit: {args.check}')
        parents = common.out(root, 'rev-list', '--parents', '-n', '1', sha).split()[1:]
        if len(parents) != 1:
            raise common.Refused(f'--check: {sha[:12]} is {"a merge" if parents else "a root commit"}: a release is '
                                 'judged on its one parent')  # fmt: skip
        specs, left = requests.reached(index_py, root, status, args.at, self.profile.index_args, rev=parents[0])
        self.release_left(left)
        if not specs:
            prefix = common.out(root, 'rev-parse', '--show-prefix').strip()
            changed = common.out(root, 'diff-tree', '-r', '--name-only', '--no-commit-id', parents[0], sha, '--',
                                 f':(top){prefix or "."}').splitlines()  # fmt: skip
            if changed:
                raise transition.refusal(f'{sha[:12]} is not the release to {status}: no request was reached, and it '
                                         'changes the data root', changed)  # fmt: skip
            self.say(f'release: ok {sha[:12]}: no request reached, the data root unchanged')
            return 0
        done = transition.index_run(index_py, root, *self.profile.index_args, 'shape', sha, *specs, '--to', status,
                                    '--root-only')  # fmt: skip
        if done.returncode != 0:
            problems = (done.stdout + done.stderr).strip().splitlines() or [f'index shape: exit {done.returncode}']
            raise transition.refusal(f'{sha[:12]} is not exactly the release of {len(specs)} requests to {status}',
                                     problems)  # fmt: skip
        self.say(done.stdout.strip())
        return 0

    def record(self, args):
        """record: prints the record of the work's branch (every key with a value, or the keys named), or sets the
        keys given as key=value (key=: removed); every word checked before anything is written."""
        names = record.keys()
        if args.pairs and any(word.partition('=')[0] in record.RELEASE_KEYS for word in args.pairs):
            # The keys of a release path (flow) only there: read its record first.
            if record.branch_of(self.work_path(args.work)) is None:
                names = record.keys_of(None)
        wanted = []
        for word in args.pairs:
            key, eq, value = word.partition('=')
            if key not in names:
                raise common.Usage(f'not a key of the record: {key} (the keys: {", ".join(names)})')
            if eq and value and key in record.JSON_KEYS:
                try:
                    value = json.loads(value)
                except ValueError as error:
                    raise common.Usage(f'{key} holds JSON: {error}') from error
            wanted.append((key, eq, value))
        path = self.work_path(args.work)
        for key, eq, value in wanted:
            if not eq:
                continue
            text = json.dumps(value) if key in record.JSON_KEYS and value != '' else value
            if self.dry_run:
                self.say(f'dry-run: would {"record" if value != "" else "remove"}: {key}{"=" + text if text else ""}')
                continue
            record.write(path, **{key: value if value != '' else None})
            self.say(f'recorded: {key}={text}' if value != '' else f'removed: {key}')
        shown = [key for key, eq, _ in wanted if not eq]
        if wanted and not shown:
            return 0
        rec = record.read(path)
        if not wanted:
            self.say(f'branch={rec["branch"] or ""}')
            names = record.keys_of(rec['branch'])
        for key in shown or names:
            value = rec.get(key)
            if value is None and not shown:
                continue
            text = '' if value is None else json.dumps(value) if key in record.JSON_KEYS else value
            self.say(f'{key}={text}')
        return 0

    def carry_language(self, path, label=None):
        """Carries the profile's language setting into a path; prints its line (with label: after "<label>: ")."""
        language = self.profile.language
        if self.dry_run:
            self.say(f'dry-run: would carry the language of {language["from"]} into {language["to"]} of {path}')
            return
        line = settings.copy_language(self.profile.path(language['from']), path, language['to'],
                                      label=language['from'])  # fmt: skip
        self.say(f'{label}: ' * bool(label) + (line or 'language: nothing to carry'))

    def language(self, args):
        """language: the profile's language setting carried into the work's path."""
        if not self.profile.language:
            raise common.Usage('the profile names no language settings file')
        paths = self.work_paths(args.work)
        for path in paths:
            self.carry_language(path, label=path if len(paths) > 1 else None)
        return 0

    def hook(self, args):
        """hook: what a git hook of a work branch path does (hooks.py), with the profile's flow, remote and locks."""
        profile, name, path, rest = self.profile, args.name, args.path, args.arguments
        git_flow = profile.programs['git_flow']
        if name == 'pre-commit':
            hooks.pre_commit(path, git_flow, profile.locked())
        elif name in ('post-commit', 'post-merge', 'post-rewrite'):
            rewrite = rest[0] if name == 'post-rewrite' and rest else None
            said = hooks.post(path, profile.remote, git_flow, rewrite, self.hook_command(),
                              self.push_command(path))  # fmt: skip
            if said:
                self.warn(said)
        elif name == 'pre-push':
            if not rest:
                raise common.Usage('pre-push needs the remote git gives')
            lines = sys.stdin.read().splitlines()
            hooks.pre_push(path, rest[0], lines, git_flow, profile.locked(), origin=profile.remote)
        else:
            raise common.Usage(f'not a hook of a work branch path: {name}')
        return 0

    # The steps of a request with several steps.

    def step(self, args):
        """step start|done|range: the life of the steps of the work's request, with the profile's words. start and done
        run whole in the temporary clone of a data root of its own (own_clone), so their checks read what its remote
        holds, never a checkout left behind by an earlier transition."""
        if self.profile.steps is None:
            raise common.Usage('the profile names no steps (its "steps": the statuses of a step and the words of its '
                               'messages)')  # fmt: skip
        actions = {'start': self.step_start, 'done': self.step_done, 'range': self.step_range}
        work = args.work.partition('/')[0]
        for path in self.work_paths(work):
            if record.branch_of(path) is None:
                raise common.Refused(f'{path} is a release path: it runs no {self.profile.steps.unit}')
        if args.action == 'range':
            return self.step_range(args, self.profile.steps)
        with self.own_clone():
            return actions[args.action](args, self.profile.steps)

    def step_request(self, work, given):
        """The name of the request a step command acts on: --request, else the one the work links; common.Usage for an
        empty name, or when the work links none and none is given."""
        if given is not None:
            if not given.strip():
                raise common.Usage('--request needs a name')
            return self.request_name(given)
        linked = self.request_of(work)
        if not linked:
            raise common.Usage(f'the work {work} records no request: name it with --request <name>')
        return linked

    def settle(self, paths):
        """A step ends only on what the remote holds: common.Refused, one line per reason, for a path not on its work
        branch or with changes not committed (steps.unsettled); then the commits its hook left behind are pushed."""
        refusals = [f'refused: {path}: {problem}' for path in paths for problem in steps.unsettled(path)]
        if refusals:
            raise common.Refused('\n'.join([*refusals, 'nothing was recorded']))
        for path in paths:
            if not self.dry_run and life.off_remote(path, self.profile.remote):
                self.send(path)

    def step_data(self, paths):
        """(the data root the steps are read and written on, the path of the work holding it or None): a data root
        in the work repository is the one in the work's path of the root; one of its own, its own."""
        data, _, _ = self.profile.requests_layout()
        if data['in'] != 'work':
            return data['abs'], None
        own = self.path_name(self.profile.root)
        holder = next((p for p in paths if os.path.basename(p) == own), paths[0])
        return (os.path.join(holder, data['rel']) if data['rel'] != '.' else holder), holder

    def record_step(self, spec, name, step_id, fields, holder):
        """The step record "chore(requests): step <id> of <name>": a commit of the work branch holding the data
        root, pushed, or a transition commit of a data root of its own, made from what HEAD holds."""
        data, _, index_py = self.profile.requests_layout()
        title = f'chore(requests): step {step_id} of {name}'
        if self.dry_run:
            where = f'in {holder}' if holder else f'on {self.where()}'
            self.say(f'dry-run: would commit {title} {where}: {", ".join(f"{k}={v}" for k, v in fields)}')
            return
        if holder is None:

            def operation_on(root):
                """The record on the data root at root."""
                return steps.step_operation(index_py, root, spec, step_id, fields, self.profile.index_args)

            with self.own_clone():
                self.transition_from_head(title, spec, operation_on, body=steps.body(fields), named=True)
            return
        sha = steps.record_in_branch(holder, data['rel'], index_py, spec, step_id, fields, title,
                                     index_args=self.profile.index_args,
                                     agent_marker=self.agent)  # fmt: skip
        self.send(holder)
        self.say(f'{title}: {sha[:12]} pushed to {record.branch_of(holder)}')

    def step_start(self, args, words):
        """step start: the next step of the request started in every path of the work."""
        work = args.work
        paths = self.work_paths(work)
        name = self.step_request(work, args.request)
        spec = f'request:{name}'
        root, holder = self.step_data(paths)
        item = self.show(spec, root)
        if not steps.multi(item):
            raise common.Refused(f'{spec} runs as one {words.unit}, with no step start')
        started = steps.doing(item, words)
        if started:
            self.say(f'already: {spec} {started["id"]} started (its base is recorded)')
            return 0
        step = steps.next_step(item, words)
        if step is None:
            raise common.Refused(f'{spec}: every {words.unit} is done: nothing to start ({words.merge} takes it)')
        if holder is None:
            self.data_branch()  # Refused now, before any merge, when the record would have no branch.
        git_flow, remote = self.profile.programs['git_flow'], self.profile.remote
        refusals = []
        for path in paths:
            why = '' if self.dry_run else life.unfetched(path, remote)
            if why:
                refusals.append(f'refused: {path}: {remote} could not be fetched: {why}')
                continue
            refusals += [f'refused: {path}: {problem}' for problem in steps.path_problems(path, remote, git_flow,
                                                                                            words)]  # fmt: skip
        if refusals:
            raise common.Refused('\n'.join([*refusals, 'nothing was merged or recorded']))
        conflicts = []
        for path in paths:
            state, line, files = steps.merge_base(path, remote, dry_run=self.dry_run)
            if state == 'conflict' and files:
                state, line = self.resolve_items(path, state, line)
            if state == 'conflict':
                self.warn(line)
                conflicts.append(path)
                continue
            self.say(line)
            if state == 'merged':
                self.send(path)
                self.say(f'pushed: {record.branch_of(path)}')
        if conflicts:
            given = f' --request {name}' if args.request else ''
            self.warn(f'resolve each conflict in its path and commit it (git commit --no-edit; its hook pushes it), '
                      f'then run step start {work}{given} again: nothing was recorded; {step["id"]} is recorded then, '
                      f'and its review covers the resolution')  # fmt: skip
            return steps.EXIT_CONFLICT
        base = steps.pairs([(os.path.basename(path), common.rev(path, 'HEAD')) for path in paths])
        self.record_step(spec, name, step['id'], [('status', words.doing), ('base', base)], holder)
        return 0

    def resolve_items(self, path, state, line):
        """After a merge of the base stopped in a path holding a data root kept in the work repository: the files of
        the indexed items completed and the merge committed (item_resolution), one line printed per item kept
        (inbranch.resolved_lines, the base named as it is, its remote taken off); (state, line) as merge_base gives
        them, 'merged' when it committed, the conflict as it was otherwise (the reason on stderr, as
        inbranch.resolve_items words it)."""
        rec = record.read(path)
        message = f'Merge {self.profile.remote}/{rec["base"]} into {rec["branch"]}'
        found = self.item_resolution(path, message, 'nothing was recorded')
        if found is None:
            return state, line
        done, why, kept = found
        self.say_lines(inbranch.resolved_lines(kept, rec['base']))
        if not done:
            self.warn(why)
            return state, line
        sha = common.rev(path, 'HEAD')
        return 'merged', (
            f'merged: {path}: {self.profile.remote}/{rec["base"]} into {rec["branch"]} ({sha[:12]}), '
            f'the files of the items where the merged index names them'
        )

    def item_resolution(self, path, message, after):
        """inbranch.resolve_items in the work branch path, with a data root kept in the work repository that the path
        holds and an index driver library in the profile: its data root, its own index program (path_index; after: what
        its refusal ends with), the name of the profile's merge driver; (done, why, kept). None otherwise: nothing is
        completed."""
        data, lib = self.profile.data_root, self.profile.programs['index_driver_lib']
        if not self.in_work() or not lib or not os.path.isdir(os.path.join(path, data['rel'])):
            return None
        index_py = self.path_index(path, after)
        return inbranch.resolve_items(path, data['rel'], index_py, message, self.profile.index_args,
                                      merged_by=driver.name(lib))  # fmt: skip

    def merge_resolver(self, path):
        """What completes a git merge run in the work branch path that stopped on the files of the index (run.run's
        resolve), or None when item_resolution would complete nothing there: a callable (path, message, theirs) ->
        (done, lines), its lines inbranch.resolved_lines (theirs less the profile's remote), then, when it stays
        stopped, the lines saying why (inbranch.resolve_items's)."""
        data, lib = self.profile.data_root, self.profile.programs['index_driver_lib']
        if not self.in_work() or not lib or not os.path.isdir(os.path.join(path, data['rel'])):
            return None
        remote = self.profile.remote

        def resolve(at, message, theirs):
            """item_resolution in the path at, as lines."""
            done, why, kept = self.item_resolution(at, message, 'the merge stays stopped')
            lines = inbranch.resolved_lines(kept, theirs.removeprefix(f'{remote}/'))
            return (True, lines) if done else (False, [*lines, *why.splitlines()])

        return resolve

    def step_at(self, text, paths):
        """{path name: sha} of --at <path name>=<sha>,... (a sha alone in a work of one path); common.Usage for a pair
        with no sha or an unknown path."""
        names = {os.path.basename(path) for path in paths}
        if text and len(names) == 1 and re.fullmatch(r'[^=,\s]+', text):
            return {next(iter(names)): text}
        found = {}
        for pair in [p for p in (text or '').split(',') if p.strip()]:
            key, equal, sha = pair.strip().partition('=')
            if not equal or not key or not sha:
                raise common.Usage(f'--at takes <path name>=<sha>,...: {pair}')
            if key not in names:
                raise common.Usage(f'--at: no path {key} in the work (its paths: {", ".join(sorted(names))})')
            found[key] = sha
        if text is not None and not found:
            raise common.Usage('--at takes <path name>=<sha>,...')
        return found

    def step_done(self, args, words):
        """step done: the step in doing recorded done, with the sha of each path of the work."""
        work = args.work
        paths = self.work_paths(work)
        at = self.step_at(args.at, paths)
        name = self.step_request(work, args.request)
        spec = f'request:{name}'
        root, holder = self.step_data(paths)
        item = self.show(spec, root)
        if not steps.multi(item):
            raise common.Refused(f'{spec} runs as one {words.unit}, with no step done')
        step = steps.doing(item, words)
        if step is None:
            if steps.next_step(item, words) is None:
                raise common.Refused(f'{spec}: every {words.unit} is done ({words.merge} takes it)')
            raise common.Refused(f'{spec}: no {words.unit} started: run step start {work} first')
        self.settle(paths)
        found = []
        for path in paths:
            branch = record.branch_of(path)
            given = at.get(os.path.basename(path))
            sha = common.rev(path, given) if given else common.rev(path, 'HEAD')
            if given and (not sha or not common.is_ancestor(path, sha, f'refs/heads/{branch}')):
                raise common.Refused(f'{path}: {given} is not a commit of {branch}: nothing was recorded')
            found.append((os.path.basename(path), sha))
        self.record_step(spec, name, step['id'], [('status', words.done), ('sha', steps.pairs(found))], holder)
        after = next((s for s in steps.steps_of(item) if s is not step and s.get('status') != words.done), None)
        self.say(f'next: step start {work} ({after["id"]})' if after else f'next: {words.merge}')
        return 0

    def step_range(self, args, words):
        """step range: the commits of each path (or the one named) the review of the step covers."""
        work, _, named = args.work.partition('/')
        every = self.work_paths(work)
        paths = [self.work_path(args.work)] if named else every
        name = self.step_request(work, args.request)
        root, holder = self.step_data(every)
        item = self.show(f'request:{name}', root)
        data, statuses, _ = self.profile.requests_layout()
        remote = self.profile.remote
        blocks = []
        for path in paths:
            rec = record.read(path)
            why = '' if self.dry_run else life.unfetched(path, remote)
            if why:
                raise common.Refused(f'{path}: {remote} could not be fetched: {why}')
            step, sha = steps.last_done(item, words, os.path.basename(path))
            if sha and common.rev(path, sha) and common.is_ancestor(path, sha, 'HEAD'):
                start, why = common.rev(path, sha), f'the {words.unit} {step["id"]} done'
            elif not rec['base']:
                raise common.Refused(f'{path}: {rec["branch"]} records no base: where its commits start is unknown')
            else:
                tracking = f'refs/remotes/{remote}/{rec["base"]}'
                start = common.out(path, 'merge-base', 'HEAD', tracking, check=False)
                if not start:
                    raise common.Refused(f'{path}: HEAD has no merge base with {remote}/{rec["base"]}')
                why = f'the merge base with {remote}/{rec["base"]}'

            def record_of(sha, path=path):
                """Whether the commit is a record of the request (only its index and file)."""
                return steps.is_request_record(path, sha, data['rel'], statuses.requests, name)

            commits = steps.commit_range(path, start, record_of=record_of if path == holder else None)
            blocks.append({'name': os.path.basename(path), 'from': start, 'why': why, 'head': common.rev(path, 'HEAD'),
                           'commits': commits})  # fmt: skip
        if args.json:
            value = {k: v for k, v in blocks[0].items() if k != 'name'} if len(blocks) == 1 else {'paths': blocks}
            self.say(json.dumps(value, ensure_ascii=False, sort_keys=True))
            return 0
        for block in blocks:
            named_line = f'{block["name"]}: ' if len(blocks) > 1 else ''
            self.say(f'{named_line}from: {block["from"][:12]} ({block["why"]}) to {block["head"][:12]}')
            for line in [*steps.lines_of(block['commits']), steps.summary(block['commits'])]:
                self.say(f'{named_line}{line}')
        return 0

    def reset_steps(self, name, paths):
        """With steps in the profile and a data root of its own: the steps done of request:<name> whose sha a path
        of the new work lacks put back (index steps-reset, a transition commit)."""
        words, data = self.profile.steps, self.profile.data_root
        if words is None or data is None or data['in'] != 'own' or self.dry_run:
            return
        with self.own_clone():
            self.reset_done_steps(name, paths)

    def reset_done_steps(self, name, paths):
        """reset_steps, on the data root as it is now."""
        words, data = self.profile.steps, self.profile.data_root
        _, _, index_py = self.profile.requests_layout()
        spec = f'request:{name}'
        kept, back = [], []
        for step in steps.steps_of(self.show(spec)):
            if step.get('status') != words.done:
                continue
            lacking = []
            for path in paths:
                sha = steps.sha_for(step.get('sha'), os.path.basename(path))
                if sha and not (common.rev(path, sha) and common.is_ancestor(path, sha, 'HEAD')):
                    lacking.append(f'{os.path.basename(path)} {sha[:12]}')
            if lacking:
                back.append(f'- {step["id"]}: not in the new branch ({", ".join(lacking)})')
            else:
                kept.append(step['id'])
        if not back:
            return
        operation = steps.reset_operation(index_py, data['abs'], spec, kept, self.profile.index_args)
        self.transition(f'chore(requests): reset steps of {name}', operation, None, body='\n'.join(back))

    @staticmethod
    def request_name(text):
        """The name of a request given as <name>, <name>.md, request:<name> or request:<name>.md; common.Usage for
        anything else."""
        return requests.item_form(text)[1]

    def given_request(self, text):
        """The name of the request start and open --request are given: a form of request_name, or the path (absolute,
        or relative to the current folder) of its file in the to do or doing folder of the data root (where the index
        configuration places it). common.Usage for a path in neither; common.Refused when the request the index holds
        is in another status than the folder of the path."""
        if not requests.is_path(text):
            name = self.request_name(text)
            if name == requests.README.removesuffix(requests.SUFFIX):
                raise common.Usage(f'a request is given by its name, never {name}: {text!r}')
            return name
        data, statuses, index_py = self.profile.requests_layout()
        templates = requests.file_templates(statuses, self.profile.index_config)
        found = requests.request_at(os.path.abspath(text), data['abs'], templates)
        if found is None:
            folders = ', '.join(f'{os.path.dirname(t)}/' for _, t in sorted(templates.items()))
            raise common.Usage(f'not a request file of the data root ({folders}): {text!r}')
        name, status, folder = found
        if name == requests.README.removesuffix(requests.SUFFIX):
            raise common.Usage(f'a request is given by its name, never {name}: {text!r}')
        code, item, _ = requests.show(index_py, data['abs'], f'request:{name}', self.profile.index_args)
        if code == 0 and item.get('status') != status:
            raise common.Refused(f'request:{name} is {item.get("status")} ({item.get("path")}), not in {folder}/; '
                                 f'nothing was created')  # fmt: skip
        return name


def item_slug(name):
    """The kebab-case slug of an item name for a branch: lowercase, every other character a '-', none doubled or at
    an end."""
    return re.sub(r'-+', '-', re.sub(r'[^a-z0-9]', '-', name.lower())).strip('-') or 'item'


GLOBAL = {'--profile': 'profile', '--session': 'session'}
# The commands whose transitions, with a data root of its own, are made in a temporary clone of its remote (own_clone);
# start, open, discard, start-over, index, step and release do it where they commit.
IN_CLONE = ('repair', 'merged', 'drop', 'archive')


class UsageError(Exception):
    """A command line that cannot be read: exit 2."""


class Parser(argparse.ArgumentParser):
    """An argument parser that raises UsageError instead of printing and exiting."""

    def error(self, message):
        """Raises UsageError with argparse's message."""
        raise UsageError(message)


def level_of(text):
    """The --level of run as it was given: a whole number of 1 or more, or production; argparse.ArgumentTypeError for
    anything else."""
    if text != 'production' and not re.fullmatch(r'0*[1-9][0-9]*', text):
        raise argparse.ArgumentTypeError(f'a whole number of 1 or more, or production: {text!r}')
    return text


def command_parser(name):
    """The parser of the arguments of a command, before any pass-through words."""
    sub = Parser(prog=f'workbranch.py {name}', add_help=False)
    if name == 'open':
        sub.add_argument('branch', nargs='?')
        sub.add_argument('--release')
        sub.add_argument('--at')
        sub.add_argument('--set', dest='fields', action='append')
        sub.add_argument('--work')
        sub.add_argument('--repo')
        sub.add_argument('--repos')
        sub.add_argument('--resume', action='store_true')
        sub.add_argument('--request')
        sub.add_argument('--start-anyway', action='store_true')
        sub.add_argument('--new')
        sub.add_argument('--local-start', action='store_true')
        sub.add_argument('--by')
        sub.add_argument('--fix')
        sub.add_argument('--carry')
    elif name == 'status':
        sub.add_argument('work', nargs='?')
        sub.add_argument('--json', action='store_true')
    elif name == 'stop-check':
        pass
    elif name == 'run':
        sub.add_argument('work')
        sub.add_argument('--level', type=level_of)
        sub.add_argument('--class', dest='klass')
    elif name == 'leave':
        sub.add_argument('target')
        sub.add_argument('sha')
        sub.add_argument('--not', dest='refs', nargs='+', required=True)
    elif name in ('push', 'close', 'discard', 'start-over', 'language'):
        sub.add_argument('work')
    elif name == 'held':
        sub.add_argument('work')
        sub.add_argument('sha')
    elif name == 'merged':
        sub.add_argument('work')
        sub.add_argument('--request')
        sub.add_argument('--sha')
    elif name == 'record':
        sub.add_argument('work')
        sub.add_argument('pairs', nargs='*')
    elif name == 'start':
        sub.add_argument('name')
        sub.add_argument('--start-anyway', action='store_true')
        sub.add_argument('--branch')
    elif name == 'repair':
        sub.add_argument('name')
        sub.add_argument('--reason')
        sub.add_argument('--work')
    elif name.startswith('step '):
        sub.add_argument('work')
        sub.add_argument('--request')
        if name == 'step done':
            sub.add_argument('--at')
        if name == 'step range':
            sub.add_argument('--json', action='store_true')
    elif name == 'drop':
        sub.add_argument('name')
        sub.add_argument('--reason')
        substitute = sub.add_mutually_exclusive_group()
        substitute.add_argument('--substitute')
        substitute.add_argument('--by', dest='substitute')
        sub.add_argument('--work')
    elif name == 'release':
        sub.add_argument('status')
        sub.add_argument('--at', required=True)
        sub.add_argument('--stage')
        sub.add_argument('--check')
    elif name == 'archive':
        only = sub.add_mutually_exclusive_group()
        only.add_argument('--plans', action='store_true')
        only.add_argument('--requests', action='store_true')
        sub.add_argument('--days', type=int)
        sub.add_argument('--work')
    else:
        raise UsageError(f'unknown command: {name}')
    return sub


def index_command_at(arguments):
    """The position of the index program's command in its arguments (after its global options and their values), or
    None when there is none."""
    at = 0
    while at < len(arguments) and arguments[at].startswith('--'):
        at += 2 if arguments[at] in INDEX_VALUED else 1
    return at if at < len(arguments) else None


def parse(argv):
    """The global options, the command and its arguments: an argparse.Namespace with profile, session, dry_run,
    help, command, and the command's own fields (run: argv, the words after --; index: work and arguments; hook:
    name, path and arguments). Raises UsageError."""
    found = {'profile': None, 'session': None, 'dry_run': False, 'help': False}
    rest = list(argv)
    while rest and rest[0].startswith('-'):
        word = rest.pop(0)
        if word in GLOBAL:
            if not rest:
                raise UsageError(f'{word} needs a value')
            found[GLOBAL[word]] = rest.pop(0)
        elif word == '--dry-run':
            found['dry_run'] = True
        elif word in ('--help', '-h'):
            found['help'] = True
        else:
            raise UsageError(f'unknown option: {word}')
    args = argparse.Namespace(**found, command=rest.pop(0) if rest else None)
    if args.help or args.command is None:
        return args
    if args.command == 'index':
        args.work = None
        if rest[:1] == ['--work']:
            if len(rest) < 2:
                raise UsageError('--work needs a value')
            args.work, rest = rest[1], rest[2:]
        args.arguments = rest[1:] if rest[:1] == ['--'] else rest
        return args
    if args.command == 'hook':
        if len(rest) < 2:
            raise UsageError('hook needs <name> <path>')
        args.name, args.path, args.arguments = rest[0], rest[1], rest[2:]
        return args
    if args.command == 'step':
        if not rest or rest[0] not in ('start', 'done', 'range'):
            raise UsageError('step needs start, done or range')
        args.action = rest.pop(0)
        vars(args).update(vars(command_parser(f'step {args.action}').parse_args(rest)))
        return args
    if args.command == 'run':
        if '--' not in rest:
            raise UsageError('run needs the command after --')
        cut = rest.index('--')
        rest, args.argv = rest[:cut], rest[cut + 1 :]
    vars(args).update(vars(command_parser(args.command).parse_args(rest)))
    return args


def shown(error):
    """The text of a refusal: the library's own prefix kept, refused: added when it has none."""
    text = str(error)
    return text if text.startswith(('refused:', 'denied:')) else f'refused: {text}'


def main(argv):
    """Runs the command line; returns the exit code."""
    try:
        args = parse(argv)
    except UsageError as error:
        print(f'error: {error} (--help)', file=sys.stderr)
        return common.EXIT_OK if 'stop-check' in argv else common.EXIT_USAGE
    if args.command == 'stop-check' and not args.help:
        return stop_check(args)
    if args.help:
        print(HELP, end='')
        return common.EXIT_OK
    if not args.command:
        print('error: no command given (--help)', file=sys.stderr)
        return common.EXIT_USAGE
    if not args.profile:
        print('error: --profile <file> is required (--help)', file=sys.stderr)
        return common.EXIT_USAGE
    try:
        entry = Entry(Profile(args.profile), args.session, args.dry_run)
        entry.given_work(args)
        if args.command in IN_CLONE or args.command == 'release' and args.stage is None and args.check is None:
            with entry.own_clone():
                return getattr(entry, args.command.replace('-', '_'))(args)
        return getattr(entry, args.command.replace('-', '_'))(args)
    except common.Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return common.EXIT_USAGE
    except common.Refused as error:
        print(shown(error), file=sys.stderr)
        return common.EXIT_REFUSED


def stop_check(args):
    """Runs stop-check: exit 0 whatever happens (a Stop hook's exit 2 would block the stop with its stderr), an
    error said on stderr only."""
    try:
        if not args.profile:
            raise common.Usage('--profile <file> is required')
        return Entry(Profile(args.profile), args.session, args.dry_run).stop_check(args)
    except (common.Usage, common.Refused) as error:
        print(f'stop-check: {error}', file=sys.stderr)
        return common.EXIT_OK


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
