# shellcheck shell=bash disable=SC2154  # root: a global of scripts/aiwp-flow.sh
# The production of the git flow (/promote main): the homologated candidate of qa (its newest rc tag) of each repo
# goes to main with its final version and tag, on the commit the proof judged. Sourced by scripts/aiwp-flow.sh, whose
# helpers and state it uses ($root, SCRATCH, WORKTREE, die, flow_py, repo_src, worktree_add, worktree_run,
# remove_worktree, tree_with, push_refs, test_of); the decisions come from scripts/flow-production.py, the tags from
# scripts/lib/flow-tag.sh, the cycle close after it from scripts/lib/flow-cycle.sh.
#
# A version commit made and not pushed yet is logged ("version done tag=<tag> base=<candidate> main=<main> sha=<it>")
# and taken again by a run that resumes, so no version is made twice. Evidence ("proved done key=<k> result=passed
# run=<run> ...", "documents done ...") is reused only by a run of the same promotion with the same key (evidence_key);
# a finished production logs "production done run=<run>" in the log of each repo of its plan, which ends its cycle:
# no evidence before it is ever read again.

LOCKS_GIVEN=()
DATE=""
DOCS_FAILED=()
UNTESTED=()
# This run of the promotion, named in the evidence it logs and in a reuse of it.
RUN_ID=""
# The route of a finding of the production (rules/skills/promote/SKILL.md "What a promotion finds").
AGAIN_MAIN="fix it by /bugfix qa (a new candidate of qa), then /promote main again, on that candidate"

# Prints the --lock command of a repo (projects/<path>), or fails when none was given.
lock_of() {
  local path="$1" spec
  for spec in ${LOCKS_GIVEN[@]+"${LOCKS_GIVEN[@]}"}; do
    [ "$(repo_key "${spec%%=*}")" = "$path" ] || continue
    printf '%s\n' "${spec#*=}"
    return 0
  done
  return 1
}

# production_proof <src> <path> <sha> <command>
# The production proof of a repository (BR-20, E-3 of git-flow): its full suite, the command the person gives through
# /promote main, on the exact commit main gets, in a temporary worktree of it. The one entry a later proof (the release
# proof by dependency of test-the-difference) replaces. Returns the suite's status and never stops the others.
production_proof() {
  worktree_run "$@"
}

# The sha of the last line of the log for a step, done, holding every key=value given, or nothing.
logged_sha() {
  local step="$1"
  shift
  [ -n "$FLOW_LOG" ] && [ -f "$FLOW_LOG" ] || return 0
  awk -F '\t' -v step="$step" -v want="$*" '
    $2 == step && $3 == "done" {
      n = split(want, kv, " "); ok = 1
      for (i = 1; i <= n; i++) if (!index(" " $4 " ", " " kv[i] " ")) ok = 0
      if (ok && match(" " $4 " ", / sha=[0-9a-f]+ /)) sha = substr(" " $4 " ", RSTART + 5, RLENGTH - 6)
    }
    END { if (sha != "") print sha }' "$FLOW_LOG"
}

