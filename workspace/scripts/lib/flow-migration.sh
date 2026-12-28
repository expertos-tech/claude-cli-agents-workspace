# shellcheck shell=bash
# The commits of the migration records of a fix of qa or main (python3 -I scripts/flow-migration.py --help): each
# write of the writer (its index.json, and the guide the session wrote) committed alone in the repository that holds
# the migration folder, made from HEAD on a temporary git index the way the commits of the index of requests are
# (scripts/lib/index-driver.sh, index_commit_object and index_commit), so the repository's own index, its working tree
# and every other change stay as they are; and the repositories of a work's fix clones. Every location is an input:
# the writer, the repository, the migration folder (relative to it), the work, the workspace root; nothing is read
# from where this file lives. Sourced by the unified command's aiwp-migration.sh (scripts/components/aiwp-cmds/, through
# the product's profile: the open of a fix-qa/ or fix-main/ branch, bugfix migration and the writes of the flow, each
# pushed with custom/), scripts/aiwp-gate.sh (the merge of a way-down step) and the older scripts/lib/flow-bugfix.sh,
# kept and no longer run.
#
# Globals the caller may set: MIGRATION_TRAILER, a last paragraph of the commit message (empty: none); MIGRATION_SCAN,
# an array, a command run before the commit with the paths (relative to the repository) as its arguments: 0 commits,
# any other code leaves the files written and not committed (its stdout says why). Set by migration_write:
# MIGRATION_COMMIT, the commit made (empty: none).
#
# Where the records live and how a write is committed, for a caller that keeps them elsewhere than custom/ (the
# maintenance of this product keeps them in the repository it fixes, committed in its clones, whose hooks push): each
# one defaults to the workspace's value, so the workspace sets none of them.
#   MIGRATION_WRITER     the writer (empty: <root>/scripts/flow-migration.py)
#   MIGRATION_REPO       the repository holding the migration folder (empty: <root>/custom)
#   MIGRATION_DIR        the migration folder, relative to it (migration)
#   MIGRATION_FLAT       1: a guide per fix at the top of the folder, <work>.md (create --flat); 0: per project folder
#   MIGRATION_COMMITTER  the function that commits a write, migration_commit's arguments and returns; empty: the
#                        files are left written, not committed (the caller commits them with its own)
#   MIGRATION_CUSTOM     1: the repository is custom/ of the workspace: the text the session wrote is scanned for
#                        secrets before its commit (migration_scan_custom: the leave check of scripts/aiwp-cmds.sh)
#                        and the commits are pushed with custom/ (index_push); 0: neither, the caller or the
#                        repository's own hooks scan and push
#   MIGRATION_CMD        the command a line names for a write of the records (bash scripts/aiwp-cmds.sh bugfix migration)
#   MIGRATION_START_KEY  the git config key of a fix clone holding its fix base; empty: the start key of the clone's
#                        record (migration_record)
#   MIGRATION_CLONES     an array of "<key><TAB><clone><TAB><branch>", the fix clones of the work; empty: those of
#                        .work/clones/<work>/ of the workspace (migration_repos)
# A merge in a clone whose repository is MIGRATION_REPO leaves the migration folder out with the changelogs: the
# records are never code of the step.

MIGRATION_TRAILER="${MIGRATION_TRAILER:-}"
MIGRATION_COMMIT=""
declare -p MIGRATION_SCAN >/dev/null 2>&1 || MIGRATION_SCAN=()
MIGRATION_WRITER="${MIGRATION_WRITER:-}"
MIGRATION_REPO="${MIGRATION_REPO:-}"
MIGRATION_DIR="${MIGRATION_DIR:-migration}"
MIGRATION_FLAT="${MIGRATION_FLAT:-0}"
MIGRATION_COMMITTER="${MIGRATION_COMMITTER-migration_commit}"
MIGRATION_CUSTOM="${MIGRATION_CUSTOM:-1}"
MIGRATION_CMD="${MIGRATION_CMD:-bash scripts/aiwp-cmds.sh bugfix migration}"
MIGRATION_START_KEY="${MIGRATION_START_KEY:-}"
declare -p MIGRATION_CLONES >/dev/null 2>&1 || MIGRATION_CLONES=()

# migration_writer <root>: prints the writer. migration_repo <root>: prints the repository of the migration folder.
migration_writer() { printf '%s\n' "${MIGRATION_WRITER:-$1/scripts/flow-migration.py}"; }
migration_repo() { printf '%s\n' "${MIGRATION_REPO:-$1/custom}"; }

