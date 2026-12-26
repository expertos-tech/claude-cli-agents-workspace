#!/usr/bin/env bash
# Work clones of the maintenance of this repository: each change is made in a local clone under .work/clones/, on its own
# branch from where the git flow gives its type, and pushed at every commit by the clone's git hooks once the company-terms scan of
# what leaves passes; a company term is a warning the owner confirms (push --accept-terms), never a refusal. Writes
# under .work/clones/, the execution record of each work branch under .work/logs/ (open, run:
# workspace/scripts/run-record.py) and the owner's accepted terms next to the terms list. Every move of the index of
# maintainers/ (start, the birth of a loose request, put back, drop, archive, repair, merged, the step records) is a
# commit of a work branch, checked by its shape (index.py shape) before it is pushed; nothing is committed at the root.
# The promotions, fixes and ways down of the git flow (tests/lib/flow.sh) move developer, qa, main and the version tags
# from the root, under the owner's order.
# Modeled on workspace/scripts/aiwp-cmds.sh.
# shellcheck source-path=SCRIPTDIR
set -euo pipefail

# Prints the command reference.
usage() {
  cat <<'USAGE'
Usage: bash tests/caw-work.sh <command> [args] [--help]

The maintenance works in .work/clones/<work>/claude-cli-agents-workspace/: a local clone of this repository on the branch
of the change, started where the git flow developer -> qa -> main gives its type (python3 -I
workspace/scripts/git-flow.py table): an ordinary branch from origin/developer, a fix of qa or main from their last
version. <work> is <yyyy-mm-dd>-<kebab-slug>: the day the work opened and the slug of its branch. The script writes
under .work/clones/ and, for the execution record of a work branch (open, run), under .work/logs/; the root's HEAD and
files never change but by the git flow: promote, bugfix and down move developer, qa, main and the version tags on the
remote, and down and regularize the descent tags (down/<tag>), from the root, under the owner's order (below).

The moves of the index of maintainers/ (index-moves-in-branch BR-4): every one is a commit of a work branch, made in
its clone by the product's script of that branch (python3 -I -B workspace/scripts/index.py --root maintainers
move|add|drop|archive|set) and committed from the working tree by path, its shape checked before HEAD moves
(index.py shape <commit> <items> --to <status>: only the renames of those items' files, their content 100% equal,
and in the index.json files only their entries and only the fields of the operation; the product's index_commit,
workspace/scripts/lib/index-driver.sh, through which no git hook runs), then pushed after the terms scan: the start
(open --request, the first commit of the branch) and the birth of a loose request (open --new), the put back (close
--discard), drop, archive and repair (each in a work clone), merged (before /caw-merge's phase 1) and the step
records. developer holds them only when /caw-merge takes their branch in: the same move in two branches is one
result, and where they differ developer's state wins (the merge driver of the index; merged of the second branch says
the request was delivered by the other work). Meanwhile a request a work branch of origin holds in doing counts as
doing for index next, eligible and status, the start and the drop (index.py --help, "In progress"); those three
fetch origin at the root first (--prune: the tracking refs only).

