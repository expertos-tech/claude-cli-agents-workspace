#!/usr/bin/env bash
# Work area of the workspace: every change to a project or POC is made in a local clone under .work/clones/, pushed to the
# remote at every commit, and reaches the base only through the gate.
# shellcheck source-path=SCRIPTDIR
set -euo pipefail

# Prints the command reference.
usage() {
  cat <<'USAGE'
Usage: scripts/aiwp-cmds.sh <command> [args] [--help]

Work happens in .work/clones/<work>/<clone>/: a local clone (git clone --local) of a repo of projects/ (or of the
repository of the POCs or of the tools of custom/, or of custom/ itself), on the branch of the request. Everything is
allowed inside a clone; projects/ and the core change only through the gate. <work> is <yyyy-mm-dd>-<kebab-slug>, one folder per request.

Commands:
  open <work> <repo>... [--branch <branch>] [--request <name> [--start-anyway] [--new <draft>]] [--resume]
        <repo> is a repo folder relative to projects/, at any depth (e.g. billing-api, acme/billing-web), a repo
        inside another one included (billing/billing-api, where billing/ is a repo itself); custom/pocs or
        custom/tools for the repository of a type (every POC, every tool: one folder per item, scripts/init-repo.sh);
        custom/pocs/<name> or custom/tools/<name> names the repository of its type, with the line
        "custom/<type>/<name>: a folder of the repository custom/<type> (clone custom--<type>)", and two items of one
        type open one clone (in an older workspace whose custom/<type> is no repository yet, the item's own
        repository opens, with an attention: line naming aiwp update); custom/<type> that is no repository is
        refused, naming init-repo.sh and aiwp update; or "custom" for the custom layer itself.
        For each: clones it to .work/clones/<work>/<clone>/, points the clone's origin at the real remote of the repo,
        creates the branch (default feat/<slug of work>) from the commit the git flow gives it (below), installs the
        clone's git hooks (below), copies the repo's .env and local.settings.json files (never those of a repo inside
        it), and pushes the branch. Prints "path: <clone>". An existing clone of the same repo is reused (a clone
        named by the last folder, as before 0.2.0, too). Inside a Claude Code session (CLAUDE_CODE_SESSION_ID), the
        session becomes the clone's owner (aiwp.session), new or reused: a session that resumes another one's work
        takes it over. Every clone, new or reused, gets the merge driver of the
        index in its own git config (merge.aiwp-index.driver: python3 -I -B scripts/index.py --help, "The merge
        driver"; unused where no .gitattributes names it). For a repo of projects/ it also prints its state
        (scripts/aiwp-project-state.sh): with no marker or out of date, an attention: line asks for authorization to
        run /normalize-projects; the work goes on either way.
        <clone>: the repo's path relative to projects/ with each / written as -- (billing-api -> billing-api,
        billing/billing-api -> billing--billing-api, acme/billing/billing-api -> acme--billing--billing-api);
        "custom" for custom/; custom--pocs and custom--tools for the repository of a type (custom--pocs--<name> for
        a legacy item repository). Two repos never share it while folder names are kebab-case (no --); a clone folder
        that belongs to another repo is refused, never reused.
        --branch <branch>: its type, base and start come from the git flow (python3 -I scripts/git-flow.py table),
        never from the caller: <type>/<kebab-slug> (feat/, fix/, docs/...) starts from the tip of developer of the
        remote (no developer, before the repo adopts the flow: main, with an attention: line for a repo of
        projects/; custom/, a POC or a tool with no developer yet starts from main with none); fix-qa/<slug> from the
        last version of qa, fix-main/<slug> from the last version of main (the newest tag reachable, else the tip),
        read from the remote only (a repo with no remote: its local branch): a repo whose remote lacks that branch, or
        cannot be read, is refused before any clone, and nothing is created for any repo of the call. The clone
        records the base (aiwp.base). A name the flow does not know, a slug or type that is a permanent branch
        (developer, qa, main, master), and the way-down names fix-qa-<sha>/ and fix-main-<sha>/ (created only by
        the way down of /bugfix, bugfix down) are refused, and so is a type the kind of the repo lacks
        (python3 -I scripts/git-flow.py kind <repo>: custom/, a POC and a tool have developer and main only, so a
        fix-qa/ or fix-main/ branch of one is refused; its fix is an ordinary branch into developer, then /promote
        main), before any clone. A fix-qa/ or fix-main/ clone holds only its branch
        locally; it reaches qa or main only through bugfix publish, never through the gate's merge. The clone
        records the commit it starts from (aiwp.start, the fix base). Once every clone of the call is open, a
        fix-qa/ or fix-main/ work gets its migration records (python3 -I scripts/flow-migration.py --help): its entry
        in custom/migration/index.json (target, lower branch, status open, per repo its key, project folder, fix base
        and guide) and the skeleton of its guide custom/migration/<project>/<work>.md, committed alone in custom/
        ("chore(migration): create <work>"; opened again with another repo: "add <repo>") and pushed with custom/. A
        facilitator: anything that fails there is an attention: line, and the open stands.
        --request <name>: the request the work runs (/request), asked of the index of developer of custom/ (scripts/
        index.py, bash scripts/aiwp-cmds.sh index), read in the clone of the moves (below): a name (with or without
        .md, or request:<name>), or its path custom/requests/to-do/<name>.md or custom/requests/doing/<name>.md. In
        to-do it starts; in doing it resumes (no move). Checked before any clone, refused with nothing created: a name
        the index does not have (one committed in the checkout of custom/ and not pushed: said, with "git -C custom
        push"), a request in dev, qa, main or the archive, one in to-do that may not start now (index eligible exit
        1: ready false), one in to-do held only by the person's decision (index eligible exit 3: a required
        predecessor still pending, a notWith in doing) without --start-anyway ("request:<name> starts only with the
        person's decision: <reasons>; /request asks it"), a doing/ file of the same name, a request of doing/ changed
        by hand in the checkout, a request another work records, a work that records another request. A request in
        to-do written by hand may be untracked or changed in the checkout of custom/, with its entry (index add) not
        committed: before any clone its file and requests/index.json are scanned for secrets (scripts/validate.sh
        --only secrets --path custom, the scan guard-bash runs on a commit in custom/): a secret found, or a scan
        that did not run (no Docker, a tool error: start Docker, then open again), refuses; a file ignored by git in custom/ too; so does a file developer
        changed since the checkout. Its file and its entry alone (another entry changed there stays in the checkout,
        out of the commit) are brought into the clone of the moves. After every clone is open, such a request is
        committed as it is ("chore(requests): add <name>": its file and its entry only), then index move <name>
        doing moves its file and entry, committed alone ("chore(requests): start <name>", its body naming the work,
        the branch and the repos), each checked by index shape (the start: only the rename of that file, its content
        100% equal, and in the index only that entry, only status, path, since and one history entry; the add: only
        that file added and that entry added). A commit that is not that shape is refused: nothing committed or
        pushed, custom/ is as it was. Then, for a request with a step done that records its sha, index steps-reset
        <name> --at <repo>=<clone>,... with every clone: a step done whose sha the work branch does not hold (a work
        discarded, a new branch from the base) goes back to pending, committed ("chore(requests): steps of <name>
        reset"); a refusal is said with the command, and the clones stay open. Then the commits are pushed together.
        A push refused: nothing pushed, the clones stay open, no request recorded; open again. The work records the
        request in .work/clones/<work>/.request (custom/requests/doing/<name>.md).
        --new <draft>: with --request only (else exit 2): the request is born in this work. <draft> is a file under
        .work/requests/ whose first line is its "# <title>"; <name> must not be in the index (nor a file of that name
        in to-do/ or doing/), else refused before any clone. The draft, scanned for secrets as above, is born in
        doing, never through to-do/: index add request <name> ready=true summary=<its title> and index move <name>
        doing in the clone of the moves, then one commit adds custom/requests/doing/<name>.md with its entry in doing
        ("chore(requests): add <name>", its body naming the work, the branch, the repos and the draft; index shape
        --add --to doing: its history its creation and its start alone), pushed. The draft stays where it was.
        Moves of the index of custom/: every commit of this script that moves the index of custom/ (open --request,
        close --discard, merged, drop, archive, the step records, steps-reset, the repair, the steps change) is made
        in a clone of the moves, never in the checkout of custom/: a git clone --local of custom/ in
        .work/index-moves/<unique>, with no hooks (not a work clone: only this script pushes from it, only developer,
        never forced), on developer of the remote after a fetch (the remote cannot be fetched: refused, no move made
        without it; no remote: the checkout's branch, and the commits go back into it). Its commits are pushed at
        once, a plain fast-forward; the remote moved meanwhile (a non-fast-forward): fetched, merged ("Merge
        origin/developer into developer: the moves of the index made meanwhile", the merge driver of the index), and
        pushed once more; still refused: nothing pushed, exit 1. Before that merge, an item whose entry both this run
        and the remote's new commits changed refuses it ("request:<name> was moved meanwhile by another session:
        <its status>"): nothing pushed, so two works never run the same request. The clone is removed at the end,
        refused or not. After the push, the checkout's own copy of what was pushed goes: a request file written by
        hand, untracked and byte-identical, removed; requests/index.json put back as HEAD holds it when its one
        difference was that entry (else left, and named). Then the checkout of custom/ only fast-forwards when it
        has nothing uncommitted ("checkout: custom/ fast-forwarded to <sha>"); otherwise (a file changed, staged or
        untracked, a commit the remote lacks) an "attention:" line names it, and the checkout stays as it was, HEAD
        and files. A change of another session, staged or not, or a commit of the checkout not pushed, never blocks
        a move and never leaves with one.
        --start-anyway: with --request only (else exit 2): the person decided to start a request of to-do held only
        by its order or its concurrency (index eligible exit 3; /request asks, never the model): index move <name>
        doing --start-anyway records the reasons in its history entry (accepted), and the start commit gets one more
        body line "- started by the person's decision, out of: <reasons>". A refusal of index eligible (exit 1) still
        refuses; a request in doing resumes, the option changing nothing.
        --resume: a branch that already exists on the remote is checked out from it (the work goes on there), instead
        of being refused; a repo where it does not exist starts from the base, with an attention: line. A request
        in doing opened under another <work> than the one its start commit names gets an attention: line: its
        Docker copy (the group and ports of up) follows the work's name, so open that one to keep it.
  run <work>/<clone> [--level 1|2|3|4|production] [--class <class>] -- <command>...
        Runs the command with the clone as the current folder, through the execution record of the work branch
        (scripts/run-record.py run): its output and its exit code as they are, its output also in
        .work/logs/<id>/<first word>/<nnn>-<step>.log and its step (the command, its test level, start, duration,
        result, the commit it ran on and, on a fail, its failure signature and class) in
        .work/logs/<id>/request-steps.json; a clone with no identity gets one first. --level (1, 2, 3, 4 or production:
        the test level of rules/quality.md "Test levels"; none: no test) and --class (code, environment, infrastructure,
        unstable-test: the class of the failure it runs again for) go to run-record.py as they are, which refuses a
        value off its list with 2. python3 -I -B scripts/run-record.py footer --root . --work .work/clones/<work>
        prints the footer of the skills from it (the tests, subagents and scripts, with their times). Refuses a path outside .work/clones/.
  status [<work>]
        Per work that records a request: ".work/clones/<work>  request=custom/requests/doing/<name>" (with "(missing)"
        when that file is not there). Per clone: branch, base, commits ahead of the base, commits not on the remote,
        files changed not committed, and owner=<session id> (the Claude Code session whose open made the clone or
        opened it again, the one the Stop hook asks for its push; none: opened from a terminal or before the owner was
        recorded); then one "copy:" line per Docker group of the clone (its agent_ group, by the
        compose folder label or its override file): state, host ports and networks=<service>:edge|internal. Docker
        not reachable: one line "Docker: not reachable", same exit code. Then, when the clone has a playground (below),
        "playground: <work>/<clone> running|partial|stopped ports=<service>:<port>,...". Without <work>, last: the
        playgrounds of final stacks, then one "stale: custom/requests/doing/<name>" line per file of
        custom/requests/doing/ that no work of .work/clones/ records.
  push <work>/<clone>
        Pushes the branch now (what a failed automatic push left behind), with the pre-push checks.
  close <work> [--discard [--start-over]]
        Deletes .work/clones/<work>/ when every clone has nothing uncommitted, nothing off the remote, and its branch in the
        base of its source repo (a way-down clone of a fix whose step the base took by a squash: the commit of the base
        that holds it, aiwp.held, which bugfix down records from the descent tag), and the folder holds nothing else
        but the work's own files (gate-*.md, .gate-*, .request, attempts.json, agent-*.compose.yaml,
        agent-*.ports.env). Otherwise lists what would be lost and exits 1; --discard deletes anyway (the remote branches stay). Before the folder goes, the Docker copy groups of every
        clone of the work are destroyed (below), and its playgrounds are stopped and deleted (.work/playgrounds/<work>/); a
        refused close destroys nothing.
        The request the work records (open --request): with --discard it goes back to to-do (index move <name>
        to-do: its file to custom/requests/to-do/, its entry), committed alone ("chore(requests): put back <name>")
        with the shape open's start commit has, checked the same way (index shape), in the clone of the moves and
        pushed (open, "Moves of the index of custom/"), before the folder goes: a refused push deletes nothing.
        --start-over (with --discard: start the request again): the work branch of each clone is first deleted on its
        remote (never developer, main or master; with the lease of the sha the clone pushed last, so a commit pushed
        from elsewhere stays and the close is refused), then the folder goes; the request stays in doing/, and when it
        has a "## Stopped" section the line "Discarded on <yyyy-mm-dd>: started over." is appended, committed and
        pushed. Then open the new clone with the same --branch and --request. Refused, with nothing deleted: (--discard)
        a file of the same name in to-do/ on developer of custom/, or an entry not in doing there. A branch that
        cannot be deleted refuses the close (exit 1); the branches already deleted stay deleted.
  up <work>/<clone> [-- <docker compose options>...]
        Publishes the task's copy to the local Docker, never over the final stack: compose project agent_<MMDD>-<slug>
        (the date and slug of <work>: 2026-11-18-add-export -> agent_1118-add-export); when another clone of the same
        work already owns that group, agent_<MMDD>-<slug>--<clone> (a work slug never holds --, so it never collides
        with the group of another work). The compose files of the clone never change: an
        override file outside the clone, .work/clones/<work>/agent-<clone>.compose.yaml (never committed), gives every
        built service the group's own image (<group>-<service>), drops a fixed container_name and a fixed network or
        volume name (compose !reset), and moves every published port to a random free host port in 61000-65535 (on
        Linux free in /proc/net, in docker ps and by a bind test; elsewhere by docker ps and the bind test); the port
        of the last up is kept while it is free (its ports file; that file gone with a work folder made again by open
        --resume, the ports the group's own containers publish), so the copy of one step of a request is updated in
        place by the next one, the same group and ports. The compose files are checked against an allowlist first. What
        would undo the copy's isolation is refused, named, and nothing starts: Docker Engine older than 28; a
        top-level key other than services, networks, volumes, secrets, configs, name and x-*; a build with network,
        ssh, secrets, additional_contexts or entitlements, or a context or Dockerfile outside the clone; an env_file,
        a bind, or a secret or config file outside the clone (links followed) or of a container runtime socket; a
        volume the files do not declare, or one with driver_opts or a driver other than local; volumes_from a
        container outside the files; a network that is external, not a bridge or with driver_opts; network_mode
        other than service:<x> of the same files; a log driver other than json-file, local or none. What only
        polices the person's own services is a warning, and the copy starts: a service key off the list of
        scripts/agent-copy.py (SERVICE_KEYS: privileged, cap_add, devices, volumes_from, sysctls...); security_opt
        other than no-new-privileges; pid, ipc, uts or cgroup other than service:<x> of the same files (ipc private
        or shareable and cgroup private are no warning); deploy other than resources, replicas, restart_policy,
        update_config, or reserved devices; an extra host on host-gateway. One line per such service,
        "WARNING: service <s> sets <settings>, off the safe list of a copy — <why> — <what to do>": guard-bash
        auto-allows a command in a copy's container only when docker inspect shows it cannot reach the host, so exec
        there may fall back to the permission mode. Every network of
        the copy is internal (internal: true, and driver_opts com.docker.network.bridge.gateway_mode_ipv4 and _ipv6
        set to isolated, so not even its gateway, the host, answers); a service that publishes a port also joins
        <group>_edge (compose key agent-edge, labeled com.docker.compose.project=<group> like the others), the copy's
        only network that is not internal, so its port answers on the host; service names and aliases keep resolving.
        Prints "network: <service> edge", "internal" or "shares <service>" per service. Then docker compose up -d
        --build in the group. Prints "port: <service> <port>/<protocol> -> <host port> http://localhost:<host port>
        <variable>" per port. The
        variables AGENT_GROUP and AGENT_PORT_<SERVICE>_<PORT> (_UDP for udp; service upper-case, other characters
        as _) reach the compose files (interpolation) and every service's environment, and are kept in
        .work/clones/<work>/agent-<clone>.ports.env. No rollback tag for a copy. <repo> is refused: the final stack of
        projects/<repo> changes only by deploy (/docker-deploy).
        Docker network check (also deploy and rollback): before anything starts, scripts/docker-network.py guard
        (--point up, deploy or rollback); while a Docker network or address pool collides with a network of this
        machine, nothing is created, box C is printed (option 2: run without Docker, a playground, for up and deploy;
        do not publish now for rollback) and the exit code is 3. After the compose up of up, deploy and rollback the
        check runs again for the group: a network of it that collides takes it down at once (up: agent-copy.py
        destroy of the group; deploy and rollback: docker compose down, never -v), box C, exit 3.
  down <work>/<clone>
        Stops the copy: docker compose down of its group; containers and networks go, volumes and images stay.
  deploy <repo> [developer|main] [-- <docker compose options>...]
        Updates the final stack of projects/<repo> (only on the person's order, /docker-deploy): the compose project
        its own files give (their name:, else the folder name), never an agent_ group. developer (default): from
        projects/<repo>, which must be on developer with no change. main: from a fresh checkout of main (the remote's
        main when it can be fetched, else the local one) in .work/deploy/<clone name>-main/, with the repo's .env and
        local.settings.json files and -p forced to the final stack's name; the compose files are those compose would
        read there (-f given, else COMPOSE_FILE of the environment, of --env-file or of the repo's .env, else the
        default names). Every relative bind, secret file and config file, as the compose files write it (in the
        checkout, or above it through .., at any depth), is taken from the same relative path of projects/<repo>
        instead (an override next to the checkout; each mount whole, only its source changed), so the stack keeps the
        data developer uses; one that leads outside the workspace (or its projects/) is refused. When main
        or projects/<repo> tracks a file under such a path, every file there (tracked by main, or by projects/<repo>,
        or not ignored there) must be the same on both sides, else the deploy is refused, nothing deployed. The
        checkout is removed afterwards, and never while a container binds a path in it (then the deploy is refused
        before anything changes). Before the build, tags each image of the stack's
        containers as <name>:rollback-latest and <name>:rollback-<yyyymmdd-hhmmss>, keeping the last 3 (an image with
        no container: its newest published tag); then docker compose up -d --build (never down -v, never a volume
        removed); then tags each image as <name>:published-<yyyymmdd-hhmmss>-<sha>.
  rollback <repo> [-- <docker compose options>...]
        Points each image of the final stack back to its rollback-latest tag and runs docker compose up -d --no-build.
        Volumes are never touched. A clone is refused: a copy has no rollback tags (run up again).
  playground <work>/<clone> | <repo> [-- <docker compose options>...]
        Runs the project without Docker (box C, option 2, while the Docker network check fails), with
        scripts/playground.py: the app directly on this machine, on a free port of 127.0.0.1, in a temporary folder:
        .work/playgrounds/<work>/<clone>/ for a task's copy (from the clone), .work/playgrounds/final/<clone name>/ for the
        final stack of projects/<repo> (from projects/<repo> as it is checked out, never changed: the build context is
        copied into the folder). Its runtimes (Node.js, Python, Go, the Temurin JDK, Maven) and services (PostgreSQL;
        MariaDB on Linux; MongoDB on Ubuntu, Debian and macOS) are portable versions downloaded into that folder from
        their official sources over https and verified against their published checksums; dependencies are installed
        there too; nothing is installed on the machine. It starts what it can and names each service with no portable
        version, left out (mysql, redis...). The app loses Docker's isolation: it sees the machine's network.
        Prints "started: <service> <runtime> <address>", "left out: ...", "failed: ..." (python3 -I
        scripts/playground.py --help). Exit 0, or 1 when a service failed (the rest keeps running). Running it again
        restarts it.
  playground --stop <target> | --destroy <target> | --status [<target>]
        --stop stops its processes (the folder and its logs stay); --destroy stops it and deletes the folder (close
        and the gate's merge do it for a copy); --status: "playground: <target> running|partial|stopped
        ports=<service>:<port>,...", with each address and what was left out for one target.
  merged <work>/<clone> [--request <name>]
        /merge, step 8, after phase 2 of the gate merged the clone: records the request's delivery in custom/, in
        the clone of the moves (open, "Moves of the index of custom/"). The
        request is the one the work records (open --request), else --request (one in to-do that never went through
        doing). Its Execution block is written in its file first, where it is. index move <name> dev (from doing or
        to-do; already in dev, the request of several repos, it stays) and index set <name> repos=, the clone's
        repo (its path relative to projects/, or custom, custom/pocs, custom/tools) with the sha
        phase 1 judged (.work/clones/<work>/.gate-<clone>, kept as .gate-<clone>.merged by a passed phase 2), replacing an older sha of that repo; then one commit of
        custom/ ("chore(requests): merged <name> into <base>", its body naming the repo, the sha and the work)
        holding the file with its Execution block (written in the checkout, brought into the clone of the moves),
        the move and the entry, made and checked as open's (index shape --to dev --set repos --edited: that file
        and that entry only, besides status, path, since and history only repos), and pushed. A changed request
        file is scanned for secrets first, as open's. An entry not committed yet (a request written by /merge
        itself) is committed first as open's add. Already in dev or beyond on developer of custom/ by another work
        (no merged commit of it there names this work): "request:<name> was delivered by the other work", nothing
        committed, exit 0. Refused, nothing changed: a request with more than one step and a step not done
        (checked first, naming the next step: index.py steps-left), no phase 1 record, the sha not in <base> of
        the source repo yet (phase 2 first), a fix-qa/ or fix-main/ clone or a way down (/bugfix), a request in qa
        or main this work delivered, one in the archive. Run again, it says "already".
  index <command> [args]
        The index of the requests and plans of custom/ (requests/, plans/, archive/, one index.json each):
        python3 -I -B scripts/index.py --root custom <command> [args], adding nothing (list, show, find, next, add,
        set, move, drop, archive, progress, eligible, steps-left, history, check, shape, repairs, steps-reset:
        python3 -I -B scripts/index.py --help),
        but to status, the views of /new-request --status: --run-command /request, --plan-command /new-request,
        --works-source 'aiwp-cmds.sh status', --works, the works of .work/clones/ that record a request, with their
        clones, as status reads them, and the session of each request and whether it runs (scripts/session-rename.py
        works), and --language, the "language" of the workspace's .claude/settings.local.json
        (none: English labels; a --language of the call wins); and to set <name> --step <id> <field>=<value>..., a step record of /request (status, effort), which
        is committed at once in the clone of the moves and pushed (open, "Moves of the index of custom/";
        "chore(requests): step <id> of <name>"), checked by index.py shape --step (only that step's fields and their
        history entries), so no step record is left uncommitted to hold up a /merge of another session, and another
        session's change not committed in requests/index.json stays as it is; prints "committed in custom/: <sha>
        <title>". custom/ with no commit: written on disk only, as before. status, next and eligible fetch custom/
        first (quietly, within 30 s; no network: one attention: line, and the view of the refs held). A step record of a request with several
        steps gives base= when its step goes to doing, and sha= with the section "## Stopped — <step id> —
        <yyyy-mm-dd>" of the request's file when it goes to done (index.py --help, set).
        Committed at once in the clone of the moves and pushed the same way, each checked by index.py shape: steps-reset <name> --at
        <repo>=<path>,... ("chore(requests): steps of <name> reset", shape --reset: the steps done whose sha the
        work branch lacks back to pending; from HEAD, as a step record; nothing to reset: nothing committed); move
        <name> doing --repair --reason <text> ("chore(requests): repair <name>", shape --to doing --repair: a request
        of dev with a step not done back to doing, the rename of its file and its move, as open's start); set <name>
        steps=<json> on a request in doing ("chore(requests): steps of <name>", shape --steps: its entry and its file,
        whose "### stepN:" headings are edited first in the checkout, brought into the clone of the moves and
        scanned for secrets when changed). repairs lists the requests of dev with a step not done and the repair to
        run for each, read only.
        Exit codes are its own. It writes files only; open --request, close --discard, merged, drop, archive, the
        step records, steps-reset, the repair and the steps change of a request in doing commit and push custom/,
        each from the clone of the moves.
  step start <work> [--request <name>]
  step done <work> [--request <name>] [--at <repo>=<sha>,...]
  step range <work>/<clone> [--request <name>] [--json]
        A step of a request with more than one step (/request; the request: --request, else the one the work
        records). Each clone must be on its branch with nothing uncommitted and nothing off its remote (what its hook
        left unpushed is pushed first), else refused, nothing recorded. One step or none: refused (the request runs as
        one wave, rules/git.md "Waves"); every step done: refused (/merge takes it).
        start: the current step (the one doing, else the first one not done) starts from the current base of each
        clone: fetched from the remote and, when the work branch does not hold it, merged into it (git merge --no-ff,
        "Merge origin/<base> into <branch>", pushed by the clone's hook; "merged: <clone>: ..."; nothing new: "up to
        date: <clone>: <base> has nothing new", no merge commit); then index set <name> --step <id> status=doing
        base=<HEAD of each clone>, a step record committed and pushed in custom/ (index set above). A conflict in any
        clone: "conflict: <clone>: <files>", the merge left there to resolve, nothing recorded, exit 3; the conflict
        resolved and committed (git commit --no-edit), step start again records the base. A step already doing with
        its base: "already: ...", nothing done.
        done: the step doing (with its base) is done: index set <name> --step <id> status=done sha=<each clone's HEAD,
        or the commit --at gives, an ancestor of HEAD: the one the step's review approved>, a step record; index.py
        refuses it while the request's file has no "## Stopped — <step id> — <yyyy-mm-dd>" section committed.
        range: what the review of the step closing covers in that clone, after a fetch of its base: python3 -I -B
        scripts/step-range.py --clone <clone> --base origin/<base> --request-json (the request's entry) --repo <repo>
        (its --help): from the sha of the step done last when the work branch holds it, else <base>...HEAD; each
        commit to review, each merge whose resolution is reviewed, each merge of what the base brought skipped.
        Read only.
  drop <name> [--reason <text>] [--by <name>]
        Drops a request in to-do or a plan in planning (/request --drop, /draft-prompt --drop), asking nothing: index
        drop moves its file and entry to custom/archive/dropped/, committed alone in the clone of the moves (open,
        "Moves of the index of custom/"; custom/ fetched first) ("chore(requests):
        drop <name>", "chore(plans): ..." for a plan: the move and the status only); then, with --reason or --by,
        index set <name> reason= by= records them and moves every after and notWith reference to it to the substitute,
        and the archive's README.md is written when it is missing, in a second commit right after ("chore(requests):
        record the drop of <name>"); then both are pushed at once (refused: nothing pushed, exit 1). Refused with the
        reason, nothing changed: a request a work of .work/clones/ records (its clone open: close <work> --discard
        first), a request in doing, dev, qa or main (on developer of custom/ or on a work branch of its remote), a
        plan promoted (/archive takes it). A change not committed in the checkout blocks nothing.
  archive [--plans|--requests] [--days <n>]
        The requests in main and the plans promoted for more than <n> days (default 7; --plans or --requests: only
        those) go to custom/archive/requests/ and plans/ (index archive), each listed ("archived: <kind>:<name>
        <path>"), with the archive's README.md when it is missing, in one commit ("chore(archive): archive <n>
        requests and <m> plans") of the clone of the moves (open, "Moves of the index of custom/"), pushed (refused:
        nothing pushed, exit 1). Nothing old enough: "nothing to archive: nothing committed". A change not committed
        in the checkout blocks nothing.
  custom-main [--refresh]
        The read-only copy of main of custom/ the person's container stacks start from, so a stack never runs what
        was not promoted (the checkout of custom/ stays on developer): .work/custom-main/, made again when missing or
        at another commit than main of custom/, always with --refresh; /promote main custom and aiwp update make it
        again. Prints "path: .work/custom-main" and "main: <sha>". A stack runs its compose files from
        .work/custom-main/my-dockers/<stack>/, with its filled .env and its data folder from the checkout,
        custom/my-dockers/<stack>/.env and custom/my-dockers/<stack>/data/: bash scripts/custom-repos.sh main-copy
        --help.
  gate, apply, developer, checkpoint, bring, bring-branch
        The only ways into projects/ besides promote, bugfix and qa: scripts/aiwp-gate.sh --help. gate merges a clone
        into the permanent branch its type gives (developer; qa or main for a way down of /bugfix); a fix-qa/ or
        fix-main/ clone enters qa or main only through bugfix publish.
  promote qa --plan [<project>...] | promote qa <project>... [--test <repo>=<command>]... [--untested <repo>]...
        [--major <repo>]...
        The promotion of developer to qa (/promote qa): the plan, read only, then the version commit, the build and
        unit tests, qa moved by a fast-forward and the candidate tag, on one commit per repo, under the person's
        /promote: scripts/aiwp-flow.sh --help.
  promote main --plan [<project>...] | promote main <project>... [--rc <repo>=<tag>]... [--test <repo>=<command>]...
        [--untested <repo>]... [--lock <repo>=<command>]...
        The production of the homologated candidates of qa (/promote main): the plan, then the version commit with
        the final version and the dependencies made final, the full suites (proportional, consolidated), main by a
        fast-forward (a protected main: a pull request) and the final tag, then the cycle close of qa and developer:
        scripts/aiwp-flow.sh --help.
  promote main [--plan] <target>... [--major <target>]...
        <target>: custom, custom/pocs, custom/tools (the kind custom of the flow, no qa; custom/<type>/<name> names
        its type): from the tip of developer straight to main, the version commit with the final version of its
        CHANGELOG.md (a type repository: of each item changed since its last tag, each tagged <item>/vX.Y.Z), main and
        developer moved and the final tags in one atomic push, no candidate: scripts/aiwp-flow.sh --help.
  bugfix plan <work> | bugfix publish <work> [--test <repo>=<command>]... [--untested <repo>]... | bugfix down <work>
  | bugfix analyze <work> | bugfix regularize <repo> <upper> <lower>
        The fix of qa or main of the fix-qa/ or fix-main/ clones of a work (opened under /bugfix qa|main), under the
        person's /bugfix --merge, after their gate's phase 1 and one review of all of them: the version commit (the
        next patch: X.Y.(Z+1)-rc.1 on qa, X.Y.(Z+1) on main), its build, the destination moved by a fast-forward with its tag, in dependency order; then its way down (main ->
        qa -> developer, qa -> developer), one way-down clone per step, qa getting a new candidate and developer its
        descent tag down/<tag>, no review on the way; at "fix done" the works of the fix to close, "close: <work>"
        (close's own check, read only: _close-check); analyze writes the package of the next step (read only);
        regularize ends a way down made by hand: bash scripts/aiwp-cmds.sh bugfix --help.
  bugfix migration <work> create|suggest|record|outcome|status|check|show|corrections [args]
        The migration records of the fix of a work (custom/migration/): how each correction applies to the branch
        below, and what each step of the way down did: bash scripts/aiwp-cmds.sh bugfix --help.
  qa <repo> [--at <revision>] [--create]
        The adoption of the git flow by projects/<repo> (/normalize-projects, migrations/0.2.0.md): read only, where
        qa lands on the remote (the code published in QA, found by reading only, else the tip of main) and the way
        down it leaves pending; --create, after the person confirmed, creates qa there (never moved once there; main
        never moves) and records that way down for /bugfix: bash scripts/aiwp-cmds.sh qa --help.

Git hooks of a clone (written by open; never part of any repo):
  post-commit, post-rewrite, post-merge
                             push the branch: git push --force-with-lease=<branch>:<sha pushed last> origin
                             HEAD:refs/heads/<branch>. Only the branch open created; never a permanent branch.
  pre-commit                 inside a Claude Code session (the flow locks, below): the commit is on the branch open
                             created (a rebase of it included) and that branch's base is the one the clone recorded
                             (git-flow.py check-commit); a commit on another branch, a detached HEAD or a permanent
                             branch is refused.
  pre-push                   reads every ref line first. Inside a Claude Code session (the flow locks): refuses, before
                             any scan, every ref but the clone's own branch (refs/heads/<branch>, its deletion
                             included): a permanent branch, a tag, another branch or any other ref. A permanent branch
                             or a tag is refused whatever the clone's configuration names as its own branch, read
                             from the clone's configuration file only and always a work branch of the flow. Always:
                             for each pushed sha, takes the commits the remote does not have (git ls-remote) and
                             refuses one that adds or renames to .env or local.settings.json (merges included) and a
                             secret found by gitleaks. Docker down or the remote unreadable: the push is refused, the
                             commit stays in the clone.
  The flow locks hold for a command run inside a Claude Code session, a ! command the person types included:
  CLAUDECODE set, or Claude Code among the processes above it (python3 -I scripts/git-flow.py session; when that test
  cannot tell, they hold); outside one they are skipped, and the scans still run. Nothing releases them inside a
  session: an exceptional operation runs from a terminal outside Claude Code.

Internal: _autopush <clone>, _precommit <clone>, _prepush <clone> <remote> (refs on stdin), _scan-range <clone> <sha>
<base ref> (the gate's check of every commit that enters the base), _state-note <repo> (the state lines of open and the gate, a way
down pending included; never fails), _custom-tag-note custom/<pocs|tools>/<name> (the versions with no tag of a
legacy item repository, in open and the gate; never fails), _stop-check (Claude Code Stop hook JSON on stdin; blocks
the end of a reply once while a clone the session owns has a commit, on a branch or a detached HEAD, not on the remote; a clone
with no owner only warns, one of another session is skipped), _destroy-copies
<work>[/<clone>] (destroys the copy groups and the playgrounds of a work or of one clone; the gate runs it after a
merge), _close-check <work>... (read only, close's own check of each work, all or none: "close: <work>" per work and
exit 0, or close's lines of what each would lose and exit 1; bugfix down runs it on the works of a fix at "fix done",
and the session then closes each with close <work>).

Docker copy groups: a group is destroyed (containers, networks, volumes, then the images it built) only by its label
com.docker.compose.project=<name> and only when the name matches ^agent_[0-9]{4}-[a-z0-9][a-z0-9-]*$; any other name
is refused, even when named. The groups of a clone: the names in its override file and the agent_ projects whose
compose folder label lies in the clone. The work is in scripts/agent-copy.py.

Environment: AIWP_SECRETS_CMD replaces the gitleaks run (tests); it gets the repo and the range as arguments.
AIWP_DOCKER and AIWP_VALIDATE replace docker and scripts/validate.sh in the scan of a request open commits (tests).
AIWP_CUSTOM_DIR (as in run-tools.sh): binds under custom/ of the workspace are read from that folder instead.
Exit: 0 ok; 1 refused or failed; 2 usage error; 3 blocked by the Docker network check (up, deploy, rollback: box C).
USAGE
}

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
work_root="$root/.work/clones"
work_re='^[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9]+(-[a-z0-9]+)*$'
# The permanent branches of scripts/git-flow.json, kept here as a floor for the pushes and deletions of this script,
# which must hold even when python cannot run; every flow decision asks scripts/git-flow.py.
protected_re='^(developer|qa|main|master)$'
custom_root="$root/custom"
# The checkout of custom/. While an operation moves its index, custom_root is a clone of it (custom_txn_open): the
# checkout gets no commit of the index.
custom_checkout="$root/custom"
# The name of a request file of custom/requests/: one file, no subfolder.
request_re='^[A-Za-z0-9][A-Za-z0-9._-]*$'

# Prints an error and exits with the given code.
die() {
  local code="$1"
  shift
  echo "error: $*" >&2
  exit "$code"
}

# Runs scripts/git-flow.py, the one source of the flow's decisions (types, bases, starts, locks).
flow() {
  python3 -I "$root/scripts/git-flow.py" "$@"
}

# Returns 0 when the flow locks of the clone hooks hold: the command comes from a Claude Code session, or that cannot
# be told. From a session: CLAUDECODE set, or Claude Code among the processes above the hook (python3 -I
# scripts/git-flow.py session, the one test the facade shares), so a process the session starts with CLAUDECODE
# removed is still one; only its "no session" (exit 1) skips the locks, any other answer keeps them. Outside a session
# the hooks skip the locks (BR-6), and the scans still run. A ! command the person types inside a session also comes
# from it (tested in a pty on Claude Code 2.1.337) and is held the same: nothing releases the locks inside a session;
# an exceptional operation runs from a terminal outside Claude Code.
flow_locks_apply() {
  local rc=0
  [ -z "${CLAUDECODE:-}" ] || return 0
  flow session >/dev/null 2>&1 || rc=$?
  [ "$rc" -ne 1 ]
}

# Prints the physical path of a folder, or fails.
physical() {
  (cd "$1" 2>/dev/null && pwd -P)
}

# Resolves <work>/<clone> to the clone's physical path under .work/clones/, or exits 1.
clone_path() {
  local given="$1" path
  case "$given" in
    /*) path="$given" ;;
    .work/clones/*) path="$root/$given" ;;
    *) path="$work_root/$given" ;;
  esac
  path="$(physical "$path")" || die 1 "not found: $given"
  case "$path/" in
    "$work_root"/*/*/) ;;
    *) die 1 "refused: $given is not a clone under .work/clones/<work>/" ;;
  esac
  [ "$(git -C "$path" rev-parse --show-toplevel 2>/dev/null)" = "$path" ] || die 1 "not a clone: $given"
  echo "$path"
}

# Prints the source repo folder of a repo argument (relative to projects/; "custom"; custom/pocs or custom/tools, the
# repository of a type; or custom/<pocs|tools>/<name>, an item: the repository of its type, else, in an older workspace,
# the item's own repository), or exits 1.
source_repo() {
  local repo="${1%/}" src kind
  if [ "$repo" = custom ]; then
    src="$root/custom"
  elif [[ "$repo" =~ ^custom/(pocs|tools)$ ]]; then
    src="$root/$repo"
    kind="${repo#custom/}"
    type_repo_at "$src" ||
      die 1 "$repo is not a repository yet: bash scripts/init-repo.sh --type ${kind%s} --name <name> makes it with its first item (rules/rules.md \"Custom layer\"), and aiwp update brings an older workspace's POCs and tools into it"
  elif [[ "$repo" =~ ^custom/(pocs|tools)/[A-Za-z0-9][A-Za-z0-9._-]*$ ]]; then
    if type_repo_at "$root/${repo%/*}"; then
      src="$root/${repo%/*}"
    else
      src="$root/$repo"
      [ -d "$src" ] || die 1 "not found: $repo"
      kind="${repo#custom/}"
      kind="${kind%%/*}"
      [ -e "$src/.git" ] || die 1 "${repo%/*} is not a repository yet: bash scripts/init-repo.sh --type ${kind%s} --name ${repo##*/} makes it with its first item, and aiwp update brings an older workspace's POCs and tools into it"
    fi
  else
    case "$repo" in /* | *..* | '') die 2 "<repo> is a folder relative to projects/: $1" ;; esac
    src="$root/projects/$repo"
  fi
  src="$(physical "$src")" || die 1 "repo not found: $1"
  [ "$src" != "$root/projects" ] || die 2 "<repo> is a folder relative to projects/: $1"
  [ "$(git -C "$src" rev-parse --show-toplevel 2>/dev/null)" = "$src" ] || die 1 "not the root of a git repo: $1"
  echo "$src"
}

# Succeeds when the folder is the root of a git repository of its own (custom/pocs, custom/tools: a type repository).
type_repo_at() {
  [ -e "$1/.git" ] && [ "$(git -C "$1" rev-parse --show-toplevel 2>/dev/null)" = "$(physical "$1")" ]
}

# Prints the folder name of the clone of a source repo in .work/clones/<work>/: "custom" for custom/; for the repository
# of a type, or a legacy item repository of an older workspace, its path with each / written as -- (custom/pocs ->
# custom--pocs, custom/pocs/cache-test -> custom--pocs--cache-test); for a repo of projects/, its path relative to
# projects/ the same way (billing/billing-api -> billing--billing-api).
clone_name() {
  local repo="${1%/}" src="$2" rel
  if [ "$repo" = custom ]; then
    echo custom
    return 0
  fi
  case "$repo" in
    custom/*)
      rel="${src#"$root"/}"
      printf '%s\n' "${rel//\//--}"
      return 0
      ;;
  esac
  case "$src/" in
    "$root/projects/"*) rel="${src#"$root"/projects/}" ;;
    *)
      # A link of projects/ to a folder elsewhere: the path given, without ./ and empty segments.
      rel="/$repo/"
      while [[ "$rel" == *//* || "$rel" == */./* ]]; do
        rel="${rel//\/\//\/}"
        rel="${rel//\/.\//\/}"
      done
      rel="${rel#/}"
      rel="${rel%/}"
      ;;
  esac
  printf '%s\n' "${rel//\//--}"
}

# Writes the git hooks of a clone, which call this script by its absolute path, and configures the merge driver of the
# index there. The $(...) in the hook text is meant for the hook, not for this script: SC2016 does not apply.
# shellcheck disable=SC2016
write_hooks() {
  local clone="$1" hooks script="$root/scripts/aiwp-cmds.sh"
  [ -r "$root/scripts/lib/flow-hooks.sh" ] || die 1 "scripts/lib/flow-hooks.sh not found"
  # shellcheck source=lib/flow-hooks.sh
  . "$root/scripts/lib/flow-hooks.sh"
  hooks="$(flow_hooks_dir "$clone")" || die 1 "the hooks of $clone could not be written"
  printf '#!/usr/bin/env bash\n# Written by scripts/aiwp-cmds.sh open: pushes the branch after each commit.\nexec bash %q _autopush "$(git rev-parse --show-toplevel)"\n' "$script" >"$hooks/post-commit"
  printf '#!/usr/bin/env bash\n# Written by scripts/aiwp-cmds.sh open: pushes the branch after a rebase or an amend.\nexec bash %q _autopush "$(git rev-parse --show-toplevel)"\n' "$script" >"$hooks/post-rewrite"
  printf '#!/usr/bin/env bash\n# Written by scripts/aiwp-cmds.sh open: pushes the branch after a merge or a pull.\nexec bash %q _autopush "$(git rev-parse --show-toplevel)"\n' "$script" >"$hooks/post-merge"
  printf '#!/usr/bin/env bash\n# Written by scripts/aiwp-cmds.sh open: checks what leaves the machine.\nexec bash %q _prepush "$(git rev-parse --show-toplevel)" "$1"\n' "$script" >"$hooks/pre-push"
  printf '#!/usr/bin/env bash\n# Written by scripts/aiwp-cmds.sh open: the commit lock of the git flow.\nexec bash %q _precommit "$(git rev-parse --show-toplevel)"\n' "$script" >"$hooks/pre-commit"
  chmod +x "$hooks/post-commit" "$hooks/post-rewrite" "$hooks/post-merge" "$hooks/pre-push" "$hooks/pre-commit"
  # The merge driver of the index (scripts/lib/index-driver.sh), in every clone, new or reused: unused where no
  # .gitattributes names it, so a repository that holds an index later, or a branch that adds one, is covered too.
  [ -r "$root/scripts/lib/index-driver.sh" ] || die 1 "scripts/lib/index-driver.sh not found"
  # shellcheck source=lib/index-driver.sh
  . "$root/scripts/lib/index-driver.sh"
  index_driver_configure "$clone" "$root/scripts/index.py" || die 1 "the merge driver of the index could not be configured in $clone"
}

# Copies the local env files of the source repo (git-ignored, never in a clone) to the same paths in the clone; those
# of a repo inside it belong to that repo and stay.
copy_env_files() {
  local src="$1" clone="$2" f rel nested=() n inner
  while IFS= read -r n; do [ -n "$n" ] && nested+=("$n"); done < <(projects_find_repos "$src")
  while IFS= read -r -d '' f; do
    inner=0
    for n in ${nested[@]+"${nested[@]}"}; do
      case "$f" in "$n"/*) inner=1 ;; esac
    done
    [ "$inner" -eq 0 ] || continue
    rel="${f#"$src"/}"
    [ -e "$clone/$rel" ] && continue
    mkdir -p "$(dirname "$clone/$rel")"
    cp -p "$f" "$clone/$rel"
    echo "copied: $rel"
  done < <(find "$src" \( -name .git -o -name node_modules -o -name .terraform \) -prune -o -type f \
    \( -name .env -o -name local.settings.json \) -print0 2>/dev/null)
}

# Pushes the branch of a clone to its remote; prints the outcome. Returns 1 when the branch is not on the remote.
push_branch() {
  local clone="$1" branch current pushed
  branch="$(git -C "$clone" config --get aiwp.branch)" || { echo "aiwp: not a clone made by open: $clone" >&2; return 1; }
  current="$(git -C "$clone" symbolic-ref -q --short HEAD)" || current=""
  if [ "$current" != "$branch" ]; then
    echo "aiwp: HEAD is not on $branch: nothing pushed" >&2
    return 1
  fi
  [[ "$branch" =~ $protected_re ]] && { echo "aiwp: refused to push $branch" >&2; return 1; }
  # The lease is the sha this clone pushed last (none yet: the branch must not exist on the remote), so a rewrite
  # never overwrites a commit someone else pushed to the same branch.
  pushed="$(git -C "$clone" config --get aiwp.pushed || true)"
  if timeout 120 git -C "$clone" push -q --force-with-lease="refs/heads/$branch:$pushed" origin "HEAD:refs/heads/$branch" 2>&1; then
    git -C "$clone" config aiwp.pushed "$(git -C "$clone" rev-parse HEAD)"
    git -C "$clone" update-ref "refs/remotes/origin/$branch" HEAD
    echo "aiwp: pushed $branch $(git -C "$clone" rev-parse --short HEAD)"
  else
    echo "aiwp: NOT pushed: $branch stays only in this clone; run: bash scripts/aiwp-cmds.sh push ${clone#"$work_root"/}" >&2
    return 1
  fi
}

# Runs the secret scan on the commits of a revision range ("<sha> --not <sha>..."): AIWP_SECRETS_CMD in tests, else
# gitleaks in Docker. Its stdin is /dev/null: docker compose run keeps stdin open and would eat the hook's ref lines.
scan_secrets() {
  local clone="$1" range="$2"
  if [ -n "${AIWP_SECRETS_CMD:-}" ]; then
    "$AIWP_SECRETS_CMD" "$clone" "$range" </dev/null
    return
  fi
  command -v docker >/dev/null 2>&1 || { echo "aiwp: docker not found: the secret scan cannot run" >&2; return 2; }
  WORKSPACE_DIR="$root" timeout 300 docker compose --progress quiet -f "$root/docker/compose.yaml" run --rm -T gitleaks \
    git "/work/${clone#"$root"/}" --log-opts="$range" --no-banner --redact -v --config /work/docker/config/gitleaks-history.toml </dev/null
}

# Judges the commits of a revision range ("<sha> --not <sha>..."): refuses one that adds or renames to .env or
# local.settings.json (merges included) and a secret gitleaks finds. Returns 0 when none, 1 otherwise.
check_commits() {
  local clone="$1" revs="$2" envs rc=0
  # shellcheck disable=SC2086  # revs is a list of revisions, split on purpose
  [ "$(git -C "$clone" rev-list --count $revs)" -gt 0 ] || return 0
  # shellcheck disable=SC2086
  envs="$(git -C "$clone" log --format= --name-only -m --no-renames --diff-filter=d $revs |
    grep -E '(^|/)(\.env|local\.settings\.json)$' | sort -u || true)"
  if [ -n "$envs" ]; then
    printf 'aiwp: refused: these commits carry a local env file:\n%s\nrewrite the branch in the clone without it (git rebase -i is fine here)\n' "$envs" >&2
    return 1
  fi
  scan_secrets "$clone" "$revs" >&2 || rc=$?
  case "$rc" in
    0) return 0 ;;
    1) echo "aiwp: refused: a secret in the commits above; rewrite the branch in the clone without it" >&2; return 1 ;;
    *) echo "aiwp: refused: the secret scan did not run (exit $rc)" >&2; return 1 ;;
  esac
}

# pre-push: reads every "<local ref> <local sha> <remote ref> <remote sha>" line first, then judges each. What leaves
# the machine is every commit of the pushed sha that the remote being pushed to does not have (git ls-remote, never
# the local tracking refs, which can be stale or copied from projects/): check_commits failing refuses the whole push.
# Inside a session (flow_locks_apply) every ref but the clone's own branch is refused first, before any scan.
cmd_prepush() {
  local clone="$1" remote="${2:-origin}" line local_sha remote_ref remote_sha known=() sha revs lines=() remote_list i
  while IFS= read -r line; do lines+=("$line"); done
  if flow_locks_apply; then
    for i in ${lines[@]+"${!lines[@]}"}; do
      read -r _ local_sha remote_ref remote_sha <<<"${lines[$i]}"
      prepush_ref_allowed "$clone" "$remote_ref" "$remote_sha" "$local_sha" || return 1
    done
  fi
  remote_list="$(timeout 60 git -C "$clone" ls-remote "$remote" 'refs/heads/*' 2>/dev/null)" || {
    echo "aiwp: refused: the remote cannot be read to know what is already there" >&2
    return 1
  }
  while read -r sha _; do
    [ -n "$sha" ] && git -C "$clone" cat-file -e "$sha^{commit}" 2>/dev/null && known+=("$sha")
  done <<<"$remote_list"
  for i in ${lines[@]+"${!lines[@]}"}; do
    read -r _ local_sha _ _ <<<"${lines[$i]}"
    [[ "$local_sha" =~ ^0+$ ]] && continue
    revs="$local_sha${known[*]+ --not ${known[*]}}"
    check_commits "$clone" "$revs" || return 1
  done
  return 0
}

# The ref lock of pre-push inside a session: returns 0 for the clone's own branch (its deletion included), else prints
# why and returns 1. git-flow.py check-ref judges every ref first, so a permanent branch or a tag never passes, whatever
# the clone's configuration says; the own branch is aiwp.branch of the clone's own configuration file (--local: no -c
# or GIT_CONFIG_* of the command reaches it), and only when git-flow.py type gives it a work-branch type (never
# permanent). Any other ref: only the own branch leaves a clone.
prepush_ref_allowed() {
  local clone="$1" ref="$2" old="$3" new="$4" branch why kind
  if ! why="$(flow check-ref "$ref" "$old" "$new" 2>&1 >/dev/null)"; then
    case "$ref" in
      refs/heads/*) echo "aiwp: refused: a clone never pushes to ${ref#refs/heads/}: ${why#refused: }" >&2 ;;
      *) echo "aiwp: refused: ${why#refused: }" >&2 ;;
    esac
    return 1
  fi
  branch="$(git -C "$clone" config --local --get aiwp.branch)" || {
    echo "aiwp: refused: not a clone made by open, so it has no branch of its own to push" >&2
    return 1
  }
  kind="$(flow type "$branch" 2>/dev/null)" || kind=""
  case "$kind" in
    "" | permanent)
      echo "aiwp: refused: the clone's own branch ($branch) is no work branch of the flow, so nothing leaves; open a clone with bash scripts/aiwp-cmds.sh open" >&2
      return 1
      ;;
  esac
  [ "$ref" != "refs/heads/$branch" ] || return 0
  echo "aiwp: refused: a clone pushes only its own branch $branch, never $ref; another branch is another clone (bash scripts/aiwp-cmds.sh open)" >&2
  return 1
}

# pre-commit, the commit lock of the flow inside a session (flow_locks_apply): the commit is on the clone's branch
# (aiwp.branch; a rebase of it, whose HEAD is detached, included) and git-flow.py check-commit accepts that branch on the
# base the clone recorded (aiwp.base), both read from the clone's own configuration file. Outside a session it returns
# at once.
cmd_precommit() {
  local clone="$1" branch base current head_name why
  flow_locks_apply || return 0
  branch="$(git -C "$clone" config --local --get aiwp.branch)" || {
    echo "aiwp: refused: not a clone made by open: commit in a clone of bash scripts/aiwp-cmds.sh open" >&2
    return 1
  }
  base="$(git -C "$clone" config --local --get aiwp.base)" || {
    echo "aiwp: refused: the clone records no base: open it again (bash scripts/aiwp-cmds.sh open)" >&2
    return 1
  }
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
    echo "aiwp: refused: a commit in this clone goes only on $branch, its own branch, never on ${current:-a detached HEAD}: git switch $branch; other work is another clone (bash scripts/aiwp-cmds.sh open)" >&2
    return 1
  fi
  if ! why="$(flow check-commit --repo "$clone" "$branch" "$base" 2>&1 >/dev/null)"; then
    echo "aiwp: refused: ${why#refused: }" >&2
    return 1
  fi
}

# Prints an attention line per version of a legacy item repository (custom/pocs/<name> or custom/tools/<name>, a
# repository of its own of an older core) with no tag (scripts/custom-repos.sh check); the items of a type repository
# get their tags from /promote main and have none. Never fails: it only warns.
custom_tag_note() {
  local line
  [ -r "$root/scripts/custom-repos.sh" ] || return 0
  [[ "${1%/}" =~ ^custom/(pocs|tools)/[^/]+$ ]] || return 0
  [ -e "$root/${1%/}/.git" ] || return 0
  while IFS= read -r line; do
    case "$line" in "missing tag: "*) echo "attention: ${line#missing tag: }, a published version with no tag; the work goes on" ;; esac
  done < <(timeout 30 bash "$root/scripts/custom-repos.sh" check "${1%/}" 2>/dev/null || true)
  return 0
}

# Prints the state of a repo of projects/ (relative path) and, with no marker or out of date, the attention line that
# asks for authorization to normalize it. Never fails: the state only warns.
state_note() {
  local rel="$1" line kind state marker version pending down
  line="$(timeout 20 bash "$root/scripts/aiwp-project-state.sh" --porcelain -- "$rel" 2>/dev/null | head -n 1)" || true
  [ -n "$line" ] || return 0
  # Field 12, down: yes when a fix merged on main or qa has not gone down yet (main not in qa, or qa not in developer).
  IFS=$'\t' read -r kind _ _ state marker version pending _ _ _ _ down _ <<<"$line"
  [ "$kind" = project ] || return 0
  [ "$down" != yes ] || echo "attention: projects/$rel has a way down pending: a fix merged on main or qa is not in the branch below it yet (/bugfix takes it down); nothing is blocked"
  case "$state" in
    none) echo "attention: projects/$rel has no AI-WORKSPACE-PROJECT marker: not a workspace project yet. Ask the person for authorization to run /normalize-projects $rel; the work goes on either way" ;;
    outdated) echo "attention: projects/$rel is on workspace version $marker, the workspace on $version, with migrations ${pending//,/, } pending. Ask the person for authorization to run /normalize-projects $rel; the work goes on either way" ;;
    current) echo "state: projects/$rel is up to date (marker $marker)" ;;
    newer) echo "state: projects/$rel has marker $marker, newer than the workspace ($version)" ;;
    workspace) echo "state: projects/$rel is the workspace's own repository" ;;
  esac
  return 0
}

# Fails, before anything is created, unless a repo has the permanent branch a version start reads (qa for fix-qa/,
# main for fix-main/) on its remote (with no remote, locally).
require_start_source() {
  local repo="$1" src="$2" base="$3" kind="$4" heads=""
  if git -C "$src" remote get-url origin >/dev/null 2>&1; then
    heads="$(timeout 120 git -C "$src" ls-remote origin "refs/heads/$base" 2>/dev/null)" ||
      die 1 "could not read the remote of $repo: a $kind branch starts from the last version of $base of the remote; nothing was created"
    printf '%s\n' "$heads" | awk -v ref="refs/heads/$base" '$2 == ref { found = 1 } END { exit !found }' ||
      die 1 "$repo has no $base on its remote: a $kind branch starts from the last version of $base; nothing was created"
  else
    git -C "$src" rev-parse -q --verify "refs/heads/$base" >/dev/null ||
      die 1 "$repo has no $base: a $kind branch starts from the last version of $base; nothing was created"
  fi
}

# Prints the works of .work/clones/ whose .request records the request given (custom/requests/doing/<name>), one per line.
works_recording() {
  local rel="$1" f
  for f in "$work_root"/*/.request; do
    [ -f "$f" ] || continue
    if [ "$(head -n 1 "$f")" = "$rel" ]; then basename "$(dirname "$f")"; fi
  done
}

# Prints the request a work records (custom/requests/doing/<name>), or nothing.
work_request() {
  local f="$work_root/$1/.request" rel
  [ -f "$f" ] || return 0
  rel="$(head -n 1 "$f")"
  if [[ "${rel#custom/requests/doing/}" =~ $request_re ]] && [ "${rel#custom/requests/doing/}" != "$rel" ]; then
    echo "$rel"
  fi
}

# Fails, before anything changes, unless custom/ is a git repo and its request file (relative to custom/) is
# committed there with no change: so a move of the scripts is a pure rename, and never commits text no person saw.
# While a move is open, custom/ here is the clone of the move (custom_txn_open).
require_committed_request() {
  local rel="$1"
  [ "$(git -C "$custom_root" rev-parse --show-toplevel 2>/dev/null)" = "$(physical "$custom_root" || true)" ] ||
    die 1 "custom/ is not a git repo: the request cannot move (bash scripts/setup-claude.sh clones it); nothing was changed"
  git -C "$custom_root" ls-files --error-unmatch -- "$rel" >/dev/null 2>&1 ||
    die 1 "custom/$rel is not committed in custom/: commit it by path first (git -C custom add, then commit); nothing was changed"
  [ -z "$(git -C "$custom_root" status --porcelain -- "$rel")" ] ||
    die 1 "custom/$rel has changes not committed: commit them by path in custom/ first; nothing was changed"
}

# Scans files of the workspace for secrets the way guard-bash scans a commit in custom/: scripts/validate.sh --only
# secrets --path <folder> --files <list>, once docker info answers. $1 is the folder (relative to the workspace root),
# the rest the files (relative to the workspace root, inside it). Its output goes to stderr. Returns 0 when clean, 1
# when a secret is found (exit 1 with a finding in the output), 2 when the scan did not run, with the reason on stdout.
scan_files() {
  local docker="${AIWP_DOCKER:-docker}" validate="${AIWP_VALIDATE:-$root/scripts/validate.sh}" folder="$1" list out rc=0
  shift
  if ! command -v "$docker" >/dev/null 2>&1 || ! timeout 15 "$docker" info >/dev/null 2>&1; then
    echo "Docker did not respond"
    return 2
  fi
  list="$(mktemp "${TMPDIR:-/tmp}/aiwp-request-scan.XXXXXX")" || { echo "no temporary file for the list"; return 2; }
  printf '%s\n' "$@" >"$list"
  out="$(cd "$root" && timeout 180 bash "$validate" --only secrets --path "$folder" --files "$list" 2>&1 </dev/null)" || rc=$?
  rm -f "$list"
  out="$(printf '%s\n' "$out" | sed "s/$(printf '\033')\\[[0-9;]*[A-Za-z]//g")"
  [ "$rc" -eq 0 ] && return 0
  printf '%s\n' "$out" | tail -n 30 >&2
  if [ "$rc" -eq 1 ] && printf '%s\n' "$out" | grep -Eq 'leaks found|RuleID|Finding:|tracked by git'; then return 1; fi
  echo "scripts/validate.sh exit $rc with no finding"
  return 2
}

# Scans files of the checkout of custom/ (relative to custom/) for secrets: scan_files custom custom/<path>...
scan_custom_file() {
  scan_files custom "${@/#/custom/}"
}

# Succeeds when a path of custom/ (relative to it; the clone of the move while one is open) is tracked and has no
# change, staged or not.
custom_clean() {
  git -C "$custom_root" ls-files --error-unmatch -- "$1" >/dev/null 2>&1 &&
    [ -z "$(git -C "$custom_root" status --porcelain -- "$1")" ]
}

# Succeeds when a path of the checkout of custom/ (relative to it) is tracked and has no change, staged or not.
checkout_clean() {
  git -C "$custom_checkout" ls-files --error-unmatch -- "$1" >/dev/null 2>&1 &&
    [ -z "$(git -C "$custom_checkout" status --porcelain -- "$1")" ]
}

# Fails, before anything changes, unless custom/ is a git repo with the index script and its library.
require_custom_index() {
  [ "$(git -C "$custom_root" rev-parse --show-toplevel 2>/dev/null)" = "$(physical "$custom_root" || true)" ] ||
    die 1 "custom/ is not a git repo: the request cannot move (bash scripts/setup-claude.sh clones it); nothing was changed"
  [ -r "$root/scripts/index.py" ] || die 1 "scripts/index.py not found: the request cannot move; nothing was changed"
  [ -r "$root/scripts/lib/index-driver.sh" ] || die 1 "scripts/lib/index-driver.sh not found"
  # shellcheck source=lib/index-driver.sh
  . "$root/scripts/lib/index-driver.sh"
}

# The clone of custom/ the moves of this run are made in (index_move_open of scripts/lib/index-driver.sh, under
# .work/index-moves/): empty until custom_txn_open. While it is open, custom_root is that clone, so every read and
# every commit of an operation on the index runs there, on developer of the remote of custom/, and only
# custom_txn_publish takes its commits to that remote; it is removed when the script ends (custom_txn_close), also on
# a refusal, so a refused operation leaves nothing.
CUSTOM_TXN=""
# The checkout's own copies the moves of this run took (<path relative to custom/>=<blob>): a request written by hand,
# an Execution block, step headings. The checkout's fast-forward may replace them, since the commit holds them.
CUSTOM_OWNED=()

# Opens the clone of the moves of this run once (custom_txn_open; open again: nothing). "$1" says what follows a
# refusal. Exits 1 when it cannot be made (custom/ no repository, its remote unreachable or with no developer).
custom_txn_open() {
  local after="${1:-nothing was changed}"
  [ -z "$CUSTOM_TXN" ] || return 0
  require_custom_index
  index_move_open "$custom_checkout" "$root/scripts/index.py" "$root/.work/index-moves" ||
    die 1 "the clone of custom/ that moves its index could not be made (above); $after"
  CUSTOM_TXN="$INDEX_MOVE_CLONE"
  custom_root="$CUSTOM_TXN"
  trap custom_txn_close EXIT
}

# Removes the clone of the moves, if any, and points custom_root back at the checkout. Never fails.
custom_txn_close() {
  [ -n "$CUSTOM_TXN" ] || return 0
  index_move_close
  CUSTOM_TXN=""
  custom_root="$custom_checkout"
}

# Takes the commits of this run's clone to developer of custom/ at once (index_move_publish: fetch, merge of
# origin/developer with the index merge driver when another session pushed meanwhile, unless it moved the same
# entries, push; then the checkout only fast-forwards when it has nothing uncommitted, else stays as it was). Nothing committed: nothing. Exits 1 when nothing could be pushed
# ("$1" says what follows): the moves stay undone.
custom_txn_publish() {
  local after="${1:-}"
  [ -n "$CUSTOM_TXN" ] || return 0
  index_move_publish "$root/scripts/index.py" custom/ ${CUSTOM_OWNED[@]+"${CUSTOM_OWNED[@]}"} ||
    die 1 "nothing was pushed to custom/ (above): the moves of this run are undone, custom/ is as it was${after:+; $after}"
}

# Fetches the branches of the remote of custom/ before a read of the work in progress (index next, eligible, status):
# quietly, with a timeout; no remote: nothing; no network: one line, and the refs as they are.
custom_fetch() {
  git -C "$custom_checkout" remote get-url origin >/dev/null 2>&1 || return 0
  timeout 30 git -C "$custom_checkout" fetch -q --no-tags origin '+refs/heads/*:refs/remotes/origin/*' 2>/dev/null ||
    echo "attention: the remote of custom/ could not be fetched: the work in progress is read from its refs as they are" >&2
}

# Prints "<status> <path>" of a request of the index of custom/ (its path relative to the workspace root). Exits 1 for
# a name the index does not have and for an index that cannot be read, saying what follows ("$2").
request_entry() {
  local name="$1" after="$2" out rc=0
  out="$(index_cmd show "request:$name" --json 2>&1)" || rc=$?
  if [ "$rc" -eq 2 ] && [ -n "$CUSTOM_TXN" ] &&
    python3 -I -B "$root/scripts/index.py" --root "$custom_checkout" show "request:$name" >/dev/null 2>&1; then
    die 1 "request:$name is in the checkout of custom/ only, not on developer of its remote (a commit not pushed): push custom/ first (git -C custom push), then run it again; $after"
  fi
  [ "$rc" -ne 2 ] || die 1 "request not found in the index of custom/: $name (${out#error: }); $after"
  [ "$rc" -eq 0 ] || die 1 "the index of custom/ cannot be read: ${out#refused: } (bash scripts/aiwp-cmds.sh index check); $after"
  printf '%s' "$out" | python3 -I -c '
import json, sys
item = json.load(sys.stdin)["item"]
print(item["status"], item["path"])' || die 1 "the index of custom/ gave no entry for request:$name; $after"
}

# The shape a commit of a request of to-do written by hand has (index shape): an addition, or its file edited when HEAD
# (of the clone of the move) already holds the file.
pending_shape() {
  if git -C "$custom_root" cat-file -e "HEAD:requests/to-do/$1.md" 2>/dev/null; then
    echo "request:$1 --edited"
  else
    echo "request:$1 --add"
  fi
}

# Writes into $4 the index of requests of the checkout's HEAD ($1, empty when it has none) with the entry of request
# $3 as the index on disk ($2) holds it, and nothing else of that disk index. Exit 0: the entry changed, nothing else
# did; 3: the entry changed, and so did other entries (another session's); 1: the entry is as HEAD holds it; 2: an
# index that cannot be read.
entry_only() {
  python3 -I -c '
import json, sys
head_file, disk_file, name, out = sys.argv[1:5]
def load(path):
    """The index a file holds, None when it is empty or missing."""
    try:
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
    except OSError:
        return None
    return json.loads(text) if text.strip() else None
def mine(item):
    """True for the entry of the request."""
    return item.get("kind") == "request" and item.get("name") == name
try:
    head, disk = load(head_file) if head_file else None, load(disk_file)
    head_items = [i for i in (head or {}).get("items", []) if isinstance(i, dict)]
    disk_items = [i for i in (disk or {}).get("items", []) if isinstance(i, dict)]
except (ValueError, AttributeError):
    sys.exit(2)
if disk is None or [i for i in head_items if mine(i)] == [i for i in disk_items if mine(i)]:
    sys.exit(1)
data = dict(head or {"version": disk.get("version")})
data["items"] = [i for i in head_items if not mine(i)] + [i for i in disk_items if mine(i)]
with open(out, "w", encoding="utf-8") as handle:
    json.dump(data, handle, indent=2)
    handle.write("\n")
def others(items):
    """The other entries, comparable."""
    return sorted(json.dumps(i, sort_keys=True) for i in items if not mine(i))
sys.exit(0 if others(head_items) == others(disk_items) else 3)
' "$@"
}

# A request of to-do written by hand in the checkout of custom/: its file untracked or changed there, or its entry in
# requests/index.json changed and not committed. Prints "-" when there is none, else "<blob of its file>,<blob of
# requests/index.json, - when unchanged>,<1 when that index holds no other change, else 0>" once open may commit them
# as they are: not ignored, scanned for secrets, brought into the clone of the move (custom_txn_open, open before):
# the file as it is, and in the index only that entry's change, merged onto the clone's index by the index merge
# driver (another session's change of another entry stays in the checkout, never committed), and a commit of them
# that index shape accepts there (built and checked, never committed here). Exits 1 before anything is committed,
# naming what is wrong ("$2" says what follows).
pending_request() {
  local name="$1" after="$2" rel="requests/to-do/$1.md" why files=() out rc=0 dir file_dirty=0 entry=1 fblob iblob=- own=0
  [ -f "$custom_checkout/$rel" ] && ! checkout_clean "$rel" && file_dirty=1
  dir="$(mktemp -d "${TMPDIR:-/tmp}/aiwp-request-entry.XXXXXX")" || die 1 "no temporary folder; $after"
  git -C "$custom_checkout" cat-file blob HEAD:requests/index.json >"$dir/head" 2>/dev/null || : >"$dir/head"
  if [ -f "$custom_checkout/requests/index.json" ] &&
    [ -n "$(git -C "$custom_checkout" status --porcelain -- requests/index.json)" ]; then
    entry=0
    entry_only "$dir/head" "$custom_checkout/requests/index.json" "$name" "$dir/theirs" || entry=$?
  fi
  if [ "$file_dirty" = 0 ] && [ "$entry" = 1 ]; then
    rm -rf "${dir:?}"
    echo "-"
    return 0
  fi
  if [ "$entry" = 2 ]; then
    rm -rf "${dir:?}"
    die 1 "custom/requests/index.json cannot be read (bash scripts/aiwp-cmds.sh index check); $after"
  fi
  if git -C "$custom_checkout" check-ignore -q --no-index -- "$rel"; then
    rm -rf "${dir:?}"
    die 1 "custom/$rel is ignored by git in custom/: it cannot be committed; change custom/.gitignore or rename it; $after"
  fi
  [ "$file_dirty" = 0 ] || files+=("$rel")
  [ "$entry" = 1 ] || files+=(requests/index.json)
  why="$(scan_custom_file "${files[@]}")" || case "$?" in
    1) rm -rf "${dir:?}"; die 1 "custom/${files[*]} holds a secret (the scan above): take it out, then run it again; $after" ;;
    *) rm -rf "${dir:?}"; die 1 "the secret scan of custom/$rel did not run ($why): a request written by hand is committed only after the scan passes. Start Docker and run it again; $after" ;;
  esac
  fblob="$(git -C "$custom_checkout" hash-object -- "$rel" 2>/dev/null || echo -)"
  if [ "$file_dirty" = 1 ]; then
    if git -C "$custom_root" cat-file -e "HEAD:$rel" 2>/dev/null &&
      [ "$(git -C "$custom_root" rev-parse "HEAD:$rel")" != "$(git -C "$custom_checkout" rev-parse -q --verify "HEAD:$rel" 2>/dev/null || true)" ]; then
      rm -rf "${dir:?}"
      die 1 "custom/$rel changed on developer of custom/ since this checkout: bring it in first (git -C custom pull --ff-only), then run it again; $after"
    fi
    mkdir -p "$custom_root/requests/to-do" && cp -- "$custom_checkout/$rel" "$custom_root/$rel"
  fi
  if [ "$entry" != 1 ]; then
    iblob="$(git -C "$custom_checkout" hash-object -- requests/index.json)"
    [ "$entry" != 0 ] || own=1
    mkdir -p "$custom_root/requests"
    if [ ! -f "$custom_root/requests/index.json" ]; then
      cp -- "$dir/theirs" "$custom_root/requests/index.json"
    elif ! python3 -I -B "$root/scripts/index.py" merge-driver "$dir/head" "$custom_root/requests/index.json" "$dir/theirs" \
      requests/index.json 2>"$dir/err"; then
      rm -rf "${dir:?}"
      die 1 "the entry of request:$name in custom/requests/index.json does not merge with the index of developer of custom/; $after"
    fi
  fi
  rm -rf "${dir:?}"
  out="$(index_commit_object "$custom_root" "$root/scripts/index.py" "$custom_root" "probe" "$(pending_shape "$name")" \
    "$(git -C "$custom_root" rev-parse HEAD)" requests/index.json "$rel" 2>&1 >/dev/null)" || rc=$?
  [ "$rc" -ne 1 ] || die 1 "custom/$rel and requests/index.json cannot be committed as request:$name alone:
$out
$after"
  echo "$fblob,$iblob,$own"
}

# Commits, in the clone of the move, a request of to-do written by hand as pending_request brought it there (its
# file and its entry only, checked by index shape), once the checkout still holds what the scan passed on ("$2"). $3
# is the line of the body, $4 what follows a refusal. The checkout's copies go to CUSTOM_OWNED.
commit_pending() {
  local name="$1" scanned="$2" line="$3" after="$4" rel="requests/to-do/$1.md" fblob iblob own rc=0
  IFS=, read -r fblob iblob own <<<"$scanned"
  if [ "$(git -C "$custom_checkout" hash-object -- "$rel" 2>/dev/null || echo -)" != "$fblob" ] ||
    { [ "$iblob" != - ] && [ "$(git -C "$custom_checkout" hash-object -- requests/index.json 2>/dev/null || true)" != "$iblob" ]; }; then
    die 1 "custom/$rel or requests/index.json changed after the secret scan: nothing committed in custom/; $after"
  fi
  commit_index "chore(requests): add $name"$'\n\n'"- $line" "$(pending_shape "$name")" requests/index.json "$rel" || rc=$?
  [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ] ||
    die 1 "the commit of custom/$rel and its entry was refused (above): nothing committed in custom/; $after"
  [ "$fblob" = - ] || CUSTOM_OWNED+=("$rel=$fblob")
  [ "$own" != 1 ] || CUSTOM_OWNED+=("requests/index.json=$iblob")
}

# Brings into the clone of the move, at <to> (relative to custom/), the change not committed of the checkout's file of
# a request (an Execution block /merge wrote, the step headings of a steps change): its file in requests/doing/,
# to-do/ or dev/ of the checkout, when it is not committed as it is there. Scanned for secrets first; then the file
# as it is when developer of custom/ holds what the checkout's HEAD holds, else merged onto developer's version (git
# merge-file); the copy goes to CUSTOM_OWNED. Nothing to bring: nothing. Exits 1, naming why ("$3" follows): a
# secret, a scan that did not run, a change that does not merge.
import_request_file() {
  local name="$1" to="$2" after="$3" s rel="" why blob base ours dir rc=0
  for s in doing to-do dev; do
    if [ -f "$custom_checkout/requests/$s/$name.md" ]; then
      rel="requests/$s/$name.md"
      break
    fi
  done
  [ -n "$rel" ] && ! checkout_clean "$rel" || return 0
  why="$(scan_custom_file "$rel")" || case "$?" in
    1) die 1 "custom/$rel holds a secret (the scan above): take it out of the file, then run it again; $after" ;;
    *) die 1 "the secret scan of custom/$rel did not run ($why): its change is committed only after the scan passes. Start Docker and run it again; $after" ;;
  esac
  blob="$(git -C "$custom_checkout" hash-object -- "$rel")"
  base="$(git -C "$custom_checkout" rev-parse -q --verify "HEAD:$rel" 2>/dev/null || true)"
  ours="$(git -C "$custom_root" rev-parse -q --verify "HEAD:$to" 2>/dev/null || true)"
  if [ "$blob" = "$ours" ]; then
    : # Already what the clone holds (a request this run added from the checkout).
  elif [ "$base" = "$ours" ]; then
    cp -- "$custom_checkout/$rel" "$custom_root/$to"
  else
    if [ -z "$base" ] || [ -z "$ours" ] || ! dir="$(mktemp -d "${TMPDIR:-/tmp}/aiwp-request-file.XXXXXX")"; then
      die 1 "custom/$rel is not committed in the checkout of custom/ as developer of custom/ holds it: commit it by path in custom/ first; $after"
    fi
    git -C "$custom_checkout" cat-file blob "$base" >"$dir/base"
    cp -- "$custom_root/$to" "$dir/ours"
    git -C "$custom_checkout" merge-file -q "$dir/ours" "$dir/base" "$custom_checkout/$rel" || rc=$?
    if [ "$rc" -ne 0 ]; then
      rm -rf "${dir:?}"
      die 1 "the change not committed of custom/$rel does not merge with its version on developer of custom/: bring it in first (git -C custom pull), then run it again; $after"
    fi
    cat -- "$dir/ours" >"$custom_root/$to"
    rm -rf "${dir:?}"
  fi
  CUSTOM_OWNED+=("$rel=$blob")
}

# Commits the paths of an operation on the index of custom/ (index_commit, scripts/lib/index-driver.sh; in the clone
# of the move) with the message given, which gets [#automatic-agent-commit] inside Claude Code (rules/git.md
# "Commits"), and the arguments of index shape; prints "committed in custom/: <sha> <title>". Returns index_commit's
# code (3: nothing to commit).
commit_index() {
  local msg="$1" shape="$2" commit rc=0
  shift 2
  [ -z "${CLAUDECODE:-}" ] || msg+=$'\n\n[#automatic-agent-commit]'
  commit="$(index_commit "$custom_root" "$root/scripts/index.py" "$custom_root" "$msg" "$shape" "$@")" || rc=$?
  [ "$rc" -eq 0 ] || return "$rc"
  echo "committed in custom/: $(git -C "$custom_root" rev-parse --short "$commit") ${msg%%$'\n'*}"
}

# Moves a request between two statuses (index move) in the clone of the move and commits the move alone, checked by
# index shape (only the rename of its file and, in the index only its status, path, since and one history entry); on
# a refusal the script exits 1 ("$5" says what follows), the clone removed with what it held. A sixth argument, when
# not empty, is added to the arguments of index shape (--repair), the rest to those of index move (--repair --reason
# <text>; --start-anyway, a start by the person's decision). A start whose history entry keeps that decision
# (accepted) gets one more body line naming it. The caller publishes (custom_txn_publish).
commit_move() {
  local name="$1" from="$2" to="$3" msg="$4" after="$5" shape="" out accepted
  shift 5
  if [ $# -gt 0 ]; then
    [ -z "$1" ] || shape=" $1"
    shift
  fi
  out="$(index_cmd move "request:$name" "$to" "$@" 2>&1)" || die 1 "index move $name $to refused: ${out#refused: }; $after"
  if [ "$from/$to" = to-do/doing ]; then
    accepted="$(start_accepted "$name")"
    [ -z "$accepted" ] || msg+=$'\n'"- started by the person's decision, out of: $accepted"
  fi
  commit_index "$msg" "request:$name --to $to$shape" requests/index.json "requests/$from/$name.md" "requests/$to/$name.md" ||
    die 1 "the commit of the move of request:$name to $to was refused (above): nothing committed or pushed, custom/ is as it was; $after"
}

# The reasons the start of request:<name> was the person's decision past (the accepted of its last history entry, the
# start, as index history prints it), "; " between them; nothing for a start that needed no decision.
start_accepted() {
  index_cmd history "request:$1" 2>/dev/null | tail -n 1 | sed -n 's/^.* -> doing  accepted: //p'
}

# Commits the paths given (relative to custom/) by path in custom/ (the clone of the move), with no push. Returns 1
# when the commit failed.
commit_custom_only() {
  local title="$1" body="$2" msg
  shift 2
  msg="$title"
  [ -z "$body" ] || msg+=$'\n\n'"$body"
  [ -z "${CLAUDECODE:-}" ] || msg+=$'\n\n[#automatic-agent-commit]'
  git -C "$custom_root" commit -q -m "$msg" -- "$@" || return 1
  echo "committed in custom/: $(git -C "$custom_root" rev-parse --short HEAD) $title"
}

# Parses the --request of open: prints "<name> <folder>" (folder: to-do, doing, or - for a name). Exits 2 for a path
# elsewhere or no name.
request_arg() {
  local given="$1" name folder="-"
  case "$given" in
    */*)
      name="$given"
      case "$name" in "$root"/*) name="${name#"$root"/}" ;; esac
      name="${name#./}"
      case "$name" in
        custom/requests/to-do/*) folder="to-do" ;;
        custom/requests/doing/*) folder=doing ;;
        *) die 2 "--request is a name of the index of custom/, or its file in custom/requests/to-do/ or custom/requests/doing/: $given" ;;
      esac
      name="${name#custom/requests/"$folder"/}"
      ;;
    *) name="${given#request:}" ;;
  esac
  name="${name%.md}"
  [[ "$name" =~ $request_re ]] || die 2 "--request names one request of the index of custom/: $given"
  echo "$name $folder"
}

# Resolves the --request of open (parsed by request_arg: its name and folder), through the index of developer of
# custom/ (the clone of the move, open before), to "<state> <name> <scan>": pending (in to-do; <scan> from
# pending_request: "-", or the blobs open commits first) or doing (in doing, its file committed with no change). "$4"
# is 1 for --start-anyway: a request of to-do held only by the person's decision (index eligible exit 3: a required
# after not satisfied, a notWith in doing) goes on; without it, refused naming the reasons. Exits 1 for the refusals,
# before anything is created.
resolve_request() {
  local name="$1" folder="$2" work="$3" anyway="${4:-0}" status path other scan="-" out rc after="nothing was created"
  [ "$folder" != - ] || folder=""
  scan="$(pending_request "$name" "$after")" || exit 1
  read -r status path < <(request_entry "$name" "$after") || exit 1
  [ -n "$status" ] || exit 1
  [ -z "$folder" ] || [ "$folder" = "$status" ] || die 1 "request:$name is $status ($path), not in $folder/; $after"
  case "$status" in
    to-do)
      [ ! -e "$custom_root/requests/doing/$name.md" ] && [ ! -e "$custom_checkout/requests/doing/$name.md" ] ||
        die 1 "custom/requests/doing/$name.md exists: that request is in progress (/request $name resumes it or starts over); $after"
      rc=0
      out="$(index_cmd eligible "request:$name" 2>&1)" || rc=$?
      out="$(printf '%s\n' "$out" | tail -n 1)"
      case "$rc" in
        0) ;;
        3) [ "$anyway" = 1 ] ||
          die 1 "request:$name starts only with the person's decision: ${out#"ask: request:$name: "}; /request asks it (open --start-anyway); $after" ;;
        *) die 1 "$out; $after" ;;
      esac
      ;;
    doing)
      [ "$scan" = - ] || die 1 "request:$name is in doing on developer of custom/: the copy written by hand in custom/requests/to-do/ is not committed; $after"
      require_committed_request "requests/doing/$name.md"
      ;;
    dev | qa | main) die 1 "request:$name is in $status: it was merged and does not run again; $after" ;;
    *) die 1 "request:$name is $status, in the archive: it does not run; $after" ;;
  esac
  other="$(work_request "$work")"
  [ -z "$other" ] || [ "$other" = "custom/requests/doing/$name.md" ] ||
    die 1 ".work/clones/$work records another request ($other): use another <work>; $after"
  while IFS= read -r other; do
    [ -z "$other" ] || [ "$other" = "$work" ] ||
      die 1 "custom/requests/doing/$name.md is in progress in .work/clones/$other: resume it there, or start over (bash scripts/aiwp-cmds.sh close $other --discard --start-over); $after"
  done < <(works_recording "custom/requests/doing/$name.md")
  if [ "$status" = to-do ]; then echo "pending $name $scan"; else echo "doing $name -"; fi
}

# Resolves the --new of open: a request written by the session in a draft under .work/requests/, born in doing (BR-3).
# Prints "new <name> <blob of the draft>" once: the draft is a regular file under .work/requests/ with a "# <title>"
# line (its summary), the name is not in the index of developer of custom/ (the clone of the move, open before) nor
# a file of requests/to-do/ or doing/ there, the work records no other request, and the draft passed the secret scan.
# Exits 1 for the refusals, before anything is created.
resolve_new() {
  local name="$1" draft="$2" work="$3" after="nothing was created" dir rel out rc=0 other why
  case "$draft" in /*) ;; *) draft="$root/${draft#./}" ;; esac
  dir="$(physical "$(dirname "$draft")")" || die 1 "--new: the draft is not found: $2; $after"
  draft="$dir/$(basename "$draft")"
  case "$draft" in "$root/.work/requests/"*) ;; *) die 1 "--new: the draft is a file under .work/requests/: $2; $after" ;; esac
  [ -f "$draft" ] && [ ! -L "$draft" ] || die 1 "--new: the draft is not a regular file: $2; $after"
  [ -n "$(draft_title "$draft")" ] || die 1 "--new: the draft has no \"# <title>\" line, the summary of the request: $2; $after"
  out="$(index_cmd show "request:$name" --json 2>&1)" || rc=$?
  case "$rc" in
    2) ;;
    0) die 1 "--new: request:$name is in the index of custom/ already ($(printf '%s' "$out" | python3 -I -c 'import json, sys; i = json.load(sys.stdin)["item"]; print(i["status"], i["path"])' 2>/dev/null || true)): name the new request otherwise; $after" ;;
    *) die 1 "the index of custom/ cannot be read: ${out#refused: } (bash scripts/aiwp-cmds.sh index check); $after" ;;
  esac
  [ ! -e "$custom_root/requests/to-do/$name.md" ] && [ ! -e "$custom_root/requests/doing/$name.md" ] ||
    die 1 "--new: custom/requests/ holds a file $name.md not in the index (bash scripts/aiwp-cmds.sh index check); $after"
  other="$(work_request "$work")"
  [ -z "$other" ] || [ "$other" = "custom/requests/doing/$name.md" ] ||
    die 1 ".work/clones/$work records another request ($other): use another <work>; $after"
  rel="${draft#"$root"/}"
  why="$(scan_files "$(dirname "$rel")" "$rel")" || case "$?" in
    1) die 1 "$rel holds a secret (the scan above): take it out, then run it again; $after" ;;
    *) die 1 "the secret scan of $rel did not run ($why): a new request is committed only after the scan passes. Start Docker and run it again; $after" ;;
  esac
  echo "new $name $(git -C "$custom_root" hash-object --no-filters -- "$draft")"
}

# The title of a draft request: the text of its first "# " line, trimmed.
draft_title() {
  sed -n 's/^# *\(.*[^[:space:]]\)[[:space:]]*$/\1/p' "$1" | head -n 1
}

# index set <name> --step <id> <field>=<value>...: a step record of /request committed at once in a clone of custom/
# (custom_txn_open; index_head_set there, checked by index.py shape --step) and pushed from it to developer of custom/
# (custom_txn_publish), so the checkout of custom/ never holds a step record nor gets its commit. Exit codes:
# index.py's for its refusals; 1 when the commit or its push was refused.
cmd_step_record() {
  local args=("$@") name="" step="" i a msg
  for ((i = 1; i < ${#args[@]}; i++)); do
    a="${args[i]}"
    case "$a" in
      --step)
        step="${args[i + 1]:-}"
        i=$((i + 1))
        ;;
      --step=*) step="${a#--step=}" ;;
      -* | *=*) ;;
      *) [ -n "$name" ] || name="${a#request:}" ;;
    esac
  done
  [[ "$name" =~ $request_re ]] && [[ "$step" =~ $request_re ]] ||
    die 2 "usage: index set <name> --step <id> <field>=<value>... (status=, effort=, base=, sha=)"
  # custom/ with no commit yet (a layer not under git): the record stays on disk, as before.
  git -C "$custom_root" rev-parse -q --verify HEAD >/dev/null 2>&1 ||
    exec python3 -I -B "$root/scripts/index.py" --root "$custom_root" "$@"
  require_custom_index
  custom_txn_open "nothing changed in custom/"
  msg="chore(requests): step $step of $name"$'\n'
  for a in "${args[@]:1}"; do
    case "$a" in *=*) msg+=$'\n'"- $a" ;; esac
  done
  head_record "$msg" "request:$name --step $step" "the step record of request:$name" "$@"
  custom_txn_publish
}

# head_record <message> <shape arguments> <what, for a refusal> <index.py arguments>...: an operation of the index
# committed at once in the clone of the move from its HEAD (index_head_set, checked by index.py shape <shape
# arguments>); the caller publishes it (custom_txn_publish). Prints "committed in custom/: <sha> <title>". The command
# changing nothing: its output alone. Exit codes: 2 for a usage error of index.py; 1 when it or the commit was refused
# (nothing changed in custom/).
head_record() {
  local msg="$1" shape="$2" what="$3" out rc=0 line commit=""
  shift 3
  [ -z "${CLAUDECODE:-}" ] || msg+=$'\n\n[#automatic-agent-commit]'
  out="$(index_head_set "$custom_root" "$root/scripts/index.py" "$custom_root" "$msg" "$shape" -- "$@")" || rc=$?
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
    *) die 1 "$what was not committed (above): nothing changed in custom/" ;;
  esac
  echo "committed in custom/: $(git -C "$custom_root" rev-parse --short "$commit") ${msg%%$'\n'*}"
}

# The name of the request an index command names (its first argument that is not an option, a value of one or a
# field=value), without request: and .md; empty for a plan: or anything that is not a name.
index_request_name() {
  local a skip=0 name=""
  for a in "$@"; do
    if [ "$skip" = 1 ]; then
      skip=0
      continue
    fi
    case "$a" in
      --at | --reason | --step) skip=1 ;;
      -* | *=*) ;;
      *)
        name="$a"
        break
        ;;
    esac
  done
  name="${name#request:}"
  name="${name%.md}"
  [[ "$name" =~ $request_re ]] && printf '%s\n' "$name"
}

# index steps-reset <name> --at <repo>=<path>[,...]: the steps done whose sha is not in the work branch go back to
# pending, committed at once in a clone of custom/ ("chore(requests): steps of <name> reset", index.py shape --reset)
# and pushed from it to developer of custom/; nothing to reset: "already: no step to reset", nothing committed.
cmd_steps_reset() {
  local name
  name="$(index_request_name "${@:2}")" || true
  { [ -n "$name" ] && git -C "$custom_root" rev-parse -q --verify HEAD >/dev/null 2>&1; } ||
    exec python3 -I -B "$root/scripts/index.py" --root "$custom_root" "$@"
  require_custom_index
  custom_txn_open "nothing changed in custom/"
  head_record "chore(requests): steps of $name reset" "request:$name --reset" "the reset of the steps of request:$name" "$@"
  custom_txn_publish
}

# index move <name> doing --repair --reason <text>: a request in dev with a step not done back to doing, in one commit
# made and checked by the script in a clone of custom/ ("chore(requests): repair <name>", index.py shape --to doing
# --repair: the rename of its file and its move, the reason in its history), then pushed from it to developer of
# custom/ (the checkout of custom/ gets no commit).
cmd_repair() {
  local args=("$@") name="" reason="" i a words=() after="nothing changed in custom/"
  for ((i = 1; i < ${#args[@]}; i++)); do
    a="${args[i]}"
    case "$a" in
      --reason)
        reason="${args[i + 1]:-}"
        i=$((i + 1))
        ;;
      --reason=*) reason="${a#--reason=}" ;;
      -*) ;;
      *) words+=("$a") ;;
    esac
  done
  [ "${#words[@]}" -ne 2 ] || [ "${words[1]}" != doing ] || name="$(index_request_name "${words[0]}")" || true
  # Anything else (a usage error, a plan, custom/ with no commit): index.py says what is wrong, writing nothing.
  { [ -n "$name" ] && [ -n "${reason//[[:space:]]/}" ] && git -C "$custom_root" rev-parse -q --verify HEAD >/dev/null 2>&1; } ||
    exec python3 -I -B "$root/scripts/index.py" --root "$custom_root" "$@"
  require_custom_index
  custom_txn_open "$after"
  commit_move "$name" dev doing "chore(requests): repair $name"$'\n\n'"- reason: $reason" "$after" --repair --repair --reason "$reason"
  custom_txn_publish
}

# index set <name> steps=<json> on a request in doing (on developer of custom/): its steps changed while it runs
# (added, split, reordered), with the "### stepN:" headings of its file edited first in the checkout of custom/,
# committed in a clone of custom/ ("chore(requests): steps of <name>": the entry and the file, index.py shape --steps:
# a step done never changes; the edited file brought there by import_request_file, scanned for secrets first) and
# pushed from it to developer of custom/. Another request, or one not in doing: index.py as it is, on the checkout.
cmd_steps_record() {
  local name status rel out rc=0 after="nothing committed in custom/"
  name="$(index_request_name "${@:2}")" || true
  status=""
  if [ -n "$name" ] && git -C "$custom_root" rev-parse -q --verify HEAD >/dev/null 2>&1; then
    require_custom_index
    custom_txn_open "$after"
    status="$(index_cmd show "request:$name" --json 2>/dev/null | python3 -I -c 'import json, sys; print(json.load(sys.stdin)["item"]["status"])' 2>/dev/null)" || status=""
  fi
  if [ "$status" != doing ]; then
    custom_txn_close
    exec python3 -I -B "$root/scripts/index.py" --root "$custom_root" "$@"
  fi
  rel="requests/doing/$name.md"
  import_request_file "$name" "$rel" "$after"
  out="$(index_cmd "$@" 2>&1)" || rc=$?
  printf '%s\n' "$out"
  [ "$rc" -eq 0 ] || exit "$rc"
  rc=0
  commit_index "chore(requests): steps of $name" "request:$name --steps" requests/index.json "$rel" || rc=$?
  case "$rc" in
    0) custom_txn_publish ;;
    3) return 0 ;;
    *) die 1 "the steps change of request:$name was refused (above): nothing committed or pushed, the checkout of custom/ keeps its edit of custom/$rel" ;;
  esac
}

# Sends back to pending the steps done of a request whose sha is not in the work branch, once open has its clones
# (steps-reset with each clone's repository and path, committed as cmd_steps_reset in the clone of custom/ of the
# open, pushed with its start). Its arguments: the request, then <repo>=<clone>... A refusal is said, and open goes
# on: the clones are open.
open_steps_reset() {
  local name="$1" at
  shift
  # A request with no step done holding a sha (one step or none, or no step done yet): nothing to check.
  index_cmd show "request:$name" --json 2>/dev/null | python3 -I -c '
import json, sys
steps = json.load(sys.stdin)["item"].get("steps") or []
sys.exit(0 if any(isinstance(s, dict) and s.get("status") == "done" and s.get("sha") for s in steps) else 1)' ||
    return 0
  at="$(IFS=,; printf '%s' "$*")"
  ( head_record "chore(requests): steps of $name reset" "request:$name --reset" "the reset of the steps of request:$name" \
    steps-reset "request:$name" --at "$at" ) ||
    echo "attention: the steps of request:$name could not be checked against the work branch (above): bash scripts/aiwp-cmds.sh index steps-reset $name --at $at"
}

# A request in doing opened again under another work than the one it started in (its start commit in custom/ names
# it): the task's Docker copy follows the work's name (its group agent_<MMDD>-<slug>, its ports), so that copy is not
# found under this one (multi-step-requests BR-9). Says so with the open that keeps it; opens anyway.
open_started_work() {
  local name="$1" work="$2" started
  started="$(git -C "$custom_root" log -1 --format=%B --grep "^chore(requests): start $name\$" \
    --grep "^chore(requests): add $name\$" 2>/dev/null |
    sed -n 's|^- in progress: \.work/clones/\([^,]*\),.*|\1|p' | head -n 1)"
  [ -n "$started" ] && [ "$started" != "$work" ] || return 0
  echo "attention: request:$name started in .work/clones/$started: its Docker copy keeps its group and ports only under that name (open $started <repo>... --request $name --resume)"
}

# step start|done|range: a step of a request with more than one step (multi-step-requests BR-2, BR-3, BR-4, BR-11).
cmd_step() {
  local sub="${1:-}"
  [ $# -eq 0 ] || shift
  case "$sub" in
    start) step_start "$@" ;;
    done) step_done "$@" ;;
    range) step_range "$@" ;;
    *) die 2 "usage: step start <work> [--request <name>] | step done <work> [--request <name>] [--at <repo>=<sha>,...] | step range <work>/<clone> [--request <name>] [--json]" ;;
  esac
}

# The request of a step command: the name given (without request: and .md), else the one the work records.
step_request() {
  local work="$1" spec="$2" rel
  if [ -z "$spec" ]; then
    rel="$(work_request "$work")"
    [ -n "$rel" ] || die 2 ".work/clones/$work records no request: give --request <name>"
    spec="${rel#custom/requests/doing/}"
  fi
  spec="${spec#request:}"
  spec="${spec%.md}"
  [[ "$spec" =~ $request_re ]] || die 2 "--request names one request of the index of custom/: $spec"
  printf '%s\n' "$spec"
}

# Prints "<steps> <current step> <its status> <its base: 1 or 0>" of a request (index_step_state,
# scripts/lib/index-driver.sh).
step_state() {
  index_step_state "$root/scripts/index.py" "$custom_root" "$1"
}

# The clones of a work: each folder of .work/clones/<work>/ with a .git, one path per line.
work_clones() {
  local entry
  for entry in "$work_root/$1"/*/; do
    [ -e "$entry.git" ] && printf '%s\n' "${entry%/}"
  done
}

# The repository of a clone, as the index names it in repos, base and sha: its path relative to projects/ (custom/...
# for custom/, a POC or a tool).
clone_repo() {
  local src
  src="$(git -C "$1" config --get aiwp.source)" || die 1 "not a clone made by open: ${1#"$root"/}"
  case "$src" in
    "$root/projects/"*) printf '%s\n' "${src#"$root"/projects/}" ;;
    *) printf '%s\n' "${src#"$root"/}" ;;
  esac
}

# Fails unless the clone is on its branch with nothing uncommitted and nothing off its remote (pushing what its hook
# left behind): a step starts and ends only on what the remote holds.
step_clean_clone() {
  local clone="$1" what="$2" branch name="${1##*/}"
  branch="$(git -C "$clone" config --get aiwp.branch)" || die 1 "not a clone made by open: $name"
  [ "$(git -C "$clone" symbolic-ref -q --short HEAD || true)" = "$branch" ] ||
    die 1 "$name is not on $branch: git switch $branch, then $what again"
  [ -z "$(git -C "$clone" status --porcelain)" ] ||
    die 1 "$name has changes not committed (a merge to finish, a change to commit): commit them in the clone, then $what again"
  [ -z "$(off_remote "$clone")" ] || push_branch "$clone" >/dev/null ||
    die 1 "$name has commits not on the remote: bash scripts/aiwp-cmds.sh push ${clone#"$work_root"/}, then $what again"
}

# The JSON list of {name, sha} of <repo>=<sha> pairs, the shape of base and sha.
repo_shas_json() {
  python3 -I -c 'import json, sys
print(json.dumps([{"name": a.split("=", 1)[0], "sha": a.split("=", 1)[1]} for a in sys.argv[1:]]))' "$@"
}

# step start <work> [--request <name>]: the current step of a request with more than one step starts from the current
# base of each clone (developer): fetched, merged into the work branch when it has something new (a merge commit,
# pushed by the clone's hook), and HEAD of each clone recorded as the step's base with status doing, committed in
# custom/ as a step record. A conflict stops before any record (exit 3), the merge left in the clone to resolve.
step_start() {
  local work="" spec="" name count current status has_base clone cname branch base out conflicts=0 pairs=() clones=()
  while [ $# -gt 0 ]; do
    case "$1" in
      --request) [ $# -ge 2 ] && [ -n "$2" ] || die 2 "--request needs a name"; spec="$2"; shift ;;
      -*) die 2 "usage: step start <work> [--request <name>]" ;;
      *) [ -z "$work" ] || die 2 "usage: step start <work> [--request <name>]"; work="$1" ;;
    esac
    shift
  done
  [[ "$work" =~ $work_re ]] && [ -d "$work_root/$work" ] || die 1 "not found: .work/clones/$work"
  name="$(step_request "$work" "$spec")" || exit $?
  require_custom_index
  custom_txn_open "nothing was recorded"
  read -r count current status has_base < <(step_state "$name") || die 1 "request:$name: the index could not be read"
  [ "${count:-0}" -gt 1 ] ||
    die 1 "request:$name has one step or none: it runs as one wave, with no step start (rules/git.md \"Waves\")"
  [ "$current" != - ] || die 1 "every step of request:$name is done: /merge takes it"
  if [ "$status" = doing ] && [ "$has_base" = 1 ]; then
    echo "already: request:$name $current started (its base is recorded)"
    return 0
  fi
  while IFS= read -r clone; do clones+=("$clone"); done < <(work_clones "$work")
  [ "${#clones[@]}" -gt 0 ] || die 1 "no clone in .work/clones/$work"
  for clone in "${clones[@]}"; do step_clean_clone "$clone" "step start"; done
  for clone in "${clones[@]}"; do
    cname="${clone##*/}"
    branch="$(git -C "$clone" config --get aiwp.branch)"
    base="$(git -C "$clone" config --get aiwp.base)" || die 1 "$cname records no base: open it again"
    timeout 120 git -C "$clone" fetch -q origin "+refs/heads/$base:refs/remotes/origin/$base" ||
      die 1 "could not fetch $base from the remote of $cname: nothing was recorded"
    if git -C "$clone" merge-base --is-ancestor "refs/remotes/origin/$base" HEAD; then
      echo "up to date: $cname: $base has nothing new"
    elif out="$(git -C "$clone" merge --no-ff -q -m "Merge origin/$base into $branch" "refs/remotes/origin/$base" 2>&1)"; then
      echo "merged: $cname: origin/$base into $branch ($(git -C "$clone" rev-parse --short HEAD))"
    elif git -C "$clone" rev-parse -q --verify MERGE_HEAD >/dev/null; then
      conflicts=$((conflicts + 1))
      echo "conflict: $cname: $(git -C "$clone" diff --name-only --diff-filter=U | paste -sd, -)"
    else
      die 1 "the merge of origin/$base into $cname failed: ${out##*$'\n'}"
    fi
  done
  if [ "$conflicts" -gt 0 ]; then
    echo "resolve each conflict in its clone and commit it (git commit --no-edit; its hook pushes it), then run step start again: $current is recorded then, and its review covers the resolution"
    exit 3
  fi
  for clone in "${clones[@]}"; do
    step_clean_clone "$clone" "step start"
    pairs+=("$(clone_repo "$clone")=$(git -C "$clone" rev-parse HEAD)")
  done
  cmd_step_record set "$name" --step "$current" status=doing "base=$(repo_shas_json "${pairs[@]}")"
}

