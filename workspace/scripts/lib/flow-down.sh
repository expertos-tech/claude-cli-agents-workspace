# shellcheck shell=bash disable=SC2154  # root and the FIX_* state: globals of scripts/aiwp-flow.sh and flow-bugfix.sh
# The way down of a fix of qa or main (/bugfix, BR-24 of git-flow): main -> qa -> developer for a production fix,
# qa -> developer for a qa fix, one step at a time, so main stays in qa and qa in developer (A-14). Sourced by
# scripts/aiwp-flow.sh after scripts/lib/flow-bugfix.sh (the fix of a work: FIX_WORK, FIX_BRANCH, FIX_TARGET,
# FIX_PATHS, fix_read, log_value). Each step is a way-down branch fix-<upper>-<sha>/<slug> that carries the commit
# <sha> of <upper> into <lower>: its clone is opened here only (aiwp-cmds.sh _open-way-down, which checks the order
# and the flow's creation lock), the merge is made here, a conflict is adapted by the session in the clone, and the
# branch enters <lower> through the gate (phase 1 and gate --merge under the same /bugfix --merge; a way down has no
# review, BR-15 of bugfix-flow, even with a conflict adapted). A step is done
# when <lower> of the remote holds the commit it carries, or the descent tag of the version it carries is on <lower>
# (the gate leaves it on the commit a protected <lower> took when the step's pull request was merged by a squash; bugfix
# regularize, on a way down made outside the flow); the next step carries the commit the gate recorded as merged (its
# log: "recorded ... tip=<sha>").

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

# Prints the remote the flow reads a repo with: origin, or nothing when the repo has none (its local branches).
down_remote() {
  if flow_has_remote "$1"; then echo origin; fi
}

# Prints the version tag a step of the way down carries, the one the descent tag of the lowest branch names (BR-7 of
# bugfix-flow): for the first step the fix's own tag; for a later one the candidate the step into <upper> made (its
# decision in the log of the fix: "down ... lower=<upper> action=tag tag=<tag>"), else the fix's tag (that step took
# it by a fast-forward). Nothing when the fix has no version tag (a way down the adoption recorded).
down_carries() {
  local upper="$1" fixtag="$2" found=""
  [ "$upper" = "$FIX_TARGET" ] || found="$(log_value down tag "lower=$upper action=tag")"
  case "${found:-$fixtag}" in "" | - | *" "*) ;; *) printf '%s\n' "${found:-$fixtag}" ;; esac
}

# Prints the commit of <lower> (at <low> on the remote) that holds a step carrying <carried>: <carried> itself, or the
# commit of the descent tag of <carries> (the version tag the step carries) when <lower> holds it: the squash of the
# step's pull request, which the gate tagged, or a way down regularized (bugfix regularize). Never by content (BR-8 of
# bugfix-flow). Fails when the step is not done.
down_held() {
  local src="$1" carried="$2" lower="$3" low="$4" carries="${5:-}" descent
  if git -C "$src" merge-base --is-ancestor "$carried" "$low" 2>/dev/null; then
    printf '%s\n' "$carried"
    return 0
  fi
  [ -n "$carries" ] && descent="$(flow_cli descent "$carries" 2>/dev/null)" &&
    git -C "$src" merge-base --is-ancestor "refs/tags/$descent" "$low" 2>/dev/null || return 1
  git -C "$src" rev-parse "refs/tags/$descent^{commit}"
}

