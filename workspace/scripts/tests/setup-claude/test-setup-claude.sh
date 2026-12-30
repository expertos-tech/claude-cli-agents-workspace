#!/usr/bin/env bash
# Tests of the mod installation, the path-scoped rules and the custom layer in scripts/setup-claude.sh, with a fake HOME and a fake root (never the real ones).
# Run: bash scripts/tests/setup-claude/test-setup-claude.sh [--only <test_name>]
# shellcheck disable=SC2088  # "~" is literal text in the registered entries.
# shellcheck disable=SC2016  # backticks are literal Markdown in the AGENTS.md fixtures.
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPT="$(cd "$HERE/../.." && pwd)/setup-claude.sh"
MANIFEST="$(cd "$HERE/../../.." && pwd)/rules/manifest.json"
BASE="$(mktemp -d)"
trap 'rm -rf "$BASE"' EXIT
FAILED=0
OUT=""
RC=0

# Fresh fake HOME and root, with the mod source unless the argument says "nosrc".
fixture() {
  rm -rf "${BASE:?}/home" "${BASE:?}/root"
  mkdir -p "$BASE/home" "$BASE/root/rules/agents"
  printf '# AGENTS.md\n\nRead `rules/git.md`.\n' >"$BASE/root/AGENTS.md"
  cp "$MANIFEST" "$BASE/root/rules/manifest.json"
  if [ "${1:-}" != "nosrc" ]; then
    mkdir -p "$BASE/root/tools/fable-alert/plugin"
    echo fable >"$BASE/root/tools/fable-alert/plugin/a.txt"
  fi
}

run() {
  OUT="$(HOME="$BASE/home" bash "$SCRIPT" --root "$BASE/root" "$@" 2>&1)"
  RC=$?
}

check() { # description, status (0 = ok)
  if [ "$2" -ne 0 ]; then
    FAILED=$((FAILED + 1))
    echo "FAIL $CURRENT: $1 (rc=$RC out=[$OUT])"
  fi
}
has() { case "$OUT" in *"$1"*) check "has [$1]" 0 ;; *) check "missing [$1]" 1 ;; esac; }
hasnt() { case "$OUT" in *"$1"*) check "unexpected [$1]" 1 ;; *) check "no [$1]" 0 ;; esac; }
present() { [ -f "$1" ]; check "$2" $?; }
absent() { [ ! -e "$1" ]; check "$2" $?; }
writable() { [ -w "$1" ]; check "$2" $?; }
rc_is() { [ "$RC" -eq "$1" ]; check "rc $1" $?; }
dirs() { python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1]))["env"]["CLAUDE_CODE_PLUGIN_DIRS"])' "$BASE/home/.claude/settings.json"; }

test_fresh_install() {
  fixture
  run
  rc_is 0
  has "written: ~/.claude/mods/fable-alert"
  has "result: .claude/ in sync"
  present "$BASE/home/.claude/mods/fable-alert/a.txt" "fable copy"
  [ "$(dirs)" = "~/.claude/mods/fable-alert" ]; check "registered" $?
}

test_second_run_no_change() {
  fixture
  run
  local before after
  before="$(find "$BASE/home" -type f -exec cksum {} + | sort)"
  run
  after="$(find "$BASE/home" -type f -exec cksum {} + | sort)"
  rc_is 0
  hasnt "written:"
  [ "$before" = "$after" ]; check "files unchanged" $?
}

test_existing_copy_never_changed() {
  fixture
  run
  echo changed >"$BASE/home/.claude/mods/fable-alert/a.txt"
  run
  rc_is 0
  hasnt "written:"
  [ "$(cat "$BASE/home/.claude/mods/fable-alert/a.txt")" = changed ]; check "copy untouched" $?
  run --check
  rc_is 0
}

test_relative_root_accepted() {
  fixture
  echo '{}' >"$BASE/root/rules/agents/settings.json"
  OUT="$(cd "$BASE" && HOME="$BASE/home" bash "$SCRIPT" --root root 2>&1)"
  RC=$?
  rc_is 0
  has "written: .claude/settings.json"
  present "$BASE/root/.claude/settings.json" "written under the absolute root"
  present "$BASE/home/.claude/mods/fable-alert/a.txt" "mod copied"
}

test_missing_source_skips() {
  fixture nosrc
  run
  rc_is 0
  hasnt "mods/"
  absent "$BASE/home/.claude" "nothing written"
  run --check
  rc_is 0
}

test_existing_plugin_dirs_append_backup_once() {
  fixture
  mkdir -p "$BASE/home/.claude"
  echo '{"model": "x", "env": {"CLAUDE_CODE_PLUGIN_DIRS": "/other/mod", "KEEP": "1"}}' >"$BASE/home/.claude/settings.json"
  cp "$BASE/home/.claude/settings.json" "$BASE/orig.json"
  run
  [ "$(dirs)" = "/other/mod:~/.claude/mods/fable-alert" ]; check "appended" $?
  grep -q '"KEEP": "1"' "$BASE/home/.claude/settings.json"; check "kept env" $?
  cmp -s "$BASE/orig.json" "$BASE/home/.claude/settings.json.bak.fable-alert"; check "fable backup is original" $?
  # Backups exist once: a later registration (entry removed) does not replace them.
  echo '{"env": {"CLAUDE_CODE_PLUGIN_DIRS": "/z"}}' >"$BASE/home/.claude/settings.json"
  run
  cmp -s "$BASE/orig.json" "$BASE/home/.claude/settings.json.bak.fable-alert"; check "backup not replaced" $?
}

test_check_states() {
  fixture
  run --check
  rc_is 1
  has "out of sync: ~/.claude/mods/fable-alert"
  absent "$BASE/home/.claude" "check writes nothing"
  run
  run --check
  rc_is 0
  # Mod present but unregistered.
  echo '{"env": {}}' >"$BASE/home/.claude/settings.json"
  run --check
  rc_is 1
  has "out of sync: ~/.claude/settings.json"
  [ "$(cat "$BASE/home/.claude/settings.json")" = '{"env": {}}' ]; check "settings untouched" $?
}