# step done <work> [--request <name>] [--at <repo>=<sha>,...]: the step doing of a request with more than one step is
# done, its sha the commit its review approved in each clone (HEAD, or the one --at gives, an ancestor of HEAD),
# committed in custom/ as a step record; index.py refuses it with no "## Stopped — <step> — <date>" section.
step_done() {
  local work="" spec="" at="" name count current status has_base clone repo sha named pair found pairs=() clones=() at_pairs=()
  while [ $# -gt 0 ]; do
    case "$1" in
      --request) [ $# -ge 2 ] && [ -n "$2" ] || die 2 "--request needs a name"; spec="$2"; shift ;;
      --at) [ $# -ge 2 ] && [ -n "$2" ] || die 2 "--at needs <repo>=<sha>,..."; at="$2"; shift ;;
      -*) die 2 "usage: step done <work> [--request <name>] [--at <repo>=<sha>,...]" ;;
      *) [ -z "$work" ] || die 2 "usage: step done <work> [--request <name>] [--at <repo>=<sha>,...]"; work="$1" ;;
    esac
    shift
  done
  [[ "$work" =~ $work_re ]] && [ -d "$work_root/$work" ] || die 1 "not found: .work/clones/$work"
  name="$(step_request "$work" "$spec")" || exit $?
  require_custom_index
  custom_txn_open "nothing was recorded"
  read -r count current status has_base < <(step_state "$name") || die 1 "request:$name: the index could not be read"
  [ "${count:-0}" -gt 1 ] ||
    die 1 "request:$name has one step or none: its end is bash scripts/aiwp-cmds.sh index set $name --step <id> status=done"
  [ "$current" != - ] || die 1 "every step of request:$name is done: /merge takes it"
  [ "$status" = doing ] && [ "$has_base" = 1 ] ||
    die 1 "request:$name $current is $status with no base: bash scripts/aiwp-cmds.sh step start $work first"
  [ -z "$at" ] || IFS=, read -r -a at_pairs <<<"$at"
  while IFS= read -r clone; do clones+=("$clone"); done < <(work_clones "$work")
  [ "${#clones[@]}" -gt 0 ] || die 1 "no clone in .work/clones/$work"
  for pair in ${at_pairs[@]+"${at_pairs[@]}"}; do
    [[ "$pair" == ?*=?* ]] || die 2 "--at needs <repo>=<sha>,...: $pair"
    found=0
    for clone in "${clones[@]}"; do [ "$(clone_repo "$clone")" != "${pair%%=*}" ] || found=1; done
    [ "$found" = 1 ] || die 2 "--at: no clone of .work/clones/$work is ${pair%%=*}"
  done
  for clone in "${clones[@]}"; do
    step_clean_clone "$clone" "step done"
    repo="$(clone_repo "$clone")"
    named=HEAD
    for pair in ${at_pairs[@]+"${at_pairs[@]}"}; do [ "${pair%%=*}" != "$repo" ] || named="${pair#*=}"; done
    sha="$(git -C "$clone" rev-parse -q --verify "$named^{commit}")" || die 1 "--at: $repo has no commit $named"
    git -C "$clone" merge-base --is-ancestor "$sha" HEAD || die 1 "--at: $repo $named is not in the work branch"
    pairs+=("$repo=$sha")
  done
  cmd_step_record set "$name" --step "$current" status=done "sha=$(repo_shas_json "${pairs[@]}")"
}

