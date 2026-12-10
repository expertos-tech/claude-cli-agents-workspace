#!/usr/bin/env bash
# Makes each POC of custom/pocs/ and each tool of custom/tools/ a git repository of its own, with the history of its
# folder taken from the custom/ repository, the parent ignoring it; puts one back (undo); and keeps the rule that each
# published version of a POC or tool has its tag (tag, check). Migration 0.2.0 (migrations/0.2.0.md) applies it.
# shellcheck source-path=SCRIPTDIR
set -euo pipefail
# A failure inside $(...) stops the step too (bash 4.4 and later; each step also checks what it made).
shopt -s inherit_errexit 2>/dev/null || true

# Prints the command reference.
usage() {
  cat <<'USAGE'
Usage: scripts/custom-repos.sh plan [<item>...]
       scripts/custom-repos.sh apply [<item>...]
       scripts/custom-repos.sh undo <item>
       scripts/custom-repos.sh tag <item> <version> [--name <tag>]
       scripts/custom-repos.sh check [<item>...]
       scripts/custom-repos.sh adopt [--no-push]
       scripts/custom-repos.sh main-copy [--refresh]

Each POC of custom/pocs/<name>/ and each tool of custom/tools/<name>/ is a git repository of its own (rules/rules.md
"Custom layer"), ignored by custom/: a line /pocs/<name>/ or /tools/<name>/ in custom/.gitignore, under the line
"# POCs and tools that are repositories of their own (scripts/custom-repos.sh)". Like custom/, it follows the git flow
without qa once it has developer (the kind custom of scripts/git-flow.json): a work branch, /merge into developer, and
/promote main <target> from developer straight to main with its final tag. A repository apply makes is born with
developer; an older one gets it from adopt below (aiwp update runs it). Before that its branch is main, and each
published version has its tag, made by tag below.
<item>: custom/pocs/<name>, custom/tools/<name>, pocs/<name> or tools/<name>. No <item>: every folder of custom/pocs/
and custom/tools/ (no link, no hidden folder). A folder another rule of custom/ ignores (custom/pocs/.gitignore keeps
excluded POCs out) is outside the workspace: skipped. custom/ must be a git repository of its own, on a branch.

plan     Read only: one line per item, what apply would do:
           convert <item>: <n> commit(s) of its history    a folder custom/ tracks
           convert <item>: never committed, one initial commit
           ignore <item>: already a repository, custom/ starts ignoring it
           done <item>: a repository of its own, ignored by custom/
           skip <item>: <why>                               excluded, or no file git would keep
apply    Per item, nothing changed before every check passed, and the original restored on a failure:
         1. Copy: custom/ is cloned (--bare --no-local) to tmp/custom-repos.<random>/, outside custom/. The history of
            the folder is extracted on that copy with git plumbing only (no git subtree or filter-repo needed): each
            commit of custom/ that changed the folder (git rev-list --parents -- <folder>, the parents rewritten to
            the nearest commit that changed it) becomes a commit whose tree is the folder's, with its author,
            committer, dates and message; a commit that deleted the folder has the empty tree.
         2. The new repository is built in that folder of tmp/, on branch main, with developer on the same commit
            and checked out (born with the git flow without qa): the extracted history fetched from
            the copy; when custom/ has no committed content of the folder, one commit of what is on disk now (not
            ignored), on top of the history or as the first commit. Its .git/info/exclude carries the rules of
            custom/ that applied inside the folder (those with no inner slash, those naming paths under it) and the
            exact list of what custom/ ignores there today, so the local files git ignored (.env, builds) stay
            ignored and are never committed.
         3. The proof, with the folder as the work tree and nothing written in it: the tree of main equals the
            folder's tree in HEAD of custom/ (or, for the commit of what is on disk, holds exactly the files custom/
            would add); and the files that differ from HEAD or are untracked are the same in both repositories.
         4. Only then: one commit in custom/, made by path with a temporary index (other staged changes of custom/
            stay out): the ignore line in .gitignore and the folder removed from the index (git rm --cached: its
            files stay on disk); the index of custom/ for those paths follows. Then the .git of the new repository
            moves into the folder, and the proof runs again there.
         On a failure the commit, .gitignore, the index of custom/ and the folder are put back as they were.
         Nothing is deleted from disk, nothing is pushed: the history of the folder stays in the history of custom/.
         A folder that is already a repository is never touched: custom/ only starts ignoring it. A second apply
         changes nothing.
         Refused, with nothing changed for the item: custom/.gitignore with changes not committed; custom/ not on a
         branch or with no commit; the folder ignored by its own line but with no .git (its .git moved away).
undo     The reverse for one item, a repository of its own: one commit in custom/ that brings the tree of HEAD of
         the item's repository back into custom/ at its folder and removes its ignore line; the .git of the item
         moves to .work/undone-repos/<yyyymmdd-hhmmss>-<pocs|tools>-<name>.git (kept, with every commit made
         there since). Changes not committed in the item stay on disk, now changes of custom/.
tag      The tag of a published version of a POC or tool with no developer yet (one with developer gets it from
         /promote main <target>): an annotated tag on HEAD of its repository, v<version> or
         --name <tag> (its own format, which must hold the version). Refused: the item is not a repository of its
         own; tracked files with changes not committed; CHANGELOG.md at HEAD has no section "## [<version>]"; the tag
         exists on another commit (a published tag is never moved). The same tag on HEAD: nothing changes. Never
         pushes: it prints the push command when the repository has a remote.
check    Each item that is a repository of its own: every version section "## [<x.y.z...>]" of CHANGELOG.md at HEAD
         has a tag reachable from HEAD named <version> or ending in it after a character that is no digit or dot
         (v1.2.0, release-1.2.0). One "missing tag:" line per version without one, one "not a repository of its own
         yet:" line per item still tracked by custom/. Read only.
adopt    The adoption of the git flow without qa (aiwp update runs it at every update, aiwp new with --no-push), in
         custom/ and in each POC and tool that is a repository of its own (one outside the workspace left out):
         - developer created when missing: from developer of the remote when the remote has it, else from main
           ("developer: <repo>, created from main <sha>"); no main: an attention: line, nothing created.
         - developer pushed (git push -u origin developer) when the repository has a remote with main and no
           developer; a failed push, a remote with no main, a remote that cannot be read, or --no-push: an
           attention: line with the command to run, and the next run tries again.
         - the checkout switched from main to developer, where the gate merges and the commits of custom/ land
           (untracked files stay; git switch refuses what would overwrite them). A repository on main with a tracked
           change: nothing done there yet (developer created only with the switch, so the two never part). main
           with commits developer lacks, another branch or a detached HEAD: an attention: line, nothing forced.
         - the read-only copy of main of custom/ (main-copy below) made again when it is missing or at another commit.
         Never a force, a deletion, a move of main or a tag. One line per change; a second run prints nothing.