# Prints the first step of the way down of a repo not done yet, "<upper> <lower> <carried sha>", or nothing when every
# step is done. A step whose branch is missing in the repo is left out. Dies when the remote cannot be read. Reads the
# log of the fix (FLOW_LOG, open on its branch) for the version tags the steps carry.
down_pending_step() {
  local src="$1" v="$2" carried="$2" upper lower low fixtag
  fixtag="$(log_value published tag "sha=$v")"
  while read -r upper lower; do
    low="$(flow_permanent_sha "$src" "$lower")" || die 1 "could not read $lower of the remote of $(flow_shown "$src")"
    [ -n "$low" ] || continue
    if down_held "$src" "$carried" "$lower" "$low" "$(down_carries "$upper" "$fixtag")" >/dev/null; then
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

# Records the outcomes of a step the script made (scripts/lib/flow-migration.sh migration_step_outcomes): synchronized
# for the corrections already-fixed on the lower branch, merged for the others, of MIGRATION_ROWS (down_repo read them).
down_outcomes() {
  [ "${#MIGRATION_ROWS[@]}" -gt 0 ] || return 0
  migration_step_outcomes "$root" "$FIX_WORK" "$1" "$2"
}

# Merges the carried commit into the way-down clone. First what the branch below becomes (flow-bugfix.py
# down-version, by the version tag the step carries, <carries>: BR-6 of bugfix-flow): a new candidate of qa (its tag
# pushed by the gate's merge of the step, with qa), the top title of developer moved, or nothing; the decision is
# written to the step's version file (tag_down_file of scripts/lib/flow-tag.sh) and the log of the fix. Then a
# fast-forward when its branch is behind the carried commit and nothing of its version changes, else a merge commit
# whose CHANGELOG.md is rebuilt (flow-bugfix.py down-changelog: --fix the fix's own section, --top the new version;
# git's text merge never decides it, BR-9). A conflict in another file is left for the session: returns 1, naming it. By the migration records of the fix (<mode>, migration_mode): already-fixed, the
# merge keeps the lower branch's tree but for the changelogs (the branches synchronize with no code); mixed, it keeps
# the lower branch's version of the files of the corrections already-fixed; adapt, the merge is left uncommitted for
# the session to apply the guide (returns 1, with no conflict); code and merge, as git merges. The outcomes of a step
# the script commits are recorded (down_outcomes).
down_merge() {
  local clone="$1" carried="$2" upper="$3" lower="$4" tag="$5" mode="${6:-code}" src="$7" carries="${8:-}" vfile="$9" \
    ours theirs files rel note="" found action=- vtag=- vlabel=- vmessage=- fixlabel args=() top=() ff=1
  rel="${clone#"$root"/}"
  ours="$SCRATCH/ours.md"
  theirs="$SCRATCH/theirs.md"
  if [ -n "$carries" ]; then
    args=(down-version --repo "$src" --lower "$lower" --fix "$carries" --remote "$(down_remote "$src")")
    if git -C "$clone" show "HEAD:CHANGELOG.md" >"$ours" 2>/dev/null; then args+=(--changelog "$ours"); fi
    found="$(flow_py flow-bugfix.py "${args[@]}")" ||
      die 1 "the version of $lower on the way down of $carries could not be decided (above); nothing merged in $rel: tell the human"
    IFS=$'\t' read -r action vtag vlabel vmessage <<<"$found"
    echo "version: the way down into $lower: $action ($vmessage)"
  fi
  printf '%s\t%s\t%s\t%s\t%s\n' "${carries:--}" "$action" "${vtag:--}" "${vlabel:--}" "${vmessage:--}" >"$vfile" ||
    die 1 "could not write ${vfile#"$root"/}; nothing merged in $rel"
  flow_log down "done" "lower=$lower action=$action tag=${vtag:--} label=${vlabel:--} carried=$carried" || true
  case "$action" in
    tag) top=(--top "$vlabel" --date "$(date -u +%Y-%m-%d)") ff=0 ;;
    title) top=(--top "$vlabel") ff=0 ;;
  esac
  if [ "$ff" = 1 ] && git -C "$clone" merge-base --is-ancestor HEAD "$carried"; then
    git -C "$clone" merge -q --ff-only "$carried" || die 1 "the fast-forward of $rel to ${carried:0:12} failed"
    echo "way down: $rel fast-forwarded to ${carried:0:12}"
    down_outcomes "$lower" merge
    return 0
  fi
  git -C "$clone" merge -q --no-ff --no-commit "$carried" >/dev/null 2>&1 || true
  git -C "$clone" rev-parse -q --verify MERGE_HEAD >/dev/null ||
    die 1 "the merge of ${carried:0:12} into $rel did not start (git merge failed): tell the human"
  if git -C "$clone" cat-file -e "$carried:CHANGELOG.md" 2>/dev/null; then
    git -C "$clone" show "$carried:CHANGELOG.md" >"$theirs"
    git -C "$clone" show "HEAD:CHANGELOG.md" >"$ours" 2>/dev/null || cp "$theirs" "$ours"
    # The fix's own released section (its label in the log of its version commit), whose entries enter the top.
    fixlabel="$(log_value version label "tag=$tag")"
    [ -z "$fixlabel" ] || grep -q "^## \[$fixlabel\]" "$theirs" || fixlabel=""
    flow_py flow-bugfix.py down-changelog ${fixlabel:+--fix "$fixlabel"} ${top[@]+"${top[@]}"} "$ours" "$theirs" \
      >"$clone/CHANGELOG.md" ||
      die 1 "the CHANGELOG.md of the way down could not be made in $rel (above): the merge is left there; tell the human"
    git -C "$clone" add -- CHANGELOG.md
  fi
  # The situations of the corrections (scripts/lib/flow-migration.sh migration_merge_keep): already-fixed and mixed
  # keep the lower branch's version; one that cannot be kept leaves the merge as git made it.
  case "$mode" in
    already-fixed | mixed)
      migration_merge_keep "$clone" "$lower" "$mode" || mode=code
      note="$MIGRATION_NOTE"
      ;;
  esac
  files="$(git -C "$clone" diff --name-only --diff-filter=U)"
  if [ -n "$files" ]; then
    echo "conflict: the way down of $tag into $lower, in $rel: $(printf '%s' "$files" | tr '\n' ' ')"
    echo "next: adapt each file in the clone (the fix kept, the newer work of $lower kept, a version never lowered; the analysis package of the step: bash scripts/aiwp-cmds.sh bugfix analyze $FIX_WORK), git add, git commit; then the gate (bash scripts/aiwp-cmds.sh gate ${rel#.work/clones/} --test \"<the build and the tests bash scripts/execute-before-commit.sh $rel <its branch> origin/$lower names>\"), gate --merge (no review: a way down has none), and bugfix down $FIX_WORK again"
    [ "$mode" = code ] && [ "${#MIGRATION_ROWS[@]}" -eq 0 ] || migration_conflict_line "$FIX_WORK" "$lower" "$mode"
    DOWN_CONFLICT=1
    return 1
  fi
  if [ "$mode" = adapt ]; then
    migration_adapt_line "$carried" "$upper" "$rel" "$FIX_WORK"
    echo "next: apply the instructions of the guide in the clone, git add, git commit; then record each outcome (bash scripts/aiwp-cmds.sh bugfix migration $FIX_WORK outcome --id <C-n> --step $lower merged|synchronized|adapted; adapted with its notes under \"### Step $lower\" of the guide); then the gate (bash scripts/aiwp-cmds.sh gate ${rel#.work/clones/} --test \"<the build and the tests bash scripts/execute-before-commit.sh $rel <its branch> origin/$lower names>\"), gate --merge (no review: a way down has none), and bugfix down $FIX_WORK again"
    return 1
  fi
  [ "$action" != tag ] || note="${note:+$note; }$lower becomes $vtag"
  [ "$action" != title ] || note="${note:+$note; }the version being built on $lower becomes $vlabel"
  git -C "$clone" commit -q -m "chore(release): take $tag down to $lower" \
    -m "Merges $upper at ${carried:0:12} into $lower: the way down of $FIX_BRANCH.${note:+ By its migration record and version, $note.}" \
    -m "[#automatic-agent-commit]" ||
    die 1 "the merge commit of the way down could not be made in $rel (above): tell the human"
  echo "way down: merged ${carried:0:12} of $upper into $rel"
  down_outcomes "$lower" "$mode"
}