# step range <work>/<clone> [--request <name>] [--json]: what the review of the step closing covers in that clone
# (scripts/step-range.py, from the request's entry), after a fetch of its base.
step_range() {
  local target="" spec="" json=() clone work name base repo
  while [ $# -gt 0 ]; do
    case "$1" in
      --request) [ $# -ge 2 ] && [ -n "$2" ] || die 2 "--request needs a name"; spec="$2"; shift ;;
      --json) json=(--json) ;;
      -*) die 2 "usage: step range <work>/<clone> [--request <name>] [--json]" ;;
      *) [ -z "$target" ] || die 2 "usage: step range <work>/<clone> [--request <name>] [--json]"; target="$1" ;;
    esac
    shift
  done
  is_clone_arg "$target" || die 2 "usage: step range <work>/<clone> [--request <name>] [--json]"
  clone="$(clone_path "$target")"
  work="$(basename "$(dirname "$clone")")"
  name="$(step_request "$work" "$spec")" || exit $?
  require_custom_index
  custom_txn_open
  base="$(git -C "$clone" config --get aiwp.base)" || die 1 "${clone##*/} records no base: open it again"
  repo="$(clone_repo "$clone")"
  timeout 120 git -C "$clone" fetch -q origin "+refs/heads/$base:refs/remotes/origin/$base" ||
    die 1 "could not fetch $base from the remote of ${clone##*/}"
  index_cmd show "request:$name" --json | python3 -I -B "$root/scripts/step-range.py" --clone "$clone" \
    --base "origin/$base" --request-json - --repo "$repo" ${json[@]+"${json[@]}"}
}