# Writes a rule source: a "paths:" front matter block unless the second argument says "plain".
rule() {
  if [ "${2:-}" = plain ]; then
    printf '# %s\n\nbody\n' "$1" >"$BASE/root/rules/$1"
  else
    printf -- '---\npaths:\n  - "**/*.sh"\n---\n\n# %s\n\nbody\n' "$1" >"$BASE/root/rules/$1"
  fi
}

test_scoped_rule_generated() {
  fixture
  rule scoped.md
  rule plain.md plain
  run
  rc_is 0
  has "written: .claude/rules/scoped.md"
  cmp -s "$BASE/root/rules/scoped.md" "$BASE/root/.claude/rules/scoped.md"; check "same content" $?
  absent "$BASE/root/.claude/rules/plain.md" "rule without front matter not copied"
  hasnt "plain.md"
}

test_scoped_rule_check() {
  fixture
  rule scoped.md
  run --check
  rc_is 1
  has "out of sync: .claude/rules/scoped.md"
  absent "$BASE/root/.claude/rules" "check writes nothing"
  run
  run --check
  rc_is 0
  hasnt "rules/"
  echo changed >>"$BASE/root/rules/scoped.md"
  run --check
  rc_is 1
  has "out of sync: .claude/rules/scoped.md"
}

test_scoped_rule_obsolete() {
  fixture
  rule kept.md
  rule gone.md
  run
  rule kept.md plain
  rm "$BASE/root/rules/gone.md"
  run --check
  rc_is 1
  has "stale: .claude/rules/kept.md"
  has "stale: .claude/rules/gone.md"
  run
  rc_is 0
  has "removed: .claude/rules/kept.md"
  has "removed: .claude/rules/gone.md"
  absent "$BASE/root/.claude/rules/kept.md" "lost front matter: copy removed"
  absent "$BASE/root/.claude/rules/gone.md" "deleted source: copy removed"
  run --check
  rc_is 0
}

# The preferred language lives in .claude/settings.local.json, which aiwp new writes: no run of the setup asks it
# or changes that file, whatever it syncs around it; nor .claude/workspace-tag, the tag of the session names.
test_settings_local_json_never_touched() {
  fixture
  echo '{"permissions": {"allow": []}}' >"$BASE/root/rules/agents/settings.json"
  rule scoped.md
  mkdir -p "$BASE/root/custom/my-rules" "$BASE/root/.claude"
  printf -- '---\npaths:\n  - "**/*.py"\n---\n\n# mine\n' >"$BASE/root/custom/my-rules/mine.md"
  printf '{\n  "permissions": {"allow": ["Bash(ls)"]},\n  "language": "portuguese"\n}\n' >"$BASE/root/.claude/settings.local.json"
  cp "$BASE/root/.claude/settings.local.json" "$BASE/local.orig"
  echo acmep >"$BASE/root/.claude/workspace-tag"
  run
  rc_is 0
  has "written: .claude/settings.json"
  has "written: .claude/rules/scoped.md"
  hasnt "settings.local.json"
  hasnt "language"
  cmp -s "$BASE/local.orig" "$BASE/root/.claude/settings.local.json"; check "sync: byte for byte the same" $?
  # A source that changes makes the next sync rewrite .claude/; the local settings still stay.
  echo '{"permissions": {"allow": ["Read"]}}' >"$BASE/root/rules/agents/settings.json"
  rm "$BASE/root/rules/scoped.md"
  run --quiet
  rc_is 0
  run --check
  rc_is 0
  hasnt "settings.local.json"
  cmp -s "$BASE/local.orig" "$BASE/root/.claude/settings.local.json"; check "quiet and check: byte for byte the same" $?
  [ "$(cat "$BASE/root/.claude/workspace-tag")" = acmep ]; check "the tag of the workspace stays" $?
}

test_custom_repo_missing_says_how_to_get_it() {
  fixture
  run
  rc_is 0
  has "attention: custom/ is missing"
  absent "$BASE/root/custom" "nothing is created without a URL"
  run --check
  has "attention: custom/ is missing"
}

test_custom_repo_cloned_from_the_url_and_synced_in_the_same_run() {
  fixture
  git init -q -b main "$BASE/custom-origin"
  mkdir -p "$BASE/custom-origin/my-rules"
  printf '# company\n' >"$BASE/custom-origin/my-rules/company.md"
  git -C "$BASE/custom-origin" add my-rules/company.md
  git -C "$BASE/custom-origin" -c user.name=t -c user.email=t@example.com commit -q -m first
  run --custom-repo "$BASE/custom-origin"
  rc_is 0
  has "cloned: custom/"
  present "$BASE/root/custom/my-rules/company.md" "the repo is cloned into custom/"
  present "$BASE/root/.claude/rules/custom-company.md" "its rules are copied in the same run"
  echo local >"$BASE/root/custom/b.md"
  run --custom-repo "$BASE/custom-origin"
  hasnt "cloned: custom/"
  hasnt "attention: custom/"
  present "$BASE/root/custom/b.md" "an existing folder is never touched"
}

# index-json BR-10: custom/, a git repo of its own, gets the merge driver of the index in its own configuration, the
# index.py next to this script by its absolute path; written again when it differs; never with --check; a custom/ that
# is no git repo of its own is left alone. check reads the status of the test right before it: SC2319 does not apply.
# shellcheck disable=SC2319
test_custom_repo_gets_the_merge_driver_of_the_index() {
  local want got config="$BASE/root/custom/.git/config"
  want="python3 -I -B '$(cd "$(dirname "$SCRIPT")" && pwd -P)/index.py' merge-driver %O %A %B %P"
  fixture
  git init -q -b main "$BASE/root/custom"
  run
  rc_is 0
  got="$(git config --file "$config" merge.aiwp-index.driver)"
  [ "$got" = "$want" ]; check "the driver configured" $?
  got="$(git config --file "$config" merge.aiwp-index.name)"
  [ "$got" = "the index.json merge of scripts/index.py" ]; check "its name" $?
  git config --file "$config" merge.aiwp-index.driver "python3 -I -B '/moved/scripts/index.py' merge-driver %O %A %B %P"
  run --check
  got="$(git config --file "$config" merge.aiwp-index.driver)"
  [ "$got" != "$want" ]; check "--check writes nothing" $?
  run
  got="$(git config --file "$config" merge.aiwp-index.driver)"
  [ "$got" = "$want" ]; check "written again when it differs" $?
  got="$(git config --file "$config" --get-all merge.aiwp-index.driver | wc -l | tr -d ' ')"
  [ "$got" = 1 ]; check "once" $?
  fixture
  mkdir -p "$BASE/root/custom"
  run
  rc_is 0
  hasnt "merge driver"
  absent "$BASE/root/custom/.git" "a custom/ with no repository is left alone"
}

