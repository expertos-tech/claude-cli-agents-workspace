#!/usr/bin/env bash
# test-side-scripts.sh: aiwp-stack.sh, aiwp-notes.sh and caw-publish.sh with stand-ins of docker and of every program
# they run, each recording its arguments: usage, refusals, group names, messages, exits and the order of the calls. No
# git repository is made here: a folder with a .git/HEAD stands for one, git is a stand-in that reads it, the change
# against the remote and the start commit of a request are canned answers, and deploy of main past its checkout is not
# covered.
# Usage: test-side-scripts.sh --tmp <folder> [--only <test>] [--help]
# --tmp <folder>: an existing folder outside the components' folder (the folder above ./aiwp-cmds/), required, with no
# fallback: each test's folder is made there and removed when it ends.
# Exit: 0 every test passed; 1 one failed; 2 a usage error.
# Example: test-side-scripts.sh --tmp ~/scratch --only test_up_names_the_group
set -uo pipefail

command_folder="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
W=2026-12-07-add-export
GROUP=agent_1207-add-export
failures=0

# stub <file> <body>: a Python stand-in that records its name and arguments, then runs its body.
stub() {
  local name="${1##*/}"
  mkdir -p "$(dirname "$1")"
  cat >"$1" <<EOF
import os, sys
name, args = '$name', sys.argv[1:]
with open('$T/log', 'a') as log:
    log.write(' '.join([name, *args]) + '\n')
def has(flag):
    return os.path.exists(os.path.join('$T/flags', flag))
def text(flag):
    return open(os.path.join('$T/flags', flag)).read() if has(flag) else ''
$2
EOF
}

# flag <name> [<text>]: what a stand-in answers.
flag() { printf '%s' "${2:-}" >"$T/flags/$1"; }

# repo <branch> <folder>: a folder that stands for a repository on that branch, for the stand-in of git alone.
repo() {
  mkdir -p "$2/.git"
  printf 'ref: refs/heads/%s\n' "$1" >"$2/.git/HEAD"
}

# fixture: a layout with a repository below projects/, a work of two paths and its programs, and their options.
fixture() {
  T="$(cd "$(mktemp -d "$TMP_ROOT/side-scripts.XXXXXX")" && pwd -P)"
  R="$T/ws"
  mkdir -p "$T/bin" "$T/flags" "$T/elsewhere" "$R/projects/acme/billing-web" "$R/custom" \
    "$R/.work/clones/$W/billing-api" \
    "$R/.work/clones/$W/billing-web"
  local folder
  for folder in "$R/custom" "$R/projects/billing-api" "$R/projects/acme/billing-web" \
    "$R/.work/clones/$W/billing-api" "$R/.work/clones/$W/billing-web"; do
    repo feat/x "$folder"
  done
  : >"$T/log"
  cat >"$T/profile.json" <<EOF
{"root": "ws", "works": ".work/clones", "repository": "given", "remote": "origin", "command": "aiwp-cmds.sh",
 "data_root": {"in": "own", "repository": "custom"},
 "work_name": {"pattern": "^[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9]+(-[a-z0-9]+)*$"},
 "caller": {"scripts": "../components",
   "repositories": {"base": "projects", "named": {"custom": null, "custom/pocs/*": "none"}}}}
EOF
  stub "$T/components/workbranch/workbranch.py" "
key = args[3].replace('/', '_')
sys.stdout.write(text('record_' + key))
sys.exit(0 if has('record_' + key) else 1)"
  stub "$R/scripts/agent-copy.py" "
if args[0] == 'up' and not has('up_refused'):
    group = text('up_group') or args[1]
    open(args[3], 'w').write('name: \"%s\"\n' % group)
if args[0] == 'list':
    sys.stdout.write(text('list'))
if args[0] == 'deploy-binds':
    print('--binds')
code = text(args[0] + '_rc')
if args[0] == 'bound-under':
    code = code or '1'
sys.exit(int(code or 0))"
  stub "$R/scripts/docker-network.py" "
point = 'recheck_rc' if '--project' in args else 'guard_rc'
sys.exit(int(text(point) or 0))"
  stub "$R/scripts/playground.py" "
if args[0] == 'status':
    print('playground: said')
sys.exit(int(text('playground_rc') or 0))"
  printf '%s\n' 'projects_changes() { cat "'"$T"'/flags/changes" 2>/dev/null || true; }' \
    'projects_find_repos() { :; }' >"$R/scripts/projects.sh"
  cat >"$T/bin/docker" <<EOF
#!/usr/bin/env bash
echo "docker \$*" >>"$T/log"
case " \$* " in
  *" --format json "*) cat "$T/flags/config" ;;
  *" --images "*) cat "$T/flags/images" 2>/dev/null ;;
  *" ps -aq "*) cat "$T/flags/ps" 2>/dev/null ;;
  " inspect "*) echo "billing-api-web:latest sha256:aaa" ;;
  " image ls "*) cat "$T/flags/tags" 2>/dev/null ;;
  " image inspect "*) [ ! -e "$T/flags/no_rollback" ] ;;
  *" up "*) exit "\$(cat "$T/flags/compose_rc" 2>/dev/null || echo 0)" ;;
esac
EOF
  # git -C <folder> <command>: what those scripts ask a repository, answered from its .git/HEAD and its files, and a
  # count of commits from the flag count when a test sets it; any other question fails, as in a repository with no
  # commit and no remote.
  cat >"$T/bin/git" <<EOF
#!/usr/bin/env bash
case " \$* " in
  *" diff --name-only refs/remotes/origin/developer "*) cat "$T/flags/diff" 2>/dev/null; exit 0 ;;
  *" log -1 --date=short "*) cat "$T/flags/start" ;;
  *" rev-parse --show-toplevel "*)
    top="\$(cd "\$2" && pwd -P)" || exit 128
    while [ ! -d "\$top/.git" ]; do [ "\$top" != / ] || exit 128; top="\$(dirname "\$top")"; done
    echo "\$top"
    ;;
  *" symbolic-ref "*) sed 's|^ref: refs/heads/||' "\$2/.git/HEAD" ;;
  *" ls-files --others "*) cd "\$2" && find . -path ./.git -prune -o -type f -print | sed 's|^\./||' | sort ;;
  *" rev-list --count "*) [ -e "$T/flags/count" ] || exit 128; cat "$T/flags/count" ;;
  *) exit 128 ;;
esac
EOF
  chmod +x "$T/bin/docker" "$T/bin/git"
  flag config '{"name": "billing-api"}'
  STACK=(--profile "$T/profile.json" --agent-copy "$R/scripts/agent-copy.py" --network "$R/scripts/docker-network.py"
    --playground "$R/scripts/playground.py" --playgrounds "$R/.work/playgrounds"
    --projects-lib "$R/scripts/projects.sh" --deploys "$R/.work/deploy" --custom "$R/custom")
}