# Moves a request to doing once every clone is open, in the clone of custom/ of the open: a request written by hand
# first committed as it is on disk (its file and its entry; "$5" from pending_request), or a new one (--new, "$7" its
# draft, "$5" its blob) added from its draft ("chore(requests): add <name>", index add ready=true with its title as
# summary, index shape --add), then the move alone (commit_move; "$6" 1: --start-anyway, the person's decision), each
# checked by index shape. open publishes them (custom_txn_publish).
request_to_doing() {
  local name="$1" work="$2" branch="$3" repos="$4" scan="$5" anyway="" draft="${7:-}" rel out rc=0
  [ "${6:-0}" != 1 ] || anyway=--start-anyway
  local after="the clones stay open: run the same open again, or close them with bash scripts/aiwp-cmds.sh close $work --discard"
  require_custom_index
  if [ -n "$draft" ]; then
    rel="requests/to-do/$name.md"
    [ "$(git -C "$custom_root" hash-object --no-filters -- "$draft" 2>/dev/null || true)" = "$scan" ] ||
      die 1 "${draft#"$root"/} changed after the secret scan: nothing committed in custom/; $after"
    { mkdir -p "$custom_root/requests/to-do" && cp -- "$draft" "$custom_root/$rel"; } ||
      die 1 "custom/$rel could not be written in the clone of custom/; $after"
    out="$(index_cmd add request "$name" ready=true "summary=$(draft_title "$draft")" 2>&1)" ||
      die 1 "index add $name refused: ${out#refused: }; $after"
    # Born in doing (BR-3): added and started on the disk of the clone, then one commit adds its file in doing/ with
    # its entry in doing, never a commit of it in to-do/ (index shape --add --to doing).
    out="$(index_cmd move "request:$name" doing 2>&1)" || die 1 "index move $name doing refused: ${out#refused: }; $after"
    commit_index "chore(requests): add $name"$'\n\n'"- in progress: .work/clones/$work, branch $branch, repos $repos"$'\n'"- born in doing, from ${draft#"$root"/}" \
      "request:$name --add --to doing" requests/index.json "requests/doing/$name.md" || rc=$?
    [ "$rc" -eq 0 ] ||
      die 1 "the commit of custom/requests/doing/$name.md and its entry was refused (above): nothing committed or pushed, custom/ is as it was; $after"
    return 0
  elif [ "$scan" != - ]; then
    commit_pending "$name" "$scan" "written by hand, committed as it was by open --request for .work/clones/$work" "$after"
  fi
  commit_move "$name" to-do doing "chore(requests): start $name"$'\n\n'"- in progress: .work/clones/$work, branch $branch, repos $repos" "$after" "" ${anyway:+"$anyway"}
}