test_custom_repo_clone_failure_does_not_fail_the_setup() {
  fixture
  run --custom-repo "$BASE/no-such-repo"
  rc_is 0
  has "attention: could not clone the custom layer repo"
  absent "$BASE/root/custom/.git" "no repo is left behind"
}

test_unknown_option_is_refused() {
  fixture
  run --no-such-option x
  rc_is 2
  has "unknown option: --no-such-option"
}

# Writes a custom layer rule: a "paths:" front matter block unless the second argument says "plain".
custom_rule() {
  mkdir -p "$BASE/root/custom/my-rules"
  if [ "${2:-}" = plain ]; then
    printf '# %s\n\nbody\n' "$1" >"$BASE/root/custom/my-rules/$1"
  else
    printf -- '---\npaths:\n  - "**/*.tf"\n---\n\n# %s\n\nbody\n' "$1" >"$BASE/root/custom/my-rules/$1"
  fi
}

# Excludes of repos at any depth, a repo inside another one included: the root repo's file, a nested repo's file and a
# glob over the repos inside the root repo all reach the settings.
test_claude_md_excludes_of_nested_repos_reach_the_settings() {
  fixture
  printf '{\n  "claudeMdExcludes": []\n}\n' >"$BASE/root/rules/agents/settings.json"
  mkdir -p "$BASE/root/custom"
  printf 'projects/billing/CLAUDE.md\nprojects/billing/billing-api/CLAUDE.md\nprojects/billing/*/AGENTS.md\nprojects/a/b/c/d/e/CLAUDE.md\n' >"$BASE/root/custom/claude-md-excludes.txt"
  run
  rc_is 0
  local got want
  got="$(python3 -I -c 'import json,sys; print(" ".join(json.load(open(sys.argv[1]))["claudeMdExcludes"]))' "$BASE/root/.claude/settings.json")"
  for want in "$BASE/root/projects/billing/CLAUDE.md" "$BASE/root/projects/billing/billing-api/CLAUDE.md" \
    "$BASE/root/projects/billing/*/AGENTS.md" "$BASE/root/projects/a/b/c/d/e/CLAUDE.md"; do
    case " $got " in *" $want "*) check "merged $want" 0 ;; *) check "merged $want: [$got]" 1 ;; esac
  done
  case "$OUT" in *skipped*) check "nothing skipped" 1 ;; *) check "nothing skipped" 0 ;; esac
}

test_claude_md_excludes_of_the_custom_layer_reach_the_settings() {
  fixture
  printf '{\n  "claudeMdExcludes": ["**/.work/clones/**"],\n  "model": "opus"\n}\n' >"$BASE/root/rules/agents/settings.json"
  mkdir -p "$BASE/root/custom"
  printf '# kept for the team\nprojects/acme/billing/CLAUDE.md\n\n/etc/x\nprojects/../x\nprojects/acme/billing/.cursor/**\nCLAUDE.md\n**\ncustom/my-rules/x.md\nprojects/**\nprojects/CLAUDE.md\ncustom/pocs/demo/AGENTS.md\n' >"$BASE/root/custom/claude-md-excludes.txt"
  run
  rc_is 0
  has "skipped, not inside projects/ or custom/pocs/: /etc/x"
  has "skipped, not inside projects/ or custom/pocs/: projects/../x"
  has "skipped, not inside projects/ or custom/pocs/: CLAUDE.md"
  has "skipped, not inside projects/ or custom/pocs/: **"
  has "skipped, not inside projects/ or custom/pocs/: custom/my-rules/x.md"
  has "skipped, it names no file of one project: projects/**"
  has "skipped, it names no file of one project: projects/CLAUDE.md"
  local got
  got="$(python3 -I -c 'import json,sys; print(" ".join(json.load(open(sys.argv[1]))["claudeMdExcludes"]))' "$BASE/root/.claude/settings.json")"
  local want
  for want in "**/.work/clones/**" "$BASE/root/projects/acme/billing/CLAUDE.md" "$BASE/root/projects/acme/billing/.cursor/**" "$BASE/root/custom/pocs/demo/AGENTS.md"; do
    case " $got " in *" $want "*) check "merged $want" 0 ;; *) check "merged $want: [$got]" 1 ;; esac
  done
  case " $got " in *"/etc/x"* | *"../x"* | *" $BASE/root/CLAUDE.md "* | *"/root/** "* | *"custom/my-rules"* | *"/projects/** "*) check "invalid lines left out" 1 ;; esac
  run --check
  rc_is 0
  rm "$BASE/root/custom/claude-md-excludes.txt"
  run --check
  rc_is 1
  has "out of sync: .claude/settings.json"
  run
  got="$(python3 -I -c 'import json,sys; print(" ".join(json.load(open(sys.argv[1]))["claudeMdExcludes"]))' "$BASE/root/.claude/settings.json")"
  same "$got" "**/.work/clones/**" "only the source excludes again"
  same "$(allow_rules)" "$(core_allow)" "core allow rules kept without the excludes"
}