# The next step of the way down of one repo (down): opens its clone and merges, or says what the session does next.
# Adds 1 to DOWN_LEFT when a step is left.
down_repo() {
  local path="$1" src v tag step upper lower carried branch dwork clone out args mode=code carries vfile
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
  carries="$(down_carries "$upper" "$tag")"
  vfile="$(tag_down_file "$root" "$src" "$branch")"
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
    echo "next: adapt each file, git add, git commit in the clone (the analysis package of the step: bash scripts/aiwp-cmds.sh bugfix analyze $FIX_WORK); then the gate, gate --merge (no review: a way down has none), and bugfix down $FIX_WORK again"
    DOWN_CONFLICT=1
    return 0
  fi
  if ! git -C "$clone" merge-base --is-ancestor "$carried" HEAD; then
    down_merge "$clone" "$carried" "$upper" "$lower" "$tag" "$mode" "$src" "$carries" "$vfile" || return 0
  fi
  # A step made by an earlier flow (no version file): what it carries, so its merge leaves the descent tag.
  [ -f "$vfile" ] || printf '%s\t-\t-\t-\t-\n' "${carries:--}" >"$vfile" ||
    echo "attention: could not write ${vfile#"$root"/}: the gate's merge of the step leaves no tag"
  echo "next: the way down of $tag into $lower is in ${clone#"$root"/} ($branch): bash scripts/aiwp-cmds.sh gate $dwork/${clone##*/} --test \"<the build and the tests bash scripts/execute-before-commit.sh ${clone#"$root"/} $branch origin/$lower names>\", with no review (a way down has none), bash scripts/aiwp-cmds.sh gate --merge $dwork/${clone##*/} <sha> (under the same /bugfix --merge), then bash scripts/aiwp-cmds.sh bugfix down $FIX_WORK"
}

