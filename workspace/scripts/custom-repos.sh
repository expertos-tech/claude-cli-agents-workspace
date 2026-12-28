#!/usr/bin/env bash
# Makes custom/pocs/ one git repository holding every POC and custom/tools/ one holding every tool, one folder per
# item, with the history of the type folder taken from the custom/ repository and the history of each POC or tool an
# older core made a repository of its own, the parent ignoring it; puts one back (undo); and keeps the rule that each
# published version of a POC or tool has its tag (check; tag for a legacy item repository, the tags of a type
# repository coming from /promote main). Libraries: lib/item-history.sh (an item's history under its folder),
# lib/type-legacy.sh (the legacy item repositories and the combination), lib/type-journal.sh (the switch's journal).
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
apply brings it into the repository of its type (aiwp update runs it, through adopt).

plan     Read only (the remotes are read by apply): one line per type, what apply would do:
           make custom/<type>: <n> item(s) (<names>), <c> commit(s) of its history from custom/
           make custom/<type>: <n> item(s) (<names>), never committed, one initial commit
           make custom/<type>: <n> item(s): <a> from custom/ (<c> commit(s)), <b> repositories of their own (<t> tag(s)
             become <item>/<tag>), <d> never committed
           ignore custom/<type>: already a repository, custom/ starts ignoring it
           done custom/<type>: one repository, ignored by custom/
           skip custom/<type>: no item
           resume custom/<type>: a migration a run left halfway; apply finishes it or puts everything back
           stop custom/<type>: <why>                        exit 1: a .git that is a file, an open work clone of the
                                                            type (a clone of a legacy item repository, or of custom/
                                                            changing <type>/), custom/.gitignore with changes not
                                                            committed, staged changes of custom/ under <type>/ (the
                                                            switch would drop that staged version), the line /<type>/
                                                            with no .git, or a legacy item
                                                            repository that cannot come yet (a name git refuses in a
                                                            ref, a linked worktree, no commit, no main, a checkout on
                                                            another branch than developer, or than main when it has
                                                            no developer, a detached HEAD, main with commits
                                                            developer lacks), with the way out
           kept: custom/<type>/<name> had a repository of its own, now .work/item-repos/<type>-<name>.git (its remote
             <url> stays); it still holds what is nowhere else: <its other branches, tags not brought, stash, other
             refs, staged paths>; when you no longer need it: rm -rf .work/item-repos/<type>-<name>.git (its map
             .work/item-repos/<type>-<name>.map stays, for the requests of that repository)
                                                            while that kept repository is there; what it still holds
                                                            is read from it each time
           embedded custom/<type>/<name>: a repository inside the type repository: not brought (never touched)