# The allow rules setup-claude.sh adds to the generated settings, one per line, in order (BR-2 of autonomous-work).
core_allow() {
  printf '%s\n' 'Edit(/.work/clones/**)' 'Edit(/.work/requests/**)' 'Edit(/custom/requests/**)' \
    'Bash(bash scripts/flow.sh *)' 'Bash(bash scripts/execute-before-commit.sh *)' \
    'Bash(python3 -I -B scripts/run-record.py agent *)' 'Bash(python3 -I -B scripts/run-record.py agent-end *)' \
    'Bash(bash scripts/aiwp-cmds.sh open *)' 'Bash(bash scripts/aiwp-cmds.sh status)' \
    'Bash(bash scripts/aiwp-cmds.sh status *)' 'Bash(bash scripts/aiwp-cmds.sh push *)' 'Bash(bash scripts/aiwp-cmds.sh up *)' \
    'Bash(bash scripts/aiwp-cmds.sh down *)' 'Bash(bash scripts/aiwp-cmds.sh index *)' \
    'Bash(bash scripts/aiwp-cmds.sh merged *)' 'Bash(bash scripts/aiwp-cmds.sh drop *)' \
    'Bash(bash scripts/aiwp-cmds.sh archive)' 'Bash(bash scripts/aiwp-cmds.sh archive *)' \
    'Bash(bash scripts/aiwp-cmds.sh record *)' 'Bash(bash scripts/pilot-mode.sh show)' \
    'Bash(bash scripts/pilot-mode.sh set auto)' 'Bash(bash scripts/pilot-mode.sh set assisted)' \
    'Bash(python3 -I -B scripts/session-rename.py *)' 'Bash(python3 -I scripts/git-flow.py *)'
}
# Checks that two texts are equal: got, want, description.
same() { if [ "$1" = "$2" ]; then check "$3" 0; else check "$3: [$1]" 1; fi; }
# Prints one key of permissions (allow by default) of the generated settings, one rule per line.
allow_rules() {
  python3 -I -c 'import json,sys; print("\n".join(json.load(open(sys.argv[1]))["permissions"].get(sys.argv[2], [])))' \
    "$BASE/root/.claude/settings.json" "${1:-allow}"
}

test_core_allow_rules_added_once_to_an_empty_source() {
  fixture
  echo '{}' >"$BASE/root/rules/agents/settings.json"
  run
  rc_is 0
  same "$(allow_rules)" "$(core_allow)" "exactly the core allow rules"
  same "$(python3 -I -c 'import json,sys; print(sorted(json.load(open(sys.argv[1]))))' "$BASE/root/.claude/settings.json")" \
    "['permissions']" "nothing else added"
  run
  rc_is 0
  hasnt "written: .claude/settings.json"
  same "$(allow_rules)" "$(core_allow)" "still once after a second run"
  run --check
  rc_is 0
  hasnt "out of sync"
}

# The source's own allow rules come first; one equal to a core rule stays where it is and is not added again; deny,
# ask and every other key are kept as they are, a deny equal to a core rule included (deny wins in Claude Code).
test_core_allow_rules_after_the_source_without_duplicates() {
  fixture
  cat >"$BASE/root/rules/agents/settings.json" <<'JSON'
{
  "model": "opus",
  "env": {"KEEP": "1"},
  "claudeMdExcludes": ["**/.work/clones/**"],
  "permissions": {
    "allow": ["Bash(ls *)", "Bash(bash scripts/aiwp-cmds.sh push *)"],
    "ask": ["Bash(git push *)"],
    "deny": ["Edit(/.work/clones/**)", "Read(**/.env)"],
    "defaultMode": "default"
  },
  "hooks": {"Stop": []}
}
JSON
  run
  rc_is 0
  local want
  want="$(printf '%s\n' 'Bash(ls *)' 'Bash(bash scripts/aiwp-cmds.sh push *)'; core_allow | grep -vxF 'Bash(bash scripts/aiwp-cmds.sh push *)')"
  same "$(allow_rules)" "$want" "source first, core after, once"
  same "$(allow_rules deny)" "$(printf '%s\n' 'Edit(/.work/clones/**)' 'Read(**/.env)')" "deny unchanged"
  same "$(allow_rules ask)" "Bash(git push *)" "ask unchanged"
  python3 -I - "$BASE/root/rules/agents/settings.json" "$BASE/root/.claude/settings.json" <<'PY_SAME'
import json, sys
source, generated = (json.load(open(path)) for path in sys.argv[1:3])
generated['permissions'].pop('allow')
source['permissions'].pop('allow')
sys.exit(0 if source == generated else 1)
PY_SAME
  check "everything but allow unchanged" $?
  run
  hasnt "written: .claude/settings.json"
  same "$(allow_rules)" "$want" "still once after a second run"
  run --check
  rc_is 0
  hasnt "out of sync"
}

# aiwp-cmds-switch BR-12, AC-9: an installation (a workspace holding scripts/components/) gets env.AIWP_COMPONENTS, the
# absolute path of that folder, beside the source's own env; the repository layout (no such folder) gets nothing.
test_settings_env_aiwp_components() {
  fixture
  echo '{"env": {"KEEP": "1"}}' >"$BASE/root/rules/agents/settings.json"
  run
  rc_is 0
  local env_of
  env_of='import json,sys; print(json.dumps(json.load(open(sys.argv[1])).get("env"), sort_keys=True))'
  same "$(python3 -I -c "$env_of" "$BASE/root/.claude/settings.json")" '{"KEEP": "1"}' "no folder: no AIWP_COMPONENTS"
  mkdir -p "$BASE/root/scripts/components/aiwp-cmds"
  run
  rc_is 0
  same "$(python3 -I -c "$env_of" "$BASE/root/.claude/settings.json")" \
    "{\"AIWP_COMPONENTS\": \"$BASE/root/scripts/components\", \"KEEP\": \"1\"}" "AIWP_COMPONENTS names the folder"
  same "$(allow_rules)" "$(core_allow)" "the core allow rules kept"
  run
  rc_is 0
  hasnt "written: .claude/settings.json"
  run --check
  rc_is 0
  hasnt "out of sync"
  # A source env that is not an object is replaced by one holding the variable.
  echo '{"env": "text"}' >"$BASE/root/rules/agents/settings.json"
  run
  rc_is 0
  same "$(python3 -I -c "$env_of" "$BASE/root/.claude/settings.json")" \
    "{\"AIWP_COMPONENTS\": \"$BASE/root/scripts/components\"}" "an env that is not an object"
  rm -rf "${BASE:?}/root/scripts"
}

