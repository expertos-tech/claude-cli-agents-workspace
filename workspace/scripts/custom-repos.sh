#!/usr/bin/env bash
# Makes custom/pocs/ one git repository holding every POC and custom/tools/ one holding every tool, one folder per
# item, with the history of the type folder taken from the custom/ repository, the parent ignoring it; puts one back
# (undo); and keeps the rule that each published version of a POC or tool has its tag (check; tag for a legacy item
# repository, the tags of a type repository coming from /promote main).
# shellcheck source-path=SCRIPTDIR
set -euo pipefail
# A failure inside $(...) stops the step too (bash 4.4 and later; each step also checks what it made).
shopt -s inherit_errexit 2>/dev/null || true

# Prints the command reference.
usage() {
  cat <<'USAGE'
Usage: scripts/custom-repos.sh plan [<type>...]
       scripts/custom-repos.sh apply [<type>...]
       scripts/custom-repos.sh undo <type>
       scripts/custom-repos.sh tag <item> <version> [--name <tag>]
       scripts/custom-repos.sh check [<item>...]
       scripts/custom-repos.sh adopt [--no-push]
       scripts/custom-repos.sh main-copy [--refresh]

custom/pocs/ is one git repository holding every POC and custom/tools/ one holding every tool (rules/rules.md "Custom
layer"), each a type repository: one folder per item (custom/pocs/<name>/), its index README.md and its .gitignore at
the root. custom/ ignores each one whole: a line /pocs/ or /tools/ in custom/.gitignore, under the line
"# The repositories of the POCs and the tools (scripts/custom-repos.sh)". Like custom/, it follows the git flow without
qa (the kind custom of scripts/git-flow.json): a work branch in a clone of the type repository, /merge into developer,
and /promote main custom/<type> from developer straight to main, each item changed since its last tag released with
its own version and the tag <item>/vX.Y.Z (scripts/flow-direct.py). A type repository is born with developer and main
on the same commit and no remote (the person gives it one, as for custom/); scripts/init-repo.sh makes it with the
first POC or tool of its type, and adds every later one through a work clone and /merge.
<type>: custom/pocs, custom/tools, pocs or tools; an item path (custom/pocs/<name>, pocs/<name>...) names its type,
with the line "custom/<type>/<name>: its type, custom/<type>". No <type>: both. A folder another rule of custom/
ignores (custom/pocs/.gitignore keeps excluded POCs out) is outside the workspace: that .gitignore becomes the root
.gitignore of the type repository and keeps excluding the same POCs there. custom/ must be a git repository of its
own, on a branch.
<item> (tag, check): custom/pocs/<name>, custom/tools/<name>, pocs/<name> or tools/<name>: an item of a type repository
(check), or a POC or tool that an older core made a repository of its own (a legacy item repository:
custom/<type>/<name>/.git, ignored by its line /<type>/<name>/ in custom/.gitignore, under "# POCs and tools that are
repositories of their own (scripts/custom-repos.sh)"); such a repository opens, merges and is promoted as before until
its type becomes one repository.

plan     Read only: one line per type, what apply would do:
           make custom/<type>: <n> item(s) (<names>), <c> commit(s) of its history from custom/
           make custom/<type>: <n> item(s) (<names>), never committed, one initial commit
           ignore custom/<type>: already a repository, custom/ starts ignoring it
           done custom/<type>: one repository, ignored by custom/
           skip custom/<type>: no item
           stop custom/<type>: <why>                        exit 1: a legacy item repository inside, a .git that is
                                                            a file, an open work clone of the type (a clone of a
                                                            legacy item repository, or of custom/ changing <type>/),
                                                            custom/.gitignore with changes not committed, or the line
                                                            /<type>/ with no .git
apply    Per type, nothing changed before every check passed, and the original restored on a failure:
         1. Copy: custom/ is cloned (--bare --no-local) to tmp/custom-repos.<random>/, outside custom/. The history of
            the type folder is extracted on that copy with git plumbing only (no git subtree or filter-repo needed):
            each commit of custom/ that changed the folder (git rev-list --parents -- <type>, the parents rewritten
            to the nearest commit that changed it) becomes a commit whose tree is the folder's, with its author,
            committer, dates and message; a commit that deleted the folder has the empty tree.
         2. The new repository is built in that folder of tmp/, on branch main: the extracted history fetched from
            the copy, then, when there is something, one commit "chore: <type> as it was on disk when it became one
            repository" holding the folders of the items custom/ never committed (not ignored) and the root files
            README.md and .gitignore when custom/ does not track them; every other untracked file stays untracked.
            developer on the commit of main, checked out (born with the git flow without qa). Its .git/info/exclude
            carries the rules of custom/ that applied inside the folder (those with no inner slash, those naming
            paths under it) and the exact list of what custom/ ignores there today, so the local files git ignored
            (.env, builds) stay ignored and are never committed.
         3. The proof, with the folder as the work tree and nothing written in it: the history's tree equals the
            folder's tree in HEAD of custom/; and the files that differ from HEAD or are untracked are the same in
            both repositories, minus exactly what the on-disk commit took.
         4. Only then: one commit in custom/ "chore(custom): <type> becomes one repository" (its body names the
            items and the undo command), made by path with a temporary index (other staged changes of custom/ stay
            out): the line /<type>/ in .gitignore (each line /<type>/<name>/ of that type removed, and the header of
            those lines with the last of them) and the folder removed from the index (git rm --cached: its files stay
            on disk); the index of custom/ for those paths follows. Then the .git of the new repository moves into
            custom/<type>/, and the proof runs again there.
         On a failure the commit, .gitignore, the index of custom/ and the folder are put back as they were.
         Nothing is deleted from disk, nothing is pushed: the history of the folder stays in the history of custom/.
         A type folder that is already a repository is never touched: custom/ only starts ignoring it. A second
         apply changes nothing. The last line names each new repository with no remote:
         git -C custom/<type> remote add origin <url> && git -C custom/<type> push -u origin main developer --tags.
undo     The reverse for a type repository: one commit in custom/ that brings the tree of HEAD of custom/<type> back
         into custom/ at its folder and removes its ignore line; its .git moves to
         .work/undone-repos/<yyyymmdd-hhmmss>-<type>.git (kept, with every commit made there since). Changes not
         committed stay on disk, now changes of custom/. A legacy item repository (<item>) is undone the same way,
         its .git kept as .work/undone-repos/<yyyymmdd-hhmmss>-<type>-<name>.git.
tag      The tag of a published version of a legacy item repository with no developer yet (one with developer gets it
         from /promote main <target>): an annotated tag on HEAD of its repository, v<version> or
         --name <tag> (its own format, which must hold the version). Refused: an item of a type repository (its
         versions are tagged by /promote main custom/<type>); the item is not a repository of its own; tracked files
         with changes not committed; CHANGELOG.md at HEAD has no section "## [<version>]"; the tag exists on another
         commit (a published tag is never moved). The same tag on HEAD: nothing changes. Never pushes: it prints the
         push command when the repository has a remote.
check    Each item of a type repository: every version section "## [<x.y.z...>]" of <item>/CHANGELOG.md at HEAD of
         custom/<type> has a tag <item>/<tag> reachable from HEAD, <tag> named <version> or ending in it after a
         character that is no digit or dot (cache-test/v1.2.0, cache-test/release-1.2.0); /promote main custom/<type>
         makes them. Each legacy item repository: the same for its CHANGELOG.md and its own tags (v1.2.0). One
         "missing tag:" line per version without one, one "not in a repository yet:" line per item still tracked by
         custom/. Read only.
adopt    The adoption of the git flow without qa (aiwp update runs it at every update, aiwp new with --no-push), in
         custom/, in each type repository, and in each legacy item repository of a type that is not one repository
         yet (one outside the workspace left out):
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
  bash scripts/custom-repos.sh apply custom/pocs
  bash scripts/custom-repos.sh undo custom/tools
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
# The header of the lines of legacy item repositories (an older core), and the one of the lines of the types.
HEADER='# POCs and tools that are repositories of their own (scripts/custom-repos.sh)'
TYPE_HEADER='# The repositories of the POCs and the tools (scripts/custom-repos.sh)'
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

# Prints the types to work on, one "pocs" or "tools" per line, once each: the arguments, normalized, or both. An item
# path names its type, with a line on stderr.
types() {
  local a t seen=" "
  if [ $# -eq 0 ]; then
    printf '%s\n' pocs tools
    return 0
  fi
  for a in "$@"; do
    a="${a%/}"
    a="${a#custom/}"
    t="${a%%/*}"
    case "$t" in pocs | tools) ;; *) die 2 "<type> is custom/pocs or custom/tools: $1" ;; esac
    if [ "$a" != "$t" ]; then
      [[ "${a#*/}" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]] || die 2 "<type> is custom/pocs or custom/tools, or an item of one: $a"
      echo "custom/$a: its type, custom/$t" >&2
    fi
    case "$seen" in *" $t "*) continue ;; esac
    seen+="$t "
    printf '%s\n' "$t"
  done
}

# Prints the items to work on, one "<pocs|tools>/<name>" per line: the arguments, normalized, or every folder (tag,
# check and the undo of a legacy item repository).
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

# Prints the item folders of custom/<type>/ on disk, one name per line (no link, no hidden folder).
type_folders() {
  local d
  for d in "$custom/$1"/*/; do
    d="${d%/}"
    [ -d "$d" ] && [ ! -L "$d" ] || continue
    [[ "${d##*/}" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]] || continue
    printf '%s\n' "${d##*/}"
  done
}