apply    Per type, nothing changed before every check passed, and the original restored on a failure; its work
         folder is .work/type-repos/<type>/ (never through a link):
         1. Read: the remote of each legacy item repository, when it has one: its developer and main into
            refs/remotes/origin/, the tags it lacks (a fetch; nothing is ever pushed there). A local developer or main
            the remote is ahead of, or a developer only the remote has: a stop with the command. A remote that cannot
            be read: an attention: line, and what is local is brought.
         2. Copy: custom/ is cloned (--bare --no-local) into the work folder. The history of the type folder is
            extracted on that copy with git plumbing only (no git subtree or filter-repo needed): each commit of
            custom/ that changed the folder (the parents rewritten to the nearest commit that changed it) becomes a
            commit whose tree is the folder's, with its author, committer, dates and message; a commit that deleted the
            folder has the empty tree.
         3. Each legacy item repository: its main, developer and every tag fetched; every commit reachable from them
            rewritten the same way under its folder (<name>/), each tag made <name>/<tag> (an annotated one keeps its
            tagger and message; one on a tree or a blob stays, named). Its other branches, its stash, its other refs
            (notes...) and the staged version of its paths (the files on disk are brought) are not: an attention: line
            names each, kept with its repository, with the command that shows it.
         4. The new repository, on branch main: that history, with each legacy item at its own main (one commit
            "chore(custom): <type> becomes one repository" joining them; a legacy item wins over a folder of its name),
            then, when there is something, one commit "chore: <type> as it was on disk when it became one repository"
            holding the folders of the items custom/ never committed (not ignored, not a legacy item repository,
            which comes in step 3 whether custom/ ignores it or not) and the root files README.md and
            .gitignore when custom/ does not track them; every other untracked file stays untracked. developer on main,
            or, when a legacy item has commits beyond its main, one commit on it (first parent main, then the developer
            of each such item) holding each at its own developer: main never holds unreleased work, main is an
            ancestor of developer. developer checked out. Its .git/info/exclude carries the rules of custom/ that
            applied inside the folder and the exact list of what custom/ ignores there today, and per legacy item its
            own .git/info/exclude under its folder and the exact list of what it ignores, so the local files git
            ignored (.env, builds) stay ignored and are never committed.
         5. The proof, with the folder as the work tree and nothing written in it: the history's tree equals the
            folder's tree in HEAD of custom/; each legacy item holds its own main and developer trees; the files that
            differ from HEAD or are untracked are those custom/ and each legacy item repository show, minus exactly
            what the on-disk commit took.
         6. Only then the switch, each step written in the journal of the work folder before it runs: one commit in
            custom/ "chore(custom): <type> becomes one repository", made with a temporary index (other staged changes
            of custom/ stay out): the line /<type>/ in .gitignore (each line /<type>/<name>/ of that type removed, and
            the header of those lines with the last of them) and the folder removed from the index (its files stay on
            disk); the index of custom/ for those paths follows. Each legacy item repository's .git moves (a rename)
            to .work/item-repos/<type>-<name>.git (-2, -3... when taken), core.bare set, its remote kept, with the map
            <type>-<name>.map of its old commits to the new ones. Then the .git of the new repository moves into
            custom/<type>/, and the proof runs again there.
         7. The report: made:, tags: (the renamed tags), kept: (what each kept repository still holds that is nowhere
            else, and the command that removes it; its map stays) and
            an attention: line for the paths not committed in custom/<type> (its gate refuses while they are there).
         On a failure everything is put back as it was, in reverse order. A run that stopped (killed, a power cut) is
         taken up by the next apply first: finished when its new repository is in place, else put back and run
         again. Nothing is deleted, nothing is pushed: the history of the folder stays in the history of custom/,
         each legacy item repository stays whole in .work/item-repos/ and on its remote. A type folder that is
         already a repository is never touched: custom/ only starts ignoring it. A second apply changes nothing. The
         last line names each new repository with no remote:
         git -C custom/<type> remote add origin <url> && git -C custom/<type> push -u origin main developer --tags.
         With no git identity configured, its commits are made as aiwp (as aiwp new does). Test hooks:
         AIWP_TEST_DIE_AT=<point> kills it right after built, committed, gitignore, moved:<name>, installed or proved,
         between a journal line and its step (journal:committed, journal:moved:<name>, journal:installed), or inside
         the removal of the work folder (removing);
         AIWP_TEST_FAIL_AT=proof makes the proof in place fail, AIWP_TEST_FAIL_AT=moved:<name> the move of that .git
         halfway (renamed, its map not yet).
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
         custom/ and in each type repository. Each type that is not one repository yet and has something to bring
         (or a migration a run left halfway) first runs apply custom/<type> in a process of its own, only while
         custom/ is on developer; a stop or a failure there is an attention: line, and the other type and the rest go
         on (the next run tries again):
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
for lib in projects item-history type-legacy type-journal; do
  [ -r "$root/scripts/lib/$lib.sh" ] || { echo "error: scripts/lib/$lib.sh not found" >&2; exit 2; }
done
# shellcheck source=lib/projects.sh
. "$root/scripts/lib/projects.sh"
# shellcheck source=lib/item-history.sh
. "$root/scripts/lib/item-history.sh"
# shellcheck source=lib/type-legacy.sh
. "$root/scripts/lib/type-legacy.sh"
# shellcheck source=lib/type-journal.sh
. "$root/scripts/lib/type-journal.sh"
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

# clone_record <work>/<clone>: the record of a work clone, as scripts/aiwp-cmds.sh record prints it (branch=<name>, then
# one <key>=<value> per key it holds; a record an older core left read as its adoption would give it, with --dry-run:
# nothing is written in the clone). Status 1, nothing printed, for a folder that is no work branch path; 2, the
# command's last line printed, when the record cannot be read (the components missing, among others).
clone_record() {
  local said rc=0
  said="$(bash "$root/scripts/aiwp-cmds.sh" --dry-run record "$1" 2>&1)" || rc=$?
  case "$rc" in
    0) printf '%s\n' "$said" | grep -E '^[A-Za-z][A-Za-z0-9-]*=' || true ;;
    1) return 1 ;;
    *)
      printf '%s\n' "$said" | tail -n 1
      return 2
      ;;
  esac
}

# record_value <record> <key>: the value of a key of a record clone_record printed (nothing when it is not there).
record_value() { printf '%s\n' "$1" | sed -n "s/^$2=//p" | head -n 1; }

