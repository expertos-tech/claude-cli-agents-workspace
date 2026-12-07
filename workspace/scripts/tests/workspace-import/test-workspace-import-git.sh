#!/usr/bin/env bash
# Scenarios of scripts/workspace-import.py for the git folders and links a copy must contain (BR-8d, BR-11, W-2..W-8):
# links kept as links (pointed at their copy, or asked about by the place they name), a .git that is a link, a
# submodule, a --separate-git-dir, a bare repository, repositories and worktrees inside a folder taken as a project,
# a remote that is a local path; end to end with real git and no model, on a small older workspace with no repository
# of its own. In each, git is used in the copies afterwards (status, commit, checkout) and nothing of the older
# workspace may run (a marker file its hooks and settings write) nor change (its fingerprint). The helpers: lib.sh.
# Run: bash scripts/tests/workspace-import/test-workspace-import-git.sh [--only <test_name>]
# check takes the status of the test right before it on purpose: SC2319 does not apply.
# shellcheck disable=SC2319
set -uo pipefail

# shellcheck source=scripts/tests/workspace-import/lib.sh
. "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib.sh"

# A small older workspace: projects/ with nothing yet, the marker path of the scenario, no repository of its own.
small_older() {
  OLD="$BASE/old.$CURRENT"
  REMOTES="$BASE/remotes.$CURRENT"
  MARKER="$BASE/marker.$CURRENT"
  mkdir -p "$OLD/projects" "$REMOTES"
}

# A repository with one commit (file README.md) at a path.
repo_at() { # path
  git init -q -b main "$1"
  commit_in "$1" README.md "# $(basename "$1")"
}

# A hook that writes the marker, in a hooks folder.
marker_hook() { # hooks folder, name
  mkdir -p "$1"
  printf '#!/bin/sh\necho %s >>"%s"\n' "$2" "$MARKER" >"$1/$2"
  chmod +x "$1/$2"
}

# Git used in a copy the way a person would: status, a commit, a new branch checked out. Its output is not checked.
use_copy() { # path
  git -C "$1" status --porcelain >/dev/null 2>&1
  printf 'x\n' >>"$1/README.md"
  git -C "$1" add README.md >/dev/null 2>&1
  git -C "$1" commit -q -m "a commit in the copy" >/dev/null 2>&1
  git -C "$1" checkout -q -b probe-copy >/dev/null 2>&1
  git -C "$1" checkout -q - >/dev/null 2>&1
}

no_marker() { [ ! -e "$MARKER" ]; check "nothing of the older workspace ran: $1" $?; }

