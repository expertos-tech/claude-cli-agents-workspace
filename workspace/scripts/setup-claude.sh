#!/usr/bin/env bash
# Generates the local .claude/ folder from the versioned sources in rules/agents/, rules/skills/, rules/*.md and
# AGENTS.md, with the rules configuration of the custom layer (custom/rules-config.json, custom/my-rules/) applied by
# scripts/rules-config.py.
set -euo pipefail

usage() {
  cat <<'USAGE'
Usage: scripts/setup-claude.sh [--check] [--quiet] [--custom-repo <url>] [--root <dir>] [--help]

Creates or syncs .claude/ (git-ignored) from rules/ and the custom layer (versioned):
  AGENTS.md                  -> .claude/AGENTS.md     (the effective one, which CLAUDE.md imports: a rule turned off
                                is no longer named, a replaced one points to its own file)
  rules/agents/*.md          -> .claude/agents/*.md   (stale agents removed)
  rules/agents/settings.json -> .claude/settings.json (plus, in its claudeMdExcludes, the absolute path of each
                                line of custom/claude-md-excludes.txt: instruction files a team keeps in a project,
                                which the workspace must not load; one path or glob relative to the workspace root
                                per line, inside projects/<repo>/ or custom/pocs/<poc>/ only, # and blank lines
                                ignored, any other line skipped with a warning; and, in its permissions.allow, after
                                the source's own and never twice, the core allow rules: edits in .work/clones/,
                                .work/requests/ and custom/requests/, the flows (flow.sh, but its free, which is
                                denied), execute-before-commit.sh, the record of a subagent (run-record.py), the
                                aiwp-cmds.sh commands open, status, push, up, down, index and record, exactly the three
                                pilot-mode.sh commands of /pilot (show, set auto, set assisted), the rename of
                                the session (scripts/session-rename.py) and the reads of the git flow
                                (python3 -I scripts/git-flow.py); deny and ask still win; and, when the workspace
                                holds scripts/components/ (an installation), env.AIWP_COMPONENTS set to its
                                absolute path, the components the product's command runs)
  rules/skills/<name>/**     -> .claude/skills/<name>/** (stale files removed)
  rules/*.md with `paths:`   -> .claude/rules/*.md    (path-scoped rules; a rule that loses its
                                front matter or is deleted makes its copy stale)
  custom/my-rules/*.md       -> .claude/rules/custom-*.md (every one: with `paths:` it loads by path,
                                without it loads in every session; a deleted source makes its copy stale)
  custom/my-rules/skills/<name>/ -> .claude/skills/custom-<name>/
  custom/my-rules/agents/<name>.md -> .claude/agents/custom-<name>.md (name: set to custom-<name>; an own skill or
                                agent keeps no front matter key that runs or allows anything: no hooks, no
                                permission mode, no tool grant)
custom/rules-config.json turns core rules, skills and agents off (core.<kind>.exclude) and replaces a core rule
with an own one (replace); the mandatory core of rules/manifest.json always loads, with a warning. A wrong
configuration never fails the setup: it warns and the rest loads (python3 -I -B scripts/rules-config.py --help).
custom/ is the custom layer: a git repo of its own, ignored by the workspace repo, with what belongs to
one company and its projects. Name no rule of rules/ custom-*.md: that prefix is the custom layer's.
custom/, when it is a git repo of its own, gets the merge driver of the index in its own git config (merge.aiwp-index,
naming scripts/index.py of this workspace by its absolute path: python3 -I -B scripts/index.py --help, "The merge
driver"), written again when it differs; not with --check, and a failure only warns.
An installation (a workspace holding scripts/components/) gets, once per run, what the old work-branch command left
pending migrated into the records of the unified one (python3 -I -B scripts/aiwp-legacy.py --help, migrate); not with
--check, not inside a Claude Code session (CLAUDECODE set), and a failure only warns.
Personal overrides belong in .claude/settings.local.json (never touched); .claude/pilot-mode, the default pilot
mode of the installation (scripts/pilot-mode.sh), and .claude/workspace-tag, the tag its session names carry
(scripts/workspace-tag.py), are never touched either.
The session's environment (git-flow BR-6): when Claude Code gives the hook CLAUDE_ENV_FILE (the file it sources
before each command of the session, the person's ! commands included), the run appends, once per file, the git
facade (scripts/facade/git, next to this script) first on PATH. Not with --check.
Where deletion is not allowed (Cowork folders), stale files move to .claude/.removed/.

Options:
  --check        Do not write. Exit 1 if .claude/ is missing or out of sync.
  --quiet        Print only what needs attention (the SessionStart hook runs it this way).
  --custom-repo <url>
                 Clone that git repo into custom/ when the folder is missing. Without it, a terminal run
                 asks for the URL; a run with no terminal prints one attention: line and goes on.
  --root <dir>   Workspace root. Default: parent of this script's folder.
  --help         Show this help.

Example:
  scripts/setup-claude.sh --check || scripts/setup-claude.sh
USAGE
}

# The core allow rules, added to permissions.allow of every generated .claude/settings.json, after the source's own
# and never twice: the autonomous work of /request edits its clone in .work/clones/ and runs the border commands of
# aiwp-cmds.sh with no prompt. Generated here, not written in rules/agents/settings.json, so they are part of the
# mandatory core that no configuration removes; a deny or ask rule still wins (Claude Code checks deny, ask, allow).
# close stays out on purpose: a wildcard cannot leave out --discard. /pilot reads and writes the default pilot mode with
# the three exact pilot-mode.sh commands below, never a wildcard: anything else (set manual included) still asks. The
# skills rename the session with scripts/session-rename.py, whose workspace is always the folder above its scripts/ (it
# has no option to name another): whatever the arguments, it writes only .history/session-names/ of this workspace
# and reads a request file only inside it. scripts/git-flow.py, which the skills and the session ask for the flow (the
# type and base of a branch, its table), only reads. aiwp-cmds.sh index runs scripts/index.py on custom/ only (its
# --root given once by the wrapper, a second one refused): it reads and moves the requests and plans of custom/ and
# writes their index.json files, never anything outside custom/, never git. aiwp-cmds.sh drop and archive move
# requests and plans of custom/ to its archive/ through that script, then commit and push only those paths of
# custom/ (a drop: the move, then its reason and substitute), refusing a request whose work is open. aiwp-cmds.sh
# merged (/merge step 8) moves the request of a clone phase 2 merged to dev/ with its Execution block and the sha
# phase 1 judged, in one commit of custom/ checked by index.py shape (that file and that entry only), then pushes it.
# aiwp-cmds.sh record prints the record of a work branch (its keys in the clone's git config); its write form
# (key=value) is refused by guard-bash (RECORD_WRITE_REASON), so the allowed rule only reads.
# flow.sh runs the flows of /request, /merge and /new-request: each step authorizes what it runs (the tests of its list,
# the commit of the clone, the Docker copy of the work), with a token only the program gives; the gate of a merge still
# needs the person's typed order, and free, the release of a flow, is denied in rules/agents/settings.json: only the
# person runs it. A test runs the code of the work, as aiwp-cmds.sh run does. The drafts of .work/requests/ and the
# requests of custom/requests/ are written by the steps of those flows. run-record.py agent and agent-end only record a
# subagent for the footer; execute-before-commit.sh only reads.
core_allow=(
  "Edit(/.work/clones/**)"
  "Edit(/.work/requests/**)"
  "Edit(/custom/requests/**)"
  "Bash(bash scripts/flow.sh *)"
  "Bash(bash scripts/execute-before-commit.sh *)"
  "Bash(python3 -I -B scripts/run-record.py agent *)"
  "Bash(python3 -I -B scripts/run-record.py agent-end *)"
  "Bash(bash scripts/aiwp-cmds.sh open *)"
  "Bash(bash scripts/aiwp-cmds.sh status)"
  "Bash(bash scripts/aiwp-cmds.sh status *)"
  "Bash(bash scripts/aiwp-cmds.sh push *)"
  "Bash(bash scripts/aiwp-cmds.sh up *)"
  "Bash(bash scripts/aiwp-cmds.sh down *)"
  "Bash(bash scripts/aiwp-cmds.sh index *)"
  "Bash(bash scripts/aiwp-cmds.sh merged *)"
  "Bash(bash scripts/aiwp-cmds.sh drop *)"
  "Bash(bash scripts/aiwp-cmds.sh archive)"
  "Bash(bash scripts/aiwp-cmds.sh archive *)"
  "Bash(bash scripts/aiwp-cmds.sh record *)"
  "Bash(bash scripts/pilot-mode.sh show)"
  "Bash(bash scripts/pilot-mode.sh set auto)"
  "Bash(bash scripts/pilot-mode.sh set assisted)"
  "Bash(python3 -I -B scripts/session-rename.py *)"
  "Bash(python3 -I scripts/git-flow.py *)"
)

check=0
quiet=0
custom_repo=""
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

while [ $# -gt 0 ]; do
  case "$1" in
    --check) check=1 ;;
    --quiet) quiet=1 ;;
    --custom-repo)
      [ $# -ge 2 ] || { echo "error: --custom-repo needs a value" >&2; exit 2; }
      custom_repo="$2"
      shift ;;
    --root)
      [ $# -ge 2 ] || { echo "error: --root needs a value" >&2; exit 2; }
      root="$(cd "$2" 2>/dev/null && pwd)" || { echo "error: --root is not a folder: $2" >&2; exit 2; }
      shift ;;
    --help|-h) usage; exit 0 ;;
    *) echo "error: unknown option: $1" >&2; usage >&2; exit 2 ;;
  esac
  shift
done

# --quiet: the run prints only the lines that need the human (attention: and warning lines).
if [ "$quiet" -eq 1 ] && [ -z "${SETUP_CLAUDE_FILTERED:-}" ]; then
  args=(--quiet --root "$root")
  [ "$check" -eq 0 ] || args+=(--check)
  [ -z "$custom_repo" ] || args+=(--custom-repo "$custom_repo")
  rc=0
  out="$(SETUP_CLAUDE_FILTERED=1 bash "${BASH_SOURCE[0]}" "${args[@]}" 2>&1)" || rc=$?
  printf '%s\n' "$out" | grep -E '^(attention|warning|error|cloned):' || true
  exit "$rc"
fi

src="$root/rules/agents"
dst="$root/.claude"
[ -d "$src" ] || { echo "error: source folder not found: $src" >&2; exit 2; }

drift=0

# The custom layer lives in custom/, a git repo of its own that the workspace repo ignores. When the folder is
# missing: clones the repo given with --custom-repo, else asks for its URL on a terminal, else says how to get it.
# Runs before the sync, so a fresh clone is copied in the same run. A folder that exists is never touched, and a
# failed clone never fails the setup.
setup_custom_repo() {
  local dir="$root/custom" url="$custom_repo"
  [ ! -e "$dir" ] || return 0
  [ "$check" -eq 0 ] || { echo "attention: custom/ is missing; run scripts/setup-claude.sh on a terminal to clone it"; return 0; }
  if [ -z "$url" ] && [ -t 0 ] && [ -t 1 ]; then
    printf 'custom/ is missing. Git URL of the custom layer repo (empty to skip): '
    IFS= read -r url || url=""
  fi
  if [ -z "$url" ]; then
    echo "attention: custom/ is missing; run scripts/setup-claude.sh --custom-repo <url>, or on a terminal to be asked"
    return 0
  fi
  if git clone -q -- "$url" "$dir" 2>&1; then
    echo "cloned: custom/"
  else
    echo "attention: could not clone the custom layer repo into custom/"
  fi
}

setup_custom_repo

# The merge driver of the index in custom/, a git repo of its own that holds the index of the requests and plans: its
# own git config names scripts/index.py of this workspace by its absolute path (scripts/lib/index-driver.sh), written
# again when the workspace moved. Not with --check; a failure only warns.
setup_custom_driver() {
  local dir="$root/custom" here
  [ "$check" -eq 0 ] && [ -d "$dir" ] || return 0
  [ "$(git -C "$dir" rev-parse --show-toplevel 2>/dev/null)" = "$(cd "$dir" && pwd -P)" ] || return 0
  here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
  # shellcheck source=/dev/null
  { [ -r "$here/lib/index-driver.sh" ] && . "$here/lib/index-driver.sh" && index_driver_configure "$dir" "$here/index.py"; } ||
    echo "warning: the merge driver of the index could not be configured in custom/: a merge of its index.json would be refused by the gate until it is" >&2
}

setup_custom_driver

# What the old work-branch command left half done, kept for the unified one: the ways down its adoptions of qa left
# pending are migrated into the components' records (scripts/aiwp-legacy.py migrate, idempotent), once per run, with the
# components of this installation (scripts/components/); not with --check, not inside a Claude Code session, and not in
# the repository layout (no scripts/components/). A failure only warns: the old files stay, and the next run tries
# again.
migrate_legacy() {
  local components="$root/scripts/components" here
  [ "$check" -eq 0 ] && [ -z "${CLAUDECODE:-}" ] && [ -d "$components" ] || return 0
  here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
  [ -f "$here/aiwp-legacy.py" ] || return 0
  python3 -I -B "$here/aiwp-legacy.py" migrate --root "$root" --components "$components" ||
    echo "warning: what the old command left pending could not all be migrated (above); the next run of scripts/setup-claude.sh tries again" >&2
}

migrate_legacy

# The rules configuration: scripts/rules-config.py writes into a staging folder the effective AGENTS.md, the own
# items of custom/my-rules/ (custom-*) and the list of core items that must not load. When it cannot run, the whole
# core loads, AGENTS.md as it is, and no own item.
stage="$(mktemp -d)"
trap 'rm -rf "$stage"' EXIT
if ! python3 -I -B "$(dirname "${BASH_SOURCE[0]}")/rules-config.py" --root "$root" build --out "$stage"; then
  echo "warning: scripts/rules-config.py failed: the whole core loads, without the own rules of custom/my-rules/" >&2
  rm -rf "${stage:?}"/* 2>/dev/null || true
  [ ! -f "$root/AGENTS.md" ] || cp "$root/AGENTS.md" "$stage/AGENTS.md"
  : >"$stage/skip"
fi
[ -f "$stage/skip" ] || : >"$stage/skip"

# Succeeds when the core item $2 of kind $1 (rules, skills, agents) must not load.
skipped() {
  grep -qxF -- "$1 $2" "$stage/skip"
}

# Removes a stale generated file; where deletion is not allowed (Cowork folders), moves it to .claude/.removed/.
remove_stale() {
  local f="$1" rel="${1#"$dst"/}"
  if rm "$f" 2>/dev/null; then
    echo "removed: ${f#"$root"/}"
    return 0
  fi
  mkdir -p "$dst/.removed/$(dirname "$rel")"
  mv "$f" "$dst/.removed/$rel.$(date +%Y%m%d%H%M%S).$$"
  echo "moved aside (deletion not allowed): ${f#"$root"/} -> .claude/.removed/"
}

# Reports or applies one file copy; sets drift when the target is missing or differs.
sync_file() {
  local from="$1" to="$2"
  if [ -f "$to" ] && cmp -s "$from" "$to"; then
    return 0
  fi
  drift=1
  if [ "$check" -eq 1 ]; then
    echo "out of sync: ${to#"$root"/}"
  else
    # The source is read-only in an installed workspace (444): the copy is made writable, and an old copy is
    # removed first, so the next sync can replace it.
    mkdir -p "$(dirname "$to")"
    rm -f "$to"
    cp "$from" "$to"
    chmod u+w "$to"
    echo "written: ${to#"$root"/}"
  fi
}

if [ -f "$stage/AGENTS.md" ]; then
  sync_file "$stage/AGENTS.md" "$dst/AGENTS.md"
fi

for f in "$src"/*.md; do
  [ -e "$f" ] || continue
  name="$(basename "$f")"
  case "$name" in
    custom-*) echo "warning: rules/agents/$name not copied: the custom- prefix belongs to the custom layer" >&2; continue ;;
  esac
  skipped agents "${name%.md}" && continue
  sync_file "$f" "$dst/agents/$name"
done

for f in "$stage/agents"/*.md; do
  [ -e "$f" ] || continue
  sync_file "$f" "$dst/agents/$(basename "$f")"
done

# Succeeds when the generated agent file name $1 has a source: an own agent in the staging folder, or a core agent
# that loads.
agent_has_source() {
  case "$1" in
    custom-*) [ -f "$stage/agents/$1" ] ;;
    *) [ -f "$src/$1" ] && ! skipped agents "${1%.md}" ;;
  esac
}

if [ -d "$dst/agents" ]; then
  for f in "$dst/agents"/*.md; do
    [ -e "$f" ] || continue
    if ! agent_has_source "$(basename "$f")"; then
      drift=1
      if [ "$check" -eq 1 ]; then
        echo "stale: ${f#"$root"/}"
      else
        remove_stale "$f"
      fi
    fi
  done
fi

skills_src="$root/rules/skills"
skills_dst="$dst/skills"

if [ -d "$skills_src" ]; then
  while IFS= read -r f; do
    rel="${f#"$skills_src"/}"
    case "$rel" in
      custom-*) echo "warning: rules/skills/$rel not copied: the custom- prefix belongs to the custom layer" >&2; continue ;;
    esac
    skipped skills "${rel%%/*}" && continue
    sync_file "$f" "$skills_dst/$rel"
  done < <(find "$skills_src" -type f ! -name '.DS_Store' | sort)
fi

if [ -d "$stage/skills" ]; then
  while IFS= read -r f; do
    sync_file "$f" "$skills_dst/${f#"$stage/skills"/}"
  done < <(find "$stage/skills" -type f | sort)
fi

# Succeeds when the generated skill file $1 (relative to .claude/skills/) has a source: an own skill in the staging
# folder, or a core skill that loads.
skill_has_source() {
  case "$1" in
    custom-*) [ -f "$stage/skills/$1" ] ;;
    *) [ -f "$skills_src/$1" ] && ! skipped skills "${1%%/*}" ;;
  esac
}

if [ -d "$skills_dst" ]; then
  while IFS= read -r f; do
    if ! skill_has_source "${f#"$skills_dst"/}"; then
      drift=1
      if [ "$check" -eq 1 ]; then
        echo "stale: ${f#"$root"/}"
      else
        remove_stale "$f"
      fi
    fi
  done < <(find "$skills_dst" -type f ! -name '.DS_Store' | sort)
  if [ "$check" -eq 0 ]; then
    find "$skills_dst" -mindepth 1 -type d -empty -delete 2>/dev/null || true
  fi
fi

# Succeeds when the file opens with a YAML front matter block (first line ---) holding a paths: field.
has_paths_front_matter() {
  local line first=1
  while IFS= read -r line || [ -n "$line" ]; do
    if [ "$first" -eq 1 ]; then
      [ "$line" = "---" ] || return 1
      first=0
    elif [ "$line" = "---" ]; then
      return 1
    elif [ "${line#paths:}" != "$line" ]; then
      return 0
    fi
  done <"$1"
  return 1
}

rules_src="$root/rules"
rules_dst="$dst/rules"

for f in "$rules_src"/*.md; do
  [ -e "$f" ] || continue
  case "$(basename "$f")" in
    custom-*) echo "warning: rules/$(basename "$f") not copied: the custom- prefix belongs to the custom layer" >&2; continue ;;
  esac
  has_paths_front_matter "$f" || continue
  skipped rules "$(basename "$f")" && continue
  sync_file "$f" "$rules_dst/$(basename "$f")"
done

if [ -d "$rules_dst" ]; then
  for f in "$rules_dst"/*.md; do
    [ -e "$f" ] || continue
    case "$(basename "$f")" in custom-*) continue ;; esac
    if [ ! -f "$rules_src/$(basename "$f")" ] || ! has_paths_front_matter "$rules_src/$(basename "$f")" ||
      skipped rules "$(basename "$f")"; then
      drift=1
      if [ "$check" -eq 1 ]; then
        echo "stale: ${f#"$root"/}"
      else
        remove_stale "$f"
      fi
    fi
  done
fi

# The custom layer's rules, from the staging folder: every own rule of custom/my-rules/<name>.md is
# .claude/rules/custom-<name>.md there, and so is a replacement of a core rule that loads by path.
for f in "$stage/rules"/custom-*.md; do
  [ -e "$f" ] || continue
  sync_file "$f" "$rules_dst/$(basename "$f")"
done

for f in "$rules_dst"/custom-*.md; do
  [ -e "$f" ] || continue
  name="$(basename "$f")"
  if [ ! -f "$stage/rules/$name" ]; then
    drift=1
    if [ "$check" -eq 1 ]; then
      echo "stale: ${f#"$root"/}"
    else
      remove_stale "$f"
    fi
  fi
done

# Prints the settings with the core allow rules added to permissions.allow, env.AIWP_COMPONENTS set to the absolute
# path of scripts/components/ when the workspace holds it (an installation: the components the product's command runs;
# the repository layout has none and gets nothing), and, when a file is given in $2, the claudeMdExcludes of
# custom/claude-md-excludes.txt added, as absolute patterns (the form Claude Code matches), for the root as given and,
# when it differs, as resolved.
merged_settings() {
  local components=""
  if [ -d "$root/scripts/components" ]; then components="$root/scripts/components"; fi
  python3 -I - "$1" "$2" "$root" "$components" "${core_allow[@]}" <<'PY_EXCLUDES'
import json
import os
import sys

settings_path, excludes_path, root, components = sys.argv[1:5]
try:
    with open(settings_path, encoding='utf-8') as handle:
        settings = json.load(handle)
except (OSError, ValueError) as error:
    sys.exit(f'warning: rules/agents/settings.json cannot be read: {error}')
if not isinstance(settings, dict):
    sys.exit('warning: rules/agents/settings.json is not a JSON object')
permissions = settings.get('permissions')
if not isinstance(permissions, dict):
    permissions = settings['permissions'] = {}
allow = permissions.get('allow')
allow = list(allow) if isinstance(allow, list) else []
allow.extend(rule for rule in dict.fromkeys(sys.argv[5:]) if rule not in allow)
permissions['allow'] = allow
if components:
    env = settings.get('env')
    if not isinstance(env, dict):
        env = settings['env'] = {}
    env['AIWP_COMPONENTS'] = components
if not excludes_path:
    print(json.dumps(settings, indent=2, ensure_ascii=False))
    sys.exit(0)
roots = [root] + ([os.path.realpath(root)] if os.path.realpath(root) != root else [])
patterns = list(settings.get('claudeMdExcludes') or [])
with open(excludes_path, encoding='utf-8') as handle:
    for raw in handle:
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        parts = line.split('/')
        if '..' in parts or parts[0] not in ('projects', 'custom') or (parts[0] == 'custom' and parts[1:2] != ['pocs']):
            print(
                f'warning: custom/claude-md-excludes.txt: skipped, not inside projects/ or custom/pocs/: {line}',
                file=sys.stderr,
            )
            continue
        if len(parts) < (3 if parts[0] == 'projects' else 4) or '*' in ''.join(parts[: (2 if parts[0] == 'projects' else 3)]):
            print(f'warning: custom/claude-md-excludes.txt: skipped, it names no file of one project: {line}', file=sys.stderr)
            continue
        for base in roots:
            pattern = os.path.join(base, line)
            if pattern not in patterns:
                patterns.append(pattern)
settings['claudeMdExcludes'] = patterns
print(json.dumps(settings, indent=2, ensure_ascii=False))
PY_EXCLUDES
}

if [ -f "$src/settings.json" ]; then
  settings_from="$src/settings.json"
  excludes_file="$root/custom/claude-md-excludes.txt"
  [ -f "$excludes_file" ] && [ ! -L "$excludes_file" ] || excludes_file=""
  merged_file="$stage/settings.json"
  if merged_settings "$src/settings.json" "$excludes_file" >"$merged_file"; then
    settings_from="$merged_file"
  else
    echo "warning: .claude/settings.json could not be generated with the core allow rules and custom/claude-md-excludes.txt; copied as it is" >&2
  fi
  sync_file "$settings_from" "$dst/settings.json"
fi

# Installs a user-scope mod once: an existing copy or registration is never changed.
# Args: name, label (for warnings), source folder.
install_user_mod() {
  local name="$1" label="$2" plugin="$3" mod="${HOME:-}/.claude/mods/$1"
  [ -n "${HOME:-}" ] && [ -d "$plugin" ] || return 0
  if [ ! -e "$mod" ]; then
    drift=1
    if [ "$check" -eq 1 ]; then
      echo "out of sync: ~/.claude/mods/$name"
    else
      { mkdir -p "$mod" && cp -R "$plugin/." "$mod/" && chmod -R u+w "$mod" && echo "written: ~/.claude/mods/$name"; } ||
        echo "warning: could not copy the $label" >&2
    fi
  fi
  python3 -I - "$HOME/.claude/settings.json" "$check" "$name" "$label" <<'PY_REGISTER' || drift=1
import json, os, sys
path, check, name, label = sys.argv[1], sys.argv[2] == '1', sys.argv[3], sys.argv[4]
entry = f'~/.claude/mods/{name}'
backup_path = f'{path}.bak.{name}'
try:
    data = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
    current = data.setdefault('env', {}).get('CLAUDE_CODE_PLUGIN_DIRS', '')
    if entry in current.split(':'):
        sys.exit(0)
    if check:
        print('out of sync: ~/.claude/settings.json')
        sys.exit(1)
    data['env']['CLAUDE_CODE_PLUGIN_DIRS'] = f'{current}:{entry}' if current else entry
    text = json.dumps(data, indent=2, ensure_ascii=False) + '\n'
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.exists(path) and not os.path.exists(backup_path):
        mode = os.stat(path).st_mode & 0o777
        backup = os.open(backup_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)
        with open(path, 'rb') as src, os.fdopen(backup, 'wb') as dst:
            dst.write(src.read())
    with open(path, 'w', encoding='utf-8') as out:
        out.write(text)
    print('written: ~/.claude/settings.json')
except (OSError, ValueError, AttributeError, TypeError) as error:
    print(f'warning: {label} not registered in {path}: {error}', file=sys.stderr)
PY_REGISTER
}

install_user_mod fable-alert "Fable alert" "$root/tools/fable-alert/plugin"

# The session's environment (BR-6 of git-flow): Claude Code sources CLAUDE_ENV_FILE before every command of the
# session, ! commands included, and recreates it on startup, clear and resume. Appends, once per file, the git facade
# first on PATH, which only a session has. A missing facade warns and writes nothing, so a later run with the facade
# back still adds it (a marker alone would keep it out until Claude Code recreates the file).
write_session_env() {
  local file="${CLAUDE_ENV_FILE:-}" facade marker="# aiwp: the git flow of the session (scripts/setup-claude.sh)"
  [ -n "$file" ] && [ "$check" -eq 0 ] || return 0
  facade="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)/facade"
  if [ ! -x "$facade/git" ]; then
    echo "warning: the git facade is missing ($facade/git): the session's git runs without it" >&2
    return 0
  fi
  ! grep -qxF "$marker" "$file" 2>/dev/null || return 0
  {
    printf '%s\n' "$marker"
    # shellcheck disable=SC2016  # $PATH is expanded by the session's shell when it sources the file
    printf 'case ":$PATH:" in *:%q:*) ;; *) export PATH=%q:"$PATH" ;; esac\n' "$facade" "$facade"
  } >>"$file" || { echo "warning: could not write the session environment to CLAUDE_ENV_FILE ($file)" >&2; return 0; }
}

write_session_env

if [ "$check" -eq 1 ] && [ "$drift" -eq 1 ]; then
  echo "result: .claude/ out of sync; run scripts/setup-claude.sh"
  exit 1
fi
[ "$quiet" -eq 1 ] || echo "result: .claude/ in sync"
