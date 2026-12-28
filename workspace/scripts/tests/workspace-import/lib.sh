#!/usr/bin/env bash
# The shared part of the scenarios of scripts/workspace-import.py (tests/workspace-import/): end to end with real git and
# no model, an invented older workspace (acme, billing-api) with local bare remotes, imported into a throwaway workspace
# whose validate.sh, secret scan of a range and Docker (gitleaks of the toolbox) are stubs. The real workspace is never
# touched. Sourced by test-workspace-import.sh and test-workspace-import-folders.sh, which define their test_* functions
# and end with: run_tests "$@".
# check takes the status of the test right before it on purpose: SC2319 does not apply.
# shellcheck disable=SC2319
# shellcheck disable=SC2034  # the suites read the variables set here


HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPTS="$(cd "$HERE/../.." && pwd)"
BASE="$(cd "$(mktemp -d)" && pwd -P)"
trap 'chmod -R u+rwX "$BASE" 2>/dev/null; rm -rf "$BASE"' EXIT
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.com GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.com
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE CLAUDECODE CLAUDE_CODE_SESSION_ID
FAILED=0
COUNT=0
OUT=""
RC=0
CURRENT=""
W=""
OLD=""
REMOTES=""
TODAY="$(date +%Y-%m-%d)"
# The secret scan of a history (scripts/aiwp-cmds.sh _scan-range) with no Docker: a commit that holds LEAKED fails it.
cat >"$BASE/scan-history.sh" <<'STUB'
#!/usr/bin/env bash
# shellcheck disable=SC2086
if git -C "$1" log -p $2 | grep -q LEAKED; then echo "leaks found: 1"; exit 1; fi
STUB
chmod +x "$BASE/scan-history.sh"
export AIWP_SECRETS_CMD="$BASE/scan-history.sh"
# gitleaks of the toolbox with no Docker (docker compose ... run gitleaks dir|git /work/<path>): a file, or a line a
# commit adds, that holds LEAKED is a finding; its JSON report as gitleaks prints it with --redact. Each call is logged;
# DOCKER_RC set: Docker is down.
mkdir -p "$BASE/bin"
cat >"$BASE/bin/docker" <<'STUB'
#!/usr/bin/env python3
import json, os, subprocess, sys
args = sys.argv[1:]
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'docker.log'), 'a') as log:
    log.write(' '.join(args) + '\n')
if 'gitleaks' not in args:
    sys.exit(1)
if os.environ.get('DOCKER_RC'):
    print('Cannot connect to the Docker daemon. Is the docker daemon running?', file=sys.stderr)
    sys.exit(int(os.environ['DOCKER_RC']))
mode, target = args[args.index('gitleaks') + 1 : args.index('gitleaks') + 3]
root = os.environ['WORKSPACE_DIR']
path = os.path.join(root, target[len('/work/'):])
found = []
if mode == 'dir':
    for top, dirs, files in os.walk(path):
        for name in files:
            full = os.path.join(top, name)
            if not os.path.islink(full) and os.path.isfile(full) and b'LEAKED' in open(full, 'rb').read():
                found.append({'File': target + '/' + os.path.relpath(full, path), 'RuleID': 'fake-leak', 'Commit': '',
                              'Secret': 'REDACTED', 'Match': 'REDACTED'})
else:
    opts = next(a[len('--log-opts='):] for a in args if a.startswith('--log-opts='))
    out = subprocess.run(['git', '-C', path, 'log', '-p', '--format=%x01%H', *opts.split()], capture_output=True,
                         text=True, errors='replace').stdout
    commit = file = ''
    for line in out.splitlines():
        if line.startswith('\x01'):
            commit = line[1:]
        elif line.startswith('+++ b/'):
            file = line[6:]
        elif line.startswith('+') and 'LEAKED' in line:
            found.append({'File': file, 'RuleID': 'fake-leak', 'Commit': commit, 'Secret': 'REDACTED'})
print(json.dumps(found))
STUB
chmod +x "$BASE/bin/docker"
export PATH="$BASE/bin:$PATH"
# The value of the .env files of the older workspace, made at each run (no scan of this repository can flag it): the
# import copies those files as they are, and the value is never printed, nor in any other file or in any commit.
ENV_VALUE="acme-env-$(od -An -N8 -tx1 /dev/urandom | tr -d ' \n')"