Commands:
  open <type>/<slug> [--request <name> [--start-anyway] [--new <draft>]] [--resume]
        <type>: feat fix docs refactor test chore perf build ci style, or fix-qa and fix-main (a fix of qa or main,
        /caw-bugfix); <slug>: kebab-case. The product's flow is asked first, always (python3 -I
        workspace/scripts/git-flow.py check-create --by open, as aiwp-cmds.sh open does), and its reason is shown:
        it refuses a permanent branch (developer, qa, main, as the name or the slug), a way-down branch (fix-qa-<sha>/,
        fix-main-<sha>/: only down makes one) and a name of no type of the flow; then the type must be one of the
        list above (the maintenance's filter on top of the flow's). Refused too: the name of a tag, here or on the
        remote. Clones this repository (git clone --local, its hooks folder set there) into
        .work/clones/<today>-<slug>/claude-cli-agents-workspace, points its origin at this repository's origin, fetches
        its branches and tags, creates the branch from the commit the flow gives its type (git-flow.py start: the tip of
        origin/developer; the last version tag of origin/qa or origin/main for a fix), never chosen here (the clone
        keeps no other local branch), records it, its base and its owner (git config caw.branch, caw.base,
        caw.session: below), writes the clone's git hooks (below) and pushes the branch with its upstream, through
        those hooks. Prints "path: .work/clones/<work>/claude-cli-agents-workspace". A clone of the
        same branch, in any work folder, is reused. Refused: a clone of another branch in the folder, and the branch
        already on the remote with no clone here.
        Inside a Claude Code session (CLAUDE_CODE_SESSION_ID, a plain name: letters, digits, '.', '_', '-', 128 at
        most), the session becomes the clone's owner (git config caw.session), new, reused or resumed: a session that
        resumes another one's work becomes its owner, as aiwp-cmds.sh open does (aiwp.session); with no such id the
        owner stays as it is. python3 -I workspace/scripts/session-clones.py --namespace caw lists them.
        A new or reused clone gets the "language" of this repository's .claude/settings.local.json in its own (git
        ignores it there too), keeping its other keys and never replacing a language it has: "language: <it> (from
        the root .claude/settings.local.json)".
        A new or reused clone also gets the identity of its work branch (python3 -I -B
        workspace/scripts/run-record.py init: .work-branch-hash in the clone, kept out of git by the clone's
        .git/info/exclude, never committed) and its folder of logs .work/logs/<id>/ at this root (.work/ kept out of
        git by this repository's .git/info/exclude when it is not ignored); one it has is kept. It prints nothing;
        when it fails, "attention: the execution record of the clone was not started: <why>" and open goes on.
        Every clone, new or reused (and those of promote, bugfix and down), gets the merge driver of the index in its
        own git config: merge.aiwp-index.name and merge.aiwp-index.driver, python3 -I -B '<this root>/workspace/
        scripts/index.py' merge-driver %O %A %B %P, which merges the index.json files .gitattributes names
        (maintainers/requests/, plans/, archive/) record by record (python3 -I -B workspace/scripts/index.py --help,
        "The merge driver"). The root checkout is configured by nobody: developer moves only by a fast-forward there.
        It gets the merge driver of the migration records of a fix too, merge.aiwp-migration.name and .driver,
        python3 -I '<this root>/workspace/scripts/flow-migration.py' merge-driver %O %A %B %P, for
        migration/index.json (.gitattributes): fix by fix, so the records of two fixes merge in a way down.
        A fix of qa or main (fix-qa/, fix-main/) records its fix base (git config caw.start) and gets its migration
        records once pushed (migration, below): the entry of migration/index.json and the skeleton of its guide
        migration/<work>.md, committed alone in the clone ("chore(migration): create <work>") and pushed by its
        hooks. A facilitator: anything that fails there is an "attention: migration:" line, and the open stands.
        --request <name>: the work runs that request (its name, with or without .md), and its start is the first
        commit of the branch, made in the new clone before its first push (index-moves-in-branch AC-3: the root's
        HEAD and files never change, a root with a file not committed or behind origin/developer included). Read
        from the index of the branch (origin/developer, fetched; its work branches fetched too, for the in-progress
        view): request:<name> in to-do and eligible (index.py eligible exit 0; a suggested predecessor out of order
        is a "warning:" line, never a refusal): index.py move request:<name> doing, one commit "chore(requests):
        start <name>" of maintainers/requests/to-do/<name>.md renamed to doing/ and its entry's move, its body "-
        in progress: .work/clones/<work>, branch <branch>", checked by index.py shape <commit> request:<name> --to
        doing before the push; a shape refused, nothing is pushed. Refused with every reason, the clone removed,
        nothing created or pushed: not in the index of origin/developer (a file written or committed only at the
        root says how to take it there); in dev, qa or main (merged already) or in the archive; not eligible
        (exit 1: ready not true; a work branch of origin holding it in doing, the branch named); held only by the
        owner's decision (exit 3: a required predecessor not in dev or beyond, a notWith in doing) without
        --start-anyway: "request:<name> starts only with the owner's decision: <reasons>; /caw-request asks it
        (open <type>/<slug> --request <name> --start-anyway)". In doing in the branch already (a request started
        on developer before the moves went into the branches, or a reused or resumed clone whose branch holds the
        start): no start, open goes on. A reused clone whose branch holds it in to-do gets the start there, pushed.
        Recorded in .work/clones/<work>/.request; refused, creating nothing, when another work records it or this
        work records another request.
        --start-anyway (with --request): the owner decided to start a request held only by its order or its
        concurrency (/caw-request asks, never the model): index.py move request:<name> doing --start-anyway keeps
        the reasons as "accepted" in its history entry, and the commit gets one more body line, "- started by the
        person's decision, out of: <reasons>", as the product's open --request --start-anyway. An eligible request
        starts as without it; every refusal but exit 3 still refuses. close, drop and archive refuse it as a usage
        error (exit 2).
        --new <draft> (with --request): the request is born in this work, never through to-do (index-moves-in-branch
        BR-3, AC-6). <draft> is a file under .work/requests/ of this root whose first "# " line is its title;
        <name> must not be in the index of the branch (nor a file of that name in to-do/ or doing/), else refused,
        creating nothing. index.py add request <name> ready=true summary=<its title> and move <name> doing in the
        clone, then one commit adds maintainers/requests/doing/<name>.md with its entry in doing ("chore(requests):
        add <name>", its body naming the work, the branch and the draft; index.py shape --add --to doing: its
        creation and its start alone in its history), the first commit of the branch, pushed. developer holds it
        only in dev, after /caw-merge. The draft stays where it was.
        --resume: the branch already on the remote with no clone here is checked out from it (the work goes on
        there, nothing pushed) instead of being refused; not on the remote: it starts where the flow gives, with an
        attention: line.
  run <work>[/<clone>] [--level 1|2|3|4|production] [--class <class>] -- <command>...
        Runs the command (no shell) with the clone as the current folder, only when it is on run's list; anything else
        is refused, running nothing, with "not on run's list: run it as a plain command (the permission mode
        decides)". The list:
        - git with no global option and one of add commit status diff log show restore switch checkout branch merge
          rebase reset stash mv rm rev-parse ls-files blame cherry-pick revert fetch grep config, each with its own
          short list of options, matched exactly: an option off the list, an abbreviation of one on it, or a group of
          short flags with a letter off the list is refused (so no --exec, -x or -i for rebase, no --upload-pack, no
          -O for grep, no --output anywhere). fetch names a remote of the clone (git remote), never a path or URL;
          config only reads (--get, --get-all, --list, -l). Never git push: the hooks push, and push below;
        - a script file of the clone: bash <file> [args], sh <file> [args], python3 <file> [args], with no option
          before the file but, for python3, -I and -B (alone or as -IB, -BI: python3 -I -B <file> [args], as the
          rules run Python); python3 [-I] [-B] -m pytest|unittest [args]; any other option is refused;
        - the tools shellcheck shfmt ruff markdownlint-cli2 sha256sum wc diff cat head tail ls grep find mkdir touch cp
          mv rm chmod (no sed: edit with the editor or a script file); find with no -exec, -execdir, -ok, -okdir,
          -delete or -fprint*; rm, mv and chmod -R never on the clone itself.
        Every argument, every value of --opt=value and every attached value of a short option (-t<dir>, -at<dir>)
        that names a path must resolve, symbolic links followed, inside the clone and outside its git dir (.git: its
        hooks and config); /dev/null is fine, ~ is not. When AIWP_TERMS_FILE is not set and this repository finds a
        terms list, exports it, so tests/check.sh in the clone scans with the same list.
        Accepted limit: a script file run through bash, sh or python3 (or a config file a listed tool executes, such
        as .markdownlint-cli2.cjs) does whatever it holds, a file that run's own commands wrote included; run checks
        the command line, never what a script does. The terms scan of push and of the hooks still judges what leaves.
        A command with --accept-terms is refused: the owner confirms it as a plain command (below).
        The command runs through the execution record of the work branch (python3 -I -B
        workspace/scripts/run-record.py run): its output and its exit code as they are, its output also in
        .work/logs/<id>/<first word>/<nnn>-<step>.log at this root and its step (command, start, end, exit code, the
        commit and the session it ran on) in .work/logs/<id>/request-steps.json; python3 -I -B
        workspace/scripts/run-record.py show --root . --clone .work/clones/<work>/claude-cli-agents-workspace lists them.
        A record that cannot be written never stops the command. --level and --class go to run-record.py run as they
        are (its --help: the test level of the command, the class of the failure it runs again for; a value off its
        list exits 2, running nothing); python3 -I -B workspace/scripts/run-record.py footer --root . --work
        .work/clones/<work> prints the footer from the record.
        git merge (the flow merge of the maintenance: the base into the work branch) is refused first, merging
        nothing, when a path changed on either side since the merge base has the attribute merge=aiwp-index and the
        clone's merge.aiwp-index.driver is not configured (git would merge the index as plain text, with no error):
        the message names the configuration and open, which writes it. After a merge that moved HEAD (a --continue
        too), index.py check runs on the data root of each such index it changed; a failure exits 1 (the merge
        stands). The way down (down) checks the same after its merge and before it publishes.
        In a clone of the flow, a command of the plan of its proof ("proof: run in the clone:" of promote --open,
        bugfix --version or down), word for word: its pass is recorded in the clone's check ledger
        (workspace/scripts/check-ledger.sh, git-ignored .history/check-ledger) for HEAD, when nothing was left
        uncommitted before and after and HEAD did not move; "proof: <command>: passed on <sha>, recorded for its
        publication".
  push <work>[/<clone>] [--accept-terms]
        Pushes the branch now, exactly as the hooks do (what an automatic push left behind): the terms scan of what
        leaves runs first, in this script, then git push (never forced) through the clone's pre-push hook, which
        scans again; a removed hook or another hooks path never lets a term out. A company term in what leaves is a
        WARNING, not an error: nothing is pushed, the commit stays in the clone, and the warning says where each
        match is and how to keep it. Exit 1 when it is not pushed.
        --accept-terms: the owner keeps the company terms that match now (the settings ask the owner before this
        runs): their lines of the terms list are recorded in <terms list>.accepted, next to the list (created 600;
        refused inside this repository unless git ignores it), never printed, then the branch is pushed. Later scans,
        and tests/check.sh repo-terms, skip an accepted term, so it is not asked again; a new term warns again.
        Delete a line of that file to be warned about the term again.
  status [<work>]
        Per work that records a request: ".work/clones/<work>  request=maintainers/requests/doing/<name>" ("(missing)"
        when neither its clone nor the root has such a file). Fetches origin (--prune), then one line per clone: branch, commits ahead of
        its base (origin/developer, or origin/qa, origin/main for a fix), commits not on the remote, files not
        committed, and whether the branch is in its base (in-<base>=yes|no); a promotion clone: its flow, tag, HEAD,
        files not committed and whether HEAD is in what it promoted; then one "copy:" line per Docker copy group of the clone (state, host ports). Docker not
        reachable: one line "Docker: not reachable". Without <work>, last: one "stale: maintainers/requests/doing/
        <name>" line per file of that folder at the root that no work of .work/clones/ records.
  publish <work>[/<clone>]
        Publishes what the clone changed against origin/developer (committed or not, new files included), so the
        owner can test it:
        - a tool (workspace/tools/<tool>/, other than its *.md and docs/): that tool as a copy, from the clone, in
          its own Docker group agent_<MMDD>-<slug>--<tool> (-- never collides with another work's group), through an override file
          .work/clones/<work>/agent-<tool>.compose.yaml (the group's own images, no fixed names, every published port
          moved to a random free port in 61000-65535, the variables AGENT_PORT_<SERVICE>_<PORT> in its environment;
          workspace/scripts/agent-copy.py, as aiwp-cmds.sh up). Its configuration is read from the
          installed workspace: AIWP_WORKSPACE (default $HOME/Development/ai-workspace), its custom/env/<tool>.env and,
          through AIWP_CUSTOM_DIR, its custom/config/. A tool with no compose.yaml has nothing to publish.
        - a path of the area installer of the clone's tests/proofs.json (python3 -I -B tests/proofs.py areas
          <path>: install.sh, tests/test-install.sh, setup-claude.sh, aiwp.sh, the scripts the product's hooks
          call, its settings and manifest, workspace/.gitignore): a test installation, bash tests/test-install.sh in
          the clone (its output in .work/clones/<work>/agent-test-install.log). A map that cannot be read: exit 1,
          nothing published.
        - anything else alone (documentation, translations, maintainers/, .claude/, which never reaches an
          installation, a product rule, a script no hook calls, tests/check.sh): "nothing to publish".
        Prints each copy's ports and addresses and where the test installation is. Exit 1 when one failed.
  close <work> [--discard [--start-over]]
        Fetches origin and refuses, listing what would be lost, when the work folder holds something that is not a clone
        made by open or a file of the work (.request, attempts.json, agent-*), or a clone with files not committed, a
        stash, commits not on the remote, or its branch not in its base (a promotion clone: its HEAD not in what it
        promoted). Otherwise deletes .work/clones/<work>/ and
        then the remote work branch (git push <clone's origin URL> --delete, from this repository). --discard deletes
        the folder anyway and leaves the remote branch. The folder goes first, read-only files included (a test
        installation's: chmod -R u+rwX, no symlink followed); the remote branch only once it is all gone, so a delete
        that fails exits 1, lists what is left and leaves the remote branch and the clone to close again. Before
        the folder goes, the work's Docker copy groups are destroyed: the groups of its agent-*.compose.yaml files
        and the agent_ projects whose compose folder lies in a clone, by the label com.docker.compose.project and only
        when the name matches ^agent_[0-9]{4}-[a-z0-9][a-z0-9-]*$; a refused close destroys nothing.
        The request the work records (open --request): with --discard it goes back to to-do first, before anything
        is deleted, as a commit of the work branch: index.py move request:<name> to-do in the clone (doing/<name>.md
        to to-do/), "chore(requests): put back <name>", checked by index.py shape --to to-do and pushed; the remote
        branch stays and holds it in to-do, so the in-progress view no longer counts it. Refused, nothing deleted:
        the clone off its branch or with a change not committed in those paths, the shape refused, the commit not
        pushed. A request not in doing in the clone's branch (merged already, or never started there), or no clone:
        an attention: line, nothing moved; one in doing on origin/developer (started there before the moves went
        into the branches) stays so there until a branch holding its put back enters developer, said. Without
        --discard it never moves (/caw-merge moved it to dev, merged below).
        --start-over (with --discard: start the request again): the work branch of each clone is deleted on the
        remote first (only a work branch, never developer or main; --force-with-lease with the sha the clone pushed
        last, caw.pushed, so a commit pushed there from elsewhere refuses the close and keeps the folder; a clone
        with no caw.pushed refuses it too, never leasing on its tracking ref), then the folder goes; nothing is
        committed, and the request stays as developer has it (its start went with the branch). Then: open
        <type>/<slug> --request <name>.
  drop <name> [--reason <text>] [--by <name>] [--work <work>]
        /caw-request --drop and /caw-draft-prompt --drop: a request in to-do or a plan in planning (<name>, plan:<name>
        or request:<name>; with or without .md) goes to maintainers/archive/dropped/ in a work clone (index-moves-in-
        branch AC-7): with --work, that open clone; without, the clone of docs/drop-<name>, reused when it is open,
        else opened by open (and closed again when the drop is refused). Its index is the branch's, fetched first:
        one commit "chore(requests): drop <name>" (index.py drop, checked by index.py shape --to dropped), then with
        --reason or --by a second one, "chore(requests): record the drop of <name>" (index.py set <name> reason=<text>
        by=<name>, which also moves the after and notWith references to it onto the substitute; shape --set
        reason,by), both pushed. Refused, nothing committed: not in the index of the branch; a request in doing (in
        the branch, on a work branch of origin, the branch named, or recorded by a work here: close its work first,
        close <work> --discard), dev, qa or main; a plan promoted (/caw-archive takes it); one in the archive
        already; a promotion clone or a fix of qa or main as --work; a change not committed in the paths it commits.
        Prints the clone's path and "next: /caw-merge from the clone": developer holds the drop only after it.
  archive [--plans|--requests] [--days <n>] [--work <work>]
        /caw-archive: the requests in main and the plans promoted for more than <n> days (default 7) go to
        maintainers/archive/requests/ and plans/, listed, in one commit of a work clone (--work, else the clone of
        chore/archive-<today>, as drop's): "chore(archive): archive <n> requests and <m> plans" (index.py archive,
        checked by index.py shape --to archived), pushed; "next: /caw-merge from the clone". Nothing old enough:
        "nothing to archive: nothing committed" (a clone opened for it is closed again).
  merged <work> [--request <name>]
        /caw-merge: the request of the work (the one it records; one that never went through doing: --request
        <name>) moves to dev in the work branch, with its Execution block, before phase 1: index.py set
        request:<name> repos=[{"name": "claude-cli-agents-workspace", "sha": <HEAD of the clone>}] (the commit with
        the work and the changelogs, which phase 1 judges with this one on top: an ancestor of what enters developer,
        so the promotions find it) and index.py move request:<name> dev, in one commit of the clone,
        "chore(requests): merged <name> into developer", its body naming the sha and the work ("- work:
        .work/clones/<work>"), checked before it is made (index.py shape --to dev --set repos --edited: its file,
        with the block, and its entry only) and pushed by the clone's hooks. Delivered by the other work
        (index-moves-in-branch BR-6, AC-5): origin/developer, fetched, holds it in dev or beyond and no merged commit
        there names this work: "request:<name> was delivered by the other work (<status> on developer): nothing
        committed; its file and entry stay as developer has them", exit 0, and /caw-merge goes on with the rest of
        the branch (merged commits with no "- work:" line, from before it, count as this work's). Refused, nothing
        changed: a fix of qa or main or its way down (/caw-bugfix records its request, never merged); a request not
        in to-do, doing or dev; a request with more than one step and a step not done, read from the index of the
        work branch ("refused: <the steps left>: ...; /caw-request <name> runs <next> next; nothing changed", the
        product's index_steps_done, multi-step-requests BR-1); any other change not committed in the clone; origin
        not fetched. In dev already with that sha: "already". No <work>: a usage error (the root commits nothing).
  step start|done|range <work> [--request <name>]
        A step of a request with more than one step (multi-step-requests BR-2, BR-3, BR-4, BR-11, BR-12), as the
        product's bash scripts/aiwp-cmds.sh step, from the root; the request is the one the work records (else
        --request). Its step records live in the index of the work branch: each is one commit of the clone made from
        its HEAD (the product's index_head_set: index.py set <name> --step <id> ..., checked by index.py shape --step
        before HEAD moves), "chore(requests): step <id> of <name>", then pushed after the terms scan. Refused, nothing
        changed: a promotion clone, a fix of qa or main or its way down, a request with one step or none (it runs as
        one stage, its records as before), every step done (/caw-merge takes it), the clone off its branch, with a
        change not committed or a commit it cannot push.
        start: the current step (the one doing, else the first not done) starts from the current developer: fetched,
        merged into the work branch (git merge --no-ff -m "Merge origin/developer into <branch>", pushed by the
        clone's hook; "up to date" when developer has nothing new, no merge commit), then HEAD recorded as its base,
        status doing. A conflict: "conflict: <files>", the merge left in the clone, nothing recorded, exit 3; resolve
        it and commit, then start again (the resolution becomes the base). Started already: "already".
        done [--at <sha>]: the step doing, with its base, is done; its sha the commit its review approved (HEAD, or
        --at, an ancestor of HEAD; <repo>=<sha> taken too, as the product's). index.py refuses it while the
        request's file has no "## Stopped — <step> — <yyyy-mm-dd>" section in HEAD (commit it first).
        range [--json]: what the review of the step closing covers, after a fetch of developer: this root's
        workspace/scripts/step-range.py on the clone, from the sha of the step done last (an ancestor of HEAD; none:
        origin/developer...HEAD), skipping the merges with nothing of their own and the step records
        (maintainers/requests/index.json and the request's file, which share the work branch here).

The git flow (git-flow BR-8, BR-11, BR-12, BR-24, BR-29; the decisions are workspace/scripts/git-flow.py and
flow-version.py, the moves the libraries of workspace/scripts/lib/: the lock and log of the repository, the tag check
and object, the atomic push, the merge lock, the closing check). Each publication runs only under the owner's order of
this session when it runs in a Claude Code session (the UserPromptSubmit hook tests/caw-order.py records each
/caw-promote and /caw-bugfix the owner types in .history/merge-orders/; an order for qa is none for main, and one that
ended in a publication is spent; a fix is versioned, published, taken down and closed only under /caw-bugfix --merge
[<work>], one naming a work for that work only: a /caw-bugfix qa or main only opens and works it, and nothing of it is
versioned, tagged or warned of before the --merge), takes the lock of this repository (.work/merges/), scans what leaves for company
terms (a term the owner has not kept is a WARNING, never the term printed, and the command stops, nothing moved, until
the owner rewords it or keeps it: the same command again with --accept-terms, recorded in the accepted list of push
--accept-terms), and pushes from the root, never forced: the branches and the annotated tag in one atomic
push, the tag checked first (never moved or reused). Then the root's local branches and tag follow, and the closing
check runs. Outside a session nothing asks for an order.
Two tag series (git-flow part 2, BR-10, BR-11), each with its own rc counter (flow-version.py --prefix): the product's
vX.Y.Z (vX.Y.Z-rc.N) of workspace/CHANGELOG.md, made only when workspace/ or install.sh changed, and the
maintenance's vmX.Y.Z (vmX.Y.Z-rc.N) of the root CHANGELOG.md, made at every publication (the first continues its
sections: vm0.2.0); the root CHANGELOG.md records the product's under "### Product" of its newest section. A
changelog whose Unreleased is in groups ("### <title> (minor|patch)") releases each group as a version of its own,
numbered from the oldest up above the newest version of its series, the lower sections "Published within" the tag:
one tag per series per publication, on its newest version. <tags> is the tags of one publication, product first,
separated by a space: its version commit is "chore(release): <tags>", and they go in its one atomic push.
  promote qa|main --open
        The clone of a promotion, .work/clones/<today>-promote-<qa|main>/claude-cli-agents-workspace, on a detached HEAD
        (it pushes nothing: its publication does). qa: at origin/developer; refused when something is pending at the
        root (a file not committed, a commit of developer origin lacks: BR-12), origin has no qa (not adopted yet), qa
        holds a fix developer lacks, developer is qa, the product changed with nothing to release in
        workspace/CHANGELOG.md, a file workspace/migrations/X.Y.Z.md added since the last final product tag named
        for a version no group of this publication gets nor the cycle in qa published (the file and each group with
        its version named), or the root CHANGELOG.md has nothing to release; the versions are the next candidates
        (flow-version.py next: groups numbered above the cycle in QA; a category form renames it in place), the
        changelogs released as them (to-rc --prefix), the record of the product's candidate written in the root's
        newest section after its release. main: at
        the newest maintenance candidate qa holds (what entered qa after it stays out, said); refused with none, its
        final already there, or main not inside it (code never homologated: the owner decides); the versions are its
        final and, when qa holds a product candidate not final yet, the product's; the changelogs made final
        (to-final --prefix: every candidate section of the cycle) and, with a product version, workspace/VERSION
        written. Prints one "version:" line per series (the tag and the versions its groups became), the
        plan of the proof ("proof:" lines: whether the product and the maintenance changed, its records and documents
        aside; then "proof: run in the clone: <command>", recorded in the clone, git config caw.proof: the
        validations of what it promotes, never a suite or a test installation, since each area was proven by the
        request that changed it: qa, bash tests/check.sh --validations --base origin/qa --i18n-pending; main,
        strict, bash tests/check.sh --validations --base <last final tag of main>) and the path. With an index of
        maintainers/, the requests of the promotion are moved there too, staged for the version commit (index-json
        part 4, BR-5, D-28): every request of dev (qa, for main) whose recorded sha (repos, this repository) is in the
        commit promoted (index.py reached qa|main --at claude-cli-agents-workspace=<it>) goes to qa (main) through
        index.py move: "requests: <n> moved from dev to qa in the version commit: <names>", and "requests:
        request:<name> stays in dev: <why>" for the others. The session completes the version commit there, one
        commit "chore(release): <tags>", then runs the command of the plan through run (above), which records its
        pass.
  promote qa|main <work> <sha> [--accept-terms]
        The publication of that clone: HEAD is "chore(release): <tags>" with nothing left uncommitted, it is <sha>,
        the commit the proof judged, and each command of the plan of its proof has a pass of <sha> recorded by run
        (a command with none is named with the run to make; anything else: refused, nothing moved). qa: developer
        still where the clone opened, the version commit on it, qa inside it; one push of developer and qa to it and
        the tags. main: the newest candidate still the one the clone opened at, HEAD that candidate plus its one
        version commit, main inside it; the document proof first, of the documents main gets, the root
        CHANGELOG.md, docs/ and maintainers/ among them: their place and references (workspace/scripts/flow-docs.py
        check) and their standard (workspace/scripts/validate.sh --only markdown, on a copy under workspace/tmp/);
        a finding refuses, nothing moved; one push of main
        (and qa, when qa is the candidate) to it and the tags; then "next: ... down <work>", the cycle close. Prints
        "promotion done: <tags> at <sha>" and the closing check.
        Both: in maintainers/, the version commit holds only requests/index.json and pure renames (content 100%
        equal) of request files from requests/dev/ to qa/ (qa/ to main/), the index changed by those moves alone
        (index.py shape, field by field, on a commit of its maintainers/ over the commit promoted), and exactly the
        requests index.py reached names there; anything else: refused, nothing moved. The rest of the version commit
        (the changelogs, the translations, workspace/VERSION) is as before. qa and main never get a commit of their
        own for a request.
  bugfix <work> --version
        Under the owner's /caw-bugfix --merge [<work>] (like the publication and down; refused under a /caw-bugfix qa
        or main alone, which only opens and works the fix, naming the /caw-bugfix --merge <work> to type).
        In a fix clone (open fix-qa/<slug> or fix-main/<slug>): the version of each series from the product's
        python3 -I workspace/scripts/flow-bugfix.py version --prefix v|vm (the changelog of the series as the clone
        holds it, the tags of origin): qa, the next patch of the newest version qa holds as its rc.1 (v0.2.0-rc.1
        gives v0.2.1-rc.1); main, the patch of the version main holds, a version a final tag used passing to the
        next and a qa candidate never blocking it (main vm0.1.0 with vm0.1.1-rc.2 in qa gives vm0.1.1); the
        maintenance with no final tag on main yet continues the newest final section of CHANGELOG.md. The
        product's only when the fix changes workspace/ or install.sh. The changelogs released as them by
        flow-bugfix.py changelog (Unreleased becomes the section of the fix; group form: one section, the newest
        group's title), the record of the product's version in the root's (in its Unreleased first for a fix of
        the product alone) and, for a product patch of main, workspace/VERSION. The message of each tag says the
        version it patches ("vm0.1.1: a patch of vm0.1.0"), recorded in the clone for its publication. Prints one
        "version:" line per series and the plan of its proof, recorded in the clone (caw.proof): "proof: run in the
        clone: bash tests/check.sh --merge --base origin/qa --i18n-pending" (main: --base origin/main, strict), the
        validations of the fix (a fix branch gets no check of the area proofs, as a work branch), never a suite
        because it exists nor a whole area proof because the fix touches the area; and "proof: its tests are those
        bash workspace/scripts/execute-before-commit.sh <clone> <fix branch> origin/<qa|main> names", each run by
        name through bash tests/caw-work.sh run <work> --level 3 -- <test>: a partial run is the proof. The session
        runs the plan through run on the version commit. Prints the gaps of
        the migration records of the fix (one "migration: ..." line each; never a stop) and writes their status
        published into migration/index.json, left for the version commit: nothing is committed on qa or main after
        the publication, so the record goes up inside it.
  bugfix <work> <tags> [--accept-terms]
        The publication of the fix: <tags> as --version printed them; HEAD is "chore(release): <tags>", with a pass
        of the plan of its proof recorded by run on it (none: each run to make is named, nothing moved), pushed as it
        is (its hooks scanned it), the merge lock (git-flow.py check-merge: only its own commits, nothing of another
        permanent branch), qa or main inside it; one push of qa or main and the annotated tags, each with the
        message --version recorded; the fix branch leaves the remote. Then "next: ... down <work>". The gaps of the
        migration records are printed first; it goes on. Nothing of the way down (a candidate of qa, a descent
        tag) happens before this publication.
  down <work> [--accept-terms]
        The way down of the fix of <work>, or the cycle close of the production of <work>, one step at a time, main ->
        qa -> developer, until none is pending (a branch that does not hold the one above it): a lower branch inside the
        upper one fast-forwards to it (but a step of a fix with its migration record, below); any other gets a
        way-down clone, .work/clones/<work>-to-<lower>/ on
        fix-<upper>-<sha>/<slug> (git-flow.py start: the tip of the lower branch), with the upper commit merged and
        pushed by its hooks. "conflict: <files>" (exit 1): the session adapts them there, keeping the fix and the
        newer work below (the development version never goes back), git add, git commit. Then the same command
        publishes it (pushed as it is, holding the upper commit, the merge lock, the lower branch inside it), the
        way-down branch leaves the remote, and the next step runs. No suite runs in a way down: a clean merge (exit
        0) carries commits already proven and needs no proof; an adapted one (HEAD differs from what git merges by
        itself, git merge-tree --write-tree) gets the plan "proof: run in the clone: bash tests/check.sh
        --validations --base origin/<lower> --i18n-pending" alone, recorded in the clone (caw.proof), never a whole
        area proof because the adaptation touches the area; its tests are those bash
        workspace/scripts/execute-before-commit.sh <way-down clone> <way-down branch> origin/<lower> names, each
        run by name through bash tests/caw-work.sh run <work> --level 1 -- <test> (a partial run is the proof). It is
        published only with a pass of the plan recorded by run on its HEAD (none: the run to make is named, exit 1,
        nothing moved). A step has no review, adapted or not (bugfix-flow BR-15): only those tests. Prints "fix done"
        or "cycle closed" with the closing check, and spends the order. A fix: under /caw-bugfix --merge [<work>];
        at its end, before "fix done", close's own check (close_losses), read only, on every work of the fix (<work>
        and each <work>-to-<lower> left in .work/clones/), all or none: every one passes, one "close: <work>" line
        each (the session runs its footer, then close <work> of each line), "fix done", and the order is spent; any
        would lose something, close's "refused: closing .work/clones/<work> would lose:" lines, exit 1, nothing
        closed in any of them and the order not spent: settle it, then down again lists the works to close.
        A fix goes down by its migration records, as the product's way down does (bash workspace/scripts/aiwp-cmds.sh
        bugfix --help, down): each step prints the guide of the step, then merges by the situations of the
        corrections on the branch below the target (already-fixed: the lower branch's tree kept but the changelogs;
        mixed: the lower version of the files of those already-fixed; adapt: the merge left uncommitted for the
        session, exit 1); a step the script merges records merged and synchronized in the way-down clone, committed
        there before the step is published. A step that could fast-forward goes through its way-down clone all the
        same when the upper commit holds the record of the fix published: the clean merge, its outcomes (merged)
        committed there, published in the same run as a merged step is; so each branch's copy of the records holds
        the outcome of its own step, written by the step. The
        publication of a step prints each outcome missing; the last one, into developer, writes the status done
        there. migration/ never makes a step adapted, and a file kept as the lower branch has it for a correction
        synchronized on the step needs no proof. No record: one line, and the way down by the code.
        The versions of a way down of a fix are the product's (python3 -I workspace/scripts/flow-bugfix.py
        down-version, down-changelog, package), per series of the fix's tags, when the lower branch is not inside
        the upper one: into qa, a new candidate (qa vm0.2.0-rc.1, fix vm0.1.1: vm0.2.0-rc.2, its message
        "vm0.2.0-rc.2: includes the fix vm0.1.1"), pushed with qa at the publication of the step, or none (a closed
        cycle: a fast-forward); into developer, never a version tag: its top title moves when it is the version the
        fix took, else it stays ("version:" lines). The merge writes CHANGELOG.md and workspace/CHANGELOG.md with
        down-changelog (--fix the fix's section, its entries into Fixed of the top version or, in group form, of
        the newest group; --top the new candidate or title), never git's text merge; a changelog that is that text
        needs no proof. Developer gets the one descent tag of the fix, down/<the vm tag the way down carries>
        (python3 -I workspace/scripts/git-flow.py descent), annotated, in the same push as developer (a rerun that
        finds it there skips it). A conflict writes the analysis package (index.txt, the trees, fix.diff,
        lower.diff, conflicts.txt) to .work/way-down/<work>/<lower>/ of the root, named in the "next:" line.
  regularize <upper> <lower>
        At the root, under any /caw-bugfix of the owner (qa, main or --merge): a way down whose content <lower> already holds (taken by
        another route) gets its descent tag. <upper> <lower> is a pair of the way down (main qa, qa developer).
        Refused, nothing moved, when merging <upper> into <lower> of the remote changes anything of <lower>'s tree
        or conflicts (the way down is due: down <work>), or when <upper> holds no vmX.Y.Z; else the annotated
        down/<the vm tag <upper> carries> on the tip of <lower>, pushed alone, and the product's check of the pair
        (git-flow.py way-down) printed. <lower> already holding <upper>: nothing to do, exit 0.
  migration <work> create|suggest|record|outcome|status|check|show|corrections [args]
        The migration records of the fix of <work> (/caw-bugfix): the product's writer (python3 -I
        workspace/scripts/flow-migration.py --help: the commands, their options and output) and library, on
        migration/ of a clone, flat: migration/index.json and migration/<work>.md. create, suggest and record work
        in the fix clone (.work/clones/<work>/, before its publication; --clone claude-cli-agents-workspace=<it> is
        given to the writer; suggest and record fetch the branch below first); outcome --step <lower> in the
        way-down clone of that step when it is open; the rest in the newest of the way-down clone into developer,
        into qa, and the fix clone. Each write is committed alone in that clone ("chore(migration): <event> <work>",
        the migration files only) and pushed by its hooks after the terms scan. The key of this repository is
        claude-cli-agents-workspace. Exit: the writer's (check: 1 for a gap).

  index <command> [args]
        The index of the requests and plans of maintainers/ (requests/, plans/, archive/, one index.json each): the
        product's script of this checkout, python3 -I -B workspace/scripts/index.py --root maintainers --group-alias
        all=prod --self-repo claude-cli-agents-workspace <command> [args] (show and reached find this repository,
        whatever its folder is named), adding nothing (list, show, find, next, add, set, move, drop, archive, history,
        check: its --help), but to status, the views of /caw-new-request --status: --run-command /caw-request,
        --plan-command /caw-new-request, --works-source 'caw-work.sh status', --close-command 'bash tests/caw-work.sh
        close', --works, the works of .work/clones/ that record a request, with their clones, as status reads them,
        and the session of each request and whether it runs (tests/caw-session-name.py works), and --language, the "language" of this
        root's .claude/settings.local.json (none: English labels; a --language of the call wins). The focus all counts as the group prod. Exit codes
        are its own.
        next, eligible and status fetch origin at the root first (--prune; the tracking refs only), so the
        in-progress view reads the work branches as origin holds them.
        Two commands are this script's, as the product's aiwp-cmds.sh index takes them: move <name> doing --repair
        --reason <text> [--work <work>] is a commit of a work clone (--work, else the clone of fix/repair-<name>, as
        drop's), "chore(requests): repair <name>": a request in dev in the branch's index with a step not done back
        to doing, the reason in its history and in the body, "- reason: <text>", checked by index.py shape --to doing
        --repair, pushed, "next: /caw-merge from the clone", then /caw-request <name> on a new branch (every step
        done, or one step or none, refused: nothing to repair; with no reason, index.py says what is missing, nothing
        written); and repairs names it in its repair lines (--index-command "bash tests/caw-work.sh index").

Git hooks of a clone (written by open into the clone's .git/hooks, with the clone's core.hooksPath set to it; never
part of any repository). They call this script by the absolute path it had when it ran open.
  pre-commit                 the commit lock of the git flow, in a session only: a commit goes on the clone's own
                             branch (a detached HEAD refused, a rebase of the branch passes), on the base it recorded
                             (git-flow.py check-commit). A promotion clone commits on its detached HEAD.
  post-commit, post-merge    push the branch as push does: the terms scan, then git push origin HEAD:refs/heads/
                             <branch>, never forced. Nothing on a detached HEAD, during a rebase, or with another
                             branch checked out.
  post-rewrite               the same at the end of a rebase; an amend is pushed by post-commit.
                             A push not made (a company term's WARNING, or a refusal) says what to do and never fails
                             the commit: the commit stays in the clone.
  pre-push                   reads every ref line first, then refuses the whole push of a permanent branch (developer,
                             qa, main: git-flow.py type), a tag or any ref outside refs/heads/, and anything from a
                             promotion clone; these locks of the flow hold in a Claude Code session only (CLAUDECODE,
                             or Claude Code among the processes above: git-flow.py session; when it cannot tell, they
                             hold), and step aside for a terminal outside it. Always refused: a push that is not a
                             fast-forward (a force push: an amend or a rebase of pushed commits). A deletion of another
                             branch passes. To a scratch
                             destination, an absolute path (no named remote, no URL) to a folder inside the clone's
                             own tmp/, links resolved (the throwaway repository of tests/test-install.sh), any
                             branch passes, developer and main included; a tag, a ref outside refs/heads/ and a force
                             push stay refused there too, and the scan below still runs, with the commits origin
                             already has counted as sent (scanned when they left). Then it scans what
                             leaves, the commits the remote does not have (git ls-remote): every version of a file
                             they add or change, the paths of those files, their messages, and their author and
                             committer names and e-mails, against the terms list (tests/lib/terms.sh, the
                             lookup of tests/check.sh --help) less the accepted terms. A match stops the push with a
                             WARNING (the repository is public; keep the term with push --accept-terms, or rewrite the
                             commits not on the remote) after the lines <commit>:<path>:<line>:<text>; never paste
                             those lines into an issue, a commit or a pull request. AIWP_TERMS_FILE naming no file
                             and a remote that cannot be read refuse; no terms list prints
                             "SKIP terms scan: no terms list" and the push goes.

Internal: _autopush <clone> [<post-rewrite kind>], _prepush <clone> <remote> (the ref lines on stdin), _precommit
<clone>.

Environment: AIWP_WORKSPACE (publish: the installed workspace the tools' configuration comes from); CAW_TEST_INSTALL
replaces bash tests/test-install.sh in publish (tests; it gets the clone as its argument); CLAUDE_CODE_SESSION_ID (the
session whose order promote, bugfix and down read, and that open records as the clone's owner).

Exit codes: 0 ok; 1 refused or failed; 2 usage error.

Examples:
  bash tests/caw-work.sh open feat/autonomous-work --request autonomous-work      # its start, the first commit
  bash tests/caw-work.sh open feat/invoice-pdf --request invoice-pdf --start-anyway # the owner's decision
  bash tests/caw-work.sh open docs/quick-fix --request quick-fix --new .work/requests/quick-fix.md
  bash tests/caw-work.sh open feat/autonomous-work --request autonomous-work --resume
  bash tests/caw-work.sh run 2026-11-18-autonomous-work -- git status --short
  bash tests/caw-work.sh run 2026-11-18-autonomous-work -- bash tests/check.sh --base origin/developer --i18n-pending
  bash tests/caw-work.sh push 2026-11-18-autonomous-work
  bash tests/caw-work.sh push 2026-11-18-autonomous-work --accept-terms   # the owner keeps the term warned about
  bash tests/caw-work.sh status
  bash tests/caw-work.sh publish 2026-11-18-autonomous-work
  bash tests/caw-work.sh close 2026-11-18-autonomous-work
  bash tests/caw-work.sh merged 2026-11-18-autonomous-work                         # under /caw-merge, before phase 1
  bash tests/caw-work.sh step start 2026-11-18-autonomous-work                     # /caw-request, a step starts
  bash tests/caw-work.sh step range 2026-11-18-autonomous-work                     # what its review covers
  bash tests/caw-work.sh step done 2026-11-18-autonomous-work                      # approved, its Stopped committed
  bash tests/caw-work.sh index move autonomous-work doing --repair --reason "merged with step3 left"
  bash tests/caw-work.sh close 2026-11-18-autonomous-work --discard                # put back in the work branch
  bash tests/caw-work.sh close 2026-11-18-autonomous-work --discard --start-over   # then open ... --request again
  bash tests/caw-work.sh promote qa --open                                          # under /caw-promote qa
  bash tests/caw-work.sh promote qa 2026-12-06-promote-qa
  bash tests/caw-work.sh open fix-main/login-null                                  # under /caw-bugfix main
  bash tests/caw-work.sh bugfix 2026-12-06-login-null --version                     # under /caw-bugfix --merge
  bash tests/caw-work.sh bugfix 2026-12-06-login-null v0.2.1 vm0.3.1               # the tags --version printed
  bash tests/caw-work.sh migration 2026-12-06-login-null suggest --key claude-cli-agents-workspace --commit HEAD
  bash tests/caw-work.sh down 2026-12-06-login-null
  bash tests/caw-work.sh regularize qa developer                                    # under /caw-bugfix
  bash tests/caw-work.sh drop old-idea --reason "absorbed" --by new-idea           # /caw-request --drop
  bash tests/caw-work.sh archive --days 14                                          # /caw-archive
  bash tests/caw-work.sh archive --work 2026-11-18-autonomous-work                  # in an open clone
  bash tests/caw-work.sh index next
  bash tests/caw-work.sh index show index-json-part-1
USAGE
}

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
script="$root/tests/$(basename "${BASH_SOURCE[0]}")"
work_root="$root/.work/clones"
clone_dir=claude-cli-agents-workspace
# A work branch: an ordinary type, a fix of qa or main (open), or a step of a way down (down); the flow decides which
# one open may create (python3 -I workspace/scripts/git-flow.py check-create --by open, always asked) and each one's
# base; ordinary_re is only the maintenance's filter of the types on top of it (the product's commit types plus style).
branch_re='^(feat|fix|docs|refactor|test|chore|perf|build|ci|style|fix-qa|fix-main|fix-qa-[0-9a-f]{7,40}|fix-main-[0-9a-f]{7,40})/[a-z0-9]+(-[a-z0-9]+)*$'
ordinary_re='^(feat|fix|docs|refactor|test|chore|perf|build|ci|style|fix-qa|fix-main)/[a-z0-9]+(-[a-z0-9]+)*$'
zero_re='^0+$'
requests=maintainers/requests
# The name of a request file of maintainers/requests/: one file, no folder.
request_re='^[A-Za-z0-9][A-Za-z0-9._-]*$'

# Succeeds when a name is a work name, <yyyy-mm-dd>-<kebab-slug>: the product's pattern (workspace/scripts/guard-bash.py
# WORK_NAME), asked through tests/lib/caw_common.py work-name (flow_common, tests/lib/flow.sh), never a copy.
is_work_name() {
  flow_common work-name "$1"
}

# Prints an error and exits with the given code.
die() {
  local code="$1"
  shift
  echo "error: $*" >&2
  exit "$code"
}

[ -r "$root/tests/lib/terms.sh" ] || die 1 "tests/lib/terms.sh not found"
# shellcheck source=lib/terms.sh
. "$root/tests/lib/terms.sh"
[ -r "$root/tests/lib/flow.sh" ] || die 1 "tests/lib/flow.sh not found"
# shellcheck source=lib/flow.sh
. "$root/tests/lib/flow.sh"

# Runs the product's engine of the git flow, the one source of its decisions (python3 -I workspace/scripts/git-flow.py
# --help): the type, base and start of a branch and the three locks.
flow() {
  python3 -I "$root/workspace/scripts/git-flow.py" "$@"
}

# Returns 0 when the flow locks of the clone hooks hold: the command comes from a Claude Code session, or that cannot
# be told (CLAUDECODE set, or Claude Code among the processes above: git-flow.py session). Outside a session they step
# aside at once (git-flow BR-6); the terms scan never does.
flow_locks_apply() {
  local rc=0
  [ -z "${CLAUDECODE:-}" ] || return 0
  flow session >/dev/null 2>&1 || rc=$?
  [ "$rc" -ne 1 ]
}

# Succeeds when a name is a permanent branch of the flow (developer, qa, main, master: git-flow.py type).
is_permanent() {
  [ "$(flow type "$1" 2>/dev/null)" = permanent ]
}

# Prints the permanent branch a clone was opened from and enters (caw.base, recorded by open; a clone opened before the
# git flow recorded none: developer).
clone_base() {
  git -C "$1" config --get caw.base 2>/dev/null || echo developer
}

# Runs a command under timeout(1) when there is one (macOS has none by default), else as it is.
with_timeout() {
  local secs="$1"
  shift
  if command -v timeout >/dev/null 2>&1; then timeout "$secs" "$@"; else "$@"; fi
}

# Fetches origin into a clone, pruning the tracking refs of branches the remote no longer has, so that "on the remote"
# means what the remote has now. Returns non-zero when origin cannot be fetched.
fetch_origin() {
  with_timeout 120 git -C "$1" fetch -q --prune origin 2>/dev/null
}

# Prints the commits of HEAD and of the local branches that no tracking ref of origin has.
off_remote() {
  git -C "$1" rev-list HEAD --branches --not --remotes=origin 2>/dev/null || true
}

# Prints the branch a clone was opened for, or fails when the folder is not a clone made by open.
clone_branch() {
  [ -e "$1/.git" ] || return 1
  git -C "$1" config --get caw.branch 2>/dev/null
}

# Resolves <work>[/<clone>] to the physical path of a clone made by open, or exits (2 for a malformed argument, 1 for a
# clone that is not there).
clone_path() {
  local given="$1" work name path
  work="${given%%/*}"
  name="$clone_dir"
  [ "$work" = "$given" ] || name="${given#*/}"
  is_work_name "$work" || die 2 "<work> must be <yyyy-mm-dd>-<kebab-slug>: $given"
  [[ "$name" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]] || die 2 "<clone> must be a folder name of .work/clones/<work>/: $given"
  path="$work_root/$work/$name"
  [ "$(cd "$path" 2>/dev/null && pwd -P)" = "$path" ] || die 1 "not found: .work/clones/$work/$name"
  clone_branch "$path" >/dev/null || die 1 "not a clone made by open: .work/clones/$work/$name"
  echo "$path"
}

# Writes the git hooks of a clone into its own .git/hooks and points the clone's core.hooksPath at them, so that a
# hooks path set elsewhere is never used and never written; then configures the merge driver of the index there. The $(...) and $1 in the hook text are meant for the hook,
# not for this script: SC2016 does not apply.
# shellcheck disable=SC2016
write_hooks() {
  local clone="$1" hooks
  [ -r "$root/workspace/scripts/lib/flow-hooks.sh" ] || die 1 "workspace/scripts/lib/flow-hooks.sh not found"
  # shellcheck source=../workspace/scripts/lib/flow-hooks.sh
  . "$root/workspace/scripts/lib/flow-hooks.sh"
  # The product's trusted path: the clone's own configuration file, never a git config the facade refuses in a clone.
  hooks="$(flow_hooks_dir "$clone")" || die 1 "the hooks of $clone could not be written"
  printf '#!/usr/bin/env bash\n# Written by tests/caw-work.sh open: the commit lock of the git flow in a session.\nexec bash %q _precommit "$(git rev-parse --show-toplevel)"\n' "$script" >"$hooks/pre-commit"
  printf '#!/usr/bin/env bash\n# Written by tests/caw-work.sh open: pushes the branch after each commit.\nexec bash %q _autopush "$(git rev-parse --show-toplevel)"\n' "$script" >"$hooks/post-commit"
  printf '#!/usr/bin/env bash\n# Written by tests/caw-work.sh open: pushes the branch after a merge or a pull.\nexec bash %q _autopush "$(git rev-parse --show-toplevel)"\n' "$script" >"$hooks/post-merge"
  printf '#!/usr/bin/env bash\n# Written by tests/caw-work.sh open: pushes the branch at the end of a rebase.\nexec bash %q _autopush "$(git rev-parse --show-toplevel)" "$1"\n' "$script" >"$hooks/post-rewrite"
  printf '#!/usr/bin/env bash\n# Written by tests/caw-work.sh open: refuses developer, qa, main, tags and force; scans what leaves for company terms.\nexec bash %q _prepush "$(git rev-parse --show-toplevel)" "$1"\n' "$script" >"$hooks/pre-push"
  chmod +x "$hooks/pre-commit" "$hooks/post-commit" "$hooks/post-merge" "$hooks/post-rewrite" "$hooks/pre-push"
  # The merge driver of the index, in every clone (open, new or reused; the clones of promote, bugfix and down): this
  # root's workspace/scripts/index.py, so a merge runs the reviewed driver, never the branch's own.
  index_lib
  index_driver_configure "$clone" "$root/workspace/scripts/index.py" || die 1 "the merge driver of the index could not be configured in $clone"
  # The merge driver of the migration records of a fix (migration/index.json, .gitattributes): this root's writer.
  if [ -r "$root/workspace/scripts/lib/flow-migration.sh" ]; then
    # shellcheck source=../workspace/scripts/lib/flow-migration.sh
    declare -F migration_driver_configure >/dev/null || . "$root/workspace/scripts/lib/flow-migration.sh"
    migration_driver_configure "$clone" "$root/workspace/scripts/flow-migration.py" ||
      die 1 "the merge driver of the migration records could not be configured in $clone"
  fi
}

# Loads the product's library of the merge driver of the index (workspace/scripts/lib/index-driver.sh), once.
index_lib() {
  declare -F index_driver_configure >/dev/null && return 0
  [ -r "$root/workspace/scripts/lib/index-driver.sh" ] || die 1 "workspace/scripts/lib/index-driver.sh not found"
  # shellcheck source=../workspace/scripts/lib/index-driver.sh
  . "$root/workspace/scripts/lib/index-driver.sh"
}

# Gives a clone the owner's preferred language: the "language" of this repository's .claude/settings.local.json (a
# JSON object, "language" a non-empty string) written into the clone's own, git-ignored there too, keeping every other
# key and never replacing a language the clone file has. No language at the root: nothing, silently. A clone file that
# is not a JSON object, or one git would not ignore: left as it is, with one "attention:" line. Never fails open.
copy_language() {
  local clone="$1" source="$root/.claude/settings.local.json" ignored=0
  [ -f "$source" ] || return 0
  ! git -C "$clone" check-ignore -q -- .claude/settings.local.json 2>/dev/null || ignored=1
  python3 -I - "$source" "$clone" "$ignored" <<'PY' || echo "attention: the preferred language was not copied into the clone"
import json
import os
import sys
import tempfile

NAME = "settings.local.json"
MAX_READ = 1_000_000


def read_object(path):
    """Return the JSON object of a file, or None when it cannot be read, is malformed or is not an object."""
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.loads(handle.read(MAX_READ))
    except (OSError, ValueError, UnicodeDecodeError):
        return None
    return data if isinstance(data, dict) else None


def has_language(data):
    """Return True when a settings object holds "language" as a non-empty string."""
    value = data.get("language") if isinstance(data, dict) else None
    return isinstance(value, str) and value.strip() != ""


def write_atomically(folder, data):
    """Write the settings object to folder/settings.local.json through a temp file of the same folder and a rename."""
    fd, temp = tempfile.mkstemp(dir=folder, prefix="." + NAME + ".")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, os.path.join(folder, NAME))
    except BaseException:
        if os.path.exists(temp):
            os.unlink(temp)
        raise


def main():
    """Copy the language of the root settings sys.argv[1] into the clone sys.argv[2] (sys.argv[3]: 1 when git ignores
    the clone's .claude/settings.local.json); print what it did, or why it did not."""
    root_data = read_object(sys.argv[1])
    if not has_language(root_data):
        return
    language = root_data["language"]
    shown = "".join(c if c.isprintable() else "?" for c in language)
    folder = os.path.join(sys.argv[2], ".claude")
    target = os.path.join(folder, NAME)
    where = ".claude/" + NAME + " of the clone"
    if sys.argv[3] != "1":
        print(f"attention: the preferred language was not copied: git does not ignore the {where}")
        return
    if os.path.islink(folder) or (os.path.exists(folder) and not os.path.isdir(folder)):
        print("attention: the preferred language was not copied: .claude of the clone is not a folder")
        return
    data = {}
    if os.path.lexists(target):
        data = read_object(target) if os.path.isfile(target) and not os.path.islink(target) else None
        if data is None:
            print(f"attention: the {where} is not a JSON object: left as it is, without the preferred language")
            return
        if has_language(data):
            return
    data["language"] = language
    os.makedirs(folder, exist_ok=True)
    write_atomically(folder, data)
    print(f"language: {shown} (from the root .claude/{NAME})")


main()
PY
}

# The execution record of a work branch, the product's (python3 -I -B workspace/scripts/run-record.py --help) with this
# repository's paths, no logic of its own here: the identity of the branch in the clone (.work-branch-hash) and its
# steps and logs under .work/logs/<id>/ of this root.
record_py="$root/workspace/scripts/run-record.py"

# Gives a clone the identity of its work branch and its folder of logs; a clone that has one keeps it. Never stops
# open or run: with no run-record.py at this root, nothing; a failure is one "attention:" line.
record_init() {
  local clone="$1" base why
  [ -f "$record_py" ] || return 0
  base="$(clone_base "$clone")"
  why="$(python3 -I -B "$record_py" init --root "$root" --clone "$clone" --base "$base" 2>&1 >/dev/null)" ||
    echo "attention: the execution record of the clone was not started: ${why#error: }"
}

# The session that owns a clone (caw.session, in the clone's own configuration): the product's own_clone of
# workspace/scripts/aiwp-cmds.sh, mirrored exactly with this repository's namespace (a function of that script, not of
# a library this one can source): the Claude Code session whose open made the clone or opened it again, the id checked
# against the product's session id pattern. Outside a session (no CLAUDE_CODE_SESSION_ID, or not an id) the owner stays
# as it is.
own_clone() {
  local clone="$1" id="${CLAUDE_CODE_SESSION_ID:-}"
  [[ "$id" =~ ^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$ ]] || return 0
  git -C "$clone" config caw.session "$id"
}

# The data root of this repository and the name its requests record for it in repos: index.py --self-repo, so show and
# reached find it as the git repository holding the data root, whatever its folder is named (a data root outside git,
# as the extracted maintainers/ of a version check, falls back to <workspace>/<that name>: a promotion clone,
# .work/clones/<work>/claude-cli-agents-workspace, with --workspace .work/clones/<work>).
data_dir=maintainers
maintenance_repo="$clone_dir"

# The open works as index status --works takes them, in JSON: per work of .work/clones/ that records a request (as
# status reads it), its work, that request, its clones and, when the one store of session names knows the session of
# that request, its name and whether it runs (python3 -I -B workspace/scripts/index.py --help, status; the product's
# session-rename.py works, through tests/caw-session-name.py; it failing: the works without them).
works_json() {
  local work rel clone record works records=()
  for work in "$work_root"/*/; do
    work="${work%/}"
    rel="$(work_request "${work##*/}")"
    [ -n "$rel" ] || continue
    record="${work##*/}"$'\n'"$rel"
    for clone in "$work"/*/; do
      [ -e "${clone}.git" ] || continue
      clone="${clone%/}"
      record+=$'\n'"${clone##*/}"
    done
    records+=("$record")
  done
  works="$(python3 -I -c 'import json, sys
print(json.dumps([{"work": r.split("\n")[0], "request": r.split("\n")[1], "clones": r.split("\n")[2:]} for r in sys.argv[1:]]))' \
    ${records[@]+"${records[@]}"})"
  python3 -I -B "$root/tests/caw-session-name.py" works "$works" 2>/dev/null || printf '%s\n' "$works"
}

