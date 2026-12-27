#!/usr/bin/env bash
# Tests of aiwp update and rollback on one workspace: what is swapped, the backups, the default pilot mode, a crash
# halfway. The shared fixture and helpers: ../aiwp/lib.sh (fully offline).
# Run: bash scripts/tests/aiwp-update/test-aiwp-update.sh [--only <test_name>]
# shellcheck disable=SC2319  # check reads the status of the test right before it, on purpose
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/tests/aiwp/lib.sh
. "$HERE/../aiwp/lib.sh"

# --- update

test_update_swaps_only_what_changed() {
  fixture
  setup_ws || return
  echo mine >"$WS/custom/mine.txt"
  echo mine >"$WS/projects/mine.txt"
  echo mine >"$WS/tmp/mine.txt"
  echo mine >"$WS/logs/mine.txt"
  local keep_before agents_before custom_before
  keep_before="$(inode_mtime "$WS/docs/keep.md")"
  agents_before="$(inode_mtime "$WS/AGENTS.md")"
  custom_before="$(inode_mtime "$WS/custom/mine.txt")"
  sleep 1
  publish_v2
  run_aiwp_in "$WS" update --all
  rc_is 0
  has "update: 0.1.0 -> 0.2.0"
  has "Second release of the fixture"
  hasnt "First release of the fixture"
  has "updated: 0.1.0 -> 0.2.0 (4 changed, 3 added, 2 removed)"
  [ "$(inode_mtime "$WS/docs/keep.md")" = "$keep_before" ]; check "unchanged file keeps inode and mtime" $?
  [ "$(inode_mtime "$WS/AGENTS.md")" = "$agents_before" ]; check "unchanged AGENTS.md untouched" $?
  [ "$(inode_mtime "$WS/custom/mine.txt")" = "$custom_before" ]; check "custom untouched" $?
  content_is "$WS/projects/mine.txt" mine
  content_is "$WS/tmp/mine.txt" mine
  content_is "$WS/logs/mine.txt" mine
  content_is "$WS/docs/change.md" "change v2"
  mode_is "$WS/docs/change.md" 444
  content_is "$WS/docs/new.md" "new in v0.2.0"
  mode_is "$WS/docs/new.md" 444
  mode_is "$WS/scripts/new-tool.sh" 555
  absent "$WS/docs/old.md"
  absent "$WS/docs/gone"
  mode_is "$WS/docs" 555
  mode_is "$WS" 555
  absent "$WS/.aiwp/journal"
  [ -z "$(find "$WS" -name '.aiwp-tmp.*')" ]; check "no temp file left" $?
  [ "$(manifest_field version)" = 0.2.0 ]; check "manifest at 0.2.0" $?
  [ "$(manifest_field tag)" = v0.2.0 ]; check "manifest tag v0.2.0" $?
  content_is "$WS/.aiwp/backup/0.1.0/files/docs/change.md" "change v1"
  present "$WS/.aiwp/backup/0.1.0/files/docs/old.md"
  absent "$WS/.aiwp/backup/0.1.0/files/docs/keep.md"
  absent "$WS/README.md.orig"
  absent "$WS/maintainers"
  run_aiwp_in "$WS" repair
  rc_is 0
  has "nothing to repair"
  run_aiwp_in "$WS" update --all
  rc_is 0
  has "up to date: 0.2.0"
}

# my-dockers BR-1, AC-1 (my-dockers-folder BR-1): every update gives custom/ its my-dockers/ folder when missing, never overwrites a README the
# person has, and adds the ignore line of a stack's data to custom/.gitignore only when missing; nothing committed.
test_update_gives_custom_my_dockers_and_keeps_an_own_readme() {
  fixture
  setup_ws || return
  # An older layer: its own README in my-dockers/, and a .gitignore without the line, both committed.
  printf 'mine\n' >"$WS/custom/my-dockers/README.md"
  grep -vxF 'my-dockers/*/data/' "$WS/custom/.gitignore" | grep -v 'my-dockers/' >"$T/gitignore"
  cat "$T/gitignore" >"$WS/custom/.gitignore"
  fx_commit "$WS/custom" "older layer"
  local readme_before commits
  readme_before="$(inode_mtime "$WS/custom/my-dockers/README.md")"
  commits="$(git -C "$WS/custom" rev-list --count HEAD)"
  sleep 1
  publish_v2
  run_aiwp_in "$WS" update --all
  rc_is 0
  has "updated: 0.1.0 -> 0.2.0"
  has "custom/.gitignore: my-dockers/*/data/ added (not committed"
  hasnt "custom/my-dockers/README.md:"
  content_is "$WS/custom/my-dockers/README.md" mine
  [ "$(inode_mtime "$WS/custom/my-dockers/README.md")" = "$readme_before" ]; check "the own README untouched" $?
  [ "$(grep -cxF 'my-dockers/*/data/' "$WS/custom/.gitignore")" = 1 ]; check "the ignore line added once" $?
  [ "$(git -C "$WS/custom" rev-list --count HEAD)" = "$commits" ]; check "nothing committed in custom/" $?
  [ "$(git -C "$WS/custom" status --porcelain)" = " M .gitignore" ]; check "only .gitignore left changed" $?
  # Up to date, with the folder gone: it comes back; the line is not added twice.
  rm -rf "$WS/custom/my-dockers"
  run_aiwp_in "$WS" update --all
  rc_is 0
  has "up to date: 0.2.0"
  hasnt "custom/.gitignore: my-dockers"
  has "custom/my-dockers/README.md: the home of your general containers (not committed"
  grep -q '^# My Dockers$' "$WS/custom/my-dockers/README.md"; check "the README written again" $?
  [ "$(grep -cxF 'my-dockers/*/data/' "$WS/custom/.gitignore")" = 1 ]; check "still one ignore line" $?
  # A my-dockers that is a file, not a folder: a warning, the update still ends well, the file untouched.
  rm -rf "$WS/custom/my-dockers"
  printf 'a file\n' >"$WS/custom/my-dockers"
  run_aiwp_in "$WS" update --all
  rc_is 0
  has "warning: custom/my-dockers exists and is not a folder"
  content_is "$WS/custom/my-dockers" "a file"
}