# run <script> <args>: its output (stdout and stderr) in OUT, its exit in RC; run from a folder that is no part of the
# layout, so a script works on what its profile and its options give (AC-3).
run() {
  local script="$1"
  shift
  OUT="$(cd "$T/elsewhere" && PATH="$T/bin:$PATH" bash "$command_folder/$script" "$@" 2>&1)"
  RC=$?
}
stack() { run aiwp-stack.sh "${STACK[@]}" "$@"; }

fail() { echo "  FAIL $current: $1"; printf '%s\n' "$OUT" | sed 's/^/    | /'; bad=1; }
rc_is() { [ "$RC" -eq "$1" ] || fail "exit $RC, not $1"; }
has() { case "$OUT" in *"$1"*) ;; *) fail "no: $1" ;; esac; }
hasnt() { case "$OUT" in *"$1"*) fail "found: $1" ;; esac; }
is() { [ "$OUT" = "$1" ] || fail "not exactly: $1"; }
called() { grep -qxF -- "$1" "$T/log" || { fail "no call: $1"; sed 's/^/    log| /' "$T/log"; }; }
not_called() { ! grep -qF -- "$1" "$T/log" || fail "called: $1"; }

test_usage_of_each_script() {
  local script
  for script in aiwp-stack.sh aiwp-notes.sh caw-publish.sh; do
    run "$script" --help
    rc_is 0
    has "Usage: $script --profile <file>"
    hasnt shellcheck
    run "$script" --profile
    rc_is 2
    run "$script" --nope x
    rc_is 2
    has "unknown option: --nope"
  done
  run aiwp-stack.sh --profile "$T/profile.json"
  rc_is 2
  stack nope
  rc_is 2
  run aiwp-stack.sh down "$W/billing-api"
  rc_is 2
  has "--profile <file> is required"
  run aiwp-stack.sh --agent-copy scripts/agent-copy.py down x
  rc_is 2
  has "takes an absolute path"
  run aiwp-stack.sh --profile "$T/profile.json" up "$W/billing-api"
  rc_is 2
  has "up needs --agent-copy"
}

test_up_refuses_and_says_why() {
  stack up
  rc_is 2
  has "usage: up <work>/<clone> [-- <docker compose options>...]"
  stack up billing-api
  rc_is 1
  has "refused: up publishes a task's copy (<work>/<clone>); the final stack of projects/billing-api changes only by the person's /docker-deploy (aiwp-cmds.sh deploy billing-api [developer|main])"
  stack up "$W/nope"
  rc_is 1
  is "error: not found: $W/nope"
  mkdir "$R/.work/clones/$W/plain"
  stack up "$W/plain"
  rc_is 1
  has "not a clone: $W/plain"
  stack up ".work/clones/$W/billing-api/.git"
  rc_is 1
  has "not a clone"
  not_called agent-copy.py
}

test_up_names_the_group() {
  local clone="$R/.work/clones/$W/billing-api" other="$R/.work/clones/$W/billing-web"
  stack up "$W/billing-api" -- --pull always
  rc_is 0
  called "agent-copy.py up $GROUP $clone $R/.work/clones/$W/agent-billing-api.compose.yaml --fallback $GROUP--billing-api --custom-root $R/custom -- --pull always"
  called "docker-network.py guard --point up"
  called "docker-network.py guard --point up --project $GROUP"
  # Another path of the work: the group is taken, so its own name; an absolute path is the same target.
  stack up "$other"
  rc_is 0
  called "agent-copy.py up $GROUP--billing-web $other $R/.work/clones/$W/agent-billing-web.compose.yaml --custom-root $R/custom --"
  # The program took the fallback: the check after it is of that group.
  flag up_group "$GROUP--other"
  stack up ".work/clones/$W/billing-api"
  called "docker-network.py guard --point up --project $GROUP--other"
  flag up_rc 1
  stack up "$W/billing-api"
  rc_is 1
}

test_a_network_that_collides_blocks() {
  flag guard_rc 3
  stack up "$W/billing-api"
  rc_is 3
  has "blocked: nothing published (the Docker network check fails)"
  stack rollback billing-api
  rc_is 3
  stack deploy billing-api
  rc_is 3
  flag guard_rc 4
  stack up "$W/billing-api"
  rc_is 1
  has "the Docker network check could not run (exit 4): nothing published"
  not_called "agent-copy.py up"
}

test_a_collision_after_up_takes_the_group_down() {
  flag recheck_rc 3
  # A program that refused, with the override of an earlier up: that group is checked and goes, as today.
  printf 'name: "%s"\n' "$GROUP" >"$R/.work/clones/$W/agent-billing-api.compose.yaml"
  flag up_refused
  flag up_rc 1
  stack up "$W/billing-api"
  rc_is 3
  has "blocked: a network of $GROUP collides with a network of this machine: $GROUP goes down now"
  called "agent-copy.py destroy $GROUP"
  hasnt "could not be taken down"
  flag destroy_rc 1
  stack up "$W/billing-api"
  rc_is 3
  has "attention: $GROUP could not be taken down: stop it by hand (docker compose -p $GROUP down) before anything else"
}

test_down() {
  stack down
  rc_is 2
  is "error: usage: down <work>/<clone>"
  stack down "$W/billing-api" extra
  rc_is 2
  stack down billing-api
  rc_is 2
  has "the final stack is never stopped here"
  stack down "$W/billing-api"
  rc_is 0
  called "agent-copy.py down $GROUP"
}

test_no_docker() {
  # A PATH with everything these commands use but docker.
  local tools="$T/tools" name out
  mkdir "$tools"
  for name in bash dirname basename python3 sed head grep tr cat env; do
    ln -s "$(command -v "$name")" "$tools/$name"
  done
  ln -s "$T/bin/git" "$tools/git"
  for name in "up $W/billing-api" "down $W/billing-api" "rollback billing-api" "deploy billing-api"; do
    # shellcheck disable=SC2086  # two words on purpose
    out="$(PATH="$tools" bash "$command_folder/aiwp-stack.sh" "${STACK[@]}" $name 2>&1)"
    RC=$? OUT="$out"
    rc_is 1
    is "error: docker not found"
  done
  OUT="$(PATH="$tools" bash "$command_folder/aiwp-stack.sh" "${STACK[@]}" before-close "$W" 2>&1)"
  RC=$?
  rc_is 0
  has "Docker: not reachable: no copy destroyed"
  has "attention: a copy group of .work/clones/$W was not destroyed (above); the folder goes anyway"
}