# The Claude Code setting "language" of .claude/settings.local.json at this root, empty when it has none or the file
# is not a JSON object: index status shows its labels in it (--language), unless the call gives its own --language.
settings_language() {
  python3 -I - "$root/.claude/settings.local.json" <<'LANG' 2>/dev/null || true
import json
import sys

try:
    with open(sys.argv[1], encoding="utf-8") as handle:
        data = json.load(handle)
except (OSError, ValueError):
    sys.exit(0)
value = data.get("language") if isinstance(data, dict) else None
if isinstance(value, str) and value.strip():
    print(value.strip())
LANG
}

# Runs the product's index script of a clone (the code of its branch) on the clone's maintainers/: cx <clone>
# <command> [args]. The index it reads and writes is the branch's, and its in-progress view reads the clone's
# refs/remotes/origin/* (index.py --help, "In progress"), fetched by the caller.
cx() {
  local clone="$1"
  shift
  python3 -I -B "$clone/workspace/scripts/index.py" --root "$clone/$data_dir" --self-repo "$maintenance_repo" "$@"
}

# Prints the name of a request as the index knows it (open --request, close and merged take it with or without .md),
# or exits 2 for a name that is not one file of maintainers/requests/.
request_name() {
  local name="${1%.md}"
  [[ "$name" =~ $request_re ]] && [ "$name" != README ] ||
    die 2 "<name> is one request of the index of maintainers/ (its name, with or without .md; no folder, not README): $1"
  echo "$name"
}

# Fetches origin at the root (the refs only: its HEAD and files never change). Returns non-zero when it cannot.
fetch_root() {
  with_timeout 120 git -C "$root" fetch -q origin 2>/dev/null
}

# Fetches origin at the root, pruning the tracking refs of branches the remote no longer has, before a view of the
# index there (index next, eligible, status: the in-progress view reads refs/remotes/origin/* with no fetch of its
# own). The refs only; a fetch that fails leaves the view on the refs as they are.
fetch_view() {
  with_timeout 60 git -C "$root" fetch -q --prune origin >/dev/null 2>&1 || true
}

# Prints "<kind> <name> <status> <path>" of an item of the index of a clone (index.py show --json). Returns 2 with
# index.py's message for a name it does not know (or a kind:name it needs), 1 with it for an index it cannot read.
item_entry() {
  local clone="$1" spec="$2" out rc=0
  out="$(cx "$clone" show "$spec" --json 2>&1)" || rc=$?
  if [ "$rc" -ne 0 ]; then
    out="${out#error: }"
    printf '%s\n' "${out#refused: }"
    return "$rc"
  fi
  printf '%s' "$out" | python3 -I -c '
import json, sys
item = json.load(sys.stdin)["item"]
print(item["kind"], item["name"], item["status"], item["path"])'
}

# Prints a refusal on stderr: its title, then each line of <problems>, indented.
refuse_lines() {
  echo "refused: $1:" >&2
  printf '%s\n' "$2" | sed 's/^/  /' >&2
}

# The moves of the index of maintainers/ (index-moves-in-branch BR-4): every one is a commit of a work branch, made in
# its clone by the product's index script and checked by index.py shape before HEAD moves (the product's index_commit,
# workspace/scripts/lib/index-driver.sh: no git hook runs on it), then pushed after the terms scan (push_branch, or
# open's first push): start and the birth of a loose request (open --request, --new), put back (close --discard),
# drop, archive and repair (each in a clone, entering developer by /caw-merge), merged and the step records. Nothing
# is committed at the root.

# clone_commit <clone> <message> <shape arguments> <path>...: commits the paths of an operation (relative to the
# clone) from its working tree on HEAD, checked by index.py shape <commit> <shape arguments> before HEAD moves, with
# [#automatic-agent-commit] inside a Claude Code session; prints "committed: <short sha> <title>". Returns 0; 3
# nothing new to commit; 1 refused or failed (said on stderr), HEAD as it was.
clone_commit() {
  local clone="$1" msg="$2" shape="$3" commit rc=0
  shift 3
  [ -z "${CLAUDECODE:-}" ] || msg+=$'\n\n[#automatic-agent-commit]'
  index_lib
  commit="$(index_commit "$clone" "$clone/workspace/scripts/index.py" "$clone/$data_dir" "$msg" "$shape" "$@")" || rc=$?
  [ "$rc" -eq 0 ] || return "$rc"
  echo "committed: $(git -C "$clone" rev-parse --short "$commit") ${msg%%$'\n'*}"
}

# clone_undo <clone> <path>...: puts back what an operation wrote under maintainers/ of a clone and did not commit
# (the paths were clean before it: clone_ready): each path as HEAD holds it, or removed when HEAD has none; a folder
# its removal left empty goes too.
clone_undo() {
  local clone="$1" p
  shift
  for p in "$@"; do
    git -C "$clone" reset -q -- "$p" 2>/dev/null || true
    if git -C "$clone" cat-file -e "HEAD:$p" 2>/dev/null; then
      git -C "$clone" checkout -q HEAD -- "$p" 2>/dev/null || true
    else
      rm -f -- "${clone:?}/$p"
      rmdir "$(dirname "$clone/$p")" 2>/dev/null || true
    fi
  done
}

# clone_ready <clone> <what> <path>...: prints why an operation of the index cannot commit in the clone now: HEAD off
# the clone's branch, or a change not committed in one of the paths it would commit (another session's work); prints
# nothing when it may.
clone_ready() {
  local clone="$1" what="$2" branch dirty
  shift 2
  branch="$(clone_branch "$clone")"
  [ "$(git -C "$clone" symbolic-ref -q --short HEAD || true)" = "$branch" ] ||
    echo "the clone ${clone#"$root"/} is not on $branch: git switch $branch there, then $what again"
  dirty="$(git -C "$clone" status --porcelain --untracked-files=all -- "$@" 2>/dev/null)"
  [ -z "$dirty" ] ||
    echo "the clone ${clone#"$root"/} has changes not committed in what the commit would hold ($(printf '%s' "$dirty" | tr '\n' ';' | sed 's/;$//')): commit or restore them, then $what again"
}

# Prints why request:<name> is not in the index of the clone's branch (origin/developer, for a new clone), with how to
# take it there: a request file written at the root and not committed, committed only at the root, or neither.
not_on_origin() {
  local name="$1" rel="$requests/to-do/$1.md"
  if [ -e "$root/$rel" ] && [ -n "$(git -C "$root" status --porcelain -- "$rel")" ]; then
    echo "request:$name is not on origin/developer, and $rel is not committed: a request starts only from origin/developer. Commit it (/caw-commit) on the branch that wrote it, take that branch into developer with /caw-merge, then open again"
  elif git -C "$root" cat-file -e "HEAD:$rel" 2>/dev/null; then
    echo "request:$name is not on origin/developer: committed at the root only; a request starts only from origin/developer. Take its commit there with /caw-merge, then open again"
  else
    echo "request:$name is not in the index of origin/developer: a request starts only from there. Written in a work clone: commit it there and take that branch into developer with /caw-merge, then open again; a loose text: open <type>/<slug> --request $name --new .work/requests/<file>"
  fi
}

# start_in_clone <clone> <work> <branch> <name> <anyway: 0|1>: the start of request:<name> as a commit of the clone's
# branch (index-moves-in-branch BR-4, AC-3), on the index of that branch: origin/developer for a new clone. In doing
# there already (started in this branch, or on developer before the moves went into the branches): nothing to do. In
# to-do and eligible as the product's index.py eligible classifies it (its suggested predecessors out of order:
# warning: lines, never a refusal; its exit 3, the owner's decision, refused without <anyway>; a request a work branch
# of origin holds in doing is doing there, the branch named): index.py move request:<name> doing [--start-anyway],
# then one commit "chore(requests): start <name>" of its two paths and the index, checked by index.py shape --to
# doing, its body naming the work and the branch and, for a start by the owner's decision, the reasons it accepted.
# Sets START_MADE to 1 when it committed. Returns 1 refused, the reasons on stderr, nothing written.
start_in_clone() {
  local clone="$1" work="$2" branch="$3" name="$4" anyway="$5" entry status out rc=0 problems="" accepted msg opt="" ready nl=$'\n'
  local paths=("$requests/index.json" "$requests/to-do/$4.md" "$requests/doing/$4.md")
  START_MADE=0
  entry="$(item_entry "$clone" "request:$name")" || rc=$?
  case "$rc" in
    0) read -r _ _ status _ <<<"$entry" ;;
    2) refuse_lines "request:$name does not start" "$(not_on_origin "$name")"; return 1 ;;
    *) refuse_lines "request:$name does not start" "the index of $branch cannot be read: $entry"; return 1 ;;
  esac
  case "$status" in
    doing) return 0 ;;
    to-do) ;;
    dev | qa | main) refuse_lines "request:$name does not start" "request:$name is in $status on origin/developer: it was merged and does not run again"; return 1 ;;
    *) refuse_lines "request:$name does not start" "request:$name is $status, in the archive of origin/developer: it does not run"; return 1 ;;
  esac
  rc=0
  out="$(cx "$clone" eligible "request:$name" 2>&1)" || rc=$?
  printf '%s\n' "$out" | grep '^warning: ' >&2 || true
  case "$rc" in
    0) ;;
    3)
      out="$(printf '%s\n' "$out" | tail -n 1)"
      [ "$anyway" = 1 ] ||
        problems="request:$name starts only with the owner's decision: ${out#"ask: request:$name: "}; /caw-request asks it (open $branch --request $name --start-anyway)"
      ;;
    *)
      problems="$(printf '%s\n' "$out" | { grep -v '^warning: ' || true; })"
      # In doing by the in-progress view (to-do here): the move's own refusal names the work branch that holds it.
      if printf '%s\n' "$problems" | grep -q 'status is doing'; then
        out="$(cx "$clone" move "request:$name" doing 2>&1)" && rc=0 || rc=$?
        clone_undo "$clone" "${paths[@]}"
        [ "$rc" -eq 0 ] || problems="${out#refused: }"
      fi
      ;;
  esac
  ready="$(clone_ready "$clone" "open --request $name" "${paths[@]}")"
  [ -z "$ready" ] || problems+="${problems:+$nl}$ready"
  [ -z "$problems" ] || { refuse_lines "request:$name does not start" "$problems"; return 1; }
  [ "$anyway" != 1 ] || opt=--start-anyway
  rc=0
  out="$(cx "$clone" move "request:$name" doing ${opt:+"$opt"} 2>&1)" || rc=$?
  if [ "$rc" -ne 0 ]; then
    clone_undo "$clone" "${paths[@]}"
    refuse_lines "request:$name does not start" "${out#refused: }"
    return 1
  fi
  accepted="$(printf '%s\n' "$out" | sed -n 's/^accepted: //p')"
  msg="chore(requests): start $name"$'\n\n'"- in progress: .work/clones/$work, branch $branch"
  [ -z "$accepted" ] || msg+=$'\n'"- started by the person's decision, out of: $accepted"
  if ! clone_commit "$clone" "$msg" "request:$name --to doing" "${paths[@]}"; then
    clone_undo "$clone" "${paths[@]}"
    echo "refused: the start of request:$name is not that move alone (above): nothing committed" >&2
    return 1
  fi
  START_MADE=1
}