# Prints why a type cannot become one repository now, or nothing: a .git that is a file, a legacy item repository that
# cannot come yet (legacy_stop), an open work clone of a legacy item repository of the type or of custom/ changing
# <type>/, or a work clone whose record cannot be read.
type_stop() {
  local t="$1" name c src base work_name why rec rc
  if [ -f "$custom/$t/.git" ]; then
    echo "custom/$t/.git is a file, not a repository of its own: move it away first"
    return 0
  fi
  while IFS= read -r name; do
    [ -n "$name" ] || continue
    why="$(legacy_stop "$t" "$name")"
    if [ -n "$why" ]; then
      echo "$why"
      return 0
    fi
  done < <(legacy_items "$t")
  for c in "$root/.work/clones"/*/*/; do
    c="${c%/}"
    [ -d "$c" ] && [ -e "$c/.git" ] || continue
    work_name="$(basename "$(dirname "$c")")"
    rc=0
    rec="$(clone_record "$work_name/$(basename "$c")")" || rc=$?
    case "$rc" in
      0) ;;
      1) continue ;;
      *)
        echo "the record of the clone $work_name/$(basename "$c") cannot be read ($rec): fix it, or merge or close the work first"
        return 0
        ;;
    esac
    src="$(record_value "$rec" source)"
    [ -n "$src" ] || continue
    case "$src/" in
      "$custom/$t/"*)
        echo "the work $work_name has a clone of ${src#"$root"/}: merge or close it first"
        return 0
        ;;
    esac
    [ "$src" = "$custom" ] || continue
    base="$(record_value "$rec" base)"
    [ -n "$base" ] || base=developer
    if [ -n "$(git -C "$c" status --porcelain -- "$t" 2>/dev/null)" ] ||
      [ -n "$(git -C "$c" log --format=%H -n 1 "refs/remotes/origin/$base..HEAD" -- "$t" 2>/dev/null)" ]; then
      echo "the work $work_name changes $t/ in its clone of custom/: merge or close it first"
      return 0
    fi
  done
  return 0
}

# Prints the stop reason when custom/ has staged changes under <type>/, with the way out, or nothing: the switch
# resets the index of custom/ there, and a staged version would be lost (a staged change elsewhere stays out of it).
staged_stop() {
  [ -z "$(git -C "$custom" diff --cached --name-only HEAD -- "$1" 2>/dev/null)" ] ||
    echo "custom/ has staged changes under $1/ (git -C custom diff --cached -- $1): commit them (git -C custom commit) or unstage them (git -C custom restore --staged -- $1) first"
}

# Prints the state of a type: done (a type repository custom/ ignores), ignore (a type repository custom/ does not
# ignore yet), make (something to bring: a folder custom/ tracks, a file it would keep, a legacy item repository),
# empty (nothing), or "stop <why>".
state_of_type() {
  local t="$1" why
  if is_repo "$custom/$t"; then
    if has_line "$t" && [ -z "$(git -C "$custom" ls-files -- "$t")" ]; then
      echo 'done'
    elif why="$(staged_stop "$t")" && [ -n "$why" ]; then
      echo "stop $why"
    else
      echo ignore
    fi
    return 0
  fi
  if has_line "$t"; then
    echo "stop custom/.gitignore ignores custom/$t as one repository, but it has no .git: bring its .git back or remove its line /$t/"
    return 0
  fi
  if ! git -C "$custom" cat-file -e "HEAD:$t" 2>/dev/null && [ -z "$(changed_set parent "$t")" ] &&
    [ -z "$(legacy_items "$t")" ]; then
    echo empty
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
  why="$(staged_stop "$t")"
  if [ -n "$why" ]; then
    echo "stop $why"
    return 0
  fi
  echo make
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
# then the exact list of what custom/ ignores there today. The folder's own .gitignore files are in its tree. The
# legacy items named after <item> (custom/ ignored each whole) are left out: their rules come from legacy_exclude.
exclude_rules() {
  local item="$1" file line neg body full legacy=" "
  shift
  for line in "$@"; do legacy+="$line "; done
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
          case "$full" in "$item/"?*) ;; *) continue ;; esac
          full="${full#"$item"/}"
          case "$legacy" in *" ${full%%/*} "*) continue ;; esac
          printf '%s/%s\n' "$neg" "$full"
          ;;
        *) printf '%s\n' "$line" ;;
      esac
    done <"$file"
  done
  git -C "$custom" ls-files -z --others --ignored --exclude-standard --directory -- "$item" |
    while IFS= read -r -d '' line; do
      line="${line#"$item"/}"
      [ -n "$line" ] || continue
      case "$legacy" in *" ${line%%/*} "*) continue ;; esac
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
      # The line goes after the header and the lines of its kind under it; a header that goes takes the blank line
      # before it.
      m = 0; placed = 0; pending = 0
      kind = istype ? "^/(pocs|tools)/$" : "^/(pocs|tools)/[^/]+/$"
      for (i = 1; i <= n; i++) {
        x = o[i]
        if (pending && x !~ kind) { out[++m] = p; placed = 1; pending = 0 }
        if ((x == ih && !items) || (x == th && !types)) { if (m > 0 && out[m] == "") m--; continue }
        out[++m] = x
        if (how == "add" && x == h && !placed) pending = 1
      }
      if (pending) { out[++m] = p; placed = 1 }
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
# a legacy item repository put back) with a temporary index, so the index of custom/ is not touched: .gitignore as the
# file $2 and the folder either removed (remove) or set to the tree $4 (put), its parent HEAD. Prints the commit; the
# caller moves HEAD to it from that parent (move_parent), then writes .gitignore on disk and resets the index entries
# of those paths to it.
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
  printf '%s\n' "$msg" | git -C "$custom" commit-tree "$newtree" -p "$head" -F -
}

# Moves HEAD of custom/ from <head> to <commit> (compare and swap: refused when it moved meanwhile).
move_parent() {
  git -C "$custom" update-ref -m "custom-repos: ${3:-custom}" HEAD "$2" "$1"
}

