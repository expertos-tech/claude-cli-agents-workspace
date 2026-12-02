#!/usr/bin/env bash
# Scenarios of scripts/workspace-import.py for the git folders a copy must contain (BR-8d, BR-11): links in a git
# folder, a .git that is a link, a submodule, a --separate-git-dir, repositories and worktrees inside a folder taken
# as a project; end to end with real git and no model, on a small older workspace with no repository of its own. In
# each, git is used in the copies afterwards (status, commit, checkout) and nothing of the older workspace may run (a
# marker file its hooks and settings write) nor change (its fingerprint). The helpers: lib.sh.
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

# BR-8d: links in a git folder (its hooks, its config) are copied as files, never as links, then disabled as usual;
# the plan names them before apply; an untracked, not ignored .env of a repository copied whole ends in its exclude.
test_br8d_linked_hooks_and_config_are_copied_as_files_and_disabled() {
  workspace
  small_older
  local api="$OLD/projects/billing-api" ledger="$OLD/projects/ledger" before plan pending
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
  git config --file "$OLD/shared/config/ledger.config" core.hooksPath "$OLD/shared/git-hooks"
  git config --file "$OLD/shared/config/ledger.config" core.fsmonitor "$OLD/shared/git-hooks/pre-commit"
  before="$(fingerprint "$OLD")"
  imp scan "$OLD"
  rc_is 0
  imp plan
  rc_is 0
  plan="$W/custom/migrations/import-$TODAY.md"
  file_has "$plan" "Links of its git folder, copied as the files and folders they name"
  file_has "$plan" "\`.git/hooks\`"
  file_has "$plan" "\`.git/config\`"
  file_has "$plan" "the settings \`core.fsmonitor\`, \`core.hookspath\`"
  imp apply --yes
  rc_is 0
  no_marker "at scan, plan or apply"
  [ -d "$W/projects/billing-api/.git/hooks.disabled-by-import" ] && [ ! -L "$W/projects/billing-api/.git/hooks.disabled-by-import" ]
  check "the linked hooks copied as a folder, moved aside" $?
  [ -f "$W/projects/billing-api/.git/hooks.disabled-by-import/post-checkout" ]; check "its hook kept aside" $?
  [ ! -e "$W/projects/billing-api/.git/hooks" ]; check "no hooks folder left" $?
  [ -f "$W/projects/ledger/.git/config" ] && [ ! -L "$W/projects/ledger/.git/config" ]
  check "the linked config copied as a file" $?
  eq "its hooks path moved aside" "" "$(git config --file "$W/projects/ledger/.git/config" --get core.hooksPath)"
  [ -n "$(git config --file "$W/projects/ledger/.git/config.disabled-by-import" --get core.fsmonitor)" ]
  check "its fsmonitor kept aside" $?
  eq "no link left in the copies' git folders" "" "$(find "$W/projects" -path '*/.git*' -type l)"
  file_has "$W/projects/billing-api/.git/info/exclude" "/.env"
  eq "the untracked .env out of git status" "" "$(git -C "$W/projects/billing-api" status --porcelain --untracked-files=all | grep -F .env)"
  use_copy "$W/projects/billing-api"
  use_copy "$W/projects/ledger"
  no_marker "in the copies"
  pending="$W/custom/requests/$TODAY-billing-api-pending-work.md"
  file_has "$pending" "the links \`.git/hooks\` of its git folder, copied as the files and folders they named"
  file_has "$pending" "listed in its \`.git/info/exclude\`: \`.env\`"
  value_only_in "projects/billing-api/.env"
  eq "older workspace unchanged" "$before" "$(fingerprint "$OLD")"
}

# BR-8d, BR-11: a .git that is a link (here into the older workspace) is a repository for the scan, never an
# ordinary folder; taken as a project it is copied with its git folder as real files: no git command reaches the
# older workspace through it (its HEAD, refs and config unchanged), and its hooks are disabled.
test_br11_a_git_link_is_a_repository_copied_as_files_and_never_written_through() {
  workspace
  small_older
  local store="$OLD/store/acme-web.git" app="$OLD/apps/acme-web" copy="$W/projects/acme-web" before head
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
  imp plan
  rc_is 0
  file_has "$W/custom/migrations/import-$TODAY.md" "\`.git\`"
  imp apply --yes
  rc_is 0
  no_marker "at scan, plan or apply"
  [ -d "$copy/.git" ] && [ ! -L "$copy/.git" ]; check "the .git copied as a folder" $?
  eq "its history" "$(git -C "$app" rev-parse HEAD)" "$(git -C "$copy" rev-parse HEAD)"
  [ -f "$copy/.git/hooks.disabled-by-import/post-checkout" ]; check "its hooks moved aside" $?
  git -C "$copy" symbolic-ref HEAD refs/heads/probe >/dev/null 2>&1
  use_copy "$copy"
  no_marker "in the copy"
  eq "the HEAD of the older workspace's git folder" "$head" "$(cat "$store/HEAD")"
  eq "older workspace unchanged" "$before" "$(snapshot)"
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
  file_has "$W/custom/requests/$TODAY-acme-pending-work.md" "\`modules/lib/hooks/post-checkout\`"
  eq "older workspace unchanged" "$before" "$(snapshot)"
}