# Succeeds when the folder is the root of a git repository of its own.
is_repo() {
  [ -e "$1/.git" ] && [ "$(git -C "$1" rev-parse --show-toplevel 2>/dev/null)" = "$(cd "$1" && pwd -P)" ]
}

# Succeeds when custom/.gitignore holds the ignore line of the path (/<type>/ or /<type>/<name>/).
has_line() {
  [ -f "$custom/.gitignore" ] && grep -qxF -- "/$1/" "$custom/.gitignore"
}

# Prints the state of a legacy item: excluded, broken (its own line, no .git), done, ignore (a repository custom/ still
# tracks or does not ignore), convert (custom/ tracks it) or new (never committed).
item_state() {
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

# Prints why a type cannot become one repository now, or nothing: a .git that is a file, a legacy item repository
# inside, an open work clone of a legacy item repository of the type or of custom/ changing <type>/.
type_stop() {
  local t="$1" name c src base work_name
  if [ -f "$custom/$t/.git" ]; then
    echo "custom/$t/.git is a file, not a repository of its own: move it away first"
    return 0
  fi
  while IFS= read -r name; do
    [ -n "$name" ] || continue
    if [ -e "$custom/$t/$name/.git" ]; then
      echo "custom/$t/$name is a repository of its own: aiwp update brings it into the repository of its type"
      return 0
    fi
  done < <(type_folders "$t")
  for c in "$root/.work/clones"/*/*/; do
    c="${c%/}"
    [ -d "$c" ] || continue
    src="$(git -C "$c" config --get aiwp.source 2>/dev/null)" || continue
    work_name="$(basename "$(dirname "$c")")"
    case "$src/" in
      "$custom/$t/"*)
        echo "the work $work_name has a clone of ${src#"$root"/}: merge or close it first"
        return 0
        ;;
    esac
    [ "$src" = "$custom" ] || continue
    base="$(git -C "$c" config --get aiwp.base 2>/dev/null || echo developer)"
    if [ -n "$(git -C "$c" status --porcelain -- "$t" 2>/dev/null)" ] ||
      [ -n "$(git -C "$c" log --format=%H -n 1 "refs/remotes/origin/$base..HEAD" -- "$t" 2>/dev/null)" ]; then
      echo "the work $work_name changes $t/ in its clone of custom/: merge or close it first"
      return 0
    fi
  done
  return 0
}