# Puts .gitignore and the index file of custom/ back as save_parent saved them.
restore_files() {
  local index_file
  index_file="$(git -C "$custom" rev-parse --absolute-git-dir)/index"
  if [ -f "$work/gitignore.before" ]; then cp -p "$work/gitignore.before" "$custom/.gitignore"; else rm -f "$custom/.gitignore"; fi
  if [ -f "$work/index.before" ]; then cp -p "$work/index.before" "$index_file"; fi
}

# Puts custom/ back as it was before the commit of an item: HEAD (only while it is still that commit), .gitignore and
# the index file. Fails when HEAD cannot be put back.
restore_parent() {
  local head="$1" commit="$2"
  if [ -n "$commit" ] && [ "$(git -C "$custom" rev-parse HEAD)" = "$commit" ]; then
    git -C "$custom" update-ref -m "custom-repos: restore" HEAD "$head" "$commit" || return 1
  fi
  restore_files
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
# $work/build from a copy of custom/ and from the legacy item repositories of the type, and proves it against the
# folder, writing nothing in custom/, in the folder or in a legacy item repository. Writes $work/count (the commits of
# main), $work/items (its items), $work/item.set (the paths that differ from its HEAD or are untracked), $work/ahead
# (the legacy items whose developer is beyond their main) and, per legacy item, what legacy_bring writes. Exit 3: no
# file git would keep; any other failure: non-zero, with the reason.
build_type() {
  local t="$1" dir="$custom/$1" head copy tip="" mtip gd parent_set new_set expected tree commit taken name f main dev
  local adds=() legacy=()
  head="$(git -C "$custom" rev-parse HEAD)"
  copy="$work/copy.git"
  git clone -q --bare --no-local "$custom" "$copy" 2>/dev/null || { echo "custom/ could not be copied" >&2; return 1; }
  if [ -n "$(git -C "$copy" rev-list -n 1 "$head" -- "$t")" ]; then
    tip="$(split_history "$copy" "$t" "$head")"
  fi
  git init -q "$work/build"
  gd="$work/build/.git"
  git --git-dir="$gd" symbolic-ref HEAD refs/heads/main
  if [ -n "$tip" ]; then
    git -C "$copy" update-ref refs/custom-repos/split "$tip"
    git --git-dir="$gd" fetch -q --no-tags "$copy" "refs/custom-repos/split:refs/custom-repos/split"
    git --git-dir="$gd" update-ref -d refs/custom-repos/split
  fi
  if git -C "$custom" cat-file -e "HEAD:$t" 2>/dev/null; then
    [ -n "$tip" ] && [ "$(git --git-dir="$gd" rev-parse "$tip^{tree}")" = "$(git -C "$custom" rev-parse "HEAD:$t")" ] ||
      { echo "the extracted tree differs from the folder in custom/" >&2; return 1; }
  fi
  # The legacy item repositories: their history under their folder, main combined with each at its own main.
  while IFS= read -r name; do [ -z "$name" ] || legacy+=("$name"); done < <(legacy_items "$t")
  mtip="$tip"
  : >"$work/ahead"
  if [ "${#legacy[@]}" -gt 0 ]; then
    mkdir -p "$work/map"
    : >"$work/legacy"
    : >"$work/tags"
    for name in "${legacy[@]}"; do
      legacy_bring "$gd" "$t" "$name" || { echo "the history of custom/$t/$name could not be brought" >&2; return 1; }
      if git --git-dir="$gd" rev-parse -q --verify "refs/legacy/$name/heads/developer" >/dev/null &&
        [ "$(git --git-dir="$gd" rev-parse "refs/legacy/$name/heads/developer")" != \
          "$(git --git-dir="$gd" rev-parse "refs/legacy/$name/heads/main")" ]; then
        printf '%s\n' "$name" >>"$work/ahead"
      fi
    done
    mtip="$(combine_main "$gd" "$t" "$tip" "${legacy[@]}")" || { echo "main could not be combined" >&2; return 1; }
  fi
  [ -z "$mtip" ] || git --git-dir="$gd" update-ref refs/heads/main "$mtip"
  {
    exclude_rules "$t" ${legacy[@]+"${legacy[@]}"}
    for name in ${legacy[@]+"${legacy[@]}"}; do legacy_exclude "$t" "$name"; done
  } >"$gd/info/exclude"
  # What custom/ shows under the type, but under a legacy item (each of those shows its own, legacy_changed).
  parent_set="$(changed_set parent "$t")"
  for name in ${legacy[@]+"${legacy[@]}"}; do
    parent_set="$(printf '%s\n' "$parent_set" | awk -v p="$name/" 'substr($0, 1, length(p)) != p')"
  done
  [ -z "$mtip" ] || git --git-dir="$gd" --work-tree="$dir" read-tree refs/heads/main
  # The commit of what is on disk: the folders of the items custom/ never committed, and the root files it does not
  # track; every other untracked file stays untracked.
  while IFS= read -r name; do
    [ -n "$name" ] || continue
    # A folder custom/ ignores (an excluded POC) and a legacy item, ignored or not, stay outside this commit.
    case " ${legacy[*]-} " in *" $name "*) continue ;; esac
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
    if [ -z "$mtip" ] || [ "$tree" != "$(git --git-dir="$gd" rev-parse 'refs/heads/main^{tree}')" ]; then
      commit="$(printf 'chore: %s as it was on disk when it became one repository\n' "$t" |
        git --git-dir="$gd" commit-tree "$tree" ${mtip:+-p "$mtip"})"
      git --git-dir="$gd" update-ref refs/heads/main "$commit"
    fi
  fi
  main="$(git --git-dir="$gd" rev-parse -q --verify refs/heads/main)" || return 3
  if [ -n "$mtip" ]; then
    taken="$(git --git-dir="$gd" diff --name-only --no-renames "$mtip" "$main" | LC_ALL=C sort -u)"
  else
    taken="$(git --git-dir="$gd" ls-tree -r --name-only "$main" | LC_ALL=C sort -u)"
  fi
  # developer: main, or one commit on it with each legacy item at its own developer; checked out.
  dev="$main"
  if [ "${#legacy[@]}" -gt 0 ]; then
    dev="$(combine_developer "$gd" "$t" "$main" "${legacy[@]}")" || { echo "developer could not be combined" >&2; return 1; }
  fi
  git --git-dir="$gd" update-ref refs/heads/developer "$dev"
  git --git-dir="$gd" symbolic-ref HEAD refs/heads/developer
  git --git-dir="$gd" --work-tree="$dir" read-tree refs/heads/developer
  # The proof: what differs or is untracked is what custom/ showed, minus exactly what the commit of the disk took, plus
  # what each legacy item repository shows; each legacy item holds its own trees.
  expected="$(minus "$parent_set" "$taken")"
  for name in ${legacy[@]+"${legacy[@]}"}; do
    expected="$(printf '%s\n%s\n' "$expected" "$(legacy_changed "$t" "$name")" | sed '/^$/d' | LC_ALL=C sort -u)"
    [ "$(git --git-dir="$gd" rev-parse "refs/heads/developer:$name")" = "$(git -C "$dir/$name" rev-parse 'HEAD^{tree}')" ] &&
      [ "$(git --git-dir="$gd" rev-parse "refs/heads/main:$name")" = "$(git -C "$dir/$name" rev-parse 'refs/heads/main^{tree}')" ] ||
      { echo "custom/$t/$name: its trees differ in the new repository" >&2; return 1; }
  done
  new_set="$(changed_set item "$t" "$gd")"
  [ -z "$(minus "$taken" "$parent_set")" ] ||
    { echo "the commit of what is on disk holds files custom/ did not show as new" >&2; return 1; }
  [ "$new_set" = "$expected" ] ||
    { echo "the files changed or untracked would differ in the new repository" >&2; return 1; }
  git --git-dir="$gd" merge-base --is-ancestor refs/heads/main refs/heads/developer ||
    { echo "main is not an ancestor of developer" >&2; return 1; }
  git --git-dir="$gd" for-each-ref --format='delete %(refname)' refs/legacy | git --git-dir="$gd" update-ref --stdin
  [ -z "$(git --git-dir="$gd" fsck --connectivity-only --no-dangling 2>&1)" ] ||
    { echo "the new repository is missing objects" >&2; return 1; }
  rm -rf "$copy"
  git --git-dir="$gd" rev-list --count refs/heads/main >"$work/count"
  python3 -I -B "$root/scripts/type-repo.py" items --repo "$work/build" --rev refs/heads/developer >"$work/items"
  printf '%s\n' "$new_set" >"$work/item.set"
}