# my-dockers-folder AC-3, BR-2: a custom/ holding the old my-docker/postgres/: the update writes nothing of the stacks'
# home (no custom/my-dockers/, .gitignore unchanged) and prints one attention: line naming aiwp docker-fix.
test_update_with_the_old_folder_writes_no_second_one() {
  fixture
  setup_ws || return
  rm -rf "$WS/custom/my-dockers"
  mkdir -p "$WS/custom/my-docker/postgres"
  printf 'name: my-docker-postgres\n' >"$WS/custom/my-docker/postgres/compose.yaml"
  grep -vxF 'my-dockers/*/data/' "$WS/custom/.gitignore" | grep -v 'my-dockers/' >"$T/gitignore"
  cat "$T/gitignore" >"$WS/custom/.gitignore"
  fx_commit "$WS/custom" "older layer"
  local before
  before="$(cat "$WS/custom/.gitignore")"
  publish_v2
  run_aiwp_in "$WS" update --all
  rc_is 0
  has "updated: 0.1.0 -> 0.2.0"
  has "attention: custom/my-docker/ is the old home of your general containers: run aiwp docker-fix"
  [ "$(printf '%s\n' "$OUT" | grep -c 'aiwp docker-fix')" = 1 ]; check "one attention: line" $?
  absent "$WS/custom/my-dockers"
  [ "$(cat "$WS/custom/.gitignore")" = "$before" ]; check "custom/.gitignore unchanged" $?
  [ -z "$(git -C "$WS/custom" status --porcelain)" ]; check "nothing changed in custom/" $?
}

# git-flow O-2: aiwp update never moves to a release candidate: with only a candidate newer, nothing changes; with a
# release and a newer candidate, it takes the release.
test_update_never_takes_a_release_candidate() {
  fixture
  setup_ws || return
  publish_rc v0.2.0-rc.1
  run_aiwp_in "$WS" update --all
  rc_is 0
  hasnt "rc.1"
  [ "$(version_of "$WS")" = 0.1.0 ]; check "still 0.1.0 with only a candidate newer" $?
  [ "$(data_tag)" = v0.1.0 ]; check "the data folder stays on the release" $?
  publish_v2
  publish_rc v0.3.0-rc.1
  run_aiwp_in "$WS" update --all
  rc_is 0
  has "update: 0.1.0 -> 0.2.0"
  hasnt "0.3.0"
  [ "$(version_of "$WS")" = 0.2.0 ]; check "the release, never the candidate" $?
}

test_update_keeps_the_last_three_backups() {
  fixture
  setup_ws || return
  local v
  chmod u+w "$WS/.aiwp"
  for v in 0.0.1 0.0.2 0.0.3; do
    mkdir -p "$WS/.aiwp/backup/$v/files"
    touch -t "20260101000${v##*.}" "$WS/.aiwp/backup/$v"
  done
  publish_v2
  run_aiwp_in "$WS" update --all
  rc_is 0
  [ "$(find "$WS/.aiwp/backup" -mindepth 1 -maxdepth 1 | wc -l | tr -d ' ')" = 3 ]; check "three backups kept" $?
  present "$WS/.aiwp/backup/0.1.0"
  absent "$WS/.aiwp/backup/0.0.1"
}

# --- update: the default pilot mode of a workspace from before /pilot assisted (v0.1.0 has no rules/assisted.md)

# Writes a week file of the prompt log of workspace $1 with one record ($2 = empty: a data block with no record).
prompt_log_week() {
  local records='[{"session": "s-1", "timestamp": "2026-11-16T10:00:00Z", "project": "workspace", "text": "hi"}]'
  [ "${2:-}" != empty ] || records='[]'
  mkdir -p "$1/logs/prompts/workspace"
  printf '# workspace · week 2026-W47\n\n<!-- prompt-log-data\n{"format": 1, "records": %s}\n-->\n' "$records" \
    >"$1/logs/prompts/workspace/2026-W47.md"
}

# Publishes v0.3.0 on the test's remote, after v0.2.0: a later release that still has rules/assisted.md.
publish_v3() {
  local src="$T/src3"
  rm -rf "$src"
  git clone -q "$T/remote.git" "$src" && git -C "$src" checkout -q main || return 1
  printf '0.3.0\n' >"$src/workspace/VERSION"
  printf '# Changelog\n\n## [0.3.0] - 2026-11-25\n\n- Third release of the fixture.\n' >"$src/workspace/CHANGELOG.md"
  fx_commit "$src" "release 0.3.0"
  git -C "$src" tag v0.3.0
  git -C "$src" push -q origin main v0.3.0
}