# Prints the state of a type: done (a type repository custom/ ignores), ignore (a type repository custom/ does not
# ignore yet), make (something to bring), empty (nothing), or "stop <why>".
state_of_type() {
  local t="$1" why
  if is_repo "$custom/$t"; then
    if has_line "$t" && [ -z "$(git -C "$custom" ls-files -- "$t")" ]; then echo 'done'; else echo ignore; fi
    return 0
  fi
  if has_line "$t"; then
    echo "stop custom/.gitignore ignores custom/$t as one repository, but it has no .git: bring its .git back or remove its line /$t/"
    return 0
  fi
  why="$(type_stop "$t")"
  if [ -n "$why" ]; then
    echo "stop $why"
    return 0
  fi
  if [ -n "$(git -C "$custom" status --porcelain -- .gitignore)" ]; then
    echo "stop custom/.gitignore has changes not committed; commit them first"
    return 0
  fi
  if git -C "$custom" cat-file -e "HEAD:$t" 2>/dev/null || [ -n "$(changed_set parent "$t")" ]; then
    echo make
  else
    echo empty
  fi
}

# Prints the items a type would hold, sorted, one per line: the folders custom/ tracks under it and the folders on disk
# with a file git would keep.
type_items() {
  local t="$1" name
  {
    git -C "$custom" ls-tree -d --name-only "HEAD:$t" 2>/dev/null || true
    while IFS= read -r name; do
      [ -n "$name" ] || continue
      [ -z "$(changed_set parent "$t/$name")" ] || printf '%s\n' "$name"
    done < <(type_folders "$t")
  } | grep -E '^[A-Za-z0-9][A-Za-z0-9._-]*$' | LC_ALL=C sort -u || true
}

