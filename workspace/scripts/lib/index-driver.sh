# shellcheck shell=bash
# The merge driver of the index (python3 -I -B scripts/index.py --help, "The merge driver"): its configuration in a
# repository's own git config, the refusal of a flow merge that needs it where it is not configured, and the check of
# the indexes a merge brought in. A .gitattributes line "<index.json> merge=aiwp-index" declares it; git falls back to a
# plain text merge, with no error, when it is declared and not configured: hence the refusal before the merge and the
# check after it. Sourced by scripts/aiwp-cmds.sh (open), scripts/aiwp-gate.sh (phase 1), scripts/setup-claude.sh
# (custom/) and the maintenance (tests/caw-work.sh open and run, tests/lib/flow.sh). A repository with no index (no path
# with the attribute) is never touched by the refusal or the check. Functions return 1, saying why on stderr. Below
# them, the commits of an operation on an index, checked by index.py shape before HEAD moves (index_commit).

INDEX_DRIVER=aiwp-index
INDEX_DRIVER_NAME="the index.json merge of scripts/index.py"

# index_driver_command <index.py>
# Prints the command git runs for the driver (through sh): the script by its absolute path, single-quoted.
index_driver_command() {
  local q="'\\''"
  printf "python3 -I -B '%s' merge-driver %%O %%A %%B %%P\n" "${1//\'/$q}"
}

# index_driver_configure <repo> <index.py>
# Writes merge.aiwp-index.name and merge.aiwp-index.driver into the repository's own configuration file, by path and
# from outside any repository (as scripts/lib/flow-hooks.sh does), only when they differ: idempotent. The script path
# is made absolute (its folder must exist).
index_driver_configure() {
  local repo="$1" script="$2" dir gitdir config want
  dir="$(cd "$(dirname "$script")" 2>/dev/null && pwd -P)" || { echo "the folder of the index script $2 is not found" >&2; return 1; }
  script="$dir/$(basename "$script")"
  gitdir="$(git -C "$repo" rev-parse --absolute-git-dir 2>/dev/null)" || { echo "not a git repository: $repo" >&2; return 1; }
  config="$gitdir/config"
  want="$(index_driver_command "$script")"
  if [ "$(git config --file "$config" --get "merge.$INDEX_DRIVER.driver" 2>/dev/null)" = "$want" ] &&
    [ "$(git config --file "$config" --get "merge.$INDEX_DRIVER.name" 2>/dev/null)" = "$INDEX_DRIVER_NAME" ]; then
    return 0
  fi
  (cd / && git config --file "$config" "merge.$INDEX_DRIVER.name" "$INDEX_DRIVER_NAME" &&
    git config --file "$config" "merge.$INDEX_DRIVER.driver" "$want") || {
    echo "the merge driver $INDEX_DRIVER could not be configured in $repo" >&2
    return 1
  }
}

# index_driver_paths <repo> <rev>...
# Prints, one per line, the paths changed on either side (HEAD, or a rev) since their merge base (no common base: since
# the empty tree) whose merge attribute, as the repository's working tree declares it, is aiwp-index.
index_driver_paths() {
  local repo="$1" rev base path attr value
  shift
  for rev in "$@"; do
    # A rev git cannot read lists nothing here: the merge itself then says what is wrong with it.
    git -C "$repo" rev-parse -q --verify "$rev^{commit}" >/dev/null 2>&1 || continue
    base="$(git -C "$repo" merge-base HEAD "$rev" 2>/dev/null)" ||
      base="$(git -C "$repo" hash-object -t tree /dev/null)"
    git -C "$repo" diff -z --no-renames --name-only "$base" HEAD -- 2>/dev/null || true
    git -C "$repo" diff -z --no-renames --name-only "$base" "$rev" -- 2>/dev/null || true
  done | { git -C "$repo" check-attr -z --stdin merge 2>/dev/null || true; } |
    while IFS= read -r -d '' path && IFS= read -r -d '' attr && IFS= read -r -d '' value; do
      if [ "$attr" = merge ] && [ "$value" = "$INDEX_DRIVER" ]; then printf '%s\n' "$path"; fi
    done | sort -u
}

# index_driver_require <repo> <how to configure it> <rev>...
# Refuses (returns 1) a merge of the revs into HEAD of the repository when a path index_driver_paths names exists and
# merge.aiwp-index.driver is not configured there (git would merge the index as plain text, with no error): the
# message names the paths, the configuration and how to write it. Nothing to merge with the driver: returns 0.
index_driver_require() {
  local repo="$1" fix="$2" paths
  shift 2
  paths="$(index_driver_paths "$repo" "$@")"
  [ -n "$paths" ] || return 0
  [ -z "$(git -C "$repo" config --get "merge.$INDEX_DRIVER.driver" 2>/dev/null)" ] || return 0
  echo "refused before merging: merge.$INDEX_DRIVER.driver is not configured in $repo, and $(printf '%s\n' "$paths" | tr '\n' ' ')(merge=$INDEX_DRIVER in .gitattributes) changed since the merge base: git would merge them as plain text, with no error. Configure it: $fix; then merge again. Nothing was merged" >&2
  return 1
}