# Regenerates the lockfiles of a commit: the --lock command of the repo runs in a temporary worktree of a commit of
# <tree> on <base>; only those lockfiles may change, and none may still hold a candidate made final. Prints the new
# tree.
regenerate_locks() {
  local src="$1" path="$2" tree="$3" base="$4" maps="$5" command dir tmp f changed rc=0 args=()
  shift 5
  command="$(lock_of "$path")" || {
    echo "error: $path has lockfiles to regenerate ($*): --lock $path=<command>; nothing moved" >&2
    return 1
  }
  tmp="$(git -C "$src" commit-tree "$tree" -p "$base" -m "lockfiles")" || return 1
  worktree_add "$src" "$tmp" || return 1
  dir="${WORKTREE#*|}"
  echo "lockfiles: $path: $command" >&2
  # Below a shell of its own, which waits for it, so the command is never a child of this script: the git facade
  # takes only the flow's own processes for the flow (scripts/guard_flow.py flow_owned).
  # shellcheck disable=SC2016  # the inner shell expands its own argument
  (cd "$dir" && bash -c 'bash -c "$1"; exit $?' flow-command "$command" </dev/null) >&2 || rc=$?
  if [ "$rc" != 0 ]; then
    remove_worktree
    echo "error: the lockfile command of $path failed (exit $rc); nothing moved" >&2
    return 1
  fi
  changed="$(git -C "$dir" diff --name-only)"
  for f in $changed; do
    case " $* " in *" $f "*) ;; *)
      remove_worktree
      echo "error: the lockfile command of $path changed $f, which is no lockfile to regenerate; nothing moved" >&2
      return 1
      ;;
    esac
  done
  [ "$maps" = - ] || args=(--map "$maps")
  if ! flow_py flow-production.py lockcheck --root "$root" --dir "$dir" "${args[@]}" "$@" >&2; then
    remove_worktree
    echo "error: a lockfile of $path cannot be updated by its command (above); nothing moved" >&2
    return 1
  fi
  git -C "$dir" add -u -- "$@" && git -C "$dir" write-tree
  rc=$?
  remove_worktree
  return "$rc"
}

# flow_commit <src> <path> <rev> <mode> <version> <published|-> <maps|-> <message> <parent>...
# Prints the sha of a commit whose tree is <rev>'s with the files flow-production.py files gives (final: the version
# commit of main; close: the cycle close of qa or developer), its lockfiles regenerated (regenerate_locks), on the
# parents given. The checkout is never touched.
flow_commit() {
  local src="$1" path="$2" rev="$3" mode="$4" version="$5" published="$6" maps="$7" message="$8" dir list kind \
    file tree parents=() files=() locks=() args p
  shift 8
  dir="$SCRATCH/files"
  rm -rf "$dir"
  mkdir -p "$dir"
  args=(files --root "$root" --repo "$src" --rev "$rev" --mode "$mode" --version "$version" --date "$DATE" --out "$dir")
  [ "$published" = - ] || args+=(--published "$published")
  [ "$maps" = - ] || args+=(--map "$maps")
  list="$(flow_py flow-production.py "${args[@]}")" || return 1
  while IFS=$'\t' read -r kind file; do
    case "$kind" in
      file) files+=("$file") ;;
      lock) locks+=("$file") ;;
    esac
  done <<<"$list"
  tree="$(tree_with "$src" "$rev" "$dir" ${files[@]+"${files[@]}"})" || return 1
  if [ "${#locks[@]}" -gt 0 ]; then
    tree="$(regenerate_locks "$src" "$path" "$tree" "$rev" "$maps" "${locks[@]}")" || return 1
  fi
  for p in "$@"; do parents+=(-p "$p"); done
  git -C "$src" commit-tree "$tree" "${parents[@]}" -m "$message" -m "[#automatic-agent-commit]"
}