# Prints the NUL-separated sorted list of the paths of a folder (a type), relative to it, that differ from HEAD or are
# untracked and not ignored: in custom/ (parent) or in the folder's repository (git dir $3, work tree the folder).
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

# Prints the lines of the list $1 that the list $2 does not hold (both newline-separated, empty lines left out).
minus() {
  LC_ALL=C comm -23 <(printf '%s\n' "$1" | sed '/^$/d' | LC_ALL=C sort -u) <(printf '%s\n' "$2" | sed '/^$/d' | LC_ALL=C sort -u)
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

# Prints the exclude file of the new repository of a type folder: the rules of custom/ that applied inside the folder,
# then the exact list of what custom/ ignores there today. The folder's own .gitignore files are in its tree.
exclude_rules() {
  local item="$1" file line neg body full
  echo "# The ignore rules custom/ applied to this folder before it became one repository"
  echo "# (scripts/custom-repos.sh): the local files they kept out of git stay out."
  for file in "$(git -C "$custom" rev-parse --absolute-git-dir)/info/exclude" "$custom/.gitignore"; do
    [ -f "$file" ] || continue
    while IFS= read -r line || [ -n "$line" ]; do
      line="${line%$'\r'}"
      case "$line" in '' | '#'*) continue ;; esac
      neg=""
      body="$line"
      case "$body" in '!'*) neg='!'; body="${body#!}" ;; esac
      case "${body%/}" in
        */*)
          case "$body" in '**/'*) printf '%s\n' "$line"; continue ;; esac
          full="${body#/}"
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

