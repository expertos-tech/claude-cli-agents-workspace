# shellcheck shell=bash
# The commits of the migration records of a fix of qa or main (python3 -I scripts/flow-migration.py --help): each
# write of the writer (its index.json, and the guide the session wrote) committed alone in the repository that holds
# the migration folder, made from HEAD on a temporary git index the way the commits of the index of requests are
# (scripts/lib/index-driver.sh, index_commit_object and index_commit), so the repository's own index, its working tree
# and every other change stay as they are; and the repositories of a work's fix clones. Every location is an input:
# the writer, the repository, the migration folder (relative to it), the work, the workspace root; nothing is read
# from where this file lives. Sourced by scripts/aiwp-cmds.sh (open of a fix-qa/ or fix-main/ branch: it pushes the
# commit with custom/) and scripts/lib/flow-bugfix.sh (bugfix migration: migration_bugfix, which pushes it).
#
# Globals the caller may set: MIGRATION_TRAILER, a last paragraph of the commit message (empty: none); MIGRATION_SCAN,
# an array, a command run before the commit with the paths (relative to the repository) as its arguments: 0 commits,
# any other code leaves the files written and not committed (its stdout says why). Set by migration_write:
# MIGRATION_COMMIT, the commit made (empty: none).

MIGRATION_TRAILER="${MIGRATION_TRAILER:-}"
MIGRATION_COMMIT=""
declare -p MIGRATION_SCAN >/dev/null 2>&1 || MIGRATION_SCAN=()