# The version commit of a repo to promote (promote: on its candidate; join: on a commit with the candidate's tree
# whose parents are main and the candidate, BR-31). One logged by a run that stopped is taken again. Prints its sha.
production_commit() {
  local src="$1" path="$2" action="$3" tag="$4" label="$5" rc_sha="$6" main="$7" maps="$8" rc="$9" sha parent
  sha="$(logged_sha version "tag=$tag" "base=$rc_sha" "main=$main")"
  if [ -n "$sha" ] && git -C "$src" cat-file -e "$sha^{commit}" 2>/dev/null; then
    echo "version: $path: $tag, commit ${sha:0:12} made before this run (its log)" >&2
    printf '%s\n' "$sha"
    return 0
  fi
  parent="$rc_sha"
  if [ "$action" = join ]; then
    parent="$(git -C "$src" commit-tree "$rc_sha^{tree}" -p "$main" -p "$rc_sha" -m "chore(release): join main to $rc" \
      -m "The first production of a main that holds commits never homologated: this commit has the tree of $rc, so main holds exactly the homologated code; those commits stay on developer." \
      -m "[#automatic-agent-commit]")" || return 1
    [ "$(git -C "$src" rev-parse "$parent^{tree}")" = "$(git -C "$src" rev-parse "$rc_sha^{tree}")" ] || return 1
    echo "first production: $path: main ${main:0:12} joined to $rc by ${parent:0:12}, its tree equal to $rc's ($(git -C "$src" rev-parse --short "$rc_sha^{tree}"))" >&2
  fi
  sha="$(flow_commit "$src" "$path" "$rc_sha" final "$label" - "$maps" "chore(release): $tag" "$parent")" || return 1
  flow_log version "done" "tag=$tag base=$rc_sha main=$main sha=$sha" || true
  echo "version: $path: $tag, commit ${sha:0:12} on $rc (${rc_sha:0:12})" >&2
  printf '%s\n' "$sha"
}

# Moves main of one repo to the commit and tags it: one atomic push of main and the annotated tag, all or none (a
# remote with no atomic push: one at a time, main first, push_refs); that push refused (a protected main): nothing
# published, the version commit pushed to promote-main/<tag> and a pull request of it into main
# (scripts/lib/flow-pr.sh), nothing tagged: the same /promote main again tags main once it holds that tree, and deletes
# the branch. Then the local main and tag follow.
publish_main() {
  local src="$1" path="$2" tag="$3" sha="$4" tagobj spec=- branch rc=0
  tag_check "$src" "$tag" "$sha" "nothing moved" || exit 1
  if git -C "$src" rev-parse -q --verify "refs/tags/$tag" >/dev/null; then
    tagobj="$(git -C "$src" rev-parse "refs/tags/$tag")"
  else
    tagobj="$(tag_object "$src" "$tag" "$sha")" || die 1 "the tag object of $tag could not be made in $path; nothing moved"
  fi
  if flow_has_remote "$src"; then
    branch="$(flow_pr_branch promote-main "$tag")"
    [ -n "$TAG_REMOTE" ] || spec="$tagobj:refs/tags/$tag"
    flow_push_or_pr "$src" main "$sha" "$spec" "$branch" "Release $tag" \
      "The production of $tag (${sha:0:12}), proven by /promote main, opened because the remote refused the direct push of main. The tag goes on main after the merge, on this tree." || rc=$?
    case "$rc" in
      0) ;;
      1) die 1 "the remote of $path refused main, and the branch of its pull request too (above); nothing is tagged: tell the human" ;;
      2) die 1 "the remote of $path refused main; $branch is pushed, but the pull request could not be opened: open it on the git server ($branch -> main); nothing is tagged" ;;
      3)
        echo "pull request: $FLOW_PR_URL"
        die 1 "the remote of $path refused the push of main (a protected main): pull request $FLOW_PR_URL opened from $branch; nothing is tagged. Once the person merges it, the same /promote main again tags main (on that tree) and closes the cycle"
        ;;
      5) die 1 "$path: the pull request of $tag ($branch -> main) waits for its merge (above); nothing is tagged" ;;
      6) die 1 "the remote of $path takes no atomic push, and the push one ref at a time stopped halfway (above: what is on the remote already); tell the human: /promote main again pushes the rest" ;;
      *) die 1 "the remote of $path refused the tag $tag (above) with main at ${sha:0:12}: nothing is tagged; tell the human; the same /promote main again tags it" ;;
    esac
  else
    flow_local_destination "$src" main "$sha" >&2 || die 1 "main of $path could not move (above); nothing moved"
  fi
  flow_log pushed "done" "tag=$tag sha=$sha" || true
  flow_local_destination "$src" main "$sha" || true
  git -C "$src" rev-parse -q --verify "refs/tags/$tag" >/dev/null ||
    git -C "$src" update-ref "refs/tags/$tag" "$tagobj" "" ||
    echo "attention: $tag is on the remote, but the local tag of $path could not be made: git -C $path fetch --tags origin"
  flow_log tagged "done" "tag=$tag sha=$sha" || true
  echo "in production: $path: main at ${sha:0:12}, tagged $tag"
  # The branch of a pull request this production opened leaves the remote once main holds it (BR-26).
  flow_has_remote "$src" && flow_pr_leave "$src" "$(flow_pr_branch promote-main "$tag")" main || true
}