# Prints the text of custom/.gitignore with the line of a path ($1: a type, or a legacy item <type>/<name>) added under
# its header or removed ($2 add|remove). Adding a type drops every line /<type>/<name>/ of that type; a header goes
# with the last line under it.
gitignore_with() {
  local path="$1" how="$2" file=/dev/null
  [ ! -f "$custom/.gitignore" ] || file="$custom/.gitignore"
  P="/$path/" HOW="$how" TYPE="${path%%/*}" ISTYPE="$([ "$path" = "${path%%/*}" ] && echo 1 || echo 0)" \
    TH="$TYPE_HEADER" IH="$HEADER" awk '
    { l[NR] = $0 }
    END {
      p = ENVIRON["P"]; how = ENVIRON["HOW"]; t = ENVIRON["TYPE"]; istype = ENVIRON["ISTYPE"] == "1"
      th = ENVIRON["TH"]; ih = ENVIRON["IH"]
      n = 0
      for (i = 1; i <= NR; i++) {
        x = l[i]
        if (x == p) continue
        if (how == "add" && istype && index(x, "/" t "/") == 1 && x ~ /^\/(pocs|tools)\/[^\/]+\/$/) continue
        o[++n] = x
      }
      items = 0; types = 0
      for (i = 1; i <= n; i++) {
        if (o[i] ~ /^\/(pocs|tools)\/[^\/]+\/$/) items = 1
        if (o[i] ~ /^\/(pocs|tools)\/$/) types = 1
      }
      if (how == "add") { if (istype) types = 1; else items = 1 }
      h = istype ? th : ih
      m = 0; placed = 0
      for (i = 1; i <= n; i++) {
        x = o[i]
        if (x == ih && !items) continue
        if (x == th && !types) continue
        out[++m] = x
        if (how == "add" && x == h && !placed) { out[++m] = p; placed = 1 }
      }
      while (m > 0 && out[m] == "") m--
      if (how == "add" && !placed) {
        if (m > 0) out[++m] = ""
        out[++m] = h
        out[++m] = p
      }
      for (i = 1; i <= m; i++) print out[i]
    }' "$file"
}

# _commit, run as a process of its own so that set -e holds in every step: the commit of custom/ for <item> (a type, or
# a legacy item repository put back) with a
# temporary index, so the index of custom/ is not touched: .gitignore as the file $2 and the folder either removed
# (remove) or set to the tree $4 (put). Moves HEAD only from the commit it read (compare and swap). Prints the commit;
# the caller then writes .gitignore on disk and resets the index entries of those paths to it.
commit_parent() {
  local item="$1" gi="$2" how="$3" tree="${4:-}" head blob idx newtree commit msg names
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
    names=""
    [ ! -f "$work/items" ] || names="$(tr '\n' ' ' <"$work/items" | sed 's/ $//; s/ /, /g')"
    msg="chore(custom): $item becomes one repository"$'\n\n'"Its items: ${names:-none yet}."$'\n'"Its history is in $item/.git, branches main and developer; custom/ ignores the folder and keeps its earlier history."$'\n'"Undo: bash scripts/custom-repos.sh undo custom/$item"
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

# _build, run as a process of its own so that set -e holds in every step: builds the repository of one type in
# $work/new from a copy of custom/ and proves it against the folder, writing nothing in custom/ or in the folder.
# Writes $work/count (its commits), $work/items (its items) and $work/item.set (the paths that differ from its HEAD
# or are untracked). Exit 3: no file git would keep; any other failure: non-zero, with the reason.
build_type() {
  local t="$1" dir="$custom/$1" head copy tip="" gd parent_set new_set n=0 tree commit taken name f adds=()
  head="$(git -C "$custom" rev-parse HEAD)"
  copy="$work/copy.git"
  git clone -q --bare --no-local "$custom" "$copy" 2>/dev/null || { echo "custom/ could not be copied" >&2; return 1; }
  if [ -n "$(git -C "$copy" rev-list -n 1 "$head" -- "$t")" ]; then
    tip="$(split_history "$copy" "$t" "$head")"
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
  exclude_rules "$t" >"$gd/info/exclude"
  parent_set="$(changed_set parent "$t")"
  if git -C "$custom" cat-file -e "HEAD:$t" 2>/dev/null; then
    git --git-dir="$gd" --work-tree="$dir" read-tree HEAD
    [ "$(git --git-dir="$gd" rev-parse 'HEAD^{tree}')" = "$(git -C "$custom" rev-parse "HEAD:$t")" ] ||
      { echo "the extracted tree differs from the folder in custom/" >&2; return 1; }
  fi
  # The commit of what is on disk: the folders of the items custom/ never committed, and the root files it does not
  # track; every other untracked file stays untracked.
  while IFS= read -r name; do
    [ -n "$name" ] || continue
    # A folder custom/ ignores (an excluded POC) stays outside, ignored by the new repository too.
    if ! git -C "$custom" cat-file -e "HEAD:$t/$name" 2>/dev/null && ! git -C "$custom" check-ignore -q -- "$t/$name/"; then
      adds+=("$name")
    fi
  done < <(type_folders "$t")
  for f in README.md .gitignore; do
    if [ -f "$dir/$f" ] && ! git -C "$custom" cat-file -e "HEAD:$t/$f" 2>/dev/null; then adds+=("$f"); fi
  done
  if [ "${#adds[@]}" -gt 0 ]; then
    git --git-dir="$gd" --work-tree="$dir" add -A -- "${adds[@]}"
    tree="$(git --git-dir="$gd" write-tree)"
    if [ -z "$tip" ] || [ "$tree" != "$(git --git-dir="$gd" rev-parse 'refs/heads/main^{tree}')" ]; then
      commit="$(printf 'chore: %s as it was on disk when it became one repository\n' "$t" |
        git --git-dir="$gd" commit-tree "$tree" ${tip:+-p "$tip"})"
      git --git-dir="$gd" update-ref refs/heads/main "$commit"
      n=$((n + 1))
    fi
  fi
  git --git-dir="$gd" rev-parse -q --verify refs/heads/main >/dev/null || return 3
  # The proof: what differs or is untracked is the same as in custom/, minus exactly what the commit of the disk took.
  if [ -n "$tip" ]; then
    taken="$(git --git-dir="$gd" diff --name-only --no-renames "$tip" refs/heads/main | LC_ALL=C sort -u)"
  else
    taken="$(git --git-dir="$gd" ls-tree -r --name-only refs/heads/main | LC_ALL=C sort -u)"
  fi
  new_set="$(changed_set item "$t" "$gd")"
  [ -z "$(minus "$taken" "$parent_set")" ] ||
    { echo "the commit of what is on disk holds files custom/ did not show as new" >&2; return 1; }
  [ "$new_set" = "$(minus "$parent_set" "$taken")" ] ||
    { echo "the files changed or untracked would differ in the new repository" >&2; return 1; }
  # Born with the git flow without qa: developer on the commit of main, checked out.
  git --git-dir="$gd" update-ref refs/heads/developer "$(git --git-dir="$gd" rev-parse refs/heads/main)"
  git --git-dir="$gd" symbolic-ref HEAD refs/heads/developer
  [ -z "$(git --git-dir="$gd" fsck --connectivity-only --no-dangling 2>&1)" ] ||
    { echo "the new repository is missing objects" >&2; return 1; }
  rm -rf "$copy"
  printf '%s\n' "$n" >"$work/count"
  python3 -I -B "$root/scripts/type-repo.py" items --repo "$work/new" --rev refs/heads/main >"$work/items"
  printf '%s\n' "$new_set" >"$work/item.set"
}

# Prints "git -C custom/<type> remote add ..." when the repository has no remote, or nothing.
no_remote_line() {
  git -C "$custom/$1" remote get-url origin >/dev/null 2>&1 && return 0
  echo "attention: nothing was pushed; custom/$1 has no remote: git -C custom/$1 remote add origin <url> && git -C custom/$1 push -u origin main developer --tags (and push custom/ when the person agrees)"
}

# Builds (_build), then installs the repository of one type; on a failure puts everything back. Returns 1 on a failure.
convert_type() {
  local t="$1" dir="$custom/$1" head commit="" rc=0 why item_set names
  head="$(git -C "$custom" rev-parse HEAD)"
  new_work
  why="$(bash "$self" _build "$t" "$work" 2>&1 >/dev/null)" || rc=$?
  if [ "$rc" -eq 3 ]; then
    echo "skip custom/$t: no file git would keep"
    rm -rf "$work"
    return 0
  fi
  if [ "$rc" -ne 0 ]; then
    why="${why##*$'\n'}"
    echo "failed: custom/$t: ${why:-the new repository could not be built}; nothing changed" >&2
    rm -rf "$work"
    return 1
  fi
  item_set="$(cat "$work/item.set")"
  names="$(tr '\n' ' ' <"$work/items" | sed 's/ $//; s/ /, /g')"
  save_parent
  gitignore_with "$t" add >"$work/gitignore.after"
  if commit="$(bash "$self" _commit "$t" "$work/gitignore.after" remove "" "$work")" &&
    cp "$work/gitignore.after" "$custom/.gitignore" &&
    git -C "$custom" reset -q "$commit" -- .gitignore "$t" 2>/dev/null &&
    [ ! -e "$dir/.git" ] && mkdir -p "$dir" && mv "$work/new/.git" "$dir/.git" 2>/dev/null &&
    is_repo "$dir" && [ "$(changed_set item "$t" "$dir/.git")" = "$item_set" ] &&
    [ -z "$(git -C "$custom" ls-files -- "$t")" ] && git -C "$custom" check-ignore -q -- "$t/"; then
    echo "made: custom/$t, one repository on main with $(cat "$work/count") commit(s) holding ${names:-no item yet}, developer on the same commit and checked out; custom/ $(git -C "$custom" rev-parse --short HEAD) ignores it"
    rm -rf "$work"
    return 0
  fi
  [ ! -d "$dir/.git" ] || [ -e "$work/new/.git" ] || mv "$dir/.git" "$work/new/.git"
  if restore_parent "$head" "$commit"; then
    rm -rf "$work"
    echo "failed: custom/$t: custom/ and the folder were put back as they were" >&2
  else
    echo "failed: custom/$t: custom/ could not be put back; its .gitignore and index are saved in ${work#"$root"/}" >&2
  fi
  return 1
}

# custom/ starts ignoring a type folder that is already a repository: the ignore line and the index removal.
ignore_type() {
  local t="$1" head commit=""
  head="$(git -C "$custom" rev-parse HEAD)"
  require_clean_gitignore "custom/$t" || return 1
  new_work
  save_parent
  gitignore_with "$t" add >"$work/gitignore.after"
  if commit="$(bash "$self" _commit "$t" "$work/gitignore.after" remove "" "$work")" &&
    cp "$work/gitignore.after" "$custom/.gitignore" &&
    git -C "$custom" reset -q "$commit" -- .gitignore "$t" 2>/dev/null; then
    rm -rf "$work"
    echo "ignored: custom/$t, already a repository; custom/ $(git -C "$custom" rev-parse --short HEAD) ignores it"
    return 0
  fi
  restore_parent "$head" "$commit" || true
  rm -rf "$work"
  echo "failed: custom/$t: custom/ was put back as it was" >&2
  return 1
}

# plan and apply.
cmd_plan_apply() {
  local mode="$1" t state rc=0 n c list names made=()
  shift
  require_custom
  list="$(types "$@")"
  while IFS= read -r t; do
    [ -n "$t" ] || continue
    state="$(state_of_type "$t")"
    case "$state" in
      'done') echo "done custom/$t: one repository, ignored by custom/" ;;
      empty) echo "skip custom/$t: no item" ;;
      'stop '*)
        echo "stop custom/$t: ${state#stop }" >&2
        rc=1
        ;;
      ignore)
        if [ "$mode" = plan ]; then
          echo "ignore custom/$t: already a repository, custom/ starts ignoring it"
        elif ignore_type "$t"; then
          made+=("$t")
        else
          rc=1
        fi
        ;;
      make)
        if [ "$mode" = plan ]; then
          names="$(type_items "$t")"
          n="$(printf '%s\n' "$names" | sed '/^$/d' | wc -l | tr -d ' ')"
          names="$(printf '%s\n' "$names" | sed '/^$/d' | tr '\n' ' ' | sed 's/ $//; s/ /, /g')"
          c="$(git -C "$custom" rev-list --count HEAD -- "$t")"
          if [ "$c" -gt 0 ]; then
            echo "make custom/$t: $n item(s) (${names:-none}), $c commit(s) of its history from custom/"
          else
            echo "make custom/$t: $n item(s) (${names:-none}), never committed, one initial commit"
          fi
        elif convert_type "$t"; then
          ! is_repo "$custom/$t" || made+=("$t")
        else
          rc=1
        fi
        ;;
    esac
  done <<<"$list"
  if [ "$mode" = apply ] && [ "$rc" -eq 0 ]; then
    for t in ${made[@]+"${made[@]}"}; do no_remote_line "$t"; done
  fi
  return "$rc"
}

# undo: a type repository (or a legacy item repository) back into custom/.
cmd_undo() {
  local arg path dir head tree commit="" before after keep stamp
  [ $# -eq 1 ] || die 2 "usage: undo <type>"
  require_custom
  arg="${1%/}"
  arg="${arg#custom/}"
  if [[ "$arg" =~ ^(pocs|tools)/[A-Za-z0-9][A-Za-z0-9._-]*$ ]] && ! is_repo "$custom/${arg%%/*}" && is_repo "$custom/$arg"; then
    path="$(items "$arg")"
    [ "$(item_state "$path")" = 'done' ] || die 1 "custom/$path is not a repository of its own ignored by custom/: nothing to undo"
  else
    path="$(types "$1")"
    [ "$(state_of_type "$path")" = 'done' ] || die 1 "custom/$path is not one repository ignored by custom/: nothing to undo"
  fi
  dir="$custom/$path"
  tree="$(git -C "$dir" rev-parse -q --verify 'HEAD^{tree}')" || die 1 "custom/$path has no commit: nothing to bring back"
  require_clean_gitignore "custom/$path" || exit 1
  head="$(git -C "$custom" rev-parse HEAD)"
  before="$(changed_set item "$path" "$dir/.git")"
  new_work
  git -C "$custom" fetch -q --no-tags "$dir" "+HEAD:refs/custom-repos/undo" || { rm -rf "$work"; die 1 "the commits of custom/$path could not be read into custom/; nothing changed"; }
  save_parent
  gitignore_with "$path" remove >"$work/gitignore.after"
  stamp="$(date +%Y%m%d-%H%M%S)"
  case "$path" in */*) keep="$root/.work/undone-repos/$stamp-${path%%/*}-${path#*/}.git" ;; *) keep="$root/.work/undone-repos/$stamp-$path.git" ;; esac
  mkdir -p "$(dirname "$keep")"
  if commit="$(bash "$self" _commit "$path" "$work/gitignore.after" put "$tree" "$work")" &&
    { if [ -s "$work/gitignore.after" ]; then cp "$work/gitignore.after" "$custom/.gitignore"; else rm -f "$custom/.gitignore"; fi; } &&
    [ ! -e "$keep" ] && mv "$dir/.git" "$keep" &&
    git -C "$custom" reset -q "$commit" -- .gitignore "$path" 2>/dev/null; then
    git -C "$custom" update-ref -d refs/custom-repos/undo
    after="$(changed_set parent "$path")"
    rm -rf "$work"
    [ "$after" = "$before" ] || echo "attention: the changes not committed of custom/$path differ from those its repository showed; check git -C custom status -- $path"
    echo "undone: custom/$path is in custom/ again ($(git -C "$custom" rev-parse --short HEAD)); its .git is kept in ${keep#"$root"/}"
    return 0
  fi
  [ -e "$dir/.git" ] || [ ! -d "$keep" ] || mv "$keep" "$dir/.git"
  restore_parent "$head" "$commit" || true
  git -C "$custom" update-ref -d refs/custom-repos/undo 2>/dev/null || true
  rm -rf "$work"
  die 1 "undo of custom/$path failed: custom/ and the folder were put back as they were"
}

