#!/usr/bin/env bash
# Work area of the workspace: every change to a project or POC is made in a local clone under tmp/work/, pushed to the
# remote at every commit, and reaches the base only through the gate.
# shellcheck source-path=SCRIPTDIR
set -euo pipefail

# Prints the command reference.
usage() {
  cat <<'USAGE'
Usage: scripts/aiwp-cmds.sh <command> [args] [--help]

Work happens in tmp/work/<work>/<clone>/: a local clone (git clone --local) of a repo of projects/ (or of a POC or
tool of custom/, or of custom/ itself), on the branch of the request. Everything is allowed inside a clone; projects/
and the core change only through the gate. <work> is <yyyy-mm-dd>-<kebab-slug>, one folder per request.

Commands:
  open <work> <repo>... [--branch <branch>] [--request <file>] [--resume]
        <repo> is a repo folder relative to projects/, at any depth (e.g. billing-api, acme/billing-web), a repo
        inside another one included (billing/billing-api, where billing/ is a repo itself); custom/pocs/<name> or
        custom/tools/<name> for a POC or tool, a repository of its own (scripts/custom-repos.sh); or "custom" for the
        custom layer itself (a POC or tool it still tracks).
        For each: clones it to tmp/work/<work>/<clone>/, points the clone's origin at the real remote of the repo,
        creates the branch (default feat/<slug of work>) from the commit the git flow gives it (below), installs the
        clone's git hooks (below), copies the repo's .env and local.settings.json files (never those of a repo inside
        it), and pushes the branch. Prints "path: <clone>". An existing clone of the same repo is reused (a clone
        named by the last folder, as before 0.2.0, too). Every clone, new or reused, gets the merge driver of the
        index in its own git config (merge.aiwp-index.driver: python3 -I -B scripts/index.py --help, "The merge
        driver"; unused where no .gitattributes names it). For a repo of projects/ it also prints its state
        (scripts/aiwp-project-state.sh): with no marker or out of date, an attention: line asks for authorization to
        run /normalize-projects; the work goes on either way.
        <clone>: the repo's path relative to projects/ with each / written as -- (billing-api -> billing-api,
        billing/billing-api -> billing--billing-api, acme/billing/billing-api -> acme--billing--billing-api);
        "custom" for custom/; custom--pocs--<name> and custom--tools--<name> for a POC or tool. Two repos never share
        it while folder names are kebab-case (no --); a clone folder that belongs to another repo is refused, never
        reused. A POC or tool of its own also prints the versions of its CHANGELOG.md with no tag
        (scripts/custom-repos.sh check), an attention: line each; the work goes on either way.
        --branch <branch>: its type, base and start come from the git flow (python3 -I scripts/git-flow.py table),
        never from the caller: <type>/<kebab-slug> (feat/, fix/, docs/...) starts from the tip of developer of the
        remote (no developer, before the repo adopts the flow: main, with an attention: line); fix-qa/<slug> from the
        last version of qa, fix-main/<slug> from the last version of main (the newest tag reachable, else the tip),
        read from the remote only (a repo with no remote: its local branch): a repo whose remote lacks that branch, or
        cannot be read, is refused before any clone, and nothing is created for any repo of the call. The clone
        records the base (aiwp.base). A name the flow does not know, a slug or type that is a permanent branch
        (developer, qa, main, master), and the way-down names fix-qa-<sha>/ and fix-main-<sha>/ (created only by
        the way down of /bugfix, bugfix down) are refused. A fix-qa/ or fix-main/ clone holds only its branch
        locally; it reaches qa or main only through bugfix publish, never through the gate's merge.
        --request <file>: the request the work runs (/request): a bare name is custom/requests/<name>, else
        custom/requests/doing/<name>; a path must be one of the two. A pending request written by hand may be
        untracked or changed in custom/: before any clone it is scanned for secrets (scripts/validate.sh --only
        secrets --path custom, the scan guard-bash runs on a commit in custom/). Checked before any clone, refused
        with nothing created: a secret found; a scan that did not run (no Docker, a tool error: commit the file by
        path in custom/ yourself, where guard-bash asks you to confirm, then open again); a pending file ignored by
        git in custom/ or named local.settings.json; a request of doing/ not committed (untracked or changed); a
        pending one whose doing/ copy exists; a request another work records; a work that records another request.
        After every clone is open, a pending request written by hand is committed as it is on disk, by its path only
        ("chore(requests): add <name>"; other changes of custom/, staged or not, stay out), then it moves to
        custom/requests/doing/<name> (git mv), committed by path in custom/ ("chore(requests): start <name>", its
        body naming the work, the branch and the repos) and pushed to the remote of custom/ (no remote, or a failed
        push: the commits stay, with an attention: line). A request already in doing/ does not move. The work
        records it in tmp/work/<work>/.request.
        --resume: a branch that already exists on the remote is checked out from it (the work goes on there), instead
        of being refused; a repo where it does not exist starts from the base, with an attention: line.
  run <work>/<clone> -- <command>...
        Runs the command with the clone as the current folder. Refuses a path outside tmp/work/.
  status [<work>]
        Per work that records a request: "tmp/work/<work>  request=custom/requests/doing/<name>" (with "(missing)"
        when that file is not there). Per clone: branch, base, commits ahead of the base, commits not on the remote,
        files changed not committed; then one "copy:" line per Docker group of the clone (its agent_ group, by the
        compose folder label or its override file): state, host ports and networks=<service>:edge|internal. Docker
        not reachable: one line "Docker: not reachable", same exit code. Then, when the clone has a playground (below),
        "playground: <work>/<clone> running|partial|stopped ports=<service>:<port>,...". Without <work>, last: the
        playgrounds of final stacks, then one "stale: custom/requests/doing/<name>" line per file of
        custom/requests/doing/ that no work of tmp/work/ records.
  push <work>/<clone>
        Pushes the branch now (what a failed automatic push left behind), with the pre-push checks.
  close <work> [--discard [--start-over]]
        Deletes tmp/work/<work>/ when every clone has nothing uncommitted, nothing off the remote, and its branch in the
        base of its source repo, and the folder holds nothing else but the work's own files (gate-*.md, .gate-*,
        .request, attempts.json, agent-*.compose.yaml, agent-*.ports.env). Otherwise lists what would be lost and exits
        1; --discard deletes anyway (the remote branches stay). Before the folder goes, the Docker copy groups of every
        clone of the work are destroyed (below), and its playgrounds are stopped and deleted (tmp/playground/<work>/); a
        refused close destroys nothing.
        The request the work records (open --request): with --discard it moves back from custom/requests/doing/ to
        custom/requests/, committed by path in custom/ ("chore(requests): put back <name>") and pushed like open's.
        --start-over (with --discard: start the request again): the work branch of each clone is first deleted on its
        remote (never developer, main or master; with the lease of the sha the clone pushed last, so a commit pushed
        from elsewhere stays and the close is refused), then the folder goes; the request stays in doing/, and when it
        has a "## Stopped" section the line "Discarded on <yyyy-mm-dd>: started over." is appended, committed and
        pushed. Then open the new clone with the same --branch and --request. Refused, with nothing deleted: a request
        file with changes not committed in custom/, or (--discard) a pending file of the same name. A branch that
        cannot be deleted refuses the close (exit 1); the branches already deleted stay deleted.
  up <work>/<clone> [-- <docker compose options>...]
        Publishes the task's copy to the local Docker, never over the final stack: compose project agent_<MMDD>-<slug>
        (the date and slug of <work>: 2026-11-18-add-export -> agent_1118-add-export); when another clone of the same
        work already owns that group, agent_<MMDD>-<slug>--<clone> (a work slug never holds --, so it never collides
        with the group of another work). The compose files of the clone never change: an
        override file outside the clone, tmp/work/<work>/agent-<clone>.compose.yaml (never committed), gives every
        built service the group's own image (<group>-<service>), drops a fixed container_name and a fixed network or
        volume name (compose !reset), and moves every published port to a random free host port in 61000-65535 (on
        Linux free in /proc/net, in docker ps and by a bind test; elsewhere by docker ps and the bind test); the port
        of the last up is kept while it is free. The compose files are checked against an allowlist first. What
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
        tmp/work/<work>/agent-<clone>.ports.env. No rollback tag for a copy. <repo> is refused: the final stack of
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
        main when it can be fetched, else the local one) in tmp/deploy/<clone name>-main/, with the repo's .env and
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
        tmp/playground/<work>/<clone>/ for a task's copy (from the clone), tmp/playground/final/<clone name>/ for the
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
  index <command> [args]
        The index of the requests and plans of custom/ (requests/, plans/, archive/, one index.json each):
        python3 -I -B scripts/index.py --root custom <command> [args], adding nothing (list, show, find, next, add,
        set, move, drop, archive, progress, eligible, history, check: python3 -I -B scripts/index.py --help). Exit
        codes are its own. It writes files only; drop and archive below also commit and push custom/.
  drop <name> [--reason <text>] [--by <name>]
        Drops a request in to-do or a plan in planning (/request --drop, /draft-prompt --drop), asking nothing: index
        drop moves its file and entry to custom/archive/dropped/, committed alone by path in custom/ ("chore(requests):
        drop <name>", "chore(plans): ..." for a plan: the move and the status only); then, with --reason or --by,
        index set <name> reason= by= records them and moves every after and notWith reference to it to the substitute,
        and the archive's README.md is written when it is missing, in a second commit right after ("chore(requests):
        record the drop of <name>"); then custom/ is pushed once (no remote, or a failed push: the commits stay, with
        an attention: line). Refused with the reason, nothing changed: a request a work of tmp/work/ records (its
        clone open: close <work> --discard first), a request in doing, dev, qa or main, a plan promoted (/archive
        takes it); changes not committed in the indexes or the item's file (another session's: commit them first).
  archive [--plans|--requests] [--days <n>]
        The requests in main and the plans promoted for more than <n> days (default 7; --plans or --requests: only
        those) go to custom/archive/requests/ and plans/ (index archive), each listed ("archived: <kind>:<name>
        <path>"), with the archive's README.md when it is missing, in one commit of custom/ by path ("chore(archive):
        archive <n> requests and <m> plans"), pushed. Nothing old enough: "nothing to archive: nothing committed".
        Refused, nothing changed: changes not committed in the indexes, requests/main/, plans/promoted/ or archive/.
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
  bugfix plan <work> | bugfix publish <work> [--test <repo>=<command>]... [--untested <repo>]... | bugfix down <work>
        The fix of qa or main (/bugfix qa|main) of the fix-qa/ or fix-main/ clones of a work, after their gate's
        phase 1 and the review: the version commit (a new rc.N on qa, a patch on main), its tests, the destination
        moved by a fast-forward with its tag, in dependency order; then its way down (main -> qa -> developer, qa ->
        developer), one way-down clone per step: bash scripts/aiwp-cmds.sh bugfix --help.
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
down pending included; never fails), _custom-tag-note custom/<pocs|tools>/<name> (the versions with no tag of a POC
or tool of its own, in open and the gate; never fails), _stop-check (Claude Code Stop hook JSON on stdin; blocks the end
of a reply once while a clone has a commit, on a branch or a detached HEAD, not on the remote), _destroy-copies
<work>[/<clone>] (destroys the copy groups and the playgrounds of a work or of one clone; the gate runs it after a
merge).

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
work_root="$root/tmp/work"
work_re='^[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9]+(-[a-z0-9]+)*$'
# The permanent branches of scripts/git-flow.json, kept here as a floor for the pushes and deletions of this script,
# which must hold even when python cannot run; every flow decision asks scripts/git-flow.py.
protected_re='^(developer|qa|main|master)$'
custom_root="$root/custom"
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

