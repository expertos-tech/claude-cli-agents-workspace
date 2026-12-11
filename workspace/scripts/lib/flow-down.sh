# shellcheck shell=bash disable=SC2154  # root and the FIX_* state: globals of scripts/aiwp-flow.sh and flow-bugfix.sh
# The way down of a fix of qa or main (/bugfix, BR-24 of git-flow): main -> qa -> developer for a production fix,
# qa -> developer for a qa fix, one step at a time, so main stays in qa and qa in developer (A-14). Sourced by
# scripts/aiwp-flow.sh after scripts/lib/flow-bugfix.sh (the fix of a work: FIX_WORK, FIX_BRANCH, FIX_TARGET,
# FIX_PATHS, fix_read, log_value). Each step is a way-down branch fix-<upper>-<sha>/<slug> that carries the commit
# <sha> of <upper> into <lower>: its clone is opened here only (aiwp-cmds.sh _open-way-down, which checks the order
# and the flow's creation lock), the merge is made here, a conflict is adapted by the session in the clone, and the
# branch enters <lower> through the gate (phase 1, the review, gate --merge under the same /bugfix). A step is done
# when <lower> of the remote holds the commit it carries, or the squash of it the git server made when it merged the
# step's pull request (a protected <lower>: flow_squash_holds of scripts/lib/flow-close.sh); the next step carries the
# commit the gate recorded as merged (its log: "recorded ... tip=<sha>").

DOWN_LEFT=0
DOWN_CONFLICT=0
# The steps whose guide this run printed (migration_guide), " <lower> " each.
DOWN_GUIDED=" "

# Prints the steps of the way down of the fix, "<upper> <lower>" per line, in order.
down_chain() {
  if [ "$FIX_TARGET" = main ]; then printf 'main qa\nqa developer\n'; else printf 'qa developer\n'; fi
}

# Prints the way-down branch of a step: fix-<upper>-<12 hex of the carried sha>/<slug of the fix>.
down_branch() {
  printf 'fix-%s-%s/%s\n' "$1" "${2:0:12}" "${FIX_BRANCH#*/}"
}

# Prints the commit the next step carries after a step done: the tip the gate recorded when it merged the step's
# branch (its log; the branch of a pull request has a record of its own, never taken), else the commit the step
# carried (the branch below already held it).
down_next_sha() {
  local src="$1" branch="$2" carried="$3" log tip
  log="$root/.work/merges/$(flow_repo_key "$root" "$src")/${branch//\//_}.log"
  tip="$(awk -F '\t' -v want="branch=$branch" '$2 == "recorded" && $3 == "done" && index(" " $4 " ", " " want " ") &&
    match(" " $4 " ", / tip=[0-9a-f]+ /) { t = substr(" " $4 " ", RSTART + 5, RLENGTH - 6) } END { print t }' "$log" 2>/dev/null)"
  printf '%s\n' "${tip:-$carried}"
}

# Prints the commit of <lower> (at <low> on the remote) that holds a step carrying <carried>: <carried> itself, or the
# squash of the step's pull request (flow_squash_holds); fails when the step is not done.
down_held() {
  local src="$1" carried="$2" lower="$3" low="$4"
  if git -C "$src" merge-base --is-ancestor "$carried" "$low" 2>/dev/null; then
    printf '%s\n' "$carried"
    return 0
  fi
  flow_squash_holds "$src" "$carried" "$lower" "$low"
}

# Prints the first step of the way down of a repo not done yet, "<upper> <lower> <carried sha>", or nothing when every
# step is done. A step whose branch is missing in the repo is left out. Dies when the remote cannot be read.
down_pending_step() {
  local src="$1" v="$2" carried="$2" upper lower low
  while read -r upper lower; do
    low="$(flow_permanent_sha "$src" "$lower")" || die 1 "could not read $lower of the remote of $(flow_shown "$src")"
    [ -n "$low" ] || continue
    if down_held "$src" "$carried" "$lower" "$low" >/dev/null; then
      carried="$(down_next_sha "$src" "$(down_branch "$upper" "$carried")" "$carried")"
      continue
    fi
    echo "$upper $lower $carried"
    return 0
  done < <(down_chain)
}

# The plan of the way down of a published repo (plan): each step, done or to do.
down_plan() {
  local path="$1" src="$2" v="$3" step
  step="$(down_pending_step "$src" "$v")"
  if [ -z "$step" ]; then
    echo "  way down: done"
  else
    read -r upper lower carried <<<"$step"
    echo "  way down: next $upper -> $lower, $(down_branch "$upper" "$carried") carrying ${carried:0:12}"
  fi
}

