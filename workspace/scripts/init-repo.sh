#!/usr/bin/env bash
# Creates a project repo in projects/, or a POC or a tool of your own in the custom layer, a folder of the repository of
# its type (custom/pocs/, custom/tools/), with base files. Nothing is ever written in the core: tools/ holds the
# product's tools.
# shellcheck source-path=SCRIPTDIR
set -euo pipefail

# Prints the help text.
usage() {
  cat <<'USAGE'
Usage: scripts/init-repo.sh --type <project|poc|tool> --name <kebab-name> [--parent <folder>[/<folder>...]]
                           [--work <work>] [--help]

  project  projects/<name>/ as an independent git repo (README, CHANGELOG, docs/, .gitignore).
           With --parent: projects/<parent>/<name>/ is the repo, at any depth. Any layout is accepted: the folders
           of <parent> stay as they are (plain folders, or repos: a repo may hold others). Where a project goes is
           the human's decision. Inside a repo, a nested: line names it and says whether it ignores the new repo
           (its .gitignore; the developer's choice: not ignored, it shows there as untracked).
  --client <kebab-name>  same as --parent with a single folder.
  poc      custom/pocs/<name>/, with a hypothesis README and CHANGELOG, and its row in custom/pocs/README.md. The
           README of a POC and of a tool has a "## How to test" whose fenced block holds a placeholder comment: the
           person replaces it with the command the gate runs; the gate skips a new item that still holds it, saying
           so, and refuses it once the item is on developer (scripts/aiwp-gate.sh --help).
  tool     custom/tools/<name>/, a tool of your own, with README and CHANGELOG, and its row in custom/tools/README.md.
           tools/ of the root holds the product's tools: read-only in an installed workspace, never written here.
  poc and tool are folders of the repository of their type (rules/rules.md "Custom layer"): custom/pocs/ is one git
           repository holding every POC, custom/tools/ one holding every tool, each ignored by custom/ (its line
           /pocs/ or /tools/ in custom/.gitignore). Names down and ai-workspace-migration are refused (exit 2): an
           item's tags read <name>/vX.Y.Z.
           - The first item of a type makes that repository: its files, the type index README.md and, when missing,
             its .gitignore are written in custom/<type>/, then scripts/custom-repos.sh apply custom/<type> makes it
             one repository, on main with developer on the same commit and checked out, holding the history of the
             folder in custom/ and one commit of what is on disk, the line committed by path in custom/. custom/
             must be a repo of its own with a commit, on a branch, its .gitignore with no change uncommitted, and no
             stop reason (custom-repos.sh plan): else exit 1, nothing created. No remote: the person gives it one.
           - Every later item goes in through a work clone, never a commit on developer: bash scripts/aiwp-cmds.sh
             open <branch> custom/<type> --work <work> (<work> from --work, else <yyyy-mm-dd>-new-<poc|tool>-<name>;
             <branch> feat/new-<poc|tool>-<name> when the clone is new, else the branch its record names), the files
             and the index row written in the clone, one commit "feat(<name>): initial structure" there (pushed by the
             clone's hook); it prints "path: <clone>" and "next: /merge takes custom/<type>/<name> into developer".
             The item is then worked in that clone.
           - An older workspace whose custom/<type>/<name> is a repository of its own (a legacy item repository,
             until aiwp update brings it into the repository of its type): only its missing base files and row.
  --work <work>  poc and tool only (else exit 2): the work of the clone of a later item, <yyyy-mm-dd>-<kebab-slug>.

A project's row goes to custom/projects.md, the project index of the custom layer. No such file: the project is still
created, and an attention: line says the row is missing.

The README.md of a project and of a POC starts with the marker of the workspace version,
<!-- AI-WORKSPACE-PROJECT <VERSION> -->, so the new item is a workspace project from the start
(scripts/aiwp-project-state.sh). No readable VERSION: exit 1, nothing created.

Idempotent: existing files are never overwritten. Prints created paths only. The index row goes right below the last
row of the index's first table (at the end when it has none), once per name. A POC or tool already on developer of
the repository of its type: nothing written, no commit ("already: custom/<type>/<name>").

Exit 1 (nothing created) when: custom/ is missing or not a repo of its own (poc, tool); the first item of a type and
custom/ with no commit, not on a branch, with changes to its .gitignore not committed, or with a stop reason; or the
item is ignored (by the repository of its type, or before it exists by the custom layer: custom/pocs/.gitignore keeps
excluded POCs out). Exit 1 too when the repository of the type could not be made (custom-repos.sh apply says why and
puts custom/ back) or the clone could not be opened. Exit 2 on usage errors.

Example:
  bash scripts/init-repo.sh --type project --name billing-api
  bash scripts/init-repo.sh --type project --parent acme --name billing-api
  bash scripts/init-repo.sh --type project --parent billing --name billing-api   # billing/ may be a repo itself
  bash scripts/init-repo.sh --type tool --name log-viewer
  bash scripts/init-repo.sh --type poc --name cache-test --work 2026-12-27-cache-test
USAGE
}

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
[ -r "$root/scripts/lib/projects.sh" ] || { echo "error: scripts/lib/projects.sh not found" >&2; exit 2; }
# shellcheck source=lib/projects.sh
. "$root/scripts/lib/projects.sh"
type=""
parent_flag=""
name=""
parent=""
outer=""
work=""

while [ $# -gt 0 ]; do
  case "$1" in
    --type|--name|--parent|--client|--work)
      [ $# -ge 2 ] || { echo "error: $1 needs a value" >&2; exit 2; }
      case "$1" in
        --type) type="$2" ;;
        --name) name="$2" ;;
        --work) work="$2" ;;
        --parent|--client) projects_set_parent "$1" "$2" || exit 2 ;;
      esac
      shift ;;
    --help|-h) usage; exit 0 ;;
    *) echo "error: unknown option: $1" >&2; usage >&2; exit 2 ;;
  esac
  shift