# index_check_changed <repo> <index.py> <from> <to>
# Runs index.py check on the data root of each index changed between two commits whose merge attribute is aiwp-index
# (<data root>/<collection>/index.json, collection requests, plans or archive), as the working tree holds it. Prints
# its failures, naming the data root, and returns 1 when one fails; no such index: returns 0 and prints nothing.
index_check_changed() {
  local repo="$1" script="$2" from="$3" to="$4" path attr value roots="" dir data rc=0 out
  while IFS= read -r -d '' path && IFS= read -r -d '' attr && IFS= read -r -d '' value; do
    [ "$attr" = merge ] && [ "$value" = "$INDEX_DRIVER" ] || continue
    dir="$(dirname "$path")"
    case "${dir##*/}" in requests | plans | archive) ;; *) continue ;; esac
    data="$(dirname "$dir")"
    case $'\n'"$roots" in *$'\n'"$data"$'\n'*) continue ;; esac
    roots+="$data"$'\n'
  done < <(git -C "$repo" diff -z --no-renames --name-only "$from" "$to" -- | git -C "$repo" check-attr -z --stdin merge 2>/dev/null)
  while IFS= read -r data; do
    [ -n "$data" ] || continue
    if ! out="$(python3 -I -B "$script" --root "$repo/$data" check 2>&1)"; then
      printf 'index check failed after the merge (%s of %s):\n%s\n' "$data" "$repo" "$out" >&2
      rc=1
    fi
  done <<<"$roots"
  return "$rc"
}

# index_step_state <index.py> <data root> <request name>
# Prints "<steps> <current step> <its status> <its base: 1 or 0>" of a request: the current step is the one doing,
# else the first one not done ("-" when every step is done, or there is none). Read only. Fails when the index cannot
# show the request. Used by scripts/aiwp-cmds.sh step start and step done, and the maintenance's.
index_step_state() {
  local out
  out="$(python3 -I -B "$1" --root "$2" show "request:$3" --json)" || return 1
  printf '%s' "$out" | python3 -I -c '
import json, sys
steps = [s for s in json.load(sys.stdin)["item"].get("steps") or [] if isinstance(s, dict)]
current = next((s for s in steps if s.get("status") == "doing"), None)
current = current or next((s for s in steps if s.get("status") != "done"), None)
if current is None:
    print(len(steps), "-", "-", 0)
else:
    print(len(steps), current.get("id"), current.get("status"), 1 if current.get("base") else 0)'
}

# index_steps_done <index.py> <data root> <request name> <the command that runs a step>
# Refuses (returns 1, its reason on stderr) the work of a request with more than one step and a step not done: it
# enters its base, and the request dev, only after its last step (index.py steps-left). The reason names the steps left
# and the next one, the command that runs it (/request <name> in the product) and that nothing changed. Every step done,
# or one step or none: returns 0, printing nothing. An index that cannot answer (no entry, a broken index) refuses too,
# with its error. Called before anything changes by scripts/aiwp-gate.sh (phases 1 and 2), scripts/aiwp-cmds.sh merged
# and the maintenance's merge.
index_steps_done() {
  local script="$1" data="$2" name="$3" run="$4" out next
  if out="$(python3 -I -B "$script" --root "$data" steps-left "$name" 2>&1)"; then
    return 0
  fi
  case "$out" in
    "steps left: "*)
      next="${out##*; next: }"
      echo "refused: ${out#steps left: }: the work enters its base and the request dev only after its last step; $run $name runs ${next%% *} next; nothing changed" >&2
      ;;
    *) echo "refused: the index could not say whether request:$name has steps left: $out; nothing changed" >&2 ;;
  esac
  return 1
}

# The commits of an operation on an index (python3 -I -B scripts/index.py --help, "shape"): made on a temporary git
# index from HEAD, so the index file and the working tree of the repository, which another session may use, are never
# touched but for the paths of the operation; checked by index.py shape before HEAD moves; HEAD moved only from the
# commit read (compare and swap), once more on the new HEAD when another commit came meanwhile (the shape check then
# refuses a path that commit changed). Sourced by scripts/aiwp-cmds.sh (open --request, close --discard, merged, and
# the step records of index set --step, index_head_set).