main-copy
         The read-only copy of main of custom/ the person's container stacks start from: .work/custom-main/, the tree
         of the commit of main (git archive: what custom/ tracks, so no filled .env and no data folder), every file and
         folder read-only, and .aiwp-commit with its sha. Made again when it is missing or at another commit than
         main of custom/ or holding a data link this core would not make, or always with --refresh: built beside
         (.work/.custom-main.new.*), then swapped in place of the old one, which is deleted. /promote main custom makes it again from the commit it published. Prints
         "path: .work/custom-main" and "main: <sha>". A stack runs its compose files (and its build contexts) from
         .work/custom-main/my-dockers/<stack>/, reads its filled .env from the checkout,
         custom/my-dockers/<stack>/.env (--env-file), and mounts its data folder from the checkout,
         custom/my-dockers/<stack>/data/, never a path of the copy, which is read-only and replaced at each
         promotion: each folder my-dockers/<stack>/ of the copy with a compose.yaml and no data entry of its own gets
         a relative link data -> ../../../../custom/my-dockers/<stack>/data, so a bind mount ./data lands in the
         checkout. A copy of a main with no my-dockers/ but the old my-docker/ (before /promote main custom carries
         aiwp docker-fix) links each my-docker/<stack>/ the same way, to custom/my-dockers/<stack>/data. Refused:
         custom/ with no main (exit 1).

Exit: 0 ok; 1 refused, failed, (check) a tag missing, or (adopt) an attention: line; 2 usage error.

Examples:
  bash scripts/custom-repos.sh plan
  bash scripts/custom-repos.sh apply custom/pocs/cache-test
  bash scripts/custom-repos.sh tag custom/tools/log-viewer 1.2.0
  bash scripts/custom-repos.sh adopt
  bash scripts/custom-repos.sh main-copy --refresh
USAGE
}

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
self="$root/scripts/custom-repos.sh"
custom="$root/custom"
[ -r "$root/scripts/lib/projects.sh" ] || { echo "error: scripts/lib/projects.sh not found" >&2; exit 2; }
# shellcheck source=lib/projects.sh
. "$root/scripts/lib/projects.sh"
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE
EMPTY_TREE=4b825dc642cb6eb9a060e54bf8d69288fbee4904
HEADER='# POCs and tools that are repositories of their own (scripts/custom-repos.sh)'
# The read-only copy of main of custom/ the container stacks start from (main-copy; product-urgent-fixes BR-6).
copy_dir="$root/.work/custom-main"
# The folder of the container stacks in custom/ and its copy, and the legacy one a main may still hold until
# /promote main custom carries the rename of aiwp docker-fix: its stacks link their data to the new folder.
STACKS_DIR=my-dockers
STACKS_LEGACY_DIR=my-docker
work=""

# Prints an error and exits with the given code.
die() {
  local code="$1"
  shift
  echo "error: $*" >&2
  exit "$code"
}

# Fails unless custom/ is the root of a git repository with a commit, on a branch.
require_custom() {
  [ -d "$custom" ] || die 1 "custom/ not found"
  [ "$(git -C "$custom" rev-parse --show-toplevel 2>/dev/null)" = "$(cd "$custom" && pwd -P)" ] ||
    die 1 "custom/ is not a git repository of its own"
  git -C "$custom" rev-parse -q --verify 'HEAD^{commit}' >/dev/null || die 1 "custom/ has no commit yet"
  git -C "$custom" symbolic-ref -q HEAD >/dev/null || die 1 "custom/ is not on a branch: switch to its branch first"
}

# Prints the items to work on, one "<pocs|tools>/<name>" per line: the arguments, normalized, or every folder.
items() {
  local a kind d
  if [ $# -gt 0 ]; then
    for a in "$@"; do
      a="${a%/}"
      a="${a#custom/}"
      case "$a" in
        pocs/* | tools/*) ;;
        *) die 2 "<item> is custom/pocs/<name> or custom/tools/<name>: $1" ;;
      esac
      [[ "${a#*/}" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]] || die 2 "<item> names one folder: $a"
      [ -d "$custom/$a" ] && [ ! -L "$custom/$a" ] || die 1 "not found: custom/$a"
      printf '%s\n' "$a"
    done
    return 0
  fi
  for kind in pocs tools; do
    for d in "$custom/$kind"/*/; do
      d="${d%/}"
      [ -d "$d" ] && [ ! -L "$d" ] || continue
      [[ "${d##*/}" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]] || continue
      printf '%s/%s\n' "$kind" "${d##*/}"
    done
  done
}

# Succeeds when the folder is the root of a git repository of its own.
is_repo() {
  [ -e "$1/.git" ] && [ "$(git -C "$1" rev-parse --show-toplevel 2>/dev/null)" = "$(cd "$1" && pwd -P)" ]
}

# Succeeds when custom/.gitignore holds the ignore line of the item.
has_line() {
  [ -f "$custom/.gitignore" ] && grep -qxF -- "/$1/" "$custom/.gitignore"
}

# Prints the state of an item: excluded, broken (its own line, no .git), done, ignore (a repository custom/ still
# tracks or does not ignore), convert (custom/ tracks it) or new (never committed).
state_of() {
  local item="$1" kind="${1%%/*}" name="${1#*/}"
  if is_repo "$custom/$item"; then
    if has_line "$item" && [ -z "$(git -C "$custom" ls-files -- "$item")" ]; then echo 'done'; else echo ignore; fi
    return 0
  fi
  if has_line "$item" && [ -z "$(git -C "$custom" ls-files -- "$item")" ]; then
    echo broken
    return 0
  fi
  if custom_item_outside "$root" "$kind" "$name"; then
    echo excluded
  elif git -C "$custom" cat-file -e "HEAD:$item" 2>/dev/null; then
    echo convert
  else
    echo new
  fi
}

# Prints the NUL-separated sorted list of the paths of the item, relative to it, that differ from HEAD or are
# untracked and not ignored: in custom/ (parent) or in the item's repository (git dir $2, work tree the folder).
changed_set() {
  local where="$1" item="$2" gitdir="${3:-}" g
  if [ "$where" = parent ]; then
    {
      git -C "$custom" diff --name-only -z --no-renames HEAD -- "$item"
      git -C "$custom" ls-files -z --others --exclude-standard -- "$item"
    } | tr '\0' '\n' | sed "s|^$item/||" | LC_ALL=C sort -u
  else
    g=(git --git-dir="$gitdir" --work-tree="$custom/$item")
    {
      if "${g[@]}" rev-parse -q --verify HEAD >/dev/null; then "${g[@]}" diff --name-only -z --no-renames HEAD; fi
      "${g[@]}" ls-files -z --others --exclude-standard
    } | tr '\0' '\n' | LC_ALL=C sort -u
  fi
}