# Resolves <work>/<clone> to the clone's physical path under tmp/work/, or exits 1.
clone_path() {
  local given="$1" path
  case "$given" in
    /*) path="$given" ;;
    tmp/work/*) path="$root/$given" ;;
    *) path="$work_root/$given" ;;
  esac
  path="$(physical "$path")" || die 1 "not found: $given"
  case "$path/" in
    "$work_root"/*/*/) ;;
    *) die 1 "refused: $given is not a clone under tmp/work/<work>/" ;;
  esac
  [ "$(git -C "$path" rev-parse --show-toplevel 2>/dev/null)" = "$path" ] || die 1 "not a clone: $given"
  echo "$path"
}

# Prints the source repo folder of a repo argument (relative to projects/; "custom"; or custom/pocs/<name>,
# custom/tools/<name>, a POC or tool that is a repository of its own, scripts/custom-repos.sh), or exits 1.
source_repo() {
  local repo="${1%/}" src
  if [ "$repo" = custom ]; then
    src="$root/custom"
  elif [[ "$repo" =~ ^custom/(pocs|tools)/[A-Za-z0-9][A-Za-z0-9._-]*$ ]]; then
    src="$root/$repo"
    [ -d "$src" ] || die 1 "not found: $repo"
    [ -e "$src/.git" ] || die 1 "$repo is not a repository of its own yet: bash scripts/custom-repos.sh apply $repo (migrations/0.2.0.md), or open custom"
  else
    case "$repo" in /* | *..* | '') die 2 "<repo> is a folder relative to projects/: $1" ;; esac
    src="$root/projects/$repo"
  fi
  src="$(physical "$src")" || die 1 "repo not found: $1"
  [ "$src" != "$root/projects" ] || die 2 "<repo> is a folder relative to projects/: $1"
  [ "$(git -C "$src" rev-parse --show-toplevel 2>/dev/null)" = "$src" ] || die 1 "not the root of a git repo: $1"
  echo "$src"
}

# Prints the folder name of the clone of a source repo in tmp/work/<work>/: "custom" for custom/; for a POC or tool
# that is a repository of its own, its path with each / written as -- (custom/pocs/cache-test -> custom--pocs--cache-test);
# for a repo of projects/, its path relative to projects/ the same way (billing/billing-api -> billing--billing-api).
clone_name() {
  local repo="${1%/}" src="$2" rel
  if [ "$repo" = custom ]; then
    echo custom
    return 0
  fi
  case "$repo" in
    custom/*)
      printf '%s\n' "${repo//\//--}"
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

# Prints an attention line per version of a POC or tool of its own (custom/pocs/<name>, custom/tools/<name>) with no
# tag (scripts/custom-repos.sh check). Never fails: it only warns.
custom_tag_note() {
  local line
  [ -r "$root/scripts/custom-repos.sh" ] || return 0
  while IFS= read -r line; do
    case "$line" in "missing tag: "*) echo "attention: ${line#missing tag: }, a published version with no tag; the work goes on" ;; esac
  done < <(timeout 30 bash "$root/scripts/custom-repos.sh" check "$1" 2>/dev/null || true)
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

# Prints the works of tmp/work/ whose .request records the request given (custom/requests/doing/<name>), one per line.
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
require_committed_request() {
  local rel="$1"
  [ "$(git -C "$custom_root" rev-parse --show-toplevel 2>/dev/null)" = "$(physical "$custom_root" || true)" ] ||
    die 1 "custom/ is not a git repo: the request cannot move (bash scripts/setup-claude.sh clones it); nothing was changed"
  git -C "$custom_root" ls-files --error-unmatch -- "$rel" >/dev/null 2>&1 ||
    die 1 "custom/$rel is not committed in custom/: commit it by path first (git -C custom add, then commit); nothing was changed"
  [ -z "$(git -C "$custom_root" status --porcelain -- "$rel")" ] ||
    die 1 "custom/$rel has changes not committed: commit them by path in custom/ first; nothing was changed"
}

# Scans one file of custom/ (relative to custom/) for secrets the way guard-bash scans a commit in custom/:
# scripts/validate.sh --only secrets --path custom --files <list>, once docker info answers. Its output goes to stderr.
# Returns 0 when clean, 1 when a secret is found (exit 1 with a finding in the output), 2 when the scan did not run,
# with the reason on stdout.
scan_custom_file() {
  local rel="$1" docker="${AIWP_DOCKER:-docker}" validate="${AIWP_VALIDATE:-$root/scripts/validate.sh}" list out rc=0
  if ! command -v "$docker" >/dev/null 2>&1 || ! timeout 15 "$docker" info >/dev/null 2>&1; then
    echo "Docker did not respond"
    return 2
  fi
  list="$(mktemp "${TMPDIR:-/tmp}/aiwp-request-scan.XXXXXX")" || { echo "no temporary file for the list"; return 2; }
  printf 'custom/%s\n' "$rel" >"$list"
  out="$(cd "$root" && timeout 180 bash "$validate" --only secrets --path custom --files "$list" 2>&1 </dev/null)" || rc=$?
  rm -f "$list"
  out="$(printf '%s\n' "$out" | sed "s/$(printf '\033')\\[[0-9;]*[A-Za-z]//g")"
  [ "$rc" -eq 0 ] && return 0
  printf '%s\n' "$out" | tail -n 30 >&2
  if [ "$rc" -eq 1 ] && printf '%s\n' "$out" | grep -Eq 'leaks found|RuleID|Finding:|tracked by git'; then return 1; fi
  echo "scripts/validate.sh exit $rc with no finding"
  return 2
}

# Prints the git blob of a pending request (relative to custom/) that open must commit before it moves (untracked, or
# changed in the index or on disk), or nothing when it is committed with no change. Exits 1, before anything changes,
# when custom/ is no git repo, the file is ignored there or named like a local secret file, or its secret scan finds
# a secret or does not run.
request_to_commit() {
  local rel="$1" why
  [ "$(git -C "$custom_root" rev-parse --show-toplevel 2>/dev/null)" = "$(physical "$custom_root" || true)" ] ||
    die 1 "custom/ is not a git repo: the request cannot move (bash scripts/setup-claude.sh clones it); nothing was changed"
  if git -C "$custom_root" ls-files --error-unmatch -- "$rel" >/dev/null 2>&1 &&
    [ -z "$(git -C "$custom_root" status --porcelain -- "$rel")" ]; then
    return 0
  fi
  [ "${rel##*/}" != local.settings.json ] ||
    die 1 "custom/$rel is named like a local secret file, which never goes into git: rename it; nothing was created"
  ! git -C "$custom_root" check-ignore -q --no-index -- "$rel" ||
    die 1 "custom/$rel is ignored by git in custom/: open cannot commit it; change custom/.gitignore or rename it; nothing was created"
  why="$(scan_custom_file "$rel")" || case "$?" in
    1) die 1 "custom/$rel holds a secret (the scan above): take it out of the file, then open again; nothing was created" ;;
    *) die 1 "the secret scan of custom/$rel did not run ($why): open commits a request only after the scan passes. Start Docker and open again, or commit it by path in custom/ yourself (guard-bash asks you to confirm), then open again; nothing was created" ;;
  esac
  git -C "$custom_root" hash-object -- "$rel"
}