# Prints the version sections of the changelog <file> (default CHANGELOG.md; an item of a type repository:
# <item>/CHANGELOG.md) at HEAD of the repository $1, one version per line (Unreleased out).
versions_of() {
  git -C "$1" show "HEAD:${2:-CHANGELOG.md}" 2>/dev/null |
    sed -nE 's/^## \[([0-9]+\.[0-9]+\.[0-9]+[^]]*)\].*/\1/p' | tr -d '\r' || true
}

# Succeeds when the repository $1 has a tag reachable from HEAD for version $2 (the version, or ending in it after a
# character that is no digit or dot); with <item> ($3), only the tags <item>/... of that item of a type repository
# count, read without that part (cache-test/v1.2.0 is v1.2.0).
has_tag_for() {
  local t
  while IFS= read -r t; do
    if [ -n "${3:-}" ]; then
      case "$t" in "$3"/*) t="${t#"$3"/}" ;; *) continue ;; esac
    fi
    [ "$t" = "$2" ] && return 0
    case "$t" in *"$2") [[ "${t%"$2"}" =~ [^0-9.]$ ]] && return 0 ;; esac
  done < <(git -C "$1" tag --merged HEAD)
  return 1
}

# tag: the tag of a published version of a legacy item repository.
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
  ! is_repo "$custom/${item%%/*}" ||
    die 1 "custom/$item is an item of the repository custom/${item%%/*}: its versions are tagged by /promote main custom/${item%%/*}"
  is_repo "$dir" || die 1 "custom/$item is not a repository of its own: tag is for a legacy item repository"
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

# check: the tags of the published versions of each item: of a type repository, the sections of <item>/CHANGELOG.md
# against its tags <item>/...; of a legacy item repository, its CHANGELOG.md against its tags.
cmd_check() {
  local item dir v rc=0 list
  require_custom
  list="$(items "$@")"
  while IFS= read -r item; do
    [ -n "$item" ] || continue
    dir="$custom/$item"
    if is_repo "$custom/${item%%/*}"; then
      while IFS= read -r v; do
        [ -n "$v" ] || continue
        has_tag_for "$custom/${item%%/*}" "$v" "${item#*/}" && continue
        echo "missing tag: custom/$item $v (a version of ${item#*/}/CHANGELOG.md with no tag ${item#*/}/...: the tags of a type repository come from /promote main custom/${item%%/*})"
        rc=1
      done < <(versions_of "$custom/${item%%/*}" "${item#*/}/CHANGELOG.md")
      continue
    fi
    case "$(item_state "$item")" in
      excluded | broken) continue ;;
      convert | new)
        echo "not in a repository yet: custom/$item (bash scripts/custom-repos.sh apply custom/${item%%/*})"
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

