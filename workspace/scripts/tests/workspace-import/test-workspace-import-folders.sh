#!/usr/bin/env bash
# Scenarios of scripts/workspace-import.py for the code folders (the rounds take a folder as a POC, a tool or a
# project), end to end with real git and no model. The fixture and helpers: lib.sh. AC-n: the acceptance criteria of
# the request import-workspace-code-folders.
# Run: bash scripts/tests/workspace-import/test-workspace-import-folders.sh [--only <test_name>]
# check takes the status of the test right before it on purpose: SC2319 does not apply.
# shellcheck disable=SC2319
set -uo pipefail

# shellcheck source=scripts/tests/workspace-import/lib.sh
. "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib.sh"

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
  file_has "$plan" "\`$OLD/services/billing-worker\` to \`projects/billing-worker\`: 3 commit(s) split from the older workspace's repository, then one commit with what its files have beyond it; the folder copied whole; 3 file(s) committed"
  file_has "$plan" "\`$OLD/services/ledger-sync\` to \`projects/ledger-sync\`: 2 commit(s) split from the older workspace's repository; its files are that history: no commit more; the folder copied whole; 1 file(s) committed"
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
    req="$W/custom/requests/to-do/$TODAY-${item% *}.md"
    [ -f "$req" ]; check "$req written" $?
    index_field "$TODAY-${item% *}" focus "${item#* }"
    index_field "$TODAY-${item% *}" ready false
  done
  file_has "$W/custom/requests/to-do/$TODAY-worker-retries.md" "Retry a failed charge."
  git -C "$W/custom" ls-files --error-unmatch "requests/to-do/$TODAY-probe-the-api.md" >/dev/null 2>&1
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
  local plan poc="$W/custom/pocs/acme-poc" subject imported item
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
  cmp -s "$OLD/lab/acme-poc/.env" "$poc/.env"; check "BR-8a: its .env copied as it is" $?
  cmp -s "$OLD/lab/billing-tool/.env" "$W/custom/tools/billing-tool/.env"; check "BR-8a: the tool's .env too" $?
  file_has "$W/custom/.git/info/exclude" "/pocs/acme-poc/.env"
  file_has "$W/custom/.git/info/exclude" "/tools/billing-tool/.env"
  git -C "$W/custom" merge-base --is-ancestor "$(git -C "$OLD/lab/acme-poc" rev-parse HEAD)" HEAD
  check "the custom layer's history holds the POC's commits" $?
  while IFS= read -r subject; do
    git -C "$W/custom" log --format=%s | grep -qxF "$subject"; check "commit [$subject] in custom/" $?
  done < <(git -C "$OLD/lab/acme-poc" log --format=%s)
  file_has "$W/custom/pocs/README.md" "| acme-poc | poc | |"
  file_has "$plan" "its history (3 commit(s) of its HEAD) under that folder of the custom layer's repository"
  file_has "$plan" "\`$OLD/lab/billing-tool\` to \`custom/tools/billing-tool\`: its files, in the import's commit of custom/"
  # The tool with no repository: its files in the import's commit of custom/, with its index row.
  imported="$(git -C "$W/custom" log --format='%H %s' | awk '$0 ~ / docs\(requests\): import the work of an older workspace$/ { print $1; exit }')"
  git -C "$W/custom" show --name-only --format= "$imported" | grep -qxF tools/billing-tool/run.sh; check "the tool in the import's commit" $?
  git -C "$W/custom" show --name-only --format= "$imported" | grep -qxF tools/README.md; check "its index row in it" $?
  # AC-6, route custom: no repository of the types yet; after the import's commit, scripts/custom-repos.sh apply makes
  # custom/pocs and custom/tools, each item on developer (main on the same commit), custom/ ignoring them, the .env
  # never committed and listed in the exclude of the repository of its type.
  has "done: the POCs and tools in the repositories of their types: custom/pocs/acme-poc, custom/tools/billing-tool"
  for item in pocs/acme-poc tools/billing-tool; do
    eq "$item: in the repository of its type" "$W/custom/${item%%/*}" "$(git -C "$W/custom/$item" rev-parse --show-toplevel 2>/dev/null)"
    grep -qxF "/${item%%/*}/" "$W/custom/.gitignore"; check "${item%%/*}: ignored by custom/" $?
    eq "$item: no longer tracked by custom/" "" "$(git -C "$W/custom" ls-files "$item")"
    git -C "$W/custom/${item%%/*}" cat-file -e "developer:${item#*/}/" 2>/dev/null; check "$item: on developer" $?
    eq "${item%%/*}: main on developer" "$(git -C "$W/custom/${item%%/*}" rev-parse developer)" "$(git -C "$W/custom/${item%%/*}" rev-parse main)"
    ! git -C "$W/custom/${item%%/*}" ls-files | grep -qx "${item#*/}/.env"; check "$item: its .env never committed" $?
    git -C "$W/custom/${item%%/*}" check-ignore -q "${item#*/}/.env"; check "$item: its .env ignored by the repository of its type" $?
    eq "${item%%/*}: its working tree clean" "" "$(git -C "$W/custom/${item%%/*}" status --porcelain)"
  done
  eq "POC files tracked" "acme-poc/hypothesis.md acme-poc/notes.txt acme-poc/probe.py" "$(git -C "$W/custom/pocs" ls-files acme-poc | tr '\n' ' ' | sed 's/ $//')"
  # Its history as custom-repos.sh takes it from custom/ (whose history keeps every commit of the POC, above): the
  # commit that brought it under its folder.
  git -C "$W/custom/pocs" log --format=%s developer -- acme-poc/ | grep -qxF "chore(pocs): import acme-poc with its history"
  check "the POC's history in custom/pocs" $?
  eq "the state of the import recorded in custom/" "docs(requests): record the POCs and tools of the import in the repositories of their types" "$(git -C "$W/custom" log -1 --format=%s)"
  file_has "$W/custom/tools/README.md" "| billing-tool | tool | |"
  [ -x "$W/custom/tools/billing-tool/run.sh" ] || [ -f "$W/custom/tools/billing-tool/run.sh" ]; check "the tool's file" $?
  eq "custom clean" "" "$(git -C "$W/custom" status --porcelain)"
  value_only_in custom/pocs/acme-poc/.env custom/tools/billing-tool/.env projects/billing-api/.env
  # AC-6, route clone, on the same workspace: the repositories of the types exist now. A second older workspace (a
  # folder, no repository of its own) brings a POC folder and a tool that is a repository with history: each goes into
  # a work clone of its type, one commit on feat/import-<slug>, nothing on developer; its local files also in the
  # checkout, untracked and never committed; the output names the /merge of the work.
  local old2="$BASE/second.$CURRENT/older" pocs_dev tools_dev work="$TODAY-import-older" clones="$W/.work/clones/$TODAY-import-older"
  mkdir -p "$old2/projects" "$old2/lab"
  cp -a "$OLD/lab/billing-tool" "$old2/lab/second-poc"
  cp -a "$OLD/lab/acme-poc" "$old2/lab/second-tool"
  pocs_dev="$(git -C "$W/custom/pocs" rev-parse developer)"
  tools_dev="$(git -C "$W/custom/tools" rev-parse developer)"
  imp scan "$old2"
  rc_is 0
  imp answer --kind poc "$(qid C lab/second-poc)"
  imp answer --kind tool "$(qid C lab/second-tool)"
  imp answer --kind project
  rc_is 0
  imp plan
  rc_is 0
  file_has "$W/custom/migrations/import-$TODAY-2.md" "its history (3 commit(s) of its HEAD) under that folder of the work clone of \`custom/tools\`"
  file_has "$W/custom/migrations/import-$TODAY-2.md" "its files, in the commit of the work clone of \`custom/pocs\`"
  file_has "$W/custom/migrations/import-$TODAY-2.md" "whose type repository (\`custom/pocs\`, \`custom/tools\`) exists goes into a work clone of it, whose hooks push its work branch after the secret scan"
  imp apply --yes
  rc_is 0
  has "merge: the POCs and tools of custom/pocs enter its developer by /merge of the work $work"
  has "merge: the POCs and tools of custom/tools enter its developer by /merge of the work $work"
  has "only the work branch of each work clone is pushed by its hooks"
  eq "developer of custom/pocs unchanged" "$pocs_dev" "$(git -C "$W/custom/pocs" rev-parse developer)"
  eq "developer of custom/tools unchanged" "$tools_dev" "$(git -C "$W/custom/tools" rev-parse developer)"
  eq "the POC's clone on its branch" "feat/import-older" "$(git -C "$clones/custom--pocs" symbolic-ref --short HEAD)"
  eq "one commit of the POC" "chore(pocs): import second-poc from an older workspace" "$(git -C "$clones/custom--pocs" log -1 --format=%s)"
  eq "one commit over developer" 1 "$(git -C "$clones/custom--pocs" rev-list --count "$pocs_dev..HEAD")"
  git -C "$clones/custom--pocs" cat-file -e HEAD:second-poc/run.sh; check "the POC's file committed in the clone" $?
  git -C "$clones/custom--pocs" show HEAD:README.md | grep -qF "| second-poc | poc | |"; check "its index row in the clone" $?
  eq "the tool's last commit" "chore(tools): import second-tool from an older workspace" "$(git -C "$clones/custom--tools" log -1 --format=%s)"
  while IFS= read -r subject; do
    git -C "$clones/custom--tools" log --format=%s HEAD | grep -qxF "$subject"; check "commit [$subject] in the clone of custom/tools" $?
  done < <(git -C "$old2/lab/second-tool" log --format=%s)
  for item in pocs/second-poc tools/second-tool; do
    ! git -C "$clones/custom--${item%%/*}" ls-files | grep -qx "${item#*/}/.env"; check "$item: its .env never committed" $?
    cmp -s "$old2/lab/${item#*/}/.env" "$W/custom/$item/.env"; check "$item: its .env also in the checkout" $?
    git -C "$W/custom/${item%%/*}" check-ignore -q "${item#*/}/.env"; check "$item: listed in the exclude of its type" $?
    eq "$item: not tracked in the checkout" "" "$(git -C "$W/custom/${item%%/*}" ls-files "${item#*/}")"
    eq "${item%%/*}: the checkout clean" "" "$(git -C "$W/custom/${item%%/*}" status --porcelain)"
  done
  eq "the work branch pushed into the repository of its type" "$(git -C "$clones/custom--pocs" rev-parse HEAD)" "$(git -C "$W/custom/pocs" rev-parse "refs/heads/feat/import-older")"
  eq "custom clean after the second import" "" "$(git -C "$W/custom" status --porcelain)"
  file_has "$W/custom/migrations/import-$TODAY-2.md" "\`$old2/lab/second-poc\` to \`custom/pocs/second-poc\`: its files, in the commit of the work clone of \`custom/pocs\`"
  # A third import from a folder of the same name, its branch feat/import-older still in custom/pocs (not merged):
  # the next free name. A folder made in the checkout after the plan stops it, named; once moved away, apply resumes
  # with the name recorded.
  local old3="$BASE/third.$CURRENT/older" clones3="$W/.work/clones/$TODAY-import-older-2"
  mkdir -p "$old3/projects" "$old3/lab/third-poc"
  printf 'print(3)\n' >"$old3/lab/third-poc/main.py"
  imp scan "$old3"
  rc_is 0
  imp answer --kind poc "$(qid C lab/third-poc)"
  imp answer --kind tool
  imp answer --kind project
  imp plan
  rc_is 0
  mkdir -p "$W/custom/pocs/third-poc"
  printf 'made after the plan\n' >"$W/custom/pocs/third-poc/notes.txt"
  imp apply --yes
  rc_is 1
  has "custom/pocs/third-poc exists in the checkout of custom/pocs: it was made after the plan"
  mv "$W/custom/pocs/third-poc" "$W/tmp/third-poc-aside"
  imp apply --yes
  rc_is 0
  has "merge: the POCs and tools of custom/pocs enter its developer by /merge of the work $TODAY-import-older-2"
  eq "the next free branch" "feat/import-older-2" "$(git -C "$clones3/custom--pocs" symbolic-ref --short HEAD)"
  eq "the earlier import's branch untouched" "$(git -C "$clones/custom--pocs" rev-parse HEAD)" "$(git -C "$W/custom/pocs" rev-parse feat/import-older)"
  eq "one commit of the third import" "chore(pocs): import third-poc from an older workspace" "$(git -C "$clones3/custom--pocs" log -1 --format=%s)"
}

# BR-8a, BR-8b, BR-8c: a folder with no repository of its own is copied whole, as it is; only its selection is
# committed, judged by gitleaks (a file it flags stays uncommitted, a word in a name is no reason); the rest is listed
# by path in its .git/info/exclude and named in the plan before apply; a value is never shown; a history with a finding
# comes whole, the finding named (file, commit, rule) in the pending-work request.
test_ac7_a_folder_is_copied_whole_and_only_its_selection_committed() {
  workspace
  older
  local plan pending deploy="$W/projects/deploy" history="$W/projects/history-notes" sha
  mkdir -p "$OLD/ops/deploy/node_modules/lib"
  printf '#!/bin/sh\necho deploy\n' >"$OLD/ops/deploy/deploy.sh"
  printf 'def reset(): pass\n' >"$OLD/ops/deploy/reset_password.py"
  printf 'API_TOKEN=\n' >"$OLD/ops/deploy/.env.example"
  printf '*.log\n' >"$OLD/ops/deploy/.gitignore"
  printf 'debug\n' >"$OLD/ops/deploy/debug.log"
  printf 'module.exports = 1;\n' >"$OLD/ops/deploy/node_modules/lib/index.js"
  printf 'API_TOKEN=%s\n' "$ENV_VALUE" >"$OLD/ops/deploy/.env"
  printf 'not a real key\n' >"$OLD/ops/deploy/server.key"
  printf 'LEAKED value here\n' >"$OLD/ops/deploy/leak.txt"
  # Unreadable: the copy cannot make it; it is named, only in the source.
  printf 'locked\n' >"$OLD/ops/deploy/locked.txt"
  chmod 000 "$OLD/ops/deploy/locked.txt"
  # A folder tracked by the older repository whose history once held a secret, cleaned since.
  commit_in "$OLD" ops/history-notes/notes.sh 'echo LEAKED'
  commit_in "$OLD" ops/history-notes/notes.sh 'echo clean'
  imp scan "$OLD"
  rc_is 0
  rounds_to_plan "" "" "$(qid C ops/deploy) $(qid C ops/history-notes)"
  plan="$W/custom/migrations/import-$TODAY.md"
  file_has "$plan" "copied whole; 4 file(s) committed; not committed, kept in the working tree and listed in its .git/info/exclude: 1 .env file(s) (\`.env\`); 1 key, certificate or credential file(s) (\`server.key\`); 1 ignored by its repository (\`debug.log\`); 1 build, data or dependency folder(s) (\`node_modules/\`); 1 flagged by gitleaks (\`leak.txt (fake-leak)\`); 1 that could not be read (not copied: only in the source) (\`locked.txt\`)"
  imp apply --yes
  rc_is 0
  eq "the selection committed" ".env.example .gitignore deploy.sh reset_password.py" "$(git -C "$deploy" ls-files | tr '\n' ' ' | sed 's/ $//')"
  for f in .env server.key debug.log node_modules/lib/index.js leak.txt; do
    cmp -s "$OLD/ops/deploy/$f" "$deploy/$f"; check "BR-8a: $f copied as it is" $?
  done
  [ ! -e "$deploy/locked.txt" ]; check "the unreadable file only in the source" $?
  eq "BR-8a: the rest listed in its info/exclude" "" "$(git -C "$deploy" status --porcelain)"
  file_has "$deploy/.git/info/exclude" "/leak.txt"
  ! git -C "$deploy" log --all -p | grep -qF LEAKED; check "the file gitleaks flags never committed" $?
  value_only_in projects/deploy/.env projects/billing-api/.env
  eq "BR-8c: a history with a finding comes whole" 2 "$(git -C "$history" rev-list --count main)"
  # The finding names the commit of the project's history (the split one).
  sha="$(git -C "$history" rev-parse --short=12 main~1)"
  pending="$W/custom/requests/to-do/$TODAY-history-notes-pending-work.md"
  file_has "$pending" "\`notes.sh\` at \`$sha\` (fake-leak)"
  file_has "$plan" "gitleaks found 1 finding(s) in that history, kept whole and named in its pending-work request: \`notes.sh\` at \`$sha\` (fake-leak)"
  pending="$W/custom/requests/to-do/$TODAY-deploy-pending-work.md"
  file_has "$pending" "listed in \`projects/deploy/.git/info/exclude\`"
  ! grep -rqF "echo LEAKED" "$W/custom"; check "BR-8b: no line of a finding written" $?
  ! grep -rqF "LEAKED value" "$W/custom"; check "BR-8b: nor of a file flagged" $?
  ! grep -qF -- "-2" <<<"$(git -C "$deploy" ls-files)"; check "no file renamed" $?
}

# BR-4: a repository outside the projects folder, not in scratch, is a candidate of the rounds with its evidence; taken
# by no round, it is asked as data or backlog after them; taken as a project, it is brought as one, where answered.
# BR-8c: a POC repository whose history holds a finding: never dropped, it stays on the local ref
# refs/imports/poc/<name> of custom/, which no branch push carries; main gets its files in the import's commit.
test_br8c_a_poc_history_with_a_finding_stays_on_a_local_ref_of_custom() {
  workspace
  older
  poc_and_tool
  local plan poc="$W/custom/pocs/acme-poc" ref imported
  commit_in "$OLD/lab/acme-poc" probe.py 'token = "LEAKED"'
  commit_in "$OLD/lab/acme-poc" probe.py 'token = None'
  imp scan "$OLD"
  rc_is 0
  rounds_to_plan "$(qid C lab/acme-poc)" "" ""
  imp apply --yes
  rc_is 0
  ref="$(git -C "$W/custom" rev-parse -q --verify refs/imports/poc/acme-poc/HEAD)"
  eq "the whole history on the local ref" "$(git -C "$OLD/lab/acme-poc" rev-parse HEAD)" "$ref"
  ! git -C "$W/custom" merge-base --is-ancestor "$ref" main; check "not on main" $?
  ! git -C "$W/custom" log -p main | grep -qF LEAKED; check "main holds no finding" $?
  imported="$(git -C "$W/custom" log --format='%H %s' main | awk '$0 ~ / docs\(requests\): import the work of an older workspace$/ { print $1; exit }')"
  eq "its files in the import's commit" "token = None" "$(git -C "$W/custom" show "$imported:pocs/acme-poc/probe.py")"
  # Then in the repository of its type, whose history holds no finding either.
  eq "in the repository of its type" "$W/custom/pocs" "$(git -C "$poc" rev-parse --show-toplevel 2>/dev/null)"
  eq "its file on developer" "token = None" "$(git -C "$W/custom/pocs" show developer:acme-poc/probe.py)"
  ! git -C "$W/custom/pocs" cat-file --batch-all-objects --batch 2>/dev/null | grep -qF LEAKED; check "no object of the repository of the POCs holds the finding" $?
  plan="$W/custom/migrations/import-$TODAY.md"
  file_has "$plan" "5 commit(s) of its HEAD on the local ref \`refs/imports/poc/acme-poc/HEAD\` of custom/, not on its branches"
  file_has "$plan" "(fake-leak)"
  ! grep -rqF 'token = "LEAKED"' "$W/custom/migrations" "$W/custom/requests"; check "no line of a finding written" $?
  cmp -s "$OLD/lab/acme-poc/.env" "$poc/.env"; check "its .env copied as it is" $?
  eq "custom clean" "" "$(git -C "$W/custom" status --porcelain)"
}

# A POC repository loses nothing: its HEAD's history on main of custom/, and every other ref of it (branches, a tag,
# each stash entry, a detached worktree head) on local refs under refs/imports/poc/<name>/ of custom/, which no branch
# push carries; its git folder copied whole (bare) and its worktree beside it, under projects/.imported/.custom/pocs/.
test_a_poc_repository_keeps_every_ref_on_local_refs_of_custom() {
  workspace
  older
  poc_and_tool
  local plan poc="$OLD/lab/acme-poc" ns=refs/imports/poc/acme-poc bare="$W/projects/.imported/.custom/pocs/acme-poc.git"
  local main_sha a_sha b_sha tag_sha stash0 stash1 wt_head before clone="$OLD/tmp/acme-poc-clone" local_sha
  local clone_at="$W/projects/.imported/.custom/pocs/acme-poc/acme-poc-clone"
  # A work clone of it: its remote is the POC's; one branch only there, one file never committed.
  git clone -q --bare "$poc" "$REMOTES/acme-poc.git"
  git -C "$poc" remote add origin "$REMOTES/acme-poc.git"
  git clone -q "$REMOTES/acme-poc.git" "$clone"
  git -C "$clone" switch -q -c feat/local
  commit_in "$clone" local.txt local
  local_sha="$(git -C "$clone" rev-parse feat/local)"
  printf 'clone draft\n' >"$clone/wip.txt"
  git -C "$poc" switch -q -c feat/a
  commit_in "$poc" a.txt a
  git -C "$poc" switch -q -c feat/b main
  commit_in "$poc" b.txt b
  git -C "$poc" switch -q main
  git -C "$poc" tag v1 feat/a
  printf 'wip 1\n' >>"$poc/hypothesis.md"
  git -C "$poc" stash -q
  printf 'wip 2\n' >>"$poc/hypothesis.md"
  git -C "$poc" stash -q
  git -C "$poc" worktree add -q --detach "$OLD/worktrees/acme-poc-spike" feat/b
  commit_in "$OLD/worktrees/acme-poc-spike" spike.txt spike
  main_sha="$(git -C "$poc" rev-parse main)"
  a_sha="$(git -C "$poc" rev-parse feat/a)"
  b_sha="$(git -C "$poc" rev-parse feat/b)"
  tag_sha="$(git -C "$poc" rev-parse v1)"
  stash0="$(git -C "$poc" rev-parse 'stash@{0}')"
  stash1="$(git -C "$poc" rev-parse 'stash@{1}')"
  wt_head="$(git -C "$OLD/worktrees/acme-poc-spike" rev-parse HEAD)"
  before="$(fingerprint "$OLD")"
  imp scan "$OLD"
  rc_is 0
  rounds_to_plan "$(qid C lab/acme-poc)" "" ""
  plan="$W/custom/migrations/import-$TODAY.md"
  file_has "$plan" "every ref of its repository (3 branch(es), its tags, 2 stash(es), the heads of its 1 worktree(s)) on local refs under \`$ns/\` of custom/"
  file_has "$plan" "its work clone \`$clone\` copied whole to \`projects/.imported/.custom/pocs/acme-poc/acme-poc-clone\`, its branches not in its repository (\`refs/heads/feat/local\`) on local refs under \`$ns/clones/acme-poc-clone/\` of custom/"
  file_has "$plan" "| \`tmp/acme-poc-clone/\` | brought (work clone) |"
  file_has "$plan" "| \`$OLD/worktrees/acme-poc-spike\` | worktree | \`projects/.imported/.custom/pocs/acme-poc/acme-poc-spike\` | \`projects/.imported/.custom/pocs/acme-poc.git\` |"
  imp apply --yes
  rc_is 0
  eq "main of custom/ holds the HEAD's history" 0 "$(git -C "$W/custom" merge-base --is-ancestor "$main_sha" main; echo $?)"
  for pair in "heads/main $main_sha" "heads/feat/a $a_sha" "heads/feat/b $b_sha" "tags/v1 $tag_sha" "stash $stash0" \
    "stashes/0 $stash0" "stashes/1 $stash1" "worktree-heads/acme-poc-spike $wt_head"; do
    eq "$ns/${pair% *}" "${pair#* }" "$(git -C "$W/custom" rev-parse -q --verify "$ns/${pair% *}")"
  done
  eq "the clone's own branch on a local ref" "$local_sha" "$(git -C "$W/custom" rev-parse -q --verify "$ns/clones/acme-poc-clone/heads/feat/local")"
  eq "the clone copied with its branch" "$local_sha" "$(git -C "$clone_at" rev-parse feat/local)"
  eq "the clone copied with its uncommitted file" "clone draft" "$(cat "$clone_at/wip.txt")"
  eq "the clone's copy stands alone" "$clone_at/.git" "$(git -C "$clone_at" rev-parse --path-format=absolute --git-common-dir)"
  ! git -C "$W/custom" merge-base --is-ancestor "$a_sha" main; check "a branch not on main" $?
  eq "no branch of custom/ but main" "refs/heads/main" "$(git -C "$W/custom" for-each-ref --format='%(refname)' refs/heads)"
  eq "the copy keeps the stashes" 2 "$(git -C "$bare" log -g --format=%H refs/stash | wc -l | tr -d ' ')"
  eq "its worktree a worktree of the copy" "$bare" "$(cd "$W/projects/.imported/.custom/pocs/acme-poc/acme-poc-spike" && git rev-parse --path-format=absolute --git-common-dir)"
  eq "the worktree at its head" "$wt_head" "$(git -C "$W/projects/.imported/.custom/pocs/acme-poc/acme-poc-spike" rev-parse HEAD)"
  local hooks=0 hook
  for hook in "$bare"/hooks/*; do
    [ -e "$hook" ] && [ "${hook%.sample}" = "$hook" ] && hooks=$((hooks + 1))
  done
  eq "no hook of the copy can run" 0 "$hooks"
  file_has "$plan" "every other ref of its repository: 8 on local refs under \`$ns/\` of custom/, which no branch push carries"
  file_has "$plan" "its work clone \`$clone\` copied whole to \`projects/.imported/.custom/pocs/acme-poc/acme-poc-clone\`, its branches not in its repository (\`refs/heads/feat/local\`) on local refs under \`$ns/clones/acme-poc-clone/\` of custom/"
  eq "the older workspace unchanged" "$before" "$(fingerprint "$OLD")"
}

# W-4: the destination of a candidate renamed in the final adjustments (answer C-n <kind> --name <name>); a name that
# is taken is refused with what to do, and one that an automatic name would take is named in the plan, never silently.
test_w4_a_destination_renamed_and_a_clash_named() {
  workspace
  older
  tracked_folders
  local plan worker ledger
  # A project of this workspace takes the name the ledger would get.
  mkdir -p "$W/projects/ledger-sync"
  imp scan "$OLD"
  rc_is 0
  worker="$(qid C services/billing-worker)"
  ledger="$(qid C services/ledger-sync)"
  rounds_to_plan "" "" "$worker $ledger"
  plan="$W/custom/migrations/import-$TODAY.md"
  file_has "$plan" "\`projects/ledger-sync\` is taken, so \`projects/ledger-sync-2\`; another name: answer $ledger project --name <kebab-case name>"
  imp answer "$worker" project --name billing-api
  rc_is 1
  has "projects/billing-api is taken: choose another --name"
  imp answer "$worker" project --name "Billing Worker"
  rc_is 1
  has "is no kebab-case name"
  imp answer "$worker" project --name payments/worker
  rc_is 0
  imp answer "$ledger" project --name ledger
  rc_is 0
  imp plan
  rc_is 0
  accounted
  file_has "$plan" "| \`$OLD/services/billing-worker\` | project | \`projects/payments/worker\` |"
  file_has "$plan" "| \`$OLD/services/ledger-sync\` | project | \`projects/ledger\` |"
  imp apply --yes
  rc_is 0
  eq "renamed" "3" "$(git -C "$W/projects/payments/worker" rev-list --count main~1)"
  [ -d "$W/projects/ledger/.git" ] && [ ! -e "$W/projects/ledger-sync-2" ]; check "the other one renamed too" $?
}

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


run_tests "$@"