# Prints the way-down clone of a repo for a branch, in .work/clones/<work>-to-<lower>/, or nothing.
down_clone() {
  local src="$1" branch="$2" dwork="$3" clone
  for clone in "$root/.work/clones/$dwork"/*/; do
    clone="${clone%/}"
    [ -e "$clone/.git" ] || continue
    [ "$(git -C "$clone" config --get aiwp.source 2>/dev/null)" = "$src" ] &&
      [ "$(git -C "$clone" config --get aiwp.branch 2>/dev/null)" = "$branch" ] || continue
    echo "$clone"
    return 0
  done
}

# Records the outcomes of a step the script made (scripts/lib/flow-migration.sh migration_outcomes): synchronized for
# the corrections already-fixed on the lower branch, merged for the others, of MIGRATION_ROWS (down_repo read them).
down_outcomes() {
  local lower="$1" mode="$2" synced merged
  [ "${#MIGRATION_ROWS[@]}" -gt 0 ] || return 0
  case "$mode" in
    already-fixed) synced="$(migration_ids)"; merged="" ;;
    mixed) synced="$(migration_ids already-fixed)"; merged="$(migration_ids merge)" ;;
    *) synced=""; merged="$(migration_ids)" ;;
  esac
  # shellcheck disable=SC2046  # one id per word
  [ -z "$synced" ] || migration_outcomes "$root" "$FIX_WORK" "$lower" synchronized $(printf '%s\n' "$synced")
  # shellcheck disable=SC2046  # one id per word
  [ -z "$merged" ] || migration_outcomes "$root" "$FIX_WORK" "$lower" merged $(printf '%s\n' "$merged")
}

# Merges the carried commit into the way-down clone: a fast-forward when its branch is behind it, else a merge
# commit whose CHANGELOG.md is rebuilt (flow-bugfix.py down-changelog). A conflict in another file is left for the
# session: returns 1, naming it. By the migration records of the fix (<mode>, migration_mode): already-fixed, the
# merge keeps the lower branch's tree but for the changelogs (the branches synchronize with no code); mixed, it keeps
# the lower branch's version of the files of the corrections already-fixed; adapt, the merge is left uncommitted for
# the session to apply the guide (returns 1, with no conflict); code and merge, as git merges. The outcomes of a step
# the script commits are recorded (down_outcomes).
down_merge() {
  local clone="$1" carried="$2" upper="$3" lower="$4" tag="$5" mode="${6:-code}" ours theirs files rel p keep=() note=""
  rel="${clone#"$root"/}"
  if git -C "$clone" merge-base --is-ancestor HEAD "$carried"; then
    git -C "$clone" merge -q --ff-only "$carried" || die 1 "the fast-forward of $rel to ${carried:0:12} failed"
    echo "way down: $rel fast-forwarded to ${carried:0:12}"
    down_outcomes "$lower" merge
    return 0
  fi
  git -C "$clone" merge -q --no-ff --no-commit "$carried" >/dev/null 2>&1 || true
  git -C "$clone" rev-parse -q --verify MERGE_HEAD >/dev/null ||
    die 1 "the merge of ${carried:0:12} into $rel did not start (git merge failed): tell the human"
  if git -C "$clone" cat-file -e "$carried:CHANGELOG.md" 2>/dev/null; then
    ours="$SCRATCH/ours.md"
    theirs="$SCRATCH/theirs.md"
    git -C "$clone" show "$carried:CHANGELOG.md" >"$theirs"
    git -C "$clone" show "HEAD:CHANGELOG.md" >"$ours" 2>/dev/null || cp "$theirs" "$ours"
    flow_py flow-bugfix.py down-changelog "$ours" "$theirs" >"$clone/CHANGELOG.md" ||
      die 1 "the CHANGELOG.md of the way down could not be made in $rel (above): the merge is left there; tell the human"
    git -C "$clone" add -- CHANGELOG.md
  fi
  case "$mode" in
    already-fixed | mixed)
      if [ "$mode" = already-fixed ]; then
        while IFS= read -r p; do keep+=("$p"); done < <(migration_merge_paths "$clone")
        note="every correction is already on $lower: its tree kept but the changelogs"
      else
        while IFS= read -r p; do keep+=("$p"); done < <(migration_files already-fixed)
        note="the files of the corrections already on $lower kept as $lower has them"
      fi
      if migration_keep_lower "$clone" ${keep[@]+"${keep[@]}"}; then
        echo "migration: the way down into $lower, $note (${#keep[@]} file(s))"
      else
        echo "attention: migration: the lower version of ${keep[*]} could not be kept in $rel: the merge stays as git made it"
        mode=code
      fi
      ;;
  esac
  files="$(git -C "$clone" diff --name-only --diff-filter=U)"
  if [ -n "$files" ]; then
    echo "conflict: the way down of $tag into $lower, in $rel: $(printf '%s' "$files" | tr '\n' ' ')"
    echo "next: adapt each file in the clone (the fix kept, the newer work of $lower kept, a version never lowered), git add, git commit; then the gate (bash scripts/aiwp-cmds.sh gate ${rel#.work/clones/} --test ...), the review, gate --merge, and bugfix down $FIX_WORK again"
    [ "$mode" = code ] && [ "${#MIGRATION_ROWS[@]}" -eq 0 ] ||
      echo "migration: the guide above says how each correction applies to $lower; then record each outcome: bash scripts/aiwp-cmds.sh bugfix migration $FIX_WORK outcome --id <C-n> --step $lower merged|synchronized|adapted"
    DOWN_CONFLICT=1
    return 1
  fi
  if [ "$mode" = adapt ]; then
    echo "migration: the merge of ${carried:0:12} of $upper is left uncommitted in $rel: $(migration_ids adapt | tr '\n' ' ')to adapt by the guide above"
    echo "next: apply the instructions of the guide in the clone, git add, git commit; then record each outcome (bash scripts/aiwp-cmds.sh bugfix migration $FIX_WORK outcome --id <C-n> --step $lower merged|synchronized|adapted; adapted with its notes under \"### Step $lower\" of the guide); then the gate (bash scripts/aiwp-cmds.sh gate ${rel#.work/clones/} --test ...), the review, gate --merge, and bugfix down $FIX_WORK again"
    return 1
  fi
  git -C "$clone" commit -q -m "chore(release): take $tag down to $lower" \
    -m "Merges $upper at ${carried:0:12} into $lower: the way down of $FIX_BRANCH.${note:+ By its migration record, $note.}" \
    -m "[#automatic-agent-commit]" ||
    die 1 "the merge commit of the way down could not be made in $rel (above): tell the human"
  echo "way down: merged ${carried:0:12} of $upper into $rel"
  down_outcomes "$lower" "$mode"
}

# The next step of the way down of one repo (down): opens its clone and merges, or says what the session does next.
# Adds 1 to DOWN_LEFT when a step is left.
down_repo() {
  local path="$1" src v tag step upper lower carried branch dwork clone out args mode=code
  src="$(repo_src "$path")"
  flow_log_open "$root" "$src" "$FIX_BRANCH" || die 1 "could not open the log of $path"
  v="$(log_value published sha "destination=$FIX_TARGET")"
  [ -n "$v" ] || die 1 "$path: the fix of $FIX_WORK is not published yet: bash scripts/aiwp-cmds.sh bugfix publish $FIX_WORK first"
  tag="$(log_value published tag "sha=$v")"
  # A way down the adoption recorded (scripts/lib/flow-adopt.sh) may carry a commit no version tag names.
  case "$tag" in "" | -) tag="$FIX_TARGET at ${v:0:12}" ;; esac
  out="$(flow_permanent_sha "$src" "$FIX_TARGET")" || die 1 "could not read $FIX_TARGET of the remote of $path"
  if [ -z "$out" ] || ! git -C "$src" merge-base --is-ancestor "$v" "$out"; then
    die 1 "$path: $FIX_TARGET of the remote no longer holds ${v:0:12}, the published $tag: a state no step matches; tell the human"
  fi
  step="$(down_pending_step "$src" "$v")"
  [ -n "$step" ] || return 0
  DOWN_LEFT=$((DOWN_LEFT + 1))
  read -r upper lower carried <<<"$step"
  branch="$(down_branch "$upper" "$carried")"
  dwork="$FIX_WORK-to-$lower"
  clone="$(down_clone "$src" "$branch" "$dwork")"
  if [ -z "$clone" ]; then
    args=(_open-way-down "$dwork" "${path#projects/}" --branch "$branch" --fix "$FIX_WORK")
    ! timeout 60 git -C "$src" ls-remote --exit-code origin "refs/heads/$branch" >/dev/null 2>&1 || args+=(--resume)
    bash "$root/scripts/aiwp-cmds.sh" "${args[@]}" || die 1 "$path: the way-down clone of $branch could not be opened (above)"
    clone="$(down_clone "$src" "$branch" "$dwork")"
    [ -n "$clone" ] || die 1 "$path: the way-down clone of $branch is not in .work/clones/$dwork"
  fi
  # The migration records of the fix (scripts/lib/flow-migration.sh): the guide of the step, once per run, then how
  # its corrections go down. None, or unreadable: the way down goes on by the code.
  MIGRATION_ROWS=()
  if ! git -C "$clone" merge-base --is-ancestor "$carried" HEAD && fix_migration_lib; then
    if [[ "$DOWN_GUIDED" != *" $lower "* ]]; then
      migration_guide "$root" "$FIX_WORK" "$lower"
      DOWN_GUIDED+="$lower "
    fi
    migration_read "$root" "$FIX_WORK" "${path#projects/}" "$lower"
    mode="$(migration_mode "$lower")"
  fi
  if git -C "$clone" rev-parse -q --verify MERGE_HEAD >/dev/null; then
    echo "conflict: the way down of $tag into $lower, in ${clone#"$root"/}, is not committed yet: $(git -C "$clone" diff --name-only --diff-filter=U | tr '\n' ' ')"
    echo "next: adapt each file, git add, git commit in the clone; then the gate, the review, gate --merge, and bugfix down $FIX_WORK again"
    DOWN_CONFLICT=1
    return 0
  fi
  if ! git -C "$clone" merge-base --is-ancestor "$carried" HEAD; then
    down_merge "$clone" "$carried" "$upper" "$lower" "$tag" "$mode" || return 0
  fi
  echo "next: the way down of $tag into $lower is in ${clone#"$root"/} ($branch): bash scripts/aiwp-cmds.sh gate $dwork/${clone##*/} --test \"<its tests>\", the review, bash scripts/aiwp-cmds.sh gate --merge $dwork/${clone##*/} <sha> (under the same /bugfix), then bash scripts/aiwp-cmds.sh bugfix down $FIX_WORK"
}