# The real git binary, behind any facade on PATH (scripts/facade/git, the maintenance's tests/facade/git): the first
# git of an absolute PATH entry not ending in /facade, else of getconf PATH. Inside a Claude Code session the facade
# refuses a hooks setting even in a fixture of the older workspace; the fixtures write theirs with this git.
real_git() {
  local entry system
  local -a entries
  system="$(getconf PATH 2>/dev/null)" || system=""
  IFS=: read -r -a entries <<<"$PATH:${system:-/usr/bin:/bin}"
  for entry in ${entries[@]+"${entries[@]}"}; do
    case "${entry%/}" in */facade) continue ;; /*) ;; *) continue ;; esac
    [ -f "$entry/git" ] && [ -x "$entry/git" ] && { printf '%s\n' "${entry%/}/git"; return 0; }
  done
  return 1
}

check() { # description, status (0 = ok)
  if [ "$2" -ne 0 ]; then
    FAILED=$((FAILED + 1))
    echo "FAIL $CURRENT: $1 (rc=$RC out=[$OUT])"
  fi
}
has() { case "$OUT" in *"$1"*) check "has [$1]" 0 ;; *) check "missing [$1]" 1 ;; esac; }
hasnt() { case "$OUT" in *"$1"*) check "unexpected [$1]" 1 ;; *) check "absent [$1]" 0 ;; esac; }
rc_is() { [ "$RC" -eq "$1" ]; check "rc $1" $?; }
eq() { [ "$2" = "$3" ]; check "$1: expected [$2] got [$3]" $?; }
file_has() { grep -qF -- "$2" "$1"; check "$1 has [$2]" $?; }

# Checks one field of a request's entry in the index of custom/ (scripts/index.py show): name, field, value (a text as
# it is, anything else as JSON: true, false, a list).
index_field() {
  local got
  local read='import json, sys; v = json.load(sys.stdin)["item"].get(sys.argv[1])
print(v if isinstance(v, str) else json.dumps(v))'
  got="$(cd "$W" && python3 -I -B scripts/index.py --root custom show "request:$1" --json 2>&1 |
    python3 -I -c "$read" "$2" 2>&1)"
  eq "index $1 $2" "$3" "$got"
}

# Checks that the index of custom/ passes its check (scripts/index.py check).
index_ok() {
  local got
  got="$(cd "$W" && python3 -I -B scripts/index.py --root custom check 2>&1)"
  eq "index check" "OK" "$got"
}

# Runs the script from the workspace root.
imp() {
  OUT="$(cd "$W" && timeout 120 python3 -I -B scripts/workspace-import.py "$@" 2>&1)"
  RC=$?
  case "$OUT" in *"$ENV_VALUE"*) check "BR-8b: a .env value printed by $1" 1 ;; esac
}

# BR-8b: the value of the .env files is in exactly the files given (the copies of a .env, relative to the workspace),
# in no other file (a FIFO skipped, never opened) and in no object of any repository of the workspace.
value_only_in() { # path...
  local expected found repo
  expected="$(printf '%s\n' "$@" | sort)"
  found="$(cd "$W" && grep -rlF -D skip -- "$ENV_VALUE" . 2>/dev/null | sed 's|^\./||' | sort)"
  eq "BR-8b: the .env value only in the copies of a .env" "$expected" "$found"
  while IFS= read -r repo; do
    ! git -C "$repo" cat-file --batch-all-objects --batch 2>/dev/null | grep -qF -- "$ENV_VALUE"
    check "BR-8b: no object of $repo holds the .env value" $?
  done < <(find "$W" -name .git -prune -print | sed 's|/\.git$||')
}

# A throwaway workspace: the scripts the import calls, projects/, tmp/, a custom/ repository, a tool in tools/, and a
# stub validate.sh that fails secrets when a listed file holds LEAKED (exit VALIDATE_RC instead, when set).
workspace() {
  W="$BASE/ws.$CURRENT"
  mkdir -p "$W/scripts/lib" "$W/projects" "$W/tmp" "$W/custom" "$W/tools/observability/src"
  cp "$SCRIPTS/workspace-import.py" "$SCRIPTS/prompt-log.py" "$SCRIPTS/aiwp-cmds.sh" "$SCRIPTS/aiwp-gate.sh" \
    "$SCRIPTS/custom-repos.sh" "$SCRIPTS/type-repo.py" "$SCRIPTS/git-flow.py" "$SCRIPTS/git-flow.json" \
    "$SCRIPTS/aiwp-project-state.sh" "$SCRIPTS/index.py" "$SCRIPTS/index.schema.json" "$W/scripts/"
  cp "$SCRIPTS/lib/aiwp-entry.sh" "$W/scripts/lib/"
  cp "$SCRIPTS/lib/projects.sh" "$SCRIPTS/lib/flow-hooks.sh" "$SCRIPTS/lib/index-driver.sh" "$SCRIPTS/lib/item-history.sh" \
    "$SCRIPTS/lib/type-legacy.sh" "$SCRIPTS/lib/type-journal.sh" "$W/scripts/lib/"
  cat >"$W/scripts/validate.sh" <<'STUB'
#!/usr/bin/env bash
root="$(cd "$(dirname "$0")/.." && pwd)"
echo "validate $*" >>"$root/validate.log"
[ -z "${VALIDATE_RC:-}" ] || { echo "error: docker is not running"; exit "$VALIDATE_RC"; }
files=""
while [ $# -gt 0 ]; do
  case "$1" in --files) files="$2"; shift ;; esac
  shift
done
while IFS= read -r f; do
  [ -n "$f" ] || continue
  if grep -q LEAKED "$root/$f"; then echo "FAIL secrets"; exit 1; fi
done <"$files"
echo "PASS secrets"
STUB
  printf '{"name": "observability"}\n' >"$W/tools/observability/package.json"
  printf 'export const panel = "latency";\n' >"$W/tools/observability/src/panel.js"
  printf 'export const alert = "errors";\n' >"$W/tools/observability/src/alert.js"
  git init -q -b main "$W/custom"
  printf '# custom\n' >"$W/custom/README.md"
  git -C "$W/custom" add README.md
  git -C "$W/custom" commit -q -m init
}

# A bare remote $REMOTES/$1.git with one commit on main (file $1.txt); prints nothing.
remote() {
  local seed="$BASE/seed.$CURRENT.$1"
  git init -q --bare -b main "$REMOTES/$1.git"
  git init -q -b main "$seed"
  printf '%s\n' "$1" >"$seed/$1.txt"
  git -C "$seed" add -A
  git -C "$seed" commit -q -m "first $1"
  git -C "$seed" push -q "$REMOTES/$1.git" main
  rm -rf "$seed"
}

# Commits a file in a repository.
commit_in() { # repo, file, content
  mkdir -p "$(dirname "$1/$2")"
  printf '%s\n' "$3" >"$1/$2"
  git -C "$1" add -- "$2"
  git -C "$1" commit -q -m "change $2"
}

# The older workspace, invented: the folder is a repository itself (the older workspace), with rules, a backlog, a
# .env; projects/billing-api (clean, with a worktree with changes and a detached worktree), projects/acme with
# projects/acme/billing-web nested, projects/reports with a branch never pushed, a work clone of billing-api in
# tmp/work/ with a branch never pushed, notes/ (a repository of its own: data), a code folder with no git and one
# that is a tool of this workspace (by name) and another one (by files).
older() {
  OLD="$BASE/old.$CURRENT"
  REMOTES="$BASE/remotes.$CURRENT"
  mkdir -p "$OLD" "$REMOTES"
  for r in billing-api acme billing-web reports notes; do remote "$r"; done
  git init -q -b main "$OLD"
  printf 'projects/\ntmp/\nnotes/\nworktrees/\n.env\n' >"$OLD/.gitignore"
  printf '# Older workspace\n' >"$OLD/CLAUDE.md"
  printf '# Agents\n' >"$OLD/AGENTS.md"
  mkdir -p "$OLD/rules" "$OLD/.claude/skills/queue" "$OLD/backlog/done"
  printf '# Review rule\n' >"$OLD/rules/review.md"
  printf '{}\n' >"$OLD/.claude/settings.json"
  printf -- '---\nname: queue\n---\n' >"$OLD/.claude/skills/queue/SKILL.md"
  printf '# Export invoices as CSV\n\nThe billing API exports the invoices of a month as CSV.\n\n- One row per invoice.\n' \
    >"$OLD/backlog/2026-11-09-export-invoices.md"
  printf '# Faster session queue\n\nThe review queue of the sessions waits too long.\n' >"$OLD/backlog/session-queue.md"
  printf '# Done long ago\n' >"$OLD/backlog/done/shipped.md"
  printf '# Backlog\n' >"$OLD/backlog/README.md"
  git -C "$OLD" add -A
  git -C "$OLD" commit -q -m "older workspace"
  printf 'API_TOKEN=%s\n' "$ENV_VALUE" >"$OLD/.env"
  mkdir -p "$OLD/projects" "$OLD/tmp/work/2026-10-01-fix-totals" "$OLD/worktrees"
  git clone -q "$REMOTES/billing-api.git" "$OLD/projects/billing-api"
  printf '.env\n' >"$OLD/projects/billing-api/.git/info/exclude"
  printf 'API_TOKEN=%s\n' "$ENV_VALUE" >"$OLD/projects/billing-api/.env"
  git -C "$OLD/projects/billing-api" worktree add -q -b feat/wt "$OLD/worktrees/billing-api-wt"
  printf 'changed\n' >>"$OLD/worktrees/billing-api-wt/billing-api.txt"
  printf 'new\n' >"$OLD/worktrees/billing-api-wt/draft.txt"
  git -C "$OLD/projects/billing-api" worktree add -q --detach "$OLD/worktrees/billing-api-spike"
  commit_in "$OLD/worktrees/billing-api-spike" spike.txt spike
  git clone -q "$REMOTES/acme.git" "$OLD/projects/acme"
  printf 'billing-web/\n' >"$OLD/projects/acme/.gitignore"
  git -C "$OLD/projects/acme" add .gitignore
  git -C "$OLD/projects/acme" commit -q -m ignore
  git -C "$OLD/projects/acme" push -q origin main
  git clone -q "$REMOTES/billing-web.git" "$OLD/projects/acme/billing-web"
  git clone -q "$REMOTES/reports.git" "$OLD/projects/reports"
  git -C "$OLD/projects/reports" switch -q -c feat/never-pushed
  commit_in "$OLD/projects/reports" monthly.txt monthly
  git -C "$OLD/projects/reports" switch -q main
  git clone -q "$REMOTES/billing-api.git" "$OLD/tmp/work/2026-10-01-fix-totals/billing-api"
  git -C "$OLD/tmp/work/2026-10-01-fix-totals/billing-api" switch -q -c fix/never-pushed
  commit_in "$OLD/tmp/work/2026-10-01-fix-totals/billing-api" totals.txt totals
  git clone -q "$REMOTES/notes.git" "$OLD/notes"
  mkdir -p "$OLD/tools/acme-cli" "$OLD/tools/observability" "$OLD/extras/dashboards/src"
  printf '{"name": "acme-cli"}\n' >"$OLD/tools/acme-cli/package.json"
  printf 'console.log("acme");\n' >"$OLD/tools/acme-cli/index.js"
  # A .env.local that is a FIFO: a scan or a copy that opened it would hang. The .env of the root is unreadable.
  printf 'API_TOKEN=%s\n' "$ENV_VALUE" >"$OLD/tools/acme-cli/.env"
  mkfifo "$OLD/tools/acme-cli/.env.local"
  chmod 000 "$OLD/.env"
  printf '{"name": "observability"}\n' >"$OLD/tools/observability/package.json"
  cp "$W/tools/observability/package.json" "$OLD/extras/dashboards/package.json"
  cp "$W/tools/observability/src/panel.js" "$W/tools/observability/src/alert.js" "$OLD/extras/dashboards/src/"
}

# A fingerprint of a folder: every path with its type, mode, size and modification time, the content hash of each
# readable regular file, and the refs of each repository; a change anywhere changes it.
fingerprint() {
  python3 -I -c '
import hashlib, os, stat, sys
for top, dirs, files in sorted(os.walk(sys.argv[1])):
    for name in sorted(dirs + files):
        path = os.path.join(top, name)
        info = os.lstat(path)
        line = [path, oct(info.st_mode), str(info.st_size), str(info.st_mtime_ns)]
        if stat.S_ISREG(info.st_mode) and os.access(path, os.R_OK):
            with open(path, "rb") as handle:
                line.append(hashlib.sha256(handle.read()).hexdigest())
        print(" ".join(line))
' "$1"
}

# The refs of every bare remote.
remote_refs() {
  local r
  for r in "$REMOTES"/*.git; do
    echo "$r"
    git -C "$r" for-each-ref --format='%(refname) %(objectname)'
  done
}

# The import of the main fixture up to the plan, with the answers of the person.
import_to_plan() {
  imp scan "$OLD"
  rc_is 0
  answers_to_plan
}

# The answers of the person to the questions of the main fixture, then the plan, every folder accounted (AC-10).
answers_to_plan() {
  imp answer R-1 data
  rc_is 0
  imp answer C-1 project
  rc_is 0
  imp answer B-1 billing-api --title "Export invoices as CSV"
  rc_is 0
  imp answer B-2 workspace
  rc_is 0
  imp plan
  rc_is 0
  accounted
}

# AC-10: every top folder of the older workspace in exactly one bucket of the latest plan; a folder with code in none
# fails.
accounted() {
  local plan out
  plan="$W/$(cd "$W" && python3 -I -B scripts/workspace-import.py status | sed -n 's/^plan: \([^ ]*\).*/\1/p')"
  if out="$(python3 -I "$HERE/accounted.py" "$OLD" "$plan" 2>&1)"; then check "AC-10" 0; else check "AC-10 every folder accounted: $out" 1; fi
}