# Removes a clone open is making, and its work folder when it is left empty.
drop_clone() {
  rm -rf "${1:?}"
  rmdir "$(dirname "$1")" 2>/dev/null || true
}

# Brings into a new clone, from its real remote, the permanent branches its start reads: the base and main (the base of
# an ordinary branch before the repo adopts the flow), the branch a way down carries a fix of (upper), and with
# versioned=1 the remote's tags in place of those git clone --local copied. Returns 1 when the remote cannot be read
# or holds neither branch.
fetch_start_refs() {
  local clone="$1" base="$2" versioned="$3" upper="${4:-main}" heads refspecs=() b ref
  heads="$(timeout 120 git -C "$clone" ls-remote origin "refs/heads/$base" refs/heads/main "refs/heads/$upper" 2>/dev/null)" || return 1
  for b in "$base" main "$upper"; do
    printf '%s\n' "$heads" | awk -v ref="refs/heads/$b" '$2 == ref { found = 1 } END { exit !found }' || continue
    case " ${refspecs[*]-} " in *":refs/remotes/origin/$b "*) continue ;; esac
    refspecs+=("+refs/heads/$b:refs/remotes/origin/$b")
  done
  [ "${#refspecs[@]}" -gt 0 ] || return 1
  if [ "$versioned" = 1 ]; then
    # The last version is the remote's: no tag of projects/<repo> that the remote lacks or holds elsewhere counts.
    git -C "$clone" for-each-ref --format='%(refname)' refs/tags | while IFS= read -r ref; do
      git -C "$clone" update-ref -d "$ref"
    done
    refspecs+=("+refs/tags/*:refs/tags/*")
  fi
  timeout 120 git -C "$clone" fetch -q --no-tags origin "${refspecs[@]}" 2>/dev/null
}

# Who opens: open (the session) or flow (the way down of /bugfix, _open-way-down).
OPEN_BY=open