# adopt [--no-push]: the git flow without qa in custom/, its type repositories and the legacy item repositories of a
# type that is not one repository yet (aiwp update; product-urgent-fixes BR-7, AC-7).
cmd_adopt() {
  local push=1 rc=0 t name sha list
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
  for t in pocs tools; do
    if is_repo "$custom/$t"; then
      adopt_one "$custom/$t" "custom/$t" "$push" || rc=1
      continue
    fi
    # A type that is not one repository yet: its legacy item repositories.
    list="$(type_folders "$t")"
    while IFS= read -r name; do
      if [ -z "$name" ] || ! is_repo "$custom/$t/$name" || custom_item_outside "$root" "$t" "$name"; then
        continue
      fi
      adopt_one "$custom/$t/$name" "custom/$t/$name" "$push" || rc=1
    done <<<"$list"
  done
  return "$rc"
}

# _ready <type>: what scripts/init-repo.sh needs before it writes the first item of a type: custom/ ready, its
# .gitignore clean, no stop reason (state_of_type). Exit 1 with the reason.
cmd_ready() {
  local t state
  [ $# -eq 1 ] || die 2 "usage: _ready <type>"
  require_custom
  t="$(types "$1")"
  require_clean_gitignore "custom/$t" || exit 1
  state="$(state_of_type "$t")"
  case "$state" in 'stop '*) echo "refused: custom/$t: ${state#stop }" >&2; exit 1 ;; esac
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
  _ready) cmd_ready "$@" ;;
  _build) work="$2"; build_type "$1" ;;
  _commit) work="$5"; commit_parent "$1" "$2" "$3" "$4" ;;
  *) die 2 "unknown command: $cmd" ;;
esac