# Rewrites the history of the folder <item> of HEAD of the repository $1 (the copy) as commits whose tree is the
# folder's, and prints the last one (nothing when the folder was never committed). The map from each commit of
# custom/ to its new commit is kept in files of $work/split/, so it runs on the bash of macOS too.
split_history() {
  local repo="$1" item="$2" head="$3" rec ids line sha parents tree new p mapped np meta an ae ad cn ce cd msg
  local maps="$work/split"
  ids="$(git -C "$repo" rev-list --reverse --topo-order "$head" -- "$item")"
  [ -n "$ids" ] || return 0
  mkdir -p "$maps"
  # The folder's tree in each commit, in one call; a commit with no such folder gets the empty tree.
  printf '%s\n' "$ids" | sed "s|\$|:$item|" | git -C "$repo" cat-file --batch-check='%(objectname) %(objecttype)' |
    paste -d' ' <(printf '%s\n' "$ids") - | while read -r sha tree p _; do
      [ "$p" = tree ] && printf '%s\n' "$tree" >"$maps/$sha.tree"
    done
  git -C "$repo" hash-object -t tree -w /dev/null >/dev/null
  while IFS= read -r -d '' rec; do
    line="${rec%%$'\x1f'*}"
    rec="${rec#*$'\x1f'}"
    sha="${line%% *}"
    parents=""
    [ "$line" = "$sha" ] || parents="${line#* }"
    IFS=$'\x1f' read -r an ae ad cn ce cd <<<"${rec%%$'\x1f\x1e'*}"
    msg="${rec#*$'\x1f\x1e'}"
    tree="$EMPTY_TREE"
    [ ! -f "$maps/$sha.tree" ] || tree="$(cat "$maps/$sha.tree")"
    np=()
    for p in $parents; do
      [ -f "$maps/$p.map" ] || continue
      mapped="$(cat "$maps/$p.map")"
      case " ${np[*]-} " in *" $mapped "*) continue ;; esac
      np+=("$mapped")
    done
    if [ "${#np[@]}" -eq 1 ] && [ "$(git -C "$repo" rev-parse "${np[0]}^{tree}")" = "$tree" ]; then
      printf '%s\n' "${np[0]}" >"$maps/$sha.map"
      continue
    fi
    meta=()
    for p in ${np[@]+"${np[@]}"}; do meta+=(-p "$p"); done
    new="$(printf '%s' "$msg" | GIT_AUTHOR_NAME="$an" GIT_AUTHOR_EMAIL="$ae" GIT_AUTHOR_DATE="$ad" \
      GIT_COMMITTER_NAME="$cn" GIT_COMMITTER_EMAIL="$ce" GIT_COMMITTER_DATE="$cd" \
      git -C "$repo" commit-tree "$tree" ${meta[@]+"${meta[@]}"} -F -)"
    printf '%s\n' "$new" >"$maps/$sha.map"
  done < <(git -C "$repo" log -z --reverse --topo-order --parents --date=raw \
    --format='%H %P%x1f%an%x1f%ae%x1f%ad%x1f%cn%x1f%ce%x1f%cd%x1f%x1e%B' "$head" -- "$item")
  sha="$(printf '%s\n' "$ids" | tail -n 1)"
  [ ! -f "$maps/$sha.map" ] || cat "$maps/$sha.map"
}

# Escapes a path for a line of a gitignore file: \ * ? [ and a leading # or !.
escape_glob() {
  local s="$1"
  s="${s//\\/\\\\}"
  s="${s//\*/\\*}"
  s="${s//\?/\\?}"
  s="${s//\[/\\[}"
  case "$s" in '#'* | '!'*) s="\\$s" ;; esac
  printf '%s\n' "$s"
}

# Prints the exclude file of the new repository of <item>: the rules of custom/ that applied inside the folder, then
# the exact list of what custom/ ignores there today.
exclude_rules() {
  local item="$1" kind="${1%%/*}" file base line neg body full
  echo "# The ignore rules custom/ applied to this folder before it became a repository of its own"
  echo "# (scripts/custom-repos.sh): the local files they kept out of git stay out."
  # The folder's own .gitignore files are in its tree and keep applying; these are the ones above it.
  for file in "$(git -C "$custom" rev-parse --absolute-git-dir)/info/exclude" "$custom/.gitignore" "$custom/$kind/.gitignore"; do
    [ -f "$file" ] || continue
    base=""
    [ "$file" != "$custom/$kind/.gitignore" ] || base="$kind/"
    while IFS= read -r line || [ -n "$line" ]; do
      line="${line%$'\r'}"
      case "$line" in '' | '#'*) continue ;; esac
      neg=""
      body="$line"
      case "$body" in '!'*) neg='!'; body="${body#!}" ;; esac
      case "${body%/}" in
        */*)
          case "$body" in '**/'*) printf '%s\n' "$line"; continue ;; esac
          full="$base${body#/}"
          case "$full" in "$item/"?*) printf '%s/%s\n' "$neg" "${full#"$item"/}" ;; esac
          ;;
        *) printf '%s\n' "$line" ;;
      esac
    done <"$file"
  done
  git -C "$custom" ls-files -z --others --ignored --exclude-standard --directory -- "$item" |
    while IFS= read -r -d '' line; do
      line="${line#"$item"/}"
      [ -n "$line" ] || continue
      printf '/%s\n' "$(escape_glob "$line")"
    done
}

