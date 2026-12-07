#!/usr/bin/env bash
# Scenarios of scripts/workspace-import.py (/import-workspace), end to end with real git and no model: the projects,
# their branches, worktrees and work clones, the backlog, the refusals, the resume, a moved workspace. The fixture and
# helpers: lib.sh. AC-n: the acceptance criteria of the request import-workspace.
# Run: bash scripts/tests/workspace-import/test-workspace-import.sh [--only <test_name>]
# check takes the status of the test right before it on purpose: SC2319 does not apply.
# shellcheck disable=SC2319
set -uo pipefail

# shellcheck source=scripts/tests/workspace-import/lib.sh
. "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib.sh"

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
  pending="$W/custom/requests/to-do/$TODAY-billing-api-pending-work.md"
  [ -f "$pending" ]; check "pending-work request" $?
  # BR-10 of index-json-part-2: created through the index, the project its focus, no header line for either.
  index_field "$TODAY-billing-api-pending-work" focus billing-api
  index_field "$TODAY-billing-api-pending-work" ready true
  ! grep -qF '**Project:**' "$pending"; check "no Project line" $?
  file_has "$pending" "Compare each with the base when you work on it"
  file_has "$pending" "\`$OLD/worktrees/billing-api-wt\` (worktree of $OLD/projects/billing-api), branch \`feat/wt\`"
  file_has "$pending" "\`billing-api.txt\`"
  file_has "$pending" "\`draft.txt\`"
  file_has "$pending" "\`$OLD/worktrees/billing-api-spike\`"
  file_has "$pending" "\`$OLD/tmp/work/2026-10-01-fix-totals/billing-api\` (work clone)"
  file_has "$pending" "Branch \`fix/never-pushed\`: no upstream, 1 commit(s) not pushed"
  file_has "$pending" "Brought into the project as the branch \`fix/never-pushed\`"
  [ -f "$W/custom/requests/to-do/$TODAY-reports-pending-work.md" ]; check "pending work of reports" $?
  [ ! -e "$W/custom/requests/to-do/$TODAY-acme-pending-work.md" ]; check "no pending work of a clean project" $?
  # AC-5: the project item an idea (ready false) with its project as its focus and its text unchanged; the process
  # item dropped.
  req="$W/custom/requests/to-do/$TODAY-export-invoices-as-csv.md"
  [ -f "$req" ]; check "backlog request" $?
  index_field "$TODAY-export-invoices-as-csv" focus billing-api
  index_field "$TODAY-export-invoices-as-csv" ready false
  index_field "$TODAY-export-invoices-as-csv" summary "Export invoices as CSV"
  index_ok
  git -C "$W/custom" ls-files --error-unmatch requests/index.json "requests/to-do/$TODAY-export-invoices-as-csv.md" \
    >/dev/null 2>&1
  check "the requests and their index committed in custom/" $?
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

# BR-8a, BR-8b: a .env is copied as it is (a repository's, ignored; a code folder's, never committed and listed in the
# info/exclude of its new repository), and its value is never printed nor in any other file or commit.
test_ac7_a_dotenv_is_copied_as_it_is_and_its_value_never_shown() {
  workspace
  older
  import_to_plan
  imp apply --yes
  rc_is 0
  cmp -s "$OLD/projects/billing-api/.env" "$W/projects/billing-api/.env"; check "the ignored .env of a repository copied as it is" $?
  cmp -s "$OLD/tools/acme-cli/.env" "$W/projects/acme-cli/.env"; check "the .env of a code folder copied as it is" $?
  [ -p "$W/projects/acme-cli/.env.local" ]; check "a FIFO made again, never opened" $?
  eq "never committed" "" "$(git -C "$W/projects/acme-cli" ls-files .env .env.local)"
  file_has "$W/projects/acme-cli/.git/info/exclude" "/.env"
  eq "the copy clean: what is not committed is listed by path" "" "$(git -C "$W/projects/acme-cli" status --porcelain)"
  value_only_in projects/acme-cli/.env projects/billing-api/.env
  ! grep -rqF -- "$ENV_VALUE" "$W/custom/migrations" "$W/custom/requests"; check "nor in the state, the plan, a request" $?
}