# The title of a draft request: the text of its first "# " line, trimmed.
draft_title() {
  sed -n 's/^# *\(.*[^[:space:]]\)[[:space:]]*$/\1/p' "$1" | head -n 1
}

# Prints the physical path of the draft of open --new (relative to the root or absolute), or exits 1: a regular file
# under .work/requests/ of this root with a "# <title>" line, the summary of the request.
resolve_draft() {
  local draft="$1" dir after="nothing was created"
  case "$draft" in /*) ;; *) draft="$root/${draft#./}" ;; esac
  dir="$(cd "$(dirname "$draft")" 2>/dev/null && pwd -P)" || die 1 "--new: the draft is not found: $1; $after"
  draft="$dir/$(basename "$draft")"
  case "$draft" in "$root/.work/requests/"*) ;; *) die 1 "--new: the draft is a file under .work/requests/: $1; $after" ;; esac
  [ -f "$draft" ] && [ ! -L "$draft" ] || die 1 "--new: the draft is not a regular file: $1; $after"
  [ -n "$(draft_title "$draft")" ] || die 1 "--new: the draft has no \"# <title>\" line, the summary of the request: $1; $after"
  echo "$draft"
}

# new_in_clone <clone> <work> <branch> <name> <draft>: a loose request born in doing in the clone's branch
# (index-moves-in-branch BR-3, AC-6), never through to-do: its draft copied to maintainers/requests/to-do/<name>.md,
# index.py add request <name> ready=true summary=<its title> and move <name> doing, then one commit adds
# maintainers/requests/doing/<name>.md with its entry in doing ("chore(requests): add <name>", checked by index.py
# shape --add --to doing: its creation and its start alone in its history), as the product's open --new. The draft
# stays where it was. Already in doing in the branch (a resumed or reused clone): nothing to do. Refused, nothing
# written: <name> in the index of the branch, or a file of that name in to-do/ or doing/. Sets START_MADE.
new_in_clone() {
  local clone="$1" work="$2" branch="$3" name="$4" draft="$5" entry status out rc=0 problems="" msg ready nl=$'\n'
  local paths=("$requests/index.json" "$requests/to-do/$4.md" "$requests/doing/$4.md")
  START_MADE=0
  entry="$(item_entry "$clone" "request:$name")" || rc=$?
  case "$rc" in
    2) ;;
    0)
      read -r _ _ status _ <<<"$entry"
      [ "$status" != doing ] || return 0
      refuse_lines "request:$name is not born here" "--new: request:$name is in the index of $branch already ($status): name the new request otherwise"
      return 1
      ;;
    *) refuse_lines "request:$name is not born here" "the index of $branch cannot be read: $entry"; return 1 ;;
  esac
  [ ! -e "$clone/$requests/to-do/$name.md" ] && [ ! -e "$clone/$requests/doing/$name.md" ] ||
    problems="--new: $requests/ holds a file $name.md not in the index (bash tests/caw-work.sh index check)"
  ready="$(clone_ready "$clone" "open --request $name --new" "${paths[@]}")"
  [ -z "$ready" ] || problems+="${problems:+$nl}$ready"
  [ -z "$problems" ] || { refuse_lines "request:$name is not born here" "$problems"; return 1; }
  if ! { mkdir -p "$clone/$requests/to-do" && cp -- "$draft" "$clone/$requests/to-do/$name.md"; }; then
    clone_undo "$clone" "${paths[@]}"
    echo "refused: $requests/to-do/$name.md could not be written in the clone; nothing committed" >&2
    return 1
  fi
  if ! out="$(cx "$clone" add request "$name" ready=true "summary=$(draft_title "$draft")" 2>&1)" ||
    ! out="$(cx "$clone" move "request:$name" doing 2>&1)"; then
    clone_undo "$clone" "${paths[@]}"
    refuse_lines "request:$name is not born here" "${out#refused: }"
    return 1
  fi
  msg="chore(requests): add $name"$'\n\n'"- in progress: .work/clones/$work, branch $branch"$'\n'"- born in doing, from ${draft#"$root"/}"
  if ! clone_commit "$clone" "$msg" "request:$name --add --to doing" "${paths[@]}"; then
    clone_undo "$clone" "${paths[@]}"
    echo "refused: the birth of request:$name is not that addition alone (above): nothing committed" >&2
    return 1
  fi
  START_MADE=1
}

# Prints the clone of a branch under .work/clones/ (caw.branch), or fails when there is none.
clone_of_branch() {
  local c
  for c in "$work_root"/*/"$clone_dir"; do
    [ "$(clone_branch "$c" 2>/dev/null || true)" = "$1" ] || continue
    echo "$c"
    return 0
  done
  return 1
}

# The kebab-case slug of a branch for an item name (lowercase, every other character a '-').
item_slug() {
  printf '%s' "$1" | tr '[:upper:]' '[:lower:]' | tr -c 'a-z0-9' '-' | tr -s '-' | sed 's/^-//; s/-$//'
}

# op_clone <work, or empty> <branch>: sets OP_CLONE, OP_WORK and OP_OPENED for an operation of the index (drop,
# archive, repair). With <work>: that open clone, an ordinary work clone (not a promotion clone, not a fix of qa or
# main or its way down). Without: the clone of <branch>, reused when it is open, else opened by this script's own open
# (OP_OPENED 1: op_abandon closes it again when the operation refuses). Then fetched (--prune), so the in-progress
# view of the index reads what origin holds now. Exits 1 when it cannot.
op_clone() {
  local work="$1" branch="$2" kind
  OP_OPENED=0
  if [ -n "$work" ]; then
    OP_CLONE="$(clone_path "$work")"
  elif OP_CLONE="$(clone_of_branch "$branch")"; then
    :
  else
    bash "$script" open "$branch" || die 1 "the clone of $branch could not be opened (above); nothing was changed"
    OP_CLONE="$(clone_of_branch "$branch")" || die 1 "the clone of $branch is not found after open; nothing was changed"
    OP_OPENED=1
  fi
  OP_WORK="$(basename "$(dirname "$OP_CLONE")")"
  [ -z "$(git -C "$OP_CLONE" config --get caw.flow 2>/dev/null)" ] ||
    die 1 "refused: .work/clones/$OP_WORK is a promotion clone: an operation of the index goes in a work branch; nothing was changed"
  kind="$(flow type "$(clone_branch "$OP_CLONE")" 2>/dev/null)" || kind=""
  case "$kind" in
    fix-qa | fix-main | fix-qa-down | fix-main-down)
      die 1 "refused: .work/clones/$OP_WORK is a fix of qa or main or its way down: an operation of the index goes in a branch of developer; nothing was changed" ;;
  esac
  [ -f "$OP_CLONE/workspace/scripts/index.py" ] ||
    die 1 ".work/clones/$OP_WORK has no workspace/scripts/index.py; nothing was changed"
  fetch_origin "$OP_CLONE" || die 1 "could not fetch origin in .work/clones/$OP_WORK; nothing was changed"
}

# Refuses an operation of the index with its problems (refuse_lines) and exits 1; a clone op_clone opened for it is
# closed again (close: the folder and the remote branch, which holds nothing new), so nothing is left.
op_abandon() {
  refuse_lines "$1: nothing was committed" "$2"
  [ "$OP_OPENED" -ne 1 ] || bash "$script" close "$OP_WORK" >/dev/null 2>&1 ||
    echo "attention: .work/clones/$OP_WORK, opened for it, stays: bash tests/caw-work.sh close $OP_WORK" >&2
  exit 1
}

# Pushes what an operation of the index committed in its clone and names the next step: /caw-merge from the clone.
op_publish() {
  push_branch "$OP_CLONE" ||
    echo "attention: committed in the clone, not pushed (above): bash tests/caw-work.sh push $OP_WORK"
  echo "path: .work/clones/$OP_WORK/$clone_dir"
  echo "next: /caw-merge from the clone (developer holds it only after that merge)"
}

# drop <name> [--reason <text>] [--by <name>] [--work <work>]: a request of to-do or a plan in planning to the
# archive's dropped/, in a work clone (index-moves-in-branch BR-4, AC-7): the commit of the move alone
# ("chore(requests): drop <name>", index.py drop, shape --to dropped), then, with --reason or --by, a second commit
# recording them ("chore(requests): record the drop of <name>", index.py set reason= by=, which also moves the
# references to it onto the substitute; shape --set). Both pushed; developer holds them after /caw-merge.
cmd_drop() {
  local spec="" reason="" by="" has_reason=0 has_by=0 work="" entry kind name status path scope rc=0 out
  local paths=() details=() fields="" lines=() usage_line="usage: drop <name> [--reason <text>] [--by <name>] [--work <work>]"
  while [ $# -gt 0 ]; do
    case "$1" in
      --help | -h) usage; return 0 ;;
      --reason) [ $# -ge 2 ] && [ -n "$2" ] || die 2 "--reason needs a text"; reason="$2"; has_reason=1; shift ;;
      --by) [ $# -ge 2 ] && [ -n "$2" ] || die 2 "--by needs a name"; by="$2"; has_by=1; shift ;;
      --work) [ $# -ge 2 ] && [ -n "$2" ] || die 2 "--work needs a work"; work="$2"; shift ;;
      -*) die 2 "$usage_line" ;;
      *) [ -z "$spec" ] || die 2 "$usage_line"; spec="$1" ;;
    esac
    shift
  done
  [ -n "$spec" ] || die 2 "$usage_line"
  case "$spec" in request:* | plan:*) ;; *) spec="${spec%.md}" ;; esac
  [[ "${spec#*:}" =~ $request_re ]] || die 2 "<name> is a request or plan of the index of maintainers/ (<name>, request:<name> or plan:<name>): $spec"
  [ -z "$work" ] || is_work_name "$work" || die 2 "--work must be <yyyy-mm-dd>-<kebab-slug>: $work"
  op_clone "$work" "docs/drop-$(item_slug "${spec#*:}")"
  entry="$(item_entry "$OP_CLONE" "$spec")" || rc=$?
  [ "$rc" -eq 0 ] || op_abandon "the drop of $spec" "$spec cannot be dropped: $entry (the index of $(clone_branch "$OP_CLONE"))"
  read -r kind name status path <<<"$entry"
  case "$kind:$status" in
    request:to-do | plan:planning) ;;
    request:doing) op_abandon "the drop of $kind:$name" "request:$name is in doing: only a request in to-do drops; a drop never deletes the work of a session: close its work first (bash tests/caw-work.sh close <work> --discard), then drop" ;;
    request:dev | request:qa | request:main) op_abandon "the drop of $kind:$name" "request:$name is in $status: its code already entered $status" ;;
    plan:promoted) op_abandon "the drop of $kind:$name" "plan:$name is promoted (its request carries it): it goes to the archive by /caw-archive" ;;
    *) op_abandon "the drop of $kind:$name" "$kind:$name is $status, in the archive already" ;;
  esac
  if [ "$kind" = request ]; then
    out="$(works_recording "$requests/doing/$name.md" | tr '\n' ' ')"
    [ -z "$out" ] || op_abandon "the drop of $kind:$name" "request:$name is in progress in .work/clones/${out% }: close it first (bash tests/caw-work.sh close ${out%% *} --discard), then drop"
  fi
  scope=requests
  [ "$kind" = request ] || scope=plans
  paths=("$data_dir/$scope/index.json" "$data_dir/archive/index.json" "$path" "$data_dir/archive/dropped/$name.md")
  out="$(clone_ready "$OP_CLONE" "drop" "${paths[@]}")"
  [ -z "$out" ] || op_abandon "the drop of $kind:$name" "$out"
  rc=0
  out="$(cx "$OP_CLONE" drop "$kind:$name" 2>&1)" || rc=$?
  if [ "$rc" -ne 0 ]; then
    clone_undo "$OP_CLONE" "${paths[@]}"
    op_abandon "the drop of $kind:$name" "${out#refused: }"
  fi
  [ -z "$out" ] || printf '%s\n' "$out"
  clone_commit "$OP_CLONE" "chore(requests): drop $name"$'\n\n'"- $kind:$name -> $data_dir/archive/dropped/$name.md" \
    "$kind:$name --to dropped" "${paths[@]}" || {
    clone_undo "$OP_CLONE" "${paths[@]}"
    op_abandon "the drop of $kind:$name" "its commit is not that move alone (above)"
  }
  if [ "$has_reason" -eq 1 ] || [ "$has_by" -eq 1 ]; then
    if [ "$has_reason" -eq 1 ]; then
      details+=("reason=$(python3 -I -c 'import json, sys; print(json.dumps(sys.argv[1]))' "$reason")")
      fields=reason
      lines+=("- reason: $reason")
    fi
    if [ "$has_by" -eq 1 ]; then
      details+=("by=$by")
      fields="${fields:+$fields,}by"
      lines+=("- by: $by, the references to it moved there")
    fi
    paths=("$data_dir/archive/index.json")
    [ ! -f "$OP_CLONE/$data_dir/requests/index.json" ] || paths+=("$data_dir/requests/index.json")
    rc=0
    out="$(cx "$OP_CLONE" set "$kind:$name" "${details[@]}" 2>&1)" || rc=$?
    if [ "$rc" -ne 0 ]; then
      clone_undo "$OP_CLONE" "${paths[@]}"
      echo "attention: the drop is committed; its reason and substitute were refused (above: ${out#refused: }): record them in the clone (index set $kind:$name reason=... by=...)" >&2
    else
      [ -z "$out" ] || printf '%s\n' "$out"
      clone_commit "$OP_CLONE" "chore(requests): record the drop of $name"$'\n\n'"$(printf '%s\n' "${lines[@]}")" \
        "$kind:$name --set $fields" "${paths[@]}" || {
        clone_undo "$OP_CLONE" "${paths[@]}"
        echo "attention: the drop is committed; the commit of its reason and substitute was refused (above): nothing of them committed" >&2
      }
    fi
  fi
  op_publish
}

# archive [--plans|--requests] [--days <n>] [--work <work>]: the requests in main and the plans promoted for more than
# N days to the archive, in one commit of a work clone ("chore(archive): archive <n> requests and <m> plans", index.py
# archive, shape --to archived), pushed; developer holds it after /caw-merge. Nothing to archive: nothing committed.
cmd_archive() {
  local work="" out rc=0 item rel name n_requests=0 n_plans=0 body="" c usage_line="usage: archive [--plans|--requests] [--days <n>] [--work <work>]"
  local args=() items=() paths=()
  while [ $# -gt 0 ]; do
    case "$1" in
      --help | -h) usage; return 0 ;;
      --plans | --requests) args+=("$1") ;;
      --days) [ $# -ge 2 ] && [[ "$2" =~ ^[0-9]+$ ]] || die 2 "--days needs a number of days"; args+=("$1" "$2"); shift ;;
      --work) { [ $# -ge 2 ] && is_work_name "${2:-}"; } || die 2 "--work must be <yyyy-mm-dd>-<kebab-slug>"; work="$2"; shift ;;
      *) die 2 "$usage_line" ;;
    esac
    shift
  done
  op_clone "$work" "chore/archive-$(date +%Y-%m-%d)"
  for c in requests plans archive; do paths+=("$data_dir/$c/index.json"); done
  out="$(clone_ready "$OP_CLONE" "archive" "$data_dir/requests/index.json" "$data_dir/plans/index.json" "$data_dir/archive" \
    "$data_dir/requests/main" "$data_dir/plans/promoted")"
  [ -z "$out" ] || op_abandon "the archive" "$out"
  out="$(cx "$OP_CLONE" archive ${args[@]+"${args[@]}"} 2>&1)" || rc=$?
  [ "$rc" -eq 0 ] || op_abandon "the archive" "${out#refused: }"
  if [ "$out" = "nothing to archive" ]; then
    echo "nothing to archive: nothing committed"
    [ "$OP_OPENED" -ne 1 ] || bash "$script" close "$OP_WORK" >/dev/null 2>&1 || true
    return 0
  fi
  printf '%s\n' "$out"
  while read -r _ item rel; do
    name="${item#*:}"
    case "$item" in
      request:*) n_requests=$((n_requests + 1)); paths+=("$requests/main/$name.md") ;;
      plan:*) n_plans=$((n_plans + 1)); paths+=("$data_dir/plans/promoted/$name.md") ;;
      *) continue ;;
    esac
    items+=("$item")
    paths+=("$rel")
    body+="- $item -> $rel"$'\n'
  done < <(printf '%s\n' "$out" | grep '^archived: ')
  [ "${#items[@]}" -gt 0 ] || { clone_undo "$OP_CLONE" "${paths[@]}"; op_abandon "the archive" "index.py archive named nothing it archived"; }
  clone_commit "$OP_CLONE" "chore(archive): archive $n_requests requests and $n_plans plans"$'\n\n'"${body%$'\n'}" \
    "${items[*]} --to archived" "${paths[@]}" || {
    clone_undo "$OP_CLONE" "${paths[@]}"
    op_abandon "the archive" "its commit is not those moves alone (above)"
  }
  op_publish
}

# index move <name> doing --repair --reason <text> [--work <work>]: a request in dev with a step not done back to
# doing (multi-step-requests BR-10), in one commit of a work clone ("chore(requests): repair <name>", its body the
# reason, index.py shape --to doing --repair: the rename of its file and its move, the reason in its history), as the
# product's aiwp-cmds.sh index move --repair; pushed, developer holds it after /caw-merge. Anything else (a usage
# error, a plan, no reason): index.py as it is, which says what is wrong.
cmd_repair() {
  local args=() name="" reason="" work="" i a words=() entry status rc=0 out paths=()
  for ((i = 1; i <= $#; i++)); do
    a="${!i}"
    case "$a" in
      --work)
        i=$((i + 1))
        work="${!i:-}"
        is_work_name "$work" || die 2 "--work must be <yyyy-mm-dd>-<kebab-slug>: $work"
        continue
        ;;
      --reason)
        args+=("$a")
        i=$((i + 1))
        reason="${!i:-}"
        args+=("$reason")
        continue
        ;;
      --reason=*) reason="${a#--reason=}" ;;
      -*) ;;
      *) [ "$i" -eq 1 ] || words+=("$a") ;;
    esac
    args+=("$a")
  done
  if [ "${#words[@]}" -eq 2 ] && [ "${words[1]}" = doing ]; then
    name="${words[0]#request:}"
    name="${name%.md}"
    [[ "$name" =~ $request_re ]] || name=""
  fi
  { [ -n "$name" ] && [ -n "${reason//[[:space:]]/}" ]; } ||
    exec python3 -I -B "$root/workspace/scripts/index.py" --root "$root/$data_dir" --group-alias all=prod \
      --self-repo "$maintenance_repo" "${args[@]}"
  op_clone "$work" "fix/repair-$(item_slug "$name")"
  entry="$(item_entry "$OP_CLONE" "request:$name")" || rc=$?
  [ "$rc" -eq 0 ] || op_abandon "the repair of request:$name" "request:$name cannot be repaired: $entry (the index of $(clone_branch "$OP_CLONE"))"
  read -r _ _ status _ <<<"$entry"
  [ "$status" = dev ] ||
    op_abandon "the repair of request:$name" "request:$name is in $status on $(clone_branch "$OP_CLONE"), not dev: only a request in dev with a step not done is repaired"
  rc=0
  cx "$OP_CLONE" steps-left "request:$name" >/dev/null 2>&1 || rc=$?
  case "$rc" in
    1) ;;
    0) op_abandon "the repair of request:$name" "every step of request:$name is done (or it has one step or none): nothing to repair" ;;
    *) op_abandon "the repair of request:$name" "the index could not say whether request:$name has steps left" ;;
  esac
  paths=("$requests/index.json" "$requests/dev/$name.md" "$requests/doing/$name.md")
  out="$(clone_ready "$OP_CLONE" "the repair" "${paths[@]}")"
  [ -z "$out" ] || op_abandon "the repair of request:$name" "$out"
  rc=0
  out="$(cx "$OP_CLONE" move "request:$name" doing --repair --reason "$reason" 2>&1)" || rc=$?
  if [ "$rc" -ne 0 ]; then
    clone_undo "$OP_CLONE" "${paths[@]}"
    op_abandon "the repair of request:$name" "${out#refused: }"
  fi
  clone_commit "$OP_CLONE" "chore(requests): repair $name"$'\n\n'"- reason: $reason" "request:$name --to doing --repair" "${paths[@]}" || {
    clone_undo "$OP_CLONE" "${paths[@]}"
    op_abandon "the repair of request:$name" "its commit is not that move alone (above)"
  }
  echo "request: $requests/doing/$name.md (in progress again, in the branch); after the merge: /caw-request $name, on a new work branch from developer"
  op_publish
}

# The target of a step command: S_WORK, S_CLONE, S_NAME (--request <name>, else the request the work records),
# S_SCRIPT and S_DATA, the index script and the index of the work branch, where the step records of the maintenance
# live (multi-step-requests BR-12). Refused: a promotion clone, a fix of qa or main or its way down.
step_target() {
  local work="$1" given="$2" kind rel
  S_CLONE="$(clone_path "$work")"
  S_WORK="${work%%/*}"
  [ -z "$(git -C "$S_CLONE" config --get caw.flow 2>/dev/null)" ] ||
    die 1 "refused: .work/clones/$S_WORK is a promotion clone: it runs no step; nothing was changed"
  kind="$(flow type "$(clone_branch "$S_CLONE")" 2>/dev/null)" || kind=""
  case "$kind" in
    fix-qa | fix-main | fix-qa-down | fix-main-down)
      die 1 "refused: .work/clones/$S_WORK is a fix of qa or main or its way down: it runs no step; nothing was changed" ;;
  esac
  if [ -n "$given" ]; then
    S_NAME="$(request_name "${given#request:}")" || exit 2
  else
    rel="$(work_request "$S_WORK")"
    [ -n "$rel" ] || die 2 ".work/clones/$S_WORK records no request: give --request <name>"
    S_NAME="$(request_name "${rel#"$requests"/doing/}")" || exit 2
  fi
  S_SCRIPT="$S_CLONE/workspace/scripts/index.py"
  S_DATA="$S_CLONE/$data_dir"
  [ -f "$S_SCRIPT" ] && [ -f "$S_DATA/requests/index.json" ] ||
    die 1 ".work/clones/$S_WORK has no index of $requests/ or no workspace/scripts/index.py; nothing was changed"
  index_lib
}

# Fails unless the clone of the step is on its branch with nothing uncommitted and nothing off its remote (pushing
# what its hook left behind): a step starts and ends only on what the remote holds.
step_clean() {
  local what="$1" branch
  branch="$(clone_branch "$S_CLONE")"
  [ "$(git -C "$S_CLONE" symbolic-ref -q --short HEAD || true)" = "$branch" ] ||
    die 1 "the clone of $S_WORK is not on $branch: git switch $branch, then step $what again"
  [ -z "$(git -C "$S_CLONE" status --porcelain)" ] ||
    die 1 "the clone of $S_WORK has changes not committed (a merge to finish, a change to commit): commit them in the clone, then step $what again"
  [ -z "$(off_remote "$S_CLONE")" ] || push_branch "$S_CLONE" >/dev/null ||
    die 1 "the clone of $S_WORK has commits not on the remote: bash tests/caw-work.sh push $S_WORK, then step $what again"
}

# step_record <step> <field>=<value>...: the step record committed at once in the work branch from HEAD's own state
# (the product's index_head_set, checked by index.py shape --step: only that step's status, base and sha), titled as
# the product's "chore(requests): step <id> of <name>", then pushed (the clone's hooks do not run on it: push_branch,
# its terms scan first).
step_record() {
  local step="$1" out rc=0 line commit="" msg a
  shift
  msg="chore(requests): step $step of $S_NAME"$'\n'
  for a in "$@"; do
    case "$a" in *=*) msg+=$'\n'"- $a" ;; esac
  done
  [ -z "${CLAUDECODE:-}" ] || msg+=$'\n\n[#automatic-agent-commit]'
  out="$(index_head_set "$S_CLONE" "$S_SCRIPT" "$S_DATA" "$msg" "request:$S_NAME --step $step" -- \
    set "request:$S_NAME" --step "$step" "$@")" || rc=$?
  while IFS= read -r line; do
    case "$line" in
      "commit: "*) commit="${line#commit: }" ;;
      *) [ -z "$line" ] || printf '%s\n' "$line" ;;
    esac
  done <<<"$out"
  case "$rc" in
    0) ;;
    3) return 0 ;;
    2) exit 2 ;;
    *) die 1 "the step record of request:$S_NAME was not committed (above): nothing changed in the work branch" ;;
  esac
  echo "committed: $(git -C "$S_CLONE" rev-parse --short "$commit") ${msg%%$'\n'*}"
  push_branch "$S_CLONE" ||
    echo "attention: the step record is committed in the clone, not pushed (above): bash tests/caw-work.sh push $S_WORK"
}