# open: one clone per repo, the branch from the commit the git flow gives it, hooks, env files, first push. Through
# _open-way-down (OPEN_BY=flow), the way-down clone of a fix (bugfix down, scripts/lib/flow-down.sh): only a way-down
# branch, only under the person's /bugfix --merge, recording the work of the fix (aiwp.fix) for the gate's next step.
cmd_open() {
  local work="" branch="" repos=() repo src name clone base url slug start from out flow_kind versioned=0 \
    request="" resume=0 resolved="" request_state="" request_name="" request_blob="" resumed=0 start_repo \
    start_remote upper=main fix_work="" reset_at=() start_anyway=0 new_draft="" parsed opened_srcs=()
  while [ $# -gt 0 ]; do
    case "$1" in
      --branch) [ $# -ge 2 ] || die 2 "--branch needs a value"; branch="$2"; shift ;;
      --fix) [ "$OPEN_BY" = flow ] && [ $# -ge 2 ] || die 2 "unknown option: $1"; fix_work="$2"; shift ;;
      --request) [ $# -ge 2 ] && [ -n "$2" ] || die 2 "--request needs a file"; request="$2"; shift ;;
      --resume) resume=1 ;;
      --new) [ "$OPEN_BY" != flow ] && [ $# -ge 2 ] && [ -n "$2" ] || die 2 "--new needs the path of a draft under .work/requests/"; new_draft="$2"; shift ;;
      --start-anyway) [ "$OPEN_BY" != flow ] || die 2 "unknown option: $1"; start_anyway=1 ;;
      -*) die 2 "unknown option: $1" ;;
      *) if [ -z "$work" ]; then work="$1"; else repos+=("$1"); fi ;;
    esac
    shift
  done
  [ "$start_anyway" = 0 ] || [ -n "$request" ] ||
    die 2 "--start-anyway goes only with --request: the start of a request held by the person's decision"
  [ -z "$new_draft" ] || [ -n "$request" ] ||
    die 2 "--new goes only with --request <name>: the name of the new request, born in doing"
  [[ "$work" =~ $work_re ]] || die 2 "<work> must be <yyyy-mm-dd>-<kebab-slug>: $work"
  [ "${#repos[@]}" -gt 0 ] || die 2 "open needs at least one <repo>"
  # Loaded here, before any clone, and only by open: the Stop hook (_stop-check) never depends on it.
  [ -r "$root/scripts/lib/projects.sh" ] || die 1 "scripts/lib/projects.sh not found"
  # shellcheck source=lib/projects.sh
  . "$root/scripts/lib/projects.sh"
  slug="${work:11}"
  [ -n "$branch" ] || branch="feat/$slug"
  # The creation lock: the type, the base and the start come from the flow (scripts/git-flow.py), never from here.
  flow_kind="$(flow type "$branch" 2>&1)" || die 2 "--branch: ${flow_kind#refused: }"
  out="$(flow check-create --by "$OPEN_BY" "$branch" 2>&1)" || die 2 "--branch: ${out#refused: }"
  base="$(flow base "$branch")" || die 1 "the git flow gave no base for $branch"
  case "$flow_kind" in fix-qa | fix-main) versioned=1 ;; esac
  # The kind of each repo (python3 -I scripts/git-flow.py kind) gives the branch types it has: custom/, a POC or a
  # tool has no qa, so a fix-qa/ or fix-main/ branch of one is refused before any clone.
  for repo in "${repos[@]}"; do
    out="$(flow check-create --by "$OPEN_BY" --kind "$(flow kind "$repo")" "$branch" 2>&1)" || die 1 "$repo: ${out#refused: }; nothing was created"
  done
  if [ "$OPEN_BY" = flow ]; then
    case "$flow_kind" in
      fix-qa-down) upper=qa ;;
      fix-main-down) upper=main ;;
      *) die 2 "_open-way-down opens only a way-down branch (fix-qa-<sha>/, fix-main-<sha>/), not $branch" ;;
    esac
    [ -n "$fix_work" ] && [ "${#repos[@]}" -eq 1 ] || die 2 "usage: _open-way-down <work> <repo> --branch <way-down branch> --fix <work of the fix> [--resume]"
    [ -r "$root/scripts/lib/flow-order.sh" ] || die 1 "scripts/lib/flow-order.sh not found"
    # shellcheck source=lib/flow-order.sh
    . "$root/scripts/lib/flow-order.sh"
    flow_order_require "$root" bugfix merge "$fix_work"
  fi
  if [ -n "$request" ]; then
    # Checked before the first clone, on developer of custom/ (the clone of custom/ of this open, which makes its
    # moves): a refusal leaves nothing behind.
    parsed="$(request_arg "$request")"
    [ -z "$new_draft" ] || [ "${parsed#* }" = - ] || die 2 "--new names the new request by its name, not a path: $request"
    require_custom_index
    custom_txn_open "nothing was created"
    if [ -n "$new_draft" ]; then
      resolved="$(resolve_new "${parsed%% *}" "$new_draft" "$work")"
      new_draft="$(physical "$(dirname "$new_draft")")/$(basename "$new_draft")"
    else
      resolved="$(resolve_request "${parsed%% *}" "${parsed#* }" "$work" "$start_anyway")"
    fi
    read -r request_state request_name request_blob <<<"$resolved"
  fi
  if [ "$versioned" = 1 ]; then
    # Every repo is checked before the first clone: a refusal leaves nothing behind.
    for repo in "${repos[@]}"; do
      src="$(source_repo "$repo")"
      require_start_source "$repo" "$src" "$base" "${branch%%/*}/"
    done
  fi
  for repo in "${repos[@]}"; do
    src="$(source_repo "$repo")"
    name="$(clone_name "$repo" "$src")"
    # An item of a type names the repository of its type: two items of one type open one clone.
    if [[ "${repo%/}" =~ ^custom/(pocs|tools)/[^/]+$ ]]; then
      if [ "$src" = "$root/${repo%/*}" ]; then
        echo "${repo%/}: a folder of the repository ${repo%/*} (clone $name)"
      else
        echo "attention: ${repo%/} is not in the repository of its type yet: aiwp update brings it (bash scripts/custom-repos.sh apply ${repo%/*})"
      fi
    fi
    case " ${opened_srcs[*]-} " in *" $src "*) continue ;; esac
    opened_srcs+=("$src")
    # A clone opened before the name had the whole path (the last folder only) is reused under its name.
    if [ ! -e "$work_root/$work/$name" ] && [ -e "$work_root/$work/${src##*/}" ] &&
      [ "$(git -C "$work_root/$work/${src##*/}" config --get aiwp.source 2>/dev/null)" = "$src" ]; then
      name="${src##*/}"
    fi
    clone="$work_root/$work/$name"
    case "$src" in
      "$root/projects/"*) reset_at+=("${src#"$root"/projects/}=$clone") ;;
      *) reset_at+=("${src#"$root"/}=$clone") ;;
    esac
    case "$src/" in "$root/projects/"*) state_note "${src#"$root"/projects/}" ;; esac
    [ "$src" != "$root/${repo%/}" ] || custom_tag_note "${repo%/}"
    if [ -e "$clone" ]; then
      [ "$(git -C "$clone" config --get aiwp.source 2>/dev/null)" = "$src" ] || die 1 ".work/clones/$work/$name exists and is not a clone of $repo"
      out="$(git -C "$clone" config --get aiwp.branch 2>/dev/null || true)"
      [ "$out" = "$branch" ] || die 1 ".work/clones/$work/$name is open already on ${out:-another branch}, not $branch: use another <work>"
      # An old clone, or one whose hooks were removed, gets them back (scripts/lib/flow-hooks.sh).
      write_hooks "$clone"
      # A session that opens a clone again (it resumes the work of another session) becomes its owner.
      own_clone "$clone"
      echo "path: .work/clones/$work/$name (already open)"
      continue
    fi
    mkdir -p "$work_root/$work"
    git clone -q --local --no-checkout "$src" "$clone"
    url="$(git -C "$src" remote get-url origin 2>/dev/null || true)"
    git -C "$clone" config aiwp.source "$src"
    git -C "$clone" config aiwp.branch "$branch"
    own_clone "$clone"
    [ -z "$fix_work" ] || git -C "$clone" config aiwp.fix "$fix_work"
    # With no remote, origin is projects/<repo> itself: its branches are the clone's tracking refs.
    start_repo="$clone"
    start_remote=origin
    if [ -n "$url" ]; then
      git -C "$clone" remote set-url origin "$url"
      # The tracking refs of a local clone are the branches of projects/<repo>, not of the remote: drop them, so that
      # "on the remote" always means what the remote really has.
      git -C "$clone" for-each-ref --format='%(refname)' refs/remotes/origin | while IFS= read -r ref; do
        git -C "$clone" update-ref -d "$ref"
      done
      if ! fetch_start_refs "$clone" "$base" "$versioned" "$upper"; then
        if [ "$versioned" = 1 ]; then
          # A fix starts from a version of the remote only: never from a local branch that may be behind it.
          drop_clone "$clone"
          die 1 "could not fetch $base from the remote of $repo: a ${branch%%/*}/ branch starts from the last version of $base of the remote; nothing was created for $repo"
        fi
        echo "attention: could not fetch $base from the remote of $repo; the branch starts from the local $base"
        start_repo="$src"
        start_remote=""
      fi
    else
      echo "attention: $repo has no remote; the branch is pushed to projects/$repo itself, not off the machine"
    fi
    if ! out="$(flow start --repo "$start_repo" --remote "$start_remote" --kind "$(flow kind "$repo")" "$branch" 2>&1)"; then
      drop_clone "$clone"
      die 1 "$repo: ${out#refused: }; nothing was created for $repo"
    fi
    read -r base start from <<<"$out"
    git -C "$clone" config aiwp.base "$base"
    # The fix base of the migration records (open_migration): the commit of qa or main the fix starts from.
    [ "$versioned" = 0 ] || git -C "$clone" config aiwp.start "$(git -C "$clone" rev-parse "$start^{commit}")"
    case "$from" in
      # custom/, a POC or a tool with no developer yet (aiwp update adopts the flow there, creating it): its branch
      # starts from main, as before the flow, with no attention.
      pre-adoption) [ "${repo%%/*}" = custom ] || echo "attention: $repo has no developer (the git flow is not adopted there yet): $branch starts from main, its base until then" ;;
      tag=*) echo "start: $branch starts from the last version of $base, ${from#tag=} ($(git -C "$clone" rev-parse --short "$start"))" ;;
      *) [ "$versioned" = 0 ] || echo "start: $branch starts from the tip of $base, which has no version tag yet ($(git -C "$clone" rev-parse --short "$start"))" ;;
    esac
    resumed=0
    if git -C "$clone" ls-remote --exit-code origin "refs/heads/$branch" >/dev/null 2>&1; then
      if [ "$resume" = 0 ]; then
        drop_clone "$clone"
        die 1 "$branch already exists on the remote of $repo: choose another --branch (or --resume to go on with it)"
      fi
      if ! timeout 120 git -C "$clone" fetch -q origin "+refs/heads/$branch:refs/remotes/origin/$branch" 2>/dev/null; then
        drop_clone "$clone"
        die 1 "could not fetch $branch from the remote of $repo: nothing was created for $repo"
      fi
      start="origin/$branch"
      resumed=1
    elif [ "$resume" = 1 ]; then
      echo "attention: $branch is not on the remote of $repo: it starts from $base"
    fi
    git -C "$clone" checkout -q -b "$branch" "$start"
    # A resumed branch is already on the remote: the lease of the next push is its sha there.
    [ "$resumed" = 0 ] || git -C "$clone" config aiwp.pushed "$(git -C "$clone" rev-parse HEAD)"
    git -C "$clone" branch -q --unset-upstream 2>/dev/null || true
    if [ "$versioned" = 1 ]; then
      # git clone --local made a local copy of the checked-out developer: a fix clone holds only its fix branch, so
      # no developer work is at hand there, and close never sees that copy as commits off the remote.
      git -C "$clone" for-each-ref --format='%(refname:short)' refs/heads | while IFS= read -r ref; do
        [ "$ref" = "$branch" ] || git -C "$clone" branch -q -D "$ref"
      done
    fi
    write_hooks "$clone"
    copy_env_files "$src" "$clone"
    if [ "$resumed" = 1 ]; then
      echo "resumed: $branch from the remote ($(git -C "$clone" rev-parse --short HEAD))"
    elif push_branch "$clone" >/dev/null; then
      echo "pushed: $branch"
    else
      echo "attention: the first push of $branch failed; run: bash scripts/aiwp-cmds.sh push $work/$name"
    fi
    echo "path: .work/clones/$work/$name"
  done
  [ "$versioned" = 0 ] || open_migration "$work"
  [ -n "$request" ] || return 0
  # Only once every clone is open: a failed open leaves no request in doing/. Already in doing (open again): no move.
  case "$request_state" in
    pending) request_to_doing "$request_name" "$work" "$branch" "${repos[*]}" "$request_blob" "$start_anyway" ;;
    new) request_to_doing "$request_name" "$work" "$branch" "${repos[*]}" "$request_blob" 0 "$new_draft" ;;
  esac
  # A step done whose sha the work branch does not hold (a work discarded, a new branch from the base) runs again.
  open_steps_reset "$request_name" "${reset_at[@]}"
  # Every move of this open, in one push to developer of custom/.
  custom_txn_publish "the clones stay open: run the same open again, or close them with bash scripts/aiwp-cmds.sh close $work --discard"
  [ "$request_state" != doing ] || open_started_work "$request_name" "$work"
  printf 'custom/requests/doing/%s.md\n' "$request_name" >"$work_root/$work/.request"
  echo "request: custom/requests/doing/$request_name.md (in progress in .work/clones/$work)"
}

# The migration records of the fix of a work (python3 -I scripts/flow-migration.py --help), once every clone of the
# open is: its entry in custom/migration/index.json and the skeleton of its guides (migration_create of
# scripts/lib/flow-migration.sh, from the fix clones of the work and the base each recorded in aiwp.start), committed
# alone in custom/ and pushed with it. A facilitator, never a block: a missing script, no custom/ repository or a
# refused write is an attention: line, and the open stands.
open_migration() {
  local work="$1" rc=0
  if [ ! -r "$root/scripts/flow-migration.py" ] || [ ! -r "$root/scripts/lib/flow-migration.sh" ]; then
    echo "attention: migration: scripts/flow-migration.py or scripts/lib/flow-migration.sh not found: no migration record of $work"
    return 0
  fi
  if [ "$(git -C "$custom_checkout" rev-parse --show-toplevel 2>/dev/null)" != "$(physical "$custom_checkout" || true)" ]; then
    echo "attention: migration: custom/ is not a git repo: no migration record of $work"
    return 0
  fi
  # shellcheck source=lib/flow-migration.sh
  . "$root/scripts/lib/flow-migration.sh"
  MIGRATION_TRAILER=""
  [ -z "${CLAUDECODE:-}" ] || MIGRATION_TRAILER="[#automatic-agent-commit]"
  migration_create "$root" "$root/scripts/flow-migration.py" "$custom_checkout" migration "$work" 2>&1 || rc=$?
  if [ "$rc" -ne 0 ]; then
    echo "attention: migration: the record of $work was not written (above); the open stands"
    return 0
  fi
  # The migration records are no move of the index of custom/: committed in the checkout, pushed from it.
  if [ -n "$MIGRATION_COMMIT" ]; then
    if ! declare -F index_push >/dev/null; then
      # shellcheck source=lib/index-driver.sh
      . "$root/scripts/lib/index-driver.sh"
    fi
    index_push "$custom_checkout" "$root/scripts/index.py" "$custom_checkout" custom/ "$MIGRATION_COMMIT" || true
  fi
}

# run: the command in the clone.
# run: the command in the clone through the execution record of its work branch (scripts/run-record.py run --help):
# its output and exit code as they are, its output also in a log and its step (with --level and --class, passed
# through as they are) in .work/logs/<id>/request-steps.json. With no run-record.py, the command as it is.
cmd_run() {
  local usage="usage: run <work>/<clone> [--level 1|2|3|4|production] [--class <class>] -- <command>..." target clone base record
  local options=()
  [ $# -ge 1 ] || die 2 "$usage"
  target="$1"
  shift
  while [ $# -gt 0 ] && [ "$1" != "--" ]; do
    case "$1" in
      --level | --class)
        [ $# -ge 2 ] || die 2 "$usage"
        options+=("$1" "$2")
        shift 2
        ;;
      *) die 2 "$usage" ;;
    esac
  done
  [ $# -ge 2 ] || die 2 "$usage"
  shift
  clone="$(clone_path "$target")"
  cd "$clone"
  record="$root/scripts/run-record.py"
  [ -f "$record" ] || exec "$@"
  if [ ! -f "$clone/.work-branch-hash" ]; then
    base="$(git -C "$clone" config --local --get aiwp.base 2>/dev/null || true)"
    python3 -I -B "$record" init --root "$root" --clone "$clone" --base "$base" >/dev/null 2>&1 || true
  fi
  exec python3 -I -B "$record" run --root "$root" --clone "$clone" --script "$1" ${options[@]+"${options[@]}"} -- "$@"
}

# The session that owns a clone: the Claude Code session whose open made it or opened it again, kept in the clone's own
# configuration (aiwp.session), so parallel sessions share no file. Only the Stop hook of that session asks for its push.
# Outside a session (a terminal: no CLAUDE_CODE_SESSION_ID) the owner stays as it is; a clone with none only warns.
own_clone() {
  local clone="$1" id="${CLAUDE_CODE_SESSION_ID:-}"
  [[ "$id" =~ ^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$ ]] || return 0
  git -C "$clone" config aiwp.session "$id"
}

# Prints the commits of HEAD (detached included) and of the local branches that no remote-tracking ref of origin has (the tracking refs are the remote's own:
# open drops the ones a local clone copies from projects/).
off_remote() {
  local clone="$1"
  git -C "$clone" rev-list HEAD --branches --not --remotes=origin 2>/dev/null || true
}

# Prints the status lines of one clone.
clone_status() {
  local clone="$1" branch base ahead off dirty owner
  branch="$(git -C "$clone" config --get aiwp.branch || echo '?')"
  base="$(git -C "$clone" config --get aiwp.base || echo '?')"
  ahead="$(git -C "$clone" rev-list --count "origin/$base..refs/heads/$branch" 2>/dev/null || echo '?')"
  off="$(off_remote "$clone" | grep -c . || true)"
  dirty="$(git -C "$clone" status --porcelain | wc -l | tr -d ' ')"
  owner="$(git -C "$clone" config --local --get aiwp.session 2>/dev/null || echo none)"
  printf '%s  branch=%s base=%s ahead=%s not-pushed=%s uncommitted=%s owner=%s\n' "${clone#"$root"/}" "$branch" "$base" "$ahead" "$off" "$dirty" "$owner"
}

# Runs scripts/agent-copy.py, the Docker work of the task copies.
agent_copy() {
  python3 -I "$root/scripts/agent-copy.py" "$@"
}

# Prints the override file of a clone's copy: .work/clones/<work>/agent-<clone>.compose.yaml.
copy_override() {
  local clone="$1"
  echo "$(dirname "$clone")/agent-${clone##*/}.compose.yaml"
}

# Prints the group recorded in an override file (its name: line), or nothing.
override_group() {
  [ -f "$1" ] || return 0
  sed -n 's/^name: "\(agent_[0-9a-z_-]*\)"$/\1/p' "$1" | head -n 1
}

# Prints the copy group of a clone: the one its override file records, else agent_<MMDD>-<slug> of its work, else
# (another clone of the work records that name) agent_<MMDD>-<slug>--<clone>: a work slug never holds --, so the
# group of a second clone never takes the name of another work's group.
copy_group() {
  local clone="$1" work name base other suffix
  work="$(basename "$(dirname "$clone")")"
  name="${clone##*/}"
  base="$(override_group "$(copy_override "$clone")")"
  [ -z "$base" ] || { echo "$base"; return 0; }
  base="agent_${work:5:2}${work:8:2}-${work:11}"
  for other in "$(dirname "$clone")"/agent-*.compose.yaml; do
    [ -f "$other" ] && [ "$other" != "$(copy_override "$clone")" ] || continue
    if [ "$(override_group "$other")" = "$base" ]; then
      suffix="$(printf '%s' "$name" | tr '[:upper:]' '[:lower:]' | tr -c 'a-z0-9-' '-')"
      echo "$base--${suffix#-}"
      return 0
    fi
  done
  echo "$base"
}

# Prints the "copy:" lines of one clone (its groups, state, ports). Docker not reachable: "Docker: not reachable", once
# per run (docker_down records it).
docker_down=0
copies_status() {
  local clone="$1" args group out rc=0 state ports
  [ "$docker_down" -eq 0 ] || return 0
  args=(--under "$clone")
  group="$(override_group "$(copy_override "$clone")")"
  [ -z "$group" ] || args+=(--group "$group")
  command -v docker >/dev/null 2>&1 && command -v python3 >/dev/null 2>&1 || rc=3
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

# Prints one "stale:" line per file of custom/requests/doing/ that no work of .work/clones/ records.
stale_requests() {
  local f rel
  for f in "$custom_root/requests/doing"/*; do
    [ -f "$f" ] || continue
    rel="custom/requests/doing/${f##*/}"
    [ -z "$(works_recording "$rel")" ] || continue
    echo "stale: $rel (no open work records it: /request ${f##*/} resumes it or starts over)"
  done
}

# status: every work, or one, with the request it records and each clone with its Docker copy groups; with no work
# given, the stale requests of custom/requests/doing/ last.
cmd_status() {
  local works=() work clone found=0 rel
  if [ $# -ge 1 ]; then works=("$work_root/$1"); else works=("$work_root"/*); fi
  for work in "${works[@]}"; do
    [ -d "$work" ] || continue
    rel="$(work_request "${work##*/}")"
    if [ -n "$rel" ]; then
      if [ -f "$root/$rel" ]; then
        echo ".work/clones/${work##*/}  request=$rel"
      else
        echo ".work/clones/${work##*/}  request=$rel (missing)"
      fi
    fi
    for clone in "$work"/*/; do
      [ -d "$clone/.git" ] || continue
      found=1
      clone_status "${clone%/}"
      copies_status "${clone%/}"
      playground_status "$root/.work/playgrounds/${work##*/}/$(basename "$clone")" "  "
    done
  done
  [ "$found" -eq 1 ] || echo "no clone under .work/clones/${1:-}"
  [ $# -ge 1 ] && return 0
  for clone in "$root/.work/playgrounds/final"/*/; do playground_status "${clone%/}" ""; done
  stale_requests
}

# Destroys the copy groups of the clones given (their override files' groups and the agent_ projects whose compose
# folder lies in them). Prints what happened; returns non-zero when a group could not be destroyed or Docker is not
# reachable. Another project is never touched (scripts/agent-copy.py destroy).
destroy_copies() {
  local args=() clone group
  for clone in "$@"; do
    group="$(override_group "$(copy_override "$clone")")"
    [ -z "$group" ] || args+=("$group")
    args+=(--under "$clone")
  done
  [ "${#args[@]}" -gt 0 ] || return 0
  command -v docker >/dev/null 2>&1 || { echo "Docker: not reachable: no copy destroyed"; return 1; }
  agent_copy destroy "${args[@]}" 2>&1
}

# Runs scripts/playground.py, the playground of a project run without Docker.
playground() {
  python3 -I "$root/scripts/playground.py" "$@"
}

# Stops and deletes the playgrounds of a work (every clone) or of one clone: .work/playgrounds/<work>[/<clone>]/. Returns
# non-zero when one could not be stopped or deleted.
destroy_playgrounds() {
  local work="$1" clone="${2:-}" folder rc=0
  [ -d "$root/.work/playgrounds/$work" ] || return 0
  for folder in "$root/.work/playgrounds/$work"/*/; do
    folder="${folder%/}"
    [ -d "$folder" ] || continue
    [ -z "$clone" ] || [ "${folder##*/}" = "$clone" ] || continue
    playground stop --root "$root" --folder "$folder" --delete || rc=1
  done
  [ -n "$clone" ] || rmdir "$root/.work/playgrounds/$work" 2>/dev/null || true
  return "$rc"
}

# Prints the "playground:" line of a playground folder, after the indent $2, when the folder has one.
playground_status() {
  local folder="$1" indent="$2" line
  [ -f "$folder/playground.json" ] || return 0
  line="$(playground status --root "$root" --folder "$folder" 2>/dev/null)" || line="playground: ${folder#"$root"/}: its state cannot be read"
  printf '%s%s\n' "$indent" "$line"
}

# Prints the playground folder of a target: .work/playgrounds/<work>/<clone> for a clone (its folder need not exist), else
# .work/playgrounds/final/<clone name> for a repo of projects/ (billing/billing-api -> final/billing--billing-api).
playground_folder() {
  local given="${1%/}" work clone
  if is_clone_arg "$given"; then
    case "$given" in /*) given="${given#"$work_root"/}" ;; *) given="${given#.work/clones/}" ;; esac
    work="${given%%/*}"
    clone="${given#*/}"
    [[ "$clone" =~ ^[A-Za-z0-9_-][A-Za-z0-9._-]*$ ]] || die 2 "not a clone of .work/clones/<work>/: $1"
    echo "$root/.work/playgrounds/$work/$clone"
    return 0
  fi
  case "$given" in /* | *..* | '' | custom | -*) die 2 "the playground runs <work>/<clone> or a repo of projects/: $1" ;; esac
  given="${given#./}"
  echo "$root/.work/playgrounds/final/${given//\//--}"
}

# playground: the project run without Docker (box C, option 2): scripts/playground.py in .work/playgrounds/.
cmd_playground() {
  local usage="usage: playground <work>/<clone> | <repo> [-- <docker compose options>...] | --stop <target> | --destroy <target> | --status [<target>]"
  local target source folder
  command -v python3 >/dev/null 2>&1 || die 1 "python3 not found"
  case "${1:-}" in
    --stop | --destroy)
      [ $# -eq 2 ] || die 2 "$usage"
      folder="$(playground_folder "$2")"
      if [ "$1" = --stop ]; then
        playground stop --root "$root" --folder "$folder"
      else
        playground stop --root "$root" --folder "$folder" --delete
      fi
      ;;
    --status)
      [ $# -le 2 ] || die 2 "$usage"
      if [ $# -eq 2 ]; then
        playground status --root "$root" --folder "$(playground_folder "$2")" --detail
      else
        playground status --root "$root"
      fi
      ;;
    '' | -*) die 2 "$usage" ;;
    *)
      target="${1%/}"
      shift
      [ $# -eq 0 ] || [ "$1" = "--" ] || die 2 "$usage"
      [ $# -eq 0 ] || shift
      if is_clone_arg "$target"; then
        source="$(clone_path "$target")"
      else
        source="$(final_folder "$target")"
      fi
      folder="$(playground_folder "$target")"
      exec python3 -I "$root/scripts/playground.py" start --root "$root" --source "$source" --folder "$folder" \
        --target "$target" -- "$@"
      ;;
  esac
}

# Deletes the work branch of a clone on its remote (close --start-over), with the lease of the sha this clone pushed
# last: a commit pushed there from elsewhere is never deleted. Never a base. Returns 1 when the branch stays.
delete_remote_branch() {
  local clone="$1" branch pushed rc=0
  branch="$(git -C "$clone" config --get aiwp.branch)" || { echo "refused: ${clone##*/} is not a clone made by open" >&2; return 1; }
  if [[ "$branch" =~ $protected_re ]] || [[ "${branch#*/}" =~ $protected_re ]]; then
    echo "refused: ${clone##*/}: $branch is a base and is never deleted" >&2
    return 1
  fi
  timeout 60 git -C "$clone" ls-remote --exit-code origin "refs/heads/$branch" >/dev/null 2>&1 || rc=$?
  case "$rc" in
    0) ;;
    2) echo "not on the remote: $branch (${clone##*/})"; return 0 ;;
    *) echo "refused: ${clone##*/}: the remote cannot be read; $branch stays" >&2; return 1 ;;
  esac
  pushed="$(git -C "$clone" config --get aiwp.pushed || true)"
  if timeout 120 git -C "$clone" push -q --force-with-lease="refs/heads/$branch:$pushed" origin ":refs/heads/$branch" >/dev/null 2>&1; then
    git -C "$clone" update-ref -d "refs/remotes/origin/$branch" 2>/dev/null || true
    echo "deleted on the remote: $branch (${clone##*/})"
  else
    echo "refused: ${clone##*/}: $branch could not be deleted on the remote (a commit pushed there from elsewhere, or the remote refused); it stays" >&2
    return 1
  fi
}