# The commit the proof of a row judges (row <i> of the plan): a repo promoted, its version commit; a tag left, the
# commit of main; else main.
proof_target() { # action, sha, main, i
  case "$1" in
    promote | join) printf '%s\n' "${PRODUCED[$4]}" ;;
    tag) printf '%s\n' "$2" ;;
    *) printf '%s\n' "$3" ;;
  esac
}

# The composition of this production: one line "<repo>=<tree>" per repo of the plan, the tree of the commit its proof
# judges. Evidence holds for one composition only, so a dependency that changes invalidates the evidence of every repo
# proven with it, even when their own trees did not change (W-14).
composition() {
  local rows="$1" path action sha main i=0 target
  while IFS=$'\t' read -r path _ _ action _ _ sha _ main _ <&3; do
    i=$((i + 1))
    target="$(proof_target "$action" "$sha" "$main" "$i")"
    [ -n "$target" ] && [ "$target" != - ] || continue
    printf '%s=%s\n' "$path" "$(git -C "$(repo_src "$path")" rev-parse "$target^{tree}" 2>/dev/null)"
  done 3<<<"$rows"
}

# The key of a piece of evidence: a hash of the repo, what ran on it (the command, or the document proof and its
# start) and the composition.
evidence_key() { # path, what, composition
  printf '%s\n%s\n%s\n' "$1" "$2" "$3" | git hash-object --stdin
}

# Prints the run of this promotion that logged passed evidence of a step under a key in FLOW_LOG, or nothing. Only the
# current production cycle counts: a line "production done", which a finished production writes, forgets everything
# before it. A failed record of the key after a passed one forgets it too; an untested repo is never logged.
evidence_run() { # step, key
  [ -n "$FLOW_LOG" ] && [ -f "$FLOW_LOG" ] || return 0
  awk -F '\t' -v step="$1" -v key="key=$2" '
    $2 == "production" && $3 == "done" { run = ""; next }
    $2 == step && index(" " $4 " ", " " key " ") {
      run = ""
      f = " " $4 " "
      if ($3 == "done" && index(f, " result=passed ") && match(f, / run=[^ ]+ /)) run = substr(f, RSTART + 5, RLENGTH - 6)
    }
    END { if (run != "") print run }' "$FLOW_LOG"
}