test_update_from_before_assisted_keeps_auto_when_there_is_history() {
  fixture
  setup_ws || return
  second_ws
  local ws3="$T/ws3" ws4="$T/ws4" ws5="$T/ws5"
  run_aiwp_in "$T" new "$ws3"
  run_aiwp_in "$T" new "$ws4"
  run_aiwp_in "$T" new "$ws5"
  # WS: a prompt log with a record. WS2: a project. ws3: no history (a README.md in projects/, a week file with no
  # record, other files in logs/). ws4: history and a default already chosen. ws5: a project and a link at the file.
  prompt_log_week "$WS"
  mkdir -p "$WS2/projects/billing-api"
  echo "mine" >"$ws3/projects/README.md"
  prompt_log_week "$ws3" empty
  echo "mine" >"$ws3/logs/mine.txt"
  mkdir -p "$ws4/projects/billing-api"
  printf 'assisted\n' >"$ws4/.claude/pilot-mode"
  local ws4_before
  ws4_before="$(inode_mtime "$ws4/.claude/pilot-mode")"
  mkdir -p "$ws5/projects/billing-api"
  ln -s "$T/elsewhere" "$ws5/.claude/pilot-mode"
  absent "$WS/.claude/pilot-mode"
  sleep 1
  publish_v2
  run_aiwp_in "$WS" update --all
  rc_is 0
  [ "$(version_of "$WS")" = 0.2.0 ] && [ "$(version_of "$ws3")" = 0.2.0 ]; check "updated to 0.2.0" $?
  content_is "$WS/.claude/pilot-mode" auto
  content_is "$WS2/.claude/pilot-mode" auto
  has "pilot mode: auto kept as the default of this workspace (it has history)"
  absent "$ws3/.claude/pilot-mode"
  content_is "$ws4/.claude/pilot-mode" assisted
  [ "$(inode_mtime "$ws4/.claude/pilot-mode")" = "$ws4_before" ]; check "an existing default is never rewritten" $?
  [ -L "$ws5/.claude/pilot-mode" ]; check "a link at the file is left alone" $?
  absent "$T/elsewhere"
  # It survives repair, the opening (setup-claude.sh) and a second update.
  run_aiwp_in "$WS" repair
  rc_is 0
  run_aiwp_in "$WS"
  rc_is 0
  content_is "$WS/.claude/pilot-mode" auto
  # ws3 had no history at the update, so it was in assisted at 0.2.0: the rollback writes that default, and the update
  # after it, with history by then, keeps it.
  run_aiwp_in "$ws3" rollback
  rc_is 0
  has "pilot mode: assisted kept as the default of this workspace"
  content_is "$ws3/.claude/pilot-mode" assisted
  mkdir -p "$ws3/projects/billing-api"
  run_aiwp_in "$ws3" update "$ws3"
  rc_is 0
  [ "$(version_of "$ws3")" = 0.2.0 ]; check "ws3 updated again" $?
  hasnt "pilot mode: auto kept"
  content_is "$ws3/.claude/pilot-mode" assisted
  run_aiwp_in "$WS" update "$WS"
  rc_is 0
  has "up to date: 0.2.0"
  content_is "$WS/.claude/pilot-mode" auto
}

test_new_workspace_never_gets_the_pilot_default() {
  fixture
  publish_v2
  setup_ws || return
  [ "$(version_of "$WS")" = 0.2.0 ]; check "created at 0.2.0" $?
  absent "$WS/.claude/pilot-mode"
  # History on a workspace that already has the feature: an update at the same version, then to a later one, never
  # writes the default.
  prompt_log_week "$WS"
  mkdir -p "$WS/projects/billing-api"
  run_aiwp_in "$WS" update "$WS"
  rc_is 0
  has "up to date: 0.2.0"
  absent "$WS/.claude/pilot-mode"
  publish_v3 || { check "publish v0.3.0" 1; return; }
  age_cache
  run_aiwp_in "$WS" update "$WS"
  rc_is 0
  [ "$(version_of "$WS")" = 0.3.0 ]; check "updated to 0.3.0" $?
  hasnt "pilot mode:"
  absent "$WS/.claude/pilot-mode"
  # A rollback between two cores that both have rules/assisted.md writes nothing either.
  run_aiwp_in "$WS" rollback
  rc_is 0
  has "rolled back: 0.3.0 -> 0.2.0"
  hasnt "pilot mode:"
  absent "$WS/.claude/pilot-mode"
}

# A workspace in assisted with no .claude/pilot-mode (no history at its update to 0.2.0, as a new one), used at 0.2.0,
# then rolled back below /pilot assisted: the rollback writes assisted, so the next update keeps the person's default
# instead of taking the workspace for one from before the feature. A default chosen, a link there and a .claude/ that
# cannot be written are left as they are.
test_rollback_below_assisted_keeps_the_default_for_the_next_update() {
  fixture
  setup_ws || return
  second_ws
  local ws3="$T/ws3" ws4="$T/ws4" ws2_before
  run_aiwp_in "$T" new "$ws3"
  run_aiwp_in "$T" new "$ws4"
  publish_v2
  run_aiwp_in "$T" update --all
  rc_is 0
  hasnt "pilot mode:"
  absent "$WS/.claude/pilot-mode"
  # The history comes at 0.2.0, in assisted. WS2 chose auto; ws3 has a link at the file; ws4 a .claude/ read-only.
  prompt_log_week "$WS"
  mkdir -p "$WS/projects/billing-api" "$ws3/projects/billing-api" "$ws4/projects/billing-api"
  printf 'auto\n' >"$WS2/.claude/pilot-mode"
  ws2_before="$(inode_mtime "$WS2/.claude/pilot-mode")"
  ln -s "$T/elsewhere" "$ws3/.claude/pilot-mode"
  chmod 555 "$ws4/.claude"
  sleep 1
  run_aiwp_in "$WS" rollback
  rc_is 0
  has "rolled back: 0.2.0 -> 0.1.0"
  has "pilot mode: assisted kept as the default of this workspace, for the next update; /pilot auto changes it"
  content_is "$WS/.claude/pilot-mode" assisted
  mode_is "$WS/.claude/pilot-mode" 644
  [ -z "$(find "$WS/.claude" -name '.pilot-mode.*')" ]; check "no temporary file left" $?
  run_aiwp_in "$WS2" rollback
  rc_is 0
  hasnt "pilot mode:"
  content_is "$WS2/.claude/pilot-mode" auto
  [ "$(inode_mtime "$WS2/.claude/pilot-mode")" = "$ws2_before" ]; check "a chosen default is never rewritten" $?
  run_aiwp_in "$ws3" rollback
  rc_is 0
  hasnt "pilot mode:"
  [ -L "$ws3/.claude/pilot-mode" ]; check "a link at the file is left alone" $?
  absent "$T/elsewhere"
  run_aiwp_in "$ws4" rollback
  chmod 755 "$ws4/.claude"
  rc_is 0
  has "rolled back: 0.2.0 -> 0.1.0"
  has "warning: could not write .claude/pilot-mode; the next aiwp update may set the default pilot mode to auto"
  absent "$ws4/.claude/pilot-mode"
  # The next update, from a core with no rules/assisted.md and with history: the default stays the person's.
  run_aiwp_in "$T" update "$WS"
  rc_is 0
  has "updated: 0.1.0 -> 0.2.0"
  hasnt "pilot mode: auto kept"
  content_is "$WS/.claude/pilot-mode" assisted
}