# The closing check of the whole fix of one repo: the tag on the published commit, that commit on every branch of the
# chain (or, below a step merged by squash, the commit its descent tag names: down_held), no way down pending, the fix branch
# gone. Prints the pending items; fails when any.
down_close_repo() {
  local path="$1" src v tag out upper lower low held check carried rc=0 tags=() fixtag
  src="$(repo_src "$path")"
  flow_log_open "$root" "$src" "$FIX_BRANCH" || true
  v="$(log_value published sha "destination=$FIX_TARGET")"
  tag="$(log_value published tag "sha=$v")"
  # No tag: a way down the adoption recorded, on a commit no version tag names (scripts/lib/flow-adopt.sh).
  case "$tag" in "" | -) ;; *) tags=(--tag "$tag=$v") ;; esac
  out="$(flow_close_check "$src" "$FIX_TARGET" "$v" --branch "$FIX_BRANCH" ${tags[@]+"${tags[@]}"} --down)" || rc=1
  carried="$v"
  fixtag="$tag"
  while read -r upper lower; do
    check="$v"
    low="$(flow_permanent_sha "$src" "$lower" 2>/dev/null)" || low=""
    if [ -n "$low" ]; then
      if ! git -C "$src" merge-base --is-ancestor "$v" "$low" 2>/dev/null &&
        held="$(down_held "$src" "$carried" "$lower" "$low" "$(down_carries "$upper" "$fixtag")")"; then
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

# Records, in each way-down clone of a repo whose branch its base does not hold by ancestry, the commit of the base that
# holds its step by the descent tag of the version it carries (down_held: the squash of the step's pull request, or a
# way down regularized; never by content): aiwp.held, which close's check (aiwp-cmds.sh close_losses) reads as that
# branch in its base. Called once the closing check of the fix passed, so every step is done.
down_mark_held() {
  local path="$1" src v fixtag carried upper lower low clone branch tip held
  src="$(repo_src "$path")"
  flow_log_open "$root" "$src" "$FIX_BRANCH" || return 0
  v="$(log_value published sha "destination=$FIX_TARGET")"
  [ -n "$v" ] || return 0
  fixtag="$(log_value published tag "sha=$v")"
  carried="$v"
  while read -r upper lower; do
    low="$(flow_permanent_sha "$src" "$lower" 2>/dev/null)" || low=""
    [ -n "$low" ] || continue
    clone="$(down_clone "$src" "$(down_branch "$upper" "$carried")" "$FIX_WORK-to-$lower")"
    if [ -n "$clone" ]; then
      branch="$(git -C "$clone" config --get aiwp.branch)"
      tip="$(git -C "$clone" rev-parse -q --verify "refs/heads/$branch" 2>/dev/null)" || tip=""
      if [ -n "$tip" ] && ! git -C "$src" merge-base --is-ancestor "$tip" "$lower" 2>/dev/null &&
        held="$(down_held "$src" "$carried" "$lower" "$low" "$(down_carries "$upper" "$fixtag")")"; then
        git -C "$clone" config aiwp.held "$held" ||
          echo "attention: could not record aiwp.held in ${clone#"$root"/}: its close names its branch"
      fi
    fi
    carried="$(down_next_sha "$src" "$(down_branch "$upper" "$carried")" "$carried")"
  done < <(down_chain)
}