# The closing check of the whole fix of one repo: the tag on the published commit, that commit on every branch of the
# chain (or, below a step merged by squash, the commit that holds it: down_held), no way down pending, the fix branch
# gone. Prints the pending items; fails when any.
down_close_repo() {
  local path="$1" src v tag out upper lower low held check carried rc=0 tags=()
  src="$(repo_src "$path")"
  flow_log_open "$root" "$src" "$FIX_BRANCH" || true
  v="$(log_value published sha "destination=$FIX_TARGET")"
  tag="$(log_value published tag "sha=$v")"
  # No tag: a way down the adoption recorded, on a commit no version tag names (scripts/lib/flow-adopt.sh).
  case "$tag" in "" | -) ;; *) tags=(--tag "$tag=$v") ;; esac
  out="$(flow_close_check "$src" "$FIX_TARGET" "$v" --branch "$FIX_BRANCH" ${tags[@]+"${tags[@]}"} --down)" || rc=1
  carried="$v"
  while read -r upper lower; do
    check="$v"
    low="$(flow_permanent_sha "$src" "$lower" 2>/dev/null)" || low=""
    if [ -n "$low" ]; then
      if ! git -C "$src" merge-base --is-ancestor "$v" "$low" 2>/dev/null &&
        held="$(down_held "$src" "$carried" "$lower" "$low")"; then
        check="$held"
      fi
      carried="$(down_next_sha "$src" "$(down_branch "$upper" "$carried")" "$carried")"
    fi
    out+=$'\n'"$(flow_close_check "$src" "$lower" "$check")" || rc=1
  done < <(down_chain)
  if [ "$rc" = 0 ]; then
    flow_log close passed "sha=$v" || true
    return 0
  fi
  printf '%s\n' "$out" | grep '^pending:' | sed "s|^pending: |pending: $path: |"
  flow_log close failed "sha=$v" || true
  return 1
}