# --- update: the custom layer follows the renamed core agents (implementer -> developer, test-engineer -> qa)

# Publishes release $1 on the test's remote, after main, with the real scripts/rules-config.py and rules/manifest.json
# and the core agents named by the remaining arguments (only those).
publish_agents() {
  local version="$1" src="$T/src-$1" name
  shift
  rm -rf "$src"
  git clone -q "$T/remote.git" "$src" && git -C "$src" checkout -q main || return 1
  rm -rf "$src/workspace/rules/agents"
  for name in "$@"; do fx_write "$src" "workspace/rules/agents/$name.md" "---
name: $name
---"; done
  cp "$HERE/../../rules-config.py" "$src/workspace/scripts/rules-config.py"
  cp "$HERE/../../../rules/manifest.json" "$src/workspace/rules/manifest.json"
  printf '%s\n' "$version" >"$src/workspace/VERSION"
  printf '# Changelog\n\n## [%s] - 2026-12-02\n\n- Agents: %s.\n' "$version" "$*" >"$src/workspace/CHANGELOG.md"
  fx_commit "$src" "release $version"
  git -C "$src" tag "v$version"
  git -C "$src" push -q origin main "v$version"
}

# The excludes of core.agents in the workspace's custom/rules-config.json, comma-separated.
agent_excludes() {
  python3 -I -c 'import json, sys; print(",".join(json.load(open(sys.argv[1]))["core"]["agents"]["exclude"]))' \
    "$WS/custom/rules-config.json"
}

test_update_migrates_the_renamed_agents_once_and_never_an_own_file() {
  fixture
  publish_agents 0.1.1 implementer test-engineer reviewer verifier || { check "publish v0.1.1" 1; return; }
  setup_ws || return
  [ "$(version_of "$WS")" = 0.1.1 ]; check "created at 0.1.1, with the old names" $?
  printf '{"core": {"agents": {"exclude": ["test-engineer", "infra-engineer"]}}, "replace": {}}\n' \
    >"$WS/custom/rules-config.json"
  fx_write "$WS/custom" my-rules/agents/qa.md "---
name: qa
---
mine"
  fx_commit "$WS/custom" "own configuration"
  local own_before commits
  own_before="$(inode_mtime "$WS/custom/my-rules/agents/qa.md")"
  commits="$(git -C "$WS/custom" rev-list --count HEAD)"
  publish_agents 0.1.2 developer qa reviewer verifier || { check "publish v0.1.2" 1; return; }
  age_cache
  run_aiwp_in "$WS" update "$WS"
  rc_is 0
  has 'custom/rules-config.json: core.agents.exclude: "test-engineer" -> "qa"'
  has "not committed: review and commit it in custom/"
  has 'warning: custom/my-rules/agents/qa.md has the name of the core agent "qa" now and no longer loads'
  has "updated: 0.1.1 -> 0.1.2"
  [ "$(agent_excludes)" = "qa,infra-engineer" ]; check "qa excluded, the rest kept in order" $?
  python3 -I -c 'import json, sys; sys.exit(json.load(open(sys.argv[1]))["replace"] != {})' "$WS/custom/rules-config.json"
  check "the other fields kept" $?
  absent "$WS/rules/agents/test-engineer.md"
  present "$WS/rules/agents/qa.md"
  [ "$(inode_mtime "$WS/custom/my-rules/agents/qa.md")" = "$own_before" ]; check "the own qa.md untouched" $?
  content_is "$WS/custom/my-rules/agents/qa.md" "---
name: qa
---
mine"
  [ "$(git -C "$WS/custom" rev-list --count HEAD)" = "$commits" ]; check "nothing committed in custom/" $?
  [ "$(git -C "$WS/custom" status --porcelain)" = " M rules-config.json" ]; check "the change left uncommitted" $?
  # A second update (a later release, same names): the migration runs again and changes nothing.
  local config_before
  config_before="$(inode_mtime "$WS/custom/rules-config.json") $(cksum <"$WS/custom/rules-config.json")"
  publish_agents 0.1.3 developer qa reviewer verifier || { check "publish v0.1.3" 1; return; }
  age_cache
  run_aiwp_in "$WS" update "$WS"
  rc_is 0
  has "updated: 0.1.2 -> 0.1.3"
  hasnt '-> "qa"'
  hasnt "not committed"
  has 'custom/my-rules/agents/qa.md has the name of the core agent "qa"'
  [ "$(inode_mtime "$WS/custom/rules-config.json") $(cksum <"$WS/custom/rules-config.json")" = "$config_before" ]
  check "the configuration is the same file after the second update" $?
  [ "$(inode_mtime "$WS/custom/my-rules/agents/qa.md")" = "$own_before" ]; check "the own qa.md still untouched" $?
}

# --- update: what exists nowhere else moves from tmp/ to .work/ (scripts/work-folder.py, request work-folder AC-4)