# W-8, W-2: links of a git folder (its hooks, its config) that name a place no copy brings stay links and are asked
# about (L-n), with the place they name, before apply; brought, they name its copy, then are disabled as usual; an
# untracked, not ignored .env of a repository copied whole ends in its exclude.
test_w8_links_of_a_git_folder_are_asked_brought_and_disabled() {
  workspace
  small_older
  local api="$OLD/projects/billing-api" ledger="$OLD/projects/ledger" before plan pending links="$W/projects/.imported/.links"
  repo_at "$api"
  repo_at "$ledger"
  marker_hook "$OLD/shared/git-hooks" post-checkout
  marker_hook "$OLD/shared/git-hooks" pre-commit
  rm -rf "$api/.git/hooks"
  ln -s "$OLD/shared/git-hooks" "$api/.git/hooks"
  printf 'API_TOKEN=%s\n' "$ENV_VALUE" >"$api/.env"
  mkdir -p "$OLD/shared/config"
  mv "$ledger/.git/config" "$OLD/shared/config/ledger.config"
  ln -s "$OLD/shared/config/ledger.config" "$ledger/.git/config"
  "$(real_git)" config --file "$OLD/shared/config/ledger.config" core.hooksPath "$OLD/shared/git-hooks"
  "$(real_git)" config --file "$OLD/shared/config/ledger.config" core.fsmonitor "$OLD/shared/git-hooks/pre-commit"
  before="$(fingerprint "$OLD")"
  imp scan "$OLD"
  rc_is 0
  imp questions --json
  has "\"target\": \"$OLD/shared/git-hooks\""
  has "\"recommended\": \"bring\""
  imp plan
  rc_is 0
  has "links to answer before apply: L-1, L-2"
  plan="$W/custom/migrations/import-$TODAY.md"
  file_has "$plan" "| L-2 | \`$OLD/shared/git-hooks\` | folder, 2 file(s)"
  file_has "$plan" "in a git folder | \`$api/.git/hooks\` | open: recommended bring; apply waits for it |"
  file_has "$plan" "the settings \`core.fsmonitor\`, \`core.hookspath\`"
  imp apply --yes
  rc_is 1
  has "questions are open: L-1, L-2"
  imp answer "$(qid L "$OLD/shared/git-hooks")" keep
  rc_is 1
  imp answer "$(qid L "$OLD/shared/git-hooks")" bring
  rc_is 0
  imp answer "$(qid L "$OLD/shared/config/ledger.config")" bring
  rc_is 0
  imp plan
  rc_is 0
  imp apply --yes
  rc_is 0
  no_marker "at scan, plan or apply"
  [ -L "$W/projects/billing-api/.git/hooks.disabled-by-import" ]; check "the hooks link kept a link, moved aside" $?
  eq "it names the copy brought" "$links/l-2-git-hooks" "$(readlink "$W/projects/billing-api/.git/hooks.disabled-by-import")"
  [ -f "$links/l-2-git-hooks/post-checkout" ]; check "the place it named brought whole" $?
  [ ! -e "$W/projects/billing-api/.git/hooks" ]; check "no hooks folder left" $?
  eq "the config link names its copy" "$links/l-1-ledger-config" "$(readlink "$W/projects/ledger/.git/config")"
  eq "its hooks path moved aside" "" "$(git config --file "$W/projects/ledger/.git/config" --get core.hooksPath)"
  [ -n "$(git config --file "$W/projects/ledger/.git/config.disabled-by-import" --get core.fsmonitor)" ]
  check "its fsmonitor kept aside" $?
  eq "no link of the copies names the older workspace" "" "$(find "$W/projects" -type l -lname "$OLD*")"
  file_has "$W/projects/billing-api/.git/info/exclude" "/.env"
  eq "the untracked .env out of git status" "" "$(git -C "$W/projects/billing-api" status --porcelain --untracked-files=all | grep -F .env)"
  use_copy "$W/projects/billing-api"
  use_copy "$W/projects/ledger"
  no_marker "in the copies"
  pending="$W/custom/requests/to-do/$TODAY-billing-api-pending-work.md"
  file_has "$pending" "  - \`projects/billing-api/.git/hooks.disabled-by-import\`: \`$OLD/shared/git-hooks\` to \`$links/l-2-git-hooks\`, pointed at what was brought (L-2)"
  file_has "$pending" "listed in its \`.git/info/exclude\`: \`.env\`"
  value_only_in "projects/billing-api/.env"
  eq "older workspace unchanged" "$before" "$(fingerprint "$OLD")"
}