test_deploy_refusals() {
  stack deploy
  rc_is 2
  has "usage: deploy <repo> [developer|main] [-- <docker compose options>...]"
  stack deploy "$W/billing-api"
  rc_is 1
  has "refused: $W/billing-api is a clone: its copy has no rollback tags and is not a final stack (publish it again with up)"
  stack deploy --help
  rc_is 1
  is "error: repo not found: --help"
  stack deploy custom
  rc_is 2
  has "<repo> is a repo of projects/ with a compose stack: custom"
  stack deploy ../x
  rc_is 2
  has "<repo> is a folder relative to projects/: ../x"
  stack deploy acme
  rc_is 1
  has "not the root of a git repo: acme"
  stack deploy billing-api
  rc_is 1
  has "projects/billing-api is on feat/x, not developer: the final stack deploys developer as it is checked out"
  flag config '{"name": "agent_1207-x"}'
  stack deploy billing-api
  rc_is 1
  has "refused: agent_1207-x is a task's copy group, not a final stack"
  flag config '{}'
  stack deploy billing-api
  has "no compose project in projects/billing-api"
  flag config 'nothing'
  stack deploy billing-api
  has "docker compose config failed in projects/billing-api"
  rm "$R/scripts/projects.sh"
  stack deploy billing-api
  rc_is 1
  is "error: scripts/projects.sh not found"
  not_called "up -d"
}

test_deploy_developer_tags_before_and_after() {
  local repo="$R/projects/rates"
  repo developer "$repo"
  flag config '{"name": "rates"}'
  flag ps $'c1\n'
  flag images $'billing-api-web:latest\nrates-db:1\nrates-new:1\n'
  flag tags $'rollback-20260101-000000\nrollback-20260102-000000\nrollback-20260103-000000\nrollback-20260104-000000\npublished-20260101-000000-abc\nlatest\n'
  # A word that is no branch goes to compose, the branch stays developer.
  stack deploy rates --pull always
  rc_is 0
  has "deploy: rates from projects/rates developer at nogit"
  has "rollback: billing-api-web:rollback-latest (sha256:aaa)"
  has "untagged: billing-api-web:rollback-20260101-000000"
  hasnt "untagged: billing-api-web:rollback-20260102-000000"
  has "rollback: rates-db:rollback-latest (published-20260101-000000-abc)"
  has "deployed: rates from projects/rates developer at nogit (rollback: aiwp-cmds.sh rollback rates)"
  called "docker compose -p rates --pull always up -d --build"
  [ "$(grep -nE 'tag sha256:aaa billing-api-web:rollback-latest|up -d --build|tag sha256:aaa billing-api-web:published-' "$T/log" |
    sed -E 's/.*(rollback-latest|--build|published).*/\1/' | tr '\n' ' ')" = "rollback-latest --build published " ] || fail "the order of the tags"
  flag tags ""
  stack deploy rates
  has "first publication of rates-db: no checkpoint yet"
  flag changes " M app.txt"
  stack deploy rates
  rc_is 1
  has "projects/rates has changes in its checkout: nothing deployed"
  rm "$T/flags/changes"
  : >"$T/log"
  flag compose_rc 9
  stack deploy rates
  rc_is 1
  has "docker compose up failed (exit 9); the images before it are <name>:rollback-latest: aiwp-cmds.sh rollback rates"
  not_called ":published-"
  flag recheck_rc 3
  stack deploy rates
  rc_is 3
  called "docker compose -p rates down"
}

test_deploy_main_guards_its_checkout() {
  local folder="$R/.work/deploy/acme--billing-web-main"
  mkdir -p "$folder"
  flag bound-under_rc 0
  stack deploy acme/billing-web main --pull always
  rc_is 1
  has "refused: a container binds .work/deploy/acme--billing-web-main, which is never deleted while in use; nothing deployed: "
  called "docker compose --pull always config --format json"
  flag bound-under_rc 3
  stack deploy acme/billing-web main
  rc_is 1
  has "Docker not reachable: .work/deploy/acme--billing-web-main is kept; nothing deployed"
  [ -d "$folder" ] || fail "the checkout was deleted"
}

test_rollback() {
  stack rollback
  rc_is 2
  stack rollback "$W/billing-api"
  rc_is 1
  has "its copy has no rollback tags"
  flag images $'billing-api-web:latest\nregistry.example.com:5000/acme/db:1\n'
  stack rollback billing-api -- --profile full
  rc_is 0
  has "rolled back: billing-api-web:latest <- billing-api-web:rollback-latest"
  called "docker tag registry.example.com:5000/acme/db:rollback-latest registry.example.com:5000/acme/db:1"
  called "docker compose --profile full up -d --no-build"
  called "docker-network.py guard --point rollback --project billing-api"
  flag recheck_rc 3
  stack rollback billing-api
  rc_is 3
  called "docker compose down"
  rm "$T/flags/recheck_rc"
  flag compose_rc 4
  stack rollback billing-api
  rc_is 4
  flag no_rollback
  stack rollback billing-api
  rc_is 1
  has "no rollback-latest tag for the images of this stack"
}

test_playground() {
  local said="usage: playground <work>/<clone> | <repo> [-- <docker compose options>...] | --stop <target> | --destroy <target> | --status [<target>]"
  local words play="$R/.work/playgrounds"
  for words in "" "--nope" "--stop" "--destroy a b" "--status a b" "billing-api extra"; do
    # shellcheck disable=SC2086  # each word an argument
    stack playground $words
    rc_is 2
    is "error: $said"
  done
  stack playground --stop custom
  rc_is 2
  has "the playground runs <work>/<clone> or a repo of projects/: custom"
  stack playground --stop "$W/a/b"
  rc_is 2
  has "not a clone of .work/clones/<work>/: $W/a/b"
  stack playground nope
  rc_is 1
  has "repo not found: nope"
  : >"$T/log"
  stack playground --status custom
  rc_is 0
  has "error: the playground runs"
  called "playground.py status --root $R --folder  --detail"
  stack playground --status
  called "playground.py status --root $R"
  stack playground --stop acme/billing-web/
  called "playground.py stop --root $R --folder $play/final/acme--billing-web"
  stack playground --destroy "$W/billing-api"
  called "playground.py stop --root $R --folder $play/$W/billing-api --delete"
  stack playground "$W/billing-api/" -- -f x.yaml
  rc_is 0
  called "playground.py start --root $R --source $R/.work/clones/$W/billing-api --folder $play/$W/billing-api --target $W/billing-api -- -f x.yaml"
  stack playground acme/billing-web
  called "playground.py start --root $R --source $R/projects/acme/billing-web --folder $play/final/acme--billing-web --target acme/billing-web --"
}