done

case "$type" in project|poc|tool) ;; *) echo "error: --type must be project, poc or tool" >&2; exit 2 ;; esac
[[ "$name" =~ ^[a-z0-9]+(-[a-z0-9]+)*$ ]] || { echo "error: --name must be kebab-case" >&2; exit 2; }
if [ -n "$parent" ]; then
  [ "$type" = "project" ] || { echo "error: $parent_flag is valid only with --type project" >&2; exit 2; }
fi
if [ -n "$work" ]; then
  [ "$type" != "project" ] || { echo "error: --work is valid only with --type poc or tool" >&2; exit 2; }
  [[ "$work" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9]+(-[a-z0-9]+)*$ ]] ||
    { echo "error: --work must be <yyyy-mm-dd>-<kebab-slug>: $work" >&2; exit 2; }
fi
case "$type:$name" in
  poc:down | tool:down | poc:ai-workspace-migration | tool:ai-workspace-migration)
    echo "error: --name $name is reserved: an item's tags read <name>/vX.Y.Z, and $name/ would read as a tag of the flow" >&2
    exit 2
    ;;
esac
command -v git >/dev/null 2>&1 || { echo "error: git not found" >&2; exit 2; }

out="$root"
today="$(date +%Y-%m-%d)"
version="$(tr -d '[:space:]' <"$root/VERSION" 2>/dev/null || true)"
if [ "$type" != tool ] && ! [[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
  echo "error: VERSION of the workspace is missing or not x.y.z: the marker of a new $type needs it" >&2
  exit 1
fi
marker="<!-- AI-WORKSPACE-PROJECT $version -->"

# Writes stdin to a file only when it does not exist yet.
write_new() {
  local file="$1"
  if [ -e "$file" ]; then
    cat >/dev/null
    return 0
  fi
  mkdir -p "$(dirname "$file")"
  cat >"$file"
  file="${file#"$out"/}"
  echo "created: ${file#"$root"/}"
}

# Initializes a git repo with main as the default branch when the folder is not one yet.
init_git() {
  local dir="$1"
  [ -e "$dir/.git" ] && return 0
  mkdir -p "$dir"
  git -C "$dir" init -q
  git -C "$dir" symbolic-ref HEAD refs/heads/main
  echo "git init: ${dir#"$root"/}"
}

# Writes the default .gitignore of a new repo.
write_gitignore() {
  write_new "$1/.gitignore" <<'GI'
.env
**/.env
**/.terraform/
*.tfstate
*.tfstate.*
*.tfplan
coverage/
GI
}

# Writes a CHANGELOG.md with an Unreleased section.
write_changelog() {
  write_new "$1/CHANGELOG.md" <<CL
# Changelog

Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), versions in [SemVer](https://semver.org/).

## [Unreleased]

### Added

- Initial structure ($today).
CL
}

# Adds a row to an index file unless a row for the key is there: right below the last row of its first table, or at
# the end when the file has no table. Text after the table stays where it is.
index_row() {
  local file="$1" key="$2" row="$3" tmp
  grep -q -F "| $key |" "$file" && return 0
  tmp="$(mktemp)"
  ROW="$row" awk '
    !done && /^\|/ { in_table = 1; print; next }
    !done && in_table { print ENVIRON["ROW"]; done = 1 }
    { print }
    END { if (!done) print ENVIRON["ROW"] }
  ' "$file" >"$tmp"
  cat "$tmp" >"$file"
  rm -f "$tmp"
  file="${file#"$out"/}"
  echo "indexed: ${file#"$root"/}"
}

if [ "$type" = "project" ]; then
  label="${parent:+$parent/}$name"
  dir="$root/projects/$label"
  init_git "$dir"
  if outer="$(projects_repo_above "$root" "projects/$label")"; then
    if git -C "$root/$outer" check-ignore -q -- "${dir#"$root/$outer"/}/" 2>/dev/null; then
      echo "nested: projects/$label is a repo inside the repo $outer, which ignores it"
    else
      echo "nested: projects/$label is a repo inside the repo $outer, which does not ignore it (your choice: its .gitignore)"
    fi
  fi
  write_gitignore "$dir"
  write_changelog "$dir"
  write_new "$dir/README.md" <<RM
$marker
# $name

## What it is

## How to run

## How to test

## How to deploy
RM
  write_new "$dir/docs/README.md" <<DR
# $name documentation

| Page | Content |
| --- | --- |
| overview.md | What it is, why it exists, users and scope |
| architecture.md | Components, flows and diagram |
| decisions.md | The single decisions file: how it works, implementation strategy, stack; each later decision in a `## D-n <title>` section, adjustments in its change history |
| operations.md | Configuration, deployment, rollback, monitoring |
| costs.md | Monthly cloud cost, method, assumptions and recommendation |
DR
  index="$root/custom/projects.md"
  if [ -f "$index" ]; then
    index_row "$index" "$label" "| $label | | |"
  else
    echo "attention: custom/projects.md not found: add the row of $label to the project index of the custom layer"
  fi
  exit 0
fi

# poc and tool: a folder of the repository of its type (custom/pocs/, custom/tools/).
[ -d "$root/custom" ] || { echo "error: custom/ not found: a $type lives in the custom layer (custom/${type}s/)" >&2; exit 1; }
[ "$(cd "$root/custom" && git rev-parse --show-toplevel 2>/dev/null)" = "$(cd "$root/custom" && pwd -P)" ] ||
  { echo "error: custom/ is not a git repo of its own: set up the custom layer there (aiwp new)" >&2; exit 1; }
typedir="$root/custom/${type}s"
item="${type}s/$name"
# The route: the clone of the type repository (it exists), the legacy item repository (an older core), or the birth.
route=birth
if [ -e "$typedir/.git" ] && [ "$(git -C "$typedir" rev-parse --show-toplevel 2>/dev/null)" = "$(cd "$typedir" && pwd -P)" ]; then
  route=clone
elif [ -e "$typedir/$name/.git" ] && grep -qxF -- "/$item/" "$root/custom/.gitignore" 2>/dev/null; then
  route=legacy
fi
# Refuse ignored destinations (custom/pocs/.gitignore keeps excluded POCs out) before writing any file or row.
if [ "$route" = clone ]; then
  if git -C "$typedir" check-ignore -q -- "$name/"; then
    echo "error: custom/$item is ignored by the repository custom/${type}s and outside this workspace" >&2
    exit 1
  fi
  if git -C "$typedir" cat-file -e "refs/heads/developer:$name" 2>/dev/null; then
    echo "already: custom/$item"
    exit 0
  fi
elif [ "$route" = birth ] && custom_item_outside "$root" "${type}s" "$name"; then
  echo "error: custom/$item is ignored and outside this workspace" >&2
  exit 1
fi
if [ "$route" = clone ]; then
  # A later item: the work clone of the type repository, never a commit on its developer.
  [ -n "$work" ] || work="$today-new-$type-$name"
  # A clone open already is reused on the branch its record names (read with no write: --dry-run); a new one gets
  # feat/new-<poc|tool>-<name>.
  branch=""
  if [ -e "$root/.work/clones/$work/custom--${type}s" ]; then
    branch="$(bash "$root/scripts/aiwp-cmds.sh" --dry-run record "$work/custom--${type}s" 2>/dev/null |
      sed -n 's/^branch=//p' | head -n 1)" || branch=""
  fi
  [ -n "$branch" ] || branch="feat/new-$type-$name"
  open_args=(open "$branch" "custom/${type}s" --work "$work")
  opened="$(bash "$root/scripts/aiwp-cmds.sh" "${open_args[@]}")" ||
    { printf '%s\n' "$opened"; echo "error: the clone of custom/${type}s could not be opened (above); nothing created" >&2; exit 1; }
  printf '%s\n' "$opened" | grep -v '^path: ' || true
  out="$root/.work/clones/$work/custom--${type}s"
  repo="$out"
  dir="$out/$name"
elif [ "$route" = birth ]; then
  # What scripts/custom-repos.sh apply needs, checked before anything is written.
  [ -r "$root/scripts/custom-repos.sh" ] || { echo "error: scripts/custom-repos.sh not found" >&2; exit 1; }
  bash "$root/scripts/custom-repos.sh" _ready "custom/${type}s" || exit 1
  repo="$typedir"
  dir="$typedir/$name"
else
  repo="$typedir"
  dir="$typedir/$name"
fi
if [ "$type" = "poc" ]; then
  write_new "$repo/README.md" <<'PR'
# POCs

POCs that test hypotheses: one repository, one folder per POC.

| Item | Type | Goal |
| --- | --- | --- |
PR
else
  write_new "$repo/README.md" <<'PR'
# Tools

Your own tools that support local environments, in the custom layer: one repository, one folder per tool. The
product's tools are in tools/ of the workspace root.

| Item | Type | Goal |
| --- | --- | --- |
PR
fi
if [ "$route" = birth ]; then
  write_new "$repo/.gitignore" <<'GI'
# What this repository keeps out of git: one line per folder, <name>/ (a POC kept outside the workspace).
GI
fi
write_changelog "$dir"
if [ "$type" = "poc" ]; then
  write_new "$dir/README.md" <<RM
$marker
# $name (POC)

## Hypothesis

## How to run

## How to test

The command the gate runs for this POC, in its folder (scripts/aiwp-gate.sh): the first fenced block of this section.
Replace the placeholder below with it: the gate refuses a POC on developer whose block holds only comments.

\`\`\`bash
# the command that tests the hypothesis, e.g. bash run-tests.sh
\`\`\`

## Result

## Conclusion
RM
else
  write_new "$dir/README.md" <<RM
# $name

## What it is

## How to run

## How to test

The command the gate runs for this tool, in its folder (scripts/aiwp-gate.sh): the first fenced block of this section.
Replace the placeholder below with it: the gate refuses a tool on developer whose block holds only comments.

\`\`\`bash
# the command that tests the tool, e.g. bash run-tests.sh
\`\`\`
RM
fi
index_row "$repo/README.md" "$name" "| $name | $type | |"
case "$route" in
  legacy) exit 0 ;;
  birth)
    # The type folder becomes one repository (scripts/custom-repos.sh apply): main with the history of the folder and
    # one commit of what is on disk, developer on it, ignored by custom/ through its line, committed by path; on a
    # failure custom/ is put back and the files stay, untracked.
    bash "$root/scripts/custom-repos.sh" apply "custom/${type}s" ||
      { echo "error: custom/${type}s could not become one repository (above); its files stay, untracked in custom/" >&2; exit 1; }
    ;;
  clone)
    git -C "$out" add -- "$name" README.md
    if [ -n "$(git -C "$out" diff --cached --name-only -- "$name" README.md)" ]; then
      msg="feat($name): initial structure"
      # A commit of a script inside Claude Code carries the marker (rules/git.md "Commits").
      [ -z "${CLAUDECODE:-}" ] || msg+=$'\n\n[#automatic-agent-commit]'
      git -C "$out" commit -q -m "$msg" -- "$name" README.md ||
        { echo "error: the commit in the clone failed (above); the files stay in .work/clones/$work/custom--${type}s" >&2; exit 1; }
    fi
    echo "path: .work/clones/$work/custom--${type}s"
    echo "next: /merge takes custom/$item into developer"
    ;;
esac