# The way down of the fix read by fix_read: the next step of each repo, then, with none left, the closing check of
# the fix and the order spent.
fix_down() {
  local path lower missing=()
  DOWN_LEFT=0
  DOWN_CONFLICT=0
  for path in "${FIX_PATHS[@]}"; do down_repo "$path"; done
  if [ "$DOWN_LEFT" -gt 0 ]; then
    echo "fix not done: $DOWN_LEFT way-down step(s) left; it ends when the last one is merged"
    [ "$DOWN_CONFLICT" = 0 ] || die 1 "stopped: a conflict of the way down to adapt in its clone (above)"
    return 0
  fi
  for path in "${FIX_PATHS[@]}"; do down_close_repo "$path" || missing+=("$path"); done
  [ "${#missing[@]}" -eq 0 ] || die 1 "the fix stands, but its closing check found what is pending (above) in ${missing[*]}: settle it, and bugfix down $FIX_WORK again ends it"
  echo "closing check: passed"
  if fix_migration_lib; then
    while read -r _ lower; do migration_missing "$root" "$FIX_WORK" "$lower"; done < <(down_chain)
    migration_status "$root" "$FIX_WORK" "done"
  fi
  echo "fix done: $FIX_BRANCH on ${FIX_PATHS[*]}"
  flow_order_note fixed "$FIX_WORK"
}

# bugfix down <work> (bugfix_usage).
cmd_bugfix_down() {
  [ $# -eq 1 ] || die 2 "usage: bugfix down <work>"
  [ -f "$root/.work/merges/.fixes/$1" ] ||
    die 1 "no fix of $1 published: bash scripts/aiwp-cmds.sh bugfix publish $1 first"
  fix_read "$1"
  flow_order_require "$root" bugfix "$FIX_TARGET"
  trap cleanup EXIT
  SCRATCH="$(mktemp -d "${TMPDIR:-/tmp}/aiwp-flow.XXXXXX")"
  fix_down
}