test_status_of_a_work() {
  local works="$R/.work/clones/$W" play="$R/.work/playgrounds"
  printf 'name: "%s"\n' "$GROUP" >"$works/agent-billing-api.compose.yaml"
  printf 'name: "%s--rates"\n' "$GROUP" >"$works/agent-rates.compose.yaml"
  mkdir -p "$play/$W/billing-api" "$play/final/billing-api"
  : >"$play/$W/billing-api/playground.json"
  : >"$play/final/billing-api/playground.json"
  flag list "$GROUP"$'\trunning 1/1\tweb:80->61500\n'
  stack status "$W" "$works/billing-api" feat/add-export
  rc_is 0
  is "  copy: $GROUP running 1/1 ports=web:80->61500"$'\n'"  playground: said"
  called "agent-copy.py list --under $works/billing-api --group $GROUP --group $GROUP--rates"
  # Two paths: each its own group, the groups of no path once.
  stack status "$W" "$works/billing-api" feat/add-export "$works/billing-web" feat/add-export
  called "agent-copy.py list --under $works/billing-web"
  flag list_rc 1
  stack status "$W" "$works/billing-web" feat/add-export
  rc_is 0
  is "  copy: the groups could not be listed"
  flag list_rc 3
  stack status "$W" "$works/billing-api" feat/add-export "$works/billing-web" feat/add-export
  rc_is 0
  is "Docker: not reachable"$'\n'"  playground: said"
  stack status --final
  rc_is 0
  is "playground: said"
  flag playground_rc 1
  stack status --final
  is "playground: .work/playgrounds/final/billing-api: its state cannot be read"
  stack status "$W" "$works/billing-api"
  rc_is 2
  # A layout with no copies and no playgrounds says nothing; one whose program is not there cannot reach Docker.
  run aiwp-stack.sh --profile "$T/profile.json" status "$W" "$works/billing-api" feat/add-export
  rc_is 0
  is ""
  run aiwp-stack.sh --profile "$T/profile.json" --agent-copy "$R/none.py" status "$W" "$works/billing-api" feat/x
  is "Docker: not reachable"
}

test_before_close_and_destroy_copies() {
  local works="$R/.work/clones/$W" play="$R/.work/playgrounds"
  printf 'name: "%s--rates"\n' "$GROUP" >"$works/agent-rates.compose.yaml"
  mkdir -p "$play/$W/billing-api" "$play/$W/billing-web"
  stack before-close "$W" "$works/billing-api" feat/x "$works/billing-web" feat/x
  rc_is 0
  is ""
  called "agent-copy.py destroy $GROUP--rates --under $works/billing-api --under $works/billing-web"
  called "playground.py stop --root $R --folder $play/$W/billing-web --delete"
  flag destroy_rc 1
  flag playground_rc 1
  stack before-close "$W" "$works/billing-api" feat/x
  rc_is 0
  has "attention: a copy group of .work/clones/$W was not destroyed (above); the folder goes anyway"
  has "attention: a playground of .work/playgrounds/$W was not destroyed (above); the folder goes anyway"
  stack destroy-copies "$W"
  rc_is 1
  rm "$T/flags/destroy_rc" "$T/flags/playground_rc"
  : >"$T/log"
  stack destroy-copies "$W/billing-api"
  rc_is 0
  called "agent-copy.py destroy --under $works/billing-api"
  called "playground.py stop --root $R --folder $play/$W/billing-api --delete"
  not_called billing-web
  stack destroy-copies
  rc_is 2
  is "error: usage: _destroy-copies <work>[/<clone>]"
  stack destroy-copies 2026-12-07-nope
  rc_is 1
  is "error: not found: .work/clones/2026-12-07-nope"
}

# notes <args>: aiwp-notes.sh with its two programs.
notes() {
  run aiwp-notes.sh --profile "$T/profile.json" --project-state "$T/state.sh" --custom-repos "$T/repos.sh" "$@"
}

test_notes_of_a_repository() {
  # shellcheck disable=SC2016  # the stand-ins expand their own arguments
  printf '%s\n' 'echo "state $*" >>"'"$T"'/log"' 'cat "'"$T"'/flags/state"' >"$T/state.sh"
  # shellcheck disable=SC2016
  printf '%s\n' 'echo "repos $*" >>"'"$T"'/log"' 'echo "missing tag: rates 1.2.0"; echo "ok: x"' >"$T/repos.sh"
  flag state $'project\ta\tb\tnone\t-\t0.3.0\t-\ta\tb\tc\td\tyes\n'
  notes state acme/billing-web
  rc_is 0
  called "state --porcelain -- acme/billing-web"
  has "attention: projects/acme/billing-web has a way down pending: a fix merged on main or qa is not in the branch below it yet (/bugfix takes it down); nothing is blocked"
  has "attention: projects/acme/billing-web has no AI-WORKSPACE-PROJECT marker: not a workspace project yet. Ask the person for authorization to run /normalize-projects acme/billing-web; the work goes on either way"
  flag state $'project\ta\tb\toutdated\t0.1.0\t0.3.0\t0.2.0,0.3.0\ta\tb\tc\td\tno\n'
  notes state billing-api
  is "attention: projects/billing-api is on workspace version 0.1.0, the workspace on 0.3.0, with migrations 0.2.0, 0.3.0 pending. Ask the person for authorization to run /normalize-projects billing-api; the work goes on either way"
  flag state $'project\ta\tb\tcurrent\t0.3.0\t0.3.0\t-\ta\tb\tc\td\tno\n'
  notes state billing-api
  is "state: projects/billing-api is up to date (marker 0.3.0)"
  flag state $'poc\ta\tb\tcurrent\t0.3.0\t0.3.0\t-\ta\tb\tc\td\tno\n'
  notes state billing-api
  is ""
  notes state
  rc_is 0
  # A legacy item repository (a repository of its own) says its versions with no tag; the repository of a type, an
  # item folder of it, and a folder that is no repository, say nothing.
  mkdir -p "$R/custom/tools/rates/.git" "$R/custom/pocs/.git" "$R/custom/pocs/cache-test"
  notes tags custom/tools/rates
  rc_is 0
  is "attention: rates 1.2.0, a published version with no tag; the work goes on"
  called "repos check custom/tools/rates"
  notes tags custom/pocs
  rc_is 0
  is ""
  not_called "repos check custom/pocs"
  notes tags custom/pocs/cache-test
  rc_is 0
  is ""
  not_called "repos check custom/pocs/cache-test"
  # after-open: the repository of each path is the source of its record.
  flag state $'project\ta\tb\tcurrent\t0.3.0\t0.3.0\t-\ta\tb\tc\td\tno\n'
  flag "record_${W}_billing-api" "source=$R/projects/billing-api"$'\n'
  flag "record_${W}_custom--tools--rates" "source=$R/custom/tools/rates"$'\n'
  flag "record_${W}_custom" "source=$R/custom"$'\n'
  local works="$R/.work/clones/$W"
  notes after-open --resume --request add-export "$W" "$works/billing-api" feat/x "$works/custom--tools--rates" feat/x \
    "$works/custom" feat/x "$works/none" feat/x
  rc_is 0
  is "state: projects/billing-api is up to date (marker 0.3.0)"$'\n'"attention: rates 1.2.0, a published version with no tag; the work goes on"
  notes after-open --release qa "$W" "$works/billing-api" HEAD
  rc_is 0
  is ""
  notes after-open "$W" "$works/billing-api"
  rc_is 2
  run aiwp-notes.sh --profile "$T/profile.json" state billing-api
  rc_is 0
  is ""
}