# The close of the works of a fix (BR-16 of bugfix-flow), read only but for aiwp.held (down_mark_held): the fix's
# work and each way-down work (<work>-to-<lower>) still in .work/clones/, through close's own check (aiwp-cmds.sh _close-check: nothing
# uncommitted, nothing off the remote, each branch in its base, no foreign file), all or none. Passed: one
# "close: <work>" line each, for the session to run the footer and then close <work> of each; else close's lines of
# what each would lose, and fails: nothing is closed in any of them.
down_close_works() {
  local works=() lower out rc=0 path
  for path in "${FIX_PATHS[@]}"; do down_mark_held "$path"; done
  [ ! -d "$root/.work/clones/$FIX_WORK" ] || works+=("$FIX_WORK")
  while read -r _ lower; do
    [ ! -d "$root/.work/clones/$FIX_WORK-to-$lower" ] || works+=("$FIX_WORK-to-$lower")
  done < <(down_chain)
  [ "${#works[@]}" -gt 0 ] || return 0
  out="$(bash "$root/scripts/aiwp-cmds.sh" _close-check "${works[@]}" 2>&1)" || rc=$?
  [ -z "$out" ] || printf '%s\n' "$out"
  return "$rc"
}

# The way down of the fix read by fix_read: the next step of each repo, then, with none left, the closing check of
# the fix, the check of the close of its works (down_close_works) and the order spent.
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
  down_close_works ||
    die 1 "the fix stands (published and taken down), but closing its works would lose what is above: nothing is closed in any of them; commit or push it there (or settle it), then bugfix down $FIX_WORK again lists the works to close"
  echo "fix done: $FIX_BRANCH on ${FIX_PATHS[*]}"
  flow_order_note fixed "$FIX_WORK"
}

