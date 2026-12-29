#!/usr/bin/env bash
# Claude Code PreToolUse hook for the Bash tool: the human confirms a destructive or outward command, alone in its
# call; a commit that carries a secret, a change to the read-only core of an installed workspace and a way around the
# person's merge order are refused, and so are a move of the git flow a session may not make (guard_flow.py), a change
# to the machine's network and a Docker network created while scripts/docker-network.py check reports a conflict; a
# line that stays in one clone of .work/clones/ (Docker in the task's own group) is allowed with no question. The decision logic lives in guard-bash.py, next to this file.
set -euo pipefail

# Prints the command reference.
usage() {
  cat <<'USAGE'
Usage: scripts/guard-bash.sh [--help]

PreToolUse hook (matcher: Bash). Reads the hook JSON on stdin. Most commands are left to Claude Code's own permission
mode (auto mode judges destruction); this hook holds only what the workspace never lets through:
  deny  a git command that writes in projects/ or in the core (the workspace repo): commit, merge, push, reset,
        checkout, switch, rebase, branch or tag changes, stash push/pop, worktree, update-ref, config set, a fetch
        into a local branch, diff --output... Reads run (status, log, diff, show, fetch, branch -a, stash list...).
        The repo is the one git writes: --git-dir/GIT_DIR, else the one found from where git runs (inside .git too),
        plus the work tree and the local paths a push, fetch, clone, init, config --file or worktree names.
        projects/ and the core change only through scripts/aiwp-cmds.sh gate, the steps of the git flow, apply and
        the steps of /normalize-projects (developer, checkpoint, bring). A git command whose
        repo cannot be told (git -C "$VAR") asks.
  deny  terraform or tofu apply, destroy, import, taint, untaint, force-unlock, refresh, test, state rm/mv/push and
        workspace delete, anywhere: only scripts/aiwp-cmds.sh apply runs them, from main of projects/<repo>.
  deny  git push --no-verify and git commit --no-verify, or any prefix git accepts for them, git commit -n, git merge
        --no-verify and git pull --no-verify, anywhere: they skip the hooks of the clone (the commit lock of the git
        flow, the pre-push secret scan).
  deny  the git flow (git-flow BR-5, BR-7; the logic in guard_flow.py, next to this file):
        - in a clone of .work/clones/, a git command that would move a permanent branch (developer, qa, main, master; the
          table: python3 -I scripts/git-flow.py table) or a tag, with the reason of git-flow.py check-ref: a commit,
          merge, cherry-pick, revert, am, pull, rebase, reset to another commit or filter-branch on one (HEAD read in
          the clone, or the permanent branch a checkout or switch earlier on the line moved to); git branch creating,
          forcing, renaming or copying one; checkout, switch or worktree add -b, -B, -c, -C or --orphan of one;
          update-ref of one (or HEAD on one) or of a tag, and update-ref --stdin; a fetch into one; a push to one
          (named, HEAD:, no refspec on one, :<it>) or of a tag (named, refs/tags/, a deletion), --all, --branches,
          --mirror, --tags, --follow-tags, --prune, a wildcard; git tag creating or moving one; git config of
          core.hooksPath, hook.*, include.*, includeIf.* or --edit, and of the clone's own settings (aiwp.*, which
          its hooks read). Default deny: a git subcommand the flow guard does not judge, which could write a remote
          or a ref with no hook to see it (send-pack, http-push, receive-pack, fast-import, for-each-repo, subtree,
          the remote-* helpers, any unknown one), and a shell alias (!...). An alias of the repository is followed.
          Deleting a local branch or tag of the clone runs. scripts/facade/git refuses the same at run time (but the
          aiwp.* settings, which the flow's scripts write) for a command from a session: CLAUDECODE set, or Claude
          Code among the processes above it, or that cannot be told (scripts/setup-claude.sh puts it on PATH).
          Nothing releases these locks inside a session, a ! command the person types included;
        - anywhere, git's own program run by its file (git-send-pack, git-http-push, git-update-ref, git-remote-*...),
          which the flow guard reads only as git <subcommand>;
        - a line that writes, moves or deletes the hooks or the configuration of a clone of .work/clones/ (.git/hooks/,
          .git/config, or the .git folder that holds them), by a path it names (links resolved, a wildcard that may
          match them, a redirection, what xargs gets, interpreter code): any command but a reader (cat, ls, grep...)
          and a git read counts. Naming the clone's folder itself does not. scripts/guard-write.sh refuses a Write,
          Edit or NotebookEdit of any path inside a .git folder.
  deny  a git commit in custom/ that carries a file named .env or local.settings.json, or a secret that
        scripts/validate.sh --only secrets finds in its files; asks when that scan cannot run. Commits in the clones
        of .work/clones/ are checked by their pre-push hook instead (scripts/aiwp-cmds.sh --help).
  deny  a way around the person's merge order (/merge is the person's): a line that sets, exports, unsets or clears
        CLAUDECODE or CLAUDE_CODE_SESSION_ID (VAR=x, export, declare, unset, read, printf -v, ${VAR:=x}, env -u,
        env -i, env -, exec -c); one that writes, moves, deletes or links a path under .history/merge-orders/ of the
        root, or a folder that holds it (a redirection, or any command but a reader such as cat, ls, grep; interpreter
        code or a Docker mount (-v <it>:/d, --mount source=<it>,...) that names it; links resolved, from the folder
        the command runs in); and one that may run, copy, move, link or write scripts/session-title.py, the
        UserPromptSubmit hook that records the order, named in any word or redirection (a wildcard or braces that
        match it too): any command but a reader; a reader (cat, less, ls, grep, wc) too unless it is the one command
        of the line, with no pipe and no redirection.
  deny  a line that writes, moves, deletes or links a path under .work/cache/ (of the root, or any folder of that
        name), or a folder that holds the root's: the bytecode the hooks run (scripts/run-cached.py), which a file
        put there would replace; read the same way as the merge orders (any command but a reader that names a path in
        it, interpreter code or a Docker mount that names it, links resolved). Reading it runs.
  deny  a change to the machine's network (rules/security.md, hard rule; the session would lose the AI service):
        ip addr/route/link/rule/neigh... add, del, change, replace, set, flush (abbreviations too: ip l s, ip r d);
        ifconfig <if> with changes; route add/del/delete/change/flush; nmcli connection up/down/add/modify/delete,
        device set/connect/disconnect, networking on/off, radio ... on/off, general hostname/logging <value>/reload;
        iptables, ip6tables, arptables, ebtables (-legacy, -nft) -A -D -I -R -F -Z -N -X -P -E, their -restore and
        -apply (but --test); nft add, flush, delete..., -f, -i (but -c); ufw (but status, show, app list/info,
        --dry-run); firewall-cmd --add-*, --remove-*, --set-*, --reload...; pfctl -e -d -f -F -k -K -z -x -L,
        -T add...; resolvectl dns/domain/default-route/llmnr/mdns/dnssec/dnsovertls/nta <link> <value>, revert,
        systemd-resolve --set-*/--revert; networksetup -set*, -create*, -delete*, -add*, -remove*; systemctl (--user
        too) start, stop, restart, reload, enable, disable, mask, kill... and service, rc-service, invoke-rc.d,
        /etc/init.d/<unit> of NetworkManager, systemd-networkd, systemd-resolved, networking, network, firewalld,
        ufw, nftables, iptables, netfilter-persistent, dnsmasq, wpa_supplicant, iwd, resolvconf (patterns too);
        wg-quick up/down/save, wg set/setconf/addconf/syncconf; sysctl -w net.* or net.*=<value>. Also a write, an
        emptying, a deletion, a move or an editor (vim, nano, sudoedit...) of /etc/docker/, ~/.docker/daemon.json,
        ~/.config/docker/daemon.json, the colima.yaml of ~/.colima (COLIMA_HOME), /etc/resolv.conf, /etc/netplan/, /etc/NetworkManager/, /etc/systemd/network/, /etc/systemd/resolved.conf*,
        /etc/network/, /run/systemd/resolve/, /proc/sys/net/ and the firewall's files (/etc/iptables/, /etc/ufw/,
        /etc/firewalld/, /etc/nftables.conf, /etc/pf.conf...), or a folder that holds one: by a redirection, tee, cp,
        mv, install, ln, dd, truncate, rm, sed -i, xargs, or interpreter code that names one with a write; ~ and $HOME
        read. Through sudo, env, bash -c, su -c, nsenter and the other wrappers. Read-only forms run (ip route show,
        ip a s, nmcli general status, iptables -L, nft list, ufw status, resolvectl status, cat /etc/resolv.conf).
        The commands of the Docker engine are not judged here: systemctl (--user too), service, rc-service and
        invoke-rc.d of docker, docker.socket and containerd, colima (every subcommand and option) and dockerd run
        (docker rm, rmi, volume rm and network rm keep their own rules above). aiwp network, aiwp network --fix and
        python3 -I scripts/docker-network.py fix are never refused: Docker's network configuration files change only
        through that fix.
  ask   ip -batch and sysctl -p, --load, --system: the settings come from a file it does not read.
  deny  creating a Docker network while python3 -I scripts/docker-network.py check --json reports a conflict
        (rules/security.md, hard rule): docker network create, docker compose up, create, run, watch, docker-compose
        the same, docker stack deploy, docker swarm init or join (sudo, env, bash -c, docker -H/--context too). The
        reason names the conflict and the way out: box C (docker-network.py check --box C), the fix (docker-network.py
        fix, or aiwp network --fix in a terminal). The check runs only for such a line, once, with its own limit of
        20 s; no Docker engine answering, or nothing colliding: silent (the command fails or runs on its own). A
        docker compose run of the workspace's own containers (docker/compose.yaml, docker/sonar/compose.yaml: the
        validations, the gate, gitleaks, the Sonar scanner) is no publication and never runs it. aiwp-cmds.sh up,
        deploy and rollback check by themselves (docker-network.py guard).
  ask   the same line when the check gives no answer in time, or one it cannot read.
  ask   deleting a database: docker volume rm/prune, docker compose down -v / rm -v, docker system prune --volumes,
        docker rm -v; DROP or TRUNCATE given to a SQL client (psql, mysql, mariadb, sqlite3, sqlcmd, mongosh,
        duckdb); dropdb, mysqladmin drop, dotnet ef database drop, prisma migrate reset or db push --force-reset,
        rails/rake db:drop, db:reset, db:purge; rm of a .data folder or of a .db, .sqlite, .mdf or .ldf file. Not in
        the task's own Docker group (see allow below): there they run with no question.
  ask   deleting, moving or emptying tools/observability/.data of the root, Grafana's data, anything in it or a folder
        that holds it, whatever the rest of the line is and wherever it runs, an approved clone included: rm, rmdir,
        mv, shred, truncate, find -delete or -exec rm, rsync --delete, cp, dd, sed -i or a redirection into it, xargs
        fed by a find, interpreter code, a Docker mount (-v <it>:/d, --mount source=<it>,...) or ssh that names it.
  ask   scripts/aiwp-cmds.sh apply --apply and close --discard (run, by a shell, or by source). The steps of the git
        flow (promote, bugfix) ask nothing (git-flow BR-8): they run under the person's order (/promote, /bugfix)
        and the locks of the flow.
  warn  scripts/aiwp-cmds.sh deploy (updates the final stack of a project from a branch), checkpoint (pushes the
        checkpoint tags), developer --create (creates developer on the remote), qa --create (creates qa on the
        remote, the adoption of the git flow) and gate --untested (a normalization without its tests), run, by a shell or by source: no hard rule, so no question. It prints
        {"systemMessage":"WARNING: <what was seen> — <why it may be a problem> — <what the human can do>"} with no
        permission decision: Claude Code's own permission mode decides, and no "Run it alone" applies. A deny or an
        ask of the same line keeps its decision; an ask or a "Run it alone" shows the line's warnings with it, in the
        same systemMessage; a warned line is never allowed by the clone rule below.
  ask   git configuration on the line that can run a command (-c core.fsmonitor, core.sshCommand, a pager, an alias,
        a hooks folder, diff.external, remote.*.fetch, --config-env, --exec-path, --upload-pack, GIT_CONFIG_*,
        GIT_SSH_COMMAND, GIT_EDITOR...), once every verdict of the same line without it passed (a deny wins), only in
        the core, a repository of projects/, custom/, a repository it cannot tell (no folder, a $ in it, in -C,
        --git-dir or --work-tree) and git run on another machine, container or user; the reason names what was
        found, never a value. In a clone of .work/clones/, a repository under tmp/ or any other and a folder with no
        repository it is silent, and never allowed by the clone rule. An alias the line defines wins over the
        repository's of that name, as in git, in the flow guard.
  deny  a git command that could run a hooked one (commit, push, merge, pull, rebase, cherry-pick, revert, am; an
        alias of the line, of a file it includes or of the repository that leads to one; a shell alias; an alias it
        cannot read; a subcommand it does not know) whose core.hooksPath comes from the line (-c, --config-env,
        GIT_CONFIG_KEY_<n>, GIT_CONFIG_PARAMETERS) or from a file the line includes (include.path,
        includeIf.<condition>.path), or an include it cannot read, anywhere. The reads and an alias that leads only
        to one (git -c core.hooksPath=x status, log) are not denied for it. An alias defined in a file the line
        includes is followed too.