# Prints what closing the work folder .work/clones/<work> would lose, one "  <clone>: <what>" line each (nothing when
# nothing would be lost): a change, a stash or a local commit off the remote in a clone, a work branch not in the base
# of its source repo, an entry of the folder that is no clone made by open (the gate files, the request record, the
# effort-ladder counter, attempts.json, and the copy files aside). A way-down clone of a fix whose step the base took
# by a squash holds the commit of the base that holds that step (aiwp.held, recorded by bugfix down from the descent
# tag, never by content): that commit in the base counts as its branch there. Read only. The one check of close and
# of _close-check (the close of the works of a fix, scripts/lib/flow-down.sh).
close_losses() {
  local work="$1" entry clone src base branch held
  for entry in "$work_root/$work"/* "$work_root/$work"/.[!.]*; do
    [ -e "$entry" ] || continue
    case "${entry##*/}" in gate-*.md | .gate-* | .request | attempts.json | agent-*.compose.yaml | agent-*.ports.env) continue ;; esac
    if [ ! -d "$entry/.git" ] || ! git -C "$entry" config --get aiwp.branch >/dev/null; then
      echo "  ${entry##*/}: not a clone made by open"
      continue
    fi
    clone="$entry"
    branch="$(git -C "$clone" config --get aiwp.branch)"
    src="$(git -C "$clone" config --get aiwp.source || echo '')"
    base="$(git -C "$clone" config --get aiwp.base || echo developer)"
    [ -z "$(git -C "$clone" status --porcelain)" ] || echo "  ${clone##*/}: files changed and not committed"
    [ -z "$(git -C "$clone" stash list)" ] || echo "  ${clone##*/}: a stash"
    [ -z "$(off_remote "$clone")" ] || echo "  ${clone##*/}: commits not on the remote"
    held="$(git -C "$clone" config --get aiwp.held 2>/dev/null || true)"
    if [ -z "$src" ] || ! git -C "$clone" rev-parse -q --verify "refs/heads/$branch" >/dev/null ||
      ! git -C "$src" merge-base --is-ancestor "$(git -C "$clone" rev-parse "refs/heads/$branch")" "$base" 2>/dev/null; then
      [ -n "$src" ] && [ -n "$held" ] && git -C "$src" merge-base --is-ancestor "$held" "$base" 2>/dev/null ||
        echo "  ${clone##*/}: $branch is not in $base of ${src#"$root"/}"
    fi
  done
}

# _close-check <work>...: read only, the check of close on each work folder given (close_losses), all or none: every
# one passes, one "close: <work>" line each, exit 0; any would lose something, its "refused: closing
# .work/clones/<work> would lose:" line and close's lines under it, for each such work, and exit 1. Never closes
# anything: the close of the works of a fix (bugfix down at "fix done", scripts/lib/flow-down.sh) runs the footer,
# then close <work> of each line.
cmd_close_check() {
  local work problems out="" failed=0
  [ $# -gt 0 ] || die 2 "usage: _close-check <work>..."
  for work in "$@"; do
    [[ "$work" =~ $work_re ]] || die 2 "usage: _close-check <work>..."
    [ -d "$work_root/$work" ] || die 1 "not found: .work/clones/$work"
  done
  for work in "$@"; do
    problems="$(close_losses "$work")"
    if [ -n "$problems" ]; then
      failed=1
      printf 'refused: closing .work/clones/%s would lose:\n%s\n' "$work" "$problems"
    else
      out+="close: $work"$'\n'
    fi
  done
  [ "$failed" -eq 0 ] || return 1
  printf '%s' "$out"
}

# close: delete a work folder when nothing in it would be lost (close_losses). With --discard the request the work
# records goes back to pending; with --start-over the remote work branches go first and the request stays in doing/.
cmd_close() {
  local work="" discard=0 start_over=0 entry clone problems="" clones rel="" name="" failed=0 file status
  while [ $# -gt 0 ]; do
    case "$1" in
      --discard) discard=1 ;;
      --start-over) start_over=1 ;;
      *) [ -z "$work" ] && [[ "$1" != -* ]] || die 2 "usage: close <work> [--discard [--start-over]]"; work="$1" ;;
    esac
    shift
  done
  [[ "$work" =~ $work_re ]] || die 2 "usage: close <work> [--discard [--start-over]]"
  [ "$start_over" = 0 ] || [ "$discard" = 1 ] || die 2 "--start-over goes with --discard: close <work> --discard --start-over"
  [ -d "$work_root/$work" ] || die 1 "not found: .work/clones/$work"
  problems="$(close_losses "$work")"
  if [ -n "$problems" ] && [ "$discard" -eq 0 ]; then
    printf 'refused: closing .work/clones/%s would lose:\n%s\n' "$work" "$problems" >&2
    echo "run the gate, push, or close with --discard to delete it anyway (remote branches stay)" >&2
    exit 1
  fi
  # The request the work records: checked before anything is deleted, on developer of custom/ (the clone of custom/
  # of this close, where its move is made).
  rel="$(work_request "$work")"
  name="${rel#custom/requests/doing/}"
  name="${name%.md}"
  if [ -n "$rel" ] && [ "$discard" -eq 1 ]; then
    require_custom_index
    custom_txn_open "nothing was deleted"
    if [ -f "$custom_root/requests/doing/$name.md" ]; then
      require_committed_request "requests/doing/$name.md"
      if [ "$start_over" -eq 0 ]; then
        [ ! -e "$custom_root/requests/to-do/$name.md" ] ||
          die 1 "refused: custom/requests/to-do/$name.md exists on developer of custom/, so $rel cannot go back there: rename one of them first; nothing was deleted"
        read -r status _ < <(request_entry "$name" "nothing was deleted") || exit 1
        [ "$status" = doing ] ||
          die 1 "refused: request:$name is $status in the index of custom/, not doing, so it cannot go back to to-do: bash scripts/aiwp-cmds.sh index check; nothing was deleted"
      fi
    else
      echo "attention: $rel is not in doing/ on developer of custom/ (moved or deleted): no request to move"
      rel=""
    fi
  fi
  clones=()
  for entry in "$work_root/$work"/*/; do
    [ -d "$entry.git" ] && clones+=("${entry%/}")
  done
  if [ "$start_over" -eq 1 ]; then
    # The remote work branches go first: one that stays keeps the folder, so the close can run again.
    for clone in ${clones[@]+"${clones[@]}"}; do delete_remote_branch "$clone" || failed=1; done
    [ "$failed" -eq 0 ] || die 1 "refused: a remote work branch of .work/clones/$work stays (above); the folder is kept"
  fi
  # The move of the request, committed in the clone of custom/ and pushed before the folder goes: a refused push keeps
  # the folder, so the close can run again.
  if [ -n "$rel" ] && [ "$discard" -eq 1 ]; then
    if [ "$start_over" -eq 1 ]; then
      file="$custom_root/requests/doing/$name.md"
      # Only a "## Stopped" section no "Discarded on" line follows yet: the next reader must not resume from it.
      if awk '/^## Stopped/ { s = NR } /^Discarded on [0-9-]+: started over\.$/ { d = NR } END { exit !(s > d) }' "$file"; then
        printf '\nDiscarded on %s: started over.\n' "$(date +%Y-%m-%d)" >>"$file"
        commit_custom_only "chore(requests): start over $name" \
          "- .work/clones/$work discarded with its remote work branches; the request stays in doing/" "requests/doing/$name.md" ||
          die 1 "the commit of $rel failed: nothing pushed; the folder is kept: run the same close again"
      fi
    else
      commit_move "$name" doing to-do "chore(requests): put back $name"$'\n\n'"- .work/clones/$work discarded: the request is pending again" \
        "the folder is kept and the request stays in doing/: run the same close again"
    fi
    custom_txn_publish "the folder .work/clones/$work is kept and the request stays in doing/: run the same close again"
  fi
  [ "${#clones[@]}" -eq 0 ] || destroy_copies "${clones[@]}" || echo "attention: a copy group of .work/clones/$work was not destroyed (above); the folder goes anyway"
  destroy_playgrounds "$work" || echo "attention: a playground of .work/playgrounds/$work was not destroyed (above); the folder goes anyway"
  rm -rf "${work_root:?}/$work"
  echo "closed: .work/clones/$work"
  if [ -z "$rel" ]; then
    return 0
  elif [ "$discard" -eq 0 ]; then
    [ ! -f "$root/$rel" ] || echo "attention: $rel is still in doing/: /merge moves it to dev/ (bash scripts/aiwp-cmds.sh merged); status lists it as stale until then"
  elif [ "$start_over" -eq 1 ]; then
    echo "request: $rel stays in doing/: open the new clone with the same --branch and --request $name"
  else
    echo "request: custom/requests/to-do/$name.md (pending again)"
  fi
}

# merged <work>/<clone> [--request <name>]: /merge step 8, once phase 2 merged the clone. The request (the one the work
# records, else --request) goes to dev with its Execution block, written in its file in the checkout of custom/, and
# records the repo of the clone with the sha phase 1 judged (repos), in one commit made in a clone of custom/ on
# developer (custom_txn_open) and checked by index shape, then pushed from it to developer of custom/; its body names
# the work. On developer of custom/ already in dev or beyond by another work (no merged commit of it there names this
# work): said, nothing committed, exit 0 (index-moves-in-branch AC-5).
cmd_merged() {
  local clone="" spec="" work cname src base branch kind sha repo status path from rel out scan="-" written repos msg
  local after="nothing was changed" rc=0 paths=() gate_record
  while [ $# -gt 0 ]; do
    case "$1" in
      --request) [ $# -ge 2 ] && [ -n "$2" ] || die 2 "--request needs a name"; spec="$2"; shift ;;
      -*) die 2 "usage: merged <work>/<clone> [--request <name>]" ;;
      *) [ -z "$clone" ] || die 2 "usage: merged <work>/<clone> [--request <name>]"; clone="$1" ;;
    esac
    shift
  done
  [ -n "$clone" ] || die 2 "usage: merged <work>/<clone> [--request <name>]"
  clone="$(clone_path "$clone")"
  work="$(basename "$(dirname "$clone")")"
  cname="${clone##*/}"
  src="$(git -C "$clone" config --get aiwp.source)" || die 1 "not a clone made by open: $work/$cname"
  base="$(git -C "$clone" config --get aiwp.base)" || die 1 "the clone records no base: $work/$cname"
  branch="$(git -C "$clone" config --get aiwp.branch)" || die 1 "the clone records no branch: $work/$cname"
  kind="$(flow type "$branch" 2>/dev/null)" || kind=""
  case "$kind" in
    fix-qa | fix-main | fix-qa-down | fix-main-down)
      die 1 "refused: $branch is a fix of $base or its way down: /bugfix records its request, never merged; $after" ;;
  esac
  # A request with more than one step and a step not done never goes to dev, whatever the gate did: checked first, so
  # the refusal names the next step (index_steps_done, scripts/lib/index-driver.sh), on developer of custom/.
  rel="$spec"
  [ -n "$rel" ] || rel="$(work_request "$work")"
  rel="${rel#custom/requests/doing/}"
  rel="${rel#request:}"
  rel="${rel%.md}"
  if [ -n "$rel" ] && [[ "$rel" =~ $request_re ]]; then
    require_custom_index
    custom_txn_open "$after"
    # A request /merge itself wrote in the checkout (its file in to-do/ not committed there) is brought into the clone
    # first, as open's add (committed below, once the gate's record is checked).
    if [ -f "$custom_checkout/requests/to-do/$rel.md" ] && ! checkout_clean "requests/to-do/$rel.md"; then
      scan="$(pending_request "$rel" "$after")" || exit 1
    fi
    index_steps_done "$root/scripts/index.py" "$custom_root" "$rel" /request || exit 1
  fi
  # The record of phase 1: the one of a phase 2 still to run or resume, else the one a passed phase 2 kept.
  gate_record=".gate-$cname"
  [ -f "$work_root/$work/$gate_record" ] || gate_record=".gate-$cname.merged"
  [ -f "$work_root/$work/$gate_record" ] ||
    die 1 "phase 1 of the gate has not passed for $work/$cname (no .work/clones/$work/.gate-$cname): nothing to record; $after"
  read -r sha _ <"$work_root/$work/$gate_record"
  [[ "$sha" =~ ^[0-9a-f]{40}$ ]] || die 1 ".work/clones/$work/$gate_record records no sha; $after"
  git -C "$src" merge-base --is-ancestor "$sha" "refs/heads/$base" 2>/dev/null ||
    git -C "$src" merge-base --is-ancestor "$sha" "refs/remotes/origin/$base" 2>/dev/null ||
    die 1 "$base of ${src#"$root"/} does not hold $sha yet: run phase 2 first (bash scripts/aiwp-cmds.sh gate --merge $work/$cname $sha); $after"
  case "$src" in
    "$root/projects/"*) repo="${src#"$root"/projects/}" ;;
    *) repo="${src#"$root"/}" ;;
  esac
  if [ -n "$spec" ]; then
    spec="${spec#request:}"
    spec="${spec%.md}"
  else
    rel="$(work_request "$work")"
    [ -n "$rel" ] || die 2 ".work/clones/$work records no request: give --request <name> (a request of to-do that never went through doing)"
    spec="${rel#custom/requests/doing/}"
    spec="${spec%.md}"
  fi
  [[ "$spec" =~ $request_re ]] || die 2 "--request names one request of the index of custom/: $spec"
  require_custom_index
  custom_txn_open "$after"
  if [ "$scan" = - ] && [ -f "$custom_checkout/requests/to-do/$spec.md" ] && ! checkout_clean "requests/to-do/$spec.md"; then
    scan="$(pending_request "$spec" "$after")" || exit 1
  fi
  [ "$scan" = - ] || commit_pending "$spec" "$scan" "written by /merge for .work/clones/$work/$cname" "$after"
  read -r status path < <(request_entry "$spec" "$after") || exit 1
  [ -n "$status" ] || exit 1
  case "$status" in
    to-do | doing) ;;
    dev | qa | main)
      if ! merged_by_work "$spec" "$work"; then
        echo "request:$spec was delivered by the other work ($status on developer of custom/): nothing committed; its file and entry stay as developer has them"
        return 0
      fi
      [ "$status" = dev ] || die 1 "refused: request:$spec is $status: merged records a request in to-do, doing or dev; $after"
      ;;
    *) die 1 "refused: request:$spec is $status: merged records a request in to-do, doing or dev; $after" ;;
  esac
  from="requests/$status/$spec.md"
  [ -f "$custom_root/$from" ] || die 1 "custom/$from not found: bash scripts/aiwp-cmds.sh index check; $after"
  # The Execution block /merge wrote in the checkout's file: brought into the clone (scanned for secrets first).
  import_request_file "$spec" "$from" "$after"
  written="$(git -C "$custom_root" hash-object -- "$from")"
  paths=(requests/index.json "requests/to-do/$spec.md" "requests/doing/$spec.md" "requests/dev/$spec.md")
  repos="$(index_cmd show "request:$spec" --json | python3 -I -c '
import json, sys
item = json.load(sys.stdin)["item"]
repo, sha = sys.argv[1], sys.argv[2]
repos = [r for r in item.get("repos") or [] if isinstance(r, dict) and r.get("name") != repo]
print(json.dumps(sorted(repos + [{"name": repo, "sha": sha}], key=lambda r: r["name"]), separators=(",", ":")))
' "$repo" "$sha")" || die 1 "the repos of request:$spec could not be read; $after"
  if [ "$status" != dev ]; then
    out="$(index_cmd move "request:$spec" dev 2>&1)" || die 1 "index move $spec dev refused: ${out#refused: }; $after"
  fi
  out="$(index_cmd set "request:$spec" "repos=$repos" 2>&1)" || die 1 "index set $spec repos= refused: ${out#refused: }; $after"
  msg="chore(requests): merged $spec into $base"$'\n\n'"- $repo at ${sha:0:12}, the commit phase 1 judged"$'\n'"- work: .work/clones/$work"
  [ "$written" = "$(git -C "$custom_root" rev-parse -q --verify "HEAD:$from" || true)" ] ||
    msg+=$'\n'"- the Execution block of the merge"
  commit_index "$msg" "request:$spec --to dev --set repos --edited" "${paths[@]}" || rc=$?
  case "$rc" in
    0) custom_txn_publish ;;
    3)
      echo "already: request:$spec is in dev with $repo at ${sha:0:12}: nothing to commit"
      return 0
      ;;
    *) die 1 "the commit of request:$spec into dev was refused (above): nothing committed or pushed, custom/ is as it was" ;;
  esac
  echo "request: custom/requests/dev/$spec.md (dev; $repo at ${sha:0:12})"
}

# Succeeds when a merged commit of request $1 on developer of custom/ names work $2 (its body line "- work:
# .work/clones/<work>"): this work delivered it, so another of its clones adds its repo, a later merge replaces its
# sha, or the same one runs again. Else another work did (merged, AC-5). No merged commit of it with a "- work:" line
# at all (each written before that line existed): succeeds, as merged did before (its repo's sha recorded).
merged_by_work() {
  local bodies
  bodies="$(git -C "$custom_root" log -F --format=%B --grep "chore(requests): merged $1 into " 2>/dev/null || true)"
  printf '%s\n' "$bodies" | grep -q '^- work: ' || return 0
  printf '%s\n' "$bodies" | grep -qxF -- "- work: .work/clones/$2"
}

# The open works as index status --works takes them, in JSON: per work of .work/clones/ that records a request (as
# status reads it), its work, that request, its clones and, when the store of session names knows the session of that
# request, its name and whether it runs (python3 -I -B scripts/index.py --help, status; scripts/session-rename.py
# works; it failing: the works without them).
works_json() {
  local work rel clone record works records=()
  for work in "$work_root"/*/; do
    work="${work%/}"
    rel="$(work_request "${work##*/}")"
    [ -n "$rel" ] || continue
    record="${work##*/}"$'\n'"$rel"
    for clone in "$work"/*/; do
      [ -d "${clone}.git" ] || continue
      clone="${clone%/}"
      record+=$'\n'"${clone##*/}"
    done
    records+=("$record")
  done
  works="$(python3 -I -c 'import json, sys
print(json.dumps([{"work": r.split("\n")[0], "request": r.split("\n")[1], "clones": r.split("\n")[2:]} for r in sys.argv[1:]]))' \
    ${records[@]+"${records[@]}"})"
  python3 -I -B "$root/scripts/session-rename.py" works "$works" 2>/dev/null || printf '%s\n' "$works"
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

# The index script on custom/ (bash scripts/aiwp-cmds.sh index).
index_cmd() { python3 -I -B "$root/scripts/index.py" --root "$custom_root" "$@"; }

# Fails, before anything changes, unless custom/ is a git repo whose paths given (relative to custom/) have no change
# left uncommitted: a commit of drop or archive then holds only what the script wrote.
require_clean_custom() {
  local dirty
  [ "$(git -C "$custom_root" rev-parse --show-toplevel 2>/dev/null)" = "$(physical "$custom_root" || true)" ] ||
    die 1 "custom/ is not a git repo (bash scripts/setup-claude.sh clones it); nothing was changed"
  dirty="$(git -C "$custom_root" status --porcelain --untracked-files=all -- "$@")"
  [ -z "$dirty" ] ||
    die 1 "custom/ has changes not committed in what this commit would hold (another session's?): $(printf '%s' "$dirty" | tr '\n' ';' | sed 's/;$//'); commit them by path first; nothing was changed"
}

# Writes custom/archive/README.md when it is missing; prints its path (relative to custom/) when it wrote it.
archive_readme() {
  [ ! -e "$custom_root/archive/README.md" ] || return 0
  mkdir -p "$custom_root/archive"
  cat >"$custom_root/archive/README.md" <<'README'
# Archive

What left the work: `requests/` (requests in production for more than the days of `/archive`), `plans/` (plans
promoted for more than those days) and `dropped/` (requests and plans dropped by `/request --drop` and
`/draft-prompt --drop`), each with its entry in `index.json`, written only by `scripts/index.py`.

Nothing here is read unless the person asks: no skill, rule or session lists these folders or opens their files on
its own. `/new-request --status --archive <days>` lists what was archived in the last days.
README
  echo "archive/README.md"
}

# drop <name> [--reason <text>] [--by <name>]: a request in to-do or a plan in planning goes to the archive's dropped/
# in a commit of the move alone, then its reason, its substitute and the references moved to it in a second commit;
# both made in a clone of custom/ on developer (custom_txn_open, which fetches every branch, so a request a work
# branch holds in doing is in doing) and pushed from it once. Refused with the reason, nothing changed: a request in
# doing (its clone open, or not), in dev, qa or main, a plan promoted.
cmd_drop() {
  local spec="" reason="" by="" has_reason=0 has_by=0 out kind name status path works scope source target readme
  local details=() paths=() lines=()
  while [ $# -gt 0 ]; do
    case "$1" in
      --reason) [ $# -ge 2 ] || die 2 "--reason needs a text"; reason="$2"; has_reason=1; shift ;;
      --by) [ $# -ge 2 ] || die 2 "--by needs a name"; by="$2"; has_by=1; shift ;;
      -*) die 2 "usage: drop <name> [--reason <text>] [--by <name>]" ;;
      *) [ -z "$spec" ] || die 2 "usage: drop <name> [--reason <text>] [--by <name>]"; spec="$1" ;;
    esac
    shift
  done
  [ -n "$spec" ] || die 2 "usage: drop <name> [--reason <text>] [--by <name>]"
  custom_txn_open
  require_clean_custom requests/index.json plans/index.json archive/index.json
  out="$(index_cmd show "$spec" --json 2>&1)" || [ "$?" -eq 1 ] || die 2 "${out#error: }"
  read -r kind name status path < <(printf '%s' "$out" | python3 -I -c '
import json, sys
item = json.load(sys.stdin)["item"]
print(item["kind"], item["name"], item["status"], item["path"])') || die 1 "the index could not be read: bash scripts/aiwp-cmds.sh index check"
  if [ "$kind" = request ]; then
    works="$(works_recording "custom/requests/doing/$name.md" | tr '\n' ' ')"
    [ -z "$works" ] ||
      die 1 "refused: request:$name is in progress in .work/clones/${works% } (its clone is open): a drop never deletes the work of another session; close it first (bash scripts/aiwp-cmds.sh close ${works%% *} --discard), then drop; nothing was changed"
  fi
  case "$kind:$status" in
    request:doing)
      die 1 "refused: request:$name is in doing: only a request in to-do drops (/request $name resumes it or starts it over); nothing was changed" ;;
    request:dev | request:qa | request:main)
      die 1 "refused: request:$name is in $status: its code already entered $status; nothing was changed" ;;
    plan:promoted)
      die 1 "refused: plan:$name is promoted (its request carries it): it goes to the archive by /archive; nothing was changed" ;;
  esac
  scope="requests"
  [ "$kind" = request ] || scope="plans"
  source="${path#custom/}"
  target="archive/dropped/$name.md"
  paths=("$scope/index.json" archive/index.json "$source" "$target")
  if [ "$status" != dropped ]; then require_clean_custom "$source"; fi
  index_cmd drop "$kind:$name" || exit $?
  git -C "$custom_root" add -A -- "${paths[@]}" || die 1 "git add failed in the clone of custom/: nothing changed in custom/"
  if ! git -C "$custom_root" diff --cached --quiet -- "${paths[@]}"; then
    commit_custom_only "chore($scope): drop $name" "- custom/$source -> custom/$target" "${paths[@]}" ||
      die 1 "the commit of the drop failed: nothing changed in custom/"
  fi
  [ "$has_reason" -eq 0 ] || details+=("reason=$(python3 -I -c 'import json, sys; print(json.dumps(sys.argv[1]))' "$reason")")
  [ "$has_by" -eq 0 ] || details+=("by=$by")
  [ "${#details[@]}" -eq 0 ] || index_cmd set "$kind:$name" "${details[@]}" ||
    die 1 "the reason or the substitute of $kind:$name was not recorded (above): nothing changed in custom/"
  readme="$(archive_readme)"
  paths=(archive/index.json)
  [ ! -e "$custom_root/requests/index.json" ] || paths+=(requests/index.json)
  [ -z "$readme" ] || paths+=("$readme")
  git -C "$custom_root" add -- "${paths[@]}" || die 1 "git add failed in the clone of custom/: nothing changed in custom/"
  # A line each: a $(...) per line would drop its newline and glue the lines.
  [ "$has_reason" -eq 0 ] || lines+=("- reason: $reason")
  [ "$has_by" -eq 0 ] || lines+=("- by: $by, the references to it moved there")
  [ -z "$readme" ] || lines+=("- the README of the archive")
  if ! git -C "$custom_root" diff --cached --quiet -- "${paths[@]}"; then
    commit_custom_only "chore($scope): record the drop of $name" "$(printf '%s\n' ${lines[@]+"${lines[@]}"})" \
      "${paths[@]}" || die 1 "the second commit of the drop failed: nothing changed in custom/"
  fi
  custom_txn_publish
}