# index_commit_object <repo> <index.py> <data root> <message> <shape arguments> <head> <path>...
# Prints a commit of the paths given (relative to the repository; a path missing on disk is removed) on <head>,
# referenced by no branch, once index.py shape <commit> <shape arguments> passed on it (its lines on stderr). The files
# are read from the repository's working tree, or from INDEX_COMMIT_FROM when set (a folder holding the same relative
# paths: index_promote_commit's copy of HEAD). Returns 0, 1 when it fails or the shape is refused (said on stderr), 3
# when the paths hold nothing new.
index_commit_object() {
  local repo="$1" script="$2" data="$3" msg="$4" shape="$5" head="$6" dir idx p blob mode tree commit
  local from="${INDEX_COMMIT_FROM:-$1}" shape_args=()
  shift 6
  read -r -a shape_args <<<"$shape"
  dir="$(mktemp -d "${TMPDIR:-/tmp}/aiwp-index-commit.XXXXXX")" || { echo "no temporary folder for the commit" >&2; return 1; }
  idx="$dir/index"
  if ! GIT_INDEX_FILE="$idx" git -C "$repo" read-tree "$head"; then
    rm -rf "$dir"
    echo "the tree of $head could not be read in $repo" >&2
    return 1
  fi
  for p in "$@"; do
    if [ -L "$from/$p" ]; then
      rm -rf "$dir"
      echo "$p is a link: an operation of the index commits regular files only; nothing committed" >&2
      return 1
    elif [ -f "$from/$p" ]; then
      mode=100644
      [ ! -x "$from/$p" ] || mode=100755
      if ! blob="$(git -C "$repo" hash-object -w --path="$p" --stdin <"$from/$p")" ||
        ! GIT_INDEX_FILE="$idx" git -C "$repo" update-index --add --cacheinfo "$mode,$blob,$p"; then
        rm -rf "$dir"
        echo "$p could not be staged on the temporary index; nothing committed" >&2
        return 1
      fi
    else
      GIT_INDEX_FILE="$idx" git -C "$repo" update-index --force-remove -- "$p" || { rm -rf "$dir"; return 1; }
    fi
  done
  tree="$(GIT_INDEX_FILE="$idx" git -C "$repo" write-tree)" || { rm -rf "$dir"; return 1; }
  rm -rf "$dir"
  [ "$tree" != "$(git -C "$repo" rev-parse "$head^{tree}")" ] || return 3
  commit="$(printf '%s\n' "$msg" | git -C "$repo" commit-tree "$tree" -p "$head" -F -)" || return 1
  python3 -I -B "$script" --root "$data" shape "$commit" "${shape_args[@]}" >&2 || return 1
  printf '%s\n' "$commit"
}

# index_commit <repo> <index.py> <data root> <message> <shape arguments> <path>...
# Commits the paths of an operation (index_commit_object) and moves HEAD to it from the commit it was made on; HEAD
# moved meanwhile: made and checked once more on the new HEAD. Then the paths' entries of the repository's own index
# are set to HEAD (git reset), so they show no change. Prints the commit. Returns 0; 1 refused or failed, HEAD as it
# was (said on stderr); 3 nothing new to commit.
index_commit() {
  local repo="$1" script="$2" data="$3" msg="$4" shape="$5" head commit rc attempt
  shift 5
  for attempt in 1 2; do
    head="$(git -C "$repo" rev-parse -q --verify HEAD)" || { echo "$repo has no commit" >&2; return 1; }
    rc=0
    commit="$(index_commit_object "$repo" "$script" "$data" "$msg" "$shape" "$head" "$@")" || rc=$?
    [ "$rc" -eq 0 ] || return "$rc"
    if git -C "$repo" update-ref -m "aiwp: ${msg%%$'\n'*}" HEAD "$commit" "$head" 2>/dev/null; then
      git -C "$repo" reset -q -- "$@" 2>/dev/null ||
        echo "attention: the index file of $repo could not be set to the new commit for $*: git -C $repo reset -- <those paths>" >&2
      printf '%s\n' "$commit"
      return 0
    fi
    [ "$attempt" -eq 2 ] || echo "HEAD of $repo moved while the commit was made: made again on the new HEAD" >&2
  done
  echo "HEAD of $repo moved twice while the commit was made: nothing committed" >&2
  return 1
}

# index_restore <repo> <index.json> <its hash as the operation wrote it> <from> <to> <the hash of <to> it wrote>
# Puts back, after a refused commit, a move an operation wrote on disk and did not commit: the index file (relative
# to the repository) as HEAD holds it, and the item's file from <to> back to <from> (each relative to the
# repository), its content as it is, only while both are still what the operation wrote (each that hash) and <from>
# is free; otherwise nothing is touched. Returns 0 when it put them back, 1 when it left them.
index_restore() {
  local repo="$1" index="$2" written="$3" from="$4" to="$5" moved="$6"
  [ "$(git -C "$repo" hash-object -- "$index" 2>/dev/null)" = "$written" ] || return 1
  [ -f "$repo/$to" ] && [ ! -L "$repo/$to" ] && [ ! -e "$repo/$from" ] || return 1
  [ "$(git -C "$repo" hash-object -- "$to")" = "$moved" ] || return 1
  git -C "$repo" checkout -q HEAD -- "$index" 2>/dev/null || return 1
  mkdir -p "$(dirname "$repo/$from")" && mv -- "$repo/$to" "$repo/$from"
}