In an installed workspace (the nearest folder above a path with .aiwp/manifest.json, any workspace, not only this
one), the core is every path that is not under a writable path: the root itself included. The writable paths are what
scripts/aiwp.sh _writable prints, run next to this script (custom projects tmp .work .claude .history .aiwp and the tool
outputs); the root of an installation is not a git repository: the repositories are custom/ and each project, and
the core changes only through aiwp. Outside an installed workspace (this repository's own tree) none of this applies.
  deny  chmod, chown or chgrp whose target reaches the core: links resolved (one the same line makes with ln or cp -l/-s
        too), relative to the folder it runs in (cd, pushd), -R, --reference, options among the files, "--"; also run by
        sudo, env, bash -c, xargs or parallel (judged by what the line feeds them and the folder they run in), and find
        -exec/-execdir/-ok (judged by the folders find walks, as -R). A -R or find that follows links in the tree (-L,
        -H) denies anywhere in a workspace. A glob (* ? [ {) passes only when the folder of its literal prefix is
        writable and no .. follows the wildcard; a -R or glob over a folder that holds this workspace denies.
  deny  git init (--bare, --separate-git-dir, -C <dir>, --git-dir) or git clone whose new repository lands in the core.
  ask   chmod, chown or chgrp of a path held in a variable the line does not set, inside an installed workspace; a
        file in a writable folder that has other hard links; and any of these when scripts/aiwp.sh _writable fails.
  deny  aiwp update, rollback and repair (also ~/.local/bin/aiwp, scripts/aiwp.sh, bash scripts/aiwp.sh, sudo, env,
        bash -c): they swap or restore the read-only core, so the rules of the open session; aiwp forget, which
        changes the registry of workspaces; and aiwp alone or aiwp -- <arguments>, which opens the workspace and
        starts claude inside the session. The person closes the session and runs them in a terminal. Also an aiwp
        whose command word it cannot see (from xargs or parallel, a variable, a command substitution). aiwp check,
        version, list, new (aiwp refuses it over a registered folder) and --help run silently, as does bash -n.
A command given to scripts/aiwp-cmds.sh run <work>/<clone> -- ... is judged in the clone's folder.
  deny  "Run it alone: ..." instead of a question above when the line holds other commands too (joined by ;, &&, ||,
        & or a newline at the top level; a pipeline, a subshell, a compound command (if, for, while, case, { }) and
        what is nested in the asked command (bash -c, $(...)) count as one; a cd, pushd, popd or an assignment alone,
        with no redirection, travels with the asked command). Run the other commands first, then the
        asked one alone in its own call, so the question shows only it. A line that runs a file it wrote itself
        (cat > f.sh ... && bash f.sh) keeps the question: alone, later, that file is not seen. The warnings of the
        line's other commands are shown with the refusal (systemMessage), as with a question.
  allow a line it can tell stays in one clone, .work/clones/<yyyy-mm-dd>-<slug>/<clone>/ (the work trail), when no deny or
        ask above applies:
        - every command runs in that clone (a cd into it from the root counts; scripts/aiwp-cmds.sh run
          <work>/<clone> -- <command> of this workspace counts, wherever it runs, and its command is judged in the
          clone);
        - every path it names stays in that clone, out of its .git (the hooks that scan and push), and is no local
          secret file (.env, local.settings.json, env/<name>.env): each argument and
          each token of it (code or a message given as one word), the value after = (--out=x, of=x, DESTDIR=x), the
          value glued to a short option (-o/x), each piece between colons, every redirection target; read from the
          folder the command runs in, links resolved. /dev/null and 2>&1 are fine; a URL is not a path (file: is);
        - nothing it runs acts on a remote system or outside the clone: git push (the clone's hooks push; a push by
          hand is never allowed), git remote add/set-url, git config writes, ssh, scp, rsync, sftp, curl, wget, cloud
          and cluster CLIs (aws, az, gcloud, kubectl, helm, terraform, tofu, pulumi, gh, glab...), a remote word
          (push, publish, deploy, release, upload, login: npm publish, mvn deploy, twine upload, gem push), a global
          install (npm -g, --location=global, npm link, pip --user, python3 -m pip --user, uv --system, go install,
          cargo install, uv tool install, gem install, bundle --system, dotnet tool -g, composer global, conda, mamba,
          pipx, brew), npm config, links (ln, cp -s), kill, sudo, xargs.
          Installing dependencies (npm install, pip install, uv sync, go mod download, mvn, gradle, dotnet restore) is
          not remote. SQL clients on the host and the workspace scripts (aiwp, aiwp-cmds.sh other than run,
          aiwp-gate.sh) are never allowed here: they keep their own rules;
        - nothing deletes or moves the clone's .git or a folder that holds it (rm -rf ., mv . x, find . -delete,
          find . -exec rm);
        - Docker only in the task's own group, the compose project agent_<MMDD>-<slug> or agent_<MMDD>-<slug>--<clone>
          (a double dash: a work slug never holds one) of that clone's work .work/clones/<yyyy-mm-dd>-<slug>/ (an existing
          clone folder), run from the clone with no docker global option and no DOCKER_* or COMPOSE_* variable on the
          line: docker compose -p <group> (or --project-name), -f naming only files of the clone or the copy's
          override .work/clones/<work>/agent-<clone>.compose.yaml, with down (-v, --volumes, --remove-orphans, -t, service
          names), ps, logs, stop, restart, top, images, port, pause, unpause (not config: it prints env files), or
          exec with only -T -i -t -d -e -w -u --index (grouped short options read as docker does) into a service
          whose running containers, by docker ps and docker inspect, are attached only to networks that are
          internal (no route out), carry the label of the group and keep the host's gateway out (gateway_mode_ipv4
          and _ipv6 isolated, Docker 28+).
          Then anything runs there with no question (a shell, an interpreter, a database tool and its DROP): it
          cannot reach another machine. A service that publishes ports is also on the non-internal <group>_edge
          network, so exec there, Docker that does not answer, no container, host or none networking keep today's
          rules; so does a container that is not, by allowlist: labeled com.aiwp.copy.safe=true (aiwp-cmds.sh up
          writes it on each service it judged safe, "false" on each it printed a WARNING for; no label, or any
          other value, keeps today's rules), not privileged, no added capabilities, its own pid,
          ipc, uts and cgroup namespaces (or those of a container of the group), no devices, no security option but
          no-new-privileges, and every mount a volume of the group or a bind of a folder inside the clone (not the
          clone itself, not its .git);
          docker rm, rmi, image rm, volume rm or inspect, network rm of resources that all carry the label
          com.docker.compose.project=<group> (docker inspect, 5 s; Docker that does not answer, a resource with no
          label or of another group: today's rules).
          docker compose up, build, start, run, create, cp, attach, watch, an option outside these lists and docker
          run are left to them: the copy starts only through scripts/aiwp-cmds.sh up <work>/<clone>, which writes
          its override and refuses a service that is not safe.
        It stays silent when it cannot tell: a word with $ (a variable, a substitution) or ~, a brace expansion, a
        wildcard that may leave (a dot segment after it, a match that is a link out), a folder it does not know, two
        clones, a redirection with no command, a nested text it could not read.
  anything else, and --help of any program -> silent (the normal permission flow decides).
How it reads the line: the way a shell groups it. Quotes, escapes, line continuations, # comments, redirections (never
taken as arguments), heredocs, $(...), backticks, <(...), subshells, arithmetic, if/then/do/{ and other keywords.
Where the command runs: it follows git -C <dir>, --git-dir, GIT_DIR=, export, and a cd, pushd or popd earlier in the
line, each inside its own subshell; a cd "$VAR" is followed when VAR is set in the line or in the environment.
Where it looks for a command:
  - after wrappers (sudo, env, timeout, xargs, time, flock, watch, nohup, parallel, sshpass...) with their options
    apart or glued (sudo -u app, sudo -iu app), after runners (uv run, npx, op run, aws-vault exec...), and after "--"
    of any program (<script> -- <command>);
  - in the text of bash -c, eval, trap, env -S, flock -c, su -c, git submodule foreach, and of ssh (its words joined,
    as the remote shell reads them; options before or after the host);
  - in what docker exec/run, docker compose exec/run (with -f, -p, --profile...), kubectl exec and
    scripts/heavy-run.sh launch;
  - in what reaches the stdin of a shell (bash, ssh host, su, sudo -s, docker exec -i c sh), when the line shows it: a
    heredoc, a here-string, an echo or printf piped in, a file the line wrote;
  - in a script the same line writes (cat > f <<EOF, tee f, echo ... > f) and then runs (bash f, ./f, source f,
    bash < f, psql -f f).
A heredoc body is otherwise data; with an unquoted delimiter, its $(...) and backticks are read, because they run.
A command it cannot read (an open quote) asks when it names a guarded program. Malformed input, no python3, any
internal error and a run longer than 240 s ask too: never a silent pass, never a block of every command.
Not seen, by design: a command held in a variable or a function, what a script or an interpreter builds at run time
(an allowed line may run a script of the clone: the trail trusts the clone, not what the script does),
and what runs inside a container or another host beyond the command line given here. Other tools that change
permissions (setfacl, chattr, install -m, a chmod inside a script or an interpreter) are not judged. Grafana's data
and the merge orders: a container that mounts them (docker run -v), a path held in a variable the line does not set
(only its text is matched), archive extraction (tar -C, unzip -d); sudo, ssh localhost or an interpreter that starts
a process with a cleaned environment (only the shell forms above are seen). The own Docker group trusts its compose
files, which live in the clone. The machine's network: a command on another host (ssh) or in a container (docker
exec, docker run --network host) is not judged, nor a container that mounts its files; a line it cannot read that
names only ip, route, service or wg (common words) stays silent; podman and nerdctl keep their own networks, which the
check does not read.
This is a speed bump with the human's confirmation behind it, not a sandbox.
With the usage log on (scripts/usage-log.py), each deny or ask is recorded there: the guard and the decision only.
Workspace root: $CLAUDE_PROJECT_DIR, else the parent of this script's folder. The decision runs through
scripts/run-cached.py, its bytecode in .work/cache/python/ of that root.
Test seams: GUARD_BASH_DOCKER (docker binary), GUARD_BASH_VALIDATE (validate script), GUARD_BASH_NETWORK_CHECK (a
command that prints the JSON of docker-network.py check --json, instead of running it).

Example:
  echo '{"tool_input":{"command":"cd projects/x && git reset --hard"},"cwd":"/tmp"}' | scripts/guard-bash.sh
USAGE
}