# migration_driver_configure <repo> <writer>
# The merge driver of the index (flow-migration.py merge-driver) in a repository's own configuration file, for an
# index.json a .gitattributes line "<path> merge=aiwp-migration" declares: merge.aiwp-migration.name and .driver,
# written only when they differ. Returns 1 when it cannot (said on stderr).
migration_driver_configure() {
  local repo="$1" writer="$2" dir gitdir config want q="'\\''"
  dir="$(cd "$(dirname "$writer")" 2>/dev/null && pwd -P)" || { echo "the folder of the writer $writer is not found" >&2; return 1; }
  writer="$dir/$(basename "$writer")"
  gitdir="$(git -C "$repo" rev-parse --absolute-git-dir 2>/dev/null)" || { echo "not a git repository: $repo" >&2; return 1; }
  config="$gitdir/config"
  want="$(printf "python3 -I '%s' merge-driver %%O %%A %%B %%P" "${writer//\'/$q}")"
  [ "$(git config --file "$config" --get merge.aiwp-migration.driver 2>/dev/null)" != "$want" ] || return 0
  (cd / && git config --file "$config" merge.aiwp-migration.name "the index.json merge of scripts/flow-migration.py" &&
    git config --file "$config" merge.aiwp-migration.driver "$want") ||
    { echo "the merge driver aiwp-migration could not be configured in $repo" >&2; return 1; }
}

# migration_tree <repo> <head> <path>...
# Prints the tree of <head> with the paths (relative to the repository) as they are on disk, one missing on disk
# removed, built on a temporary git index read from <head>: the repository's own index is never touched. Returns 1 when
# it cannot (said on stderr): a link among the paths, a path that cannot be staged, a tree that cannot be read or written.
migration_tree() {
  local repo="$1" head="$2" dir idx p blob mode tree
  shift 2
  dir="$(mktemp -d "${TMPDIR:-/tmp}/aiwp-migration-commit.XXXXXX")" || { echo "no temporary folder for the commit" >&2; return 1; }
  idx="$dir/index"
  if ! GIT_INDEX_FILE="$idx" git -C "$repo" read-tree "$head"; then
    rm -rf "$dir"
    echo "the tree of $head could not be read in $repo" >&2
    return 1
  fi
  for p in "$@"; do
    if [ -L "$repo/$p" ]; then
      rm -rf "$dir"
      echo "$p is a link: the migration records are regular files; nothing committed" >&2
      return 1
    elif [ -f "$repo/$p" ]; then
      mode=100644
      [ ! -x "$repo/$p" ] || mode=100755
      if ! blob="$(git -C "$repo" hash-object -w --path="$p" --stdin <"$repo/$p")" ||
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
  printf '%s\n' "$tree"
}

# migration_commit <repo> <message> <path>...
# Commits the paths (relative to the repository; one missing on disk is removed) on HEAD, built on a temporary git index
# read from HEAD (migration_tree); HEAD moves only from the commit read (compare and swap), made once more on a new HEAD
# when another commit came meanwhile. Then the paths' entries of the repository's own index are set to the new HEAD.
# Prints the commit. Returns 0; 1 failed (said on stderr), HEAD as it was; 3 nothing new to commit.
migration_commit() {
  local repo="$1" msg="$2" attempt head tree commit
  shift 2
  for attempt in 1 2; do
    head="$(git -C "$repo" rev-parse -q --verify HEAD)" || { echo "$repo has no commit" >&2; return 1; }
    tree="$(migration_tree "$repo" "$head" "$@")" || return 1
    [ "$tree" != "$(git -C "$repo" rev-parse "$head^{tree}")" ] || return 3
    commit="$(printf '%s\n' "$msg" | git -C "$repo" commit-tree "$tree" -p "$head" -F -)" || return 1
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

# migration_scan_custom <root> <path>...
# The MIGRATION_SCAN of a workspace (MIGRATION_CUSTOM 1): the records a write is about to commit in custom/ (paths
# relative to it, as they are on disk) scanned as their commit would carry them: a commit on HEAD that no ref names
# (migration_tree), judged by what may not leave of the product's command, bash <root>/scripts/aiwp-cmds.sh leave
# <custom> <that commit> --not HEAD (the secret scan of its profile), as the unified command scans the records it
# commits. Returns 0 clean; else 1, why on stdout (the first line the command printed) and the rest of it on stderr,
# so migration_write leaves the files written and not committed.
migration_scan_custom() {
  local root="$1" repo head tree commit said rc=0
  shift
  repo="$(migration_repo "$root")"
  head="$(git -C "$repo" rev-parse -q --verify HEAD 2>/dev/null)" || { echo "the repository of the records has no commit to scan them on"; return 1; }
  tree="$(migration_tree "$repo" "$head" "$@" 2>/dev/null)" || { echo "the records could not be staged for the secret scan"; return 1; }
  commit="$(printf 'aiwp-migration: the scan of %s\n' "$*" |
    GIT_AUTHOR_NAME=aiwp-migration GIT_AUTHOR_EMAIL=scan@aiwp-migration.invalid GIT_AUTHOR_DATE='@0 +0000' \
      GIT_COMMITTER_NAME=aiwp-migration GIT_COMMITTER_EMAIL=scan@aiwp-migration.invalid GIT_COMMITTER_DATE='@0 +0000' \
      git -C "$repo" commit-tree "$tree" -p "$head" -F -)" || { echo "the commit the secret scan reads could not be written"; return 1; }
  said="$(bash "$root/scripts/aiwp-cmds.sh" leave "$repo" "$commit" --not "$head" 2>&1)" || rc=$?
  [ "$rc" -ne 0 ] || return 0
  printf '%s\n' "$said" | sed '1d' >&2
  said="${said%%$'\n'*}"
  said="${said#refused: }"
  printf '%s\n' "${said#error: }"
  return 1
}

# migration_write <writer> <repo> <dir> <work> <command> [args...]
# Runs the writer (python3 -I <writer> <command> --dir <repo>/<dir> --work <work> <args>), its output printed but its
# "file:" and "event:" lines; then, when it wrote, commits those files alone in <repo> (<dir> is the migration folder
# relative to it), titled "chore(migration): <event> <work>", MIGRATION_TRAILER its last paragraph, after
# MIGRATION_SCAN passes on them; prints "committed: <short sha> <title>" and sets MIGRATION_COMMIT. Returns the
# writer's code (0, 1 refused or a gap of check, 2 usage). A commit that fails or a scan that does not pass leave the
# files written, not committed, with an attention: line (the next write commits them with its own): the record stands.
migration_write() {
  local writer="$1" repo="$2" dir="$3" work="$4" command="$5" out rc=0 line event="" files=() title msg why commit crc=0
  shift 5
  MIGRATION_COMMIT=""
  out="$(python3 -I "$writer" "$command" --dir "$repo/$dir" --work "$work" "$@")" || rc=$?
  while IFS= read -r line; do
    case "$line" in
      "file: "*) files+=("$dir/${line#file: }") ;;
      "event: "*) event="${line#event: }" ;;
      *) [ -z "$line" ] && [ -z "$out" ] || printf '%s\n' "$line" ;;
    esac
  done <<<"$out"
  [ "$rc" -eq 0 ] && [ "${#files[@]}" -gt 0 ] || return "$rc"
  # No committer: the files stay written for the caller's own commit.
  [ -n "$MIGRATION_COMMITTER" ] || return 0
  title="chore(migration): ${event:-$command} $work"
  if [ "${#MIGRATION_SCAN[@]}" -gt 0 ] && ! why="$("${MIGRATION_SCAN[@]}" "${files[@]}")"; then
    echo "attention: migration: ${why:-the scan did not pass}: ${files[*]} stay written in $repo, not committed; the next write of the records commits them"
    return 0
  fi
  msg="$title"
  [ -z "$MIGRATION_TRAILER" ] || msg+=$'\n\n'"$MIGRATION_TRAILER"
  commit="$("$MIGRATION_COMMITTER" "$repo" "$msg" "${files[@]}")" || crc=$?
  case "$crc" in
    0)
      MIGRATION_COMMIT="$commit"
      echo "committed: $(git -C "$repo" rev-parse --short "$commit") $title"
      ;;
    3) echo "committed: nothing new ($title)" ;;
    *) echo "attention: migration: the commit of ${files[*]} failed (above): they stay written in $repo, not committed; the next write of the records commits them" ;;
  esac
  return 0
}

