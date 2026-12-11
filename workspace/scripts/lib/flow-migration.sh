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
  local usage="usage: bugfix migration <work> create|suggest|record|outcome|status|check|show|corrections [args] (bugfix --help)"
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
    outcome | status | show | corrections)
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

# ----- The records in the flow: the publication, the way down, the gate's merge of a step, the closing check -----
# Sourced by scripts/lib/flow-bugfix.sh (fix_migration_lib) and scripts/aiwp-gate.sh, each with the workspace root;
# the migration folder is custom/migration/ of that root. A facilitator, never a block: nothing below fails, stops or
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
  local root="$1" work="$2" key="${3:-}" step="${4:-}" writer="$1/scripts/flow-migration.py" out err rc=0 kind rest
  local args=()
  MIGRATION_RECORD=failed
  MIGRATION_LOWER=""
  MIGRATION_ROWS=()
  if [ ! -r "$writer" ]; then
    echo "attention: migration: scripts/flow-migration.py not found: the record of $work is not read"
    return 0
  fi
  if [ ! -f "$root/custom/migration/index.json" ]; then
    MIGRATION_RECORD=none
    return 0
  fi
  [ -z "$key" ] || args+=(--key "$key")
  [ -z "$step" ] || args+=(--step "$step")
  err="$(migration_tmp read)" || { echo "attention: migration: no temporary file: the record of $work is not read"; return 0; }
  out="$(python3 -I "$writer" corrections --dir "$root/custom/migration" --work "$work" ${args[@]+"${args[@]}"} 2>"$err")" || rc=$?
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
# One write of the records (migration_write on custom/migration/, its commit kept in MIGRATION_OWN for
# migration_flow_push); an outcome is scanned for secrets first (the guide it commits holds the session's text), as
# bugfix migration does. A refusal or a failure is an attention: line. Returns 0.
migration_flow_write() {
  local root="$1" work="$2" command="$3" err rc=0 line
  shift 3
  MIGRATION_SCAN=()
  [ "$command" != outcome ] || MIGRATION_SCAN=(bash "$root/scripts/aiwp-cmds.sh" _scan-custom)
  MIGRATION_TRAILER=""
  [ -z "${CLAUDECODE:-}" ] || MIGRATION_TRAILER="[#automatic-agent-commit]"
  err="$(migration_tmp write)" || { echo "attention: migration: no temporary file: $command of $work not recorded"; return 0; }
  migration_write "$root/scripts/flow-migration.py" "$root/custom" migration "$work" "$command" "$@" 2>"$err" || rc=$?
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
    [ -z "$id" ] || echo "migration: $id has no outcome on $step (bash scripts/aiwp-cmds.sh bugfix migration $work outcome --id $id --step $step ...)"
  done < <(migration_ids --outcome -)
}

# migration_gaps <root> <work>
# The gaps of the record of a work (flow-migration.py check, with its fix clones: each own commit in no correction),
# one "migration: ..." line each, else its "ok: ..." line; "migration: no record of <work> ..." with none. bugfix plan
# and bugfix publish print them and go on. Returns 0.
migration_gaps() {
  local root="$1" work="$2" writer="$1/scripts/flow-migration.py" key clone out err rc=0 args=()
  if [ ! -r "$writer" ]; then
    echo "attention: migration: scripts/flow-migration.py not found: the record of $work is not checked"
    return 0
  fi
  if [ ! -f "$root/custom/migration/index.json" ]; then
    echo "migration: no record of $work in custom/migration/index.json"
    return 0
  fi
  while IFS=$'\t' read -r key clone _; do
    [ -z "$key" ] || args+=(--clone "$key=$clone")
  done < <(migration_repos "$root" "$work")
  err="$(migration_tmp check)" || { echo "attention: migration: no temporary file: the record of $work is not checked"; return 0; }
  out="$(python3 -I "$writer" check --dir "$root/custom/migration" --work "$work" ${args[@]+"${args[@]}"} 2>"$err")" || rc=$?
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
  local root="$1" work="$2" step="$3" out rc=0
  migration_read "$root" "$work"
  case "$MIGRATION_RECORD" in
    failed) return 0 ;;
    none)
      echo "migration: no record of $work: the way down goes on by the code"
      return 0
      ;;
  esac
  out="$(python3 -I "$root/scripts/flow-migration.py" show --dir "$root/custom/migration" --work "$work" 2>&1)" || rc=$?
  if [ "$rc" -ne 0 ]; then
    echo "attention: migration: the guide of $work could not be read: ${out%%$'\n'*}"
    return 0
  fi
  echo "migration guide of the step into $step (bash scripts/aiwp-cmds.sh bugfix migration $work show):"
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
# changelogs (CHANGELOG.md at any depth), one per line.
migration_merge_paths() {
  { git -C "$1" diff --name-only HEAD; git -C "$1" diff --name-only --diff-filter=U; } 2>/dev/null |
    awk 'NF && !seen[$0]++' | grep -v -e '^CHANGELOG\.md$' -e '/CHANGELOG\.md$' || true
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
    echo "migration: $id ($situation) has no outcome on $step: bash scripts/aiwp-cmds.sh bugfix migration $work outcome --id $id --step $step merged|synchronized|adapted"
  done
  diff="$(git -C "$clone" diff --name-only "$before" "$tip" 2>/dev/null | grep -v -e '^CHANGELOG\.md$' -e '/CHANGELOG\.md$' || true)"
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