test_note_of_a_request_started_under_another_work() {
  local path="$R/.work/clones/$W/billing-api" title="chore(requests): start add-export"
  flag start "2026-12-05"$'\n'"$title"$'\n\n'"- in progress: .work/clones/2026-12-05-export, branch feat/export, repos billing-api"$'\n'
  notes after-open --request add-export "$W" "$path" feat/export
  rc_is 0
  is "attention: request:add-export started in .work/clones/2026-12-05-export: its Docker copy keeps its group and ports only under that name (open feat/export <repo>... --work 2026-12-05-export --request add-export --resume)"
  notes after-open --request add-export 2026-12-05-export "$path" feat/export
  is ""
  # The body start writes now names the branch: judged on a resume only, by the day of the start and the slug.
  flag start "2026-12-05"$'\n'"$title"$'\n\n'"- in progress on the branch feat/add-export"$'\n'
  notes after-open --request add-export "$W" "$path" feat/add-export
  is ""
  notes after-open --resume --request add-export "$W" "$path" feat/add-export
  rc_is 0
  is "attention: request:add-export started on 2026-12-05 on the branch feat/add-export: its Docker copy keeps its group and ports only under the work opened then, 2026-12-05-add-export by default (open feat/add-export <repo>... --work 2026-12-05-add-export --request add-export --resume)"
  notes after-open --resume --request add-export 2026-12-05-add-export "$path" feat/add-export
  is ""
  flag start "2026-12-05"$'\n'"$title"$'\n'
  notes after-open --resume --request add-export "$W" "$path" feat/add-export
  rc_is 0
  is ""
}

# publish_fixture: a layout whose repository is its root, with one work, its tools and its map of proofs.
publish_fixture() {
  C="$R/.work/clones/$W/ws"
  mkdir -p "$C" "$T/installed/custom/env"
  repo feat/x "$C"
  flag "record_${W}_ws" $'branch=feat/add-export\nbase=developer\n'
  stub "$T/proofs.py" "
for path in args[3:]:
    print(path + ': ' + ('installer' if path == 'install.sh' else 'docs'))
sys.exit(int(text('proofs_rc') or 0))"
  PUBLISH=(--profile "$T/profile.json" --agent-copy "$R/scripts/agent-copy.py" --proofs "$T/proofs.py" --base developer
    --tools workspace/tools --custom workspace/custom --install-script tests/test-install.sh
    --installed "$T/installed" --installed-env SIDE_INSTALLED --test-install-env SIDE_TEST_INSTALL)
}

test_publish_refusals() {
  publish_fixture
  run caw-publish.sh "${PUBLISH[@]}"
  rc_is 2
  is "error: usage: publish <work>[/<clone>]"
  run caw-publish.sh "${PUBLISH[@]}" --help
  rc_is 0
  run caw-publish.sh "${PUBLISH[@]}" nope
  rc_is 2
  is "error: <work> must be <yyyy-mm-dd>-<kebab-slug>: nope"
  run caw-publish.sh "${PUBLISH[@]}" "$W/a/b"
  rc_is 2
  is "error: <clone> must be a folder name of .work/clones/<work>/: $W/a/b"
  run caw-publish.sh "${PUBLISH[@]}" "$W/none"
  rc_is 1
  is "error: not found: .work/clones/$W/none"
  run caw-publish.sh "${PUBLISH[@]}" "$W/billing-api"
  rc_is 1
  is "error: not a clone made by open: .work/clones/$W/billing-api"
  run caw-publish.sh --profile "$T/profile.json" "$W"
  rc_is 2
  has "publish needs --agent-copy"
  run caw-publish.sh --tools ../x "$W"
  rc_is 2
  has "takes a path relative to the work branch path"
}

test_publish_routes() {
  publish_fixture
  mkdir -p "$C/workspace/tools/rates/docs" "$C/workspace/tools/console"
  run caw-publish.sh "${PUBLISH[@]}" "$W"
  rc_is 0
  has "attention: origin not fetched: compared with origin/developer as of the last fetch"
  has "nothing to publish: no tool and no path of the area installer (scripts/proofs.json) changed"
  echo x >"$C/workspace/tools/rates/README.md"
  echo x >"$C/workspace/tools/rates/docs/a.txt"
  run caw-publish.sh "${PUBLISH[@]}" "$W"
  has "nothing to publish: no tool"
  echo x >"$C/workspace/tools/rates/compose.yaml"
  echo x >"$C/workspace/tools/console/main.go"
  : >"$T/installed/custom/env/rates.env"
  run caw-publish.sh "${PUBLISH[@]}" "$W"
  rc_is 0
  has "copy: workspace/tools/rates"
  has "nothing to publish for workspace/tools/console: it has no compose.yaml"
  hasnt "test installation"
  called "agent-copy.py up $GROUP--rates $C/workspace/tools/rates $R/.work/clones/$W/agent-rates.compose.yaml --env-file $T/installed/custom/env/rates.env --custom-root $C/workspace/custom --allow-root $C --allow-root $T/installed/custom"
  flag up_rc 5
  SIDE_INSTALLED="$T/none" run caw-publish.sh "${PUBLISH[@]}" "$W"
  rc_is 1
  has "attention: $T/none/custom not found (SIDE_INSTALLED): the copy runs without the installed configuration"
  called "agent-copy.py up $GROUP--rates $C/workspace/tools/rates $R/.work/clones/$W/agent-rates.compose.yaml --allow-root $C"
  flag proofs_rc 4
  run caw-publish.sh "${PUBLISH[@]}" "$W"
  rc_is 1
  has "the map of proofs (scripts/proofs.json of the clone) could not be read: "
}