# Pushes the branch of custom/ to its remote. Never fails: no remote, a detached HEAD or a refused push leave the commit
# in custom/ with an attention: line.
push_custom() {
  local branch
  git -C "$custom_root" remote get-url origin >/dev/null 2>&1 ||
    { echo "attention: custom/ has no remote: the commit stays in custom/"; return 0; }
  branch="$(git -C "$custom_root" symbolic-ref -q --short HEAD)" ||
    { echo "attention: custom/ is not on a branch: the commit stays in custom/, not pushed"; return 0; }
  if timeout 120 git -C "$custom_root" push -q origin "HEAD:refs/heads/$branch" 2>&1; then
    echo "pushed: custom/ $branch"
  else
    echo "attention: the push of custom/ failed; the commit stays in custom/: git -C custom push origin $branch"
  fi
}

# Commits the paths given (relative to custom/) by path in custom/, then pushes custom/. A commit made inside Claude
# Code ends with [#automatic-agent-commit] (rules/git.md "Commits"). Returns 1 when the commit failed.
commit_custom() {
  commit_custom_only "$@" || return 1
  push_custom
}

# Commits the paths given (relative to custom/) by path in custom/, with no push. Returns 1 when the commit failed.
commit_custom_only() {
  local title="$1" body="$2" msg
  shift 2
  msg="$title"
  [ -z "$body" ] || msg+=$'\n\n'"$body"
  [ -z "${CLAUDECODE:-}" ] || msg+=$'\n\n[#automatic-agent-commit]'
  git -C "$custom_root" commit -q -m "$msg" -- "$@" || return 1
  echo "committed in custom/: $(git -C "$custom_root" rev-parse --short HEAD) $title"
}