# migration_record <root> <clone>
# Prints the record of a work clone <root>/.work/clones/<work>/<name> ("branch=<name>", then one "<key>=<value>" per
# key it holds), read with nothing written: bash <root>/scripts/aiwp-cmds.sh --dry-run record <work>/<name> (a record
# an older core left is read as its adoption would give it). Only when the command cannot read it (an exit other than
# 0 and 1: the components missing, among others), the older core's keys of the clone (aiwp.branch, aiwp.source,
# aiwp.start) in the same form. Returns 1, nothing printed, for a folder that is no work branch path, or with neither.
migration_record() {
  local root="$1" clone="$2" said rc=0 key value found=1
  said="$(bash "$root/scripts/aiwp-cmds.sh" --dry-run record "$(basename "$(dirname "$clone")")/$(basename "$clone")" 2>/dev/null)" || rc=$?
  case "$rc" in
    0)
      printf '%s\n' "$said" | grep -E '^[A-Za-z][A-Za-z0-9-]*=' || true
      return 0
      ;;
    1) return 1 ;;
  esac
  for key in branch source start; do
    value="$(git -C "$clone" config --get "aiwp.$key" 2>/dev/null)" || continue
    printf '%s=%s\n' "$key" "$value"
    found=0
  done
  return "$found"
}

# migration_record_value <record> <key>
# Prints the value of a key of a record migration_record printed; nothing when it is not there.
migration_record_value() {
  printf '%s\n' "$1" | sed -n "s/^$2=//p" | head -n 1
}