test_publish_makes_a_test_installation() {
  publish_fixture
  mkdir "$C/tests"
  echo x >"$C/install.sh"
  printf '%s\n' 'echo "workspace: here"; echo "PASS manifest"; echo "result: PASS"' >"$C/tests/test-install.sh"
  run caw-publish.sh "${PUBLISH[@]}" "$W/ws"
  rc_is 0
  has "test installation: from .work/clones/$W/ws (log: .work/clones/$W/agent-test-install.log)"
  has "  workspace: here"
  has "  result: PASS"
  hasnt "PASS manifest"
  has "published: test installation (above)"
  # shellcheck disable=SC2016  # the stand-in expands its own argument
  printf '%s\n' '#!/usr/bin/env bash' 'echo "FAIL $1"' 'exit 7' >"$T/other-install"
  chmod +x "$T/other-install"
  SIDE_TEST_INSTALL="$T/other-install" run caw-publish.sh "${PUBLISH[@]}" "$W"
  rc_is 1
  has "  FAIL $C"
  has "error: the test installation failed (exit 7): .work/clones/$W/agent-test-install.log"
}

# The version programs of promote: usage, their options, the refusals before any repository is read, and the calls of
# the workspace's release plan (a stand-in). The parts below share its words, which grow from one part to the next.
test_version_programs() {
  local words
  version_of_a_promotion
  version_of_a_fix_and_of_direct
  version_of_the_maintenance
  guides_of_a_promotion
  fixes_of_a_promotion
  documents_of_a_production
}

# The version program of each side for promote qa and main: its usage, its options, the release plan called.
version_of_a_promotion() {
  stub "$T/rp.py" "print('plan of ' + ' '.join(args))"
  stub "$T/gf.py" "print('custom' if args[-1].startswith('custom') else 'project')"
  words=(--root "$T" --remote origin --repos-base projects --release-tests "$T/release-tests" --release-plan "$T/rp.py"
    --projects "$T/rp.py" --git-flow "$T/gf.py" --projects-lib "$T/none.sh")
  run aiwp-version.sh --help
  rc_is 0
  has "Usage: aiwp-version.sh <options> repos <target> <project>..."
  run aiwp-version.sh --root "$T" plan qa x
  rc_is 2
  has "--root, --remote, --repos-base, --release-tests, --release-plan, --projects, --git-flow and --projects-lib"
  run aiwp-version.sh "${words[@]}" --repos-base ../projects plan qa x
  rc_is 2
  has "--repos-base takes a folder relative to the root: ../projects"
  run aiwp-version.sh "${words[@]}" deploy qa
  rc_is 2
  has "unknown mode: deploy"
  run aiwp-version.sh "${words[@]}" repos qa custom
  rc_is 2
  has "a repository of custom/ has no qa"
  run aiwp-version.sh "${words[@]}" plan qa --date 2026-12-22 --major acme/billing-api acme
  rc_is 0
  called "rp.py plan --root $T --tsv --date 2026-12-22 --major projects/acme/billing-api acme"
  run aiwp-version.sh "${words[@]}" plan qa acme
  rc_is 2
  run aiwp-version.sh "${words[@]}" commit a b
  rc_is 2
  has "usage: commit <repo path>"
  # The modes of main need the release plan of main; --major is not one of its options, --rc is.
  run aiwp-version.sh "${words[@]}" plan main --date 2026-12-22 acme
  rc_is 2
  has "--production <file> is required for the production"
  words+=(--production "$T/rp.py")
  run aiwp-version.sh "${words[@]}" plan main --date 2026-12-22 --major acme acme
  rc_is 2
  has "promote main takes no --major"
  run aiwp-version.sh "${words[@]}" plan main --date 2026-12-22 --rc acme acme
  rc_is 2
  has "--rc needs <repo>=<tag>"
  run aiwp-version.sh "${words[@]}" plan main --date 2026-12-22 --rc projects/acme/api=v1.1.0-rc.2 acme
  rc_is 0
  called "rp.py plan --root $T --tsv --date 2026-12-22 --rc projects/acme/api=v1.1.0-rc.2 acme"
  run aiwp-version.sh "${words[@]}" plan qa --date 2026-12-22 --rc x=y acme
  rc_is 2
  has "--rc goes with the production"
  run aiwp-version.sh "${words[@]}" final a b
  rc_is 2
  has "usage: final <repo path> promote|join"
  run aiwp-version.sh "${words[@]}" final "$T" deploy c m v1.1.0 1.1.0 v1.1.0-rc.1 2026-12-22 -
  rc_is 2
  has "final takes promote or join: deploy"
  run aiwp-version.sh "${words[@]}" close a b
  rc_is 2
  has "usage: close <repo path> <tip> <final>"
}

# The modes of a fix and the version commit of a promotion straight from developer to main.
version_of_a_fix_and_of_direct() {
  # The modes of a fix need flow-bugfix.py; each calls it with the repository, the commit and the target.
  run aiwp-version.sh "${words[@]}" fix-plan "$T" abc qa
  rc_is 2
  has "the modes of a fix need --bugfix"
  words+=(--bugfix "$T/rp.py")
  run aiwp-version.sh "${words[@]}" fix-plan "$T" abc
  rc_is 2
  has "usage: fix-plan <repo path> <sha> qa|main"
  run aiwp-version.sh "${words[@]}" fix-plan "$T" abc main
  rc_is 0
  called "rp.py version --repo $T --rev abc --target main"
  run aiwp-version.sh "${words[@]}" fix-order projects/a projects/b
  rc_is 0
  called "rp.py order --root $T projects/a projects/b"
  run aiwp-version.sh "${words[@]}" fix-commit "$T" abc qa v1.0.1-rc.1
  rc_is 2
  has "usage: fix-commit <repo path> <sha> qa|main <tag> <label> <yyyy-mm-dd>"
  # The version commit of a promotion straight from developer to main needs flow-direct.py, its changelog.
  run aiwp-version.sh "${words[@]}" direct-commit "$T" abc v1.1.0 1.1.0 2026-12-22
  rc_is 2
  has "direct-commit needs --direct"
  words+=(--direct "$T/rp.py")
  run aiwp-version.sh "${words[@]}" direct-commit "$T" abc v1.1.0
  rc_is 2
  has "usage: direct-commit <repo path> <sha> <tag> <label> <yyyy-mm-dd>"
  run aiwp-version.sh "${words[@]}" direct-commit "$T" abc v1.1.0 1.1.0 2026-12-22
  rc_is 1
  called "rp.py changelog --repo $T --rev abc --version 1.1.0 --date 2026-12-22 --remote origin"
  has "the version commit of v1.1.0 could not be made in"
}