# The id of the question (not moot) of a kind about a path of the older workspace, from the latest state.
qid() { # kind, path
  python3 -I -c '
import glob, json, os, sys
state = json.load(open(max(glob.glob(sys.argv[1] + "/custom/migrations/import-*.json"), key=os.path.getmtime)))
print(next(q["id"] for q in state["questions"] if q["kind"] == sys.argv[2] and q["subject"] == sys.argv[3]
           and q["status"] != "moot"))
' "$W" "$1" "$2"
}

# Folders with no repository of their own in the older workspace: Terraform and shell with no manifest, tracked by its
# repository in 2 commits; a project in parts; a folder of documents only, unreadable, with a FIFO.
code_folders() {
  mkdir -p "$OLD/ops/terraform" "$OLD/tools/billing-suite/api" "$OLD/tools/billing-suite/web/src" \
    "$OLD/tools/billing-suite/deploy" "$OLD/tools/billing-suite/docs" "$OLD/guides/setup"
  printf 'resource "null_resource" "a" {}\n' >"$OLD/ops/terraform/main.tf"
  git -C "$OLD" add ops
  git -C "$OLD" commit -q -m "infra"
  printf '#!/bin/sh\nterraform apply\n' >"$OLD/ops/terraform/apply.sh"
  git -C "$OLD" add ops
  git -C "$OLD" commit -q -m "apply"
  printf 'services: {}\n' >"$OLD/tools/billing-suite/docker-compose.yml"
  printf '# Billing suite\n' >"$OLD/tools/billing-suite/README.md"
  printf '#!/bin/sh\n' >"$OLD/tools/billing-suite/deploy/install.sh"
  printf '# Guide\n' >"$OLD/tools/billing-suite/docs/guide.md"
  printf 'module example.com/api\n' >"$OLD/tools/billing-suite/api/go.mod"
  printf 'package main\n' >"$OLD/tools/billing-suite/api/main.go"
  printf '{"name": "web"}\n' >"$OLD/tools/billing-suite/web/package.json"
  printf 'export {};\n' >"$OLD/tools/billing-suite/web/src/app.ts"
  printf '# Onboarding\n' >"$OLD/guides/onboarding.md"
  printf 'pdf\n' >"$OLD/guides/setup/steps.pdf"
  mkfifo "$OLD/guides/setup/notes.md"
  chmod 000 "$OLD/guides/onboarding.md" "$OLD/guides/setup/steps.pdf"
}