# migration_repos <root> <work>
# Prints MIGRATION_CLONES when set; else "<key><TAB><clone><TAB><branch>" for each clone of .work/clones/<work>/ of the
# workspace <root> on a fix of qa or main (fix-qa/<slug>, fix-main/<slug>): <key> is its repository as open takes it
# (its path below projects/; custom, custom/pocs/<name>, custom/tools/<name>), read from the source of the clone's
# record (migration_record).
migration_repos() {
  local root="$1" work="$2" clone branch src key rec
  if [ "${#MIGRATION_CLONES[@]}" -gt 0 ]; then
    printf '%s\n' "${MIGRATION_CLONES[@]}"
    return 0
  fi
  for clone in "$root/.work/clones/$work"/*/; do
    clone="${clone%/}"
    [ -e "$clone/.git" ] || continue
    rec="$(migration_record "$root" "$clone")" || continue
    branch="$(migration_record_value "$rec" branch)"
    case "$branch" in fix-qa/* | fix-main/*) ;; *) continue ;; esac
    src="$(migration_record_value "$rec" source)"
    [ -n "$src" ] || continue
    case "$src/" in
      "$root/projects/"*) key="${src#"$root"/projects/}" ;;
      "$root/custom/") key=custom ;;
      "$root/custom/"*) key="${src#"$root"/}" ;;
      *) continue ;;
    esac
    printf '%s\t%s\t%s\n' "$key" "$clone" "$branch"
  done
}

# migration_base <clone> <target> [<root>]
# Prints the fix base of a fix clone: the commit open started it from (the git config key MIGRATION_START_KEY when set;
# else the start of the clone's record, migration_record of the workspace <root>; with no <root>, an older core's
# aiwp.start), else the merge-base of its HEAD and the target of its remote (a clone opened before open recorded it).
# Fails when neither is known.
migration_base() {
  local clone="$1" target="$2" root="${3:-}" sha=""
  if [ -n "$MIGRATION_START_KEY" ]; then
    sha="$(git -C "$clone" config --get "$MIGRATION_START_KEY" 2>/dev/null)" || sha=""
  elif [ -n "$root" ]; then
    sha="$(migration_record_value "$(migration_record "$root" "$clone" || true)" start)"
  else
    sha="$(git -C "$clone" config --get aiwp.start 2>/dev/null)" || sha=""
  fi
  if [ -n "$sha" ]; then
    git -C "$clone" rev-parse -q --verify "$sha^{commit}"
    return
  fi
  git -C "$clone" merge-base HEAD "refs/remotes/origin/$target" 2>/dev/null
}

# migration_create <root> <writer> <repo> <dir> <work>
# The entry of the fix of a work and the skeleton of its guides (the writer's create), from its fix clones
# (migration_repos), each with its fix base (migration_base), committed alone in <repo> (migration_write). A clone
# whose base is unknown is left out with an attention: line. Returns the writer's code; 0 with nothing to record.
migration_create() {
  local root="$1" writer="$2" repo="$3" dir="$4" work="$5" key clone branch base args=() target
  while IFS=$'\t' read -r key clone branch; do
    [ -n "$key" ] || continue
    case "$branch" in fix-main/*) target=main ;; *) target=qa ;; esac
    if ! base="$(migration_base "$clone" "$target" "$root")" || [ -z "$base" ]; then
      echo "attention: migration: the fix base of $key is unknown (no start in the record of its clone): left out of the record"
      continue
    fi
    [ -n "${args[*]:-}" ] || args=(--branch "$branch")
    args+=(--repo "$key=$base")
  done < <(migration_repos "$root" "$work")
  [ "${#args[@]}" -gt 0 ] || return 0
  [ "$MIGRATION_FLAT" = 0 ] || args+=(--flat)
  migration_write "$writer" "$repo" "$dir" "$work" create "${args[@]}"
}

# migration_bugfix <root> <work> <command> [args]
# bash scripts/aiwp-cmds.sh bugfix migration (the unified command's aiwp-migration.sh; the older scripts/lib/flow-bugfix.sh
# too): the writer's command on custom/migration/ of
# the workspace <root>, each write committed alone in custom/ (migration_write). The fix clones of the work give the
# writer each repository's clone (--clone <key>=<clone>); for suggest and record the lower branch is fetched into each
# clone first (refs/remotes/origin/<lower>). The text the session wrote (record, outcome: the guide, the summary, the
# reason) is scanned for secrets before its commit (migration_scan_custom), as a commit in custom/ is; the commit
# is pushed with custom/ (index_push of scripts/lib/index-driver.sh, when the caller sourced it). Returns the writer's
# code (check: 1 for a gap).
migration_bugfix() {
  local root="$1" work="${2:-}" sub="${3:-}" writer repo shown key clone branch lower rc=0 found=0 args=()
  local usage="usage: bugfix migration <work> create|suggest|record|outcome|status|check|show|corrections [args] (bugfix --help)"
  [ $# -ge 3 ] || { echo "error: $usage" >&2; return 2; }
  shift 3
  [[ "$work" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9]+(-[a-z0-9]+)*$ ]] ||
    { echo "error: <work> must be <yyyy-mm-dd>-<kebab-slug>: $work" >&2; return 2; }
  writer="$(migration_writer "$root")"
  repo="$(migration_repo "$root")"
  shown="${repo#"$root"/}"
  [ -r "$writer" ] || { echo "error: scripts/flow-migration.py not found" >&2; return 1; }
  [ "$(git -C "$repo" rev-parse --show-toplevel 2>/dev/null)" = "$repo" ] ||
    { echo "error: $shown/ is not a git repo: the migration records live in $shown/$MIGRATION_DIR/" >&2; return 1; }
  [ -z "${CLAUDECODE:-}" ] || MIGRATION_TRAILER="[#automatic-agent-commit]"
  while IFS=$'\t' read -r key clone branch; do
    [ -n "$key" ] || continue
    found=1
    args+=(--clone "$key=$clone")
    case "$sub" in
      suggest | record)
        case "$branch" in fix-main/*) lower=qa ;; *) lower=developer ;; esac
        timeout 120 git -C "$clone" fetch -q origin "+refs/heads/$lower:refs/remotes/origin/$lower" 2>/dev/null ||
          echo "attention: migration: $lower could not be fetched into .work/clones/$work/${clone##*/}: its last known state is read"
        ;;
    esac
  done < <(migration_repos "$root" "$work")
  case "$sub" in
    create)
      [ "$found" = 1 ] ||
        { echo "error: no fix clone in .work/clones/$work (fix-qa/<slug>, fix-main/<slug>): open them first" >&2; return 1; }
      migration_create "$root" "$writer" "$repo" "$MIGRATION_DIR" "$work" || rc=$?
      ;;
    suggest | record | check)
      [ "$sub" != record ] || [ "$MIGRATION_CUSTOM" = 0 ] || MIGRATION_SCAN=(migration_scan_custom "$root")
      migration_write "$writer" "$repo" "$MIGRATION_DIR" "$work" "$sub" ${args[@]+"${args[@]}"} "$@" || rc=$?
      ;;
    outcome | status | show | corrections)
      [ "$sub" != outcome ] || [ "$MIGRATION_CUSTOM" = 0 ] || MIGRATION_SCAN=(migration_scan_custom "$root")
      migration_write "$writer" "$repo" "$MIGRATION_DIR" "$work" "$sub" "$@" || rc=$?
      ;;
    *) echo "error: $usage" >&2; return 2 ;;
  esac
  if [ "$MIGRATION_CUSTOM" = 1 ] && [ -n "$MIGRATION_COMMIT" ] && declare -F index_push >/dev/null; then
    index_push "$root/custom" "$root/scripts/index.py" "$root/custom" custom/ "$MIGRATION_COMMIT" || true
  fi
  return "$rc"
}