# The document proof of each repo promoted (BR-5 of git-flow part 2): the documents the production takes to main (the
# *.md files that differ from main to the version commit, scripts/flow-docs.py list), each in its place and with no
# reference from it or to it broken (scripts/flow-docs.py check), and each to its standard (scripts/validate.sh --only
# markdown --verbose on those files, in a temporary worktree of the version commit, so a markdownlint config of the
# repo applies; a failure judged by scripts/flow-docs.py standard on the whole output, every finding). A finding blocks only when this promotion introduced it; the
# pre-existing ones are printed. Every repo is proven; one line per repo and per finding. Sets DOCS_FAILED, the repos
# with a finding. A proof an earlier run of this promotion passed, with the same key, is reused and said.
prove_documents() {
  local rows="$1" composed="$2" path action main i=0 target src out list rel rc lrc args key run
  DOCS_FAILED=()
  while IFS=$'\t' read -r path _ _ action _ _ _ _ main _ <&3; do
    i=$((i + 1))
    case "$action" in promote | join) ;; *) continue ;; esac
    target="${PRODUCED[i]}"
    src="$(repo_src "$path")"
    flow_log_open "$root" "$src" "$LOG_NAME" || die 1 "could not open the log of $path"
    key="$(evidence_key "$path" "documents from=$main" "$composed")"
    run="$(evidence_run documents "$key")"
    if [ -n "$run" ]; then
      echo "documents: $path at ${target:0:12}: passed, reused from run $run of this promotion (the same documents, start and composition)"
      continue
    fi
    args=(--repo "$src" --to "$target")
    [ "$main" = - ] || args+=(--from "$main")
    rc=0
    echo "documents: $path at ${target:0:12}: their place and references, scripts/flow-docs.py check"
    out="$(flow_py flow-docs.py check "${args[@]}" 2>&1)" || rc=$?
    printf '%s\n' "$out" | grep -v '^document: ' | sed 's/^/  /'
    list="$(flow_py flow-docs.py list "${args[@]}")" || rc=1
    if [ -n "$list" ]; then
      worktree_add "$src" "$target" || die 1 "the worktree of $path for the standard of its documents could not be made; nothing moved"
      rel="${WORKTREE#*|}"
      rel="${rel#"$root"/}"
      printf '%s\n' "$list" | awk -v at="$rel/" '{ print at $0 }' >"$SCRATCH/documents.list"
      echo "documents: $path: their standard, scripts/validate.sh --only markdown on $(grep -c . <<<"$list") file(s) (the repo's own markdownlint config when it has one)"
      lrc=0
      bash "$root/scripts/validate.sh" --path "$rel" --only markdown --files "$SCRATCH/documents.list" --verbose >"$SCRATCH/documents.lint" 2>&1 || lrc=$?
      if [ "$lrc" = 0 ]; then
        echo "  standard: passed"
      else
        out="$(flow_py flow-docs.py standard "${args[@]}" --at "$rel" --output "$SCRATCH/documents.lint" 2>&1)" || rc=1
        printf '%s\n' "$out" | sed 's/^/  /'
      fi
      remove_worktree
    fi
    if [ "$rc" = 0 ]; then
      echo "documents: $path at ${target:0:12}: passed"
      flow_log documents "done" "key=$key result=passed run=$RUN_ID sha=$target" || true
    else
      echo "documents: $path at ${target:0:12}: FAILED (above)"
      flow_log documents "failed" "key=$key result=failed run=$RUN_ID sha=$target" || true
      DOCS_FAILED+=("$path")
    fi
  done 3<<<"$rows"
}

# Runs the proof of each repo it is due to (the plan's proof column): every suite runs, a failing one does not stop
# the others, the results are consolidated, passed, failed and untested apart; then the document proof of each repo
# promoted (prove_documents); nothing moves while a suite or a document fails. Evidence is reused only from an earlier
# run of this same promotion (its resumption) with the same key: the repo, its command and the composition (W-14); a
# reuse is said with its run. An --untested repo is never logged and never counted passed (W-15). Sets UNTESTED.
prove_all() {
  local rows="$1" path action sha main proof i=0 target tree command rc key run passed=0 reused=0 failed=() composed
  local -a results=()
  UNTESTED=()
  composed="$(composition "$rows")"
  while IFS=$'\t' read -r path _ _ action _ _ sha _ main proof _ <&3; do
    i=$((i + 1))
    [ "$proof" = yes ] || continue
    target="$(proof_target "$action" "$sha" "$main" "$i")"
    src="$(repo_src "$path")"
    flow_log_open "$root" "$src" "$LOG_NAME" || die 1 "could not open the log of $path"
    tree="$(git -C "$src" rev-parse "$target^{tree}")"
    if ! command="$(test_of "$path")"; then
      results+=("proof: $path at ${target:0:12}: untested, not run (--untested: the repo has no suite)")
      UNTESTED+=("$path")
      continue
    fi
    key="$(evidence_key "$path" "suite $command" "$composed")"
    run="$(evidence_run proved "$key")"
    if [ -n "$run" ]; then
      results+=("proof: $path at ${target:0:12}: passed, reused from run $run of this promotion (the same code, dependencies, command and composition)")
      passed=$((passed + 1))
      reused=$((reused + 1))
      continue
    fi
    echo "proof: $path at ${target:0:12}: $command"
    rc=0
    production_proof "$src" "$path" "$target" "$command" || rc=$?
    if [ "$rc" = 0 ]; then
      results+=("proof: $path at ${target:0:12}: passed")
      passed=$((passed + 1))
      flow_log proved "done" "key=$key result=passed run=$RUN_ID tree=$tree sha=$target" || true
    else
      results+=("proof: $path at ${target:0:12}: FAILED (exit $rc)")
      failed+=("$path")
      flow_log proved "failed" "key=$key result=failed run=$RUN_ID tree=$tree sha=$target" || true
    fi
  done 3<<<"$rows"
  printf '%s\n' ${results[@]+"${results[@]}"}
  local not_run=""
  [ "${#UNTESTED[@]}" -eq 0 ] || not_run=" (not run: ${UNTESTED[*]})"
  echo "proof: ${passed} passed, ${#failed[@]} failed, ${#UNTESTED[@]} untested$not_run"
  [ "$reused" = 0 ] || echo "proof: $reused of them reused from an earlier run of this promotion (above)"
  prove_documents "$rows" "$composed"
  local why=""
  [ "${#failed[@]}" -eq 0 ] || why="the full suites of ${failed[*]} failed"
  [ "${#DOCS_FAILED[@]}" -eq 0 ] || why="${why:+$why; }the documents of ${DOCS_FAILED[*]} have findings"
  [ -z "$why" ] || die 1 "$why (above); nothing moved on main and nothing is tagged: $AGAIN_MAIN"
}