# Resolves the --request of open to "<state> <name> [<blob>]": pending (custom/requests/<name>, checked by
# request_to_commit: <blob> when open must commit it first) or doing (custom/requests/doing/<name>, checked as
# require_committed_request does); a pending one whose doing/ copy exists, or one another work records, is refused.
# Exits 2 for a path elsewhere, 1 for the refusals.
resolve_request() {
  local given="$1" work="$2" rel name state other blob=""
  case "$given" in
    */*)
      rel="$given"
      case "$rel" in "$root"/*) rel="${rel#"$root"/}" ;; esac
      rel="${rel#./}"
      case "$rel" in
        custom/requests/doing/*) state=doing; name="${rel#custom/requests/doing/}" ;;
        custom/requests/*) state=pending; name="${rel#custom/requests/}" ;;
        *) die 2 "--request is a file of custom/requests/ or custom/requests/doing/: $given" ;;
      esac
      ;;
    *)
      name="$given"
      if [ -f "$custom_root/requests/$name" ]; then state=pending; else state=doing; fi
      ;;
  esac
  [[ "$name" =~ $request_re ]] || die 2 "--request names one file of custom/requests/ or custom/requests/doing/: $given"
  if [ "$state" = pending ]; then rel="requests/$name"; else rel="requests/doing/$name"; fi
  if [ ! -f "$custom_root/$rel" ] || [ -L "$custom_root/$rel" ]; then
    case "$given" in
      */*) die 1 "request not found: custom/$rel; nothing was created" ;;
      *) die 1 "request not found: custom/requests/$name nor custom/requests/doing/$name; nothing was created" ;;
    esac
  fi
  [ "$state" = doing ] || [ ! -e "$custom_root/requests/doing/$name" ] ||
    die 1 "custom/requests/doing/$name exists: that request is in progress (/request $name resumes it or starts over); nothing was created"
  if [ "$state" = pending ]; then blob="$(request_to_commit "$rel")" || exit 1; else require_committed_request "$rel"; fi
  other="$(work_request "$work")"
  [ -z "$other" ] || [ "$other" = "custom/requests/doing/$name" ] ||
    die 1 "tmp/work/$work records another request ($other): use another <work>; nothing was created"
  while IFS= read -r other; do
    [ -z "$other" ] || [ "$other" = "$work" ] ||
      die 1 "custom/requests/doing/$name is in progress in tmp/work/$other: resume it there, or start over (bash scripts/aiwp-cmds.sh close $other --discard --start-over); nothing was created"
  done < <(works_recording "custom/requests/doing/$name")
  echo "$state $name${blob:+ $blob}"
}