# ----- The records in the flow: the publication, the way down, the gate's merge of a step, the closing check -----
# Sourced by the unified command's aiwp-migration.sh, scripts/aiwp-gate.sh and the older scripts/lib/flow-bugfix.sh
# (fix_migration_lib), each with the workspace root;
# the migration folder is custom/migration/ of that root (MIGRATION_REPO, MIGRATION_DIR, above, for another place). A facilitator, never a block: nothing below fails, stops or
# changes the caller's exit; what goes wrong is an "attention: migration: ..." line, and the flow goes on by the code.
# Set by migration_read: MIGRATION_RECORD (none: no record of the work; failed: it could not be read, said; else the
# status of the fix), MIGRATION_LOWER (the branch below the target of the fix) and MIGRATION_ROWS ("<id><TAB><key>
# <TAB><situation><TAB><outcome on the step, or -><TAB><file>..." per correction). MIGRATION_OWN: the commits the
# writes of this run made in custom/, pushed by migration_flow_push.

MIGRATION_RECORD=""
MIGRATION_LOWER=""
MIGRATION_ROWS=()
MIGRATION_OWN=()

# migration_tmp <what>
# Prints a new temporary file for the output of the writer, or fails.
migration_tmp() {
  mktemp "${TMPDIR:-/tmp}/aiwp-migration-$1.XXXXXX"
}

# migration_read <root> <work> [<key>] [<step>]
# The record of the fix of a work (flow-migration.py corrections): its status, its lower branch and the corrections
# of a repository (every one with no key), each with its outcome on a step. Returns 0.
migration_read() {
  local root="$1" work="$2" key="${3:-}" step="${4:-}" writer folder out err rc=0 kind rest
  local args=()
  writer="$(migration_writer "$root")"
  folder="$(migration_repo "$root")/$MIGRATION_DIR"
  MIGRATION_RECORD=failed
  MIGRATION_LOWER=""
  MIGRATION_ROWS=()
  if [ ! -r "$writer" ]; then
    echo "attention: migration: scripts/flow-migration.py not found: the record of $work is not read"
    return 0
  fi
  if [ ! -f "$folder/index.json" ]; then
    MIGRATION_RECORD=none
    return 0
  fi
  [ -z "$key" ] || args+=(--key "$key")
  [ -z "$step" ] || args+=(--step "$step")
  err="$(migration_tmp read)" || { echo "attention: migration: no temporary file: the record of $work is not read"; return 0; }
  out="$(python3 -I "$writer" corrections --dir "$folder" --work "$work" ${args[@]+"${args[@]}"} 2>"$err")" || rc=$?
  if [ "$rc" -ne 0 ]; then
    echo "attention: migration: the record of $work could not be read: $(head -n 1 "$err")"
    rm -f -- "$err"
    return 0
  fi
  rm -f -- "$err"
  while IFS=$'\t' read -r kind rest; do
    case "$kind" in
      status)
        MIGRATION_RECORD="${rest%%$'\t'*}"
        MIGRATION_LOWER="${rest##*$'\t'}"
        ;;
      correction) MIGRATION_ROWS+=("$rest") ;;
    esac
  done <<<"$out"
  [ "$MIGRATION_RECORD" != none ] || MIGRATION_LOWER=""
  return 0
}

# migration_ids [<situation> | --outcome <outcome>]
# Prints the ids of MIGRATION_ROWS, one per line: every one, those of a situation, or those whose outcome on the step
# read is that one (- for none).
migration_ids() {
  local situation_of="" outcome_of="" row id situation outcome
  if [ "${1:-}" = --outcome ]; then outcome_of="$2"; else situation_of="${1:-}"; fi
  for row in ${MIGRATION_ROWS[@]+"${MIGRATION_ROWS[@]}"}; do
    IFS=$'\t' read -r id _ situation outcome _ <<<"$row"
    [ -z "$situation_of" ] || [ "$situation" = "$situation_of" ] || continue
    [ -z "$outcome_of" ] || [ "$outcome" = "$outcome_of" ] || continue
    printf '%s\n' "$id"
  done
}

# migration_files <situation>
# Prints the files of the corrections of MIGRATION_ROWS in that situation, one per line, each once.
migration_files() {
  local row situation files
  for row in ${MIGRATION_ROWS[@]+"${MIGRATION_ROWS[@]}"}; do
    IFS=$'\t' read -r _ _ situation _ files <<<"$row"
    [ "$situation" = "$1" ] || continue
    printf '%s\n' "$files" | tr '\t' '\n'
  done | awk 'NF && !seen[$0]++'
}