# archive [--plans|--requests] [--days <n>]: the requests in main and the plans promoted for more than <n> days
# (default 7) go to the archive, listed first, in one commit made in a clone of custom/ on developer
# (custom_txn_open), pushed from it; nothing to archive: nothing committed.
cmd_archive() {
  local out kind name rel readme requests=0 plans=0 body="" paths=(archive/index.json) coll
  custom_txn_open
  require_clean_custom requests/index.json plans/index.json archive/index.json requests/main plans/promoted archive
  local rc=0
  out="$(index_cmd archive "$@" 2>&1)" || rc=$?
  [ "$rc" -eq 0 ] || { printf '%s\n' "$out" >&2; exit "$rc"; }
  if [ "$out" = "nothing to archive" ]; then
    echo "nothing to archive: nothing committed"
    return 0
  fi
  printf '%s\n' "$out"
  while read -r _ kind rel; do
    name="${kind#*:}"
    kind="${kind%%:*}"
    rel="${rel#custom/}"
    if [ "$kind" = request ]; then
      requests=$((requests + 1))
      paths+=("requests/main/$name.md" "$rel")
    else
      plans=$((plans + 1))
      paths+=("plans/promoted/$name.md" "$rel")
    fi
    body+="- $kind:$name -> custom/$rel"$'\n'
  done < <(printf '%s\n' "$out" | grep '^archived: ')
  for coll in requests plans; do [ ! -e "$custom_root/$coll/index.json" ] || paths+=("$coll/index.json"); done
  readme="$(archive_readme)"
  if [ -n "$readme" ]; then paths+=("$readme"); body+="- the README of the archive"$'\n'; fi
  git -C "$custom_root" add -A -- "${paths[@]}" || die 1 "git add failed in the clone of custom/: nothing changed in custom/"
  commit_custom_only "chore(archive): archive $requests requests and $plans plans" "${body%$'\n'}" "${paths[@]}" ||
    die 1 "the commit of the archive failed: nothing changed in custom/"
  custom_txn_publish
}

# Succeeds when an argument names a clone of .work/clones/: <work>/<clone>, .work/clones/<work>/<clone> or its absolute path.
is_clone_arg() {
  local given="${1#.work/clones/}"
  case "$1" in /*) given="${1#"$work_root"/}" ;; esac
  [[ "${given%%/*}" =~ $work_re ]] && [[ "$given" == */* ]]
}

# The Docker network check before a publication (scripts/docker-network.py guard --point $1): exit 3 with box C while
# a Docker network or address pool collides with a network of this machine; nothing is created then.
network_guard() {
  local rc=0
  CLAUDE_PROJECT_DIR="$root" python3 -I "$root/scripts/docker-network.py" guard --point "$1" || rc=$?
  case "$rc" in
    0) ;;
    3) echo "blocked: nothing published (the Docker network check fails)" >&2; exit 3 ;;
    *) die 1 "the Docker network check could not run (exit $rc): nothing published" ;;
  esac
}

# The check after a publication: a network of compose project $2 that collides with a network of this machine takes the
# project down at once, with the command after them ($3...), and box C is printed. Returns 3 then, else 0.
network_recheck() {
  local point="$1" project="$2" rc=0
  shift 2
  CLAUDE_PROJECT_DIR="$root" python3 -I "$root/scripts/docker-network.py" guard --point "$point" --project "$project" || rc=$?
  [ "$rc" -eq 3 ] || return 0
  echo "blocked: a network of $project collides with a network of this machine: $project goes down now" >&2
  "$@" || echo "attention: $project could not be taken down: stop it by hand (docker compose -p $project down) before anything else" >&2
  return 3
}

# Prints the compose folder of the final stack of a repo of projects/ (rollback, deploy), or exits.
final_folder() {
  is_clone_arg "$1" && die 1 "refused: $1 is a clone: its copy has no rollback tags and is not a final stack (publish it again with up)"
  case "${1%/}" in custom | custom/*) die 2 "<repo> is a repo of projects/ with a compose stack: $1" ;; esac
  source_repo "$1"
}

# Prints "<container image ref> <image id>" for each running container of the stack.
stack_images() {
  local folder="$1"
  shift
  (cd "$folder" && docker compose "$@" ps -aq) | while IFS= read -r id; do
    [ -n "$id" ] && docker inspect -f '{{.Config.Image}} {{.Image}}' "$id"
  done | sort -u
}

# Keeps the newest 3 tags of a name matching a prefix; removes only the tag, never an image another tag uses.
prune_tags() {
  local name="$1" prefix="$2"
  docker image ls --format '{{.Tag}}' "$name" | { grep -E "^$prefix-[0-9]{8}-[0-9]{6}" || true; } | sort -r | tail -n +4 |
    while IFS= read -r tag; do
      if docker image rm "$name:$tag" >/dev/null 2>&1; then echo "untagged: $name:$tag"; else echo "attention: kept $name:$tag (in use)"; fi
    done
}

# Tags the images the final stack runs now as <name>:rollback-latest and <name>:rollback-<stamp> (an image with no
# container: its newest published tag), before a build replaces them.
tag_rollback() {
  local folder="$1" stamp="$2" ref id name covered=" " last
  shift 2
  while read -r ref id; do
    [ -n "$ref" ] || continue
    name="${ref%:*}"
    [ "$name" != "$ref" ] || name="$ref"
    docker tag "$id" "$name:rollback-latest"
    docker tag "$id" "$name:rollback-$stamp"
    echo "rollback: $name:rollback-latest ($id)"
    prune_tags "$name" rollback
    covered+=" $name "
  done < <(stack_images "$folder" "$@")
  # An image with no container (the stack is down): the checkpoint is its newest published tag, when there is one.
  while IFS= read -r ref; do
    [ -n "$ref" ] || continue
    name="${ref%:*}"
    [ "$name" != "$ref" ] || name="$ref"
    case "$covered" in *" $name "*) continue ;; esac
    last="$(docker image ls --format '{{.Tag}}' "$name" | { grep -E '^published-[0-9]{8}-[0-9]{6}' || true; } | sort -r | head -n 1)"
    [ -n "$last" ] || { echo "first publication of $name: no checkpoint yet"; continue; }
    docker tag "$name:$last" "$name:rollback-latest"
    docker tag "$name:$last" "$name:rollback-$stamp"
    echo "rollback: $name:rollback-latest ($last)"
    prune_tags "$name" rollback
  done < <(cd "$folder" && docker compose "$@" config --images)
}

# Tags each image the final stack runs after the build as <name>:published-<stamp>-<sha>.
tag_published() {
  local folder="$1" stamp="$2" sha="$3" ref id name
  shift 3
  while read -r ref id; do
    [ -n "$ref" ] || continue
    name="${ref%:*}"
    [ "$name" != "$ref" ] || name="$ref"
    docker tag "$id" "$name:published-$stamp-$sha"
    prune_tags "$name" published
  done < <(stack_images "$folder" "$@")
}

# up: the task's copy in its own agent_ group, from the clone, through an override file outside it.
cmd_up() {
  [ $# -ge 1 ] || die 2 "usage: up <work>/<clone> [-- <docker compose options>...]"
  is_clone_arg "$1" || die 1 "refused: up publishes a task's copy (<work>/<clone>); the final stack of projects/$1 changes only by the person's /docker-deploy (bash scripts/aiwp-cmds.sh deploy $1 [developer|main])"
  local clone group work base fallback=() suffix rc=0
  clone="$(clone_path "$1")"
  shift
  [ "${1:-}" != "--" ] || shift
  command -v docker >/dev/null 2>&1 || die 1 "docker not found"
  command -v python3 >/dev/null 2>&1 || die 1 "python3 not found"
  network_guard up
  group="$(copy_group "$clone")"
  work="$(basename "$(dirname "$clone")")"
  base="agent_${work:5:2}${work:8:2}-${work:11}"
  if [ "$group" = "$base" ]; then
    # The work's group may belong to another clone already running it: then this clone's own name.
    suffix="$(printf '%s' "${clone##*/}" | tr '[:upper:]' '[:lower:]' | tr -c 'a-z0-9-' '-')"
    fallback=(--fallback "$base--${suffix#-}")
  fi
  agent_copy up "$group" "$clone" "$(copy_override "$clone")" ${fallback[@]+"${fallback[@]}"} --custom-root "$root/custom" -- "$@" || rc=$?
  # The group up may be the fallback: the override file records the one used.
  group="$(override_group "$(copy_override "$clone")")"
  if [ -n "$group" ]; then
    network_recheck up "$group" agent_copy destroy "$group" || exit 3
  fi
  return "$rc"
}

# down: the copy's group stops; volumes and images stay.
cmd_down() {
  [ $# -eq 1 ] || die 2 "usage: down <work>/<clone>"
  is_clone_arg "$1" || die 2 "usage: down <work>/<clone> (a task's copy; the final stack is never stopped here)"
  local clone group
  clone="$(clone_path "$1")"
  command -v docker >/dev/null 2>&1 || die 1 "docker not found"
  group="$(override_group "$(copy_override "$clone")")"
  [ -n "$group" ] || group="$(copy_group "$clone")"
  agent_copy down "$group"
}

# Fails when a container binds a path inside a folder about to be deleted (a checkout of main still in use).
require_unbound() {
  local out rc=0
  [ -e "$1" ] || return 0
  out="$(agent_copy bound-under "$1" 2>/dev/null)" || rc=$?
  case "$rc" in
    1) return 0 ;;
    0) die 1 "refused: a container binds ${1#"$root"/}, which is never deleted while in use; nothing deployed: $out" ;;
    *) die 1 "Docker not reachable: ${1#"$root"/} is kept; nothing deployed" ;;
  esac
}

# deploy: the final stack of projects/<repo> from developer (projects/<repo> itself) or main (a fresh checkout), with
# the replaced images tagged for rollback; never down -v, never a volume removed.
cmd_deploy() {
  [ $# -ge 1 ] || die 2 "usage: deploy <repo> [developer|main] [-- <docker compose options>...]"
  local repo="$1" branch=developer src folder project current changes url start stamp sha rc=0 args override="" opts \
    line deploy_opts=() blocked=0
  shift
  case "${1:-}" in developer | main) branch="$1"; shift ;; esac
  [ "${1:-}" != "--" ] || shift
  src="$(final_folder "$repo")"
  [ -r "$root/scripts/lib/projects.sh" ] || die 1 "scripts/lib/projects.sh not found"
  # shellcheck source=lib/projects.sh
  . "$root/scripts/lib/projects.sh"
  command -v docker >/dev/null 2>&1 || die 1 "docker not found"
  network_guard deploy
  project="$( (cd "$src" && docker compose "$@" config --format json) | python3 -I -c 'import json, sys; print(json.load(sys.stdin).get("name", ""))')" ||
    die 1 "docker compose config failed in projects/$repo"
  [ -n "$project" ] || die 1 "no compose project in projects/$repo"
  [[ "$project" != agent_* ]] || die 1 "refused: $project is a task's copy group, not a final stack"
  if [ "$branch" = developer ]; then
    current="$(git -C "$src" symbolic-ref -q --short HEAD || echo detached)"
    [ "$current" = developer ] || die 1 "projects/$repo is on $current, not developer: the final stack deploys developer as it is checked out"
    changes="$(projects_changes "$src")" || die 1 "git status failed in projects/$repo"
    [ -z "$changes" ] || die 1 "projects/$repo has changes in its checkout: nothing deployed"
    folder="$src"
    deploy_opts=("$@")
  else
    folder="$root/.work/deploy/$(clone_name "$repo" "$src")-main"
    override="$folder.binds.compose.yaml"
    require_unbound "$folder"
    rm -rf "${folder:?}" "$override"
    mkdir -p "$(dirname "$folder")"
    git clone -q --local --no-checkout "$src" "$folder" || die 1 "could not make the checkout of main"
    url="$(git -C "$src" remote get-url origin 2>/dev/null || true)"
    start=""
    if [ -n "$url" ] && timeout 120 git -C "$folder" fetch -q "$url" main 2>/dev/null; then
      start="$(git -C "$folder" rev-parse FETCH_HEAD)"
    else
      [ -z "$url" ] || echo "attention: could not fetch main from the remote of $repo; deploying the local main"
      start="$(git -C "$src" rev-parse -q --verify refs/heads/main || true)"
    fi
    [ -n "$start" ] || { rm -rf "${folder:?}"; die 1 "$repo has no main to deploy"; }
    git -C "$folder" checkout -q --detach "$start"
    copy_env_files "$src" "$folder"
    # Every bind of the checkout is mounted from projects/<repo> (an override outside the checkout): the stack's data
    # stays where developer keeps it, and the checkout can go. Tracked files that differ there are refused.
    opts="$(agent_copy deploy-binds "$project" "$folder" "$src" "$override" "$root" -- "$@")" ||
      { rm -rf "${folder:?}" "$override"; die 1 "nothing deployed (above)"; }
    while IFS= read -r line; do [ -z "$line" ] || deploy_opts+=("$line"); done <<<"$opts"
  fi
  sha="$(git -C "$folder" rev-parse --short HEAD 2>/dev/null || echo nogit)"
  stamp="$(date +%Y%m%d-%H%M%S)"
  args=(-p "$project" ${deploy_opts[@]+"${deploy_opts[@]}"})
  echo "deploy: $project from projects/$repo $branch at $sha"
  tag_rollback "$folder" "$stamp" "${args[@]}"
  (cd "$folder" && docker compose "${args[@]}" up -d --build) || rc=$?
  network_recheck deploy "$project" compose_down "$folder" "${args[@]}" || blocked=3
  [ "$rc" -ne 0 ] || [ "$blocked" -ne 0 ] || tag_published "$folder" "$stamp" "$sha" "${args[@]}"
  if [ "$branch" = main ]; then
    if agent_copy bound-under "$folder" >/dev/null 2>&1; then
      echo "kept: ${folder#"$root"/} (a container binds a path inside it)"
    else
      rm -rf "${folder:?}" "$override"
    fi
  fi
  [ "$blocked" -eq 0 ] || exit 3
  [ "$rc" -eq 0 ] || die 1 "docker compose up failed (exit $rc); the images before it are <name>:rollback-latest: bash scripts/aiwp-cmds.sh rollback $repo"
  echo "deployed: $project from projects/$repo $branch at $sha (rollback: bash scripts/aiwp-cmds.sh rollback $repo)"
}

# rollback: each image of the final stack back to its rollback-latest tag, then up -d --no-build.
cmd_rollback() {
  [ $# -ge 1 ] || die 2 "usage: rollback <repo> [-- <docker compose options>...]"
  local folder ref name moved=0 project rc=0
  folder="$(final_folder "$1")"
  shift
  [ "${1:-}" != "--" ] || shift
  command -v docker >/dev/null 2>&1 || die 1 "docker not found"
  network_guard rollback
  while IFS= read -r ref; do
    [ -n "$ref" ] || continue
    name="${ref%:*}"
    [ "$name" != "$ref" ] || name="$ref"
    if docker image inspect "$name:rollback-latest" >/dev/null 2>&1; then
      docker tag "$name:rollback-latest" "$ref"
      echo "rolled back: $ref <- $name:rollback-latest"
      moved=1
    fi
  done < <(cd "$folder" && docker compose "$@" config --images)
  [ "$moved" -eq 1 ] || die 1 "no rollback-latest tag for the images of this stack"
  (cd "$folder" && docker compose "$@" up -d --no-build) || rc=$?
  project="$( (cd "$folder" && docker compose "$@" config --format json 2>/dev/null) | python3 -I -c 'import json, sys; print(json.load(sys.stdin).get("name", ""))' 2>/dev/null)" || project=""
  if [ -n "$project" ]; then
    network_recheck rollback "$project" compose_down "$folder" "$@" || exit 3
  fi
  return "$rc"
}

# Takes a final stack down from its compose folder ($1) with its compose options: docker compose down, never -v (the
# volumes stay).
compose_down() {
  local folder="$1"
  shift
  (cd "$folder" && docker compose "$@" down)
}

# _stop-check: Claude Code Stop hook. Blocks the end of a reply once while a clone the session owns (aiwp.session, set by
# open) has commits not on its remote; a clone of another session is not its business, and one with no owner (opened
# before the owner was recorded, or from a terminal) only warns, never blocks.
cmd_stop_check() {
  local session clone owner own="" orphan=""
  # A second stop in a row means the session already tried: let it end, so the hook never loops. The session id comes
  # from the same JSON; none (or not JSON) owns no clone.
  session="$(python3 -I -c 'import json, re, sys
try:
    data = json.load(sys.stdin)
except ValueError:
    data = {}
data = data if isinstance(data, dict) else {}
sid = str(data.get("session_id") or "")
if data.get("stop_hook_active"):
    print("-active-")
elif re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", sid):
    print(sid)')"
  [ "$session" != -active- ] || exit 0
  for clone in "$work_root"/*/*/; do
    clone="${clone%/}"
    [ -d "$clone/.git" ] || continue
    git -C "$clone" config --get aiwp.branch >/dev/null 2>&1 || continue
    [ -n "$(off_remote "$clone")" ] || continue
    owner="$(git -C "$clone" config --local --get aiwp.session 2>/dev/null || true)"
    if [ -z "$owner" ]; then
      orphan+="${clone#"$work_root"/} "
    elif [ -n "$session" ] && [ "$owner" = "$session" ]; then
      own+="${clone#"$work_root"/} "
    fi
  done
  if [ -n "$own" ]; then
    python3 -I -c 'import json, sys; print(json.dumps({"decision": "block", "reason": sys.argv[1]}))' \
      "Commits not on the remote in .work/clones: ${own% }. Run bash scripts/aiwp-cmds.sh push <work>/<clone> for each; if the push cannot run, tell the human why and stop."
  elif [ -n "$orphan" ]; then
    python3 -I -c 'import json, sys; print(json.dumps({"systemMessage": sys.argv[1]}))' \
      "warning: commits not on the remote in .work/clones with no owning session: ${orphan% }. The session that works there pushes them (bash scripts/aiwp-cmds.sh push <work>/<clone>); opening the clone again makes a session its owner."
  fi
  exit 0
}

[ $# -ge 1 ] || { usage >&2; exit 2; }
command="$1"
shift
case "$command" in
  --help | -h | help) usage ;;
  open) cmd_open "$@" ;;
  run) cmd_run "$@" ;;
  status) cmd_status "$@" ;;
  push) push_branch "$(clone_path "${1:-}")" ;;
  close) cmd_close "$@" ;;
  _close-check) cmd_close_check "$@" ;;
  up) cmd_up "$@" ;;
  down) cmd_down "$@" ;;
  deploy) cmd_deploy "$@" ;;
  rollback) cmd_rollback "$@" ;;
  playground) cmd_playground "$@" ;;
  index)
    # The reads of the work in progress see the work branches of the remote of custom/ as it is now.
    case "${1:-}" in status | next | eligible) custom_fetch ;; esac
    if [ "${1:-}" = status ]; then
      shift
      language=""
      case " $* " in
        *" --language "* | *" --language="*) ;;
        *) language="$(settings_language)" ;;
      esac
      exec python3 -I -B "$root/scripts/index.py" --root "$custom_root" --run-command /request \
        --plan-command /new-request --works-source 'aiwp-cmds.sh status' status --works "$(works_json)" \
        ${language:+--language "$language"} "$@"
    fi
    case "${1:-}" in
      set)
        for arg in "$@"; do
          case "$arg" in --step | --step=*)
            cmd_step_record "$@"
            exit 0
            ;;
          esac
        done
        for arg in "$@"; do
          case "$arg" in steps=*)
            cmd_steps_record "$@"
            exit 0
            ;;
          esac
        done
        ;;
      move)
        for arg in "$@"; do
          case "$arg" in --repair)
            cmd_repair "$@"
            exit 0
            ;;
          esac
        done
        ;;
      steps-reset)
        cmd_steps_reset "$@"
        exit 0
        ;;
    esac
    exec python3 -I -B "$root/scripts/index.py" --root "$custom_root" "$@"
    ;;
  merged) cmd_merged "$@" ;;
  step) cmd_step "$@" ;;
  drop) cmd_drop "$@" ;;
  archive) cmd_archive "$@" ;;
  custom-main) exec bash "$root/scripts/custom-repos.sh" main-copy "$@" ;;
  _destroy-copies)
    # The copy groups and the playgrounds of a work (every clone) or of one clone: close and the gate's merge.
    [ $# -eq 1 ] || die 2 "usage: _destroy-copies <work>[/<clone>]"
    rc=0
    if [[ "$1" == */* ]]; then
      target="$(clone_path "$1")"
      destroy_playgrounds "$(basename "$(dirname "$target")")" "${target##*/}" || rc=1
      destroy_copies "$target" || rc=1
    else
      [[ "$1" =~ $work_re ]] && [ -d "$work_root/$1" ] || die 1 "not found: .work/clones/$1"
      destroy_playgrounds "$1" || rc=1
      targets=()
      for entry in "$work_root/$1"/*/; do [ -d "$entry.git" ] && targets+=("${entry%/}"); done
      [ "${#targets[@]}" -eq 0 ] || destroy_copies "${targets[@]}" || rc=1
    fi
    exit "$rc"
    ;;
  gate | apply | developer | checkpoint | bring | bring-branch) exec bash "$root/scripts/aiwp-gate.sh" "$command" "$@" ;;
  promote | bugfix | qa) exec bash "$root/scripts/aiwp-flow.sh" "$command" "$@" ;;
  _open-way-down)
    OPEN_BY=flow
    cmd_open "$@"
    ;;
  _autopush)
    # Inside a rebase HEAD is detached and each picked commit fires post-commit: post-rewrite pushes at the end.
    git -C "$1" symbolic-ref -q HEAD >/dev/null || exit 0
    push_branch "$1" || true
    ;;
  _prepush) cmd_prepush "$1" "${2:-origin}" ;;
  _precommit) cmd_precommit "$1" ;;
  _state-note) state_note "${1:-}" ;;
  _custom-tag-note) custom_tag_note "${1:-}" ;;
  _scan-custom)
    # The secret scan of files of custom/ (relative to it) before a script commits them there (bugfix migration).
    [ $# -ge 1 ] || die 2 "usage: _scan-custom <path relative to custom/>..."
    rc=0
    scan_custom_file "$@" || rc=$?
    exit "$rc"
    ;;
  _scan-range)
    # The gate's own check: every commit of <sha> that <base ref> does not have, whatever any remote holds.
    [ $# -eq 3 ] || die 2 "usage: _scan-range <clone> <sha> <base ref>"
    check_commits "$1" "$2 --not $3"
    ;;
  _stop-check) cmd_stop_check ;;
  *) echo "error: unknown command: $command" >&2; usage >&2; exit 2 ;;
esac