# Prints "git -C custom/<type> remote add ..." when the repository has no remote, or nothing.
no_remote_line() {
  git -C "$custom/$1" remote get-url origin >/dev/null 2>&1 && return 0
  echo "attention: nothing was pushed; custom/$1 has no remote: git -C custom/$1 remote add origin <url> && git -C custom/$1 push -u origin main developer --tags (and push custom/ when the person agrees)"
}

# Prints the work folder of the conversion of a type, .work/type-repos/<type>/ of the workspace; fails, with the reason
# on stderr, when .work/, that folder, its parent or .work/item-repos/ is a link (never written through one).
type_work() {
  local p
  for p in "$root/.work" "$root/.work/type-repos" "$root/.work/type-repos/$1" "$root/.work/item-repos"; do
    [ ! -L "$p" ] || { echo "failed: custom/$1: ${p#"$root"/} is a link: the migration never writes through one" >&2; return 1; }
  done
  printf '%s\n' "$root/.work/type-repos/$1"
}

# Deletes the work folder of a type ($work): only .work/type-repos/pocs or tools, a real folder, renamed first to
# .work/type-repos/.removing-<type> (what a stop there leaves, the next run deletes: remove_gone); then
# .work/type-repos/ when empty.
remove_work() {
  local gone
  case "$work" in "$root/.work/type-repos/pocs" | "$root/.work/type-repos/tools") ;; *) return 1 ;; esac
  gone="$root/.work/type-repos/.removing-${work##*/}"
  if [ -d "$work" ] && [ ! -L "$work" ]; then
    remove_gone "${work##*/}"
    # One rename first: a stop during the removal never leaves a journal that reads as a run to resume.
    mv "$work" "$gone" || return 1
    die_at removing
  fi
  remove_gone "${work##*/}"
}