# migration_commit <repo> <message> <path>...
# Commits the paths (relative to the repository; one missing on disk is removed) on HEAD, built on a temporary git index
# read from HEAD; HEAD moves only from the commit read (compare and swap), made once more on a new HEAD when another
# commit came meanwhile. Then the paths' entries of the repository's own index are set to the new HEAD. Prints the
# commit. Returns 0; 1 failed (said on stderr), HEAD as it was; 3 nothing new to commit.
migration_commit() {
  local repo="$1" msg="$2" attempt head dir idx p blob mode tree commit
  shift 2
  for attempt in 1 2; do
    head="$(git -C "$repo" rev-parse -q --verify HEAD)" || { echo "$repo has no commit" >&2; return 1; }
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
  title="chore(migration): ${event:-$command} $work"
  if [ "${#MIGRATION_SCAN[@]}" -gt 0 ] && ! why="$("${MIGRATION_SCAN[@]}" "${files[@]}")"; then
    echo "attention: migration: ${why:-the scan did not pass}: ${files[*]} stay written in $repo, not committed; the next write of the records commits them"
    return 0
  fi
  msg="$title"
  [ -z "$MIGRATION_TRAILER" ] || msg+=$'\n\n'"$MIGRATION_TRAILER"
  commit="$(migration_commit "$repo" "$msg" "${files[@]}")" || crc=$?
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

# migration_repos <root> <work>
# Prints "<key><TAB><clone><TAB><branch>" for each clone of .work/clones/<work>/ of the workspace <root> on a fix of qa
# or main (fix-qa/<slug>, fix-main/<slug>): <key> is its repository as open takes it (its path below projects/; custom,
# custom/pocs/<name>, custom/tools/<name>), read from the clone's aiwp.source.
migration_repos() {
  local root="$1" work="$2" clone branch src key
  for clone in "$root/.work/clones/$work"/*/; do
    clone="${clone%/}"
    [ -e "$clone/.git" ] || continue
    branch="$(git -C "$clone" config --get aiwp.branch 2>/dev/null)" || continue
    case "$branch" in fix-qa/* | fix-main/*) ;; *) continue ;; esac
    src="$(git -C "$clone" config --get aiwp.source 2>/dev/null)" || continue
    case "$src/" in
      "$root/projects/"*) key="${src#"$root"/projects/}" ;;
      "$root/custom/") key=custom ;;
      "$root/custom/"*) key="${src#"$root"/}" ;;
      *) continue ;;
    esac
    printf '%s\t%s\t%s\n' "$key" "$clone" "$branch"
  done
}

# migration_base <clone> <target>
# Prints the fix base of a fix clone: the commit open started it from (aiwp.start), else the merge-base of its HEAD
# and the target of its remote (a clone opened before open recorded it). Fails when neither is known.
migration_base() {
  local clone="$1" target="$2" sha
  if sha="$(git -C "$clone" config --get aiwp.start 2>/dev/null)" && [ -n "$sha" ]; then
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
    if ! base="$(migration_base "$clone" "$target")" || [ -z "$base" ]; then
      echo "attention: migration: the fix base of $key is unknown (no aiwp.start in its clone): left out of the record"
      continue
    fi
    [ -n "${args[*]:-}" ] || args=(--branch "$branch")
    args+=(--repo "$key=$base")
  done < <(migration_repos "$root" "$work")
  [ "${#args[@]}" -gt 0 ] || return 0
  migration_write "$writer" "$repo" "$dir" "$work" create "${args[@]}"
}

# migration_bugfix <root> <work> <command> [args]
# bash scripts/aiwp-cmds.sh bugfix migration (scripts/lib/flow-bugfix.sh): the writer's command on custom/migration/ of
# the workspace <root>, each write committed alone in custom/ (migration_write). The fix clones of the work give the
# writer each repository's clone (--clone <key>=<clone>); for suggest and record the lower branch is fetched into each
# clone first (refs/remotes/origin/<lower>). The text the session wrote (record, outcome: the guide, the summary, the
# reason) is scanned for secrets before its commit (aiwp-cmds.sh _scan-custom), as a commit in custom/ is; the commit
# is pushed with custom/ (index_push of scripts/lib/index-driver.sh, when the caller sourced it). Returns the writer's
# code (check: 1 for a gap).
migration_bugfix() {
  local root="$1" work="${2:-}" sub="${3:-}" writer="$1/scripts/flow-migration.py" key clone branch lower rc=0 found=0 args=()
  local usage="usage: bugfix migration <work> create|suggest|record|outcome|status|check|show [args] (bugfix --help)"
  [ $# -ge 3 ] || { echo "error: $usage" >&2; return 2; }
  shift 3
  [[ "$work" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9]+(-[a-z0-9]+)*$ ]] ||
    { echo "error: <work> must be <yyyy-mm-dd>-<kebab-slug>: $work" >&2; return 2; }
  [ -r "$writer" ] || { echo "error: scripts/flow-migration.py not found" >&2; return 1; }
  [ "$(git -C "$root/custom" rev-parse --show-toplevel 2>/dev/null)" = "$root/custom" ] ||
    { echo "error: custom/ is not a git repo: the migration records live in custom/migration/" >&2; return 1; }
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
      migration_create "$root" "$writer" "$root/custom" migration "$work" || rc=$?
      ;;
    suggest | record | check)
      [ "$sub" != record ] || MIGRATION_SCAN=(bash "$root/scripts/aiwp-cmds.sh" _scan-custom)
      migration_write "$writer" "$root/custom" migration "$work" "$sub" ${args[@]+"${args[@]}"} "$@" || rc=$?
      ;;
    outcome | status | show)
      [ "$sub" != outcome ] || MIGRATION_SCAN=(bash "$root/scripts/aiwp-cmds.sh" _scan-custom)
      migration_write "$writer" "$root/custom" migration "$work" "$sub" "$@" || rc=$?
      ;;
    *) echo "error: $usage" >&2; return 2 ;;
  esac
  if [ -n "$MIGRATION_COMMIT" ] && declare -F index_push >/dev/null; then
    index_push "$root/custom" "$root/scripts/index.py" "$root/custom" custom/ "$MIGRATION_COMMIT" || true
  fi
  return "$rc"
}