# Moves a pending request to custom/requests/doing/, committed by path in custom/ and pushed; then the work records it.
# With the blob its scan passed on (a request written by hand), the file is first committed as it is, by its path only,
# when it still holds that text.
request_to_doing() {
  local name="$1" work="$2" branch="$3" repos="$4" blob="${5:-}" msg
  if [ -n "$blob" ]; then
    [ "$(git -C "$custom_root" hash-object -- "requests/$name" 2>/dev/null || true)" = "$blob" ] ||
      die 1 "custom/requests/$name changed after its secret scan: nothing committed in custom/; the clones stay open: run the same open again (it scans it again), or close them with bash scripts/aiwp-cmds.sh close $work --discard"
    msg="chore(requests): add $name"$'\n\n'"- written by hand, committed as it was by open --request for tmp/work/$work"
    [ -z "${CLAUDECODE:-}" ] || msg+=$'\n\n[#automatic-agent-commit]'
    if ! git -C "$custom_root" add -- "requests/$name" ||
      ! git -C "$custom_root" commit -q -m "$msg" -- "requests/$name"; then
      die 1 "the commit of custom/requests/$name failed: nothing moved; the clones stay open: commit it by path in custom/, then run the same open again"
    fi
    echo "committed in custom/: $(git -C "$custom_root" rev-parse --short HEAD) chore(requests): add $name"
  fi
  mkdir -p "$custom_root/requests/doing"
  git -C "$custom_root" mv -- "requests/$name" "requests/doing/$name" ||
    die 1 "custom/requests/$name could not move to doing/ (another session took it?): the clones stay open; close them with bash scripts/aiwp-cmds.sh close $work --discard"
  commit_custom "chore(requests): start $name" "- in progress: tmp/work/$work, branch $branch, repos $repos" \
    "requests/$name" "requests/doing/$name" ||
    die 1 "the commit of custom/requests/doing/$name failed: the file moved but is not committed; commit both paths by path in custom/"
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
# branch, only under the person's /bugfix, recording the work of the fix (aiwp.fix) for the gate's next step.
cmd_open() {
  local work="" branch="" repos=() repo src name clone base url slug start from out flow_kind versioned=0 \
    request="" resume=0 resolved="" request_state="" request_name="" request_blob="" resumed=0 start_repo \
    start_remote upper=main fix_work=""
  while [ $# -gt 0 ]; do
    case "$1" in
      --branch) [ $# -ge 2 ] || die 2 "--branch needs a value"; branch="$2"; shift ;;
      --fix) [ "$OPEN_BY" = flow ] && [ $# -ge 2 ] || die 2 "unknown option: $1"; fix_work="$2"; shift ;;
      --request) [ $# -ge 2 ] && [ -n "$2" ] || die 2 "--request needs a file"; request="$2"; shift ;;
      --resume) resume=1 ;;
      -*) die 2 "unknown option: $1" ;;
      *) if [ -z "$work" ]; then work="$1"; else repos+=("$1"); fi ;;
    esac
    shift
  done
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
    flow_order_require "$root" bugfix any
  fi
  if [ -n "$request" ]; then
    # Checked before the first clone: a refusal leaves nothing behind.
    resolved="$(resolve_request "$request" "$work")"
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
    # A clone opened before the name had the whole path (the last folder only) is reused under its name.
    if [ ! -e "$work_root/$work/$name" ] && [ -e "$work_root/$work/${src##*/}" ] &&
      [ "$(git -C "$work_root/$work/${src##*/}" config --get aiwp.source 2>/dev/null)" = "$src" ]; then
      name="${src##*/}"
    fi
    clone="$work_root/$work/$name"
    case "$src/" in "$root/projects/"*) state_note "${src#"$root"/projects/}" ;; esac
    case "${repo%/}" in custom/*) custom_tag_note "${repo%/}" ;; esac
    if [ -e "$clone" ]; then
      [ "$(git -C "$clone" config --get aiwp.source 2>/dev/null)" = "$src" ] || die 1 "tmp/work/$work/$name exists and is not a clone of $repo"
      out="$(git -C "$clone" config --get aiwp.branch 2>/dev/null || true)"
      [ "$out" = "$branch" ] || die 1 "tmp/work/$work/$name is open already on ${out:-another branch}, not $branch: use another <work>"
      # An old clone, or one whose hooks were removed, gets them back (scripts/lib/flow-hooks.sh).
      write_hooks "$clone"
      echo "path: tmp/work/$work/$name (already open)"
      continue
    fi
    mkdir -p "$work_root/$work"
    git clone -q --local --no-checkout "$src" "$clone"
    url="$(git -C "$src" remote get-url origin 2>/dev/null || true)"
    git -C "$clone" config aiwp.source "$src"
    git -C "$clone" config aiwp.branch "$branch"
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
    if ! out="$(flow start --repo "$start_repo" --remote "$start_remote" "$branch" 2>&1)"; then
      drop_clone "$clone"
      die 1 "$repo: ${out#refused: }; nothing was created for $repo"
    fi
    read -r base start from <<<"$out"
    git -C "$clone" config aiwp.base "$base"
    case "$from" in
      # custom/, its POCs and its tools never adopt the flow (they start from main): no attention for them.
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
    echo "path: tmp/work/$work/$name"
  done
  [ -n "$request" ] || return 0
  # Only once every clone is open: a failed open leaves no request in doing/.
  [ "$request_state" = doing ] || request_to_doing "$request_name" "$work" "$branch" "${repos[*]}" "$request_blob"
  printf 'custom/requests/doing/%s\n' "$request_name" >"$work_root/$work/.request"
  echo "request: custom/requests/doing/$request_name (in progress in tmp/work/$work)"
}

# run: the command in the clone.
cmd_run() {
  [ $# -ge 3 ] && [ "$2" = "--" ] || die 2 "usage: run <work>/<clone> -- <command>..."
  local clone
  clone="$(clone_path "$1")"
  shift 2
  cd "$clone"
  exec "$@"
}

# Prints the commits of HEAD (detached included) and of the local branches that no remote-tracking ref of origin has (the tracking refs are the remote's own:
# open drops the ones a local clone copies from projects/).
off_remote() {
  local clone="$1"
  git -C "$clone" rev-list HEAD --branches --not --remotes=origin 2>/dev/null || true
}

# Prints the status lines of one clone.
clone_status() {
  local clone="$1" branch base ahead off dirty
  branch="$(git -C "$clone" config --get aiwp.branch || echo '?')"
  base="$(git -C "$clone" config --get aiwp.base || echo '?')"
  ahead="$(git -C "$clone" rev-list --count "origin/$base..refs/heads/$branch" 2>/dev/null || echo '?')"
  off="$(off_remote "$clone" | grep -c . || true)"
  dirty="$(git -C "$clone" status --porcelain | wc -l | tr -d ' ')"
  printf '%s  branch=%s base=%s ahead=%s not-pushed=%s uncommitted=%s\n' "${clone#"$root"/}" "$branch" "$base" "$ahead" "$off" "$dirty"
}

# Runs scripts/agent-copy.py, the Docker work of the task copies.
agent_copy() {
  python3 -I "$root/scripts/agent-copy.py" "$@"
}

# Prints the override file of a clone's copy: tmp/work/<work>/agent-<clone>.compose.yaml.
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

# Prints one "stale:" line per file of custom/requests/doing/ that no work of tmp/work/ records.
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
        echo "tmp/work/${work##*/}  request=$rel"
      else
        echo "tmp/work/${work##*/}  request=$rel (missing)"
      fi
    fi
    for clone in "$work"/*/; do
      [ -d "$clone/.git" ] || continue
      found=1
      clone_status "${clone%/}"
      copies_status "${clone%/}"
      playground_status "$root/tmp/playground/${work##*/}/$(basename "$clone")" "  "
    done
  done
  [ "$found" -eq 1 ] || echo "no clone under tmp/work/${1:-}"
  [ $# -ge 1 ] && return 0
  for clone in "$root/tmp/playground/final"/*/; do playground_status "${clone%/}" ""; done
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

# Stops and deletes the playgrounds of a work (every clone) or of one clone: tmp/playground/<work>[/<clone>]/. Returns
# non-zero when one could not be stopped or deleted.
destroy_playgrounds() {
  local work="$1" clone="${2:-}" folder rc=0
  [ -d "$root/tmp/playground/$work" ] || return 0
  for folder in "$root/tmp/playground/$work"/*/; do
    folder="${folder%/}"
    [ -d "$folder" ] || continue
    [ -z "$clone" ] || [ "${folder##*/}" = "$clone" ] || continue
    playground stop --root "$root" --folder "$folder" --delete || rc=1
  done
  [ -n "$clone" ] || rmdir "$root/tmp/playground/$work" 2>/dev/null || true
  return "$rc"
}