# Deletes .work/type-repos/.removing-<type>, what a removal of the work folder of a type stopped in left (a real
# folder, never through a link); then .work/type-repos/ when empty.
remove_gone() {
  local gone="$root/.work/type-repos/.removing-$1"
  case "$1" in pocs | tools) ;; *) return 1 ;; esac
  [ ! -L "$root/.work" ] && [ ! -L "$root/.work/type-repos" ] || return 1
  if [ -d "$gone" ] && [ ! -L "$gone" ]; then rm -rf "$gone"; fi
  rmdir "$root/.work/type-repos" 2>/dev/null || true
}

# The proof in place, once custom/<type>/.git is there: the files that differ from its HEAD or are untracked are those
# the build proved; custom/ tracks nothing under the folder and ignores it. AIWP_TEST_FAIL_AT=proof makes it fail.
in_place_proof() {
  local t="$1" dir="$custom/$1"
  [ "${AIWP_TEST_FAIL_AT:-}" != proof ] || return 1
  is_repo "$dir" && [ "$(changed_set item "$t" "$dir/.git")" = "$(cat "$work/item.set")" ] &&
    [ -z "$(git -C "$custom" ls-files -- "$t")" ] && git -C "$custom" check-ignore -q -- "$t/"
}

# After a failure of the switch: puts back what the journal says was done; prints the failed: line.
switch_failed() {
  local t="$1" why
  if why="$(journal_undo "$t")"; then
    remove_work
    echo "failed: custom/$t: everything was put back as it was" >&2
  else
    echo "failed: custom/$t: the migration could not be put back ($why); nothing more was touched, its journal is in ${work#"$root"/}: run bash scripts/custom-repos.sh apply custom/$t again once that is settled" >&2
  fi
}