# Publishes release $1 on the test's remote, after main, with the real scripts/work-folder.py.
publish_work_folder() {
  local version="$1" src="$T/src-$1"
  rm -rf "$src"
  git clone -q "$T/remote.git" "$src" && git -C "$src" checkout -q main || return 1
  cp "$HERE/../../work-folder.py" "$src/workspace/scripts/work-folder.py"
  printf '%s\n' "$version" >"$src/workspace/VERSION"
  printf '# Changelog\n\n## [%s] - 2026-12-06\n\n- The .work/ folder.\n' "$version" >"$src/workspace/CHANGELOG.md"
  fx_commit "$src" "release $version"
  git -C "$src" tag "v$version"
  git -C "$src" push -q origin main "v$version"
}

test_update_moves_the_work_clones_and_worktrees_to_dot_work() {
  fixture
  setup_ws || return
  local project="$WS/projects/billing-api" clone="$WS/tmp/work/2026-12-06-totals/billing-api"
  local wt="$WS/tmp/worktrees/billing-api/feat-x" new_clone="$WS/.work/clones/2026-12-06-totals/billing-api"
  local new_wt="$WS/.work/worktrees/billing-api/feat-x" unpushed
  git init -q -b main "$project" && fx_write "$project" total.txt 1 && fx_commit "$project" first
  git clone -q --local "$project" "$clone" && git -C "$clone" switch -q -c feat/totals
  mkdir -p "$clone/.git/hooks"
  # The $(...) is the hook's, not this script's.
  # shellcheck disable=SC2016
  printf '#!/bin/sh\ntouch "$(git rev-parse --git-dir)/hook-ran"\n' >"$clone/.git/hooks/post-commit"
  chmod +x "$clone/.git/hooks/post-commit"
  # As aiwp-cmds.sh open writes it: absolute, by the file's path, from outside any repository.
  (cd / && git config --file "$clone/.git/config" core.hooksPath "$clone/.git/hooks")
  fx_write "$clone" total.txt 2 && fx_commit "$clone" "never pushed"
  unpushed="$(git -C "$clone" rev-parse HEAD)"
  git -C "$project" worktree add -q -b feat/x "$wt"
  echo draft >"$wt/total.txt"
  echo '# Totals' >"$WS/tmp/request.md"
  publish_work_folder 0.1.1 || { check "publish v0.1.1" 1; return; }
  age_cache
  run_aiwp_in "$WS" update "$WS"
  rc_is 0
  has "updated: 0.1.0 -> 0.1.1"
  has "moved: tmp/work/2026-12-06-totals -> .work/clones/2026-12-06-totals"
  has "moved: tmp/worktrees/billing-api/feat-x -> .work/worktrees/billing-api/feat-x"
  has "moved: tmp/request.md -> .work/request.md"
  hasnt "attention:"
  # tmp/ deleted with nothing lost (the root is read-only: its content, every entry).
  find "$WS/tmp" -mindepth 1 -maxdepth 1 -exec rm -rf {} +
  [ -z "$(ls -A "$WS/tmp")" ]; check "tmp/ emptied" $?
  [ "$(git -C "$new_clone" rev-parse HEAD)" = "$unpushed" ]; check "the commit never pushed is kept" $?
  [ "$(cd / && git config --file "$new_clone/.git/config" core.hooksPath)" = "$new_clone/.git/hooks" ]
  check "the hooks path follows the clone" $?
  fx_write "$new_clone" total.txt 3 && fx_commit "$new_clone" "after the move"
  present "$new_clone/.git/hook-ran"
  git -C "$project" worktree prune
  git -C "$project" worktree list --porcelain | grep -qxF "worktree $new_wt"; check "the worktree is listed" $?
  [ "$(git -C "$new_wt" status --porcelain)" = " M total.txt" ]; check "its uncommitted change is kept" $?
  content_is "$WS/.work/request.md" "# Totals"
  # The next update finds nothing left to move: no line about it.
  publish_work_folder 0.1.2 || { check "publish v0.1.2" 1; return; }
  age_cache
  run_aiwp_in "$WS" update "$WS"
  rc_is 0
  hasnt "moved:"
}

# --- update: the custom layer adopts the git flow without qa (scripts/custom-repos.sh adopt, product-urgent-fixes)

# Publishes release $1 on the test's remote, after main, with the real scripts/custom-repos.sh and its libraries.
publish_adopt() {
  local version="$1" src="$T/src-$1" lib
  rm -rf "$src"
  git clone -q "$T/remote.git" "$src" && git -C "$src" checkout -q main || return 1
  mkdir -p "$src/workspace/scripts/lib"
  cp "$HERE/../../custom-repos.sh" "$HERE/../../type-repo.py" "$src/workspace/scripts/"
  for lib in projects item-history type-legacy type-journal; do
    cp "$HERE/../../lib/$lib.sh" "$src/workspace/scripts/lib/$lib.sh"
  done
  printf '%s\n' "$version" >"$src/workspace/VERSION"
  printf '# Changelog\n\n## [%s] - 2026-12-08\n\n- The flow without qa in custom/.\n' "$version" >"$src/workspace/CHANGELOG.md"
  fx_commit "$src" "release $version"
  git -C "$src" tag "v$version"
  git -C "$src" push -q origin main "v$version"
}