# Prints the "playground:" line of a playground folder, after the indent $2, when the folder has one.
playground_status() {
  local folder="$1" indent="$2" line
  [ -f "$folder/playground.json" ] || return 0
  line="$(playground status --root "$root" --folder "$folder" 2>/dev/null)" || line="playground: ${folder#"$root"/}: its state cannot be read"
  printf '%s%s\n' "$indent" "$line"
}

# Prints the playground folder of a target: tmp/playground/<work>/<clone> for a clone (its folder need not exist), else
# tmp/playground/final/<clone name> for a repo of projects/ (billing/billing-api -> final/billing--billing-api).
playground_folder() {
  local given="${1%/}" work clone
  if is_clone_arg "$given"; then
    case "$given" in /*) given="${given#"$work_root"/}" ;; *) given="${given#tmp/work/}" ;; esac
    work="${given%%/*}"
    clone="${given#*/}"
    [[ "$clone" =~ ^[A-Za-z0-9_-][A-Za-z0-9._-]*$ ]] || die 2 "not a clone of tmp/work/<work>/: $1"
    echo "$root/tmp/playground/$work/$clone"
    return 0
  fi
  case "$given" in /* | *..* | '' | custom | -*) die 2 "the playground runs <work>/<clone> or a repo of projects/: $1" ;; esac
  given="${given#./}"
  echo "$root/tmp/playground/final/${given//\//--}"
}

# playground: the project run without Docker (box C, option 2): scripts/playground.py in tmp/playground/.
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

# close: delete a work folder when nothing in it would be lost: no change, stash or local commit off the remote in any
# clone, every work branch in the base of its source repo, and nothing in the folder but clones, gate files and the
# effort-ladder counter (attempts.json). With --discard the request the work records goes back to pending; with
# --start-over the remote work branches go first and the request stays in doing/.
cmd_close() {
  local work="" discard=0 start_over=0 entry clone src base branch problems="" clones rel="" name="" failed=0 file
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
  [ -d "$work_root/$work" ] || die 1 "not found: tmp/work/$work"
  for entry in "$work_root/$work"/* "$work_root/$work"/.[!.]*; do
    [ -e "$entry" ] || continue
    case "${entry##*/}" in gate-*.md | .gate-* | .request | attempts.json | agent-*.compose.yaml | agent-*.ports.env) continue ;; esac
    if [ ! -d "$entry/.git" ] || ! git -C "$entry" config --get aiwp.branch >/dev/null; then
      problems+="  ${entry##*/}: not a clone made by open"$'\n'
      continue
    fi
    clone="$entry"
    branch="$(git -C "$clone" config --get aiwp.branch)"
    src="$(git -C "$clone" config --get aiwp.source || echo '')"
    base="$(git -C "$clone" config --get aiwp.base || echo developer)"
    [ -z "$(git -C "$clone" status --porcelain)" ] || problems+="  ${clone##*/}: files changed and not committed"$'\n'
    [ -z "$(git -C "$clone" stash list)" ] || problems+="  ${clone##*/}: a stash"$'\n'
    [ -z "$(off_remote "$clone")" ] || problems+="  ${clone##*/}: commits not on the remote"$'\n'
    if [ -z "$src" ] || ! git -C "$clone" rev-parse -q --verify "refs/heads/$branch" >/dev/null ||
      ! git -C "$src" merge-base --is-ancestor "$(git -C "$clone" rev-parse "refs/heads/$branch")" "$base" 2>/dev/null; then
      problems+="  ${clone##*/}: $branch is not in $base of ${src#"$root"/}"$'\n'
    fi
  done
  if [ -n "$problems" ] && [ "$discard" -eq 0 ]; then
    printf 'refused: closing tmp/work/%s would lose:\n%s' "$work" "$problems" >&2
    echo "run the gate, push, or close with --discard to delete it anyway (remote branches stay)" >&2
    exit 1
  fi
  # The request the work records: checked before anything is deleted.
  rel="$(work_request "$work")"
  name="${rel#custom/requests/doing/}"
  if [ -n "$rel" ] && [ "$discard" -eq 1 ]; then
    if [ -f "$root/$rel" ]; then
      require_committed_request "requests/doing/$name"
      [ "$start_over" -eq 1 ] || [ ! -e "$custom_root/requests/$name" ] ||
        die 1 "refused: custom/requests/$name exists, so $rel cannot go back there: rename one of them in custom/ first; nothing was deleted"
    else
      echo "attention: $rel is not in doing/ (moved or deleted): no request to move"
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
    [ "$failed" -eq 0 ] || die 1 "refused: a remote work branch of tmp/work/$work stays (above); the folder is kept"
  fi
  [ "${#clones[@]}" -eq 0 ] || destroy_copies "${clones[@]}" || echo "attention: a copy group of tmp/work/$work was not destroyed (above); the folder goes anyway"
  destroy_playgrounds "$work" || echo "attention: a playground of tmp/playground/$work was not destroyed (above); the folder goes anyway"
  rm -rf "${work_root:?}/$work"
  echo "closed: tmp/work/$work"
  if [ -z "$rel" ]; then
    return 0
  elif [ "$discard" -eq 0 ]; then
    [ ! -f "$root/$rel" ] || echo "attention: $rel is still in doing/: /merge moves it to qa/; status lists it as stale until then"
  elif [ "$start_over" -eq 1 ]; then
    file="$root/$rel"
    # Only a "## Stopped" section no "Discarded on" line follows yet: the next reader must not resume from it.
    if awk '/^## Stopped/ { s = NR } /^Discarded on [0-9-]+: started over\.$/ { d = NR } END { exit !(s > d) }' "$file"; then
      printf '\nDiscarded on %s: started over.\n' "$(date +%Y-%m-%d)" >>"$file"
      commit_custom "chore(requests): start over $name" \
        "- tmp/work/$work discarded with its remote work branches; the request stays in doing/" "requests/doing/$name" ||
        die 1 "the commit of $rel failed: commit it by path in custom/"
    fi
    echo "request: $rel stays in doing/: open the new clone with the same --branch and --request $name"
  else
    git -C "$custom_root" mv -- "requests/doing/$name" "requests/$name" ||
      die 1 "$rel could not go back to custom/requests/: move it by hand (git -C custom mv), then commit by path"
    commit_custom "chore(requests): put back $name" "- tmp/work/$work discarded: the request is pending again" \
      "requests/doing/$name" "requests/$name" ||
      die 1 "the commit of custom/requests/$name failed: the file moved but is not committed; commit both paths by path in custom/"
    echo "request: custom/requests/$name (pending again)"
  fi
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
# both pushed once. Refused with the reason, nothing changed: a request in doing (its clone open, or not), in dev, qa
# or main, a plan promoted.
cmd_drop() {
  local spec="" reason="" by="" has_reason=0 has_by=0 out kind name status path works scope source target readme
  local details=() paths=()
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
  require_clean_custom requests/index.json plans/index.json archive/index.json
  out="$(index_cmd show "$spec" --json 2>&1)" || [ "$?" -eq 1 ] || die 2 "${out#error: }"
  read -r kind name status path < <(printf '%s' "$out" | python3 -I -c '
import json, sys
item = json.load(sys.stdin)["item"]
print(item["kind"], item["name"], item["status"], item["path"])') || die 1 "the index could not be read: bash scripts/aiwp-cmds.sh index check"
  if [ "$kind" = request ]; then
    works="$(works_recording "custom/requests/doing/$name.md" | tr '\n' ' ')"
    [ -z "$works" ] ||
      die 1 "refused: request:$name is in progress in tmp/work/${works% } (its clone is open): a drop never deletes the work of another session; close it first (bash scripts/aiwp-cmds.sh close ${works%% *} --discard), then drop; nothing was changed"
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
  git -C "$custom_root" add -A -- "${paths[@]}" || die 1 "git add failed in custom/: the drop is written, not committed; commit ${paths[*]} by path in custom/"
  if ! git -C "$custom_root" diff --cached --quiet -- "${paths[@]}"; then
    commit_custom_only "chore($scope): drop $name" "- custom/$source -> custom/$target" "${paths[@]}" ||
      die 1 "the commit of the drop failed: it is written, not committed; commit ${paths[*]} by path in custom/"
  fi
  [ "$has_reason" -eq 0 ] || details+=("reason=$(python3 -I -c 'import json, sys; print(json.dumps(sys.argv[1]))' "$reason")")
  [ "$has_by" -eq 0 ] || details+=("by=$by")
  [ "${#details[@]}" -eq 0 ] || index_cmd set "$kind:$name" "${details[@]}" ||
    die 1 "the reason or the substitute of $kind:$name was not recorded (above): the drop is committed; run bash scripts/aiwp-cmds.sh index set $kind:$name ${details[*]}, then commit by path in custom/"
  readme="$(archive_readme)"
  paths=(archive/index.json)
  [ ! -e "$custom_root/requests/index.json" ] || paths+=(requests/index.json)
  [ -z "$readme" ] || paths+=("$readme")
  git -C "$custom_root" add -- "${paths[@]}" || die 1 "git add failed in custom/: commit ${paths[*]} by path in custom/"
  if ! git -C "$custom_root" diff --cached --quiet -- "${paths[@]}"; then
    commit_custom_only "chore($scope): record the drop of $name" \
      "$([ "$has_reason" -eq 0 ] || printf -- '- reason: %s\n' "$reason")$([ "$has_by" -eq 0 ] || printf -- '- by: %s, the references to it moved there\n' "$by")$([ -z "$readme" ] || printf -- '- the README of the archive')" \
      "${paths[@]}" || die 1 "the second commit of the drop failed: commit ${paths[*]} by path in custom/"
  fi
  push_custom
}

# archive [--plans|--requests] [--days <n>]: the requests in main and the plans promoted for more than <n> days
# (default 7) go to the archive, listed first, in one commit of custom/, pushed; nothing to archive: nothing committed.
cmd_archive() {
  local out kind name rel readme requests=0 plans=0 body="" paths=(archive/index.json) coll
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
  git -C "$custom_root" add -A -- "${paths[@]}" ||
    die 1 "git add failed in custom/: the archive is written, not committed; commit ${paths[*]} by path in custom/"
  commit_custom_only "chore(archive): archive $requests requests and $plans plans" "${body%$'\n'}" "${paths[@]}" ||
    die 1 "the commit of the archive failed: it is written, not committed; commit ${paths[*]} by path in custom/"
  push_custom
}

# Succeeds when an argument names a clone of tmp/work/: <work>/<clone>, tmp/work/<work>/<clone> or its absolute path.
is_clone_arg() {
  local given="${1#tmp/work/}"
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
    folder="$root/tmp/deploy/$(clone_name "$repo" "$src")-main"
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

# _stop-check: Claude Code Stop hook. Blocks the end of a reply once while a clone has commits not on its remote.
cmd_stop_check() {
  local active clone stale=""
  # A second stop in a row means the session already tried: let it end, so the hook never loops.
  active="$(python3 -I -c 'import json, sys
try:
    print("yes" if json.load(sys.stdin).get("stop_hook_active") else "no")
except ValueError:
    print("no")')"
  [ "$active" = no ] || exit 0
  for clone in "$work_root"/*/*/; do
    clone="${clone%/}"
    [ -d "$clone/.git" ] || continue
    git -C "$clone" config --get aiwp.branch >/dev/null 2>&1 || continue
    [ -z "$(off_remote "$clone")" ] || stale+="${clone#"$work_root"/} "
  done
  [ -n "$stale" ] || exit 0
  python3 -I -c 'import json, sys; print(json.dumps({"decision": "block", "reason": sys.argv[1]}))' \
    "Commits not on the remote in tmp/work: ${stale% }. Run bash scripts/aiwp-cmds.sh push <work>/<clone> for each; if the push cannot run, tell the human why and stop."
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
  up) cmd_up "$@" ;;
  down) cmd_down "$@" ;;
  deploy) cmd_deploy "$@" ;;
  rollback) cmd_rollback "$@" ;;
  playground) cmd_playground "$@" ;;
  index) exec python3 -I -B "$root/scripts/index.py" --root "$custom_root" "$@" ;;
  drop) cmd_drop "$@" ;;
  archive) cmd_archive "$@" ;;
  _destroy-copies)
    # The copy groups and the playgrounds of a work (every clone) or of one clone: close and the gate's merge.
    [ $# -eq 1 ] || die 2 "usage: _destroy-copies <work>[/<clone>]"
    rc=0
    if [[ "$1" == */* ]]; then
      target="$(clone_path "$1")"
      destroy_playgrounds "$(basename "$(dirname "$target")")" "${target##*/}" || rc=1
      destroy_copies "$target" || rc=1
    else
      [[ "$1" =~ $work_re ]] && [ -d "$work_root/$1" ] || die 1 "not found: tmp/work/$1"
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
  _scan-range)
    # The gate's own check: every commit of <sha> that <base ref> does not have, whatever any remote holds.
    [ $# -eq 3 ] || die 2 "usage: _scan-range <clone> <sha> <base ref>"
    check_commits "$1" "$2 --not $3"
    ;;
  _stop-check) cmd_stop_check ;;
  *) echo "error: unknown command: $command" >&2; usage >&2; exit 2 ;;
esac