# Prints the text of custom/.gitignore with the line of <item> added (under the header) or removed ($2 add|remove).
gitignore_with() {
  local item="$1" how="$2" text=""
  [ ! -f "$custom/.gitignore" ] || text="$(cat "$custom/.gitignore"; echo x)"
  text="${text%x}"
  if [ "$how" = add ]; then
    printf '%s' "$text"
    [ -z "$text" ] || [ "${text: -1}" = $'\n' ] || echo
    grep -qxF -- "$HEADER" <<<"$text" || { [ -z "$text" ] || echo; echo "$HEADER"; }
    printf '/%s/\n' "$item"
  else
    printf '%s' "$text" | grep -vxF -- "/$item/" | awk -v h="$HEADER" '
      { lines[NR] = $0 }
      END {
        keep = 0
        for (i = 1; i <= NR; i++) if (lines[i] ~ /^\/(pocs|tools)\//) keep = 1
        for (i = 1; i <= NR; i++) {
          if (!keep && lines[i] == h) { if (i > 1 && lines[i - 1] == "" && i == NR) drop = i - 1; continue }
          out[i] = 1
        }
        for (i = 1; i <= NR; i++) if (out[i] && i != drop) print lines[i]
      }'
  fi
}

# _commit, run as a process of its own so that set -e holds in every step: the commit of custom/ for <item> with a
# temporary index, so the index of custom/ is not touched: .gitignore as the file $2 and the folder either removed
# (remove) or set to the tree $4 (put). Moves HEAD only from the commit it read (compare and swap). Prints the commit;
# the caller then writes .gitignore on disk and resets the index entries of those paths to it.
commit_parent() {
  local item="$1" gi="$2" how="$3" tree="${4:-}" head blob idx newtree commit msg
  head="$(git -C "$custom" rev-parse HEAD)"
  idx="$work/parent.index"
  rm -f "$idx"
  GIT_INDEX_FILE="$idx" git -C "$custom" read-tree "$head"
  GIT_INDEX_FILE="$idx" git -C "$custom" rm -r -q --cached --ignore-unmatch -- "$item" >/dev/null
  [ "$how" = remove ] || GIT_INDEX_FILE="$idx" git -C "$custom" read-tree --prefix="$item/" "$tree"
  blob="$(git -C "$custom" hash-object -w -- "$gi")"
  if [ -s "$gi" ]; then
    GIT_INDEX_FILE="$idx" git -C "$custom" update-index --add --cacheinfo "100644,$blob,.gitignore"
  else
    GIT_INDEX_FILE="$idx" git -C "$custom" update-index --force-remove -- .gitignore
  fi
  newtree="$(GIT_INDEX_FILE="$idx" git -C "$custom" write-tree)"
  if [ "$how" = remove ]; then
    msg="chore(custom): $item becomes a repository of its own"$'\n\n'"Its history is in $item/.git, branches main and developer; custom/ ignores the folder and keeps its earlier history."$'\n'"Undo: bash scripts/custom-repos.sh undo $item"
  else
    msg="chore(custom): $item back into the custom layer"$'\n\n'"Its tree comes from HEAD of its repository; that .git is kept in .work/undone-repos/."
  fi
  [ -z "${CLAUDECODE:-}" ] || msg+=$'\n\n[#automatic-agent-commit]'
  commit="$(printf '%s\n' "$msg" | git -C "$custom" commit-tree "$newtree" -p "$head" -F -)"
  git -C "$custom" update-ref -m "custom-repos: $item" HEAD "$commit" "$head"
  printf '%s\n' "$commit"
}

# Puts custom/ back as it was before the commit of an item: HEAD (only while it is still that commit), .gitignore and
# the index file. Prints what it restored, or fails.
restore_parent() {
  local head="$1" commit="$2" index_file
  index_file="$(git -C "$custom" rev-parse --absolute-git-dir)/index"
  if [ -n "$commit" ] && [ "$(git -C "$custom" rev-parse HEAD)" = "$commit" ]; then
    git -C "$custom" update-ref -m "custom-repos: restore" HEAD "$head" "$commit" || return 1
  fi
  if [ -f "$work/gitignore.before" ]; then cp -p "$work/gitignore.before" "$custom/.gitignore"; else rm -f "$custom/.gitignore"; fi
  if [ -f "$work/index.before" ]; then cp -p "$work/index.before" "$index_file"; fi
}

# Saves .gitignore and the index of custom/, to restore them on a failure.
save_parent() {
  local index_file
  index_file="$(git -C "$custom" rev-parse --absolute-git-dir)/index"
  [ ! -f "$custom/.gitignore" ] || cp -p "$custom/.gitignore" "$work/gitignore.before"
  [ ! -f "$index_file" ] || cp -p "$index_file" "$work/index.before"
}

# Fails, with the reason, when custom/.gitignore has changes not committed (staged or not).
require_clean_gitignore() {
  [ -z "$(git -C "$custom" status --porcelain -- .gitignore)" ] ||
    { echo "refused: $1: custom/.gitignore has changes not committed; commit them first" >&2; return 1; }
}

# Makes a new folder under tmp/ of the workspace for one item, in $work.
new_work() {
  mkdir -p "$root/tmp"
  work="$(mktemp -d "$root/tmp/custom-repos.XXXXXX")"
}

# _build, run as a process of its own so that set -e holds in every step: builds the repository of one item in
# $work/new from a copy of custom/ and proves it against the folder, writing nothing in custom/ or in the folder.
# Writes $work/count (its commits) and $work/item.set (the paths that differ from its HEAD or are untracked). Exit 3: no
# file git would keep; any other failure: non-zero, with the reason.
build_item() {
  local item="$1" state="$2" dir="$custom/$1" head copy tip="" gd parent_set new_set n=0 tree commit files
  head="$(git -C "$custom" rev-parse HEAD)"
  copy="$work/copy.git"
  git clone -q --bare --no-local "$custom" "$copy" 2>/dev/null || { echo "custom/ could not be copied" >&2; return 1; }
  if [ "$state" = convert ] || [ -n "$(git -C "$copy" rev-list -n 1 "$head" -- "$item")" ]; then
    tip="$(split_history "$copy" "$item" "$head")"
  fi
  git init -q "$work/new"
  gd="$work/new/.git"
  git --git-dir="$gd" symbolic-ref HEAD refs/heads/main
  if [ -n "$tip" ]; then
    git -C "$copy" update-ref refs/custom-repos/split "$tip"
    git --git-dir="$gd" fetch -q --no-tags "$copy" "refs/custom-repos/split:refs/custom-repos/split"
    git --git-dir="$gd" update-ref refs/heads/main "$tip"
    git --git-dir="$gd" update-ref -d refs/custom-repos/split
    n="$(git --git-dir="$gd" rev-list --count main)"
  fi
  exclude_rules "$item" >"$gd/info/exclude"
  parent_set="$(changed_set parent "$item")"
  if git -C "$custom" cat-file -e "HEAD:$item" 2>/dev/null; then
    git --git-dir="$gd" --work-tree="$dir" read-tree HEAD
    [ "$(git --git-dir="$gd" rev-parse 'HEAD^{tree}')" = "$(git -C "$custom" rev-parse "HEAD:$item")" ] ||
      { echo "the extracted tree differs from the folder in custom/" >&2; return 1; }
    new_set="$(changed_set item "$item" "$gd")"
    [ "$new_set" = "$parent_set" ] ||
      { echo "the files changed or untracked would differ in the new repository" >&2; return 1; }
  else
    # Never committed (or deleted from HEAD of custom/): one commit of what is on disk, not ignored.
    [ -n "$parent_set" ] || return 3
    git --git-dir="$gd" --work-tree="$dir" add -A
    tree="$(git --git-dir="$gd" write-tree)"
    commit="$(printf 'chore: %s as it was on disk when it became a repository of its own\n' "$item" |
      git --git-dir="$gd" commit-tree "$tree" ${tip:+-p "$tip"})"
    git --git-dir="$gd" update-ref refs/heads/main "$commit"
    n=$((n + 1))
    files="$(git --git-dir="$gd" ls-tree -r --name-only HEAD | LC_ALL=C sort -u)"
    new_set="$(changed_set item "$item" "$gd")"
    [ -z "$new_set" ] && [ "$files" = "$parent_set" ] ||
      { echo "the first commit does not hold exactly the folder's files" >&2; return 1; }
  fi
  # Born with the git flow without qa: developer on the commit of main, checked out (product-urgent-fixes BR-7).
  git --git-dir="$gd" update-ref refs/heads/developer "$(git --git-dir="$gd" rev-parse refs/heads/main)"
  git --git-dir="$gd" symbolic-ref HEAD refs/heads/developer
  [ -z "$(git --git-dir="$gd" fsck --connectivity-only --no-dangling 2>&1)" ] ||
    { echo "the new repository is missing objects" >&2; return 1; }
  rm -rf "$copy"
  printf '%s\n' "$n" >"$work/count"
  printf '%s\n' "$new_set" >"$work/item.set"
}