# bugfix down <work> (bugfix_usage).
cmd_bugfix_down() {
  local path
  [ $# -eq 1 ] || die 2 "usage: bugfix down <work>"
  [ -f "$root/.work/merges/.fixes/$1" ] ||
    die 1 "no fix of $1 published: bash scripts/aiwp-cmds.sh bugfix publish $1 first"
  fix_read "$1"
  flow_order_require "$root" bugfix merge "$FIX_WORK"
  trap cleanup EXIT
  SCRATCH="$(mktemp -d "${TMPDIR:-/tmp}/aiwp-flow.XXXXXX")"
  # The branches and tags of each repo first: the version a step makes reads the tags of the branch below.
  for path in "${FIX_PATHS[@]}"; do fetch_repo "$(repo_src "$path")"; done
  fix_down
}

# bugfix analyze <work> (bugfix_usage): read only but for the package it writes. Per repo of the published fix, the
# package of its next way-down step (flow-bugfix.py package: the carried commit against the tip of the branch below) in
# .work/way-down/<work>/<repo key>/<lower>/, made anew; a repo whose way down is done, or not published yet, is said.
cmd_bugfix_analyze() {
  local path src v step upper lower carried low dir lines
  [ $# -eq 1 ] || die 2 "usage: bugfix analyze <work>"
  [ -f "$root/.work/merges/.fixes/$1" ] ||
    die 1 "no fix of $1 published: nothing goes down yet (bash scripts/aiwp-cmds.sh bugfix publish $1 first)"
  fix_read "$1"
  for path in "${FIX_PATHS[@]}"; do
    src="$(repo_src "$path")"
    fetch_repo "$src"
    flow_log_open "$root" "$src" "$FIX_BRANCH" || true
    v="$(log_value published sha "destination=$FIX_TARGET")"
    if [ -z "$v" ]; then
      echo "$path: not published yet: no way down to analyze"
      continue
    fi
    step="$(down_pending_step "$src" "$v")"
    if [ -z "$step" ]; then
      echo "$path: way down done: nothing to analyze"
      continue
    fi
    read -r upper lower carried <<<"$step"
    low="$(flow_permanent_sha "$src" "$lower")" || die 1 "could not read $lower of the remote of $path"
    dir="$root/.work/way-down/$FIX_WORK/$(flow_repo_key "$root" "$src")/$lower"
    rm -rf "$dir"
    lines="$(flow_py flow-bugfix.py package --repo "$src" --upper "$carried" --lower "$low" --out "$dir")" ||
      die 1 "$path: the package of the way down into $lower could not be written (above)"
    echo "$path: the way down $upper -> $lower, ${carried:0:12} into ${low:0:12}: ${dir#"$root"/}/"
    printf '%s\n' "$lines" | awk -F '\t' -v r="$root/" '$1 == "file" { p = $2; if (index(p, r) == 1) p = substr(p, length(r) + 1); print "  " p }'
  done
}

# bugfix regularize <repo> <upper> <lower> (bugfix_usage): under the person's /bugfix. A way down made outside the
# flow (a squash of <upper> into <lower> by hand) keeps the warning until here: when merging <upper> into <lower> would
# change nothing of <lower>'s tree (git merge-tree, no conflict, the tree of <lower>), the descent tag of the last
# version of <upper> (python3 -I scripts/git-flow.py way-down names it) is made on the tip of <lower> and pushed; else
# refused, nothing moved. Done already (BR-8): said, nothing moved.
cmd_bugfix_regularize() {
  local path src up low out descent version tree changed obj remote
  [ $# -eq 3 ] || die 2 "usage: bugfix regularize <repo> <upper> <lower>"
  flow_down_pairs | grep -qx -- "$2 $3" ||
    die 2 "<upper> <lower> is a step of the way down of the table ($(flow_down_pairs | tr '\n' ',' | sed 's/,$//; s/,/, /g; s/ \([a-z]\)/ -> \1/g')), not $2 -> $3"
  path="$(repo_key "$1")"
  src="$(repo_src "$path")"
  flow_order_require "$root" bugfix any
  trap cleanup EXIT
  SCRATCH="$(mktemp -d "${TMPDIR:-/tmp}/aiwp-flow.XXXXXX")"
  flow_lock "$root" "$src" "bugfix regularize $2 $3" "regularize-$2-$3" || exit 1
  LOCKS+=("$FLOW_LOCK")
  FLOW_LOCK=""
  fetch_repo "$src"
  up="$(flow_permanent_sha "$src" "$2")" || die 1 "could not read $2 of the remote of $path; nothing moved"
  low="$(flow_permanent_sha "$src" "$3")" || die 1 "could not read $3 of the remote of $path; nothing moved"
  [ -n "$up" ] && [ -n "$low" ] || die 1 "$path has no $2 or no $3: no way down to regularize; nothing moved"
  remote="$(down_remote "$src")"
  if out="$(flow_cli way-down --repo "$src" --remote "$remote" "$2" "$3")"; then
    flow_local_destination "$src" "$3" "$low" || true
    echo "regularized already: $path: ${out#done: }; nothing moved"
    return 0
  fi
  case "$out" in
    *" there is no "*) descent="${out##* there is no }" descent="${descent%% *}" ;;
    *) die 1 "$path: $2 has no version to take down to $3 (${out#pending: }): nothing to regularize; nothing moved" ;;
  esac
  version="$(flow_cli descent --parse "$descent" 2>/dev/null)" ||
    die 1 "$path: could not tell the descent tag of $2 (${out#pending: }); nothing moved"
  # The content: the changes of <upper> are in <lower> already when the merge would leave <lower>'s tree as it is.
  tree="$(git -C "$src" merge-tree --write-tree "$low" "$up" 2>/dev/null | head -n 1)" || tree=""
  if [ "$tree" != "$(git -C "$src" rev-parse "$low^{tree}")" ]; then
    changed="$(git -C "$src" diff --name-only "$low" "$tree" 2>/dev/null | head -n 10 | tr '\n' ' ')"
    die 1 "refused: $path: $3 does not hold the changes of $2: merging $2 into $3 would change ${changed:-it (a conflict)}; take it down by the flow (bugfix down) instead; nothing moved"
  fi
  tag_check "$src" "$descent" "$low" "nothing moved" || exit 1
  if [ -n "$TAG_REMOTE" ]; then
    obj="$TAG_REMOTE"
  elif git -C "$src" rev-parse -q --verify "refs/tags/$descent" >/dev/null; then
    obj="$(git -C "$src" rev-parse "refs/tags/$descent")"
  else
    obj="$(tag_object "$src" "$descent" "$low" "$descent: the way down of $version into $3, regularized (made outside the flow; its changes already in $3)")" || die 1 "the tag object of $descent could not be made in $path; nothing moved"
  fi
  if [ -n "$remote" ] && [ -z "$TAG_REMOTE" ]; then
    push_refs "$src" "$obj:refs/tags/$descent" || die 1 "the remote of $path refused $descent (above); nothing moved"
  fi
  git -C "$src" rev-parse -q --verify "refs/tags/$descent" >/dev/null ||
    git -C "$src" update-ref "refs/tags/$descent" "$obj" "" ||
    echo "attention: $descent is on the remote, but the local tag of $path could not be made: git -C $path fetch --tags origin"
  # The local branch below follows the remote's, which took the way down by hand (a fast-forward, or an attention:).
  flow_local_destination "$src" "$3" "$low" || true
  echo "regularized: $path: $descent on $3 at ${low:0:12}: the way down $2 -> $3 is done"
}