# Point 3 of the review, BR-8d, BR-11: a folder taken as a project that holds a cloned repository, a worktree of a
# project and a --separate-git-dir repository: the repository and the worktree are copied once each, by their own
# steps, hardened; the separate git folder (outside the folder) comes in as the copy's own .git, disabled; nothing is
# lost and nothing of the older workspace runs or changes.
test_br8d_a_folder_taken_as_a_project_holds_repositories_and_worktrees() {
  workspace
  small_older
  local apps="$OLD/apps" api="$OLD/projects/billing-api" before
  repo_at "$api"
  mkdir -p "$apps"
  printf 'print("run")\n' >"$apps/run.py"
  repo_at "$REMOTES/lib"
  git clone -q "$REMOTES/lib" "$apps/lib"
  marker_hook "$apps/lib/.git/hooks" post-checkout
  git -C "$api" worktree add -q -b feat/apps "$apps/wt"
  printf 'draft\n' >"$apps/wt/draft.txt"
  mkdir -p "$OLD/.store"
  git init -q -b main --separate-git-dir "$OLD/.store/vendor-sdk.git" "$apps/vendor-sdk"
  commit_in "$apps/vendor-sdk" sdk.py 'print("sdk")'
  marker_hook "$OLD/.store/vendor-sdk.git/hooks" pre-commit
  marker_hook "$OLD/.store/vendor-sdk.git/hooks" post-checkout
  before="$(snapshot)"
  imp scan "$OLD"
  rc_is 0
  imp answer --kind poc
  imp answer --kind tool
  imp answer --kind project "$(qid C apps)" "$(qid C apps/lib)"
  rc_is 0
  imp answer "$(qid P apps/lib)" lib
  rc_is 0
  imp plan
  rc_is 0
  accounted
  file_has "$W/custom/migrations/import-$TODAY.md" "copied with \`apps\`"
  imp apply --yes
  rc_is 0
  no_marker "at scan, plan or apply"
  [ -f "$W/projects/apps/run.py" ]; check "the folder's own file" $?
  [ ! -e "$W/projects/apps/lib" ]; check "the repository inside it not copied with it" $?
  [ ! -e "$W/projects/apps/wt" ]; check "the worktree inside it not copied with it" $?
  [ -f "$W/projects/lib/README.md" ]; check "the repository copied by its own step" $?
  [ -f "$W/projects/lib/.git/hooks.disabled-by-import/post-checkout" ]; check "its hook moved aside" $?
  [ -f "$W/projects/.imported/billing-api/wt/draft.txt" ]; check "the worktree copied by its own step" $?
  eq "the worktree points at the copy" "$W/projects/billing-api/.git" \
    "$(cd "$W/projects/.imported/billing-api/wt" && git rev-parse --path-format=absolute --git-common-dir)"
  [ -d "$W/projects/apps/vendor-sdk/.git" ]; check "the separate git folder made its own .git" $?
  [ -f "$W/projects/apps/vendor-sdk/.git.disabled-by-import" ]; check "its .git file kept aside" $?
  [ -f "$W/projects/apps/vendor-sdk/.git/hooks.disabled-by-import/pre-commit" ]; check "its hooks moved aside" $?
  eq "its history" "$(git -C "$apps/vendor-sdk" rev-parse HEAD)" "$(git -C "$W/projects/apps/vendor-sdk" rev-parse HEAD)"
  eq "its working tree is its folder" "$W/projects/apps/vendor-sdk" "$(git -C "$W/projects/apps/vendor-sdk" rev-parse --show-toplevel)"
  printf 'x\n' >"$W/projects/apps/vendor-sdk/README.md"
  use_copy "$W/projects/apps/vendor-sdk"
  printf 'x\n' >"$W/projects/apps/README.md"
  use_copy "$W/projects/apps"
  use_copy "$W/projects/lib"
  printf 'x\n' >"$W/projects/.imported/billing-api/wt/README.md"
  use_copy "$W/projects/.imported/billing-api/wt"
  no_marker "in the copies"
  file_has "$W/custom/requests/$TODAY-apps-pending-work.md" "vendor-sdk/.git"
  eq "older workspace unchanged" "$before" "$(snapshot)"
}

run_tests "$@"