# Builds (_build), then installs the repository of one item; on a failure puts everything back. Returns 1 on a failure.
convert_item() {
  local item="$1" state="$2" dir="$custom/$1" head commit="" rc=0 why item_set
  head="$(git -C "$custom" rev-parse HEAD)"
  require_clean_gitignore "$item" || return 1
  new_work
  why="$(bash "$self" _build "$item" "$state" "$work" 2>&1 >/dev/null)" || rc=$?
  if [ "$rc" -eq 3 ]; then
    echo "skip $item: no file git would keep"
    rm -rf "$work"
    return 0
  fi
  if [ "$rc" -ne 0 ]; then
    why="${why##*$'\n'}"
    echo "failed: $item: ${why:-the new repository could not be built}; nothing changed" >&2
    rm -rf "$work"
    return 1
  fi
  item_set="$(cat "$work/item.set")"
  save_parent
  gitignore_with "$item" add >"$work/gitignore.after"
  if commit="$(bash "$self" _commit "$item" "$work/gitignore.after" remove "" "$work")" &&
    cp "$work/gitignore.after" "$custom/.gitignore" &&
    git -C "$custom" reset -q "$commit" -- .gitignore "$item" 2>/dev/null &&
    [ ! -e "$dir/.git" ] && mv "$work/new/.git" "$dir/.git" 2>/dev/null &&
    is_repo "$dir" && [ "$(changed_set item "$item" "$dir/.git")" = "$item_set" ] &&
    [ -z "$(git -C "$custom" ls-files -- "$item")" ] && git -C "$custom" check-ignore -q -- "$item/"; then
    echo "converted: custom/$item, a repository of its own on main with $(cat "$work/count") commit(s), developer on the same commit and checked out; custom/ $(git -C "$custom" rev-parse --short HEAD) ignores it"
    rm -rf "$work"
    return 0
  fi
  [ ! -d "$dir/.git" ] || [ -e "$work/new/.git" ] || mv "$dir/.git" "$work/new/.git"
  if restore_parent "$head" "$commit"; then
    rm -rf "$work"
    echo "failed: $item: custom/ and the folder were put back as they were" >&2
  else
    echo "failed: $item: custom/ could not be put back; its .gitignore and index are saved in ${work#"$root"/}" >&2
  fi
  return 1
}

# custom/ starts ignoring an item that is already a repository: the ignore line and the index removal, nothing else.
ignore_item() {
  local item="$1" head commit=""
  head="$(git -C "$custom" rev-parse HEAD)"
  require_clean_gitignore "$item" || return 1
  new_work
  save_parent
  if has_line "$item"; then cp "$custom/.gitignore" "$work/gitignore.after"; else gitignore_with "$item" add >"$work/gitignore.after"; fi
  if commit="$(bash "$self" _commit "$item" "$work/gitignore.after" remove "" "$work")" &&
    cp "$work/gitignore.after" "$custom/.gitignore" &&
    git -C "$custom" reset -q "$commit" -- .gitignore "$item" 2>/dev/null; then
    rm -rf "$work"
    echo "ignored: custom/$item, already a repository; custom/ $(git -C "$custom" rev-parse --short HEAD) ignores it"
    return 0
  fi
  restore_parent "$head" "$commit" || true
  rm -rf "$work"
  echo "failed: $item: custom/ was put back as it was" >&2
  return 1
}

# plan and apply.
cmd_plan_apply() {
  local mode="$1" item state rc=0 n list
  shift
  require_custom
  list="$(items "$@")"
  while IFS= read -r item; do
    [ -n "$item" ] || continue
    state="$(state_of "$item")"
    case "$state" in
      'done') echo "done $item: a repository of its own, ignored by custom/" ;;
      excluded) echo "skip $item: ignored by custom/ (outside this workspace)" ;;
      broken)
        echo "skip $item: custom/.gitignore ignores it as a repository of its own, but it has no .git: bring its .git back or remove its line" >&2
        rc=1
        ;;
      ignore)
        if [ "$mode" = plan ]; then echo "ignore $item: already a repository, custom/ starts ignoring it"; else ignore_item "$item" || rc=1; fi
        ;;
      convert | new)
        if [ "$mode" = plan ]; then
          n="$(git -C "$custom" rev-list --count HEAD -- "$item")"
          if [ "$state" = convert ]; then
            echo "convert $item: $n commit(s) of its history"
          elif [ -z "$(changed_set parent "$item")" ]; then
            echo "skip $item: no file git would keep"
          else
            echo "convert $item: never committed, one initial commit"
          fi
        else
          convert_item "$item" "$state" || rc=1
        fi
        ;;
    esac
  done <<<"$list"
  [ "$mode" = plan ] || [ "$rc" -ne 0 ] || echo "attention: nothing was pushed. Give each new repository a remote (git -C custom/<item> remote add origin <url>, then git -C custom/<item> push -u origin main developer --tags) and push custom/ when the person agrees"
  return "$rc"
}