# W-8, BR-11: a .git that is a link (here to a git folder of the older workspace that no copy brings) is a repository
# for the scan; taken as a project its copy keeps the link, asked about (L-n): brought, the link names the git folder's
# copy, disarmed; no git command reaches the older workspace through it (its HEAD, refs and config unchanged).
test_w8_a_git_link_stays_a_link_to_the_git_folder_brought() {
  workspace
  small_older
  local store="$OLD/store/acme-web.git" app="$OLD/apps/acme-web" copy="$W/projects/acme-web" before head brought
  mkdir -p "$app"
  repo_at "$app"
  commit_in "$app" main.py 'print("acme")'
  mkdir -p "$OLD/store"
  mv "$app/.git" "$store"
  ln -s "$store" "$app/.git"
  marker_hook "$store/hooks" post-checkout
  marker_hook "$store/hooks" pre-commit
  head="$(cat "$store/HEAD")"
  before="$(snapshot)"
  imp scan "$OLD"
  rc_is 0
  imp questions --json
  has "a git repository of its own"
  imp answer --kind poc
  imp answer --kind tool
  imp answer --kind project "$(qid C apps/acme-web)"
  rc_is 0
  imp answer "$(qid P apps/acme-web)" acme-web
  rc_is 0
  imp questions --json
  has "\"allowed\": [
   \"bring\",
   \"remove\"
  ]"
  imp answer "$(qid L "$store")" bring
  rc_is 0
  imp plan
  rc_is 0
  imp apply --yes
  rc_is 0
  no_marker "at scan, plan or apply"
  brought="$W/projects/.imported/.links/l-1-acme-web-git"
  [ -L "$copy/.git" ]; check "the .git a link still" $?
  eq "it names the git folder brought" "$brought" "$(readlink "$copy/.git")"
  eq "its history" "$(git -C "$app" rev-parse HEAD)" "$(git -C "$copy" rev-parse HEAD)"
  [ -f "$brought/hooks.disabled-by-import/post-checkout" ]; check "its hooks moved aside" $?
  git -C "$copy" symbolic-ref HEAD refs/heads/probe >/dev/null 2>&1
  use_copy "$copy"
  no_marker "in the copy"
  eq "the HEAD of the older workspace's git folder" "$head" "$(cat "$store/HEAD")"
  eq "older workspace unchanged" "$before" "$(snapshot)"
}

# W-2: links that name a place a copy brings are pointed at that copy, in the working tree and in a git folder (a
# relative one stays relative, an absolute one absolute), with no question; one that names a place outside the older
# workspace is asked (L-n) with the place named, and kept as it is when the person answers keep.
test_w2_links_are_pointed_at_their_copy_and_one_outside_is_asked() {
  workspace
  small_older
  local api="$OLD/projects/billing-api" home="$BASE/home.$CURRENT" copy="$W/projects/billing-api" before plan
  repo_at "$api"
  mkdir -p "$OLD/ops" "$home/data"
  printf 'echo deploy\n' >"$OLD/ops/deploy.sh"
  marker_hook "$OLD/ops/hooks" post-checkout
  printf 'a,b\n' >"$home/data/a.csv"
  ln -s ../../ops "$api/ops"
  ln -s "$OLD/ops/deploy.sh" "$api/deploy"
  rm -rf "$api/.git/hooks"
  ln -s ../../../ops/hooks "$api/.git/hooks"
  ln -s "$home/data" "$api/data"
  before="$(fingerprint "$OLD")"
  imp scan "$OLD"
  rc_is 0
  imp answer --kind poc
  imp answer --kind tool "$(qid C ops)"
  imp answer --kind project
  rc_is 0
  imp questions --json
  has "\"target\": \"$home/data\""
  has "\"where\": \"outside the older workspace\""
  imp answer "$(qid L "$home/data")" keep
  rc_is 0
  imp plan
  rc_is 0
  accounted
  plan="$W/custom/migrations/import-$TODAY.md"
  file_has "$plan" "Pointed at their copy: 3 link(s)."
  file_has "$plan" "| \`projects/billing-api/ops\` | \`../../ops\` | \`custom/tools/ops\` (its copy) |"
  file_has "$plan" "| \`$home/data\` | folder, 1 file(s)"
  imp apply --yes
  rc_is 0
  no_marker "at scan, plan or apply"
  eq "a relative link stays relative, to the copy" "../../custom/tools/ops" "$(readlink "$copy/ops")"
  eq "an absolute one names the copy" "$W/custom/tools/ops/deploy.sh" "$(readlink "$copy/deploy")"
  eq "the hooks link names the copy, moved aside" "../../../custom/tools/ops/hooks" "$(readlink "$copy/.git/hooks.disabled-by-import")"
  [ ! -e "$copy/.git/hooks" ]; check "no hooks folder left" $?
  eq "the link kept names its place" "$home/data" "$(readlink "$copy/data")"
  [ -f "$W/custom/tools/ops/hooks/post-checkout" ]; check "the tool brought whole" $?
  use_copy "$copy"
  no_marker "in the copy"
  file_has "$W/custom/requests/to-do/$TODAY-billing-api-pending-work.md" "  - \`projects/billing-api/data\`: \`$home/data\` to \`$home/data\`, kept as it was (L-1)"
  eq "older workspace unchanged" "$before" "$(fingerprint "$OLD")"
}