# The version program of the maintenance and its plans of the proof: usage and the refusals of their options.
version_of_the_maintenance() {
  run caw-version.sh --help
  rc_is 0
  has "Usage: caw-version.sh <options> plan qa|main --repo <root> [--start <sha>]"
  run caw-version.sh plan qa
  rc_is 2
  has "--engine, --remote, --base, --series, --changelog, --product-series,"
  has "--product-changelog, --product-version, --product-path and --migrations are required"
  local caw=(--engine "$T/rp.py" --remote origin --base developer --series vm --changelog CHANGELOG.md
    --product-series v --product-changelog workspace/CHANGELOG.md --product-version workspace/VERSION
    --product-path workspace/ --product-path install.sh --migrations workspace/migrations)
  run caw-version.sh "${caw[@]}" --changelog ../CHANGELOG.md plan qa --repo "$T"
  rc_is 2
  has "--changelog takes a path relative to the repository: ../CHANGELOG.md"
  run caw-version.sh "${caw[@]}" plan staging --repo "$T"
  rc_is 2
  has "plan takes qa or main: staging"
  run caw-version.sh "${caw[@]}" candidate qa --repo "$T"
  rc_is 2
  has "candidate takes main"
  run caw-version.sh "${caw[@]}" plan qa --repo "$T"
  rc_is 2
  has "plan needs --start"
  run caw-version.sh "${caw[@]}" write main --repo "$T" --start x
  rc_is 2
  has "write needs --path and --tags"
  run caw-version.sh "${caw[@]}" write qa --repo "$T" --start x
  rc_is 2
  has "write needs --path and --tags"
  run caw-version.sh "${caw[@]}" write qa --repo "$T" --start x --path "$T" --tags "v1 x"
  rc_is 2
  has "--tags: [<product tag>] <maintenance tag>"
  # The date given (the caller's, by the clock of its profile) is the date the changelog is written with; another form
  # of a date is a usage error.
  local written="plan of to-rc --label 1.0.0-rc.1 --date 2026-12-27 --prefix vm $T/CHANGELOG.md"
  run caw-version.sh "${caw[@]}" write qa --repo "$T" --start x --path "$T" --tags vm1.0.0-rc.1 --date 27/12/2026
  rc_is 2
  has "--date takes <yyyy-mm-dd>: 27/12/2026"
  printf '## [Unreleased]\n\n- A change.\n' >"$T/CHANGELOG.md"
  flag count 0
  run caw-version.sh "${caw[@]}" write qa --repo "$T" --start x --path "$T" --tags vm1.0.0-rc.1 --date 2026-12-27
  rc_is 0
  has "version: vm1.0.0-rc.1, the maintenance's candidate of developer at x"
  called "rp.py ${written#plan of }"
  [ "$(cat "$T/CHANGELOG.md")" = "$written" ] || fail "CHANGELOG.md does not hold the date given: $(cat "$T/CHANGELOG.md")"
  rm -f "$T/flags/count"
  run caw-plan-qa.sh "$T"
  rc_is 2
  has "usage: caw-plan-qa.sh <worktree> <base> <commit>"
  run caw-plan-main.sh "$T" x
  rc_is 2
  has "usage: caw-plan-main.sh <worktree> <base> <commit>"
  run caw-version.sh "${caw[@]}" fix qa --repo "$T" --path "$T"
  rc_is 2
  has "fix needs --bugfix <file>"
  run caw-version.sh "${caw[@]}" --bugfix "$T/rp.py" fix main --repo "$T"
  rc_is 2
  has "fix needs --path"
  run caw-plan-fix-qa.sh "$T"
  rc_is 2
  has "usage: caw-plan-fix-qa.sh <worktree> <base> <commit>"
  run caw-plan-fix-main.sh "$T" x
  rc_is 2
  has "usage: caw-plan-fix-main.sh <worktree> <base> <commit>"
}

# The migration guides of a promotion to qa: one named for a version the changelog already numbered, one for the
# candidate in qa and one for a group pass; one named for a version nothing gives is refused, with the versions of the
# publication.
guides_of_a_promotion() {
  local caw=(--engine "$T/engine.py" --remote origin --base developer --series vm --changelog CHANGELOG.md
    --product-series v --product-changelog workspace/CHANGELOG.md --product-version workspace/VERSION
    --product-path workspace/ --migrations workspace/migrations)
  stub "$T/engine.py" "
if args[0] == 'parse':
    print('[{\"kind\": \"candidate\", \"version\": \"0.3.1\"}, {\"kind\": \"final\", \"version\": \"0.3.0\"}, {\"kind\": \"final\", \"version\": \"0.2.0\"}]')
elif '--json' in args:
    print('{\"groups\": [{\"version\": \"0.4.0\", \"title\": \"Export\"}]}')
else:
    print('candidate ' + args[args.index('--prefix') + 1] + '0.4.0-rc.1')"
  mv "$T/bin/git" "$T/git.kept"
  cat >"$T/bin/git" <<EOF
#!/usr/bin/env bash
case " \$* " in
  *" rev-list --count "*) echo 1 ;;
  *" tag "*) echo v0.1.0 ;;
  *" --diff-filter=A "*) cat "$T/flags/guides" ;;
  *" rev-parse "*) exit 1 ;;
esac
EOF
  chmod +x "$T/bin/git"
  flag guides $'workspace/migrations/0.2.0.md\nworkspace/migrations/0.3.1.md\nworkspace/migrations/0.4.0.md\n'
  run caw-version.sh "${caw[@]}" plan qa --repo "$T" --start x
  rc_is 0
  is "tags=v0.4.0-rc.1 vm0.4.0-rc.1"
  flag guides $'workspace/migrations/0.2.0.md\nworkspace/migrations/0.2.5.md\n'
  run caw-version.sh "${caw[@]}" plan qa --repo "$T" --start x
  rc_is 1
  has "error: workspace/migrations/0.2.5.md named for a version no group of this publication gets"
  has "(workspace/CHANGELOG.md: 0.4.0 Export; 0.3.1 (in qa))"
  mv "$T/git.kept" "$T/bin/git"
}

# The changelogs the fixes made inside a promotion need an entry in: the product's, the maintenance's, both, the
# maintenance's for a record path alone; the product changed with no product tag: refused, with the way out.
fixes_of_a_promotion() {
  local caw=(--engine "$T/engine.py" --remote origin --base developer --series vm --changelog CHANGELOG.md
    --product-series v --product-changelog workspace/CHANGELOG.md --product-version workspace/VERSION
    --product-path workspace/ --migrations workspace/migrations)
  mv "$T/bin/git" "$T/git.kept"
  cat >"$T/bin/git" <<EOF
#!/usr/bin/env bash
case " \$* " in
  *":(exclude)"*) cat "$T/flags/own" ;;
  *" rev-list --count "*) cat "$T/flags/product" ;;
esac
EOF
  chmod +x "$T/bin/git"
  local product own tags want
  while IFS='|' read -r product own tags want; do
    flag product "$product"
    flag own "$own"
    run caw-version.sh "${caw[@]}" fixes qa --path "$T" --start x --tags "$tags"
    rc_is 0
    is "${want//;/$'\n'}"
  done <<'EOF'