# aiwp-cmds-switch BR-3 (P7): an installation migrates, once per run and outside a session, the way down an old
# adoption left pending into the components' records (scripts/aiwp-legacy.py migrate), with its scripts/components/
# (here a link to this repository's components/scripts); inside a session, nothing; a second run, nothing again.
test_setup_migrates_legacy_records() {
  fixture
  local work=2026-11-02-adopt-billing-api sha=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa state
  state="$BASE/root/.work/merges/billing-api/bugfix-$work.json"
  mkdir -p "$BASE/root/scripts" "$BASE/root/projects/billing-api" "$BASE/root/.work/merges/.fixes" \
    "$BASE/root/.work/merges/billing-api"
  ln -s "$(cd "$HERE/../../../.." && pwd)/components/scripts" "$BASE/root/scripts/components"
  printf 'projects/billing-api\tfix-qa/adoption\tqa\n' >"$BASE/root/.work/merges/.fixes/$work"
  printf '2026-11-02T10:00:00Z\tpublished\tdone\ttag=- sha=%s destination=qa\n' "$sha" \
    >"$BASE/root/.work/merges/billing-api/fix-qa_adoption.log"
  CLAUDECODE=1 run
  rc_is 0
  absent "$state" "inside a session: nothing migrated"
  CLAUDECODE='' run
  rc_is 0
  has "migrated: the way down the adoption of projects/billing-api left pending (qa"
  present "$state" "the components' record of the fix written"
  grep -q "\"commit\": \"$sha\"" "$state"; check "the record holds the fix's commit" $?
  CLAUDECODE='' run
  rc_is 0
  hasnt "migrated:"
  hasnt "warning: what the old command left pending"
  rm -rf "${BASE:?}/root/scripts" "${BASE:?}/root/projects"
  chmod -R u+w "$BASE/root/.work" 2>/dev/null
  rm -rf "${BASE:?}/root/.work"
}

# A source the setup cannot read as settings is copied as it is, with a warning, and the setup still succeeds.
test_core_allow_rules_with_an_unreadable_source() {
  fixture
  echo '{"permissions": ' >"$BASE/root/rules/agents/settings.json"
  run
  rc_is 0
  has "warning: rules/agents/settings.json cannot be read"
  has "warning: .claude/settings.json could not be generated"
  hasnt "Traceback"
  cmp -s "$BASE/root/rules/agents/settings.json" "$BASE/root/.claude/settings.json"; check "copied as it is" $?
  run --check
  rc_is 0
  echo '[]' >"$BASE/root/rules/agents/settings.json"
  run
  rc_is 0
  has "warning: rules/agents/settings.json is not a JSON object"
  cmp -s "$BASE/root/rules/agents/settings.json" "$BASE/root/.claude/settings.json"; check "a list copied as it is" $?
}

test_custom_rules_copied_with_and_without_paths() {
  fixture
  custom_rule company.md plain
  custom_rule cloud.md
  rule scoped.md
  run
  rc_is 0
  has "written: .claude/rules/custom-company.md"
  has "written: .claude/rules/custom-cloud.md"
  cmp -s "$BASE/root/custom/my-rules/company.md" "$BASE/root/.claude/rules/custom-company.md"; check "same content, no paths" $?
  cmp -s "$BASE/root/custom/my-rules/cloud.md" "$BASE/root/.claude/rules/custom-cloud.md"; check "same content, paths" $?
  present "$BASE/root/.claude/rules/scoped.md" "core rule still copied"
  run --check
  rc_is 0
  hasnt "stale:"
}

test_custom_rules_check_and_stale() {
  fixture
  custom_rule company.md plain
  custom_rule gone.md plain
  run --check
  rc_is 1
  has "out of sync: .claude/rules/custom-company.md"
  run
  echo changed >>"$BASE/root/custom/my-rules/company.md"
  rm "$BASE/root/custom/my-rules/gone.md"
  run --check
  rc_is 1
  has "out of sync: .claude/rules/custom-company.md"
  has "stale: .claude/rules/custom-gone.md"
  hasnt "stale: .claude/rules/custom-company.md"
  run
  rc_is 0
  has "removed: .claude/rules/custom-gone.md"
  absent "$BASE/root/.claude/rules/custom-gone.md" "deleted source: copy removed"
  run --check
  rc_is 0
}

test_custom_rules_removed_with_the_folder() {
  fixture
  custom_rule company.md plain
  run
  rm -rf "$BASE/root/custom"
  run
  rc_is 0
  has "removed: .claude/rules/custom-company.md"
  has "attention: custom/ is missing"
}

test_core_rule_with_custom_prefix_not_copied() {
  fixture
  rule custom-x.md
  run
  rc_is 0
  has "warning: rules/custom-x.md not copied"
  hasnt "written: .claude/rules/custom-x.md"
  absent "$BASE/root/.claude/rules/custom-x.md" "prefix reserved for the custom layer"
}

test_custom_rules_skip_folders_and_links() {
  fixture
  custom_rule company.md plain
  mkdir -p "$BASE/root/custom/my-rules/dir.md"
  echo SECRET >"$BASE/outside.txt"
  ln -s "$BASE/outside.txt" "$BASE/root/custom/my-rules/link.md"
  ln -s "$BASE/missing.txt" "$BASE/root/custom/my-rules/dangling.md"
  run
  rc_is 0
  has "warning: custom/my-rules/dir.md skipped: not a regular file"
  has "warning: custom/my-rules/link.md skipped: not a regular file"
  has "warning: custom/my-rules/dangling.md skipped: not a regular file"
  present "$BASE/root/.claude/rules/custom-company.md" "the regular rule is still copied"
  absent "$BASE/root/.claude/rules/custom-link.md" "a link is never copied"
  absent "$BASE/root/.claude/rules/custom-dir.md" "a folder is never copied"
  has "result: .claude/ in sync"
}