# Stage 3 of import-workspace-code-folders: what the rounds take is brought.

# Two folders the older workspace's own repository tracks: services/billing-worker (3 commits, then a change and a
# new file not committed) and services/ledger-sync (2 commits, no change since). BLOB_V1: the first main.py.
tracked_folders() {
  commit_in "$OLD" services/billing-worker/main.py 'print("v1")'
  BLOB_V1="$(git -C "$OLD" rev-parse HEAD:services/billing-worker/main.py)"
  commit_in "$OLD" services/billing-worker/README.md '# Billing worker'
  commit_in "$OLD" services/billing-worker/main.py 'print("v2")'
  printf 'print("v3")\n' >"$OLD/services/billing-worker/main.py"
  mkdir -p "$OLD/services/billing-worker/lib"
  printf 'rate = 1\n' >"$OLD/services/billing-worker/lib/extra.py"
  commit_in "$OLD" services/ledger-sync/sync.sh 'echo one'
  commit_in "$OLD" services/ledger-sync/sync.sh 'echo two'
}

# lab/acme-poc: a repository of its own with 3 commits, an untracked file and a .env; lab/billing-tool: a folder with
# no repository, and a .env.
poc_and_tool() {
  git init -q -b main "$OLD/lab/acme-poc"
  commit_in "$OLD/lab/acme-poc" hypothesis.md '# Hypothesis'
  commit_in "$OLD/lab/acme-poc" probe.py 'print("probe")'
  commit_in "$OLD/lab/acme-poc" probe.py 'print("probe 2")'
  printf 'draft\n' >"$OLD/lab/acme-poc/notes.txt"
  printf 'API_TOKEN=%s\n' "$ENV_VALUE" >"$OLD/lab/acme-poc/.env"
  mkdir -p "$OLD/lab/billing-tool"
  printf '#!/bin/sh\necho billing\n' >"$OLD/lab/billing-tool/run.sh"
  printf 'API_TOKEN=%s\n' "$ENV_VALUE" >"$OLD/lab/billing-tool/.env"
}