# promote main <project>...: the production (scripts/aiwp-flow.sh --help).
cmd_main() {
  local projects=() pins=() untested=" " plan_args rows lines path project action tag label sha rc main proof maps
  local lock why src missing=() i entry
  TESTS=()
  LOCKS_GIVEN=()
  TAGGED=()
  while [ $# -gt 0 ]; do
    case "$1" in
      --test | --lock | --rc)
        [ $# -ge 2 ] && [[ "$2" == ?*=?* ]] || die 2 "$1 needs <repo>=<value>"
        case "$1" in --test) TESTS+=("$2") ;; --lock) LOCKS_GIVEN+=("$2") ;; *) pins+=(--rc "$2") ;; esac
        shift
        ;;
      --untested)
        [ $# -ge 2 ] || die 2 "--untested needs a repo"
        untested+="$(repo_key "$2") "
        shift
        ;;
      --major) die 2 "promote main takes no --major: the version of production is the one homologated in qa" ;;
      -*) die 2 "unknown option: $1" ;;
      *) projects+=("$1") ;;
    esac
    shift
  done
  [ "${#projects[@]}" -gt 0 ] || die 2 "usage: promote main <project>... (bash scripts/aiwp-cmds.sh promote main --plan lists them)"
  require_promote_order main
  trap cleanup EXIT
  SCRATCH="$(mktemp -d "${TMPDIR:-/tmp}/aiwp-flow.XXXXXX")"
  RUN_ID="$(date -u +%Y%m%dT%H%M%SZ)-$$"
  UNTESTED=()
  lines="$(flow_py flow-promote.py repos "${projects[@]}")" || exit 1
  # 1. The lock of each repo, its branches and tags, then the plan.
  while IFS= read -r path; do
    [ -n "$path" ] || continue
    flow_lock "$root" "$(repo_src "$path")" "promote main" "$LOG_NAME" || exit 1
    LOCKS+=("$FLOW_LOCK")
    FLOW_LOCK=""
  done <<<"$lines"
  while IFS= read -r path; do
    [ -n "$path" ] && fetch_repo "$(repo_src "$path")"
  done <<<"$lines"
  DATE="$(date -u +%Y-%m-%d)"
  plan_args=(plan --tsv --date "$DATE" ${pins[@]+"${pins[@]}"})
  rows="$(flow_py flow-production.py "${plan_args[@]}" "${projects[@]}")" ||
    die 1 "the promotion stops before anything changes (above); settle it and run /promote main again"
  # 2. The lockfile commands, then the version commits (local only).
  while IFS=$'\t' read -r path _ _ action _ _ _ _ _ _ _ lock _ <&3; do
    [ "$lock" = - ] || lock_of "$path" >/dev/null || missing+=("--lock $path=<command> ($lock)")
  done 3<<<"$rows"
  [ "${#missing[@]}" -eq 0 ] || die 2 "lockfiles to regenerate, by the command of each repo: ${missing[*]}; nothing changed"
  PRODUCED=()
  i=0
  while IFS=$'\t' read -r path project _ action tag label sha rc main proof maps lock why <&3; do
    i=$((i + 1))
    PRODUCED[i]="$sha"
    case "$action" in promote | join) ;; *) continue ;; esac
    src="$(repo_src "$path")"
    flow_log_open "$root" "$src" "$LOG_NAME" || die 1 "could not open the log of $path"
    PRODUCED[i]="$(production_commit "$src" "$path" "$action" "$tag" "$label" "$sha" "$main" "$maps" "$rc")" ||
      die 1 "the version commit of $tag could not be made in $path (above); nothing moved"
  done 3<<<"$rows"
  # 3. The proof: a suite per repo it is due to, every one before any push; each run names it again (--test, or
  # --untested), even when it resumes: evidence is keyed on the command (prove_all).
  while IFS=$'\t' read -r path _ _ _ _ _ _ _ _ proof _ <&3; do
    [ "$proof" = yes ] || continue
    test_of "$path" >/dev/null || [[ "$untested" == *" $path "* ]] || missing+=("$path")
  done 3<<<"$rows"
  [ "${#missing[@]}" -eq 0 ] || die 2 "the full suite of each repo the production changes or affects: --test <repo>=<command> (or --untested <repo> when it has none) for: ${missing[*]}; nothing changed"
  prove_all "$rows"
  # 4. Main and the tag of each repo, in order; then the cycle close of each (scripts/lib/flow-cycle.sh).
  REPORT=()
  i=0
  while IFS=$'\t' read -r path project _ action tag label sha rc main proof maps lock why <&3; do
    i=$((i + 1))
    src="$(repo_src "$path")"
    flow_log_open "$root" "$src" "$LOG_NAME" || die 1 "could not open the log of $path"
    case "$action" in
      promote | join | tag) publish_main "$src" "$path" "$tag" "${PRODUCED[i]}" ;;
      done) flow_local_destination "$src" main "$(flow_permanent_sha "$src" main)" || true ;;
    esac
    case "$action" in
      promote | join | tag | done) TAGGED+=("$project|$path|$tag") ;;
      reuse) REPORT+=("  $path: reused $tag at $sha ($why)") ;;
      skip) REPORT+=("  $path: left out ($why)") ;;
    esac
  done 3<<<"$rows"
  for entry in ${TAGGED[@]+"${TAGGED[@]}"}; do
    IFS='|' read -r project path tag <<<"$entry"
    maps="$(awk -F '\t' -v p="$path" '$1 == p { print $11 }' <<<"$rows")"
    label="$(awk -F '\t' -v p="$path" '$1 == p { print $6 }' <<<"$rows")"
    cycle_close "$(repo_src "$path")" "$path" "$tag" "$label" "$maps"
  done
  # 5. The requests whose code is now in main move to main in custom/ (index-json part 3, BR-3), the ones of a
  # promotion to qa that stopped before its move first (promote_requests of scripts/aiwp-flow.sh); when none moves to
  # qa, the push of the move to main takes what custom/ holds.
  promote_requests qa later
  promote_requests main
  # 6. The closing check of each repo, then the report.
  missing=()
  for entry in ${TAGGED[@]+"${TAGGED[@]}"}; do
    IFS='|' read -r project path tag <<<"$entry"
    cycle_check "$path" "$tag" || missing+=("$path")
  done
  [ "${#missing[@]}" -eq 0 ] || die 1 "the production stands, but the closing check found what is pending (above) in ${missing[*]}: settle it, and /promote main again goes on from where it stopped"
  echo "closing check: passed"
  # The end of this production cycle in the log of each repo of the plan: its evidence is never reused again.
  while IFS=$'\t' read -r path _ <&3; do
    flow_log_open "$root" "$(repo_src "$path")" "$LOG_NAME" && flow_log production "done" "run=$RUN_ID" || true
  done 3<<<"$rows"
  echo "promotion done"
  [ "${#UNTESTED[@]}" -eq 0 ] || echo "  untested, not run (--untested: no suite), never counted passed: ${UNTESTED[*]}"
  printf '%s\n' ${REPORT[@]+"${REPORT[@]}"}
  record_promoted main
}