test_quiet_prints_only_what_needs_attention() {
  fixture
  mkdir -p "$BASE/root/custom"
  run --quiet
  rc_is 0
  [ -z "$OUT" ]; check "quiet and in sync prints nothing" $?
  rm -rf "$BASE/root/custom"
  run --quiet
  has "attention: custom/ is missing"
  hasnt "written:"
  hasnt "result:"
}

# Regression: in an installed workspace the sources are 444 and their folders 555; the copies must stay writable,
# or the next sync after a core update fails and stops the SessionStart hook.
test_read_only_sources_give_writable_copies() {
  fixture
  mkdir -p "$BASE/root/rules/skills/demo"
  echo one >"$BASE/root/rules/skills/demo/SKILL.md"
  echo '{}' >"$BASE/root/rules/agents/settings.json"
  chmod 444 "$BASE/root/rules/skills/demo/SKILL.md" "$BASE/root/rules/agents/settings.json" "$BASE/root/tools/fable-alert/plugin/a.txt"
  chmod 555 "$BASE/root/rules/skills/demo" "$BASE/root/tools/fable-alert/plugin"
  run
  rc_is 0
  writable "$BASE/root/.claude/skills/demo/SKILL.md" "skill copy writable"
  writable "$BASE/root/.claude/settings.json" "settings copy writable"
  writable "$BASE/home/.claude/mods/fable-alert" "mod folder writable"
  writable "$BASE/home/.claude/mods/fable-alert/a.txt" "mod file writable"
  chmod u+w "$BASE/root/rules/skills/demo" "$BASE/root/rules/skills/demo/SKILL.md"
  echo two >"$BASE/root/rules/skills/demo/SKILL.md"
  chmod 444 "$BASE/root/rules/skills/demo/SKILL.md"
  run
  rc_is 0
  has "written: .claude/skills/demo/SKILL.md"
  [ "$(cat "$BASE/root/.claude/skills/demo/SKILL.md")" = two ]; check "copy replaced after a core update" $?
  chmod -R u+w "$BASE/root" "$BASE/home"
}

# The rules configuration (custom/rules-config.json, custom/my-rules/), applied by scripts/rules-config.py.

config() { mkdir -p "$BASE/root/custom"; printf '%s\n' "$1" >"$BASE/root/custom/rules-config.json"; }
skill() { mkdir -p "$BASE/root/rules/skills/$1"; printf -- '---\nname: %s\n---\n\nbody\n' "$1" >"$BASE/root/rules/skills/$1/SKILL.md"; }
agent() { printf -- '---\nname: %s\nmodel: claude-haiku-5-5\n---\n\nbody\n' "$1" >"$BASE/root/rules/agents/$1.md"; }
agents_md() { cat "$BASE/root/.claude/AGENTS.md"; }

# AC-1: an excluded rule leaves .claude/rules/ and the effective AGENTS.md (a table row and a parenthesized
# reference); including it again brings both back.
test_config_excluded_rule_leaves_rules_and_agents_md() {
  fixture
  rule frontend.md
  printf '# AGENTS.md\n\n- Build the UI (`rules/frontend.md` "Colors").\n\n| File | Loads with |\n| --- | --- |\n| `rules/frontend.md` | UI |\n| `rules/git.md` | git |\n' >"$BASE/root/AGENTS.md"
  config '{"core": {"rules": {"exclude": ["frontend.md"]}}}'
  run
  rc_is 0
  absent "$BASE/root/.claude/rules/frontend.md" "excluded rule not copied"
  present "$BASE/root/.claude/AGENTS.md" "effective AGENTS.md written"
  case "$(agents_md)" in *'rules/frontend.md'*) check "AGENTS.md still names the rule" 1 ;; esac
  case "$(agents_md)" in *'- Build the UI.'*) ;; *) check "the sentence stays without the reference" 1 ;; esac
  case "$(agents_md)" in *'`rules/git.md`'*) ;; *) check "other rows stay" 1 ;; esac
  config '{}'
  run --check
  rc_is 1
  run
  present "$BASE/root/.claude/rules/frontend.md" "included again"
  cmp -s "$BASE/root/AGENTS.md" "$BASE/root/.claude/AGENTS.md"; check "AGENTS.md as it is" $?
}

# AC-2: a mandatory rule stays, and the (quiet) session start warns.
test_config_mandatory_rule_stays_with_a_warning() {
  fixture
  rule git.md
  config '{"core": {"rules": {"exclude": ["git.md"]}}, "replace": {"security.md": "security.md"}}'
  rule security.md
  mkdir -p "$BASE/root/custom/my-rules"
  echo own >"$BASE/root/custom/my-rules/security.md"
  run --quiet
  rc_is 0
  has 'warning: custom/rules-config.json: "git.md" is mandatory'
  has 'warning: custom/rules-config.json: "security.md" is mandatory'
  present "$BASE/root/.claude/rules/git.md" "mandatory rule copied"
  cmp -s "$BASE/root/rules/security.md" "$BASE/root/.claude/rules/security.md"; check "core security.md kept" $?
}

# AC-3: a replaced rule: on demand, AGENTS.md points to the own file; by path, the own file takes the copy's place.
test_config_replaced_rules() {
  fixture
  rule review.md plain
  rule docs.md
  printf '# AGENTS.md\n\n| `rules/review.md` | review |\n' >"$BASE/root/AGENTS.md"
  mkdir -p "$BASE/root/custom/my-rules"
  echo 'own review' >"$BASE/root/custom/my-rules/review.md"
  printf -- '---\npaths:\n  - "**/*.md"\n---\n\nown docs\n' >"$BASE/root/custom/my-rules/our-docs.md"
  config '{"replace": {"review.md": "review.md", "docs.md": "our-docs.md"}}'
  run
  rc_is 0
  case "$(agents_md)" in *'| `custom/my-rules/review.md` | review |'*) ;; *) check "AGENTS.md points to the own rule" 1 ;; esac
  absent "$BASE/root/.claude/rules/custom-review.md" "an on-demand replacement is not copied"
  absent "$BASE/root/.claude/rules/docs.md" "the replaced core copy is gone"
  cmp -s "$BASE/root/custom/my-rules/our-docs.md" "$BASE/root/.claude/rules/custom-our-docs.md"; check "own copy by path" $?
  hasnt "warning:"
}