# index_promote_commit <repo> <index.py> <data root> <qa|main> <workspace> <trailer> [<repo>=<revision>[,...]]
# The commit of a promotion on the index of a data root (index-json part 3, BR-3, BR-4): every request that
# index.py reached <qa|main> names as reached (its sha in every repository of the git flow of its repos is in that
# branch; the last argument: the revisions of reached --at) moves to <qa|main> from the status it is in (dev for qa,
# qa for main, and dev for main for a request of custom/ alone, whose repositories have no qa) in one commit, "chore(requests):
# promote <n> requests to <qa|main>", each request a line of its body and <trailer>, when not empty, its last line.
# Made from HEAD's own state, never from the working tree: the collections HEAD holds are copied to a temporary
# folder, reached and the moves run there, and the commit is built from those files on a temporary git index
# (index_commit_object, checked by index.py shape <commit> <the requests> --to <qa|main>); HEAD moves only from the
# commit read (compare and swap). HEAD moved meanwhile: all of it made once more from the new HEAD, so another
# session's commit is kept and a request it moved is not moved twice. Then the working tree and the repository's
# own index follow for those paths only (index_follow); every other change, staged or not, stays as it was. Prints
# the commit, then "request:<name>" per request moved. Returns 0; 3 when no request is reached (HEAD already holds
# every move: run again after a stop, it moves nothing twice); 1 failed or refused, HEAD as it was (said on stderr).
index_promote_commit() {
  local repo="$1" script="$2" data="$3" to="$4" ws="$5" trailer="$6" at="${7:-}" source from datarel tmp \
    mirror mdata head commit attempt name out msg shape colls names=() paths=() moves=() rc
  case "$to" in
    qa) source=dev ;;
    main) source=qa ;;
    *) echo "index_promote_commit: qa or main, not $to" >&2; return 1 ;;
  esac
  datarel="$(index_data_rel "$repo" "$data")" || return 1
  for attempt in 1 2; do
    head="$(git -C "$repo" rev-parse -q --verify HEAD)" || { echo "$repo has no commit" >&2; return 1; }
    tmp="$(mktemp -d "${TMPDIR:-/tmp}/aiwp-index-promote.XXXXXX")" || { echo "no temporary folder for the commit" >&2; return 1; }
    # The copy keeps the folder name of the repository: the paths of the entries start with the data root's name.
    mirror="$tmp/r/$(basename "$(git -C "$repo" rev-parse --show-toplevel)")"
    mdata="$mirror${datarel:+/$datarel}"
    if ! colls="$(index_mirror "$repo" "$head" "$datarel" "$mdata")"; then
      rm -rf "$tmp"
      echo "nothing committed" >&2
      return 1
    fi
    case "$(printf '%s\n' "$colls")" in *requests*) ;; *)
      rm -rf "$tmp"
      return 3
      ;;
    esac
    out="$(python3 -I -B "$script" --root "$mdata" reached "$to" --workspace "$ws" ${at:+--at "$at"} 2>&1)" || {
      rm -rf "$tmp"
      printf 'index reached %s failed on %s: %s\n' "$to" "$head" "$out" >&2
      return 1
    }
    names=()
    while IFS= read -r name; do
      [ -z "$name" ] || names+=("$name")
    done < <(printf '%s\n' "$out" | awk -v want="reached $to" '$2 " " $3 == want && $1 ~ /^request:/ { print substr($1, 9) }')
    if [ "${#names[@]}" -eq 0 ]; then
      rm -rf "$tmp"
      return 3
    fi
    paths=("${datarel:+$datarel/}requests/index.json")
    moves=()
    msg=""
    shape=""
    for name in "${names[@]}"; do
      out="$(python3 -I -B "$script" --root "$mdata" move "request:$name" "$to" 2>&1)" || {
        rm -rf "$tmp"
        printf 'index move %s %s refused on %s: %s\n' "$name" "$to" "$head" "$out" >&2
        return 1
      }
      # The status it left, from the line of move ("moved: request:<name> <from> -> <to> <path>").
      from="$(printf '%s\n' "$out" | awk '$1 == "moved:" && $4 == "->" { print $3; exit }')"
      [ -n "$from" ] || from="$source"
      paths+=("${datarel:+$datarel/}requests/$from/$name.md" "${datarel:+$datarel/}requests/$to/$name.md")
      moves+=("${datarel:+$datarel/}requests/$from/$name.md:${datarel:+$datarel/}requests/$to/$name.md")
      msg+="- request:$name"$'\n'
      shape+="request:$name "
    done
    msg="chore(requests): promote ${#names[@]} requests to $to"$'\n\n'"${msg%$'\n'}"
    [ -z "$trailer" ] || msg+=$'\n\n'"$trailer"
    rc=0
    commit="$(INDEX_COMMIT_FROM="$mirror" index_commit_object "$repo" "$script" "$data" "$msg" \
      "$shape--to $to" "$head" "${paths[@]}")" || rc=$?
    rm -rf "$tmp"
    [ "$rc" -eq 0 ] || return "$rc"
    if git -C "$repo" update-ref -m "aiwp: ${msg%%$'\n'*}" HEAD "$commit" "$head" 2>/dev/null; then
      index_follow "$repo" "$script" "$head" "$commit" "${paths[0]}" "${moves[@]}"
      printf '%s\n' "$commit"
      printf 'request:%s\n' "${names[@]}"
      return 0
    fi
    [ "$attempt" -eq 2 ] || echo "HEAD of $repo moved while the commit was made: made again from the new HEAD" >&2
  done
  echo "HEAD of $repo moved twice while the commit was made: nothing committed" >&2
  return 1
}