# migration_mode <step>
# Prints how the way down takes the corrections of MIGRATION_ROWS on a step: code (no record, no correction of the
# repository, or a step below the lower branch of the fix, which the code judges: qa -> developer of a fix of main),
# merge (every one merge), already-fixed (every one), mixed (merge and already-fixed), adapt (any one adapt).
migration_mode() {
  local step="$1" row situation adapt=0 merge=0 fixed=0
  case "$MIGRATION_RECORD" in none | failed | "") echo code; return 0 ;; esac
  if [ "${#MIGRATION_ROWS[@]}" -eq 0 ] || [ "$step" != "$MIGRATION_LOWER" ]; then
    echo code
    return 0
  fi
  for row in "${MIGRATION_ROWS[@]}"; do
    IFS=$'\t' read -r _ _ situation _ <<<"$row"
    case "$situation" in
      adapt) adapt=1 ;;
      merge) merge=1 ;;
      *) fixed=1 ;;
    esac
  done
  if [ "$adapt" = 1 ]; then echo adapt
  elif [ "$merge" = 1 ] && [ "$fixed" = 1 ]; then echo mixed
  elif [ "$merge" = 1 ]; then echo merge
  else echo already-fixed
  fi
}

# migration_flow_write <root> <work> <command> [args]
# One write of the records (migration_write on custom/migration/ or MIGRATION_REPO, its commit kept in MIGRATION_OWN for
# migration_flow_push); an outcome is scanned for secrets first (the guide it commits holds the session's text), as
# bugfix migration does. A refusal or a failure is an attention: line. Returns 0.
migration_flow_write() {
  local root="$1" work="$2" command="$3" err rc=0 line
  shift 3
  MIGRATION_SCAN=()
  [ "$command" != outcome ] || [ "$MIGRATION_CUSTOM" = 0 ] || MIGRATION_SCAN=(migration_scan_custom "$root")
  MIGRATION_TRAILER=""
  [ -z "${CLAUDECODE:-}" ] || MIGRATION_TRAILER="[#automatic-agent-commit]"
  err="$(migration_tmp write)" || { echo "attention: migration: no temporary file: $command of $work not recorded"; return 0; }
  migration_write "$(migration_writer "$root")" "$(migration_repo "$root")" "$MIGRATION_DIR" "$work" "$command" "$@" 2>"$err" || rc=$?
  while IFS= read -r line; do
    [ -z "$line" ] || echo "attention: migration: ${line#refused: }"
  done <"$err"
  rm -f -- "$err"
  [ "$rc" -eq 0 ] || echo "attention: migration: $command $* of $work was not recorded (above); the flow goes on"
  [ -z "$MIGRATION_COMMIT" ] || MIGRATION_OWN+=("$MIGRATION_COMMIT")
  return 0
}

# migration_flow_push <root>
# Pushes the commits of MIGRATION_OWN with custom/ (index_push of scripts/lib/index-driver.sh), then forgets them.
migration_flow_push() {
  local root="$1"
  [ "${#MIGRATION_OWN[@]}" -gt 0 ] || return 0
  # Not custom/: the repository's own hooks pushed each commit.
  if [ "$MIGRATION_CUSTOM" = 0 ]; then
    MIGRATION_OWN=()
    return 0
  fi
  if ! declare -F index_push >/dev/null; then
    if [ ! -r "$root/scripts/lib/index-driver.sh" ]; then
      echo "attention: migration: scripts/lib/index-driver.sh not found: the records stay committed in custom/, not pushed"
      MIGRATION_OWN=()
      return 0
    fi
    # shellcheck source=/dev/null
    . "$root/scripts/lib/index-driver.sh"
  fi
  index_push "$root/custom" "$root/scripts/index.py" "$root/custom" custom/ "${MIGRATION_OWN[@]}" || true
  MIGRATION_OWN=()
}

# migration_outcomes <root> <work> <step> <outcome> <id>...
# Records the outcome of a step for each correction named (by the script: merged or synchronized), then pushes.
migration_outcomes() {
  local root="$1" work="$2" step="$3" outcome="$4" id
  shift 4
  for id in "$@"; do
    [ -z "$id" ] || migration_flow_write "$root" "$work" outcome --id "$id" --step "$step" "$outcome"
  done
  migration_flow_push "$root"
}

# migration_status <root> <work> <status>
# Moves the status of the record of a work forward (published, done) when there is a record, then pushes.
migration_status() {
  local root="$1" work="$2" value="$3"
  migration_read "$root" "$work"
  case "$MIGRATION_RECORD" in none | failed | "$value") return 0 ;; esac
  migration_flow_write "$root" "$work" status "$value"
  migration_flow_push "$root"
}

# migration_missing <root> <work> <step>
# The closing check of the fix (fix done): one "migration:" line per correction with no outcome on a step. Returns 0.
migration_missing() {
  local root="$1" work="$2" step="$3" id
  migration_read "$root" "$work" "" "$step"
  case "$MIGRATION_RECORD" in none | failed) return 0 ;; esac
  while IFS= read -r id; do
    [ -z "$id" ] || echo "migration: $id has no outcome on $step ($MIGRATION_CMD $work outcome --id $id --step $step ...)"
  done < <(migration_ids --outcome -)
}