# step start|done|range <work>: a step of a request with more than one step, in the maintenance (multi-step-requests
# BR-2, BR-3, BR-4, BR-11, BR-12), as the product's bash scripts/aiwp-cmds.sh step, with the step records in the index
# of the work branch.
cmd_step() {
  local sub="${1:-}"
  [ $# -eq 0 ] || shift
  case "$sub" in
    start) step_start "$@" ;;
    done) step_done "$@" ;;
    range) step_range "$@" ;;
    --help | -h) usage ;;
    *) die 2 "usage: step start <work> [--request <name>] | step done <work> [--request <name>] [--at <sha>] | step range <work> [--request <name>] [--json]" ;;
  esac
}

# step start <work> [--request <name>]: the current step starts from the current developer: fetched, merged into the
# work branch when it has something new (a merge commit, pushed by the clone's hook), and HEAD recorded as the step's
# base with status doing (step_record). A conflict stops before any record (exit 3), the merge left in the clone.
step_start() {
  local work="" given="" count current status has_base base branch out usage_line="usage: step start <work> [--request <name>]"
  while [ $# -gt 0 ]; do
    case "$1" in
      --request) [ $# -ge 2 ] && [ -n "$2" ] || die 2 "--request needs a name"; given="$2"; shift ;;
      -*) die 2 "$usage_line" ;;
      *) [ -z "$work" ] || die 2 "$usage_line"; work="$1" ;;
    esac
    shift
  done
  [ -n "$work" ] || die 2 "$usage_line"
  step_target "$work" "$given"
  read -r count current status has_base < <(index_step_state "$S_SCRIPT" "$S_DATA" "$S_NAME") ||
    die 1 "request:$S_NAME: the index of the work branch could not be read"
  [ "${count:-0}" -gt 1 ] ||
    die 1 "request:$S_NAME has one step or none: it runs as one stage, with no step start (.claude/rules/process.md step 4)"
  [ "$current" != - ] || die 1 "every step of request:$S_NAME is done: /caw-merge takes it"
  if [ "$status" = doing ] && [ "$has_base" = 1 ]; then
    echo "already: request:$S_NAME $current started (its base is recorded)"
    return 0
  fi
  step_clean start
  base="$(clone_base "$S_CLONE")"
  branch="$(clone_branch "$S_CLONE")"
  with_timeout 120 git -C "$S_CLONE" fetch -q origin "+refs/heads/$base:refs/remotes/origin/$base" ||
    die 1 "could not fetch $base from the remote of the clone: nothing was recorded"
  if git -C "$S_CLONE" merge-base --is-ancestor "refs/remotes/origin/$base" HEAD; then
    echo "up to date: $base has nothing new"
  elif out="$(git -C "$S_CLONE" merge --no-ff -q -m "Merge origin/$base into $branch" "refs/remotes/origin/$base" 2>&1)"; then
    echo "merged: origin/$base into $branch ($(git -C "$S_CLONE" rev-parse --short HEAD))"
  elif git -C "$S_CLONE" rev-parse -q --verify MERGE_HEAD >/dev/null &&
    index_merge_resolve "$S_CLONE" "Merge origin/$base into $branch" "$base"; then
    # Stopped only on the files of items of the index (the same request moved two ways): developer's state kept.
    echo "merged: origin/$base into $branch ($(git -C "$S_CLONE" rev-parse --short HEAD))"
  elif git -C "$S_CLONE" rev-parse -q --verify MERGE_HEAD >/dev/null; then
    echo "conflict: $(git -C "$S_CLONE" diff --name-only --diff-filter=U | paste -sd, -)"
    echo "resolve each conflict in the clone and commit it (git commit --no-edit; its hook pushes it), then run step start again: $current is recorded then, and its review covers the resolution"
    exit 3
  else
    die 1 "the merge of origin/$base into $branch failed: ${out##*$'\n'}"
  fi
  step_clean start
  step_record "$current" status=doing "base=[{\"name\": \"$maintenance_repo\", \"sha\": \"$(git -C "$S_CLONE" rev-parse HEAD)\"}]"
}

# step done <work> [--request <name>] [--at <sha>]: the step doing is done, its sha the commit its review approved
# (HEAD, or the one --at gives, an ancestor of HEAD; --at <repo>=<sha> as the product takes it), recorded by
# step_record; index.py refuses it with no "## Stopped — <step> — <date>" section committed in the request's file.
step_done() {
  local work="" given="" at="" count current status has_base sha usage_line="usage: step done <work> [--request <name>] [--at <sha>]"
  while [ $# -gt 0 ]; do
    case "$1" in
      --request) [ $# -ge 2 ] && [ -n "$2" ] || die 2 "--request needs a name"; given="$2"; shift ;;
      --at) [ $# -ge 2 ] && [ -n "$2" ] || die 2 "--at needs a sha"; at="$2"; shift ;;
      -*) die 2 "$usage_line" ;;
      *) [ -z "$work" ] || die 2 "$usage_line"; work="$1" ;;
    esac
    shift
  done
  [ -n "$work" ] || die 2 "$usage_line"
  case "$at" in
    *=*)
      [ "${at%%=*}" = "$maintenance_repo" ] || die 2 "--at: no clone of the work is ${at%%=*}"
      at="${at#*=}"
      ;;
  esac
  step_target "$work" "$given"
  read -r count current status has_base < <(index_step_state "$S_SCRIPT" "$S_DATA" "$S_NAME") ||
    die 1 "request:$S_NAME: the index of the work branch could not be read"
  [ "${count:-0}" -gt 1 ] ||
    die 1 "request:$S_NAME has one step or none: its end is index set $S_NAME --step <id> status=done, in the work branch"
  [ "$current" != - ] || die 1 "every step of request:$S_NAME is done: /caw-merge takes it"
  [ "$status" = doing ] && [ "$has_base" = 1 ] ||
    die 1 "request:$S_NAME $current is $status with no base: bash tests/caw-work.sh step start $S_WORK first"
  step_clean "done"
  sha="$(git -C "$S_CLONE" rev-parse -q --verify "${at:-HEAD}^{commit}")" || die 1 "--at: the work branch has no commit $at"
  git -C "$S_CLONE" merge-base --is-ancestor "$sha" HEAD || die 1 "--at: $at is not in the work branch"
  step_record "$current" status=done "sha=[{\"name\": \"$maintenance_repo\", \"sha\": \"$sha\"}]"
}

# step range <work> [--request <name>] [--json]: what the review of the step closing covers (the product's
# workspace/scripts/step-range.py of this root, from the request's entry in the work branch), after a fetch of the base;
# the step records, the index of the requests and the request's file, which share the work branch here, are skipped.
step_range() {
  local work="" given="" json=() base path usage_line="usage: step range <work> [--request <name>] [--json]"
  while [ $# -gt 0 ]; do
    case "$1" in
      --request) [ $# -ge 2 ] && [ -n "$2" ] || die 2 "--request needs a name"; given="$2"; shift ;;
      --json) json=(--json) ;;
      -*) die 2 "$usage_line" ;;
      *) [ -z "$work" ] || die 2 "$usage_line"; work="$1" ;;
    esac
    shift
  done
  [ -n "$work" ] || die 2 "$usage_line"
  step_target "$work" "$given"
  [ -r "$root/workspace/scripts/step-range.py" ] || die 1 "workspace/scripts/step-range.py not found"
  base="$(clone_base "$S_CLONE")"
  with_timeout 120 git -C "$S_CLONE" fetch -q origin "+refs/heads/$base:refs/remotes/origin/$base" ||
    die 1 "could not fetch $base from the remote of the clone"
  path="$(python3 -I -B "$S_SCRIPT" --root "$S_DATA" show "request:$S_NAME" --json |
    python3 -I -c 'import json, sys; print(json.load(sys.stdin)["item"]["path"])')" ||
    die 1 "request:$S_NAME: the index of the work branch could not be read"
  python3 -I -B "$S_SCRIPT" --root "$S_DATA" show "request:$S_NAME" --json |
    python3 -I -B "$root/workspace/scripts/step-range.py" --clone "$S_CLONE" --base "origin/$base" --request-json - \
      --repo "$maintenance_repo" --exclude "$requests/index.json" --exclude "$path" ${json[@]+"${json[@]}"}
}

# Prints the status of request:<name> in the index of a revision of a clone (requests/ or archive/ index.json of
# maintainers/ there), or nothing when it holds none.
status_at() {
  local clone="$1" rev="$2" name="$3" c out
  for c in requests archive; do
    out="$(git -C "$clone" show "$rev:$data_dir/$c/index.json" 2>/dev/null | python3 -I -c '
import json, sys
text = sys.stdin.read()
for item in (json.loads(text) if text.strip() else {}).get("items", []):
    if item.get("kind") == "request" and item.get("name") == sys.argv[1]:
        print(item.get("status"))
        break' "$name" 2>/dev/null)" || out=""
    [ -z "$out" ] || { echo "$out"; return 0; }
  done
}

# Succeeds when a merged commit of request <name> on <rev> names the work (its body line "- work: .work/clones/<work>"):
# this work delivered it, so a later merge of it replaces its sha, or the same one runs again. Else another work did
# (index-moves-in-branch BR-6, AC-5). No merged commit of it with a "- work:" line at all (each written before that line
# existed): succeeds, as merged did before; the product's merged_by_work.
merged_by_work() {
  local bodies
  bodies="$(git -C "$1" log -F --format=%B --grep "chore(requests): merged $3 into " "$2" 2>/dev/null || true)"
  printf '%s\n' "$bodies" | grep -q '^- work: ' || return 0
  printf '%s\n' "$bodies" | grep -qxF -- "- work: .work/clones/$4"
}

# merged <work> [--request <name>]: /caw-merge, before phase 1 (index-json part 4, BR-4): the request of the work
# moves to dev in the work branch, with its Execution block and repos (this repository at the work's HEAD, which phase
# 1 then judges with this commit on top), in one commit checked by index.py shape before it is made, its body naming
# the work; the clone's hooks push it. Delivered by another work already (in dev or beyond on origin/developer, no
# merged commit there naming this work): said, nothing committed (index-moves-in-branch BR-6, AC-5). The index script
# is the one of the clone: the code the merge judges.
cmd_merged() {
  local work="" given="" target where branch kind name rel data script entry status from to sha repos msg out probe
  local tree dirty delivered shape=() merge_paths=() usage_line="usage: merged <work> [--request <name>]"
  while [ $# -gt 0 ]; do
    case "$1" in
      --help | -h) usage; return 0 ;;
      --request) [ $# -ge 2 ] && [ -n "$2" ] || die 2 "--request needs a request name"; given="$2"; shift ;;
      -*) die 2 "$usage_line" ;;
      *) [ -z "$work" ] || die 2 "$usage_line"; work="$1" ;;
    esac
    shift
  done
  [ -n "$work" ] || die 2 "$usage_line (the root commits nothing: merged runs in the work's clone)"
  target="$(clone_path "$work")"
  where=".work/clones/$work"
  [ -z "$(git -C "$target" config --get caw.flow 2>/dev/null)" ] ||
    die 1 "refused: $where is a promotion clone: /caw-promote moves its requests; nothing was changed"
  branch="$(clone_branch "$target")"
  kind="$(flow type "$branch" 2>/dev/null)" || kind=""
  case "$kind" in
    fix-qa | fix-main | fix-qa-down | fix-main-down)
      die 1 "refused: $branch is a fix of qa or main or its way down: /caw-bugfix records its request, never merged; nothing was changed" ;;
  esac
  if [ -n "$given" ]; then
    name="$(request_name "$given")" || exit 2
  else
    rel="$(work_request "$work")"
    [ -n "$rel" ] || die 2 ".work/clones/$work records no request: give --request <name> (a request of to-do that never went through doing)"
    name="$(request_name "${rel#"$requests"/doing/}")" || exit 2
  fi
  data="$target/$data_dir"
  script="$target/workspace/scripts/index.py"
  [ -f "$script" ] || die 1 "workspace/scripts/index.py not found in $where; nothing was changed"
  [ -f "$data/requests/index.json" ] || die 1 "$where has no index of $requests/ (requests/index.json): nothing to move; nothing was changed"
  entry="$(python3 -I -B "$script" --root "$data" show "request:$name" --json 2>&1)" ||
    die 1 "request:$name in $where: ${entry#error: }; nothing was changed"
  # A request with more than one step and a step not done never goes to dev: checked before anything changes, on the
  # index of the work branch, where its step records live, so the refusal names the next step (multi-step-requests
  # BR-1, BR-12; the product's index_steps_done, workspace/scripts/lib/index-driver.sh).
  index_lib
  index_steps_done "$script" "$data" "$name" /caw-request || exit 1
  # Delivered by the other work: origin/developer holds it in dev or beyond and no merged commit there names this
  # work; developer's state wins, and /caw-merge goes on with the rest of the branch.
  fetch_origin "$target" || die 1 "could not fetch origin in $where; nothing was changed"
  delivered="$(status_at "$target" refs/remotes/origin/developer "$name")"
  case "$delivered" in
    dev | qa | main | archived)
      if ! merged_by_work "$target" refs/remotes/origin/developer "$name" "$work"; then
        echo "request:$name was delivered by the other work ($delivered on developer): nothing committed; its file and entry stay as developer has them"
        return 0
      fi
      ;;
  esac
  read -r status from <<<"$(printf '%s' "$entry" | python3 -I -c '
import json, sys
item = json.load(sys.stdin)["item"]
print(item["status"], item["path"])')"
  case "$status" in
    to-do | doing | dev) ;;
    *) die 1 "refused: request:$name is $status: merged records a request in to-do, doing or dev; nothing was changed" ;;
  esac
  to="$requests/dev/$name.md"
  [ -f "$target/$from" ] || die 1 "$from not found in $where (index.py check); nothing was changed"
  dirty="$(git -C "$target" status --porcelain --untracked-files=all | awk -v f="$from" 'substr($0, 4) != f')"
  [ -z "$dirty" ] ||
    die 1 "refused: $where has changes not committed besides $from ($(printf '%s' "$dirty" | tr '\n' ';' | sed 's/;$//')): commit them, or put them away, first; nothing was changed"
  git -C "$target" ls-files --error-unmatch -- "$from" >/dev/null 2>&1 ||
    die 1 "$from is not committed in $where: a request is recorded first (index.py add, committed with its file); nothing was changed"
  sha="$(git -C "$target" rev-parse HEAD)"
  # Run again right after its own commit (nothing since): that commit is the record.
  if [ "$status" = dev ] && [ "$(git -C "$target" log -1 --format=%s HEAD)" = "chore(requests): merged $name into developer" ] &&
    [ "$(printf '%s' "$entry" | python3 -I -c '
import json, sys
item = json.load(sys.stdin)["item"]
print(next((r.get("sha", "") for r in item.get("repos") or [] if isinstance(r, dict) and r.get("name") == sys.argv[1]), ""))
' "$maintenance_repo")" = "$(git -C "$target" rev-parse -q --verify HEAD^ || true)" ] &&
    [ -z "$(git -C "$target" status --porcelain -- "$from")" ]; then
    echo "already: request:$name is in dev with $maintenance_repo at $(git -C "$target" rev-parse --short=12 HEAD^): nothing to commit"
    return 0
  fi
  repos="$(printf '%s' "$entry" | python3 -I -c '
import json, sys
item = json.load(sys.stdin)["item"]
repo, sha = sys.argv[1], sys.argv[2]
repos = [r for r in item.get("repos") or [] if isinstance(r, dict) and r.get("name") != repo]
print(json.dumps(sorted(repos + [{"name": repo, "sha": sha}], key=lambda r: r["name"]), separators=(",", ":")))
' "$maintenance_repo" "$sha")" || die 1 "the repos of request:$name could not be read; nothing was changed"
  merge_paths=("$requests/index.json" "$from")
  [ "$from" = "$to" ] || merge_paths+=("$to")
  shape=("request:$name")
  [ "$status" = dev ] || shape+=(--to dev)
  shape+=(--set repos --edited)
  # Puts back what this run wrote and did not commit: the index as HEAD holds it, the file where it was (its content,
  # the Execution block included, as it is).
  merged_undo() {
    git -C "$target" reset -q -- "${merge_paths[@]}" 2>/dev/null || true
    git -C "$target" checkout -q HEAD -- "$requests/index.json" 2>/dev/null || true
    if [ "$from" != "$to" ] && [ -f "$target/$to" ] && [ ! -e "$target/$from" ]; then
      mkdir -p "$(dirname "$target/$from")" && mv -- "$target/$to" "$target/$from"
      rmdir "$(dirname "$target/$to")" 2>/dev/null || true
    fi
  }
  if [ "$status" != dev ]; then
    out="$(python3 -I -B "$script" --root "$data" move "request:$name" dev 2>&1)" ||
      die 1 "index move request:$name dev refused: ${out#refused: }; nothing was changed"
  fi
  out="$(python3 -I -B "$script" --root "$data" set "request:$name" "repos=$repos" 2>&1)" || {
    merged_undo
    die 1 "index set request:$name repos= refused: ${out#refused: }; nothing was changed"
  }
  git -C "$target" add -A -- "${merge_paths[@]}" || { merged_undo; die 1 "git add failed in $where; nothing was changed"; }
  tree="$(git -C "$target" write-tree)" || { merged_undo; die 1 "the tree could not be written in $where; nothing was changed"; }
  if [ "$tree" = "$(git -C "$target" rev-parse "HEAD^{tree}")" ]; then
    echo "already: request:$name is in dev with $maintenance_repo at ${sha:0:12}: nothing to commit"
    return 0
  fi
  msg="chore(requests): merged $name into developer"$'\n\n'"- $maintenance_repo at ${sha:0:12}, the commit phase 1 judges with this one on top"$'\n'"- work: .work/clones/$work"
  [ "$(git -C "$target" rev-parse -q --verify "HEAD:$to" || true)" = "$(git -C "$target" rev-parse -q --verify ":$to" || true)" ] ||
    [ "$(git -C "$target" rev-parse -q --verify "HEAD:$from" || true)" = "$(git -C "$target" rev-parse -q --verify ":$to" || true)" ] ||
    msg+=$'\n'"- the Execution block of the merge"
  [ -z "${CLAUDECODE:-}" ] || msg+=$'\n\n[#automatic-agent-commit]'
  probe="$(printf '%s\n' "$msg" | git -C "$target" commit-tree "$tree" -p HEAD)" ||
    { merged_undo; die 1 "the commit could not be built in $where; nothing was changed"; }
  out="$(python3 -I -B "$script" --root "$data" shape "$probe" "${shape[@]}" 2>&1)" || {
    merged_undo
    printf '%s\n' "$out" >&2
    die 1 "the commit of request:$name into dev is not that move alone (above): nothing was committed or pushed; the move written was put back"
  }
  git -C "$target" commit -q -m "$msg" ||
    die 1 "the commit of request:$name into dev failed (above): the move is written and staged in $where, not committed"
  echo "committed: $(git -C "$target" rev-parse --short HEAD) chore(requests): merged $name into developer"
  echo "request: $to (dev; $maintenance_repo at ${sha:0:12})"
}

# Prints the request a work records (maintainers/requests/doing/<name>), or nothing.
work_request() {
  local f="$work_root/$1/.request" rel name
  [ -f "$f" ] || return 0
  rel="$(head -n 1 "$f")"
  name="${rel#"$requests"/doing/}"
  if [ "$name" != "$rel" ] && [[ "$name" =~ $request_re ]]; then echo "$rel"; fi
  return 0
}

# Prints the works of .work/clones/ that record the request given (maintainers/requests/doing/<name>), one per line.
works_recording() {
  local f
  for f in "$work_root"/*/.request; do
    [ -f "$f" ] || continue
    if [ "$(head -n 1 "$f")" = "$1" ]; then basename "$(dirname "$f")"; fi
  done
  return 0
}

# Refuses, creating nothing, a request another work records, or a work that records another request.
check_request_record() {
  local work="$1" rel="$requests/doing/$2" other
  other="$(work_request "$work")"
  [ -z "$other" ] || [ "$other" = "$rel" ] ||
    die 1 ".work/clones/$work records another request ($other): use another branch; nothing was created"
  while IFS= read -r other; do
    [ -z "$other" ] || [ "$other" = "$work" ] ||
      die 1 "$rel is in progress in .work/clones/$other: resume it there, or start over (bash tests/caw-work.sh close $other --discard --start-over); nothing was created"
  done < <(works_recording "$rel")
}

# open_request <clone> <work> <branch> <name> <anyway> <draft, or empty>: the start of request:<name> in the clone's
# branch (start_in_clone), or with a draft its birth there (new_in_clone). Sets START_MADE; returns 1 refused.
open_request() {
  if [ -n "$6" ]; then
    new_in_clone "$1" "$2" "$3" "$4" "$6"
  else
    start_in_clone "$1" "$2" "$3" "$4" "$5"
  fi
}

# Records the request of a work (.work/clones/<work>/.request) and says so.
record_request() {
  printf '%s/doing/%s\n' "$requests" "$2" >"$work_root/$1/.request"
  echo "request: $requests/doing/$2 (in progress in .work/clones/$1)"
}

# Prints one "stale:" line per file of maintainers/requests/doing/ at the root that no work of .work/clones/ records.
stale_requests() {
  local f rel
  for f in "$root/$requests/doing"/*; do
    [ -f "$f" ] || continue
    rel="$requests/doing/${f##*/}"
    [ -z "$(works_recording "$rel")" ] || continue
    echo "stale: $rel (no work here records it: /caw-request ${f##*/} resumes it or starts over)"
  done
}