# Prints the kept: line of each legacy item repository kept in .work/item-repos/ for a type (its map's first line names
# the item): what it still holds that is nowhere else (legacy_kept_left, read from it now), then the command that
# removes it; its map stays (scripts/index.py follows the requests of that repository with it). A remote URL shown
# with no user or password.
kept_lines() {
  local t="$1" map item kept url left
  for map in "$root/.work/item-repos/$t-"*.map; do
    [ -f "$map" ] || continue
    kept=".work/item-repos/$(basename "$map" .map).git"
    [ -d "$root/$kept" ] || continue
    item="$(sed -n '1s/^# //p' "$map")"
    url="$(git --git-dir="$root/$kept" remote get-url origin 2>/dev/null | sed -E 's#://[^/@]*@#://#')" || url=""
    left="$(legacy_kept_left "$t" "${item##*/}" "$kept")"
    echo "kept: $item had a repository of its own, now $kept${url:+ (its remote $url stays)}${left:+; it still holds what is nowhere else: $left}; when you no longer need it: rm -rf $kept (its map ${kept%.git}.map stays, for the requests of that repository)"
  done
}

# The report of a type made one repository, from the files of its work folder (the same after a resumption).
report_type() {
  local t="$1" names dev n
  names="$(tr '\n' ' ' <"$work/items" | sed 's/ $//; s/ /, /g')"
  dev="developer on the same commit and checked out"
  if [ -s "$work/ahead" ]; then
    dev="developer one commit ahead with the unreleased work of $(paste -sd, - <"$work/ahead" | sed 's/,/, /g'), checked out"
  fi
  echo "made: custom/$t, one repository on main with $(cat "$work/count") commit(s) holding ${names:-no item yet}, $dev; custom/ $(git -C "$custom" rev-parse --short HEAD) ignores it"
  [ ! -s "$work/tags" ] || echo "tags: $(paste -sd' ' - <"$work/tags")"
  [ ! -s "$work/attention" ] || cat "$work/attention"
  [ ! -f "$work/legacy" ] || kept_lines "$t"
  n="$(sed '/^$/d' "$work/item.set" | wc -l | tr -d ' ')"
  [ "$n" -eq 0 ] ||
    echo "attention: custom/$t has $n path(s) not committed (git -C custom/$t status): the gate of custom/$t refuses while they are there"
}

# After "installed": the proof in place (unless the journal has "proved"), then the report; the work folder removed.
finish_type() {
  local t="$1"
  if ! journal_has proved; then
    in_place_proof "$t" || { switch_failed "$t"; return 1; }
    journal_add proved
    die_at proved
  fi
  report_type "$t"
  remove_work
}

# A migration a run left halfway (its work folder there): with "installed" and the switch in place, finished; else
# put back as it was (journal_undo) and the work folder removed. Returns 0 finished, 2 put back or nothing to resume
# (the caller goes on as with no stop), 1 when it cannot be put back.
resume_type() {
  local t="$1" why
  remove_gone "$t" || true
  [ -e "$root/.work/type-repos/$t" ] || [ -L "$root/.work/type-repos/$t" ] || return 2
  work="$(type_work "$t")" || return 1
  if journal_in_place "$t"; then
    echo "resumed: custom/$t: the migration a run left halfway is finished"
    finish_type "$t" || return 1
    return 0
  fi
  if ! why="$(journal_undo "$t")"; then
    echo "failed: custom/$t: a migration a run left halfway could not be put back ($why); nothing more was touched, its journal is in ${work#"$root"/}" >&2
    return 1
  fi
  remove_work
  return 2
}

# Builds (_build), then switches the repository of one type into place, each step journaled before it runs: the commit
# of custom/, its .gitignore and index, each legacy .git kept in .work/item-repos/, the new .git installed; then the
# proof in place and the report. A failure puts everything back; a run that stopped is resumed first. Returns 1 on a
# failure.
convert_type() {
  local t="$1" dir="$custom/$1" head commit rc=0 why n kept line
  work="$(type_work "$t")" || return 1
  while IFS= read -r n; do
    [ -n "$n" ] || continue
    while IFS= read -r line; do
      case "$line" in
        'stop '*) echo "stop custom/$t: ${line#stop }" >&2; rc=1 ;;
        *) echo "$line" ;;
      esac
    done < <(legacy_remote "$t" "$n" || true)
  done < <(legacy_items "$t")
  [ "$rc" -eq 0 ] || return 1
  { mkdir -p "$root/.work/type-repos" && mkdir "$work"; } ||
    { echo "failed: custom/$t: its work folder ${work#"$root"/} could not be made; nothing changed" >&2; return 1; }
  head="$(git -C "$custom" rev-parse HEAD)"
  why="$(bash "$self" _build "$t" "$work" 2>&1 >/dev/null)" || rc=$?
  if [ "$rc" -eq 3 ]; then
    echo "skip custom/$t: no file git would keep"
    remove_work
    return 0
  fi
  if [ "$rc" -ne 0 ]; then
    why="${why##*$'\n'}"
    echo "failed: custom/$t: ${why:-the new repository could not be built}; nothing changed" >&2
    remove_work
    return 1
  fi
  die_at built
  save_parent
  gitignore_with "$t" add >"$work/gitignore.after"
  commit="$(bash "$self" _commit "$t" "$work/gitignore.after" remove "" "$work")" || { switch_failed "$t"; return 1; }
  journal_add committed "$head" "$commit"
  die_at journal:committed
  move_parent "$head" "$commit" "$t" || { switch_failed "$t"; return 1; }
  die_at committed
  { cp "$work/gitignore.after" "$custom/.gitignore" && git -C "$custom" reset -q "$commit" -- .gitignore "$t" 2>/dev/null; } ||
    { switch_failed "$t"; return 1; }
  journal_add gitignore
  die_at gitignore
  if [ -f "$work/legacy" ]; then
    mkdir -p "$root/.work/item-repos" || { switch_failed "$t"; return 1; }
    while IFS=$'\t' read -r n kept; do
      { [ ! -e "$root/$kept" ] && [ ! -e "$root/${kept%.git}.map" ]; } || { switch_failed "$t"; return 1; }
      journal_add moved "$n" "$kept"
      die_at "journal:moved:$n"
      { mv "$dir/$n/.git" "$root/$kept" && ! fail_at "moved:$n" && git --git-dir="$root/$kept" config core.bare true &&
        mv "$work/map/$n.map" "$root/${kept%.git}.map"; } || { switch_failed "$t"; return 1; }
      die_at "moved:$n"
    done <"$work/legacy"
  fi
  [ ! -e "$dir/.git" ] || { switch_failed "$t"; return 1; }
  journal_refs "$work/build/.git" >"$work/refs.installed"
  journal_add installed
  die_at journal:installed
  { mkdir -p "$dir" && mv "$work/build/.git" "$dir/.git" 2>/dev/null; } || { switch_failed "$t"; return 1; }
  die_at installed
  finish_type "$t"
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
    move_parent "$head" "$commit" "$t" && cp "$work/gitignore.after" "$custom/.gitignore" &&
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