# product-urgent-fixes AC-7, BR-6, BR-7: a workspace whose custom/ is only on main (with a remote) and holds a POC of
# its own on main: aiwp update creates developer from main in custom/, pushes it, moves its checkout to developer and
# makes the read-only copy of main in .work/custom-main/; the POC lands in the repository of the POCs
# (pocs-tools-type-repos BR-6), its .git kept and named with the command that removes it; main never moves; the next
# update finds nothing to adopt and says nothing about it.
test_update_adopts_developer_in_custom() {
  fixture
  setup_ws || return
  local c="$WS/custom" poc="$WS/custom/pocs/cache-test" main_c main_p
  # The state before the adoption: custom/ on main only, a remote with main, a POC of its own on main.
  git -C "$c" switch -q main
  git -C "$c" branch -q -D developer
  printf '/pocs/cache-test/\n' >>"$c/.gitignore"
  fx_commit "$c" "chore: the POC of its own"
  git init -q --bare -b main "$T/custom-remote.git"
  git -C "$c" remote add origin "$T/custom-remote.git"
  git -C "$c" push -q origin main
  git init -q -b main "$poc"
  fx_write "$poc" README.md "# cache-test"
  fx_commit "$poc" "feat: cache-test"
  main_c="$(git -C "$c" rev-parse main)"
  main_p="$(git -C "$poc" rev-parse main)"
  publish_adopt 0.1.1 || { check "publish v0.1.1" 1; return; }
  age_cache
  run_aiwp_in "$WS" update "$WS"
  rc_is 0
  has "updated: 0.1.0 -> 0.1.1"
  has "developer: custom, created from main"
  has "pushed: custom developer"
  has "custom/: the checkout is on developer now (it was on main)"
  has "made: custom/pocs, one repository on main with 1 commit(s) holding cache-test"
  has "kept: custom/pocs/cache-test had a repository of its own, now .work/item-repos/pocs-cache-test.git; when you no longer need it: rm -rf .work/item-repos/pocs-cache-test.git (its map .work/item-repos/pocs-cache-test.map stays, for the requests of that repository)"
  has "copy of main: custom/ at"
  hasnt "warning: the custom layer"
  [ "$(git -C "$c" rev-parse developer^)" = "$main_c" ]; check "developer of custom/: main, then the POCs' commit" $?
  [ "$(git -C "$c" rev-parse main)" = "$main_c" ]; check "main of custom/ did not move" $?
  [ "$(git -C "$c" symbolic-ref -q --short HEAD)" = developer ]; check "the checkout of custom/ on developer" $?
  [ "$(git -C "$T/custom-remote.git" rev-parse -q --verify developer)" = "$main_c" ]; check "developer on the remote" $?
  [ "$(git -C "$c/pocs" rev-parse developer)" = "$(git -C "$c/pocs" rev-parse main)" ]; check "the POCs: developer on main" $?
  [ "$(git -C "$c/pocs" rev-parse main:cache-test)" = "$(git --git-dir="$WS/.work/item-repos/pocs-cache-test.git" rev-parse "$main_p^{tree}")" ]
  check "the POC's tree on main of the POCs" $?
  [ "$(git -C "$c/pocs" symbolic-ref -q --short HEAD)" = developer ]; check "the checkout of the POCs on developer" $?
  content_is "$WS/.work/custom-main/.aiwp-commit" "$main_c"
  present "$WS/.work/custom-main/README.md"
  # The next update (nothing to update, nothing to adopt): no line about the adoption or the POC kept.
  age_cache
  run_aiwp_in "$WS" update "$WS"
  rc_is 0
  hasnt "developer:"
  hasnt "copy of main:"
  hasnt "the checkout is on developer"
  hasnt "made:"
  hasnt "kept:"
  hasnt "warning: the custom layer"
}

# pocs-tools-type-repos AC-4, BR-6: a workspace with a POC tracked by custom/ and a tool that is a repository of its
# own, with commits, the tag v0.1.0 and a remote: aiwp update brings both into the repository of their type with all
# their commits, the tag becomes log-viewer/v0.1.0, the older repository is still there (kept) and the update printed
# the command that removes it; its remote gets nothing (its refs the same after); a second update changes nothing. git
# has no identity here: the commits are made as aiwp.
test_update_brings_pocs_and_tools_into_type_repos_ac4() {
  fixture
  setup_ws || return
  local c="$WS/custom" lv="$WS/custom/tools/log-viewer" kept="$WS/.work/item-repos/tools-log-viewer.git" state remote
  fx_write "$c" pocs/cache-test/README.md "# cache-test"
  fx_commit "$c" "feat: cache-test"
  fx_write "$c" pocs/cache-test/app.py "v2"
  fx_commit "$c" "feat: cache-test v2"
  printf '/tools/log-viewer/\n' >>"$c/.gitignore"
  fx_commit "$c" "chore: the tool of its own"
  git init -q -b main "$lv"
  fx_write "$lv" README.md "# log-viewer"
  fx_commit "$lv" "feat: log-viewer"
  fx_write "$lv" CHANGELOG.md "# Changelog"
  fx_commit "$lv" "docs: log-viewer 0.1.0"
  git -C "$lv" -c user.name=fixture -c user.email= tag -a -m "log-viewer 0.1.0" v0.1.0
  git init -q --bare -b main "$T/log-viewer-remote.git"
  git -C "$lv" remote add origin "$T/log-viewer-remote.git"
  git -C "$lv" push -q origin main --tags
  remote="$(git -C "$T/log-viewer-remote.git" for-each-ref)"
  publish_adopt 0.1.1 || { check "publish v0.1.1" 1; return; }
  age_cache
  run_aiwp_in "$WS" update "$WS"
  rc_is 0
  has "updated: 0.1.0 -> 0.1.1"
  has "made: custom/pocs, one repository on main with 2 commit(s) holding cache-test"
  has "made: custom/tools, one repository on main with 2 commit(s) holding log-viewer"
  has "tags: log-viewer/v0.1.0"
  has "kept: custom/tools/log-viewer had a repository of its own, now .work/item-repos/tools-log-viewer.git (its remote $T/log-viewer-remote.git stays); when you no longer need it: rm -rf .work/item-repos/tools-log-viewer.git (its map .work/item-repos/tools-log-viewer.map stays, for the requests of that repository)"
  hasnt "warning: the custom layer"
  [ "$(git -C "$T/log-viewer-remote.git" for-each-ref)" = "$remote" ]; check "the remote of the older repository gets nothing" $?
  [ "$(git -C "$c/pocs" log --format=%s main | tr '\n' '|')" = "feat: cache-test v2|feat: cache-test|" ]
  check "the POC with all its commits" $?
  [ "$(git -C "$c/tools" log --format=%s main -- log-viewer/ | tr '\n' '|')" = "docs: log-viewer 0.1.0|feat: log-viewer|" ]
  check "the tool with all its commits" $?
  [ "$(git -C "$c/tools" rev-parse 'log-viewer/v0.1.0^{commit}:log-viewer')" = "$(git --git-dir="$kept" rev-parse 'v0.1.0^{tree}')" ]
  check "the tag log-viewer/v0.1.0 on the commit of the old v0.1.0" $?
  [ "$(git --git-dir="$kept" log --format=%s main | tr '\n' '|')" = "docs: log-viewer 0.1.0|feat: log-viewer|" ]
  check "the older repository is still there" $?
  [ -z "$(git -C "$c" status --porcelain)" ]; check "custom/ clean" $?
  state="$(git -C "$c" rev-parse HEAD) $(git -C "$c/pocs" for-each-ref) $(git -C "$c/tools" for-each-ref)"
  age_cache
  run_aiwp_in "$WS" update "$WS"
  rc_is 0
  hasnt "made:"
  hasnt "kept:"
  [ "$state" = "$(git -C "$c" rev-parse HEAD) $(git -C "$c/pocs" for-each-ref) $(git -C "$c/tools" for-each-ref)" ]
  check "a second update changes nothing" $?
}