# migration_gaps <root> <work>
# The gaps of the record of a work (flow-migration.py check, with its fix clones: each own commit in no correction),
# one "migration: ..." line each, else its "ok: ..." line; "migration: no record of <work> ..." with none. bugfix plan
# and bugfix publish print them and go on. Returns 0.
migration_gaps() {
  local root="$1" work="$2" writer folder key clone out err rc=0 args=()
  writer="$(migration_writer "$root")"
  folder="$(migration_repo "$root")/$MIGRATION_DIR"
  if [ ! -r "$writer" ]; then
    echo "attention: migration: scripts/flow-migration.py not found: the record of $work is not checked"
    return 0
  fi
  if [ ! -f "$folder/index.json" ]; then
    echo "migration: no record of $work in ${folder#"$root"/}/index.json"
    return 0
  fi
  while IFS=$'\t' read -r key clone _; do
    [ -z "$key" ] || args+=(--clone "$key=$clone")
  done < <(migration_repos "$root" "$work")
  err="$(migration_tmp check)" || { echo "attention: migration: no temporary file: the record of $work is not checked"; return 0; }
  out="$(python3 -I "$writer" check --dir "$folder" --work "$work" ${args[@]+"${args[@]}"} 2>"$err")" || rc=$?
  [ -z "$out" ] || printf '%s\n' "${out//"$root"\//}"
  [ "$rc" -eq 0 ] || [ ! -s "$err" ] ||
    echo "attention: migration: the record of $work could not be checked: $(head -n 1 "$err")"
  rm -f -- "$err"
  return 0
}

# migration_guide <root> <work> <step>
# The guide of a step of the way down (flow-migration.py show), introduced by a line; with no record of the work,
# the one line saying the way down goes on by the code. Returns 0.
migration_guide() {
  local root="$1" work="$2" step="$3" out rc=0 writer folder
  migration_read "$root" "$work"
  case "$MIGRATION_RECORD" in
    failed) return 0 ;;
    none)
      echo "migration: no record of $work: the way down goes on by the code"
      return 0
      ;;
  esac
  writer="$(migration_writer "$root")"
  folder="$(migration_repo "$root")/$MIGRATION_DIR"
  out="$(python3 -I "$writer" show --dir "$folder" --work "$work" 2>&1)" || rc=$?
  if [ "$rc" -ne 0 ]; then
    echo "attention: migration: the guide of $work could not be read: ${out%%$'\n'*}"
    return 0
  fi
  echo "migration guide of the step into $step ($MIGRATION_CMD $work show):"
  printf '%s\n' "$out" | sed 's/^/  /; s/^  $//'
}

# migration_keep_lower <clone> <path>...
# During a merge in a clone, puts each path back as HEAD (the lower branch) holds it: its version, or no file.
migration_keep_lower() {
  local clone="$1" p
  shift
  for p in "$@"; do
    [ -n "$p" ] || continue
    if git -C "$clone" cat-file -e "HEAD:$p" 2>/dev/null; then
      git -C "$clone" checkout -q HEAD -- "$p" 2>/dev/null || return 1
    else
      git -C "$clone" rm -q -f --ignore-unmatch -- "$p" >/dev/null 2>&1 || return 1
    fi
  done
}

# migration_merge_paths <clone>
# Prints the paths a merge in progress in a clone changes from HEAD (staged, unstaged or in conflict), but the
# changelogs (CHANGELOG.md at any depth) and the migration folder when the clone holds it (migration_code_paths), one
# per line.
migration_merge_paths() {
  { git -C "$1" diff --name-only HEAD; git -C "$1" diff --name-only --diff-filter=U; } 2>/dev/null |
    awk 'NF && !seen[$0]++' | migration_code_paths "$1"
}

# migration_code_paths <clone>
# Filters the paths read on stdin, one per line: the changelogs (CHANGELOG.md at any depth) left out, and the files of
# the migration folder when the clone is the repository that holds it (MIGRATION_REPO): the records, never code.
migration_code_paths() {
  local skip="^//"
  [ -z "$MIGRATION_REPO" ] || [ "$MIGRATION_REPO" != "$1" ] || skip="^$MIGRATION_DIR/"
  grep -v -e '^CHANGELOG\.md$' -e '/CHANGELOG\.md$' -e "$skip" || true
}

# migration_step_check <root> <work> <key> <step> <clone> <before> <tip> <carried>
# The gate's merge of a way-down step (scripts/aiwp-gate.sh, fix-qa-<sha>/, fix-main-<sha>/): a fast-forward (the tip
# is the commit carried, the lower branch <before> below it) records merged for each correction of the repository
# with no outcome on the step; else one "migration:" line per correction with none, and one per file of a
# synchronized correction (every file, when each one is synchronized) that differs from <before>, a changelog left
# out. Returns 0.
migration_step_check() {
  local root="$1" work="$2" key="$3" step="$4" clone="$5" before="$6" tip="$7" carried="$8" id row situation outcome
  local files f diff all=1 missing
  migration_read "$root" "$work" "$key" "$step"
  case "$MIGRATION_RECORD" in none | failed) return 0 ;; esac
  [ "${#MIGRATION_ROWS[@]}" -gt 0 ] || return 0
  missing="$(migration_ids --outcome -)"
  if [ "${tip:0:12}" = "${carried:0:12}" ] && git -C "$clone" merge-base --is-ancestor "$before" "$tip" 2>/dev/null; then
    if [ -n "$missing" ]; then
      echo "migration: the step into $step is a fast-forward: merged recorded for $(printf '%s' "$missing" | tr '\n' ' ')"
      # shellcheck disable=SC2046  # one id per word
      migration_outcomes "$root" "$work" "$step" merged $(printf '%s\n' "$missing")
    fi
    return 0
  fi
  for row in "${MIGRATION_ROWS[@]}"; do
    IFS=$'\t' read -r id _ situation outcome _ <<<"$row"
    [ "$outcome" = synchronized ] || all=0
    [ "$outcome" = - ] || continue
    echo "migration: $id ($situation) has no outcome on $step: $MIGRATION_CMD $work outcome --id $id --step $step merged|synchronized|adapted"
  done
  diff="$(git -C "$clone" diff --name-only "$before" "$tip" 2>/dev/null | migration_code_paths "$clone")"
  [ -n "$diff" ] || return 0
  for row in "${MIGRATION_ROWS[@]}"; do
    IFS=$'\t' read -r id _ situation outcome files <<<"$row"
    [ "$outcome" = synchronized ] || continue
    [ "$all" = 0 ] || files="$(printf '%s\n' "$diff" | tr '\n' '\t')"
    while IFS= read -r f; do
      [ -n "$f" ] || continue
      printf '%s\n' "$diff" | grep -qxF -- "$f" || continue
      echo "migration: $id synchronized on $step, but $f differs from $step at ${before:0:12}: the step carries a change the lower branch did not hold"
    done < <(printf '%s\n' "$files" | tr '\t' '\n')
    [ "$all" = 0 ] || break
  done
  return 0
}