# BR-8d: a repository taken as a project is copied whole (every ref, the stash, uncommitted, untracked and ignored
# files), its worktrees and work clones copied under projects/.imported/ and pointed at the copy; nothing of it runs,
# in the source or in the copy: its hooks and the settings that run a command are moved aside, and named.
test_br8d_a_repository_is_copied_whole_and_nothing_of_it_runs() {
  workspace
  older
  local before src="$OLD/projects/billing-api" copy="$W/projects/billing-api" marker="$BASE/marker.$CURRENT" pending
  local clone="$OLD/tmp/work/2026-10-01-fix-totals/billing-api" wt="$W/projects/.imported/billing-api/billing-api-wt"
  printf 'wip\n' >>"$src/billing-api.txt"
  git -C "$src" stash -q
  printf 'staged\n' >"$src/staged.txt"
  git -C "$src" add staged.txt
  printf 'untracked\n' >"$src/untracked.txt"
  printf 'unpushed\n' >"$clone/scratch.txt"
  # Every way a repository runs a command, each writing the marker: hooks, a hooks path, an fsmonitor, a filter, a
  # textconv, a pager, an alias to a shell.
  mkdir -p "$src/.githooks"
  for hook in pre-commit post-checkout post-index-change reference-transaction; do
    printf '#!/bin/sh\necho %s >>"%s"\n' "$hook" "$marker" >"$src/.git/hooks/$hook"
    chmod +x "$src/.git/hooks/$hook"
    cp "$src/.git/hooks/$hook" "$clone/.git/hooks/$hook"
  done
  printf '#!/bin/sh\necho fsmonitor >>"%s"\n' "$marker" >"$src/.githooks/fsmonitor"
  chmod +x "$src/.githooks/fsmonitor"
  printf '* filter=mark diff=mark\n' >"$src/.git/info/attributes"
  git -C "$src" config core.fsmonitor "$src/.githooks/fsmonitor"
  git -C "$src" config filter.mark.clean "sh -c 'echo clean >>$marker; cat'"
  git -C "$src" config filter.mark.smudge "sh -c 'echo smudge >>$marker; cat'"
  git -C "$src" config diff.mark.textconv "sh -c 'echo textconv >>$marker; cat'"
  git -C "$src" config core.pager "sh -c 'echo pager >>$marker; cat'"
  git -C "$src" config alias.mark "!echo alias >>$marker"
  git -C "$clone" config core.hooksPath "$src/.git/hooks"
  before="$(fingerprint "$OLD")"
  import_to_plan
  imp apply --yes
  rc_is 0
  [ ! -e "$marker" ]; check "nothing of the source ran at scan, plan or apply" $?
  eq "every ref, as it is (the branches brought added)" "" "$(comm -23 \
    <(git -C "$src" for-each-ref --format='%(refname) %(objectname)' | sort) \
    <(git -C "$copy" for-each-ref --format='%(refname) %(objectname)' | sort))"
  eq "the stash" "1" "$(git -C "$copy" stash list | wc -l | tr -d ' ')"
  eq "staged and untracked files as they are" "$(printf 'A  staged.txt\n?? .githooks/\n?? untracked.txt')" \
    "$(git -C "$copy" status --porcelain)"
  cmp -s "$src/.env" "$copy/.env"; check "the ignored .env copied as it is" $?
  [ -f "$W/projects/.imported/billing-api/billing-api/scratch.txt" ]; check "the work clone copied with its uncommitted file" $?
  eq "its unpushed branch in the project" "$(git -C "$clone" rev-parse fix/never-pushed 2>/dev/null)" \
    "$(git -C "$copy" rev-parse -q --verify refs/heads/fix/never-pushed)"
  eq "a worktree of the project's copy" "$copy/.git" "$(cd "$wt" && git rev-parse --path-format=absolute --git-common-dir)"
  eq "the copy lists its worktree there" "1" "$(git -C "$copy" worktree list --porcelain | grep -cxF "worktree $wt")"
  for hook in pre-commit post-checkout post-index-change reference-transaction; do
    [ -f "$copy/.git/hooks.disabled-by-import/$hook" ]; check "hook $hook moved aside" $?
  done
  [ ! -e "$copy/.git/hooks" ]; check "no hooks folder left in the copy" $?
  for key in core.fsmonitor filter.mark.clean filter.mark.smudge diff.mark.textconv core.pager alias.mark; do
    eq "$key not in the copy's config" "" "$(git config --file "$copy/.git/config" --get "$key")"
    [ -n "$(git config --file "$copy/.git/config.disabled-by-import" --get "$key")" ]; check "$key kept aside" $?
  done
  eq "the work clone's hooks path moved aside" "" "$(git config --file "$W/projects/.imported/billing-api/billing-api/.git/config" --get core.hooksPath)"
  # Git used in the copies runs none of it.
  git -C "$copy" commit -q -m "a commit in the copy" >/dev/null 2>&1
  git -C "$copy" checkout -q -b probe >/dev/null 2>&1
  git -C "$copy" diff HEAD~1 >/dev/null 2>&1
  git -C "$wt" status --porcelain >/dev/null 2>&1
  [ ! -e "$marker" ]; check "nothing runs in the copies" $?
  pending="$W/custom/requests/to-do/$TODAY-billing-api-pending-work.md"
  file_has "$pending" "\`projects/billing-api\`: the hooks \`post-checkout\`, \`post-index-change\`, \`pre-commit\`, \`reference-transaction\`, moved to \`.git/hooks.disabled-by-import/\`"
  file_has "$pending" "\`projects/billing-api\`: the settings \`core.fsmonitor\` in \`.git/config\`"
  file_has "$pending" "\`projects/.imported/billing-api/billing-api\`: the settings \`core.hookspath\` in \`.git/config\`"
  file_has "$pending" "the settings \`alias.mark\`, \`core.fsmonitor\`, \`core.pager\`"
  eq "older workspace unchanged" "$before" "$(fingerprint "$OLD")"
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
  local rotate="$W/custom/requests/to-do/$TODAY-rotate-the-key.md" leaky="$W/custom/requests/to-do/$TODAY-leaky-item.md"
  file_has "$rotate" "Imported from \`$OLD/backlog/rotate.md\`"
  file_has "$rotate" "looks like a secret"
  ! grep -qF AKIA "$rotate"; check "pattern hit not copied" $?
  file_has "$leaky" "looks like a secret"
  ! grep -qF LEAKED "$leaky"; check "gitleaks hit not copied" $?
  file_has "$W/custom/requests/to-do/$TODAY-export-invoices-as-csv.md" "One row per invoice."
  [ ! -e "$W/tmp/import-import-$TODAY" ]; check "the scan copies removed" $?
}