# The rounds: the ids given to each kind, the rest left behind; the backlog; the plan, every folder accounted.
rounds_to_plan() { # poc ids, tool ids, project ids (each a quoted list, maybe empty)
  local ids
  for kind in poc tool project; do
    case "$kind" in poc) ids="$1" ;; tool) ids="$2" ;; project) ids="$3" ;; esac
    # shellcheck disable=SC2086  # a list of ids, split on purpose
    imp answer --kind "$kind" $ids
    rc_is 0
  done
  imp answer R-1 data
  imp answer B-1 billing-api
  imp answer B-2 workspace
  imp plan
  rc_is 0
  accounted
}

# A snapshot of the older workspace for AC-11: every entry with its mode, size, time and hash, and for each repository
# its refs, its config and its status, read with no optional lock.
snapshot() {
  local repo
  fingerprint "$OLD"
  while IFS= read -r repo; do
    repo="$(dirname "$repo")"
    echo "repo $repo"
    git -C "$repo" for-each-ref --format='%(refname) %(objectname)'
    cat "$repo/.git/config"
    git --no-optional-locks -C "$repo" status --porcelain --ignored
  done < <(find "$OLD" -name .git -type d | sort)
}


# Runs every test_* function of the suite, or the one of --only <test_name>; exit 1 on a failed check.
run_tests() {
  local only="" tests t
  [ "${1:-}" != "--only" ] || only="${2:-}"
  tests="$(declare -F | awk '{print $3}' | grep '^test_')"
  [ -z "$only" ] || tests="$only"
  for t in $tests; do
    CURRENT="$t"
    "$t"
    COUNT=$((COUNT + 1))
  done
  if [ "$FAILED" -eq 0 ]; then echo "ok: $COUNT tests"; else echo "failed: $FAILED checks"; exit 1; fi
}