# open: the clone, its branch from the commit the git flow gives its type (or, with --resume, from the remote branch),
# its hooks and the first push; with --request, the start of the request (or, with --new, its birth) as the first
# commit of the branch, checked before that push, and the request of the work recorded.
cmd_open() {
  local branch="" request="" resume=0 resumed=0 anyway=0 new_draft="" draft="" slug work clone url c found remote_refs
  local start base why line usage_line="usage: open <type>/<slug> [--request <name> [--start-anyway] [--new <draft>]] [--resume]"
  while [ $# -gt 0 ]; do
    case "$1" in
      --help | -h) usage; return 0 ;;
      --request) [ $# -ge 2 ] && [ -n "$2" ] || die 2 "--request needs a request name"; request="$2"; shift ;;
      --start-anyway) anyway=1 ;;
      --new) [ $# -ge 2 ] && [ -n "$2" ] || die 2 "--new needs the path of a draft under .work/requests/"; new_draft="$2"; shift ;;
      --resume) resume=1 ;;
      -*) die 2 "$usage_line" ;;
      *) [ -z "$branch" ] || die 2 "$usage_line"; branch="$1" ;;
    esac
    shift
  done
  [ -n "$branch" ] || die 2 "$usage_line"
  [ -n "$request" ] || { [ "$anyway" -eq 0 ] && [ -z "$new_draft" ]; } ||
    die 2 "--start-anyway and --new go only with --request <name>: $usage_line"
  [ -z "$new_draft" ] || [ "$anyway" -eq 0 ] || die 2 "--new makes a new request, eligible by birth: no --start-anyway with it"
  # The creation lock is the product's flow, always asked, as aiwp-cmds.sh open does (git-flow.py check-create --by
  # open: a permanent branch or slug, a way-down branch, a name of no type); its reason is shown.
  why="$(flow check-create --by open "$branch" 2>&1 >/dev/null)" || die 2 "refused: ${why#refused: }"
  # The maintenance's own filter on top: the product's commit types plus style (.claude/rules/git.md "Commits").
  [[ "$branch" =~ $ordinary_re ]] ||
    die 2 "<type>/<slug> must be one of feat fix docs refactor test chore perf build ci style fix-qa fix-main, a / and a kebab-case slug: $branch"
  slug="${branch#*/}"
  # The request by its file in doing/ (<name>.md): the record of the work and the checks below read that path.
  if [ -n "$request" ]; then
    request="$(request_name "$request")" || exit 2
    request="$request.md"
  fi
  [ -z "$new_draft" ] || draft="$(resolve_draft "$new_draft")" || exit 1
  ! git -C "$root" show-ref -q --verify "refs/tags/$branch" || die 1 "refused: $branch is the name of a tag"
  for c in "$work_root"/*/"$clone_dir"; do
    found="$(clone_branch "$c")" || continue
    if [ "$found" = "$branch" ]; then
      work="$(basename "$(dirname "$c")")"
      [ -z "$request" ] || check_request_record "$work" "$request"
      copy_language "$c"
      # An old clone, or one whose hooks were removed, gets them back (workspace/scripts/lib/flow-hooks.sh).
      write_hooks "$c"
      record_init "$c"
      # A session that opens a clone again (it resumes the work of another session) becomes its owner.
      own_clone "$c"
      if [ -n "$request" ]; then
        # The request in to-do in this branch starts here (in doing already: nothing to do), the commit then pushed.
        fetch_origin "$c" || die 1 "could not fetch origin in .work/clones/$work: request:${request%.md} was not started; nothing was changed"
        open_request "$c" "$work" "$branch" "${request%.md}" "$anyway" "$draft" ||
          die 1 "request:${request%.md} was not started in .work/clones/$work (above); nothing was changed"
        [ "$START_MADE" -eq 0 ] || push_branch "$c" ||
          echo "attention: the first commit of request:${request%.md} is in the clone, not pushed (above): bash tests/caw-work.sh push $work"
      fi
      echo "path: ${c#"$root"/} (already open)"
      [ -z "$request" ] || record_request "$work" "$request"
      return 0
    fi
  done
  work="$(date +%Y-%m-%d)-$slug"
  clone="$work_root/$work/$clone_dir"
  [ ! -e "$clone" ] || die 1 ".work/clones/$work/$clone_dir is open already for $(clone_branch "$clone" || echo 'something else'), not $branch: choose another slug"
  [ -z "$request" ] || check_request_record "$work" "$request"
  url="$(git -C "$root" remote get-url origin 2>/dev/null)" || die 1 "this repository has no origin remote"
  mkdir -p "$work_root/$work"
  # Leaves nothing behind when open stops before the first push.
  abandon() {
    rm -rf "${clone:?}"
    rmdir "$work_root/$work" 2>/dev/null || true
    die 1 "$*; nothing was created"
  }
  git clone -q --local -c "core.hooksPath=$clone/.git/hooks" "$root" "$clone" || abandon "could not clone this repository"
  git -C "$clone" remote set-url origin "$url"
  # The tracking refs and the tags of a local clone are this repository's own, not the remote's: drop them, so that
  # "on the remote" always means what the remote has, and the last version of qa or main is read from its tags.
  git -C "$clone" for-each-ref --format='%(refname)' refs/remotes/origin refs/tags | while IFS= read -r c; do
    git -C "$clone" update-ref -d "$c"
  done
  { fetch_origin "$clone" && with_timeout 120 git -C "$clone" fetch -q --tags origin 2>/dev/null; } ||
    abandon "could not fetch origin ($url)"
  git -C "$clone" rev-parse -q --verify refs/remotes/origin/developer >/dev/null || abandon "origin has no developer"
  remote_refs="$(with_timeout 60 git -C "$clone" ls-remote origin "refs/tags/$branch" "refs/heads/$branch")" ||
    abandon "could not read origin"
  # The base and the commit to start from are the flow's, never chosen here: the tip of developer for an ordinary
  # branch, the last version of qa or main for a fix of it (git-flow.py start).
  line="$(flow start --repo "$clone" "$branch" 2>&1)" || abandon "refused: ${line#refused: }"
  read -r base start _ <<<"$line"
  case "$remote_refs" in
    *refs/tags/*) abandon "refused: $branch is the name of a tag on origin" ;;
    *refs/heads/*)
      [ "$resume" -eq 1 ] || abandon "$branch is on origin already with no clone here: choose another slug (or --resume to go on with it)"
      git -C "$clone" rev-parse -q --verify "refs/remotes/origin/$branch" >/dev/null || abandon "could not fetch $branch from origin"
      start="refs/remotes/origin/$branch"
      resumed=1
      ;;
    *) [ "$resume" -eq 0 ] || echo "attention: $branch is not on origin: it starts from origin/$base" ;;
  esac
  git -C "$clone" switch -q --no-track -c "$branch" "$start"
  git -C "$clone" for-each-ref --format='%(refname:short)' refs/heads | while IFS= read -r c; do
    [ "$c" = "$branch" ] || git -C "$clone" branch -q -D "$c"
  done
  git -C "$clone" config caw.branch "$branch"
  git -C "$clone" config caw.base "$base"
  own_clone "$clone"
  # The fix base of the migration records of a fix (caw_migration_open): the commit of qa or main it starts from.
  case "$branch:$resumed" in fix-qa/*:0 | fix-main/*:0) git -C "$clone" config caw.start "$(git -C "$clone" rev-parse HEAD)" ;; esac
  write_hooks "$clone"
  # The start of the request (or its birth, --new) is the first commit of the branch, made and checked by its shape
  # before anything is pushed (index-moves-in-branch BR-4, AC-3): refused, the clone goes and nothing was created.
  START_MADE=0
  if [ -n "$request" ] && ! open_request "$clone" "$work" "$branch" "${request%.md}" "$anyway" "$draft"; then
    rm -rf "${clone:?}"
    rmdir "$work_root/$work" 2>/dev/null || true
    die 1 "request:${request%.md} was not started (above); nothing was created"
  fi
  copy_language "$clone"
  record_init "$clone"
  if [ "$resumed" -eq 1 ]; then
    git -C "$clone" branch -q --set-upstream-to="origin/$branch"
    git -C "$clone" config caw.pushed "$(git -C "$clone" rev-parse "refs/remotes/origin/$branch")"
    echo "resumed: $branch from origin ($(git -C "$clone" rev-parse --short "refs/remotes/origin/$branch"))"
    [ "$START_MADE" -eq 0 ] || push_branch "$clone" ||
      echo "attention: the first commit of request:${request%.md} is in the clone, not pushed (above): bash tests/caw-work.sh push $work"
  elif with_timeout 120 git -C "$clone" push -q -u origin "HEAD:refs/heads/$branch"; then
    git -C "$clone" config caw.pushed "$(git -C "$clone" rev-parse HEAD)"
    echo "pushed: $branch"
  else
    echo "attention: the first push of $branch failed (above); the next commit pushes it again"
  fi
  # A fix of qa or main gets its migration records (tests/lib/flow.sh caw_migration_open), committed in the clone.
  case "$branch" in fix-qa/* | fix-main/*) caw_migration_open "$work" "$clone" ;; esac
  echo "path: .work/clones/$work/$clone_dir"
  [ -z "$request" ] || record_request "$work" "$request"
}

# Prints one line per reason run refuses a command; prints nothing when it may run. run is an allowlist: git with the
# listed subcommands, a script file of the clone through bash, sh or python3, and the listed tools; every path it names
# stays inside the clone and out of its git dir.
refused_args() {
  local clone="$1"
  shift
  python3 -I - "$clone" "$(git -C "$clone" rev-parse --absolute-git-dir)" "$(git -C "$clone" remote)" "$@" <<'PY'
import os
import sys

NOT_LISTED = "not on run's list: run it as a plain command (the permission mode decides)"
TOOLS = {
    "shellcheck", "shfmt", "ruff", "markdownlint-cli2", "sha256sum", "wc", "diff", "cat", "head", "tail", "ls", "grep",
    "find", "mkdir", "touch", "cp", "mv", "rm", "chmod",
}
# The options python3 may take before its script file or -m: isolated mode and no bytecode files (.claude/rules/
# scripts.md: Python runs with python3 -I); any other (-c, -E, -S, -X, -W, a group such as -IS) is refused.
PYTHON_OPTIONS = {"-I", "-B", "-IB", "-BI"}
FIND_ACTIONS = {"-exec", "-execdir", "-ok", "-okdir", "-delete", "-fprint", "-fprint0", "-fprintf", "-fls"}
# The git subcommands of run and, for each, the options it may take, matched exactly (git accepts abbreviated long
# options and grouped short flags, so nothing is matched by prefix): long flags, long options with a value (--opt=value
# or --opt value), short flags, short options with a value (the last of a group: attached, or the next argument).
FMT = {"--format", "--pretty"}
READ = {"--stat", "--name-only", "--name-status", "--oneline", "--no-color", "--patch", "--shortstat", "--numstat"}
GIT_OPTIONS = {
    "add": ({"--all", "--update", "--intent-to-add", "--dry-run", "--verbose"}, set(), "AuNnv", ""),
    "commit": ({"--amend", "--no-edit", "--allow-empty", "--all", "--quiet"}, {"--message", "--file", "--fixup"}, "aq", "mFC"),
    "status": ({"--short", "--porcelain", "--branch"}, set(), "sb", ""),
    "diff": (READ | {"--cached", "--staged", "--check"}, {"--diff-filter"}, "pw", "U"),
    "show": (READ | {"--no-patch"}, FMT, "ps", ""),
    "log": (READ | {"--graph", "--all", "--reverse", "--first-parent", "--no-merges", "--merges", "--decorate"},
            FMT | {"--since", "--until", "--author", "--grep", "--max-count"}, "p", "n"),
    "restore": ({"--staged", "--worktree"}, {"--source"}, "SW", "s"),
    "switch": ({"--detach", "--quiet"}, {"--create"}, "q", "c"),
    "checkout": ({"--quiet"}, set(), "q", "b"),
    "branch": ({"--list", "--show-current", "--all", "--verbose", "--merged", "--no-merged"}, set(), "ladDv", ""),
    "merge": ({"--no-edit", "--ff-only", "--no-ff", "--abort", "--continue", "--quiet"}, {"--message"}, "q", "m"),
    "rebase": ({"--continue", "--abort", "--skip", "--quiet"}, {"--onto"}, "q", ""),
    "reset": ({"--soft", "--mixed", "--hard", "--quiet"}, set(), "q", ""),
    "stash": ({"--include-untracked", "--keep-index", "--quiet"}, {"--message"}, "uq", "m"),
    "mv": ({"--force", "--dry-run", "--verbose"}, set(), "fnkv", ""),
    "rm": ({"--cached", "--force", "--quiet", "--dry-run"}, set(), "rfqn", ""),
    "rev-parse": ({"--short", "--abbrev-ref", "--show-toplevel", "--verify", "--quiet", "--symbolic-full-name"}, set(), "q", ""),
    "ls-files": ({"--others", "--exclude-standard", "--cached", "--modified", "--deleted", "--stage"}, set(), "ocmdsz", ""),
    "blame": (set(), set(), "w", "L"),
    "cherry-pick": ({"--continue", "--abort", "--skip", "--no-commit", "--no-edit"}, set(), "n", ""),
    "revert": ({"--continue", "--abort", "--skip", "--no-commit", "--no-edit"}, set(), "n", ""),
    "fetch": ({"--prune", "--quiet"}, set(), "qp", ""),
    "grep": (set(), set(), "nilcwEF", "e"),
    "config": ({"--get", "--get-all", "--list"}, set(), "l", ""),
}


def resolve(clone, value):
    """Return the real path a value names, relative to the clone when it is not absolute."""
    return os.path.realpath(value if os.path.isabs(value) else os.path.join(clone, value))


def under(path, folder):
    """Return True when a real path is the folder or inside it."""
    return path == folder or path.startswith(folder + os.sep)


def path_reason(clone, gitdirs, value):
    """Return why a value names a path run refuses (outside the clone, or in its git dir), or an empty string."""
    if value in ("", "/dev/null"):
        return ""
    if value.startswith("~"):
        return "a path under ~ is outside the clone"
    path = resolve(clone, value)
    if not under(path, clone):
        return "a path outside the clone"
    if any(under(path.lower(), g.lower()) for g in gitdirs):
        return "a path in the clone's git dir (.git, its hooks and config)"
    return ""


def candidates(arg):
    """Return the values of an argument that may name a path: itself, the value of --opt=value, and every attached
    value of a short-option cluster (-t<dir>, -at<dir>)."""
    values = [arg]
    if arg.startswith("--") and "=" in arg:
        values.append(arg.split("=", 1)[1])
    elif arg.startswith("-") and not arg.startswith("--") and len(arg) > 2:
        values.extend(arg[k:] for k in range(2, len(arg)))
    return values


def git_positionals(sub, args):
    """Return the arguments of a git subcommand that are not options, and why an option is not on its list."""
    longs, long_values, shorts, short_values = GIT_OPTIONS[sub]
    positional, i = [], 0
    while i < len(args):
        arg = args[i]
        i += 1
        if arg == "--":
            return positional + args[i:], ""
        if arg.startswith("--"):
            name, eq, _ = arg.partition("=")
            if name in longs and not eq:
                continue
            if name in long_values and (eq or i < len(args)):
                i += 0 if eq else 1
                continue
            return [], f"git {sub} {arg}: not on run's list of options for git {sub}"
        if arg.startswith("-") and arg != "-":
            if sub in ("log", "show") and arg[1:].isdigit():
                continue
            for k, letter in enumerate(arg[1:], start=1):
                if letter in short_values:
                    i += 0 if arg[k + 1 :] or i >= len(args) else 1
                    break
                if letter not in shorts:
                    return [], f"git {sub} {arg}: -{letter} is not on run's list of options for git {sub}"
            continue
        positional.append(arg)
    return positional, ""


def git_reason(args, remotes):
    """Return why a git call is not allowed (a subcommand or an option off run's list), or an empty string."""
    if not args or args[0] not in GIT_OPTIONS:
        return f"git {args[0] if args else ''}: {NOT_LISTED}"
    sub, rest = args[0], args[1:]
    positional, why = git_positionals(sub, rest)
    if why:
        return why
    if sub == "fetch" and (not positional or positional[0] not in remotes):
        return f"git fetch: name a remote of the clone ({', '.join(sorted(remotes)) or 'none'}), not a path or URL"
    if sub == "rebase" and len(positional) > 1:
        return "git rebase: one upstream ref at most"
    if sub == "config" and not any(a in ("--get", "--get-all", "--list") or a == "-l" for a in rest):
        return "git config: only --get, --get-all, --list or -l"
    return ""


def script_reason(clone, gitdirs, name, args):
    """Return why bash/sh/python3 is refused: it runs only a script file of the clone (python3: or -m pytest or
    unittest), with no interpreter option before it but, for python3, -I and -B (-IB, -BI), as the rules run Python."""
    before = "with only -I or -B before it" if name == "python3" else "with no option before it"
    if name == "python3":
        while args and args[0] in PYTHON_OPTIONS:
            args = args[1:]
    if name == "python3" and len(args) >= 2 and args[0] == "-m":
        return "" if args[1] in ("pytest", "unittest") else "python3 -m: only pytest or unittest"
    if not args or args[0].startswith("-"):
        return f"{name} runs a script file of the clone, {before}"
    path = resolve(clone, args[0])
    if path_reason(clone, gitdirs, args[0]) or not os.path.isfile(path):
        return f"{args[0]} is not a script file of the clone"
    return ""


def command_reason(clone, gitdirs, remotes, argv):
    """Return why the program of the command, or how it is called, is not on run's list, or an empty string."""
    name, rest = argv[0], argv[1:]
    if name == "git":
        return git_reason(rest, remotes)
    if name in ("bash", "sh", "python3"):
        return script_reason(clone, gitdirs, name, rest)
    if name not in TOOLS:
        return f"{name}: {NOT_LISTED}"
    if name == "find":
        hit = [a for a in rest if a in FIND_ACTIONS]
        return f"find {hit[0]} runs, deletes or writes: {NOT_LISTED}" if hit else ""
    if name in ("rm", "mv", "chmod"):
        recursive = any(a == "--recursive" or (a.startswith("-") and not a.startswith("--") and "R" in a) for a in rest)
        targets = [a for a in rest if not a.startswith("-")]
        if name == "mv":
            targets = targets[:-1]
        if (name != "chmod" or recursive) and any(resolve(clone, a) == clone for a in targets):
            return f"{name} on the clone itself"
    return ""


def main():
    """Print each reason run refuses the command sys.argv[4:] in the clone sys.argv[1] (git dir sys.argv[2], remote
    names sys.argv[3], one per line)."""
    clone = os.path.realpath(sys.argv[1])
    gitdirs = {os.path.realpath(sys.argv[2]), os.path.join(clone, ".git")}
    remotes = set(sys.argv[3].split())
    argv = sys.argv[4:]
    if "--accept-terms" in argv:
        print("  --accept-terms: the owner confirms it: run it as a plain command (the settings ask the owner)")
    for arg in argv[1:]:
        for value in candidates(arg):
            why = path_reason(clone, gitdirs, value)
            if why:
                print(f"  {arg}: {why}")
                break
    why = command_reason(clone, gitdirs, remotes, argv)
    if why:
        print(f"  {why}")


main()
PY
}

# The options of run for the execution record (--level, --class), passed to run-record.py as they are: it checks them.
record_opts=()

# run: the command in the clone, with no shell, after the argument checks.
cmd_run() {
  local usage="usage: run <work>[/<clone>] [--level 1|2|3|4|production] [--class <class>] -- <command>..." target clone bad list
  [ $# -ge 1 ] || die 2 "$usage"
  target="$1"
  shift
  while [ $# -gt 0 ] && [ "$1" != "--" ]; do
    case "$1" in
      --level | --class) [ $# -ge 2 ] || die 2 "$usage"; record_opts+=("$1" "$2"); shift 2 ;;
      *) die 2 "$usage" ;;
    esac
  done
  [ $# -ge 2 ] || die 2 "$usage"
  shift
  clone="$(clone_path "$target")"
  bad="$(refused_args "$clone" "$@")" || die 1 "the argument check did not run"
  if [ -n "$bad" ]; then
    printf 'refused: nothing was run:\n%s\n' "$bad" >&2
    exit 1
  fi
  if [ -z "${AIWP_TERMS_FILE:-}" ]; then
    list="$(terms_list "$root")" || list=""
    [ -z "$list" ] || export AIWP_TERMS_FILE="$list"
  fi
  cd "$clone"
  # A command of the plan of the proof of a promotion clone: its pass on HEAD is recorded for the publication.
  if proof_due "$clone" "$*"; then
    proof_run "$clone" "$@"
    exit $?
  fi
  # A git merge: the merge driver of the index checked first, the index checked after (run_merge, which exits).
  [ "$1" != git ] || [ "${2:-}" != merge ] || run_merge "$clone" "$@"
  # Through the execution record: the output and the exit code as they are, the output also in a log and the step in
  # request-steps.json, under .work/logs/ of this root. With no run-record.py at this root, the command as it is.
  [ -f "$record_py" ] || exec "$@"
  [ -f "$clone/.work-branch-hash" ] || record_init "$clone" >/dev/null
  exec python3 -I -B "$record_py" run --root "$root" --clone "$clone" --script "$1" \
    ${record_opts[@]+"${record_opts[@]}"} -- "$@"
}

# Runs a command of run in the clone (its current folder) through the execution record, as cmd_run does, without
# replacing the shell: returns the command's exit code. With no run-record.py at this root, the command as it is.
run_recorded() {
  local clone="$1"
  shift
  if [ ! -f "$record_py" ]; then
    "$@"
    return
  fi
  [ -f "$clone/.work-branch-hash" ] || record_init "$clone" >/dev/null
  python3 -I -B "$record_py" run --root "$root" --clone "$clone" --script "$1" \
    ${record_opts[@]+"${record_opts[@]}"} -- "$@"
}

# Runs a git merge of run in the clone (the flow merge of the maintenance: the base into the work branch, /caw-merge
# step 1), the command line given ("git merge ..."): refused first, merging nothing, when an index.json changed on
# either side since the merge base takes the merge driver of the index (.gitattributes) and the clone has none
# configured, since git would merge it as plain text with no error; a merge stopped only on the files of items of an
# index the driver merged (the same request moved two ways: developer's state wins, index-moves-in-branch BR-6, AC-5)
# completed by the product's index_merge_resolve with the message given (-m), the merge's code then 0; after a merge
# that moved HEAD (a --continue too), index.py check on the data root of each index it changed, a failure exiting 1.
# Exits with the merge's code.
run_merge() {
  local clone="$1" before after a i skip=0 rc=0 msg="" label revs=()
  shift
  for a in "${@:3}"; do
    if [ "$skip" -eq 1 ]; then skip=0; msg="$a"; continue; fi
    case "$a" in
      --abort)
        rc=0
        run_recorded "$clone" "$@" || rc=$?
        exit "$rc"
        ;;
      --message) skip=1 ;;
      --message=*) msg="${a#--message=}" ;;
      --*) ;;
      -?*)
        # A group of short flags: m takes the rest of it as its value, or the next argument when it is last.
        for ((i = 1; i < ${#a}; i++)); do
          [ "${a:i:1}" = m ] || continue
          if [ "$i" -eq $((${#a} - 1)) ]; then skip=1; else msg="${a:i+1}"; fi
          break
        done
        ;;
      *) revs+=("$a") ;;
    esac
  done
  index_lib
  if [ "${#revs[@]}" -gt 0 ]; then
    index_driver_require "$clone" "bash tests/caw-work.sh open $(clone_branch "$clone") configures a clone open already" "${revs[@]}" || exit 1
  fi
  before="$(git -C "$clone" rev-parse -q --verify HEAD || true)"
  run_recorded "$clone" "$@" || rc=$?
  if [ "$rc" -ne 0 ] && git -C "$clone" rev-parse -q --verify MERGE_HEAD >/dev/null; then
    if [ -z "$msg" ]; then
      echo "attention: the merge stopped; with -m <message> the conflicts of the files of the index are completed by the script, else resolve them by hand" >&2
    else
      label="${revs[0]:-the branch merged in}"
      label="${label#refs/remotes/}"
      label="${label#refs/heads/}"
      if index_merge_resolve "$clone" "$msg" "${label#origin/}"; then rc=0; fi
    fi
  fi
  after="$(git -C "$clone" rev-parse -q --verify HEAD || true)"
  if [ "$rc" -eq 0 ] && [ -n "$before" ] && [ "$after" != "$before" ]; then
    index_check_changed "$clone" "$root/workspace/scripts/index.py" "$before" "$after" ||
      die 1 "the index check failed after the merge (above); the merge stands: a person, never the model, fixes the index in the clone (workspace/scripts/index.py) and commits"
  fi
  exit "$rc"
}

# Prints the status line of one clone.
clone_status() {
  local clone="$1" branch note="" ahead off dirty indev base kind
  branch="$(clone_branch "$clone")" || { echo "${clone#"$root"/}  not a clone made by open"; return 0; }
  fetch_origin "$clone" || note="  (origin not fetched: as of the last fetch)"
  base="$(clone_base "$clone")"
  dirty="$(git -C "$clone" status --porcelain | grep -c . || true)"
  kind="$(git -C "$clone" config --get caw.flow 2>/dev/null || true)"
  if [ -n "$kind" ]; then
    indev=no
    git -C "$clone" merge-base --is-ancestor HEAD "refs/remotes/origin/$base" 2>/dev/null && indev=yes
    printf '%s  flow=%s tag=%s head=%s uncommitted=%s in-%s=%s%s\n' "${clone#"$root"/}" "$kind" \
      "$(git -C "$clone" config --get caw.tag 2>/dev/null | tr " " "," || echo "?")" "$(git -C "$clone" rev-parse --short HEAD)" "$dirty" \
      "$base" "$indev" "$note"
    return 0
  fi
  ahead="$(git -C "$clone" rev-list --count "refs/remotes/origin/$base..refs/heads/$branch" 2>/dev/null || echo '?')"
  off="$(off_remote "$clone" | grep -c . || true)"
  indev=no
  git -C "$clone" merge-base --is-ancestor "refs/heads/$branch" "refs/remotes/origin/$base" 2>/dev/null && indev=yes
  printf '%s  branch=%s ahead=%s not-pushed=%s uncommitted=%s in-%s=%s%s\n' "${clone#"$root"/}" "$branch" \
    "$ahead" "$off" "$dirty" "$base" "$indev" "$note"
  copies_status "$clone"
}

# Runs the product's agent-copy.py of this repository (the Docker copy of a task: up, list, destroy).
agent_copy() {
  python3 -I "$root/workspace/scripts/agent-copy.py" "$@"
}

# Prints the groups the override files of a work folder record (agent-*.compose.yaml, their name: line).
work_groups() {
  local file
  for file in "$1"/agent-*.compose.yaml; do
    [ -f "$file" ] && sed -n 's/^name: "\(agent_[0-9a-z_-]*\)"$/\1/p' "$file" | head -n 1
  done
  return 0
}

# Prints the "copy:" lines of one clone, or "Docker: not reachable" once per run (docker_down records it).
docker_down=0
copies_status() {
  local clone="$1" args group state ports out rc=0
  [ "$docker_down" -eq 0 ] || return 0
  args=(--under "$clone")
  while IFS= read -r group; do [ -z "$group" ] || args+=(--group "$group"); done < <(work_groups "$(dirname "$clone")")
  { command -v docker >/dev/null 2>&1 && [ -f "$root/workspace/scripts/agent-copy.py" ]; } || rc=3
  [ "$rc" -ne 0 ] || out="$(agent_copy list "${args[@]}" 2>/dev/null)" || rc=$?
  case "$rc" in
    0) ;;
    3) docker_down=1; echo "Docker: not reachable"; return 0 ;;
    *) echo "  copy: the groups could not be listed"; return 0 ;;
  esac
  while IFS=$'\t' read -r group state ports; do
    [ -z "$group" ] || echo "  copy: $group $state ports=$ports"
  done <<<"$out"
}

# Destroys the Docker copy groups of a work folder (its override files' groups and the agent_ projects whose compose
# folder lies in one of its clones), by label and agent_ name only. Returns non-zero when one was not destroyed.
destroy_copies() {
  local folder="$1" args=() group entry
  while IFS= read -r group; do [ -z "$group" ] || args+=("$group"); done < <(work_groups "$folder")
  for entry in "$folder"/*/; do [ -e "${entry}.git" ] && args+=(--under "${entry%/}"); done
  [ "${#args[@]}" -gt 0 ] || return 0
  { command -v docker >/dev/null 2>&1 && [ -f "$root/workspace/scripts/agent-copy.py" ]; } ||
    { echo "Docker: not reachable: no copy destroyed"; return 1; }
  agent_copy destroy "${args[@]}" 2>&1
}