1|0|v1.0.0-rc.1 vm1.0.0-rc.1|changelog=workspace/CHANGELOG.md
1|1|v1.0.0-rc.1 vm1.0.0-rc.1|changelog=workspace/CHANGELOG.md;changelog=CHANGELOG.md
0|1|vm1.0.0-rc.1|changelog=CHANGELOG.md
0|0|vm1.0.0-rc.1|changelog=CHANGELOG.md
EOF
  flag product 1
  run caw-version.sh "${caw[@]}" fixes main --path "$T" --start x --tags vm1.0.0
  rc_is 1
  has "this promotion gives it no version (vm1.0.0): cancel the promotion"
  run caw-version.sh "${caw[@]}" fixes main --start x --tags vm1.0.0
  rc_is 2
  has "fixes needs --path"
  mv "$T/git.kept" "$T/bin/git"
}

# The document proof of a production: usage and the refusals of its places.
documents_of_a_production() {
  run aiwp-documents.sh --help
  rc_is 0
  has "Usage: aiwp-documents.sh --docs <flow-docs.py> --validate <validate.sh> --tree <folder> <repo> <from|-> <to>"
  run aiwp-documents.sh --docs "$T/rp.py" "$T" a b
  rc_is 2
  has "usage: aiwp-documents.sh --docs"
  run aiwp-documents.sh --docs "$T/rp.py" --validate "$T/rp.py" --tree "$T" relative a b
  rc_is 2
  has "<repo> takes an absolute path: relative"
  run aiwp-documents.sh --docs "$T/rp.py" --validate "$T/rp.py" --tree relative "$T" a b
  rc_is 2
  has "--tree takes an absolute path: relative"
}

# The migration records at the open of a fix: usage, the options that go apart, a release path and a branch that is no
# fix say nothing, missing programs and a folder that is no repository are attention lines with exit 0 (a refusal of the
# command the person asks); the usage of
# the modes of the way down, and a branch that is no fix saying nothing in them.
test_migration_records() {
  local words=(--root "$R" --library "$T/lib.sh" --writer "$T/w.py" --dir migration)
  run aiwp-migration.sh --help
  rc_is 0
  has "Usage: aiwp-migration.sh <options> after-open"
  run aiwp-migration.sh --root "$R" after-open w p b
  rc_is 2
  has "--root, --library, --writer and --dir are required"
  run aiwp-migration.sh "${words[@]}" after-open w p b
  rc_is 2
  has "one of --in-data <repo> and --in-path"
  run aiwp-migration.sh "${words[@]}" --dir ../migration --in-path after-open w p b
  rc_is 2
  has "--dir takes a folder relative to the repository: ../migration"
  run aiwp-migration.sh "${words[@]}" --agent-env 'A B' --in-path after-open w p b
  rc_is 2
  has "--agent-env takes the name of a variable: A B"
  run aiwp-migration.sh "${words[@]}" --in-path --in-data "$R/custom" after-open w p b
  rc_is 2
  has "--in-data and --in-path go apart"
  run aiwp-migration.sh "${words[@]}" --in-path after-open w p
  rc_is 2
  has "usage: after-open [options] <work> <path> <branch>"
  run aiwp-migration.sh "${words[@]}" --in-path after-open --release qa w "$R/custom" fix-qa/x
  rc_is 0
  is ""
  run aiwp-migration.sh "${words[@]}" --in-path after-open "$W" "$R/.work/clones/$W/billing-api" feat/x
  rc_is 0
  is ""
  run aiwp-migration.sh "${words[@]}" --in-path after-open "$W" "$R/.work/clones/$W/billing-api" fix-qa/x
  rc_is 0
  is "attention: migration: $T/w.py or $T/lib.sh not found: no migration record of $W"
  run aiwp-migration.sh "${words[@]}" --in-path command "$W" status -- "$R/.work/clones/$W/billing-api" fix-qa/x
  rc_is 1
  is "error: $T/w.py or $T/lib.sh not found: no migration record of $W"
  run aiwp-migration.sh "${words[@]}" --in-path nope w p b
  rc_is 2
  has "a mode: after-open, version, published, mode, step, outcomes, done or command"
  run aiwp-migration.sh "${words[@]}" --in-path step w qa
  rc_is 2
  has "usage: step <work> <lower> <way-down path> <path> <branch>"
  run aiwp-migration.sh "${words[@]}" --in-data "$R/custom" outcomes w qa
  rc_is 2
  has "usage: outcomes <work> <lower> <way-down path> <path> <branch>"
  run aiwp-migration.sh "${words[@]}" --in-path command w show
  rc_is 2
  has "usage: command [--records <repo>] <work> <subcommand> [args] -- <path> <branch>"
  for mode in "mode" "published --held" "done"; do
    # shellcheck disable=SC2086
    run aiwp-migration.sh "${words[@]}" --in-path $mode "$W" "$R/.work/clones/$W/billing-api" feat/x
    rc_is 0
    is ""
  done
}

only="" tmp=""
while [ $# -gt 0 ]; do
  case "$1" in
    --help | -h) sed -n '2,/^set /{/^set /d;s/^# \{0,1\}//;p;}' "${BASH_SOURCE[0]}"; exit 0 ;;
    --only) only="${2:-}"; [ -n "$only" ] || { echo "error: --only needs a test" >&2; exit 2; }; shift 2 ;;
    --tmp) tmp="${2:-}"; [ -n "$tmp" ] || { echo "error: --tmp needs a folder" >&2; exit 2; }; shift 2 ;;
    *) echo "error: unknown argument: $1 (--help)" >&2; exit 2 ;;
  esac
done
[ -n "$tmp" ] || { echo "usage: test-side-scripts.sh --tmp <folder> [--only <test>]" >&2; exit 2; }
[ -d "$tmp" ] || { echo "test-side-scripts.sh: --tmp $tmp: not a folder" >&2; exit 2; }
TMP_ROOT="$(cd "$tmp" && pwd -P)"
case "$TMP_ROOT/" in
  "$(cd "$command_folder/.." && pwd -P)"/*) echo "test-side-scripts.sh: --tmp $tmp: inside the components' folder" >&2; exit 2 ;;
esac
ran=0
for current in $(declare -F | sed -n 's/^declare -f \(test_.*\)$/\1/p'); do
  [ -z "$only" ] || [ "$current" = "$only" ] || continue
  ran=$((ran + 1))
  bad=0 OUT="" RC=0
  fixture
  "$current"
  rm -rf "${T:?}"
  if [ "$bad" -eq 0 ]; then echo "ok $current"; else failures=$((failures + 1)); fi
done
[ "$ran" -gt 0 ] || { echo "error: no test named $only" >&2; exit 2; }
echo "$ran tests, $failures failed"
[ "$failures" -eq 0 ]