# index_mirror <repo> <head> <data root relative to the repository, or empty> <folder>
# Writes into <folder> the collections (requests/, plans/, archive/) <head> holds under the data root, as they are in
# that commit, never as the working tree holds them. Prints their names, one per line. Returns 1 when they cannot be
# read (said on stderr).
index_mirror() {
  local repo="$1" head="$2" datarel="$3" folder="$4" tree name colls=()
  tree="$head${datarel:+:$datarel}"
  while IFS= read -r name; do
    case "$name" in requests | plans | archive) colls+=("$name") ;; esac
  done < <(git -C "$repo" ls-tree --name-only "$tree" 2>/dev/null)
  [ "${#colls[@]}" -gt 0 ] || return 0
  mkdir -p "$folder"
  if ! git -C "$repo" archive --format=tar "$tree" -- "${colls[@]}" | tar -x -C "$folder"; then
    echo "the collections of $head could not be read in $repo" >&2
    return 1
  fi
  printf '%s\n' "${colls[@]}"
}

# index_data_rel <repo> <data root>
# Prints the data root relative to the top of the repository holding it (empty when it is the top). Returns 1 when
# it is not found or lies outside that repository (said on stderr).
index_data_rel() {
  local top data
  top="$(git -C "$1" rev-parse --show-toplevel 2>/dev/null)" || { echo "not a git repository: $1" >&2; return 1; }
  top="$(cd "$top" && pwd -P)"
  data="$(cd "$2" 2>/dev/null && pwd -P)" || { echo "the data root is not found: $2" >&2; return 1; }
  case "$data" in
    "$top") printf '\n' ;;
    "$top"/*) printf '%s\n' "${data#"$top"/}" ;;
    *) echo "the data root $data is outside the repository $top" >&2; return 1 ;;
  esac
}

# index_head_set <repo> <index.py> <data root> <message> <shape arguments> -- <index.py arguments>...
# An operation of index.py committed at once from HEAD's own state, never from the working tree (product-urgent-fixes
# BR-3: a step record of /request): HEAD's collections copied to a temporary folder, the index.py command run there
# (its output printed), the commit built from requests/index.json of that copy (index_commit_object, checked by
# index.py shape <commit> <shape arguments>), HEAD moved only from the commit read (compare and swap; HEAD moved
# meanwhile: all of it made once more from the new HEAD, so another session's commit is kept). Then the working tree
# and the repository's own index follow for that path only (index_follow): another session's change not committed
# there stays, on top. Prints the command's output, then "commit: <sha>". Returns 0; 3 when the command changed
# nothing; 2 when index.py refused the command as a usage error; 1 failed or refused, HEAD as it was (said).
index_head_set() {
  local repo="$1" script="$2" data="$3" msg="$4" shape="$5" datarel head tmp mirror mdata out rc attempt commit index
  shift 5
  [ "${1:-}" = -- ] || { echo "index_head_set: -- before the arguments of index.py" >&2; return 1; }
  shift
  datarel="$(index_data_rel "$repo" "$data")" || return 1
  index="${datarel:+$datarel/}requests/index.json"
  for attempt in 1 2; do
    head="$(git -C "$repo" rev-parse -q --verify HEAD)" || { echo "$repo has no commit" >&2; return 1; }
    tmp="$(mktemp -d "${TMPDIR:-/tmp}/aiwp-index-set.XXXXXX")" || { echo "no temporary folder for the commit" >&2; return 1; }
    # The copy keeps the folder name of the repository: the paths of the entries start with the data root's name.
    mirror="$tmp/r/$(basename "$(git -C "$repo" rev-parse --show-toplevel)")"
    mdata="$mirror${datarel:+/$datarel}"
    if ! index_mirror "$repo" "$head" "$datarel" "$mdata" >/dev/null || [ ! -f "$mdata/requests/index.json" ]; then
      rm -rf "$tmp"
      echo "$index is not in $head of $repo: nothing committed" >&2
      return 1
    fi
    rc=0
    out="$(python3 -I -B "$script" --root "$mdata" "$@" 2>&1)" || rc=$?
    if [ "$rc" -ne 0 ]; then
      rm -rf "$tmp"
      printf '%s\n' "$out" >&2
      [ "$rc" -eq 2 ] && return 2
      return 1
    fi
    rc=0
    commit="$(INDEX_COMMIT_FROM="$mirror" index_commit_object "$repo" "$script" "$data" "$msg" "$shape" "$head" "$index")" || rc=$?
    rm -rf "$tmp"
    if [ "$rc" -eq 3 ]; then
      printf '%s\n' "$out"
      return 3
    fi
    [ "$rc" -eq 0 ] || return "$rc"
    if git -C "$repo" update-ref -m "aiwp: ${msg%%$'\n'*}" HEAD "$commit" "$head" 2>/dev/null; then
      index_follow "$repo" "$script" "$head" "$commit" "$index"
      printf '%s\n' "$out"
      printf 'commit: %s\n' "$commit"
      return 0
    fi
    [ "$attempt" -eq 2 ] || echo "HEAD of $repo moved while the commit was made: made again from the new HEAD" >&2
  done
  echo "HEAD of $repo moved twice while the commit was made: nothing committed" >&2
  return 1
}

# index_follow <repo> <index.py> <old> <new> <index.json> <from>:<to>...
# After HEAD moved from <old> to <new> by a commit of moves the working tree did not hold (paths relative to the
# repository): each item file still at <from> moves to <to> on disk with its content as it is (another session's
# edit kept); the index file takes <new>'s when it held <old>'s, else <new>'s merged into it by the structured merge
# of index.py (base <old>, ours the file on disk, theirs <new>): another session's change not committed stays, on
# top of the moves; a conflict leaves the file as it was, said. Those paths of the repository's own index are set to
# <new> (git reset). Never fails: what it cannot do is said on stderr.
index_follow() {
  local repo="$1" script="$2" old="$3" new="$4" index="$5" pair from to disk before after tmp
  shift 5
  for pair in "$@"; do
    from="${pair%%:*}"
    to="${pair#*:}"
    if [ -f "$repo/$from" ] && [ ! -L "$repo/$from" ] && [ ! -e "$repo/$to" ]; then
      mkdir -p "$(dirname "$repo/$to")" && mv -- "$repo/$from" "$repo/$to"
    elif [ ! -e "$repo/$from" ] && [ ! -e "$repo/$to" ]; then
      git -C "$repo" checkout -q "$new" -- "$to" 2>/dev/null || true
    fi
    git -C "$repo" reset -q -- "$from" "$to" 2>/dev/null ||
      echo "attention: the index file of $repo could not be set to the new commit for $from and $to: git -C $repo reset -- $from $to" >&2
  done
  before="$(git -C "$repo" rev-parse -q --verify "$old:$index" 2>/dev/null || true)"
  after="$(git -C "$repo" rev-parse -q --verify "$new:$index" 2>/dev/null || true)"
  disk="$(git -C "$repo" hash-object -- "$index" 2>/dev/null || true)"
  if [ -z "$disk" ] || [ "$disk" = "$before" ]; then
    git -C "$repo" checkout -q "$new" -- "$index" 2>/dev/null ||
      echo "attention: $index of $repo could not take the new commit: git -C $repo checkout HEAD -- $index" >&2
    return 0
  fi
  if [ "$disk" != "$after" ]; then
    tmp="$(mktemp -d "${TMPDIR:-/tmp}/aiwp-index-follow.XXXXXX")" || return 0
    git -C "$repo" cat-file blob "$before" >"$tmp/base" 2>/dev/null || : >"$tmp/base"
    cp -- "$repo/$index" "$tmp/ours"
    git -C "$repo" cat-file blob "$after" >"$tmp/theirs"
    if python3 -I -B "$script" merge-driver "$tmp/base" "$tmp/ours" "$tmp/theirs" "$index" >/dev/null 2>&1 &&
      cat -- "$tmp/ours" >"$repo/$index"; then
      echo "$index of $repo kept its change not committed (another session's?), on top of the moves" >&2
    else
      echo "attention: $index of $repo holds a change not committed (another session's?) that does not merge with the moves: it was left as it was; the moves are committed (git -C $repo diff -- $index)" >&2
    fi
    rm -rf "$tmp"
  fi
  git -C "$repo" reset -q -- "$index" 2>/dev/null || true
}

# The push of a repository holding a data root (custom/) after an operation on its index (index-json part 3, W-6 of
# its merge review): no operation ends with a transition commit only on the machine. A run stopped between its commit
# and its push (an interruption, a failed push) left that commit unpushed; the next operation of the index pushes it
# with its own, once, and so does the same operation run again when it finds nothing more to move. No commit leaves
# unseen: an operation that made a commit pushes it with what it sits on, naming each commit there that is not a
# transition of the index (another session's, a push the person declined: a commit cannot leave without its parents);
# a run that made none pushes only transition commits, and any other commit the remote lacks stops it, named.

# index_transition_check <repo> <index.py> <data root> <commit>
# Returns 0 when the commit is one of the transition commits of the index the scripts make, read from its message
# and checked by index.py shape against its one parent as the operation checked it before HEAD moved: "promote <n>
# requests to <qa|main>" (its "- request:<name>" lines, <n> of them; --to), "start <name>" (--to doing), "put back
# <name>" (--to to-do), "merged <name> into <base>" (--to dev --set repos --edited), "step <id> of <name>" (--step
# <id>: a step record of /request, index_head_set), "steps of <name>" (--steps: the steps of a running request
# changed, with its file), "steps of <name> reset" (--reset: steps done whose sha the work branch lacks, back to
# pending), "repair <name>" (--to doing --repair: a request of dev with a step not done back to doing), "add
# <name>" (--add, or --edited for a file already committed), each "chore(requests): ..."; a drop's two commits,
# "chore(requests|plans): drop <name>" (--to dropped) and "chore(requests|plans): record the drop of <name>" (--to
# dropped --set reason,by), and "chore(archive): archive <n> requests and <m> plans" (its "- <kind>:<name> -> ..."
# lines, <n> requests and <m> plans of them; --to archived), with --readme when the body has the line "- the README of
# the archive". Any other commit, a merge commit included: 1.
index_transition_check() {
  local repo="$1" script="$2" data="$3" commit="$4" subject body name n m kind names=() alt alts=() line readme=""
  local re_name='[A-Za-z0-9][A-Za-z0-9._-]*'
  local re_archived="^- (request|plan):($re_name) -> "
  [ "$(git -C "$repo" rev-list --parents -n 1 "$commit" 2>/dev/null | wc -w)" -eq 2 ] || return 1
  subject="$(git -C "$repo" log -1 --format=%s "$commit")" || return 1
  body="$(git -C "$repo" log -1 --format=%b "$commit")" || return 1
  ! printf '%s\n' "$body" | grep -qxF -e '- the README of the archive' || readme=" --readme"
  if [[ "$subject" =~ ^chore\(requests\):\ promote\ ([0-9]+)\ requests\ to\ (qa|main)$ ]]; then
    n="${BASH_REMATCH[1]}"
    alt="--to ${BASH_REMATCH[2]}"
    while IFS= read -r line; do
      [[ "$line" =~ ^-\ request:($re_name)$ ]] && names+=("request:${BASH_REMATCH[1]}")
    done <<<"$body"
    [ "${#names[@]}" -gt 0 ] && [ "${#names[@]}" -eq "$n" ] || return 1
    alts=("${names[*]} $alt")
  elif [[ "$subject" =~ ^chore\(requests\):\ start\ ($re_name)$ ]]; then
    alts=("request:${BASH_REMATCH[1]} --to doing")
  elif [[ "$subject" =~ ^chore\(requests\):\ put\ back\ ($re_name)$ ]]; then
    alts=("request:${BASH_REMATCH[1]} --to to-do")
  elif [[ "$subject" =~ ^chore\(requests\):\ merged\ ($re_name)\ into\ [^\ ]+$ ]]; then
    alts=("request:${BASH_REMATCH[1]} --to dev --set repos --edited")
  elif [[ "$subject" =~ ^chore\(requests\):\ step\ ($re_name)\ of\ ($re_name)$ ]]; then
    alts=("request:${BASH_REMATCH[2]} --step ${BASH_REMATCH[1]}")
  elif [[ "$subject" =~ ^chore\(requests\):\ steps\ of\ ($re_name)\ reset$ ]]; then
    alts=("request:${BASH_REMATCH[1]} --reset")
  elif [[ "$subject" =~ ^chore\(requests\):\ steps\ of\ ($re_name)$ ]]; then
    alts=("request:${BASH_REMATCH[1]} --steps")
  elif [[ "$subject" =~ ^chore\(requests\):\ repair\ ($re_name)$ ]]; then
    alts=("request:${BASH_REMATCH[1]} --to doing --repair")
  elif [[ "$subject" =~ ^chore\(requests\):\ add\ ($re_name)$ ]]; then
    alts=("request:${BASH_REMATCH[1]} --add" "request:${BASH_REMATCH[1]} --edited")
  elif [[ "$subject" =~ ^chore\((requests|plans)\):\ drop\ ($re_name)$ ]]; then
    kind="${BASH_REMATCH[1]%s}"
    alts=("$kind:${BASH_REMATCH[2]} --to dropped")
  elif [[ "$subject" =~ ^chore\((requests|plans)\):\ record\ the\ drop\ of\ ($re_name)$ ]]; then
    kind="${BASH_REMATCH[1]%s}"
    alts=("$kind:${BASH_REMATCH[2]} --to dropped --set reason,by$readme")
  elif [[ "$subject" =~ ^chore\(archive\):\ archive\ ([0-9]+)\ requests\ and\ ([0-9]+)\ plans$ ]]; then
    n="${BASH_REMATCH[1]}"
    m="${BASH_REMATCH[2]}"
    while IFS= read -r line; do
      [[ "$line" =~ $re_archived ]] || continue
      names+=("${BASH_REMATCH[1]}:${BASH_REMATCH[2]}")
      if [ "${BASH_REMATCH[1]}" = request ]; then n=$((n - 1)); else m=$((m - 1)); fi
    done <<<"$body"
    [ "${#names[@]}" -gt 0 ] && [ "$n" -eq 0 ] && [ "$m" -eq 0 ] || return 1
    alts=("${names[*]} --to archived$readme")
  else
    return 1
  fi
  for alt in "${alts[@]}"; do
    read -r -a names <<<"$alt"
    python3 -I -B "$script" --root "$data" shape "$commit" "${names[@]}" >/dev/null 2>&1 && return 0
  done
  return 1
}

# index_push <repo> <index.py> <data root> <label> [<commit this run made>...]
# Pushes the branch checked out in the repository to origin, as the commit it reads at the start (a commit made
# meanwhile waits for the next push). Of the commits the remote branch lacks, besides the run's own (the arguments),
# each transition commit (index_transition_check) is named as left unpushed by an earlier run, and each other commit
# as not a transition; with no commit of its own, another commit among them pushes nothing (each named, with how to
# push it by hand once checked). The remote holding a commit the repository lacks, or unreadable: nothing pushed,
# said. No remote or no branch: said only when the run made a commit. Prints "pushed: <label> <branch>"; never fails
# the caller: returns 0 when the remote has everything, 1 when a commit stays unpushed (an attention: line says why).
index_push() {
  local repo="$1" script="$2" data="$3" label="$4" branch remote head c earlier=() others=() own
  shift 4
  own=" $* "
  if ! git -C "$repo" remote get-url origin >/dev/null 2>&1; then
    [ $# -eq 0 ] || echo "attention: $label has no remote: the commit stays in $label"
    return 0
  fi
  if ! branch="$(git -C "$repo" symbolic-ref -q --short HEAD)"; then
    [ $# -eq 0 ] || echo "attention: $label is not on a branch: the commit stays in $label, not pushed"
    return 0
  fi
  head="$(git -C "$repo" rev-parse -q --verify HEAD)" || return 0
  if ! remote="$(timeout 120 git -C "$repo" ls-remote origin "refs/heads/$branch" 2>/dev/null)"; then
    echo "attention: the remote of $label could not be read: nothing pushed; the commits stay in $label: git -C $label push origin $branch"
    return 1
  fi
  remote="${remote%%[[:space:]]*}"
  if [ -n "$remote" ] && ! { git -C "$repo" cat-file -e "$remote^{commit}" 2>/dev/null &&
    git -C "$repo" merge-base --is-ancestor "$remote" "$head"; }; then
    echo "attention: $branch of the remote of $label holds commits $label lacks: nothing pushed; the commits stay in $label: git -C $label pull, then git -C $label push origin $branch"
    return 1
  fi
  while IFS= read -r c; do
    [ -n "$c" ] || continue
    case "$own" in *" $c "*) continue ;; esac
    if index_transition_check "$repo" "$script" "$data" "$c"; then earlier+=("$c"); else others+=("$c"); fi
  done < <(if [ -n "$remote" ]; then git -C "$repo" rev-list --reverse "$head" "^$remote"; else git -C "$repo" rev-list --reverse "$head" --not --remotes=origin; fi)
  if [ $# -eq 0 ] && [ "${#others[@]}" -gt 0 ]; then
    echo "attention: $label has commits not pushed that are not transitions of its index (another session's, or a push declined): nothing pushed, so none leaves unseen; the commits stay in $label. Check them, then: git -C $label push origin $branch"
    for c in "${others[@]}"; do echo "  not pushed: $(git -C "$repo" log -1 --format='%h %s' "$c")"; done
    for c in ${earlier[@]+"${earlier[@]}"}; do echo "  not pushed, left by an earlier run: $(git -C "$repo" log -1 --format='%h %s' "$c")"; done
    return 1
  fi
  [ $# -gt 0 ] || [ "${#earlier[@]}" -gt 0 ] || return 0
  if timeout 120 git -C "$repo" push -q origin "$head:refs/heads/$branch" 2>&1; then
    echo "pushed: $label $branch"
    for c in ${earlier[@]+"${earlier[@]}"}; do
      echo "  with a commit an earlier run left unpushed: $(git -C "$repo" log -1 --format='%h %s' "$c")"
    done
    for c in ${others[@]+"${others[@]}"}; do
      echo "  with a commit it sits on, not a transition of the index: $(git -C "$repo" log -1 --format='%h %s' "$c")"
    done
    return 0
  fi
  echo "attention: the push of $label failed; the commit stays in $label: git -C $label push origin $branch"
  return 1
}