# Prints the group of a work: agent_<MMDD>-<slug>.
work_group() {
  echo "agent_${1:5:2}${1:8:2}-${1:11}"
}

# Publishes one tool of the clone as a copy in its own group, with the installed workspace's configuration.
publish_tool() {
  local clone="$1" work="$2" tool="$3" dir ws custom args=() rc=0
  dir="$clone/workspace/tools/$tool"
  if [ ! -f "$dir/compose.yaml" ]; then
    echo "nothing to publish for workspace/tools/$tool: it has no compose.yaml"
    return 0
  fi
  ws="${AIWP_WORKSPACE:-$HOME/Development/ai-workspace}"
  custom="$ws/custom"
  [ ! -f "$custom/env/$tool.env" ] || args+=(--env-file "$custom/env/$tool.env")
  echo "copy: workspace/tools/$tool"
  if [ -d "$custom" ]; then
    AIWP_CUSTOM_DIR="$custom" agent_copy up "$(work_group "$work")--$tool" "$dir" "$work_root/$work/agent-$tool.compose.yaml" \
      ${args[@]+"${args[@]}"} --custom-root "$clone/workspace/custom" --allow-root "$clone" --allow-root "$custom" || rc=$?
  else
    echo "attention: $custom not found (AIWP_WORKSPACE): the copy runs without the installed configuration"
    agent_copy up "$(work_group "$work")--$tool" "$dir" "$work_root/$work/agent-$tool.compose.yaml" --allow-root "$clone" || rc=$?
  fi
  return "$rc"
}

# Builds a test installation from the clone (tests/test-install.sh) and prints where it is.
publish_install() {
  local clone="$1" work="$2" log rc=0
  log="$work_root/$work/agent-test-install.log"
  echo "test installation: from .work/clones/$work/$clone_dir (log: ${log#"$root"/})"
  if [ -n "${CAW_TEST_INSTALL:-}" ]; then
    "$CAW_TEST_INSTALL" "$clone" >"$log" 2>&1 || rc=$?
  else
    (cd "$clone" && bash tests/test-install.sh) >"$log" 2>&1 || rc=$?
  fi
  grep -E '^(test installation:|workspace:|open a session:|result:|FAIL )' "$log" | sed 's/^/  /' || true
  if [ "$rc" -eq 0 ]; then echo "published: test installation (above)"; else echo "error: the test installation failed (exit $rc): ${log#"$root"/}"; fi
  return "$rc"
}

# Succeeds when one of the paths is of the area installer of the clone's map of proofs (tests/proofs.json, asked through
# python3 -I -B tests/proofs.py areas: "<path>: <area>, <area>...", or no-proof, or unmapped, one line per path).
# Exits 1 when the map cannot be read: publish then publishes nothing.
installer_changed() {
  local clone="$1" out rc=0 line areas count=0
  shift
  [ $# -gt 0 ] || return 1
  out="$(python3 -I -B "$root/tests/proofs.py" --root "$clone" areas "$@" 2>&1)" || rc=$?
  # Exit 1 is also a path in no area (unmapped): a line per path still came; anything else is a map not read.
  if [ "$rc" -eq 0 ] || [ "$rc" -eq 1 ]; then count="$(printf '%s\n' "$out" | grep -c ': ' || true)"; fi
  [ "$count" -eq $# ] || die 1 "the map of proofs (tests/proofs.json of the clone) could not be read: ${out:-exit $rc}"
  while IFS= read -r line; do
    areas="${line##*: }"
    case ", $areas, " in *", installer, "*) return 0 ;; esac
  done <<<"$out"
  return 1
}

# publish: by what the clone changed against origin/developer, a tool copy, a test installation (a path of the area
# installer of tests/proofs.json), or nothing.
cmd_publish() {
  [ $# -eq 1 ] || die 2 "usage: publish <work>[/<clone>]"
  local clone work path install=0 tools=() tool seen=" " rc=0 paths=()
  case "$1" in --help | -h) usage; return 0 ;; esac
  clone="$(clone_path "$1")"
  work="$(basename "$(dirname "$clone")")"
  fetch_origin "$clone" || echo "attention: origin not fetched: compared with origin/developer as of the last fetch"
  while IFS= read -r path; do
    [ -n "$path" ] || continue
    paths+=("$path")
    case "$path" in
      workspace/tools/*/*.md | workspace/tools/*/docs/*) ;;
      workspace/tools/*/*)
        tool="${path#workspace/tools/}"
        tool="${tool%%/*}"
        case "$seen" in *" $tool "*) ;; *) seen+="$tool "; tools+=("$tool") ;; esac
        ;;
    esac
  done < <(
    git -C "$clone" diff --name-only refs/remotes/origin/developer --
    git -C "$clone" ls-files --others --exclude-standard
  )
  if [ "${#paths[@]}" -gt 0 ] && installer_changed "$clone" "${paths[@]}"; then install=1; fi
  if [ "${#tools[@]}" -eq 0 ] && [ "$install" -eq 0 ]; then
    echo "nothing to publish: no tool and no path of the area installer (tests/proofs.json) changed"
    return 0
  fi
  for tool in ${tools[@]+"${tools[@]}"}; do
    publish_tool "$clone" "$work" "$tool" || rc=1
  done
  [ "$install" -eq 0 ] || publish_install "$clone" "$work" || rc=1
  return "$rc"
}

# status: every work, or one, with the request it records and each clone; with no work given, the stale requests of
# maintainers/requests/doing/ last.
cmd_status() {
  local work clone rel found=0 works=()
  case "${1:-}" in --help | -h) usage; return 0 ;; esac
  if [ $# -ge 1 ]; then
    is_work_name "$1" || die 2 "usage: status [<work>]"
    works=("$work_root/$1")
  else
    works=("$work_root"/*)
  fi
  for work in "${works[@]}"; do
    [ -d "$work" ] || continue
    rel="$(work_request "${work##*/}")"
    if [ -n "$rel" ]; then
      if [ -f "$work/$clone_dir/$rel" ] || [ -f "$root/$rel" ]; then
        echo ".work/clones/${work##*/}  request=$rel"
      else
        echo ".work/clones/${work##*/}  request=$rel (missing)"
      fi
    fi
    for clone in "$work"/*/; do
      [ -e "${clone}.git" ] || continue
      found=1
      clone_status "${clone%/}"
    done
  done
  [ "$found" -eq 1 ] || echo "no clone under .work/clones/${1:-}"
  [ $# -ge 1 ] || stale_requests
}

# Deletes the work branch of a clone on origin for a start over, from this repository: only a work branch, never
# developer or main, with --force-with-lease against the sha the clone pushed last (caw.pushed, only that: a tracking
# ref a fetch moved may hold a commit pushed from elsewhere), so a commit pushed there from elsewhere is never deleted.
# Returns 1 when the branch stays.
delete_for_start_over() {
  local clone="$1" branch url remote pushed
  branch="$(clone_branch "$clone")" || { echo "refused: ${clone#"$root"/} is not a clone made by open" >&2; return 1; }
  if [[ ! "$branch" =~ $branch_re ]]; then
    echo "refused: $branch is not a work branch: never deleted" >&2
    return 1
  fi
  if is_permanent "${branch#*/}"; then echo "refused: $branch reads as a base: never deleted" >&2; return 1; fi
  url="$(git -C "$clone" remote get-url origin 2>/dev/null)" || { echo "refused: ${clone#"$root"/} has no origin" >&2; return 1; }
  remote="$(with_timeout 60 git -C "$root" ls-remote "$url" "refs/heads/$branch")" ||
    { echo "refused: origin cannot be read: $branch stays" >&2; return 1; }
  if [ -z "$remote" ]; then
    echo "not on origin: $branch"
    return 0
  fi
  # The lease is only the sha this clone pushed: its tracking ref may hold a commit another clone pushed.
  pushed="$(git -C "$clone" config --get caw.pushed || true)"
  if [ -z "$pushed" ]; then
    echo "refused: ${clone#"$root"/} records no sha it pushed (caw.pushed): $branch stays on origin, since what it holds may have been pushed from elsewhere; the owner checks it (git log origin/$branch) and deletes it by hand at the root (git push origin --delete $branch), then closes again; or the work goes on in this clone instead" >&2
    return 1
  fi
  if with_timeout 120 git -C "$root" push -q --force-with-lease="refs/heads/$branch:$pushed" "$url" ":refs/heads/$branch" 2>/dev/null; then
    echo "deleted on origin: $branch (start over)"
    return 0
  fi
  echo "refused: $branch could not be deleted on origin (a commit pushed there from elsewhere, or origin refused): it stays" >&2
  return 1
}

# What closing the work folder .work/clones/<work> would lose, the one check of close and of close_check_works (the
# close of the works of a fix at "fix done", tests/lib/flow.sh down_close_works; the product's close_losses): sets
# CLOSE_LOSSES, one "  <entry>: <what>" line each (empty when nothing would be lost: a change, a stash, a commit off the
# remote, a work branch not in origin/<its base>, a promotion clone's version commit not there, an entry that is no
# clone made by open; the effort-ladder counter, the request record and the copy files aside), and CLOSE_GONE, the
# clones whose branch is in its base and still on the remote (close deletes those remote branches). A way-down clone
# whose step its base took by a squash holds the commit of the base that took it (caw.held) for the commit the pull
# request carried (caw.heldfrom), both recorded by down from the descent tag, never by content: while its branch is
# still at that commit, the commit in the base counts as its branch there and as its commits on the remote (the step's
# branch left the remote at the squash). Read only but for the fetch of each clone's origin (--prune), so "on the
# remote" means what the remote has now.
close_losses() { # work
  local work="$1" entry name branch base held from off
  CLOSE_LOSSES=""
  CLOSE_GONE=()
  for entry in "$work_root/$work"/* "$work_root/$work"/.[!.]*; do
    [ -e "$entry" ] || continue
    name="${entry##*/}"
    case "$name" in agent-*.compose.yaml | agent-*.ports.env | agent-test-install.log | .request | attempts.json) continue ;; esac
    branch="$(clone_branch "$entry")" || { CLOSE_LOSSES+="  $name: not a clone made by open"$'\n'; continue; }
    if ! fetch_origin "$entry"; then
      CLOSE_LOSSES+="  $name: origin could not be fetched: what the remote has is unknown"$'\n'
      continue
    fi
    [ -z "$(git -C "$entry" status --porcelain)" ] || CLOSE_LOSSES+="  $name: files changed and not committed"$'\n'
    [ -z "$(git -C "$entry" stash list)" ] || CLOSE_LOSSES+="  $name: a stash"$'\n'
    base="$(clone_base "$entry")"
    if [ -n "$(git -C "$entry" config --get caw.flow 2>/dev/null)" ]; then
      # A promotion clone: its version commit is in what it promoted, and it has no branch on the remote.
      git -C "$entry" merge-base --is-ancestor HEAD "refs/remotes/origin/$base" 2>/dev/null ||
        CLOSE_LOSSES+="  $name: its version commit is not in origin/$base"$'\n'
      continue
    fi
    held="$(git -C "$entry" config --get caw.held 2>/dev/null || true)"
    from="$(git -C "$entry" config --get caw.heldfrom 2>/dev/null || true)"
    if [ -z "$held" ] || [ -z "$from" ] ||
      [ "$(git -C "$entry" rev-parse -q --verify "refs/heads/$branch" 2>/dev/null || true)" != "$from" ] ||
      ! git -C "$entry" merge-base --is-ancestor "$held" "refs/remotes/origin/$base" 2>/dev/null; then
      held=""
      from=""
    fi
    if [ -n "$held" ]; then
      off="$(git -C "$entry" rev-list HEAD --branches --not --remotes=origin "$from" 2>/dev/null || true)"
    else
      off="$(off_remote "$entry")"
    fi
    [ -z "$off" ] || CLOSE_LOSSES+="  $name: commits not on the remote"$'\n'
    if ! git -C "$entry" merge-base --is-ancestor "refs/heads/$branch" "refs/remotes/origin/$base" 2>/dev/null; then
      [ -n "$held" ] || CLOSE_LOSSES+="  $name: $branch is not in origin/$base"$'\n'
    elif git -C "$entry" rev-parse -q --verify "refs/remotes/origin/$branch" >/dev/null; then
      CLOSE_GONE+=("$entry")
    fi
  done
}

# close_check_works <work>...: close's own check (close_losses) on each work folder given, all or none, closing
# nothing (the product's _close-check): every one passes, one "close: <work>" line each, and returns 0; any would lose
# something, its "refused: closing .work/clones/<work> would lose:" line with close's lines under it, for each such
# work, and returns 1.
close_check_works() {
  local work out="" failed=0
  for work in "$@"; do
    if [ ! -d "$work_root/$work" ]; then
      failed=1
      printf 'refused: closing .work/clones/%s would lose:\n  %s: not found\n' "$work" "$work"
      continue
    fi
    close_losses "$work"
    if [ -n "$CLOSE_LOSSES" ]; then
      failed=1
      printf 'refused: closing .work/clones/%s would lose:\n%s' "$work" "$CLOSE_LOSSES"
    else
      out+="close: $work"$'\n'
    fi
  done
  [ "$failed" -eq 0 ] || return 1
  printf '%s' "$out"
}