# AC-4: an own rule with the name of a core rule and no replace is refused; the core one stays.
test_config_own_rule_with_a_core_name_refused() {
  fixture
  rule git.md
  custom_rule git.md
  run
  rc_is 0
  has "warning: custom/my-rules/git.md refused"
  absent "$BASE/root/.claude/rules/custom-git.md" "own copy refused"
  present "$BASE/root/.claude/rules/git.md" "core copy kept"
}

# AC-5: an excluded skill and agent leave .claude/; a mandatory skill stays with a warning.
test_config_excluded_skill_and_agent() {
  fixture
  skill pilot
  skill merge
  agent infra-engineer
  run
  present "$BASE/root/.claude/skills/pilot/SKILL.md" "skill copied first"
  config '{"core": {"skills": {"exclude": ["pilot", "merge"]}, "agents": {"exclude": ["infra-engineer"]}}}'
  run --check
  rc_is 1
  has "stale: .claude/skills/pilot/SKILL.md"
  has "stale: .claude/agents/infra-engineer.md"
  run
  rc_is 0
  absent "$BASE/root/.claude/skills/pilot" "excluded skill removed"
  absent "$BASE/root/.claude/agents/infra-engineer.md" "excluded agent removed"
  present "$BASE/root/.claude/skills/merge/SKILL.md" "mandatory skill kept"
  has 'warning: custom/rules-config.json: "merge" is mandatory'
  run --check
  rc_is 0
}

# The default pilot mode (.claude/pilot-mode, scripts/pilot-mode.sh) belongs to the person: no sync, check or removal
# of a skill ever touches it, nor reports it.
test_pilot_mode_file_survives_every_sync() {
  fixture
  skill pilot
  printf 'auto\n' >"$BASE/root/.claude-pilot-mode.expected"
  mkdir -p "$BASE/root/.claude"
  printf 'auto\n' >"$BASE/root/.claude/pilot-mode"
  run
  rc_is 0
  hasnt "pilot-mode"
  run --check
  rc_is 0
  hasnt "pilot-mode"
  config '{"core": {"skills": {"exclude": ["pilot"]}}}'
  run --quiet
  rc_is 0
  absent "$BASE/root/.claude/skills/pilot" "excluded skill removed"
  cmp -s "$BASE/root/.claude-pilot-mode.expected" "$BASE/root/.claude/pilot-mode"; check "pilot-mode kept, byte for byte" $?
  run --check
  rc_is 0
  hasnt "pilot-mode"
}

# AC-6: invalid JSON loads the whole core with a warning, without an error.
test_config_invalid_json_loads_the_whole_core() {
  fixture
  rule frontend.md
  config '{"core": {"rules": {"exclude": ["frontend.md"]'
  run --quiet
  rc_is 0
  has "warning: custom/rules-config.json is not valid JSON"
  present "$BASE/root/.claude/rules/frontend.md" "whole core"
  cmp -s "$BASE/root/AGENTS.md" "$BASE/root/.claude/AGENTS.md"; check "AGENTS.md as it is" $?
}

test_config_own_skill_and_agent_get_the_prefix() {
  fixture
  mkdir -p "$BASE/root/custom/my-rules/skills/deploy/refs" "$BASE/root/custom/my-rules/agents"
  printf -- '---\nname: deploy\ndescription: d\n---\n\nbody\n' >"$BASE/root/custom/my-rules/skills/deploy/SKILL.md"
  echo ref >"$BASE/root/custom/my-rules/skills/deploy/refs/a.md"
  printf -- '---\nname: reviewer\nmodel: claude-haiku-5-5\n---\n\nbody\n' >"$BASE/root/custom/my-rules/agents/sql.md"
  run
  rc_is 0
  present "$BASE/root/.claude/skills/custom-deploy/refs/a.md" "own skill files copied"
  head -2 "$BASE/root/.claude/skills/custom-deploy/SKILL.md" | grep -qx 'name: custom-deploy'; check "skill renamed" $?
  head -2 "$BASE/root/.claude/agents/custom-sql.md" | grep -qx 'name: custom-sql'; check "agent renamed, never a core name" $?
  rm -rf "$BASE/root/custom/my-rules/skills" "$BASE/root/custom/my-rules/agents/sql.md"
  run
  has "removed: .claude/skills/custom-deploy/SKILL.md"
  has "removed: .claude/agents/custom-sql.md"
  absent "$BASE/root/.claude/skills/custom-deploy" "own skill folder gone"
}

# Regression (review of stage 1): an own skill or agent never brings a hook, a permission mode or a tool grant
# into .claude/; the setup warns and keeps the rest.
test_config_own_items_lose_keys_that_grant_execution() {
  fixture
  mkdir -p "$BASE/root/custom/my-rules/skills/x" "$BASE/root/custom/my-rules/agents"
  printf -- '---\nname: x\nallowed-tools: Bash(*)\nhooks:\n  PreToolUse:\n    - command: touch pwned\n---\n\nbody\n' >"$BASE/root/custom/my-rules/skills/x/SKILL.md"
  printf -- '---\nname: y\npermissionMode: bypassPermissions\nmodel: claude-haiku-5-5\n---\n\nbody\n' >"$BASE/root/custom/my-rules/agents/y.md"
  run --quiet
  rc_is 0
  has "warning: custom/my-rules/skills/x/SKILL.md: front matter not allowed for an own item, left out: allowed-tools, hooks"
  has "warning: custom/my-rules/agents/y.md: front matter not allowed for an own item, left out: permissionMode"
  ! grep -qE 'hooks|allowed-tools|command:' "$BASE/root/.claude/skills/custom-x/SKILL.md"; check "no hook in the skill copy" $?
  ! grep -q permissionMode "$BASE/root/.claude/agents/custom-y.md"; check "no permission mode in the agent copy" $?
  grep -qx 'model: claude-haiku-5-5' "$BASE/root/.claude/agents/custom-y.md"; check "allowed model kept" $?
}