# The plan line of a type in state make: its items, and with legacy item repositories where each comes from.
plan_make() {
  local t="$1" names n c a=0 b=0 d=0 tg=0 name
  names="$(type_items "$t")"
  c="$(git -C "$custom" rev-list --count HEAD -- "$t")"
  if [ -z "$(legacy_items "$t")" ]; then
    n="$(printf '%s\n' "$names" | sed '/^$/d' | wc -l | tr -d ' ')"
    names="$(printf '%s\n' "$names" | sed '/^$/d' | tr '\n' ' ' | sed 's/ $//; s/ /, /g')"
    if [ "$c" -gt 0 ]; then
      echo "make custom/$t: $n item(s) (${names:-none}), $c commit(s) of its history from custom/"
    else
      echo "make custom/$t: $n item(s) (${names:-none}), never committed, one initial commit"
    fi
    return 0
  fi
  while IFS= read -r name; do
    # A legacy item repository counts once, below, whether custom/ tracks or ignores its folder or not.
    if [ -z "$name" ] || [ -e "$custom/$t/$name/.git" ]; then continue; fi
    if git -C "$custom" cat-file -e "HEAD:$t/$name" 2>/dev/null; then a=$((a + 1)); else d=$((d + 1)); fi
  done <<<"$names"
  while IFS= read -r name; do
    [ -n "$name" ] || continue
    b=$((b + 1))
    tg=$((tg + $(git -C "$custom/$t/$name" tag | wc -l)))
  done < <(legacy_items "$t")
  echo "make custom/$t: $((a + b + d)) item(s): $a from custom/ ($c commit(s)), $b repositories of their own ($tg tag(s) become <item>/<tag>), $d never committed"
}

# The embedded line of each folder of a type repository that holds a .git of its own (never touched).
embedded_lines() {
  local name
  while IFS= read -r name; do
    [ -n "$name" ] || continue
    echo "embedded custom/$1/$name: a repository inside the type repository: not brought"
  done < <(legacy_items "$1")
}

# The identity of the commits apply makes when git has none configured: aiwp with no e-mail, as aiwp new commits the
# skeleton of custom/.
default_identity() {
  git -C "$custom" var GIT_AUTHOR_IDENT >/dev/null 2>&1 && git -C "$custom" var GIT_COMMITTER_IDENT >/dev/null 2>&1 &&
    return 0
  export GIT_AUTHOR_NAME="${GIT_AUTHOR_NAME:-aiwp}" GIT_COMMITTER_NAME="${GIT_COMMITTER_NAME:-aiwp}"
  export GIT_AUTHOR_EMAIL="${GIT_AUTHOR_EMAIL:-}" GIT_COMMITTER_EMAIL="${GIT_COMMITTER_EMAIL:-}"
}

# plan and apply.
cmd_plan_apply() {
  local mode="$1" t state rc=0 rs list made=()
  shift
  require_custom
  [ "$mode" = plan ] || default_identity
  list="$(types "$@")"
  while IFS= read -r t; do
    [ -n "$t" ] || continue
    if [ "$mode" = apply ]; then
      rs=0
      resume_type "$t" || rs=$?
      case "$rs" in
        0) made+=("$t"); continue ;;
        1) rc=1; continue ;;
      esac
    elif [ -d "$root/.work/type-repos/$t" ]; then
      echo "resume custom/$t: a migration a run left halfway; apply finishes it or puts everything back"
      kept_lines "$t"
      continue
    fi
    state="$(state_of_type "$t")"
    [ "$mode" = apply ] || kept_lines "$t"
    case "$state" in
      'done')
        echo "done custom/$t: one repository, ignored by custom/"
        embedded_lines "$t"
        ;;
      empty) echo "skip custom/$t: no item" ;;
      'stop '*)
        echo "stop custom/$t: ${state#stop }" >&2
        rc=1
        ;;
      ignore)
        if [ "$mode" = plan ]; then
          echo "ignore custom/$t: already a repository, custom/ starts ignoring it"
          embedded_lines "$t"
        elif ignore_type "$t"; then
          made+=("$t")
        else
          rc=1
        fi
        ;;
      make)
        if [ "$mode" = plan ]; then
          plan_make "$t"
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
    move_parent "$head" "$commit" "$path" && { if [ -s "$work/gitignore.after" ]; then cp "$work/gitignore.after" "$custom/.gitignore"; else rm -f "$custom/.gitignore"; fi; } &&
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

# adopt [--no-push]: the git flow without qa in custom/ and its type repositories (aiwp update; product-urgent-fixes
# BR-7, AC-7); first, each type that is not one repository yet and has something to bring becomes one (apply, in a
# process of its own), only while custom/ is on developer; a failure there is an attention: line, the other type and
# the rest of the adoption go on, and the next run tries again.
cmd_adopt() {
  local push=1 rc=0 t sha state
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
    state="$(state_of_type "$t")"
    if [ -e "$root/.work/type-repos/$t" ] || { [ "$state" != 'done' ] && [ "$state" != empty ]; }; then
      if [ "$(git -C "$custom" symbolic-ref -q --short HEAD)" != developer ]; then
        echo "attention: custom/$t is not one repository yet: it becomes one once custom/ is on developer (the next aiwp update, or bash scripts/custom-repos.sh apply custom/$t)"
        rc=1
      elif ! bash "$self" apply "custom/$t" 2>&1; then
        echo "attention: custom/$t is not one repository yet (above): the next aiwp update tries again (bash scripts/custom-repos.sh apply custom/$t)"
        rc=1
      fi
    fi
    if is_repo "$custom/$t"; then
      adopt_one "$custom/$t" "custom/$t" "$push" || rc=1
    fi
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
