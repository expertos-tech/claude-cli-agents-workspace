#!/usr/bin/env bash
# Scenarios of scripts/workspace-import.py (/import-workspace), end to end with real git and no model: an invented older
# workspace (acme, billing-api) with local bare remotes, imported into a throwaway workspace whose validate.sh is a stub.
# The real workspace is never touched. AC-n: the acceptance criteria of the request import-workspace.
# Run: bash scripts/tests/workspace-import/test-workspace-import.sh [--only <test_name>]
# check takes the status of the test right before it on purpose: SC2319 does not apply.
# shellcheck disable=SC2319
set -uo pipefail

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
# The value of the .env files of the older workspace: it must reach no file of the workspace.
ENV_VALUE="acme-env-value-7Qx2Lm9Zr4"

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

# Runs the script from the workspace root.
imp() {
  OUT="$(cd "$W" && timeout 120 python3 -I -B scripts/workspace-import.py "$@" 2>&1)"
  RC=$?
}

# A throwaway workspace: the scripts the import calls, projects/, tmp/, a custom/ repository, a tool in tools/, and a
# stub validate.sh that fails secrets when a listed file holds LEAKED (exit VALIDATE_RC instead, when set).
workspace() {
  W="$BASE/ws.$CURRENT"
  mkdir -p "$W/scripts/lib" "$W/projects" "$W/tmp" "$W/custom" "$W/tools/observability/src"
  cp "$SCRIPTS/workspace-import.py" "$SCRIPTS/prompt-log.py" "$SCRIPTS/aiwp-cmds.sh" "$SCRIPTS/aiwp-gate.sh" "$W/scripts/"
  cp "$SCRIPTS/lib/projects.sh" "$W/scripts/lib/"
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
  # The .env files are unreadable and one is a FIFO: a scan that opened one would fail or hang.
  printf 'API_TOKEN=%s\n' "$ENV_VALUE" >"$OLD/tools/acme-cli/.env"
  mkfifo "$OLD/tools/acme-cli/.env.local"
  chmod 000 "$OLD/.env" "$OLD/projects/billing-api/.env" "$OLD/tools/acme-cli/.env"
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

test_ac1_to_ac3_code_with_no_manifest_a_project_in_parts_and_documents() {
  workspace
  older
  code_folders
  local terraform suite guides plan
  imp scan "$OLD"
  rc_is 0
  has "1 folder(s) of documents only"
  terraform="$(qid C ops/terraform)"
  suite="$(qid C tools/billing-suite)"
  imp questions --json
  rc_is 0
  # AC-1: the evidence, with the real count of the older workspace's repository.
  has "2 file(s), "
  has ".sh:1 .tf:1; 2 file(s) tracked by the older workspace's repository, 2 commit(s)"
  # AC-2: one candidate, its parts in its evidence, none asked on its own.
  has "parts api/ deploy/ docs/ web/"
  hasnt "\"folder\": \"$OLD/tools/billing-suite/"
  # AC-3: the tree of the documents, nothing opened (a read would fail on the modes or hang on the FIFO).
  has "\"folder\": \"$OLD/guides\""
  has "setup/steps.pdf (4 B)"
  imp answer "$(qid D guides)" candidate
  rc_is 0
  guides="$(qid C guides)"
  imp answer "$terraform" tool
  imp answer "$suite" project
  imp answer "$guides" project
  imp answer "$(qid C tools/acme-cli)" project
  imp answer R-1 data
  imp answer B-1 billing-api
  imp answer B-2 workspace
  imp plan
  rc_is 0
  plan="$W/custom/migrations/import-$TODAY.md"
  file_has "$plan" "| \`ops/terraform/\` | brought (tool) | to \`custom/tools/terraform\`"
  file_has "$plan" "| \`tools/billing-suite/\` | brought (project) | to \`projects/billing-suite\`"
  ! grep -qF "\`tools/billing-suite/api/\`" "$plan"; check "a part is no row" $?
  accounted
  imp answer "$(qid D guides)" leave
  rc_is 0
  imp plan
  rc_is 0
  file_has "$plan" "| \`guides/\` | left behind | documents, judged neither a project of documents nor a guide |"
  accounted
}

# AC-4: six open candidates through the rounds, POCs, tools, projects; the last one left behind. AC-9: "foxtrot is a
# tool" after the plan writes it again, and apply waits for it.
test_ac4_and_ac9_the_rounds_and_an_adjustment() {
  workspace
  older
  local n plan
  for n in alpha bravo charlie delta echo foxtrot; do
    mkdir -p "$OLD/lab/$n"
    printf 'print("%s")\n' "$n" >"$OLD/lab/$n/main.py"
  done
  imp scan "$OLD"
  rc_is 0
  imp answer R-1 data
  imp answer "$(qid C tools/acme-cli)" leave
  rc_is 0
  imp questions --json
  has '"round": "poc"'
  has '"line": "1 file(s), '
  imp plan
  rc_is 1
  has "the round of POCs is open"
  imp answer --kind poc "$(qid C lab/alpha)" "$(qid C lab/bravo)"
  rc_is 0
  has "next round: tools (4 open"
  imp questions --json
  has '"round": "tool"'
  hasnt "$OLD/lab/alpha"
  imp answer --kind tool "$(qid C lab/charlie)" "$(qid C lab/delta)"
  rc_is 0
  imp answer --kind project "$(qid C lab/echo)"
  rc_is 0
  has "rounds closed; left behind, taken by no round: $(qid C lab/foxtrot)"
  imp answer B-1 billing-api
  imp answer B-2 workspace
  imp plan
  rc_is 0
  plan="$W/custom/migrations/import-$TODAY.md"
  file_has "$plan" "| \`lab/alpha/\` | brought (poc) | to \`custom/pocs/alpha\`"
  file_has "$plan" "| \`lab/bravo/\` | brought (poc) | to \`custom/pocs/bravo\`"
  file_has "$plan" "| \`lab/charlie/\` | brought (tool) | to \`custom/tools/charlie\`"
  file_has "$plan" "| \`lab/delta/\` | brought (tool) | to \`custom/tools/delta\`"
  file_has "$plan" "| \`lab/echo/\` | brought (project) | to \`projects/echo\`"
  file_has "$plan" "| \`lab/foxtrot/\` | left behind | taken by no round (POCs, tools, projects) |"
  file_has "$plan" "| \`tools/acme-cli/\` | left behind | left by the person |"
  file_has "$plan" "## Adjustments"
  accounted
  # AC-9: the person says "foxtrot is a tool".
  imp answer --kind tool "$(qid C lab/foxtrot)"
  rc_is 0
  imp apply --yes
  rc_is 1
  has "no plan for the current answers"
  [ ! -e "$W/projects/billing-api" ]; check "nothing applied before the plan is written again" $?
  imp plan
  rc_is 0
  file_has "$plan" "| \`lab/foxtrot/\` | brought (tool) | to \`custom/tools/foxtrot\`"
  accounted
  imp apply --yes
  rc_is 0
  [ -f "$W/custom/tools/foxtrot/main.py" ] && [ -f "$W/custom/pocs/alpha/main.py" ]; check "POCs and tools brought" $?
  eq "the project taken" "$W/projects/echo" "$(git -C "$W/projects/echo" rev-parse --show-toplevel)"
  file_has "$W/custom/tools/README.md" "| foxtrot | tool | |"
  file_has "$W/custom/pocs/README.md" "| alpha | poc | |"
}

test_scan_reads_the_older_workspace_and_asks_only_judgement() {
  workspace
  older
  imp scan "$OLD"
  rc_is 0
  has "state: custom/migrations/import-$TODAY.json"
  has "the older workspace itself is a repository, not brought"
  has "questions: 2 open"
  imp questions --json
  rc_is 0
  has '"id": "R-1"'
  has "$OLD/notes"
  has '"id": "C-1"'
  has "$OLD/tools/acme-cli"
  hasnt '"id": "P-'
  hasnt '"id": "B-'
  # The backlog questions come once every repository is settled and the rounds are closed, and accept the candidates
  # taken by the name of their destination (BR-9).
  imp answer R-1 data
  rc_is 0
  imp questions
  rc_is 0
  hasnt "B-1"
  imp answer C-1 project
  rc_is 0
  imp questions
  rc_is 0
  has "B-1"
  has "Export invoices as CSV"
  has "allowed: acme, acme-cli, acme/billing-web, billing-api, reports, workspace"
  has "B-2"
  hasnt "Done long ago"
  imp scan "$OLD"
  rc_is 0
  has "state: custom/migrations/import-$TODAY-2.json"
}

test_ac1_to_ac6_the_import_brings_projects_branches_and_requests() {
  workspace
  older
  local before_refs pending req
  before_refs="$(remote_refs)"
  import_to_plan
  local plan="$W/custom/migrations/import-$TODAY.md"
  [ -f "$plan" ]; check "plan written" $?
  # AC-6 and AC-4: the plan lists what is not imported.
  file_has "$plan" "$OLD/CLAUDE.md\`: an instruction file"
  file_has "$plan" "$OLD/rules/\`: an instruction file"
  file_has "$plan" "$OLD/.claude/\`: an instruction file"
  file_has "$plan" "$OLD/notes\`: data of the older workspace"
  file_has "$plan" "| \`$OLD/tools/acme-cli\` | project | \`projects/acme-cli\` | one commit \"import from the older workspace\": the older workspace's repository does not track it |"
  file_has "$plan" "$OLD/tools/observability\`: covered by \`tools/observability\` of this workspace (its name)"
  file_has "$plan" "$OLD/extras/dashboards\`: covered by \`tools/observability\` of this workspace (most of its files)"
  file_has "$plan" "the older workspace itself"
  file_has "$plan" "Faster session queue"
  imp apply --yes
  rc_is 0
  has "import applied"
  has "nothing was pushed"
  # AC-1: the three repositories at their paths, the branch never pushed, each origin the source's remote.
  local p
  for p in billing-api acme acme/billing-web reports; do
    eq "repo projects/$p" "$W/projects/$p" "$(git -C "$W/projects/$p" rev-parse --show-toplevel 2>/dev/null)"
  done
  eq "origin of billing-api" "$REMOTES/billing-api.git" "$(git -C "$W/projects/billing-api" remote get-url origin)"
  eq "origin of the nested one" "$REMOTES/billing-web.git" "$(git -C "$W/projects/acme/billing-web" remote get-url origin)"
  eq "origin of reports" "$REMOTES/reports.git" "$(git -C "$W/projects/reports" remote get-url origin)"
  eq "branch never pushed" "$(git -C "$OLD/projects/reports" rev-parse feat/never-pushed)" \
    "$(git -C "$W/projects/reports" rev-parse -q --verify refs/heads/feat/never-pushed)"
  eq "nothing pushed" "$before_refs" "$(remote_refs)"
  [ ! -e "$W/projects/notes" ] && [ ! -e "$W/projects/observability" ]
  check "AC-4: data and the tools this workspace covers not brought" $?
  # The code folder taken as a project: a new repository, one commit, no remote, its .env files left out.
  eq "the code folder taken as a project" "1" "$(git -C "$W/projects/acme-cli" rev-list --count main)"
  eq "its files" "index.js package.json" "$(git -C "$W/projects/acme-cli" ls-files | tr '\n' ' ' | sed 's/ $//')"
  eq "no remote" "" "$(git -C "$W/projects/acme-cli" remote)"
  # AC-2: the worktree's branch, and import/<worktree-name> at the detached HEAD.
  eq "worktree branch" "$(git -C "$OLD/projects/billing-api" rev-parse feat/wt)" \
    "$(git -C "$W/projects/billing-api" rev-parse -q --verify refs/heads/feat/wt)"
  eq "detached worktree" "$(git -C "$OLD/worktrees/billing-api-spike" rev-parse HEAD)" \
    "$(git -C "$W/projects/billing-api" rev-parse -q --verify refs/heads/import/billing-api-spike)"
  # AC-3: the branch of the work clone, a local branch of the project.
  eq "work clone branch" "$(git -C "$OLD/tmp/work/2026-10-01-fix-totals/billing-api" rev-parse fix/never-pushed)" \
    "$(git -C "$W/projects/billing-api" rev-parse -q --verify refs/heads/fix/never-pushed)"
  pending="$W/custom/requests/$TODAY-billing-api-pending-work.md"
  [ -f "$pending" ]; check "pending-work request" $?
  file_has "$pending" "**Project:** billing-api"
  file_has "$pending" "**State:** ready"
  file_has "$pending" "Compare each with the base when you work on it"
  file_has "$pending" "\`$OLD/worktrees/billing-api-wt\` (worktree of $OLD/projects/billing-api), branch \`feat/wt\`"
  file_has "$pending" "\`billing-api.txt\`"
  file_has "$pending" "\`draft.txt\`"
  file_has "$pending" "\`$OLD/worktrees/billing-api-spike\`"
  file_has "$pending" "\`$OLD/tmp/work/2026-10-01-fix-totals/billing-api\` (work clone)"
  file_has "$pending" "Branch \`fix/never-pushed\`: no upstream, 1 commit(s) not pushed"
  file_has "$pending" "Brought into the project as the branch \`fix/never-pushed\`"
  [ -f "$W/custom/requests/$TODAY-reports-pending-work.md" ]; check "pending work of reports" $?
  [ ! -e "$W/custom/requests/$TODAY-acme-pending-work.md" ]; check "no pending work of a clean project" $?
  # AC-5: the project item an idea with its Project line and its text unchanged; the process item dropped.
  req="$W/custom/requests/$TODAY-export-invoices-as-csv.md"
  [ -f "$req" ]; check "backlog request" $?
  file_has "$req" "**Project:** billing-api"
  file_has "$req" "**State:** idea"
  file_has "$req" "Imported from \`$OLD/backlog/2026-11-09-export-invoices.md\`"
  python3 -I -c 'import sys; sys.exit(open(sys.argv[2]).read() not in open(sys.argv[1]).read())' \
    "$req" "$OLD/backlog/2026-11-09-export-invoices.md"
  check "text unchanged" $?
  ! grep -rqF "session queue" "$W/custom/requests"; check "process item has no request" $?
  file_has "$plan" "Faster session queue (about the older workspace itself, its process or its tools, not a project of this import)"
  # AC-6: nothing of the rules imported.
  [ ! -e "$W/custom/my-rules" ] && [ ! -e "$W/custom/rules-config.json" ]; check "no rules imported" $?
  # custom/ committed by path, not pushed.
  eq "custom commit" "docs(requests): import the work of an older workspace" "$(git -C "$W/custom" log -1 --format=%s)"
  eq "custom clean" "" "$(git -C "$W/custom" status --porcelain)"
  git -C "$W/custom" log -1 --format=%b | grep -q '\[#automatic-agent-commit\]'; check "agent commit marker" $?
  imp status
  rc_is 0
  has "steps done"
  imp apply --yes
  rc_is 0
  imp answer B-1 reports
  rc_is 1
  has "apply has started"
}

test_ac7_a_dotenv_is_never_opened_nor_copied() {
  workspace
  older
  import_to_plan
  imp apply --yes
  rc_is 0
  ! grep -rqF "$ENV_VALUE" "$W/custom" "$W/projects" "$W/tmp"; check "the .env value is in no file of the workspace" $?
  [ ! -e "$W/projects/billing-api/.env" ]; check "the ignored .env not brought" $?
}

test_ac8_the_older_workspace_is_the_same_after_the_import() {
  workspace
  older
  local before
  before="$(fingerprint "$OLD")"
  import_to_plan
  imp apply --yes
  rc_is 0
  eq "older workspace unchanged" "$before" "$(fingerprint "$OLD")"
}

test_a_secret_in_a_backlog_item_keeps_only_its_path() {
  workspace
  older
  # An access key id of the AWS shape, split so that no scanner takes this file for one.
  printf '# Rotate the key\n\nUse %s%s for the export.\n' AKIA ABCDEFGHIJKLMNOP >"$OLD/backlog/rotate.md"
  printf '# Leaky item\n\nLEAKED value here.\n' >"$OLD/backlog/leaky.md"
  imp scan "$OLD"
  imp answer R-1 data
  imp answer C-1 tool
  imp questions --json
  local id
  for id in B-1 B-2 B-3 B-4; do imp answer "$id" reports; done
  imp plan
  rc_is 0
  imp apply --yes
  rc_is 0
  has "2 item(s) keep only their source path"
  local rotate="$W/custom/requests/$TODAY-rotate-the-key.md" leaky="$W/custom/requests/$TODAY-leaky-item.md"
  file_has "$rotate" "Imported from \`$OLD/backlog/rotate.md\`"
  file_has "$rotate" "looks like a secret"
  ! grep -qF AKIA "$rotate"; check "pattern hit not copied" $?
  file_has "$leaky" "looks like a secret"
  ! grep -qF LEAKED "$leaky"; check "gitleaks hit not copied" $?
  file_has "$W/custom/requests/$TODAY-export-invoices-as-csv.md" "One row per invoice."
  [ ! -e "$W/tmp/import-import-$TODAY" ]; check "the scan copies removed" $?
}

test_apply_resumes_after_a_failed_step() {
  workspace
  older
  import_to_plan
  OUT="$(cd "$W" && VALIDATE_RC=2 python3 -I -B scripts/workspace-import.py apply --yes 2>&1)"
  RC=$?
  rc_is 1
  # The first scan is the one of the files of the code folder taken as a project.
  has "failed: the new repository projects/acme-cli of tools/acme-cli: the secret scan could not run"
  has "apply --yes again resumes from this step"
  [ -d "$W/projects/billing-api/.git" ]; check "steps before it done" $?
  [ ! -e "$W/projects/acme-cli" ]; check "nothing left of the failed step" $?
  imp status
  has "next step: the new repository projects/acme-cli of tools/acme-cli (failed:"
  imp apply --yes
  rc_is 0
  hasnt "done: bring"
  has "done: the new repository projects/acme-cli"
  has "done: the secret scan"
  has "import applied"
}

test_a_repository_outside_the_projects_folder_becomes_a_project() {
  workspace
  older
  imp scan "$OLD"
  imp answer R-1 project
  rc_is 0
  has "questions: 2 open"
  imp questions --json
  has '"id": "P-1"'
  has '"proposal": "notes"'
  imp answer P-1 Bad_Name
  rc_is 1
  has "no kebab-case path"
  mkdir -p "$W/projects/taken"
  imp answer P-1 taken
  rc_is 1
  has "exists in this workspace"
  imp answer P-1 acme/notes
  rc_is 0
  imp answer C-1 tool
  imp answer B-1 acme/notes
  rc_is 0
  imp answer P-1 reports
  rc_is 0
  imp answer B-2 workspace
  imp plan
  rc_is 1
  has "both go to projects/reports"
  imp answer P-1 knowledge/notes
  rc_is 0
  imp questions --json
  imp answer B-1 knowledge/notes
  imp plan
  rc_is 0
  imp apply --yes
  rc_is 0
  eq "brought where answered" "$REMOTES/notes.git" "$(git -C "$W/projects/knowledge/notes" remote get-url origin)"
  file_has "$W/custom/requests/$TODAY-export-invoices-as-csv.md" "**Project:** knowledge/notes"
}

test_a_skipped_project_is_not_brought_nor_its_branches_nor_its_pending_work() {
  workspace
  older
  imp scan "$OLD"
  imp answer R-1 data
  imp answer C-1 tool
  imp skip nowhere
  rc_is 1
  has "nowhere is no project of this import"
  imp skip billing-api
  rc_is 0
  has "billing-api: skip"
  # A nested repository is skipped with its parent, unless included on its own.
  imp skip acme
  rc_is 0
  imp include acme/billing-web
  rc_is 0
  has "acme/billing-web: import"
  imp answer B-1 billing-api
  rc_is 0
  imp answer B-2 workspace
  imp plan
  rc_is 0
  local plan="$W/custom/migrations/import-$TODAY.md" r row
  file_has "$plan" "| Source | Destination | Remote | Files | .git | Status |"
  row="$(grep -F "| \`$OLD/projects/billing-api\` |" "$plan")"
  case "$row" in *"| \`projects/billing-api\` |"*"B | "*" | skip |") true ;; *) false ;; esac
  check "the plan lists billing-api, with its sizes, as skip" $?
  row="$(grep -F "| \`$OLD/projects/reports\` |" "$plan")"
  case "$row" in *"| import |") true ;; *) false ;; esac
  check "reports stays import" $?
  file_has "$plan" "| import (its parent $OLD/projects/acme is not imported) |"
  file_has "$plan" "\`$OLD/worktrees/billing-api-wt\`: a worktree of \`$OLD/projects/billing-api\`, which is not imported"
  file_has "$plan" "\`$OLD/worktrees/billing-api-spike\`: a worktree of"
  file_has "$plan" "\`$OLD/tmp/work/2026-10-01-fix-totals/billing-api\`: a work clone of \`$OLD/projects/billing-api\`"
  file_has "$plan" "Export invoices as CSV (its project billing-api is not imported)"
  imp apply --yes
  rc_is 0
  [ ! -e "$W/projects/billing-api" ]; check "the skipped project is not in projects/" $?
  [ ! -e "$W/projects/acme/.git" ]; check "the skipped parent is not a repository" $?
  eq "the included nested one is" "$W/projects/acme/billing-web" "$(git -C "$W/projects/acme/billing-web" rev-parse --show-toplevel)"
  for r in reports acme/billing-web; do
    ! git -C "$W/projects/$r" for-each-ref --format='%(refname)' | grep -qE 'billing-api-spike|fix/never-pushed|feat/wt'
    check "no branch of the skipped project's worktrees or clone in projects/$r" $?
  done
  [ ! -e "$W/custom/requests/$TODAY-billing-api-pending-work.md" ]; check "no pending-work request" $?
  [ ! -e "$W/custom/requests/$TODAY-export-invoices-as-csv.md" ]; check "its backlog item dropped" $?
  imp skip reports
  rc_is 1
  has "apply has started"
}

test_worktree_trees_scratch_orphans_and_a_backlog_repository() {
  workspace
  older
  local plan pending
  # A code folder inside a worktree, and one nested in another code folder: never asked.
  mkdir -p "$OLD/worktrees/billing-api-wt/audio-src" "$OLD/tools/acme-cli/plugins/export"
  printf '{}\n' >"$OLD/worktrees/billing-api-wt/audio-src/package.json"
  printf 'module example.com/export\n' >"$OLD/tools/acme-cli/plugins/export/go.mod"
  # Scratch of the older workspace: in a dot folder, and in a folder its own repository ignores (tmp/).
  mkdir -p "$OLD/.history/file-backups/acme" "$OLD/tmp/notes/probes"
  printf '{}\n' >"$OLD/.history/file-backups/acme/package.json"
  printf '{}\n' >"$OLD/tmp/notes/probes/package.json"
  # An orphan worktree of reports: its repository pruned it; only its files are left, with a code folder in them.
  git -C "$OLD/projects/reports" worktree add -q -b feat/old-layout "$OLD/worktrees/reports-old"
  mkdir -p "$OLD/worktrees/reports-old/charts"
  printf '{}\n' >"$OLD/worktrees/reports-old/charts/package.json"
  rm -rf "$OLD/projects/reports/.git/worktrees/reports-old"
  # notes/ is the older workspace's backlog, with a clone of it in tmp/work/ that follows its answer.
  printf '# Idea: monthly report as PDF\n\nThe reports export a PDF.\n' >"$OLD/notes/monthly-pdf.md"
  mkdir -p "$OLD/notes/done"
  printf '# Shipped\n' >"$OLD/notes/done/shipped.md"
  printf '# Notes\n' >"$OLD/notes/README.md"
  git clone -q "$REMOTES/notes.git" "$OLD/tmp/work/2026-10-02-notes/notes"
  imp scan "$OLD"
  rc_is 0
  has "3 worktree(s), 3 code folder(s) with no git, 2 scratch folder(s)"
  imp questions --json
  rc_is 0
  has '"id": "R-1"'
  hasnt '"id": "R-2"'
  has '"allowed": [
   "project",
   "data",
   "backlog"'
  hasnt "audio-src"
  # A part of a candidate is named in its evidence, never asked on its own.
  hasnt "\"folder\": \"$OLD/tools/acme-cli/plugins"
  hasnt "file-backups"
  hasnt "probes"
  hasnt "charts"
  imp answer R-1 backlog
  rc_is 0
  imp answer C-1 tool
  imp questions --json
  has '"id": "B-3"'
  has "Idea: monthly report as PDF"
  hasnt "Shipped"
  hasnt "$OLD/notes/README.md"
  imp answer B-1 workspace
  imp answer B-2 workspace
  imp answer B-3 reports
  rc_is 0
  imp plan
  rc_is 0
  plan="$W/custom/migrations/import-$TODAY.md"
  file_has "$plan" "Scratch of the older workspace: 2 code folder(s) with no git under \`.history/\`, \`tmp/\`"
  file_has "$plan" "\`$OLD/notes\`: the backlog of the older workspace"
  file_has "$plan" "\`$OLD/tmp/work/2026-10-02-notes/notes\`: a work clone of \`$OLD/notes\`, which is not imported"
  ! grep -qF "a .git file of no repository" "$plan"; check "the orphan worktree is attributed" $?
  imp apply --yes
  rc_is 0
  [ ! -e "$W/projects/notes" ]; check "the backlog repository is not brought" $?
  pending="$W/custom/requests/$TODAY-reports-pending-work.md"
  file_has "$pending" "\`$OLD/worktrees/reports-old\` (orphan worktree): its repository no longer tracks it; only its files are left, compare them by hand"
  file_has "$W/custom/requests/$TODAY-idea-monthly-report-as-pdf.md" "**Project:** reports"
  file_has "$W/custom/requests/$TODAY-idea-monthly-report-as-pdf.md" "The reports export a PDF."
}

test_a_branch_already_on_the_remote_is_no_pending_work_and_scratch_is_no_rule() {
  workspace
  older
  local plan
  # acme: a branch with no upstream and no commit of its own; billing-web: one with a new commit.
  git -C "$OLD/projects/acme" branch feat/same-as-main origin/main
  git -C "$OLD/projects/acme/billing-web" switch -q -c feat/local-change
  commit_in "$OLD/projects/acme/billing-web" layout.txt layout
  git -C "$OLD/projects/acme/billing-web" switch -q main
  # Instruction files in backups, in an ignored folder, and in a tool of the older workspace.
  mkdir -p "$OLD/.history/backups/rules" "$OLD/tmp/notes" "$OLD/tools/acme-cli/hooks"
  printf '# Old copy\n' >"$OLD/.history/backups/CLAUDE.md"
  printf '# Old rule\n' >"$OLD/.history/backups/rules/review.md"
  printf '# Notes\n' >"$OLD/tmp/notes/AGENTS.md"
  printf '#!/bin/sh\n' >"$OLD/tools/acme-cli/hooks/pre-run.sh"
  # A tool of the older workspace with no manifest, named like one of this workspace's tools, with its own hooks.
  mkdir -p "$OLD/pocs/observability/plugin/hooks"
  printf '{}\n' >"$OLD/pocs/observability/plugin/hooks/hooks.json"
  import_to_plan
  plan="$W/custom/migrations/import-$TODAY.md"
  ! grep -qF "feat/same-as-main" "$plan"; check "a branch the remote holds is not pending" $?
  ! grep -qF "### acme:" "$plan"; check "no pending work for acme" $?
  file_has "$plan" "### acme/billing-web:"
  file_has "$plan" "Branch \`feat/local-change\`: no upstream, 1 commit(s) not pushed"
  ! grep -qF "$OLD/.history/" "$plan"; check "backups are not listed" $?
  file_has "$plan" "| \`.history/\` | scratch | a dot folder |"
  ! grep -qF "$OLD/tmp/notes" "$plan"; check "an ignored folder is not listed" $?
  file_has "$plan" "\`$OLD/.claude/\`: an instruction file of the older workspace"
  file_has "$plan" "- \`$OLD/tools/acme-cli\`: its own instruction files come with it, as files: \`hooks/\`"
  file_has "$plan" "\`$OLD/pocs/observability\`: covered by \`tools/observability\` of this workspace (its name)"
  file_has "$plan" "  - its own instruction files, part of it: \`plugin/hooks/\`"
  ! grep -qF "\`$OLD/tools/acme-cli/hooks/\`: an instruction file" "$plan"; check "a tool's hooks are not the workspace's rules" $?
  imp apply --yes
  rc_is 0
  [ ! -e "$W/custom/requests/$TODAY-acme-pending-work.md" ]; check "no request for acme" $?
  file_has "$W/custom/requests/$TODAY-acme-billing-web-pending-work.md" "feat/local-change"
  eq "the branch on the remote is still brought" "$(git -C "$OLD/projects/acme" rev-parse feat/same-as-main)" \
    "$(git -C "$W/projects/acme" rev-parse -q --verify refs/heads/feat/same-as-main)"
}

# F-1, F-3: a workspace copied from another machine: every worktree pointer names the old root, which is gone here.
test_a_workspace_copied_from_another_folder_counts_each_worktree_once() {
  workspace
  older
  local moved="$BASE/moved.$CURRENT" before plan pending spike
  # Two worktrees of the older workspace itself, and a clone of it, made where it was before.
  git -C "$OLD" worktree add -q -b agent/one "$OLD/tmp/agents/one"
  git -C "$OLD" worktree add -q --detach "$OLD/tmp/agents/two"
  git clone -q "$OLD" "$OLD/tmp/agents/self"
  # A clone made with --shared of a worktree of the older workspace itself, that worktree removed since: its origin
  # and its objects/info/alternates name the old root, and nothing of the folder is at that worktree's path.
  git -C "$OLD" worktree add -q --detach "$OLD/tmp/worktrees/agent-old"
  git clone -q --shared "$OLD/tmp/worktrees/agent-old" "$OLD/tmp/agents/copy"
  git -C "$OLD" worktree remove --force "$OLD/tmp/worktrees/agent-old"
  local old_root="$OLD"
  spike="$(git -C "$OLD/worktrees/billing-api-spike" rev-parse HEAD)"
  mv "$OLD" "$moved"
  OLD="$moved"
  before="$(fingerprint "$OLD")"
  imp scan "$OLD"
  rc_is 0
  has "2 worktree(s)"
  has "attention: tmp/agents/copy: its objects/info/alternates names $old_root/.git/objects, which is gone; it is at $OLD/.git/objects now"
  imp questions --json
  hasnt "tmp/agents"
  answers_to_plan
  plan="$W/custom/migrations/import-$TODAY.md"
  file_has "$plan" "git worktree repair"
  file_has "$plan" "2 worktree(s) of the older workspace itself, under \`tmp/agents/\`"
  file_has "$plan" "\`$OLD/tmp/agents/self\`: a clone of the older workspace itself"
  file_has "$plan" "\`$OLD/tmp/agents/copy\`: a clone of the older workspace itself"
  eq "the clone of a removed worktree listed once" 1 "$(grep -cF "$OLD/tmp/agents/copy" "$plan")"
  ! grep -qF "a .git file of no repository" "$plan"; check "no pointer left as a stray .git file" $?
  ! grep -qF "orphan" "$plan"; check "no moved worktree taken for an orphan" $?
  eq "the detached worktree once, from its git folder" 1 "$(grep -cF "billing-api/.git/worktrees/billing-api-spike\` | \`HEAD\`" "$plan")"
  imp apply --yes
  rc_is 0
  eq "worktree branch" "$(git -C "$OLD/projects/billing-api" rev-parse feat/wt)" \
    "$(git -C "$W/projects/billing-api" rev-parse -q --verify refs/heads/feat/wt)"
  eq "detached worktree" "$spike" "$(git -C "$W/projects/billing-api" rev-parse -q --verify refs/heads/import/billing-api-spike)"
  pending="$W/custom/requests/$TODAY-billing-api-pending-work.md"
  file_has "$pending" "\`$OLD/worktrees/billing-api-wt\` (worktree of $OLD/projects/billing-api, moved with the older workspace), branch \`feat/wt\`"
  file_has "$pending" "Changed files: \`billing-api.txt\`, \`draft.txt\`"
  file_has "$pending" "\`$OLD/worktrees/billing-api-spike\` (worktree of $OLD/projects/billing-api, moved with the older workspace), detached"
  file_has "$pending" "Brought into the project as the branch \`import/billing-api-spike\`"
  eq "older workspace unchanged" "$before" "$(fingerprint "$OLD")"
}

# F-2: a repository outside the projects folder whose origin is the older workspace itself, or one of its worktrees.
test_a_clone_of_the_older_workspace_is_its_own_work_and_scratch_leans_to_data() {
  workspace
  older
  local plan
  git clone -q "$OLD" "$OLD/tmp/self-copy"
  git -C "$OLD" worktree add -q -b agent/x "$OLD/tmp/agents/x"
  git clone -q "$OLD/tmp/agents/x" "$OLD/tmp/agents/x-clone"
  remote sdk
  git clone -q "$REMOTES/sdk.git" "$OLD/.cache/sdk"
  imp scan "$OLD"
  rc_is 0
  imp questions --json
  has '"id": "R-2"'
  hasnt '"id": "R-3"'
  hasnt "self-copy"
  hasnt "x-clone"
  has '"scratch": "'
  has "a dot folder"
  imp answer R-2 data
  rc_is 0
  answers_to_plan
  plan="$W/custom/migrations/import-$TODAY.md"
  file_has "$plan" "\`$OLD/tmp/self-copy\`: a clone of the older workspace itself"
  file_has "$plan" "\`$OLD/tmp/agents/x-clone\`: a clone of the older workspace itself"
  eq "listed once" 1 "$(grep -cF "$OLD/tmp/self-copy" "$plan")"
  file_has "$plan" "1 worktree(s) of the older workspace itself, under \`tmp/agents/\`"
}

# F-4: a live snapshot: a branch and a remote-tracking ref written while the folder was copied, their objects not.
test_a_ref_to_a_missing_object_is_reported_and_the_rest_brought() {
  workspace
  older
  local plan pending lost=1234567890abcdef1234567890abcdef12345678
  printf '%s\n' "$lost" >"$OLD/projects/reports/.git/refs/heads/feat/lost"
  printf '%s\n' "$lost" >"$OLD/projects/reports/.git/refs/remotes/origin/wip"
  imp scan "$OLD"
  rc_is 0
  has "attention: projects/reports: 2 ref(s) point to a missing object: refs/heads/feat/lost, refs/remotes/origin/wip"
  answers_to_plan
  plan="$W/custom/migrations/import-$TODAY.md"
  file_has "$plan" "Branch \`feat/never-pushed\`: no upstream, 1 commit(s) not pushed"
  file_has "$plan" "Refs that point to a missing object, not brought: \`refs/heads/feat/lost\`, \`refs/remotes/origin/wip\`"
  imp apply --yes
  rc_is 0
  has "refs/heads/feat/lost"
  eq "the complete branch brought" "$(git -C "$OLD/projects/reports" rev-parse feat/never-pushed)" \
    "$(git -C "$W/projects/reports" rev-parse -q --verify refs/heads/feat/never-pushed)"
  ! git -C "$W/projects/reports" rev-parse -q --verify refs/heads/feat/lost >/dev/null; check "the broken ref not brought" $?
  pending="$W/custom/requests/$TODAY-reports-pending-work.md"
  file_has "$pending" "Refs that point to a missing object, not brought: \`refs/heads/feat/lost\`"
}

# F-6: a clone made with --shared on the other machine: the folder its objects/info/alternates names is gone.
test_gone_alternates_are_reported_and_the_project_is_not_brought_with_the_reason() {
  workspace
  older
  local plan pending
  remote ledger
  git clone -q --shared "$REMOTES/ledger.git" "$OLD/projects/ledger"
  commit_in "$OLD/projects/ledger" entries.txt entries
  mv "$REMOTES/ledger.git" "$REMOTES/ledger.gone"
  imp scan "$OLD"
  rc_is 0
  has "attention: projects/ledger: its objects/info/alternates names $REMOTES/ledger.git/objects, which is gone"
  answers_to_plan
  plan="$W/custom/migrations/import-$TODAY.md"
  file_has "$plan" "objects/info/alternates names \`$REMOTES/ledger.git/objects\`, which is gone"
  imp apply --yes
  rc_is 0
  has "not brought"
  [ ! -e "$W/projects/ledger/.git" ]; check "the project with missing objects is not brought" $?
  pending="$W/custom/requests/$TODAY-ledger-pending-work.md"
  file_has "$pending" "objects/info/alternates names \`$REMOTES/ledger.git/objects\`, which is gone"
  file_has "$pending" "\`projects/ledger\` was not brought"
  [ -d "$W/projects/reports/.git" ]; check "the other projects are brought" $?
}

# F-5: a project with no remote at all: the whole repository is unpushed work, said once.
test_a_project_with_no_remote_is_unpushed_work_said_once() {
  workspace
  older
  local pending
  git init -q -b main "$OLD/projects/lab"
  commit_in "$OLD/projects/lab" a.txt a
  git -C "$OLD/projects/lab" switch -q -c feat/x
  commit_in "$OLD/projects/lab" b.txt b
  git -C "$OLD/projects/lab" switch -q main
  import_to_plan
  imp apply --yes
  rc_is 0
  eq "every local branch kept" "$(git -C "$OLD/projects/lab" rev-parse feat/x)" "$(git -C "$W/projects/lab" rev-parse -q --verify refs/heads/feat/x)"
  ! git -C "$W/projects/lab" remote get-url origin >/dev/null 2>&1; check "no origin" $?
  pending="$W/custom/requests/$TODAY-lab-pending-work.md"
  file_has "$pending" "No remote: the whole repository is unpushed work"
  ! grep -qF "no upstream" "$pending"; check "no branch listed as if behind a remote" $?
}

# F-7: backlog folders in scratch of the older workspace (an editor's backups in a dot folder, a folder it ignores).
test_backlog_items_in_scratch_are_counted_never_asked() {
  workspace
  older
  local backup="$OLD/.history/file-backups/a1/20261101/tmp/worktrees/agent/backlog" plan
  mkdir -p "$backup" "$OLD/tmp/scratch/backlog"
  printf '# Export invoices as CSV\n\nA backup copy.\n' >"$backup/2026-11-09-export-invoices.md"
  printf '# Old copy\n' >"$OLD/tmp/scratch/backlog/copy.md"
  imp scan "$OLD"
  rc_is 0
  imp answer R-1 data
  imp answer C-1 project
  imp questions --json
  rc_is 0
  has '"id": "B-2"'
  hasnt '"id": "B-3"'
  hasnt ".history"
  hasnt "tmp/scratch"
  answers_to_plan
  plan="$W/custom/migrations/import-$TODAY.md"
  file_has "$plan" "Scratch of the older workspace: 2 markdown file(s) of backlog folders under \`.history/\`, \`tmp/\`: never asked"
}

# F-8: a repository outside the projects folder owns its tree: its backlog folder is items only when answered backlog.
test_a_data_repository_gives_no_backlog_item() {
  workspace
  older
  mkdir -p "$OLD/notes/backlog"
  printf '# Copy of the export item\n' >"$OLD/notes/backlog/copy.md"
  imp scan "$OLD"
  rc_is 0
  imp questions --json
  hasnt '"id": "B-'
  imp answer R-1 data
  rc_is 0
  imp answer C-1 project
  rc_is 0
  imp questions --json
  has '"id": "B-2"'
  hasnt "notes/backlog/copy.md"
  hasnt '"id": "B-3"'
  imp answer R-1 backlog
  rc_is 0
  imp questions --json
  has "$OLD/notes/backlog/copy.md"
}

# F-9: "workspace" drops an item about the older workspace itself, its process or its tools, said so in the plan.
test_an_item_answered_workspace_is_dropped_as_about_the_older_workspace() {
  workspace
  older
  local plan
  imp scan "$OLD"
  imp answer R-1 data
  imp answer C-1 project
  imp questions
  has 'about the older workspace itself'
  has 'its tools'
  answers_to_plan
  plan="$W/custom/migrations/import-$TODAY.md"
  file_has "$plan" "Faster session queue (about the older workspace itself, its process or its tools, not a project of this import)"
  ! grep -qF "own process)" "$plan"; check "the old reason is gone" $?
}

test_refusals() {
  workspace
  older
  imp scan "$W"
  rc_is 1
  has "this workspace, inside it, or holds it"
  imp scan "$W/projects"
  rc_is 1
  imp scan "$BASE"
  rc_is 1
  imp scan "$BASE/missing"
  rc_is 1
  has "not a folder"
  imp questions
  rc_is 1
  has "no import state: run scan"
  imp scan "$OLD"
  rc_is 0
  imp apply --yes
  rc_is 1
  has "questions are open: R-1, C-1"
  imp plan
  rc_is 1
  has "questions are open"
  imp answer R-1 maybe
  rc_is 1
  has "maybe is not an answer of R-1: one of project, data"
  imp answer R-9 data
  rc_is 1
  has "no question R-9"
  imp answer R-1 data --title "A title"
  rc_is 1
  has "only for a backlog item"
  imp answer R-1 data
  imp answer C-1 project
  imp answer B-1 nowhere
  rc_is 1
  imp answer B-1 billing-api
  imp answer B-2 workspace
  imp apply --yes
  rc_is 1
  has "no plan for the current answers"
  imp plan
  rc_is 0
  imp apply
  rc_is 1
  has "apply runs only with --yes"
  imp answer B-2 billing-api
  rc_is 0
  imp apply --yes
  rc_is 1
  has "no plan for the current answers"
  imp nope
  rc_is 2
  imp --help
  rc_is 0
  has "scan <folder>"
  [ ! -e "$W/projects/billing-api" ]; check "nothing brought by a refusal" $?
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
# no repository.
poc_and_tool() {
  git init -q -b main "$OLD/lab/acme-poc"
  commit_in "$OLD/lab/acme-poc" hypothesis.md '# Hypothesis'
  commit_in "$OLD/lab/acme-poc" probe.py 'print("probe")'
  commit_in "$OLD/lab/acme-poc" probe.py 'print("probe 2")'
  printf 'draft\n' >"$OLD/lab/acme-poc/notes.txt"
  printf 'API_TOKEN=%s\n' "$ENV_VALUE" >"$OLD/lab/acme-poc/.env"
  chmod 000 "$OLD/lab/acme-poc/.env"
  mkdir -p "$OLD/lab/billing-tool"
  printf '#!/bin/sh\necho billing\n' >"$OLD/lab/billing-tool/run.sh"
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

test_ac5_a_project_the_older_repository_tracks_comes_with_its_history() {
  workspace
  older
  tracked_folders
  local plan worker="$W/projects/billing-worker" ledger="$W/projects/ledger-sync"
  imp scan "$OLD"
  rc_is 0
  rounds_to_plan "" "" "$(qid C services/billing-worker) $(qid C services/ledger-sync)"
  plan="$W/custom/migrations/import-$TODAY.md"
  file_has "$plan" "| \`$OLD/services/billing-worker\` | project | \`projects/billing-worker\` | split from the older workspace's repository (3 commit(s))"
  imp apply --yes
  rc_is 0
  eq "a repository" "$worker" "$(git -C "$worker" rev-parse --show-toplevel)"
  eq "on main" "main" "$(git -C "$worker" symbolic-ref --short HEAD)"
  eq "no remote" "" "$(git -C "$worker" remote)"
  eq "the 3 commits and one beyond them" 4 "$(git -C "$worker" rev-list --count main)"
  eq "the history of the folder" "$(git -C "$OLD" log --format='%s %an %at' -- services/billing-worker)" \
    "$(git -C "$worker" log --format='%s %an %at' main~1)"
  eq "the commit beyond it" "chore(import): the files of the older workspace beyond its history" "$(git -C "$worker" log -1 --format=%s)"
  eq "the file as it is now" 'print("v3")' "$(cat "$worker/main.py")"
  [ -f "$worker/lib/extra.py" ]; check "the new file brought" $?
  eq "clean" "" "$(git -C "$worker" status --porcelain)"
  eq "equal files: no commit more" 2 "$(git -C "$ledger" rev-list --count main)"
  eq "its history" "$(git -C "$OLD" log --format=%s -- services/ledger-sync)" "$(git -C "$ledger" log --format=%s)"
  file_has "$plan" "## Applied"
  file_has "$plan" "\`$OLD/services/billing-worker\` to \`projects/billing-worker\`: 3 commit(s) split from the older workspace's repository, then one commit with what its files have beyond it; 3 file(s) brought"
  file_has "$plan" "\`$OLD/services/ledger-sync\` to \`projects/ledger-sync\`: 2 commit(s) split from the older workspace's repository; its files are that history: no commit more"
  ! ls -d "$W"/tmp/import-* >/dev/null 2>&1; check "the temporary clones removed" $?
  eq "custom clean" "" "$(git -C "$W/custom" status --porcelain)"
}

# AC-8 (BR-9): the backlog comes after the rounds and accepts every candidate taken, by the name of its destination;
# an item about one is an idea request whose Project line names it.
test_ac8_backlog_items_about_the_candidates_taken_are_idea_requests() {
  workspace
  older
  tracked_folders
  poc_and_tool
  local item req
  printf '# Worker retries\n\nRetry a failed charge.\n' >"$OLD/backlog/worker-retries.md"
  printf '# Probe the API\n' >"$OLD/backlog/probe-api.md"
  printf '# Tool flags\n' >"$OLD/backlog/tool-flags.md"
  imp scan "$OLD"
  rc_is 0
  imp answer R-1 data
  imp answer --kind poc "$(qid C lab/acme-poc)"
  rc_is 0
  imp questions --json
  hasnt '"id": "B-'
  imp answer --kind tool "$(qid C lab/billing-tool)"
  imp answer --kind project "$(qid C services/billing-worker)"
  rc_is 0
  imp questions
  rc_is 0
  has "allowed: acme, acme-poc, acme/billing-web, billing-api, billing-tool, billing-worker, reports, workspace"
  for item in "worker-retries billing-worker" "probe-api acme-poc" "tool-flags billing-tool"; do
    imp answer "$(qid B "backlog/${item% *}.md")" "${item#* }"
    rc_is 0
  done
  imp answer "$(qid B backlog/2026-11-09-export-invoices.md)" billing-api
  imp answer "$(qid B backlog/session-queue.md)" workspace
  imp plan
  rc_is 0
  accounted
  file_has "$W/custom/migrations/import-$TODAY.md" "| \`$OLD/backlog/worker-retries.md\` | billing-worker | Worker retries |"
  imp apply --yes
  rc_is 0
  for item in "worker-retries billing-worker" "probe-the-api acme-poc" "tool-flags billing-tool"; do
    req="$W/custom/requests/$TODAY-${item% *}.md"
    file_has "$req" "**Project:** ${item#* }"
    file_has "$req" "**State:** idea"
  done
  file_has "$W/custom/requests/$TODAY-worker-retries.md" "Retry a failed charge."
  git -C "$W/custom" ls-files --error-unmatch "requests/$TODAY-probe-the-api.md" >/dev/null 2>&1
  check "the request committed in custom/" $?
}

test_ac5_a_missing_object_gives_one_commit_and_the_plan_says_why() {
  workspace
  older
  tracked_folders
  local plan worker="$W/projects/billing-worker"
  rm -f "$OLD/.git/objects/${BLOB_V1:0:2}/${BLOB_V1:2}"
  imp scan "$OLD"
  rc_is 0
  rounds_to_plan "" "" "$(qid C services/billing-worker)"
  imp apply --yes
  rc_is 0
  plan="$W/custom/migrations/import-$TODAY.md"
  eq "one commit" 1 "$(git -C "$worker" rev-list --count main)"
  eq "its subject" "chore(import): import from the older workspace" "$(git -C "$worker" log -1 --format=%s)"
  eq "the files as they are now" 'print("v3")' "$(cat "$worker/main.py")"
  file_has "$plan" "\`$OLD/services/billing-worker\` to \`projects/billing-worker\`: one commit \"import from the older workspace\", with no history: the older workspace's repository misses an object of its history (a missing object)"
}

# AC-12 run: a live snapshot whose own HEAD points to a missing object; the plan says before apply that a project
# taken comes in one commit, and why, never a split apply cannot make.
test_ac5_a_head_on_a_missing_object_is_said_in_the_plan_before_apply() {
  workspace
  older
  tracked_folders
  local plan worker="$W/projects/billing-worker"
  printf '%s\n' 1111111111111111111111111111111111111111 >"$OLD/.git/refs/heads/main"
  imp scan "$OLD"
  rc_is 0
  rounds_to_plan "" "" "$(qid C services/billing-worker)"
  plan="$W/custom/migrations/import-$TODAY.md"
  file_has "$plan" "| \`$OLD/services/billing-worker\` | project | \`projects/billing-worker\` | one commit \"import from the older workspace\": the HEAD of the older workspace's repository has no commit, or points to a missing object |"
  imp apply --yes
  rc_is 0
  eq "one commit" 1 "$(git -C "$worker" rev-list --count main)"
}

test_ac6_a_poc_repository_with_its_history_and_a_tool_with_no_repository() {
  workspace
  older
  poc_and_tool
  local plan poc="$W/custom/pocs/acme-poc" subject
  imp scan "$OLD"
  rc_is 0
  imp questions --json
  has "a git repository of its own, 3 commit(s) on main, 1 branch(es): main, no remote"
  hasnt '"id": "R-2"'
  rounds_to_plan "$(qid C lab/acme-poc)" "$(qid C lab/billing-tool)" ""
  plan="$W/custom/migrations/import-$TODAY.md"
  file_has "$plan" "| \`lab/acme-poc/\` | brought (poc) | a repository, to \`custom/pocs/acme-poc\` |"
  file_has "$plan" "| \`$OLD/lab/acme-poc\` | poc | \`custom/pocs/acme-poc\` | its history (3 commit(s) of its HEAD)"
  imp apply --yes
  rc_is 0
  [ -f "$poc/probe.py" ] && [ -f "$poc/hypothesis.md" ] && [ -f "$poc/notes.txt" ]; check "the POC's files" $?
  [ ! -e "$poc/.git" ] && [ ! -e "$poc/.env" ]; check "no .git and no .env brought" $?
  git -C "$W/custom" merge-base --is-ancestor "$(git -C "$OLD/lab/acme-poc" rev-parse HEAD)" HEAD
  check "the custom layer's history holds the POC's commits" $?
  while IFS= read -r subject; do
    git -C "$W/custom" log --format=%s | grep -qxF "$subject"; check "commit [$subject] in custom/" $?
  done < <(git -C "$OLD/lab/acme-poc" log --format=%s)
  eq "POC files tracked" "hypothesis.md notes.txt probe.py" "$(git -C "$W/custom" ls-files pocs/acme-poc | sed 's|^pocs/acme-poc/||' | tr '\n' ' ' | sed 's/ $//')"
  file_has "$W/custom/pocs/README.md" "| acme-poc | poc | |"
  # The tool with no repository: its files in the import's commit of custom/, with its index row.
  eq "the import's commit" "docs(requests): import the work of an older workspace" "$(git -C "$W/custom" log -1 --format=%s)"
  git -C "$W/custom" show --name-only --format= HEAD | grep -qxF tools/billing-tool/run.sh; check "the tool in the import's commit" $?
  git -C "$W/custom" show --name-only --format= HEAD | grep -qxF tools/README.md; check "its index row in it" $?
  file_has "$W/custom/tools/README.md" "| billing-tool | tool | |"
  [ -x "$W/custom/tools/billing-tool/run.sh" ] || [ -f "$W/custom/tools/billing-tool/run.sh" ]; check "the tool's file" $?
  eq "custom clean" "" "$(git -C "$W/custom" status --porcelain)"
  ! grep -rqF "$ENV_VALUE" "$W/custom" "$W/projects"; check "no .env value" $?
}

test_ac7_secrets_keys_ignored_files_and_build_folders_are_never_brought() {
  workspace
  older
  local plan deploy="$W/projects/deploy" history="$W/projects/history-notes"
  mkdir -p "$OLD/ops/deploy/node_modules/lib"
  printf '#!/bin/sh\necho deploy\n' >"$OLD/ops/deploy/deploy.sh"
  printf 'API_TOKEN=\n' >"$OLD/ops/deploy/.env.example"
  printf '*.log\n' >"$OLD/ops/deploy/.gitignore"
  printf 'debug\n' >"$OLD/ops/deploy/debug.log"
  printf 'module.exports = 1;\n' >"$OLD/ops/deploy/node_modules/lib/index.js"
  printf 'API_TOKEN=%s\n' "$ENV_VALUE" >"$OLD/ops/deploy/.env"
  printf 'not a real key\n' >"$OLD/ops/deploy/server.key"
  printf 'LEAKED value here\n' >"$OLD/ops/deploy/leak.txt"
  # Unreadable: a read of either fails, so the run would say "could not be read".
  chmod 000 "$OLD/ops/deploy/.env" "$OLD/ops/deploy/server.key"
  # A folder tracked by the older repository whose history once held a secret, cleaned since.
  commit_in "$OLD" ops/history-notes/notes.sh 'echo LEAKED'
  commit_in "$OLD" ops/history-notes/notes.sh 'echo clean'
  imp scan "$OLD"
  rc_is 0
  rounds_to_plan "" "" "$(qid C ops/deploy) $(qid C ops/history-notes)"
  plan="$W/custom/migrations/import-$TODAY.md"
  file_has "$plan" "left out: 1 .env file(s) (\`.env\`); 1 key, certificate or credential file(s) (\`server.key\`); 1 ignored by its repository; 1 build, data or dependency folder(s)"
  imp apply --yes
  rc_is 0
  eq "the files brought" ".env.example .gitignore deploy.sh" "$(git -C "$deploy" ls-files | tr '\n' ' ' | sed 's/ $//')"
  [ ! -e "$deploy/.env" ] && [ ! -e "$deploy/server.key" ] && [ ! -e "$deploy/debug.log" ] && [ ! -e "$deploy/node_modules" ] && [ ! -e "$deploy/leak.txt" ]
  check "no .env, key, ignored file, build folder or file with a secret" $?
  ! grep -rqF "$ENV_VALUE" "$W/custom" "$W/projects" "$W/tmp"; check "the .env value is in no file of the workspace" $?
  ! grep -rqF LEAKED "$deploy" "$history"; check "no secret brought" $?
  file_has "$plan" "1 with a secret found in it (\`leak.txt\`)"
  ! grep -qF "could not be read" "$plan"; check "the .env and the key were never opened" $?
  eq "a history with a secret: one commit" 1 "$(git -C "$history" rev-list --count main)"
  file_has "$plan" "\`$OLD/ops/history-notes\` to \`projects/history-notes\`: one commit \"import from the older workspace\", with no history: a secret in its history"
}

# BR-4: a repository outside the projects folder, not in scratch, is a candidate of the rounds with its evidence; taken
# by no round, it is asked as data or backlog after them; taken as a project, it is brought as one, where answered.
test_a_repository_outside_the_projects_folder_is_a_candidate_of_the_rounds() {
  workspace
  older
  local handbook plan
  remote handbook
  git clone -q "$REMOTES/handbook.git" "$OLD/knowledge/handbook"
  printf '# Idea: a glossary\n' >"$OLD/knowledge/handbook/glossary.md"
  imp scan "$OLD"
  rc_is 0
  handbook="$(qid C knowledge/handbook)"
  imp questions --json
  has "\"folder\": \"$OLD/knowledge/handbook\""
  has "a git repository of its own, 1 commit(s) on main, 1 branch(es): main, remote $REMOTES/handbook.git"
  hasnt '"id": "R-2"'
  imp answer --kind poc
  imp answer --kind tool
  imp answer --kind project
  rc_is 0
  has "left behind, taken by no round: $(qid C tools/acme-cli), $handbook"
  imp questions --json
  has '"id": "R-2"'
  has '"allowed": [
   "data",
   "backlog"
  ]'
  imp answer R-2 project
  rc_is 1
  imp answer R-2 backlog
  rc_is 0
  imp answer R-1 data
  imp questions --json
  has "$OLD/knowledge/handbook/glossary.md"
  imp answer B-1 billing-api
  imp answer B-2 workspace
  imp answer B-3 workspace
  imp plan
  rc_is 0
  plan="$W/custom/migrations/import-$TODAY.md"
  file_has "$plan" "| \`knowledge/handbook/\` | own | the backlog of the older workspace"
  accounted
  # An adjustment: "the handbook is a project".
  imp answer "$handbook" project
  rc_is 0
  imp questions --json
  has '"proposal": "handbook"'
  hasnt '"id": "R-2"'
  imp answer P-1 knowledge/handbook
  rc_is 0
  imp plan
  rc_is 0
  file_has "$plan" "| \`knowledge/handbook/\` | brought (project) | a repository, into \`projects/knowledge/handbook\` |"
  accounted
  imp apply --yes
  rc_is 0
  eq "brought as a project" "$REMOTES/handbook.git" "$(git -C "$W/projects/knowledge/handbook" remote get-url origin)"
}

test_ac11_the_older_workspace_is_identical_and_nothing_is_pushed() {
  workspace
  older
  tracked_folders
  poc_and_tool
  local before before_refs
  git init -q --bare -b main "$REMOTES/custom.git"
  git -C "$W/custom" remote add origin "$REMOTES/custom.git"
  git -C "$W/custom" push -q origin main
  before="$(snapshot)"
  before_refs="$(remote_refs)"
  imp scan "$OLD"
  rc_is 0
  rounds_to_plan "$(qid C lab/acme-poc)" "$(qid C lab/billing-tool)" "$(qid C services/billing-worker)"
  imp apply --yes
  rc_is 0
  eq "the older workspace unchanged" "$before" "$(snapshot)"
  eq "no remote pushed" "$before_refs" "$(remote_refs)"
  eq "the new repository has no remote" "" "$(git -C "$W/projects/billing-worker" remote)"
  [ "$(git -C "$W/custom" rev-parse HEAD)" != "$(git -C "$W/custom" rev-parse origin/main)" ]; check "custom/ committed, not pushed" $?
}

only=""
[ "${1:-}" != "--only" ] || only="${2:-}"
tests="$(declare -F | awk '{print $3}' | grep '^test_')"
[ -z "$only" ] || tests="$only"
for t in $tests; do
  CURRENT="$t"
  "$t"
  COUNT=$((COUNT + 1))
done
if [ "$FAILED" -eq 0 ]; then echo "ok: $COUNT tests"; else echo "failed: $FAILED checks"; exit 1; fi