# close: deletes a work folder when nothing in it would be lost (close_losses), and the remote branch of each clone
# once it is in its base; --discard deletes the folder anyway and leaves the remote branches, after putting the request
# the work records back to pending; --start-over deletes the remote work branches first and keeps the request in doing/.
cmd_close() {
  local work="" discard=0 start_over=0 entry branch url i problems="" gone=() branches=() urls=() rel="" request=""
  local failed=0 usage_line="usage: close <work> [--discard [--start-over]]"
  while [ $# -gt 0 ]; do
    case "$1" in
      --help | -h) usage; return 0 ;;
      --discard) discard=1 ;;
      --start-over) start_over=1 ;;
      -*) die 2 "$usage_line" ;;
      *) [ -z "$work" ] || die 2 "$usage_line"; work="$1" ;;
    esac
    shift
  done
  is_work_name "$work" || die 2 "$usage_line"
  [ "$start_over" -eq 0 ] || [ "$discard" -eq 1 ] || die 2 "--start-over goes with --discard: close <work> --discard --start-over"
  [ -d "$work_root/$work" ] || die 1 "not found: .work/clones/$work"
  if [ "$discard" -eq 0 ]; then
    close_losses "$work"
    problems="$CLOSE_LOSSES"
    gone=(${CLOSE_GONE[@]+"${CLOSE_GONE[@]}"})
    if [ -n "$problems" ]; then
      printf 'refused: closing .work/clones/%s would lose:\n%s' "$work" "$problems" >&2
      echo "commit, push or merge it first, or close with --discard to delete it anyway (the remote branch stays)" >&2
      exit 1
    fi
    # What the remote deletes need, read before the clones go: the branch and the clone's origin URL.
    for entry in ${gone[@]+"${gone[@]}"}; do
      branch="$(clone_branch "$entry")"
      url="$(git -C "$entry" remote get-url origin 2>/dev/null)" || url=""
      branches+=("$branch")
      urls+=("$url")
    done
  fi
  rel="$(work_request "$work")"
  request="${rel#"$requests"/doing/}"
  request="${request%.md}"
  if [ -n "$rel" ] && [ "$discard" -eq 1 ] && [ "$start_over" -eq 0 ]; then
    # The request goes back to to-do in the work branch before anything is deleted: a refusal keeps the work as it is.
    put_back "$work" "$request" || die 1 ".work/clones/$work was not deleted: fix what the lines above say and close again"
  fi
  if [ "$start_over" -eq 1 ]; then
    # The remote work branches go first: one that stays keeps the folder, so the close can run again.
    for entry in "$work_root/$work"/*/; do
      [ -e "${entry}.git" ] || continue
      branches+=("$(clone_branch "${entry%/}" || true)")
      delete_for_start_over "${entry%/}" || failed=1
    done
    [ "$failed" -eq 0 ] || die 1 "refused: a remote work branch of .work/clones/$work stays (above); nothing else was deleted"
  fi
  destroy_copies "$work_root/$work" || echo "attention: a Docker copy group of .work/clones/$work was not destroyed (above); the folder goes anyway"
  if ! remove_folder "$work_root/$work"; then
    echo "error: could not delete .work/clones/$work completely (above)" >&2
    find "$work_root/$work" -mindepth 1 -maxdepth 1 2>/dev/null | head -n 5 | while IFS= read -r entry; do
      echo "left: ${entry#"$root"/}" >&2
    done
    if [ "$discard" -eq 0 ]; then
      for branch in ${branches[@]+"${branches[@]}"}; do
        echo "the remote branch stays: $branch (deleted only once the folder is gone)" >&2
      done
    fi
    echo "make what is left deletable and close again (--discard once it is no longer a clone)" >&2
    exit 1
  fi
  if [ "$start_over" -eq 1 ]; then
    echo "discarded: .work/clones/$work (started over: its remote work branch is deleted)"
    [ -z "$rel" ] || echo "request: request:$request stays as developer has it, nothing committed; next: bash tests/caw-work.sh open ${branches[0]:-<type>/<slug>} --request $request"
    return 0
  fi
  if [ "$discard" -eq 1 ]; then echo "discarded: .work/clones/$work (the remote branch stays)"; else echo "closed: .work/clones/$work"; fi
  for i in ${branches[@]+"${!branches[@]}"}; do
    delete_remote_branch "${urls[$i]}" "${branches[$i]}"
  done
  if [ -n "$rel" ] && [ "$discard" -eq 0 ] && [ -f "$root/$rel" ]; then
    echo "attention: $rel is still in doing/ at the root: /caw-merge moves it to dev (bash tests/caw-work.sh merged); status lists it as stale until then"
  fi
  return 0
}

# put_back <work> <name>: close --discard puts request:<name> back to to-do as a commit of the work branch
# (index-moves-in-branch BR-4): index.py move request:<name> to-do in the work's clone, "chore(requests): put back
# <name>", checked by index.py shape --to to-do, pushed before the folder goes, so the remote branch, which stays, no
# longer holds it in doing (the in-progress view). Not in doing in the clone, or no clone: an attention: line,
# nothing moved. Returns 1 refused or not pushed (said), the clone as it was.
put_back() {
  local work="$1" name="$2" clone="$work_root/$1/$clone_dir" entry status rc=0 out paths=()
  paths=("$requests/index.json" "$requests/doing/$2.md" "$requests/to-do/$2.md")
  if ! clone_branch "$clone" >/dev/null 2>&1 || [ ! -f "$clone/workspace/scripts/index.py" ]; then
    echo "attention: .work/clones/$work has no clone with the index script: request:$name was not put back"
    return 0
  fi
  entry="$(item_entry "$clone" "request:$name")" || rc=$?
  if [ "$rc" -ne 0 ]; then
    echo "attention: request:$name is not in the index of the branch of .work/clones/$work ($entry): nothing to put back"
    return 0
  fi
  read -r _ _ status _ <<<"$entry"
  if [ "$status" != doing ]; then
    echo "attention: request:$name is in $status in the branch of .work/clones/$work, not doing: nothing to put back"
    return 0
  fi
  out="$(clone_ready "$clone" "close --discard" "${paths[@]}")"
  [ -z "$out" ] || { refuse_lines "the put back of request:$name: nothing was committed" "$out"; return 1; }
  rc=0
  out="$(cx "$clone" move "request:$name" to-do 2>&1)" || rc=$?
  if [ "$rc" -ne 0 ]; then
    clone_undo "$clone" "${paths[@]}"
    refuse_lines "the put back of request:$name: nothing was committed" "${out#refused: }"
    return 1
  fi
  clone_commit "$clone" "chore(requests): put back $name"$'\n\n'"- .work/clones/$work discarded: the request is in to-do again" \
    "request:$name --to to-do" "${paths[@]}" || {
    clone_undo "$clone" "${paths[@]}"
    echo "refused: the put back of request:$name is not that move alone (above): nothing committed" >&2
    return 1
  }
  push_branch "$clone" || { echo "refused: the put back of request:$name is committed in the clone, not pushed (above)" >&2; return 1; }
  echo "request: $requests/to-do/$name.md (to-do again, in the work branch, which stays on origin)"
  if [ "$(status_at "$clone" refs/remotes/origin/developer "$name")" = doing ]; then
    echo "attention: request:$name is in doing on origin/developer (started there before the moves went into the branches): developer keeps it in doing until a branch holding its put back enters it by /caw-merge"
  fi
}

# Deletes a work folder: makes what it holds writable for the owner first (a test installation leaves its core 555 and
# 444), never following a symlink out of it (chmod -R, -P being the default on Linux and macOS, does not follow the
# symlinks it meets; a work folder that is itself a symlink is only unlinked). Returns non-zero unless it is all gone.
remove_folder() {
  local dir="$1"
  [ -L "$dir" ] || chmod -R u+rwX "$dir" 2>/dev/null || true
  rm -rf "${dir:?}" || true
  [ ! -e "$dir" ] && [ ! -L "$dir" ]
}

# Deletes a work branch on the remote <url> of its clone, once the clone is gone, from this repository (a plain push
# --delete, never forced; only a name of a work branch, never developer, main or a tag).
delete_remote_branch() {
  local url="$1" branch="$2"
  if [[ ! "$branch" =~ $branch_re ]] || [ -z "$url" ]; then
    echo "attention: $branch was not deleted on origin: not a work branch or no origin URL; delete it by hand"
  elif with_timeout 120 git -C "$root" push -q "$url" --delete "refs/heads/$branch"; then
    # The root's tracking ref of the deleted branch goes too: a work branch leaves no ref behind (bugfix-flow BR-16).
    git -C "$root" update-ref -d "refs/remotes/origin/$branch" 2>/dev/null || true
    echo "deleted on origin: $branch (it is merged)"
  else
    echo "attention: could not delete $branch on origin; it is merged, delete it by hand"
  fi
}

# Prints why a push that is not a fast-forward of <remote ref> at <remote sha> is refused, and how to keep the change.
force_refused() {
  echo "caw-work: refused: $1 on the remote (${2:0:12}) is not in what this push sends: that is a force push, which a work clone never does (an amend or a rebase of pushed commits)." >&2
  echo "caw-work: to keep the change, commit it on top of what is pushed: git reset --soft ${2:0:12}, then git commit" >&2
}

# Pushes the recorded branch of a clone, never forced, after its own terms scan of what leaves and through the
# clone's pre-push hook; with <accept> 1 the company terms that match are accepted first (scan_leaving). Returns 0
# when it is pushed, 1 when not, with the reason or the warning and what to do on stderr.
push_branch() {
  local clone="$1" accept="${2:-0}" branch current pushed sha rc=0
  branch="$(clone_branch "$clone")" || { echo "caw-work: not a clone made by open: $clone" >&2; return 1; }
  [[ "$branch" =~ $branch_re ]] || { echo "caw-work: refused: the recorded branch $branch is not a work branch" >&2; return 1; }
  current="$(git -C "$clone" symbolic-ref -q --short HEAD)" || current=""
  if [ "$current" != "$branch" ]; then
    echo "caw-work: HEAD is not on $branch: nothing pushed" >&2
    return 1
  fi
  # git would reject a rewrite of pushed commits as non-fast-forward before the pre-push hook: say why here.
  pushed="$(git -C "$clone" rev-parse -q --verify "refs/remotes/origin/$branch" || true)"
  if [ -n "$pushed" ] && ! git -C "$clone" merge-base --is-ancestor "$pushed" HEAD; then
    force_refused "refs/heads/$branch" "$pushed"
    echo "caw-work: NOT pushed: the commit stays only in this clone" >&2
    return 1
  fi
  # The scan runs here, before git push, so a pre-push hook removed or bypassed in the clone never lets a term out;
  # the hook scans again as a second check.
  scan_leaving "$clone" origin "$(git -C "$clone" rev-parse HEAD)" "$accept" || rc=$?
  case "$rc" in
    0) ;;
    3)
      echo "caw-work: NOT pushed, waiting for the owner (a warning, not an error): the commit stays only in this clone" >&2
      return 1
      ;;
    *)
      echo "caw-work: NOT pushed: the commit stays only in this clone; fix what the lines above say, then commit again or push: bash tests/caw-work.sh push ${clone#"$work_root"/}" >&2
      return 1
      ;;
  esac
  sha="$(git -C "$clone" rev-parse HEAD)"
  if with_timeout 120 git -C "$clone" push -q origin "HEAD:refs/heads/$branch"; then
    # The lease of a start over (close --discard --start-over): the sha this clone pushed last.
    git -C "$clone" config caw.pushed "$sha"
    echo "caw-work: pushed $branch $(git -C "$clone" rev-parse --short "$sha")"
    return 0
  fi
  echo "caw-work: NOT pushed: the commit stays only in this clone. Fix what the lines above say (an amend or a rebase of commits not on the remote is fine), then commit again, or push: bash tests/caw-work.sh push ${clone#"$work_root"/}" >&2
  return 1
}

# _autopush: the post-commit, post-merge and post-rewrite hooks. Pushes the recorded branch; never fails the commit.
cmd_autopush() {
  local clone="$1" kind="${2:-}" gitdir
  # An amend fires post-commit and then post-rewrite: post-commit already pushed it.
  [ "$kind" != amend ] || return 0
  # Inside a rebase HEAD is detached and each picked commit fires post-commit: post-rewrite pushes at the end.
  git -C "$clone" symbolic-ref -q HEAD >/dev/null || return 0
  # A promotion clone pushes nothing: its publication does.
  [ -z "$(git -C "$clone" config --local --get caw.flow 2>/dev/null)" ] || return 0
  gitdir="$(git -C "$clone" rev-parse --absolute-git-dir)"
  if [ "$kind" != rebase ] && { [ -d "$gitdir/rebase-merge" ] || [ -d "$gitdir/rebase-apply" ]; }; then return 0; fi
  push_branch "$clone" || true
}

# _precommit: the pre-commit hook, the commit lock of the git flow in a session (flow_locks_apply): a commit of a work
# clone goes on its own branch (caw.branch; a rebase of it, whose HEAD is detached, included), and git-flow.py
# check-commit accepts that branch on the base the clone recorded (caw.base). A promotion clone (caw.flow) commits its
# version on its detached HEAD. Outside a session it returns at once.
cmd_precommit() {
  local clone="$1" branch base current head_name why
  flow_locks_apply || return 0
  [ -z "$(git -C "$clone" config --local --get caw.flow 2>/dev/null)" ] || return 0
  branch="$(git -C "$clone" config --local --get caw.branch)" || {
    echo "caw-work: refused: not a clone made by open: commit in a clone of bash tests/caw-work.sh open" >&2
    return 1
  }
  base="$(git -C "$clone" config --local --get caw.base || echo developer)"
  current="$(git -C "$clone" symbolic-ref -q HEAD)" || current=""
  if [ -z "$current" ]; then
    for head_name in rebase-merge/head-name rebase-apply/head-name; do
      head_name="$(git -C "$clone" rev-parse --git-path "$head_name")"
      case "$head_name" in /*) ;; *) head_name="$clone/$head_name" ;; esac
      [ ! -f "$head_name" ] || current="$(head -n 1 "$head_name")"
    done
  fi
  if [ "$current" != "refs/heads/$branch" ]; then
    current="${current#refs/heads/}"
    echo "caw-work: refused: a commit in this clone goes only on $branch, its own branch, never on ${current:-a detached HEAD}: git switch $branch; other work is another clone (bash tests/caw-work.sh open)" >&2
    return 1
  fi
  if ! why="$(flow check-commit --repo "$clone" "$branch" "$base" 2>&1 >/dev/null)"; then
    echo "caw-work: refused: ${why#refused: }" >&2
    return 1
  fi
}

# Scans what the revisions "<sha> --not <sha>..." bring for company terms: every version of a file their commits add
# or change (merges against each parent), the paths of those files (renames included: git log --no-renames lists the
# new path), their messages, and their author and committer names and e-mails. A work clone never pushes a tag
# (pre-push refuses refs/tags/*), so no tag message leaves. Prints each match; returns 0 when none, 1 on a match, 2 when
# the scan failed.
scan_commits() {
  local clone="$1" patterns="$2" line commit="" meta path mode sha seen=" " rc found=0 path_list=""
  shift 2
  while IFS= read -r line; do
    case "$line" in
      "commit "*) commit="${line#commit }"; commit="${commit%% *}"; continue ;;
      :*) ;;
      *) continue ;;
    esac
    meta="${line%%$'\t'*}"
    path="${line#*$'\t'}"
    read -r _ mode _ sha _ <<<"$meta"
    [[ "$sha" =~ $zero_re ]] && continue
    path_list+="${commit:0:12} $path"$'\n'
    [ "$mode" != 160000 ] || continue
    case "$seen" in *" $sha "*) continue ;; esac
    seen+="$sha "
    rc=0
    git -C "$clone" cat-file blob "$sha" | terms_scan "$patterns" "${commit:0:12}:$path" || rc=$?
    case "$rc" in 0) ;; 1) found=1 ;; *) return 2 ;; esac
  done < <(git -C "$clone" -c core.quotePath=false log --format='commit %H' --raw --no-abbrev --no-renames -m "$@")
  rc=0
  printf '%s' "$path_list" | terms_scan "$patterns" "path" || rc=$?
  case "$rc" in 0) ;; 1) found=1 ;; *) return 2 ;; esac
  rc=0
  git -C "$clone" log --format='%h author %an <%ae> committer %cn <%ce>' "$@" | terms_scan "$patterns" "identity" || rc=$?
  case "$rc" in 0) ;; 1) found=1 ;; *) return 2 ;; esac
  while IFS= read -r commit; do
    rc=0
    git -C "$clone" log -1 --format=%B "$commit" | terms_scan "$patterns" "${commit:0:12}:message" || rc=$?
    case "$rc" in 0) ;; 1) found=1 ;; *) return 2 ;; esac
  done < <(git -C "$clone" rev-list "$@")
  return "$found"
}

# Records the patterns <new> (one per line) as accepted for the terms list <list>, in its private file
# <list>.accepted (terms_accepted_file), created 600: only the ones not there yet, never printed. Refuses a file inside
# this repository that git does not ignore, and a path that is not a regular file. Returns 1 when it could not record.
accept_terms() {
  local list="$1" new="$2" file dir existing p count=0 why=""
  file="$(terms_accepted_file "$list")"
  if ! dir="$(cd "$(dirname "$file")" 2>/dev/null && pwd -P)"; then
    echo "caw-work: refused: the folder of the terms list cannot be read" >&2
    return 1
  fi
  file="$dir/$(basename "$file")"
  case "$file" in
    "$root"/*)
      git -C "$root" check-ignore -q -- "$file" 2>/dev/null ||
        why="the accepted terms would be written inside this repository, in a file git does not ignore (${file#"$root"/}); keep the terms list outside it (AIWP_TERMS_FILE)"
      ;;
  esac
  if [ -z "$why" ] && { [ -L "$file" ] || { [ -e "$file" ] && [ ! -f "$file" ]; }; }; then
    why="$file is not a regular file"
  fi
  if [ -z "$why" ] && [ ! -e "$file" ]; then
    (umask 077 && printf '# Company terms the owner kept after the warning of tests/caw-work.sh push --accept-terms: lines of\n# the terms list next to this file, skipped by the terms scans. Delete a line to be warned about it again.\n' >"$file") ||
      why="could not write $file"
  fi
  [ -n "$why" ] || chmod 600 "$file" || why="could not make $file private (600)"
  existing="$(terms_patterns "$file" 2>/dev/null)"
  while [ -z "$why" ] && IFS= read -r p; do
    [ -n "$p" ] || continue
    if [ -n "$existing" ] && printf '%s\n' "$existing" | grep -qxF -e "$p"; then continue; fi
    printf '%s\n' "$p" >>"$file" || why="could not write $file"
    existing+=$'\n'"$p"
    count=$((count + 1))
  done <<<"$new"
  if [ -n "$why" ]; then
    echo "caw-work: refused: $why" >&2
    return 1
  fi
  echo "caw-work: accepted by the owner: $count company term(s) of the lines above, recorded in $file (not printed); no scan reports them again" >&2
}

# Scans what pushing <sha> to <remote> sends: the commits of <sha> the remote does not have (git ls-remote, never the
# tracking refs), against the terms list less the accepted terms (terms_active). With <also> (a remote name, for a
# scratch destination: origin), the commits that remote has count as already sent too, read the same way: they were
# scanned when they left; that remote unreadable only widens the scan. With <accept> 1, the terms that match
# are recorded as accepted (accept_terms) and it may leave. Returns 0 when it may leave (no match, only accepted terms,
# no terms list: SKIP), 1 when refused (AIWP_TERMS_FILE naming no file, the remote unreadable, the scan failed, the
# accepted terms not recorded), 3 when a company term would leave: the WARNING is printed, after the matching lines.
scan_leaving() {
  local clone="$1" remote="$2" local_sha="$3" accept="${4:-0}" also="${5:-}" list patterns remote_list known=() sha rc=0
  local p matched=""
  list="$(terms_list "$root")" || {
    echo "caw-work: refused: AIWP_TERMS_FILE names no file: $AIWP_TERMS_FILE" >&2
    return 1
  }
  if [ -z "$list" ]; then
    echo "SKIP terms scan: no terms list" >&2
    return 0
  fi
  if [ -z "$(terms_patterns "$list")" ]; then
    echo "SKIP terms scan: the terms list holds no term" >&2
    return 0
  fi
  patterns="$(terms_active "$list")"
  [ -n "$patterns" ] || return 0
  remote_list="$(with_timeout 60 git -C "$clone" ls-remote "$remote" 'refs/heads/*' 2>/dev/null)" || {
    echo "caw-work: refused: the remote cannot be read to know what is already there" >&2
    return 1
  }
  if [ -n "$also" ]; then
    if sha="$(with_timeout 60 git -C "$clone" ls-remote "$also" 'refs/heads/*' 2>/dev/null)"; then
      remote_list+=$'\n'"$sha"
    else
      echo "caw-work: $also cannot be read: the terms scan covers every commit this push sends" >&2
    fi
  fi
  while read -r sha _; do
    [ -n "$sha" ] && git -C "$clone" cat-file -e "$sha^{commit}" 2>/dev/null && known+=("$sha")
  done <<<"$remote_list"
  scan_commits "$clone" "$patterns" "$local_sha" --not ${known[@]+"${known[@]}"} >&2 || rc=$?
  case "$rc" in
    0) return 0 ;;
    1) ;;
    *)
      echo "caw-work: refused: the terms scan failed" >&2
      return 1
      ;;
  esac
  if [ "$accept" -ne 1 ]; then
    echo "WARNING: a company term in what this push would send (the lines above: <commit>:<path>, <commit>:message, path or identity, then :<line>:<text>; never paste them into an issue, a commit or a pull request) — this repository is public: once pushed, anyone can read it — keep it: bash tests/caw-work.sh push ${clone#"$work_root"/} --accept-terms (the owner confirms; that term is not asked again), or rewrite the commits not on the remote without it (git commit --amend, or git reset --soft to the pushed commit and commit again)" >&2
    return 3
  fi
  # The lines of the list that matched: each pattern scanned on its own, so only a term seen above is accepted.
  while IFS= read -r p; do
    rc=0
    scan_commits "$clone" "$p" "$local_sha" --not ${known[@]+"${known[@]}"} >/dev/null 2>&1 || rc=$?
    case "$rc" in
      0) ;;
      1) matched+="$p"$'\n' ;;
      *)
        echo "caw-work: refused: the terms scan failed" >&2
        return 1
        ;;
    esac
  done <<<"$patterns"
  accept_terms "$list" "$matched"
}

# Returns 0 when <remote>, as git gives it to the pre-push hook, is a scratch destination of <clone>: an absolute path
# (never a named remote, never a URL) to a folder strictly inside the clone's own tmp/, symbolic links resolved. The
# throwaway repository of tests/test-install.sh lives there; nothing pushed there leaves the machine.
scratch_destination() {
  local clone="$1" remote="$2" top real
  case "$remote" in /*) ;; *) return 1 ;; esac
  ! git -C "$clone" remote | grep -qxF -e "$remote" || return 1
  top="$(cd -P -- "$clone" 2>/dev/null && pwd -P)" || return 1
  real="$(cd -P -- "$remote" 2>/dev/null && pwd -P)" || return 1
  case "$real" in "$top"/tmp/?*) return 0 ;; esac
  return 1
}

# _prepush: the pre-push hook. Reads every "<local ref> <local sha> <remote ref> <remote sha>" line first, then refuses
# the whole push for a protected or non-branch target or a force push, and scans what leaves for company terms. To a
# scratch destination (scratch_destination: the throwaway repository of tests/test-install.sh) any branch passes,
# developer and main included; a tag, a ref outside refs/heads/ and a force push stay refused, and the scan still runs.
cmd_prepush() {
  local clone="$1" remote="${2:-origin}" line lines=() i local_sha remote_ref remote_sha sends=0 scratch=0 locks=0
  while IFS= read -r line; do [ -z "$line" ] || lines+=("$line"); done
  ! scratch_destination "$clone" "$remote" || scratch=1
  ! flow_locks_apply || locks=1
  if [ "$locks" -eq 1 ] && [ -n "$(git -C "$clone" config --local --get caw.flow 2>/dev/null)" ] && [ "${#lines[@]}" -gt 0 ]; then
    echo "caw-work: refused: a promotion clone pushes nothing: its publication does (bash tests/caw-work.sh promote qa|main <work> <sha>)" >&2
    return 1
  fi
  for i in ${lines[@]+"${!lines[@]}"}; do
    read -r _ local_sha remote_ref remote_sha <<<"${lines[$i]}"
    # The ref locks of the git flow hold in a session only (BR-6 of git-flow); the force push and the terms scan
    # below hold always.
    if [ "$locks" -eq 1 ]; then
      case "$remote_ref" in
        refs/heads/*)
          if [ "$scratch" -eq 0 ] && is_permanent "${remote_ref#refs/heads/}"; then
            echo "caw-work: refused: a work clone never pushes ${remote_ref#refs/heads/}; /caw-merge, /caw-promote and /caw-bugfix move it" >&2
            return 1
          fi
          ;;
        refs/tags/*)
          echo "caw-work: refused: a work clone never pushes a tag ($remote_ref); tags come only from /caw-promote and /caw-bugfix" >&2
          return 1
          ;;
        *)
          echo "caw-work: refused: a work clone pushes branches only, not $remote_ref" >&2
          return 1
          ;;
      esac
    fi
    [[ "$local_sha" =~ $zero_re ]] && continue
    sends=1
    [[ "$remote_sha" =~ $zero_re ]] && continue
    if ! git -C "$clone" cat-file -e "$remote_sha^{commit}" 2>/dev/null ||
      ! git -C "$clone" merge-base --is-ancestor "$remote_sha" "$local_sha"; then
      force_refused "$remote_ref" "$remote_sha"
      return 1
    fi
  done
  [ "$sends" -eq 1 ] || return 0
  for i in ${lines[@]+"${!lines[@]}"}; do
    read -r _ local_sha _ <<<"${lines[$i]}"
    [[ "$local_sha" =~ $zero_re ]] && continue
    if [ "$scratch" -eq 1 ]; then
      scan_leaving "$clone" "$remote" "$local_sha" 0 origin || return 1
    else
      scan_leaving "$clone" "$remote" "$local_sha" || return 1
    fi
  done
  return 0
}

[ $# -ge 1 ] || { usage >&2; exit 2; }
command="$1"
shift
case "$command" in
  --help | -h | help) usage ;;
  start) die 2 "start is no longer a command: the start of a request is the first commit of its work branch: bash tests/caw-work.sh open <type>/<slug> --request <name> [--start-anyway]" ;;
  open) cmd_open "$@" ;;
  run) cmd_run "$@" ;;
  status) cmd_status "$@" ;;
  publish) cmd_publish "$@" ;;
  close) cmd_close "$@" ;;
  drop) cmd_drop "$@" ;;
  archive) cmd_archive "$@" ;;
  merged) cmd_merged "$@" ;;
  step) cmd_step "$@" ;;
  push)
    accept=0
    case "$#:${2:-}" in
      1:) ;;
      2:--accept-terms) accept=1 ;;
      *) die 2 "usage: push <work>[/<clone>] [--accept-terms]" ;;
    esac
    clone="$(clone_path "$1")"
    push_branch "$clone" "$accept"
    ;;
  _autopush)
    [ $# -ge 1 ] || die 2 "usage: _autopush <clone> [<post-rewrite kind>]"
    cmd_autopush "$@"
    ;;
  _prepush)
    [ $# -ge 1 ] || die 2 "usage: _prepush <clone> <remote>"
    cmd_prepush "$1" "${2:-origin}"
    ;;
  _precommit)
    [ $# -ge 1 ] || die 2 "usage: _precommit <clone>"
    cmd_precommit "$1"
    ;;
  promote) cmd_promote "$@" ;;
  bugfix) cmd_bugfix "$@" ;;
  down) cmd_down "$@" ;;
  regularize) cmd_regularize "$@" ;;
  migration) cmd_migration "$@" ;;
  index)
    # The in-progress view of next, eligible and status reads the tracking refs of the work branches: fetched first.
    case "${1:-}" in next | eligible | status) fetch_view ;; esac
    if [ "${1:-}" = status ]; then
      shift
      language=""
      case " $* " in
        *" --language "* | *" --language="*) ;;
        *) language="$(settings_language)" ;;
      esac
      exec python3 -I -B "$root/workspace/scripts/index.py" --root "$root/maintainers" --group-alias all=prod \
        --self-repo "$maintenance_repo" --run-command /caw-request --plan-command /caw-new-request \
        --works-source 'caw-work.sh status' --close-command 'bash tests/caw-work.sh close' status --works "$(works_json)" ${language:+--language "$language"} "$@"
    fi
    case "${1:-}" in
      move)
        for arg in "$@"; do
          if [ "$arg" = --repair ]; then
            cmd_repair "$@"
            exit 0
          fi
        done
        ;;
      repairs)
        # The repair lines name this script's command of the index, which commits the repair (cmd_repair).
        exec python3 -I -B "$root/workspace/scripts/index.py" --root "$root/maintainers" --group-alias all=prod \
          --self-repo "$maintenance_repo" --index-command "bash tests/caw-work.sh index" "$@"
        ;;
    esac
    exec python3 -I -B "$root/workspace/scripts/index.py" --root "$root/maintainers" --group-alias all=prod \
      --self-repo "$maintenance_repo" "$@"
    ;;
  *) echo "error: unknown command: $command" >&2; usage >&2; exit 2 ;;
esac