test_apply_resumes_after_a_failed_step() {
  workspace
  older
  import_to_plan
  OUT="$(cd "$W" && DOCKER_RC=1 python3 -I -B scripts/workspace-import.py apply --yes 2>&1)"
  RC=$?
  rc_is 1
  # The first scan is the one of the files of the code folder taken as a project, by gitleaks of the toolbox.
  has "failed: the new repository projects/acme-cli of tools/acme-cli: the secret scan (gitleaks) could not run"
  has "apply --yes again resumes from this step"
  [ -d "$W/projects/billing-api/.git" ]; check "steps before it done" $?
  [ ! -e "$W/projects/acme-cli" ]; check "nothing left of the failed step" $?
  imp status
  has "next step: the new repository projects/acme-cli of tools/acme-cli (failed:"
  imp apply --yes
  rc_is 0
  hasnt "done: copy"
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
  index_field "$TODAY-export-invoices-as-csv" focus knowledge/notes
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
  [ ! -e "$W/custom/requests/to-do/$TODAY-billing-api-pending-work.md" ]; check "no pending-work request" $?
  [ ! -e "$W/custom/requests/to-do/$TODAY-export-invoices-as-csv.md" ]; check "its backlog item dropped" $?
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
  pending="$W/custom/requests/to-do/$TODAY-reports-pending-work.md"
  file_has "$pending" "\`$OLD/worktrees/reports-old\` (orphan worktree), copied to \`projects/.imported/reports/reports-old\`: its repository no longer tracks it; only its files are left, compare them by hand"
  [ -f "$W/projects/.imported/reports/reports-old/charts/package.json" ]; check "the orphan worktree copied as it is" $?
  index_field "$TODAY-idea-monthly-report-as-pdf" focus reports
  file_has "$W/custom/requests/to-do/$TODAY-idea-monthly-report-as-pdf.md" "The reports export a PDF."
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
  [ ! -e "$W/custom/requests/to-do/$TODAY-acme-pending-work.md" ]; check "no request for acme" $?
  file_has "$W/custom/requests/to-do/$TODAY-acme-billing-web-pending-work.md" "feat/local-change"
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
  ! grep -qF "(orphan worktree)" "$plan"; check "no moved worktree taken for an orphan" $?
  eq "the detached worktree once" 1 "$(grep -cF "billing-api-spike\` | \`$spike\` |" "$plan")"
  imp apply --yes
  rc_is 0
  eq "worktree branch" "$(git -C "$OLD/projects/billing-api" rev-parse feat/wt)" \
    "$(git -C "$W/projects/billing-api" rev-parse -q --verify refs/heads/feat/wt)"
  eq "detached worktree" "$spike" "$(git -C "$W/projects/billing-api" rev-parse -q --verify refs/heads/import/billing-api-spike)"
  pending="$W/custom/requests/to-do/$TODAY-billing-api-pending-work.md"
  file_has "$pending" "\`$OLD/worktrees/billing-api-wt\` (worktree of $OLD/projects/billing-api, moved with the older workspace), branch \`feat/wt\`"
  file_has "$pending" "Changed files, uncommitted in the copy: \`billing-api.txt\`, \`draft.txt\`"
  # The moved worktrees copied and pointed at the copy of their repository: git works there, the source untouched.
  local wt="$W/projects/.imported/billing-api/billing-api-wt"
  eq "the worktree copy is a worktree of the project's copy" "$W/projects/billing-api/.git" \
    "$(cd "$wt" && git rev-parse --path-format=absolute --git-common-dir)"
  eq "on its branch" "feat/wt" "$(git -C "$wt" symbolic-ref --short HEAD)"
  eq "its changes as they were" "$(printf ' M billing-api.txt\n?? draft.txt')" "$(git -C "$wt" status --porcelain)"
  file_has "$pending" "\`$OLD/worktrees/billing-api-spike\` (worktree of $OLD/projects/billing-api, moved with the older workspace), detached"
  file_has "$pending" "Brought into the project as the branch \`import/billing-api-spike\`"
  eq "older workspace unchanged" "$before" "$(fingerprint "$OLD")"
}

# F-2: a repository outside the projects folder whose origin is the older workspace itself, or one of its worktrees.
# A workspace copied to another folder while its original stays on the machine: its worktrees, whose pointers name
# the original, are read and copied where they are in the copy, never in the original.
test_a_copy_whose_original_stays_is_read_in_the_copy_only() {
  workspace
  older
  local original="$OLD" copy="$BASE/copy.$CURRENT" before plan wt
  cp -a "$OLD" "$copy"
  printf 'only in the copy\n' >"$copy/worktrees/billing-api-wt/only-in-copy.txt"
  OLD="$copy"
  before="$(fingerprint "$original")"
  import_to_plan
  plan="$W/custom/migrations/import-$TODAY.md"
  file_has "$plan" "**Moved:** copied here from \`$original\`"
  ! grep -qF "outside the older workspace" "$plan"; check "no worktree taken for one outside" $?
  ! grep -qF "| \`$original/worktrees/" "$plan"; check "no worktree of the original in the plan" $?
  file_has "$plan" "| \`$copy/worktrees/billing-api-wt\` | worktree | \`projects/.imported/billing-api/billing-api-wt\` |"
  imp apply --yes
  rc_is 0
  wt="$W/projects/.imported/billing-api/billing-api-wt"
  [ -f "$wt/only-in-copy.txt" ]; check "the worktree copied from the copy" $?
  eq "a worktree of the project's copy" "$W/projects/billing-api/.git" "$(cd "$wt" && git rev-parse --path-format=absolute --git-common-dir)"
  eq "the detached head brought" "$(git -C "$original/worktrees/billing-api-spike" rev-parse HEAD)" \
    "$(git -C "$W/projects/billing-api" rev-parse -q --verify refs/heads/import/billing-api-spike)"
  eq "the original unchanged" "$before" "$(fingerprint "$original")"
}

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
test_a_ref_to_a_missing_object_comes_as_it_is_and_is_named() {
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
  file_has "$plan" "Refs that point to a missing object, in the copy as they are: \`refs/heads/feat/lost\`, \`refs/remotes/origin/wip\`"
  imp apply --yes
  rc_is 0
  eq "the complete branch brought" "$(git -C "$OLD/projects/reports" rev-parse feat/never-pushed)" \
    "$(git -C "$W/projects/reports" rev-parse -q --verify refs/heads/feat/never-pushed)"
  eq "the broken ref in the copy as it is" "$lost" "$(cat "$W/projects/reports/.git/refs/heads/feat/lost")"
  eq "the broken remote ref too" "$lost" "$(cat "$W/projects/reports/.git/refs/remotes/origin/wip")"
  pending="$W/custom/requests/to-do/$TODAY-reports-pending-work.md"
  file_has "$pending" "Refs that point to a missing object, in the copy as they are: \`refs/heads/feat/lost\`"
}

# F-6: a clone made with --shared on the other machine: the folder its objects/info/alternates names is gone.
test_alternates_are_resolved_into_the_copy_and_gone_ones_named() {
  workspace
  older
  local plan pending ledger="$W/projects/ledger" journal="$W/projects/journal"
  remote ledger
  remote journal
  git clone -q --shared "$REMOTES/ledger.git" "$OLD/projects/ledger"
  commit_in "$OLD/projects/ledger" entries.txt entries
  mv "$REMOTES/ledger.git" "$REMOTES/ledger.gone"
  # A clone made with --shared whose alternates are still there: their objects come into the copy.
  git clone -q --shared "$REMOTES/journal.git" "$OLD/projects/journal"
  imp scan "$OLD"
  rc_is 0
  has "attention: projects/ledger: its objects/info/alternates names $REMOTES/ledger.git/objects, which is gone"
  answers_to_plan
  plan="$W/custom/migrations/import-$TODAY.md"
  file_has "$plan" "objects/info/alternates names \`$REMOTES/ledger.git/objects\`, which is gone"
  imp apply --yes
  rc_is 0
  has "which is gone: those objects are missing"
  [ -d "$ledger/.git" ] && [ -f "$ledger/entries.txt" ]; check "the project with missing objects copied as it is" $?
  [ -f "$ledger/.git/objects/info/alternates.disabled-by-import" ] && [ ! -e "$ledger/.git/objects/info/alternates" ]
  check "its gone alternates moved aside" $?
  pending="$W/custom/requests/to-do/$TODAY-ledger-pending-work.md"
  file_has "$pending" "objects/info/alternates names \`$REMOTES/ledger.git/objects\`, which is gone"
  file_has "$pending" "which is gone: those objects are missing"
  [ ! -e "$journal/.git/objects/info/alternates" ]; check "resolved alternates moved aside" $?
  git -C "$journal" fsck --connectivity-only --no-progress >/dev/null 2>&1; check "the copy stands alone: every object in it" $?
  eq "the history whole" "$(git -C "$OLD/projects/journal" rev-parse HEAD)" "$(git -C "$journal" rev-parse HEAD)"
  eq "the source keeps its alternates" "$REMOTES/journal.git/objects" "$(cat "$OLD/projects/journal/.git/objects/info/alternates")"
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
  pending="$W/custom/requests/to-do/$TODAY-lab-pending-work.md"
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


run_tests "$@"