# The owner's rule on links: every write of the import acts on a link itself or on the copy, never on what a link
# names. A copied .git with links into the older workspace (its hooks, its info/ where the exclude goes) and a
# working-tree link into it, answered with the recommendation (keep for the working-tree one): each link recorded
# with its old and new target in the plan, the state and the pending-work request; the older workspace byte for byte
# as it was, its hooks in place, its info/exclude untouched.
test_links_never_lead_a_write_into_the_older_workspace() {
  workspace
  small_older
  local api="$OLD/projects/billing-api" copy="$W/projects/billing-api" links="$W/projects/.imported/.links" before
  local pending="$W/custom/requests/to-do/$TODAY-billing-api-pending-work.md" plan="$W/custom/migrations/import-$TODAY.md"
  repo_at "$api"
  marker_hook "$OLD/shared/git-hooks" pre-commit
  marker_hook "$OLD/shared/git-hooks" post-checkout
  rm -rf "$api/.git/hooks"
  ln -s "$OLD/shared/git-hooks" "$api/.git/hooks"
  mkdir -p "$OLD/shared/git-info"
  printf '# the older workspace exclude\n' >"$OLD/shared/git-info/exclude"
  rm -rf "$api/.git/info"
  ln -s ../../../shared/git-info "$api/.git/info"
  printf 'notes\n' >"$OLD/shared/notes.md"
  ln -s "$OLD/shared/notes.md" "$api/notes.md"
  printf 'API_TOKEN=%s\n' "$ENV_VALUE" >"$api/.env"
  before="$(snapshot)"
  imp scan "$OLD"
  rc_is 0
  imp answer "$(qid D shared)" leave
  rc_is 0
  imp questions --json
  has "\"target\": \"$OLD/shared/git-hooks\""
  has "\"target\": \"$OLD/shared/git-info\""
  has "\"target\": \"$OLD/shared/notes.md\""
  imp answer "$(qid L "$OLD/shared/git-hooks")" bring
  imp answer "$(qid L "$OLD/shared/git-info")" bring
  imp answer "$(qid L "$OLD/shared/notes.md")" keep
  rc_is 0
  imp plan
  rc_is 0
  file_has "$plan" "| \`projects/billing-api/.git/hooks\` | \`$OLD/shared/git-hooks\` | \`projects/.imported/.links/"
  file_has "$plan" "| \`projects/billing-api/.git/info\` | \`../../../shared/git-info\` | \`projects/.imported/.links/"
  file_has "$plan" "| \`projects/billing-api/notes.md\` | \`$OLD/shared/notes.md\` | as it is, outside this workspace (keep, "
  imp apply --yes
  rc_is 0
  no_marker "at scan, plan or apply"
  [ -L "$copy/.git/hooks.disabled-by-import" ]; check "the hooks link moved aside, a link" $?
  eq "the info link stays relative" "../../.imported/.links/l-2-git-info" "$(readlink "$copy/.git/info")"
  case "$(readlink -f "$copy/.git/info")" in "$(readlink -f "$links")"/*) true ;; *) false ;; esac
  check "the info link names its copy brought" $?
  file_has "$copy/.git/info/exclude" "/.env"
  eq "the working-tree link kept names the older workspace" "$OLD/shared/notes.md" "$(readlink "$copy/notes.md")"
  use_copy "$copy"
  no_marker "in the copy"
  OUT="$(python3 -I -c '
import json, sys
done = json.load(open(sys.argv[1]))["links_done"]
for key in ("projects/billing-api/.git/hooks.disabled-by-import", "projects/billing-api/.git/info",
            "projects/billing-api/notes.md"):
    item = done[key]
    print(key, item["was"], item["now"], item["how"])
' "$W/custom/migrations/import-$TODAY.json" 2>&1)"
  has "projects/billing-api/.git/info ../../../shared/git-info"
  has "projects/billing-api/notes.md $OLD/shared/notes.md $OLD/shared/notes.md kept as it was (L-"
  file_has "$pending" "  - \`projects/billing-api/.git/hooks.disabled-by-import\`: \`$OLD/shared/git-hooks\` to \`$links/"
  file_has "$pending" "  - \`projects/billing-api/notes.md\`: \`$OLD/shared/notes.md\` to \`$OLD/shared/notes.md\`, kept as it was"
  value_only_in "projects/billing-api/.env"
  [ -x "$OLD/shared/git-hooks/pre-commit" ] && [ -x "$OLD/shared/git-hooks/post-checkout" ]
  check "the hooks of the older workspace still in place" $?
  eq "its info/exclude untouched" "# the older workspace exclude" "$(cat "$OLD/shared/git-info/exclude")"
  eq "older workspace byte for byte as it was" "$before" "$(snapshot)"
}

# BR-8d: a submodule's git folder (.git/modules/<name>) has its hooks and command settings disabled like the top one,
# named before apply and in the pending-work request.
test_br8d_a_submodule_runs_nothing_in_the_copy() {
  workspace
  small_older
  local acme="$OLD/projects/acme" copy="$W/projects/acme" before
  repo_at "$REMOTES/lib"
  repo_at "$acme"
  git -C "$acme" -c protocol.file.allow=always submodule add -q "$REMOTES/lib" lib >/dev/null 2>&1
  git -C "$acme" commit -q -m "lib as a submodule"
  marker_hook "$acme/.git/modules/lib/hooks" post-checkout
  marker_hook "$acme/.git/modules/lib/hooks" pre-commit
  git config --file "$acme/.git/modules/lib/config" alias.mark "!echo alias >>$MARKER"
  before="$(snapshot)"
  imp scan "$OLD"
  rc_is 0
  imp plan
  rc_is 0
  file_has "$W/custom/migrations/import-$TODAY.md" "\`modules/lib/hooks/post-checkout\`"
  imp apply --yes
  rc_is 0
  no_marker "at scan, plan or apply"
  [ -f "$copy/.git/modules/lib/hooks.disabled-by-import/pre-commit" ]; check "the submodule's hooks moved aside" $?
  eq "its alias moved aside" "" "$(git config --file "$copy/.git/modules/lib/config" --get alias.mark)"
  eq "the submodule works in the copy" "$(git -C "$acme/lib" rev-parse HEAD)" "$(git -C "$copy/lib" rev-parse HEAD)"
  use_copy "$copy/lib"
  git -C "$copy/lib" mark >/dev/null 2>&1
  use_copy "$copy"
  no_marker "in the copy"
  file_has "$W/custom/requests/to-do/$TODAY-acme-pending-work.md" "\`modules/lib/hooks/post-checkout\`"
  eq "older workspace unchanged" "$before" "$(snapshot)"
}

# W-7, W-3, W-5, W-4, BR-8d, BR-11: a folder taken as a project is the project, whole: the cloned repository inside
# it, a worktree of a project, a --separate-git-dir repository and a bare repository come with it, none asked or
# copied on its own, none committed in its repository; each git folder is disarmed (the separate one, outside the
# folder, comes in as its own .git), the nested repository's untracked .env goes to its own exclude, and its remote,
# a local path, is kept and named after apply; nothing of the older workspace runs or changes.
test_w7_a_folder_taken_as_a_project_brings_what_it_holds() {
  workspace
  small_older
  local apps="$OLD/apps" api="$OLD/projects/billing-api" copy="$W/projects/apps" before
  repo_at "$api"
  mkdir -p "$apps"
  printf 'print("run")\n' >"$apps/run.py"
  repo_at "$REMOTES/lib"
  git clone -q "$REMOTES/lib" "$apps/lib"
  marker_hook "$apps/lib/.git/hooks" post-checkout
  printf 'LIB_TOKEN=x\n' >"$apps/lib/.env"
  git -C "$api" worktree add -q -b feat/apps "$apps/wt"
  printf 'draft\n' >"$apps/wt/draft.txt"
  mkdir -p "$OLD/.store"
  git init -q -b main --separate-git-dir "$OLD/.store/vendor-sdk.git" "$apps/vendor-sdk"
  commit_in "$apps/vendor-sdk" sdk.py 'print("sdk")'
  marker_hook "$OLD/.store/vendor-sdk.git/hooks" pre-commit
  marker_hook "$OLD/.store/vendor-sdk.git/hooks" post-checkout
  git init -q --bare "$apps/store/acme.git"
  marker_hook "$apps/store/acme.git/hooks" pre-push
  git config --file "$apps/store/acme.git/config" core.fsmonitor "$apps/store/acme.git/hooks/pre-push"
  before="$(snapshot)"
  imp scan "$OLD"
  rc_is 0
  imp answer --kind poc
  imp answer --kind tool
  imp answer --kind project "$(qid C apps)" "$(qid C apps/lib)"
  rc_is 0
  imp questions --json
  hasnt "apps/lib"
  imp plan
  rc_is 0
  accounted
  plan="$W/custom/migrations/import-$TODAY.md"
  file_has "$plan" "| \`apps/lib/\` | brought (with its folder) | a repository inside \`apps\`, which comes whole with it"
  file_has "$plan" "what it holds comes whole with it, never asked or copied on its own"
  imp apply --yes
  rc_is 0
  has "a remote that is a local path, kept as it is: projects/apps/lib: origin $REMOTES/lib"
  no_marker "at scan, plan or apply"
  [ -f "$copy/run.py" ]; check "the folder's own file" $?
  [ -f "$copy/lib/README.md" ] && [ -d "$copy/lib/.git" ]; check "the repository inside it came with it" $?
  [ ! -e "$W/projects/lib" ]; check "never copied on its own" $?
  [ -f "$copy/lib/.git/hooks.disabled-by-import/post-checkout" ]; check "its hook moved aside" $?
  file_has "$copy/lib/.git/info/exclude" "/.env"
  [ -f "$copy/wt/draft.txt" ] && [ -f "$copy/wt/.git.disabled-by-import" ]; check "the worktree inside it came with it, its .git set aside" $?
  [ -f "$W/projects/.imported/billing-api/wt/draft.txt" ]; check "and as a worktree of its project" $?
  eq "that one points at the copy" "$W/projects/billing-api/.git" \
    "$(cd "$W/projects/.imported/billing-api/wt" && git rev-parse --path-format=absolute --git-common-dir)"
  [ -d "$copy/vendor-sdk/.git" ]; check "the separate git folder made its own .git" $?
  [ -f "$copy/vendor-sdk/.git.disabled-by-import" ]; check "its .git file kept aside" $?
  [ -f "$copy/vendor-sdk/.git/hooks.disabled-by-import/pre-commit" ]; check "its hooks moved aside" $?
  eq "its history" "$(git -C "$apps/vendor-sdk" rev-parse HEAD)" "$(git -C "$copy/vendor-sdk" rev-parse HEAD)"
  eq "its working tree is its folder" "$copy/vendor-sdk" "$(git -C "$copy/vendor-sdk" rev-parse --show-toplevel)"
  [ -f "$copy/store/acme.git/hooks.disabled-by-import/pre-push" ]; check "the bare repository's hooks moved aside" $?
  eq "its fsmonitor moved aside" "" "$(git config --file "$copy/store/acme.git/config" --get core.fsmonitor)"
  eq "nothing inside committed in its repository" "" "$(git -C "$copy" ls-files lib wt vendor-sdk store)"
  eq "and its status clean" "" "$(git -C "$copy" status --porcelain)"
  printf 'x\n' >"$copy/vendor-sdk/README.md"
  use_copy "$copy/vendor-sdk"
  printf 'x\n' >"$copy/README.md"
  use_copy "$copy"
  use_copy "$copy/lib"
  git -C "$copy/store/acme.git" status >/dev/null 2>&1
  printf 'x\n' >"$W/projects/.imported/billing-api/wt/README.md"
  use_copy "$W/projects/.imported/billing-api/wt"
  no_marker "in the copies"
  file_has "$W/custom/requests/to-do/$TODAY-apps-pending-work.md" "vendor-sdk/.git"
  eq "older workspace unchanged" "$before" "$(snapshot)"
}

run_tests "$@"