# product-urgent-fixes BR-7: what the adoption cannot do is a warning, never a failed update: custom/ on main with a
# tracked change stays as it is, named with the command, and the next update adopts it once committed; a POC tracked
# by custom/ with custom/.gitignore not committed stays in custom/ (a warning naming the reason), and the next update
# brings it once committed (pocs-tools-type-repos BR-6).
test_update_adoption_failure_is_a_warning() {
  fixture
  setup_ws || return
  local c="$WS/custom"
  git -C "$c" switch -q main
  git -C "$c" branch -q -D developer
  printf 'mine\n' >>"$c/README.md"
  publish_adopt 0.1.1 || { check "publish v0.1.1" 1; return; }
  age_cache
  run_aiwp_in "$WS" update "$WS"
  rc_is 0
  has "updated: 0.1.0 -> 0.1.1"
  has "attention: custom/ has changes not committed on main"
  has "warning: the custom layer is not fully adopted (above: the git flow without qa, or a type not one repository yet); the next aiwp update tries again"
  [ "$(git -C "$c" symbolic-ref -q --short HEAD)" = main ]; check "custom/ left on main" $?
  [ -z "$(git -C "$c" branch --list developer)" ]; check "no developer while the change is there" $?
  [ "$(git -C "$c" status --porcelain -- README.md)" = " M README.md" ]; check "the change kept" $?
  fx_commit "$c" "docs: mine"
  age_cache
  run_aiwp_in "$WS" update "$WS"
  rc_is 0
  has "custom/: the checkout is on developer now"
  hasnt "warning: the custom layer"
  # A POC tracked by custom/, custom/.gitignore not committed: the POCs wait, the update ends well.
  fx_write "$c" pocs/cache-test/README.md "# cache-test"
  fx_commit "$c" "feat: cache-test"
  printf 'mine/\n' >>"$c/.gitignore"
  age_cache
  run_aiwp_in "$WS" update "$WS"
  rc_is 0
  has "stop custom/pocs: custom/.gitignore has changes not committed; commit them first"
  has "attention: custom/pocs is not one repository yet (above): the next aiwp update tries again"
  has "warning: the custom layer is not fully adopted"
  [ ! -e "$c/pocs/.git" ]; check "the POCs still in custom/" $?
  fx_commit "$c" "chore: mine"
  # A staged change of custom/ under pocs/: the POCs wait, the update ends well, the staged version stays staged.
  printf 'staged\n' >"$c/pocs/cache-test/README.md"
  git -C "$c" add pocs/cache-test/README.md
  printf '# cache-test\n' >"$c/pocs/cache-test/README.md"
  age_cache
  run_aiwp_in "$WS" update "$WS"
  rc_is 0
  has "stop custom/pocs: custom/ has staged changes under pocs/ (git -C custom diff --cached -- pocs): commit them (git -C custom commit) or unstage them (git -C custom restore --staged -- pocs) first"
  has "warning: the custom layer is not fully adopted"
  [ "$(git -C "$c" show :pocs/cache-test/README.md)" = staged ]; check "the staged version still in the index" $?
  git -C "$c" restore --staged pocs/cache-test/README.md
  age_cache
  run_aiwp_in "$WS" update "$WS"
  rc_is 0
  has "made: custom/pocs, one repository on main with 1 commit(s) holding cache-test"
  hasnt "warning: the custom layer"
}

test_crash_mid_update_is_undone_by_the_next_run() {
  fixture
  setup_ws || return
  publish_v2
  AIWP_TEST_DIE_AFTER_SWAPS=2 run_aiwp_in "$WS" update --all
  [ "$RC" -ne 0 ]; check "the run was killed" $?
  present "$WS/.aiwp/journal"
  [ "$(manifest_field version)" = 0.1.0 ]; check "manifest still 0.1.0 after the crash" $?
  run_aiwp_in "$WS" version
  has "attention: an aiwp update or rollback stopped halfway"
  present "$WS/.aiwp/journal"
  # The opening never swaps a file: it refuses and names the way out.
  run_aiwp_in "$WS"
  rc_is 1
  has "stopped halfway in this workspace; run aiwp repair"
  hasnt "claude-stub"
  present "$WS/.aiwp/journal"
  run_aiwp_in "$WS" repair
  rc_is 0
  has "recovering: the last aiwp update stopped halfway; restoring version 0.1.0"
  has "recovered: version 0.1.0 restored"
  absent "$WS/.aiwp/journal"
  absent "$WS/docs/new.md"
  absent "$WS/scripts/new-tool.sh"
  content_is "$WS/docs/change.md" "change v1"
  content_is "$WS/docs/old.md" "removed in v0.2.0"
  mode_is "$WS/docs" 555
  mode_is "$WS/scripts" 555
  mode_is "$WS" 555
  [ -z "$(find "$WS" -name '.aiwp-tmp.*')" ]; check "no temp file left" $?
  run_aiwp_in "$WS" repair
  has "nothing to repair"
  run_aiwp_in "$WS" update --all
  rc_is 0
  has "updated: 0.1.0 -> 0.2.0"
}