# Records a deny, an ask or a block of this guard in the usage log when its flag is on (scripts/usage-log.py,
# product-urgent-fixes BR-10): the guard and the decision only, never what it judged; a failure of the log changes
# nothing. $1: the decision JSON printed, or the decision itself.
usage_note() {
  local decision="$1"
  case "$1" in
    *'"permissionDecision": "deny"'* | *'"permissionDecision":"deny"'*) decision=deny ;;
    *'"permissionDecision": "ask"'* | *'"permissionDecision":"ask"'*) decision=ask ;;
    deny | ask | block) ;;
    *) return 0 ;;
  esac
  [ -f "$root/.work/usage-log/on" ] || return 0
  python3 -I -B "$here/run-cached.py" "$root" "$here/usage-log.py" guard "$root" "$log_name" "$decision" \
    </dev/null >/dev/null 2>&1 || true
}

# Prints the decision that hands the command to the human, with the cause.
ask() {
  printf '{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"ask","permissionDecisionReason":"%s (%s). %s"}}\n' "$ask_what" "$1" "$ask_confirm"
  usage_note ask
}

case "${1:-}" in
  --help|-h) usage; exit 0 ;;
  "") ;;
  *) echo "error: unknown option: $1" >&2; usage >&2; exit 2 ;;
esac

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
root="${CLAUDE_PROJECT_DIR:-$(cd "$here/.." && pwd)}"
check=("$here/guard-bash.py" "$root")
ask_what="guard-bash could not evaluate the command"
ask_confirm="Confirm only if it does not write to projects/ or the core, does not change the permissions of the core, does not apply Terraform, does not delete a database, does not change the network of the machine and creates no Docker network."
log_name="guard-bash"
# The maintenance's scripts/caw-guard.sh sources this file, with no arguments, after setting guard_root (the root of its
# cache and usage log), guard_script and guard_arg (its check and the one argument it takes), guard_what and
# guard_confirm (the text of the ask around its cause) and guard_log (its name in the usage log); run as the hook, they
# are never read.
if [ "${BASH_SOURCE[0]}" != "$0" ]; then
  root="${guard_root:?}"
  check=("${guard_script:?}" "${guard_arg:?}")
  ask_what="${guard_what:?}"
  ask_confirm="${guard_confirm:?}"
  log_name="${guard_log:?}"
fi

if ! command -v python3 >/dev/null 2>&1; then
  # Reads the input to the end, so the caller's write does not fail on a closed pipe.
  [ -t 0 ] || cat >/dev/null
  ask "python3 missing"
  exit 0
fi

if ! errfile="$(mktemp 2>/dev/null)"; then
  [ -t 0 ] || cat >/dev/null
  ask "mktemp failed"
  exit 0
fi
trap 'rm -f "$errfile"' EXIT
# stdout carries only the decision; stderr (the exception type name, or python noise on success) stays apart.
# The script runs through scripts/run-cached.py, its bytecode kept in .work/cache/python/ of the workspace root.
if ! result="$(python3 -I -B "$here/run-cached.py" "$root" "${check[@]}" 2>"$errfile")"; then
  ask "$(head -c 80 "$errfile" | tr -cd 'A-Za-z0-9_ ' || true)"
  exit 0
fi
[ -z "$result" ] || printf '%s\n' "$result"
usage_note "$result"