# undo: one item back into custom/.
cmd_undo() {
  local item dir head tree commit="" before after keep
  [ $# -eq 1 ] || die 2 "usage: undo <item>"
  require_custom
  item="$(items "$1")"
  dir="$custom/$item"
  [ "$(state_of "$item")" = 'done' ] || die 1 "custom/$item is not a repository of its own ignored by custom/: nothing to undo"
  tree="$(git -C "$dir" rev-parse -q --verify 'HEAD^{tree}')" || die 1 "custom/$item has no commit: nothing to bring back"
  require_clean_gitignore "$item" || exit 1
  head="$(git -C "$custom" rev-parse HEAD)"
  before="$(changed_set item "$item" "$dir/.git")"
  new_work
  git -C "$custom" fetch -q --no-tags "$dir" "+HEAD:refs/custom-repos/undo" || { rm -rf "$work"; die 1 "the commits of custom/$item could not be read into custom/; nothing changed"; }
  save_parent
  gitignore_with "$item" remove >"$work/gitignore.after"
  keep="$root/.work/undone-repos/$(date +%Y%m%d-%H%M%S)-${item%%/*}-${item#*/}.git"
  mkdir -p "$(dirname "$keep")"
  if commit="$(bash "$self" _commit "$item" "$work/gitignore.after" put "$tree" "$work")" &&
    { if [ -s "$work/gitignore.after" ]; then cp "$work/gitignore.after" "$custom/.gitignore"; else rm -f "$custom/.gitignore"; fi; } &&
    [ ! -e "$keep" ] && mv "$dir/.git" "$keep" &&
    git -C "$custom" reset -q "$commit" -- .gitignore "$item" 2>/dev/null; then
    git -C "$custom" update-ref -d refs/custom-repos/undo
    after="$(changed_set parent "$item")"
    rm -rf "$work"
    [ "$after" = "$before" ] || echo "attention: the changes not committed of custom/$item differ from those its repository showed; check git -C custom status -- $item"
    echo "undone: custom/$item is in custom/ again ($(git -C "$custom" rev-parse --short HEAD)); its .git is kept in ${keep#"$root"/}"
    return 0
  fi
  [ -e "$dir/.git" ] || [ ! -d "$keep" ] || mv "$keep" "$dir/.git"
  restore_parent "$head" "$commit" || true
  git -C "$custom" update-ref -d refs/custom-repos/undo 2>/dev/null || true
  rm -rf "$work"
  die 1 "undo of $item failed: custom/ and the folder were put back as they were"
}

# Prints the version sections of CHANGELOG.md at HEAD of the repository $1, one version per line (Unreleased out).
versions_of() {
  git -C "$1" show HEAD:CHANGELOG.md 2>/dev/null |
    sed -nE 's/^## \[([0-9]+\.[0-9]+\.[0-9]+[^]]*)\].*/\1/p' | tr -d '\r' || true
}

# Succeeds when the repository $1 has a tag reachable from HEAD for version $2 (the version, or ending in it after a
# character that is no digit or dot).
has_tag_for() {
  local t
  while IFS= read -r t; do
    [ "$t" = "$2" ] && return 0
    case "$t" in *"$2") [[ "${t%"$2"}" =~ [^0-9.]$ ]] && return 0 ;; esac
  done < <(git -C "$1" tag --merged HEAD)
  return 1
}

# tag: the tag of a published version of an item.
cmd_tag() {
  local item version name="" dir sha at
  [ $# -ge 2 ] || die 2 "usage: tag <item> <version> [--name <tag>]"
  item="$1"
  version="$2"
  shift 2
  while [ $# -gt 0 ]; do
    case "$1" in
      --name) [ $# -ge 2 ] || die 2 "--name needs a value"; name="$2"; shift ;;
      *) die 2 "unknown option: $1" ;;
    esac
    shift
  done
  [[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+([-+][0-9A-Za-z.-]+)?$ ]] || die 2 "<version> is x.y.z[-pre]: $version"
  [ -n "$name" ] || name="v$version"
  case "$name" in *"$version"*) ;; *) die 2 "--name must hold the version $version: $name" ;; esac
  git check-ref-format "refs/tags/$name" || die 2 "not a valid tag name: $name"
  require_custom
  item="$(items "$item")"
  dir="$custom/$item"
  is_repo "$dir" || die 1 "custom/$item is not a repository of its own yet: bash scripts/custom-repos.sh apply custom/$item"
  sha="$(git -C "$dir" rev-parse -q --verify 'HEAD^{commit}')" || die 1 "custom/$item has no commit"
  [ -z "$(git -C "$dir" status --porcelain --untracked-files=no)" ] ||
    die 1 "custom/$item has changes not committed: commit them, then tag the version"
  versions_of "$dir" | grep -qxF -- "$version" ||
    die 1 "CHANGELOG.md of custom/$item at HEAD has no section [$version]: write the version's section and commit it first"
  if at="$(git -C "$dir" rev-parse -q --verify "refs/tags/$name^{commit}")"; then
    [ "$at" = "$sha" ] || die 1 "$name exists on $(git -C "$dir" rev-parse --short "$at"), not HEAD: a published tag is never moved; use a new version"
    echo "already: $name on $(git -C "$dir" rev-parse --short "$sha") of custom/$item"
    return 0
  fi
  git -C "$dir" tag -a -m "$item $version" "$name" "$sha" || die 1 "the tag could not be made (git user.name and user.email)"
  echo "tagged: $name on $(git -C "$dir" rev-parse --short "$sha") of custom/$item"
  if git -C "$dir" remote get-url origin >/dev/null 2>&1; then
    echo "push: git -C custom/$item push origin refs/tags/$name"
  fi
}

# check: the tags of the published versions of each item.
cmd_check() {
  local item dir v rc=0 list
  require_custom
  list="$(items "$@")"
  while IFS= read -r item; do
    [ -n "$item" ] || continue
    dir="$custom/$item"
    case "$(state_of "$item")" in
      excluded | broken) continue ;;
      convert | new)
        echo "not a repository of its own yet: custom/$item (bash scripts/custom-repos.sh apply custom/$item)"
        rc=1
        continue
        ;;
    esac
    while IFS= read -r v; do
      [ -n "$v" ] || continue
      has_tag_for "$dir" "$v" && continue
      echo "missing tag: custom/$item $v (bash scripts/custom-repos.sh tag custom/$item $v)"
      rc=1
    done < <(versions_of "$dir")
  done <<<"$list"
  return "$rc"
}

# Prints the commit the copy of main holds (.aiwp-commit), or nothing when there is no copy or it holds a data link an
# older core made (copy_links_current), so it is made again.
copy_commit() {
  [ -f "$copy_dir/.aiwp-commit" ] && [ ! -L "$copy_dir" ] || return 0
  copy_links_current "$copy_dir" || return 0
  head -n 1 "$copy_dir/.aiwp-commit" 2>/dev/null || true
}

# Prints the folder of the stacks of the copy in $1: my-dockers/, or my-docker/ when only that one is there.
copy_stacks_dir() {
  if [ ! -d "$1/$STACKS_DIR" ] && [ -d "$1/$STACKS_LEGACY_DIR" ]; then
    printf '%s\n' "$1/$STACKS_LEGACY_DIR"
  else
    printf '%s\n' "$1/$STACKS_DIR"
  fi
}

# Fails when a stack of the copy in $1 holds the data link an older core made, to the legacy folder of the checkout
# (../../../../custom/my-docker/<stack>/data), where copy_data_links now points it to custom/my-dockers/.
copy_links_current() {
  local stacks dir
  stacks="$(copy_stacks_dir "$1")"
  for dir in "$stacks"/*/; do
    dir="${dir%/}"
    [ -L "$dir/data" ] || continue
    [ "$(readlink "$dir/data")" != "../../../../custom/$STACKS_LEGACY_DIR/${dir##*/}/data" ] || return 1
  done
}