# ----- A step of the way down by the situations of its corrections (the unified command's aiwp-migration.sh) -----
# Shared by every way down that merges a step in a clone, so each one takes the corrections down the same way.

MIGRATION_NOTE=""

# migration_merge_keep <clone> <lower> <mode>
# During the merge of a step in a clone (git merge --no-commit), by the mode of its corrections (migration_mode):
# already-fixed, the clone keeps the lower branch's tree but the changelogs (and the migration folder it holds:
# migration_merge_paths); mixed, the lower branch's version of the files of the corrections already-fixed
# (migration_files); prints "migration: the way down into <lower>, <note> (<n> file(s))" and sets MIGRATION_NOTE (the
# note, for the commit message). Any other mode: nothing. Returns 1 when the lower version could not be kept, with an
# attention: line: the caller goes on as git merged it (mode code), the note kept.
migration_merge_keep() {
  local clone="$1" lower="$2" mode="$3" rel p keep=()
  MIGRATION_NOTE=""
  case "$mode" in
    already-fixed)
      while IFS= read -r p; do keep+=("$p"); done < <(migration_merge_paths "$clone")
      MIGRATION_NOTE="every correction is already on $lower: its tree kept but the changelogs"
      ;;
    mixed)
      while IFS= read -r p; do keep+=("$p"); done < <(migration_files already-fixed)
      MIGRATION_NOTE="the files of the corrections already on $lower kept as $lower has them"
      ;;
    *) return 0 ;;
  esac
  if migration_keep_lower "$clone" ${keep[@]+"${keep[@]}"}; then
    echo "migration: the way down into $lower, $MIGRATION_NOTE (${#keep[@]} file(s))"
    return 0
  fi
  rel="${clone#"${root:-}"/}"
  echo "attention: migration: the lower version of ${keep[*]} could not be kept in $rel: the merge stays as git made it"
  return 1
}

# migration_conflict_line <work> <lower> <mode>
# After the conflict of a step: the line that sends the session to the guide, to the analysis package of the step
# (bugfix analyze) and to the outcomes it records, when the step has a record (a mode other than code, or corrections
# read).
migration_conflict_line() {
  [ "$3" = code ] && [ "${#MIGRATION_ROWS[@]}" -eq 0 ] ||
    echo "migration: the guide above says how each correction applies to $2 (the analysis package of the step: bash scripts/aiwp-cmds.sh bugfix analyze $1); then record each outcome: $MIGRATION_CMD $1 outcome --id <C-n> --step $2 merged|synchronized|adapted"
}

# migration_adapt_line <carried> <upper> <clone, as shown> [<work>]
# A step with a correction to adapt that git merged cleanly: the line saying the merge is left uncommitted, and with
# the work of the fix, the analysis package of the step (bugfix analyze).
migration_adapt_line() {
  echo "migration: the merge of ${1:0:12} of $2 is left uncommitted in $3: $(migration_ids adapt | tr '\n' ' ')to adapt by the guide above${4:+ (the analysis package of the step: bash scripts/aiwp-cmds.sh bugfix analyze $4)}"
}

# migration_step_outcomes <root> <work> <lower> <mode>
# The outcomes of a step the script made itself (migration_outcomes): synchronized for the corrections already-fixed
# on the lower branch, merged for the others, of MIGRATION_ROWS (read for the step).
migration_step_outcomes() {
  local root="$1" work="$2" lower="$3" mode="$4" synced merged
  [ "${#MIGRATION_ROWS[@]}" -gt 0 ] || return 0
  case "$mode" in
    already-fixed) synced="$(migration_ids)"; merged="" ;;
    mixed) synced="$(migration_ids already-fixed)"; merged="$(migration_ids merge)" ;;
    *) synced=""; merged="$(migration_ids)" ;;
  esac
  # shellcheck disable=SC2046  # one id per word
  [ -z "$synced" ] || migration_outcomes "$root" "$work" "$lower" synchronized $(printf '%s\n' "$synced")
  # shellcheck disable=SC2046  # one id per word
  [ -z "$merged" ] || migration_outcomes "$root" "$work" "$lower" merged $(printf '%s\n' "$merged")
}