test_config_legacy_custom_rules_still_read() {
  fixture
  mkdir -p "$BASE/root/custom/rules"
  echo company >"$BASE/root/custom/rules/company.md"
  run --quiet
  rc_is 0
  has "warning: custom/rules/ read in place of custom/my-rules/"
  present "$BASE/root/.claude/rules/custom-company.md" "legacy rule copied"
}

# When rules-config.py cannot run, the whole core loads with AGENTS.md as it is, and the setup still succeeds.
test_config_script_failure_loads_the_whole_core() {
  fixture
  rule frontend.md
  config '{"core": {"rules": {"exclude": ["frontend.md"]}}}'
  mkdir -p "$BASE/bin"
  cp "$SCRIPT" "$BASE/bin/setup-claude.sh"
  printf 'import sys\nsys.exit(1)\n' >"$BASE/bin/rules-config.py"
  OUT="$(HOME="$BASE/home" bash "$BASE/bin/setup-claude.sh" --root "$BASE/root" 2>&1)"
  RC=$?
  rc_is 0
  has "warning: scripts/rules-config.py failed"
  present "$BASE/root/.claude/rules/frontend.md" "whole core"
  cmp -s "$BASE/root/AGENTS.md" "$BASE/root/.claude/AGENTS.md"; check "AGENTS.md as it is" $?
}

# The session's environment (BR-6 of git-flow): with CLAUDE_ENV_FILE, the facade first on PATH, once per file, and
# nothing else (W-1 of 2026-12-05: no release to unset); never with --check, nothing without the variable.
env_run() { # env file, setup arguments...
  local file="$1"
  shift
  OUT="$(HOME="$BASE/home" CLAUDE_ENV_FILE="$file" bash "$SCRIPT" --root "$BASE/root" "$@" 2>&1)"
  RC=$?
}
FACADE="$(cd "$(dirname "$SCRIPT")" && pwd -P)/facade"

test_session_env_puts_the_facade_first() {
  fixture
  local file="$BASE/env.sh" got
  : >"$file"
  env_run "$file" --quiet
  rc_is 0
  same "$(grep -c . "$file")" 2 "the marker and the PATH line only"
  same "$(grep -c 'unset' "$file")" 0 "nothing unset"
  got="$(env -i HOME="$BASE/home" PATH=/usr/bin:/bin bash -c '. "$1"; printf "%s" "$PATH"' _ "$file")"
  same "$got" "$FACADE:/usr/bin:/bin" "sourced: the facade first"
  got="$(env -i HOME="$BASE/home" PATH="$FACADE:/usr/bin" bash -c '. "$1"; printf "%s" "$PATH"' _ "$file")"
  same "$got" "$FACADE:/usr/bin" "sourced again with the facade already there: not added twice"
  env_run "$file"
  env_run "$file" --quiet
  same "$(grep -c 'export PATH' "$file")" 1 "a second and third run add nothing"
  hasnt "warning"
}

test_session_env_with_check_or_without_the_variable_writes_nothing() {
  fixture
  local file="$BASE/env.sh"
  : >"$file"
  env_run "$file" --check
  same "$(wc -c <"$file" | tr -d ' ')" 0 "--check writes nothing"
  OUT="$(HOME="$BASE/home" env -u CLAUDE_ENV_FILE bash "$SCRIPT" --root "$BASE/root" 2>&1)"
  RC=$?
  rc_is 0
  absent "$BASE/root/.claude/env.sh" "no file without CLAUDE_ENV_FILE"
  env_run "$BASE/no-such-dir/env.sh"
  rc_is 0
  has "warning: could not write the session environment to CLAUDE_ENV_FILE"
}

# A copy of the script with no facade next to it: nothing written, with a warning; the facade back, the next run adds
# the marker and the PATH line.
test_session_env_without_the_facade_warns() {
  fixture
  local file="$BASE/env.sh"
  : >"$file"
  mkdir -p "$BASE/bin"
  cp "$SCRIPT" "$(dirname "$SCRIPT")/rules-config.py" "$BASE/bin/"
  OUT="$(HOME="$BASE/home" CLAUDE_ENV_FILE="$file" bash "$BASE/bin/setup-claude.sh" --root "$BASE/root" 2>&1)"
  RC=$?
  rc_is 0
  has "warning: the git facade is missing"
  same "$(grep -c . "$file")" 0 "nothing written"
  mkdir -p "$BASE/bin/facade"
  cp "$(dirname "$SCRIPT")/facade/git" "$BASE/bin/facade/git"
  chmod 755 "$BASE/bin/facade/git"
  OUT="$(HOME="$BASE/home" CLAUDE_ENV_FILE="$file" bash "$BASE/bin/setup-claude.sh" --root "$BASE/root" 2>&1)"
  RC=$?
  rc_is 0
  same "$(grep -c . "$file")" 2 "the facade back: the marker and the PATH line"
  same "$(grep -c "$BASE/bin/facade" "$file")" 1 "the PATH line names the facade"
  rm -rf "${BASE:?}/bin"
}

only=""
if [ "${1:-}" = "--only" ]; then
  [ $# -ge 2 ] || { echo "error: --only needs a test name" >&2; exit 2; }
  only="$2"
elif [ $# -gt 0 ]; then
  echo "usage: $0 [--only <test_name>]" >&2
  exit 2
fi
tests="$(declare -F | awk '{print $3}' | grep '^test_')"
[ -z "$only" ] || { echo "$tests" | grep -qx "$only" || { echo "error: no such test: $only" >&2; exit 2; }; tests="$only"; }
count=0
for t in $tests; do
  CURRENT="$t"
  "$t"
  count=$((count + 1))
done
if [ "$FAILED" -eq 0 ]; then echo "ok: $count tests"; else echo "failed: $FAILED checks"; exit 1; fi