# Deletes a folder of a copy (read-only inside): its write permission back, then the folder.
remove_copy() {
  [ -n "$1" ] && [ -e "$1" ] || return 0
  chmod -R u+w "$1" 2>/dev/null || true
  rm -rf "$1"
}

# Gives each stack of the copy being built in $1 (a folder <stacks>/<stack>/ with a compose.yaml, neither a link, the
# stacks folder of copy_stacks_dir) the relative link data -> ../../../../custom/my-dockers/<stack>/data, the stack's
# data folder in the checkout, when the copy has no data entry there; so compose, run from the copy, mounts ./data
# from the checkout. Fails when a link cannot be made.
copy_data_links() {
  local stacks dir name
  stacks="$(copy_stacks_dir "$1")"
  [ -d "$stacks" ] && [ ! -L "$stacks" ] || return 0
  for dir in "$stacks"/*/; do
    dir="${dir%/}"
    name="${dir##*/}"
    [ ! -L "$dir" ] && [ -f "$dir/compose.yaml" ] || continue
    [ ! -e "$dir/data" ] && [ ! -L "$dir/data" ] || continue
    ln -s "../../../../custom/$STACKS_DIR/$name/data" "$dir/data" || return 1
  done
}

# Makes the read-only copy of commit $1 of custom/ in .work/custom-main/: the tree of that commit (git archive),
# .aiwp-commit with its sha and the data links of its stacks (copy_data_links), built beside in
# .work/.custom-main.new.*, made read-only, then swapped in place of the old copy, which is deleted. Its top folder
# stays writable during the swap (a folder renamed on macOS must be). Prints one line; returns 1 with an attention:
# line on a failure, the old copy kept.
build_copy() {
  local sha="$1" tmp old
  if [ -L "$root/.work" ] || [ -L "$copy_dir" ]; then
    echo "attention: .work/ or .work/custom-main is a link: the copy of main of custom/ is never written through it"
    return 1
  fi
  if ! mkdir -p "$root/.work" || ! tmp="$(mktemp -d "$root/.work/.custom-main.new.XXXXXX")"; then
    echo "attention: the copy of main of custom/ could not be made in .work/"
    return 1
  fi
  if ! git -C "$custom" archive --format=tar "$sha" | tar -xf - -C "$tmp" ||
    ! printf '%s\n' "$sha" >"$tmp/.aiwp-commit" || ! copy_data_links "$tmp"; then
    remove_copy "$tmp"
    echo "attention: the copy of main of custom/ could not be written; the old one stays: bash scripts/custom-repos.sh main-copy --refresh"
    return 1
  fi
  if ! chmod 755 "$tmp" || ! chmod -R a-w "$tmp" || ! chmod u+w "$tmp"; then
    remove_copy "$tmp"
    echo "attention: the copy of main of custom/ could not be made read-only; the old one stays"
    return 1
  fi
  if [ -e "$copy_dir" ]; then
    old="$tmp.old"
    chmod u+w "$copy_dir" 2>/dev/null || true
    if ! mv "$copy_dir" "$old"; then
      chmod a-w "$copy_dir" 2>/dev/null || true
      remove_copy "$tmp"
      echo "attention: the old copy of main of custom/ could not be moved away; it stays"
      return 1
    fi
  fi
  if ! mv "$tmp" "$copy_dir"; then
    [ -z "${old:-}" ] || mv "$old" "$copy_dir" || true
    remove_copy "$tmp"
    echo "attention: the copy of main of custom/ could not be put in place"
    return 1
  fi
  chmod a-w "$copy_dir" || true
  remove_copy "${old:-}"
  echo "copy of main: custom/ at $(git -C "$custom" rev-parse --short "$sha") in .work/custom-main/, read-only"
}

# main-copy [--refresh]: the read-only copy of main of custom/, made again when missing, at another commit, or asked.
cmd_main_copy() {
  local refresh=0 sha
  while [ $# -gt 0 ]; do
    case "$1" in
      --refresh) refresh=1 ;;
      *) die 2 "unknown option for main-copy: $1" ;;
    esac
    shift
  done
  [ "$(git -C "$custom" rev-parse --show-toplevel 2>/dev/null)" = "$(cd "$custom" 2>/dev/null && pwd -P)" ] ||
    die 1 "custom/ is not a git repository of its own"
  sha="$(git -C "$custom" rev-parse -q --verify 'refs/heads/main^{commit}')" ||
    die 1 "custom/ has no main: the copy the stacks start from is made of main"
  if [ "$refresh" -eq 1 ] || [ "$(copy_commit)" != "$sha" ]; then build_copy "$sha" || exit 1; fi
  echo "path: .work/custom-main"
  echo "main: $sha"
}

# _main-copy <sha>: the copy of that commit of custom/ (what /promote main custom published), when it holds another.
cmd_main_copy_at() {
  local sha
  sha="$(git -C "$custom" rev-parse -q --verify "${1:-}^{commit}")" || die 1 "not a commit of custom/: ${1:-}"
  [ "$(copy_commit)" = "$sha" ] || build_copy "$sha"
}

# Prints the heads of the remote of repository $1, "<sha> <ref>" per line; fails when the remote cannot be read.
remote_heads() {
  timeout 120 git -C "$1" ls-remote --heads origin 2>/dev/null
}