test_rollback_pins_and_update_clears_the_pin() {
  fixture
  setup_ws || return
  run_aiwp_in "$WS" rollback
  rc_is 1
  has "nothing to roll back to"
  publish_v2
  run_aiwp_in "$WS" update --all
  rc_is 0
  echo mine >"$WS/projects/mine.txt"
  run_aiwp_in "$WS" rollback
  rc_is 0
  has "rolled back: 0.2.0 -> 0.1.0; pinned at 0.1.0"
  [ "$(manifest_field version)" = 0.1.0 ]; check "manifest back at 0.1.0" $?
  content_is "$WS/.aiwp/pin" 0.1.0
  content_is "$WS/docs/change.md" "change v1"
  content_is "$WS/docs/old.md" "removed in v0.2.0"
  content_is "$WS/docs/gone/only.md" "removed with its folder in v0.2.0"
  absent "$WS/docs/new.md"
  absent "$WS/scripts/new-tool.sh"
  mode_is "$WS/docs/old.md" 444
  mode_is "$WS/docs/gone" 555
  mode_is "$WS" 555
  content_is "$WS/projects/mine.txt" mine
  run_aiwp_in "$WS" repair
  has "nothing to repair"
  run_aiwp_in "$WS"
  rc_is 0
  has "this workspace is pinned at 0.1.0"
  has "claude-stub"
  [ "$(manifest_field version)" = 0.1.0 ]; check "a pinned workspace does not update on open" $?
  run_aiwp_in "$WS" version
  has "pinned at: 0.1.0"
  run_aiwp_in "$WS" list
  has "pinned at 0.1.0"
  # Update all leaves a pinned workspace alone; naming it updates it.
  run_aiwp_in "$WS" update --all
  rc_is 0
  has "skipped: pinned"
  [ "$(manifest_field version)" = 0.1.0 ]; check "update --all keeps the pin" $?
  run_aiwp_in "$T" update "$WS"
  rc_is 0
  has "updated: 0.1.0 -> 0.2.0"
  absent "$WS/.aiwp/pin"
}

# maintenance-speed-part-1 BR-10, AC-12: update, rollback and repair empty .work/cache/python/, the bytecode the hooks
# keep (scripts/run-cached.py); a .work/cache that is a link is left alone, and nothing is deleted through it.
test_update_rollback_and_repair_empty_the_bytecode_cache() {
  fixture
  setup_ws || return
  local cache="$WS/.work/cache/python" outside="$T/outside-cache"
  plant() { mkdir -p "$cache/a/b" && echo x >"$cache/a/b/guard-bash.cpython-312.pyc"; }
  plant
  publish_v2
  run_aiwp_in "$WS" update --all
  rc_is 0
  [ -d "$cache" ] && [ -z "$(find "$cache" -mindepth 1)" ]; check "update leaves the cache folder empty" $?
  plant
  run_aiwp_in "$WS" update --all
  has "up to date: 0.2.0"
  [ -z "$(find "$cache" -mindepth 1)" ]; check "an update with nothing to change empties it too" $?
  plant
  run_aiwp_in "$WS" rollback
  rc_is 0
  [ -z "$(find "$cache" -mindepth 1)" ]; check "rollback empties it" $?
  plant
  run_aiwp_in "$WS" repair
  has "nothing to repair"
  [ -z "$(find "$cache" -mindepth 1)" ]; check "repair empties it" $?
  rm -rf "$WS/.work/cache"
  mkdir -p "$outside/python"
  echo keep >"$outside/python/kept.pyc"
  ln -s "$outside" "$WS/.work/cache"
  run_aiwp_in "$WS" repair
  content_is "$outside/python/kept.pyc" keep
  rm -f "$WS/.work/cache"
  rm -rf "$WS/.work/cache"
  run_aiwp_in "$WS" repair
  rc_is 0
  absent "$WS/.work/cache/python"
}

test_crash_mid_rollback_is_undone_by_the_next_run() {
  fixture
  setup_ws || return
  publish_v2
  run_aiwp_in "$WS" update --all
  rc_is 0
  AIWP_TEST_DIE_AFTER_SWAPS=3 run_aiwp_in "$WS" rollback
  [ "$RC" -ne 0 ]; check "the rollback was killed" $?
  present "$WS/.aiwp/journal"
  run_aiwp_in "$WS" repair
  rc_is 0
  has "recovering: the last aiwp rollback stopped halfway; restoring version 0.2.0"
  absent "$WS/.aiwp/journal"
  absent "$WS/.aiwp/pin"
  content_is "$WS/docs/change.md" "change v2"
  content_is "$WS/docs/new.md" "new in v0.2.0"
  absent "$WS/docs/old.md"
  absent "$WS/docs/gone"
  mode_is "$WS/docs" 555
  [ -z "$(find "$WS" -name '.aiwp-tmp.*' -o -name 'work.*' -path '*/.aiwp/*')" ]; check "no leftovers" $?
  run_aiwp_in "$WS" repair
  has "nothing to repair"
}

main aiwp-update "$@"