# The adoption of one repository $1 (shown as $2): developer created when missing and pushed when its remote lacks it
# (unless $3 is 0). Prints one line per change and an attention: line for what is left; returns 1 when one was printed.
adopt_repo() {
  local dir="$1" label="$2" push="$3" remote=0 heads="" read=1 r_main="" r_dev="" main rc=0
  git -C "$dir" rev-parse -q --verify 'HEAD^{commit}' >/dev/null ||
    { echo "attention: $label has no commit yet: developer is created by the next aiwp update once it has one"; return 1; }
  git -C "$dir" remote get-url origin >/dev/null 2>&1 && remote=1
  # The remote is read only when its developer is not known yet (no remote-tracking ref): offline, a repository
  # already adopted asks nothing.
  if [ "$remote" -eq 1 ] && ! git -C "$dir" rev-parse -q --verify refs/remotes/origin/developer >/dev/null; then
    if heads="$(remote_heads "$dir")"; then
      r_main="$(awk '$2 == "refs/heads/main" { print $1 }' <<<"$heads")"
      r_dev="$(awk '$2 == "refs/heads/developer" { print $1 }' <<<"$heads")"
    else
      read=0
    fi
    if [ -n "$r_dev" ] && ! timeout 120 git -C "$dir" fetch -q origin "+refs/heads/developer:refs/remotes/origin/developer" 2>/dev/null; then
      read=0
      r_dev=""
    fi
  fi
  if ! git -C "$dir" rev-parse -q --verify refs/heads/developer >/dev/null; then
    if [ "$remote" -eq 1 ] && [ "$read" -eq 0 ]; then
      echo "attention: the remote of $label could not be read: developer not created; the next aiwp update tries again (bash scripts/custom-repos.sh adopt)"
      return 1
    fi
    if [ -n "$r_dev" ]; then
      git -C "$dir" branch -q --track developer refs/remotes/origin/developer ||
        { echo "attention: developer of $label could not be created from its remote: git -C $label branch --track developer origin/developer"; return 1; }
      echo "developer: $label, from developer of its remote $(git -C "$dir" rev-parse --short developer)"
      return 0
    fi
    main="$(git -C "$dir" rev-parse -q --verify 'refs/heads/main^{commit}')" ||
      { echo "attention: $label has no main: developer not created (the git flow without qa starts from main)"; return 1; }
    git -C "$dir" branch -q developer "$main" ||
      { echo "attention: developer of $label could not be created: git -C $label branch developer main"; return 1; }
    echo "developer: $label, created from main $(git -C "$dir" rev-parse --short "$main")"
  fi
  [ "$remote" -eq 1 ] || return 0
  git -C "$dir" rev-parse -q --verify refs/remotes/origin/developer >/dev/null && return 0
  [ -z "$r_dev" ] || return 0
  if [ "$read" -eq 0 ]; then
    echo "attention: the remote of $label could not be read: developer not pushed; the next aiwp update tries again (git -C $label push -u origin developer)"
    rc=1
  elif [ "$push" -eq 0 ]; then
    echo "attention: developer of $label is not on its remote yet: git -C $label push -u origin developer (or the next aiwp update)"
    rc=1
  elif [ -z "$r_main" ]; then
    echo "attention: the remote of $label has no main: developer not pushed; push both: git -C $label push -u origin main developer"
    rc=1
  elif timeout 120 git -C "$dir" push -q -u origin refs/heads/developer:refs/heads/developer 2>/dev/null; then
    echo "pushed: $label developer"
  else
    echo "attention: the push of developer of $label failed; the next aiwp update tries again: git -C $label push -u origin developer"
    rc=1
  fi
  return "$rc"
}

# The checkout of repository $1 (shown as $2) moved from main to developer; else an attention: line, returning 1. The
# gate merges into the branch checked out (developer), and the scripts' commits of custom/ land on it.
adopt_checkout() {
  local dir="$1" label="$2" current
  current="$(git -C "$dir" symbolic-ref -q --short HEAD)" || current=""
  case "$current" in
    developer) return 0 ;;
    main) ;;
    '')
      echo "attention: $label/ is not on a branch: switch it to developer once settled: git -C $label switch developer"
      return 1
      ;;
    *)
      echo "attention: $label/ is on $current, not developer: switch it once settled: git -C $label switch developer"
      return 1
      ;;
  esac
  git -C "$dir" rev-parse -q --verify refs/heads/developer >/dev/null || return 1
  if ! git -C "$dir" merge-base --is-ancestor main developer; then
    echo "attention: main of $label/ has commits developer lacks: it stays on main; bring them to developer, then switch: git -C $label switch developer && git -C $label merge --ff-only main"
    return 1
  fi
  if ! git -C "$dir" switch -q developer 2>/dev/null; then
    echo "attention: $label/ could not switch to developer (an untracked file in the way?): it stays on main: git -C $label switch developer"
    return 1
  fi
  echo "$label/: the checkout is on developer now (it was on main)"
}

# The adoption of one repository $1 (shown as $2; push unless $3 is 0): on main with a tracked change, nothing is done
# there yet, so main and developer never part while the checkout stays on main (the next run adopts it once the change
# is committed); else developer (adopt_repo) and the checkout on it (adopt_checkout). Returns 1 after an attention: line.
adopt_one() {
  local dir="$1" label="$2" push="$3" rc=0
  if [ "$(git -C "$dir" symbolic-ref -q --short HEAD)" = main ] &&
    [ -n "$(git -C "$dir" status --porcelain --untracked-files=no)" ]; then
    echo "attention: $label/ has changes not committed on main: the git flow without qa is adopted there once they are committed (the next aiwp update, or bash scripts/custom-repos.sh adopt)"
    return 1
  fi
  adopt_repo "$dir" "$label" "$push" || rc=1
  if git -C "$dir" rev-parse -q --verify refs/heads/developer >/dev/null; then
    adopt_checkout "$dir" "$label" || rc=1
  fi
  return "$rc"
}

# adopt [--no-push]: the git flow without qa in custom/, its POCs and its tools (aiwp update; product-urgent-fixes
# BR-7, AC-7).
cmd_adopt() {
  local push=1 rc=0 item sha list
  while [ $# -gt 0 ]; do
    case "$1" in
      --no-push) push=0 ;;
      *) die 2 "unknown option for adopt: $1" ;;
    esac
    shift
  done
  [ -d "$custom" ] || return 0
  if [ "$(git -C "$custom" rev-parse --show-toplevel 2>/dev/null)" != "$(cd "$custom" && pwd -P)" ]; then
    echo "attention: custom/ is not a git repository of its own: the git flow without qa is not adopted there"
    return 1
  fi
  adopt_one "$custom" custom "$push" || rc=1
  if sha="$(git -C "$custom" rev-parse -q --verify 'refs/heads/main^{commit}')" && [ "$(copy_commit)" != "$sha" ]; then
    build_copy "$sha" || rc=1
  fi
  list="$(items)"
  while IFS= read -r item; do
    if [ -z "$item" ] || ! is_repo "$custom/$item" || custom_item_outside "$root" "${item%%/*}" "${item#*/}"; then
      continue
    fi
    adopt_one "$custom/$item" "custom/$item" "$push" || rc=1
  done <<<"$list"
  return "$rc"
}

[ $# -gt 0 ] || { usage >&2; exit 2; }
case "$1" in
  -h | --help) usage; exit 0 ;;
esac
for a in "$@"; do
  case "$a" in -h | --help) usage; exit 0 ;; esac
done
command -v git >/dev/null 2>&1 || die 2 "git not found"
cmd="$1"
shift
case "$cmd" in
  plan) cmd_plan_apply plan "$@" ;;
  apply) cmd_plan_apply apply "$@" ;;
  undo) cmd_undo "$@" ;;
  tag) cmd_tag "$@" ;;
  check) cmd_check "$@" ;;
  adopt) cmd_adopt "$@" ;;
  main-copy) cmd_main_copy "$@" ;;
  _main-copy) cmd_main_copy_at "$@" ;;
  _ready) require_custom; require_clean_gitignore "${1:-the item}" || exit 1 ;;
  _build) work="$3"; build_item "$1" "$2" ;;
  _commit) work="$5"; commit_parent "$1" "$2" "$3" "$4" ;;
  *) die 2 "unknown command: $cmd" ;;
esac
