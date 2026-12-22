# shellcheck shell=bash disable=SC2154  # root, SCRATCH, TESTS, LOCKS: globals of scripts/aiwp-flow.sh
# The fixes of qa and main of the git flow (/bugfix): the publication of the fix clones of a work as a new candidate
# (qa) or a patch (main), with its tag, and then its way down (scripts/lib/flow-down.sh). Sourced by
# scripts/aiwp-flow.sh, whose helpers and state it uses (die, flow_py, repo_src, fetch_repo, run_tests, test_of,
# tree_with, push_refs, LOCKS, TESTS, SCRATCH); the versions and texts come from scripts/flow-bugfix.py, the tags from
# scripts/lib/flow-tag.sh, the person's order from scripts/lib/flow-order.sh. analyze and regularize live in
# scripts/lib/flow-down.sh.
#
# A fix is the clones of one work (.work/clones/<work>/), each on the same fix-qa/<slug> or fix-main/<slug> branch: one
# unit, published in dependency order. Its record, .work/merges/.fixes/<work> ("<projects/path><TAB><branch><TAB>
# <qa|main>" per repo, in order), outlives the clones; each step is a line of the log of its branch
# (.work/merges/<repo>/<branch>.log): version (tag, label, sha, base), tested, published (tag, sha, destination,
# before), recorded and deleted, so a run that stopped goes on and nothing is made twice.

FIX_WORK=""
FIX_BRANCH=""
FIX_TARGET=""
FIX_PATHS=()
FIX_CLONES=()

# Prints the reference of the fix commands.
bugfix_usage() {
  cat <<'USAGE'
Usage: scripts/aiwp-cmds.sh bugfix plan <work>
       scripts/aiwp-cmds.sh bugfix publish <work> [--test <repo>=<command>]... [--untested <repo>]...
       scripts/aiwp-cmds.sh bugfix down <work>
       scripts/aiwp-cmds.sh bugfix analyze <work>
       scripts/aiwp-cmds.sh bugfix regularize <repo> <upper> <lower>
       scripts/aiwp-cmds.sh bugfix migration <work> create|suggest|record|outcome|status|check|show|corrections [args]
       (these files: scripts/aiwp-flow.sh, scripts/lib/flow-bugfix.sh, scripts/lib/flow-down.sh)

The fix of qa (a homologation candidate) or of main (production). Under the person's /bugfix qa|main the session
opens the clones of one work on the same branch (bash scripts/aiwp-cmds.sh open <work> <repo>... --branch
fix-qa/<slug> or fix-main/<slug>: each starts from the last version of qa or main; a repository joins the open fix by
the same open on its work), commits the fix with its entry under Unreleased of CHANGELOG.md (### Fixed): nothing is
published, tagged or versioned then. Under the person's /bugfix --merge [<work>] the session runs the gate's phase 1
on each clone (bash scripts/aiwp-cmds.sh gate <work>/<clone> --test ...) and one review of all the clones together;
then these commands publish it, take it down and list its works to close, with no question in between. The clones of
the work are one unit: an application, a library, an SDK fixed together are published in dependency order
(scripts/flow-deps.py), in all of them or in none (a stop halfway: the same command again completes it).
plan <work>
      Read only, after a fetch: per repo, in order, the version its publication makes (the next patch of the newest
      version the destination holds: qa v1.4.2-rc.4 gives the candidate v1.4.3-rc.1, main v1.4.6 the final v1.4.7;
      python3 -I scripts/flow-bugfix.py version), or that it is published,
      and each step of its way down (main -> qa -> developer, or qa -> developer) with its state. First the gaps of
      the migration records of the fix (migration check, below): one "migration: ..." line each (an own commit in no
      correction, a correction with no situation or no section of the guide, no record); never a stop.
publish <work>
      Inside a Claude Code session only under the person's /bugfix --merge (the UserPromptSubmit hook,
      scripts/session-title.py, appends "order<TAB><time><TAB>merge[<TAB><work>]" to
      .history/merge-orders/bugfix/<session id>); one that names a work orders that work only. A /bugfix qa or
      /bugfix main only opens and works the fix, and a /merge or a /promote is no such order. Outside Claude Code it
      runs as below. Then:
      1. The lock of each repo (.work/merges/<repo>/, scripts/lib/flow-lock.sh) and the fetch of its branches and
         tags. Per repo: the gate's phase 1 passed on the clone's HEAD, which is on the remote fix branch; the
         destination (qa or main) did not move since; the merge lock again (only the fix's own commits: a branch
         carrying a commit of developer is refused); no way down of an earlier fix pending (a fix ends only when its
         last step is merged). Anything else stops every repo before anything changes.
      2. Per repo: the version commit "chore(release): <tag>" on the commit phase 1 judged, made without touching a
         checkout: its CHANGELOG.md with Unreleased released as a new section of that version (qa: [X.Y.Z-rc.1]; main:
         [X.Y.Z]), and the object of its annotated tag, whose message says what it patches ("v1.4.7: a patch of
         v1.4.6"). Never a major; a version a final tag already used passes to the next one, and a candidate never
         blocks a final (scripts/flow-bugfix.py version). Then the build of that commit (--test
         <repo>=<command>, in .work/release-tests/<repo>/: the tests of the difference passed at phase 1, and the
         version commit adds only the version and the changelog) or --untested <repo>; every repo before any push.
      3. Per repo, dependencies first: the tag checked (on another commit: refused, nothing moved), then one atomic
         push of the destination (a fast-forward) and the annotated tag; a remote that refuses moves nothing and tags
         nothing, and one with no atomic push gets them one ref at a time, the destination first, each checked on
         the remote (a stop halfway: the same publish again pushes the rest). A protected
         destination (the remote refuses that push): nothing published, the version commit is pushed to
         bugfix-<qa|main>/<tag> and a pull request of it opened (gh, or AIWP_GH; scripts/lib/flow-pr.sh); nothing is
         tagged, and the same publish after its merge tags the destination on that tree (a merge commit, a
         fast-forward or a squash), deletes that branch (its sha recorded in the log first) and goes on. The local
         refs follow; the shas are recorded in the log before the fix branch leaves the remote.
      4. The closing check of the publication (the commit on the destination, the tag on it, the fix branch gone),
         the migration record of the fix made published, then the first step of the way down (down, below).
      Before step 1, the gaps of the migration records, as plan prints them; the publication goes on as above.
down <work>
      Under the same /bugfix --merge. Per repo, the next step of the way down of its fix (main -> qa, then qa ->
      developer; qa -> developer for a qa fix), from the state of the remote: a step is done when the branch below
      holds the commit it carries. For the first step not done: the clone .work/clones/<work>-to-<lower>/<clone> on the way-down
      branch fix-<upper>-<sha>/<slug> (created only here, from the tip of the branch below), where <sha> is the commit
      it carries (the published version; for qa -> developer of a production fix, the commit the step main -> qa put
      on qa). First what the branch below becomes (python3 -I scripts/flow-bugfix.py down-version, by the version tag
      the step carries: the fix's tag, or for qa -> developer of a production fix the tag the step into qa left): qa
      gets a new candidate (main v1.4.6 fixed to v1.4.7 with qa at v1.4.7-rc.3: v1.4.8-rc.1, its message naming the
      fix), or takes the fix's own tag by a fast-forward when its cycle is closed; developer never gets a version
      tag: its top title "## [X.Y.Z] - Unreleased" moves past the version the fix took, or stays. The decision is
      kept in .work/merges/<repo>/<step branch, / as _>.version for the gate. Then the merge of that commit into the
      clone (a fast-forward when the branch below is behind it and its version does not change), its CHANGELOG.md
      made by down-changelog, never by git's text merge: the fix's sections put in version order below the newer
      ones, the fix's entries (its own section [X.Y.Z]) in Fixed of the top version, the new candidate or title on
      top; Unreleased and the newer sections stay: the development version never goes back. A conflict in another
      file stops, naming it and the analysis package (analyze, below): adapt it in the clone (keep the fix and the
      newer work), commit, and go on.
      Then the gate's phase 1 on that clone and gate --merge under the same /bugfix --merge (the session), with no
      review (a way down has none, even with a conflict adapted: the build and the tests of the difference only), then
      down again; a protected qa: gate --merge opens the pull request of the step from bugfix-qa/<step branch, its /
      written ->, and the same gate --merge after its merge (a merge commit or a fast-forward) goes on from there.
      The gate's merge of a step pushes, in the same push as the branch (atomic, or one ref at a time on a remote
      with none), the new candidate tag of qa (annotated, with its message) and, into the lowest permanent branch
      of the table (developer), the descent tag down/<the version tag the step carries> (python3 -I
      scripts/git-flow.py descent): one per fix, never a version; a rerun skips a tag already on that commit.
      A step, and a way down, is done when the branch below holds the commit, or when the descent tag of the version
      is there (BR-8: never by content). A step whose pull request was merged by a squash (the branch below holds
      its tree, not its commit) gets that descent tag from the gate, on the commit the branch took. When no step is left: the closing
      check of the fix (the tag, the version on every branch of the chain, no way down pending, the fix branch gone),
      then, read only, the check of close on every work of the fix (the fix's work and each <work>-to-<lower> left in
      .work/clones/; aiwp-cmds.sh _close-check, the same check as close: nothing uncommitted, nothing off the
      remote, each branch in its base, no foreign file), all or none: every one passes, one "close: <work>" line each,
      "fix done", and the order is spent ("fixed"); the session then runs its footer and close <work> of each line.
      Any would lose something: close's lines of what and where ("refused: closing .work/clones/<work> would
      lose:", a line per clone under it), nothing closed in any of them, exit 1 and the order not spent: settle it,
      and down again lists the works to close.
      The migration records of the fix guide each step: the guide of the step is printed (migration show), then the
      merge follows the situations recorded for the corrections of each repo on the branch below the target: every
      one merge, as above, and a clean merge records merged for each (a fast-forward too); every one
      already-fixed, the flow makes the step itself, a merge commit with the tree of the branch below but for the
      changelogs (rebuilt as above), and records synchronized; merge and already-fixed, the merge keeps the version
      of the branch below of the files of the ones already-fixed (synchronized, merged for the others); any adapt,
      the merge is left uncommitted even when git merges it cleanly: the session applies the guide, commits and
      records each outcome (migration outcome; adapted with its notes in the guide). The step qa -> developer of a
      fix of main is the code's: a clean merge records merged, a conflict prints the guide. No record: one line,
      "migration: no record of <work>: the way down goes on by the code", and the way down as above. gate --merge of
      a step prints one "migration: ..." line per correction with no outcome on it and per file of a synchronized
      correction the step changes, and records merged for a fast-forward. At "fix done" the record is made done,
      each outcome missing a "migration: ..." line. Nothing of the records stops a command or changes its exit: what
      fails there is an "attention: migration: ..." line.
analyze <work>
      Read only but for what it writes under .work/way-down/: per repo of the published fix, the package of its next
      way-down step (python3 -I scripts/flow-bugfix.py package: index.txt, upper-tree.txt, base-tree.txt, fix.diff,
      lower.diff, conflicts.txt; the commit the step carries against the tip of the branch below) in
      .work/way-down/<work>/<repo key>/<lower>/, made anew each time, its files printed; for a profile with no shell
      that analyzes how to adapt the step. A repo whose way down is done, or not published yet, is said. No order.
regularize <repo> <upper> <lower>
      Under the person's /bugfix (qa, main or --merge). A way down made outside the flow (<upper> squashed into
      <lower> by hand) keeps "way down pending" until it is regularized: after a fetch, when merging <upper> into <lower> would change
      nothing of the tree of <lower> (git merge-tree, no conflict), the descent tag of the last version of <upper>
      (down/<tag>, annotated) is made on the tip of <lower> and pushed; anything else is refused, nothing moved,
      naming the files that would change. A way down done already (<upper> in <lower>, or its descent tag there) is
      said, nothing moved. <upper> <lower>: a step of the table (main qa, qa developer).
migration <work> <command> [args]
      The migration records of the fix (python3 -I scripts/flow-migration.py --help: the commands, their options
      and output): custom/migration/index.json, written only by that script, and the guide of each project the fix
      touches, custom/migration/<project>/<work>.md, which the session writes: per correction (one or more of the
      fix's own commits), how it applies to the branch below the target (qa for a fix of main, developer for a fix
      of qa), and after each step of the way down what it did. A facilitator, never a block: no flow command refuses
      for these records. open of the fix clones creates the entry and the guide skeleton (create, again after a
      repo is added); right after each correction is committed: suggest (read only: merge, adapt or already-fixed
      against origin/<lower>, fetched into each clone first), the section "## C-<n>: <summary>" of the guide, then
      record (--id C-<n> --key <repo> --summary <line> --commit <rev>... --situation <s> [--reason <line>]);
      outcome (--id C-<n> --step <lower> merged|synchronized|adapted, the ones the flow does not record itself),
      status (published and done: the flow writes them), check (one "migration: <gap>" line per gap), show (the
      guide of the way down) and corrections (the rows plan, publish, down and the gate read). The fix
      clones are passed to the writer (--clone <repo>=<clone>); each write is committed alone in custom/
      ("chore(migration): <event> <work>": the index and that guide; record and outcome after the secret scan of
      what the session wrote) and pushed with custom/. Not the product's migrations/ (the upgrade notes).
Every command reads the state first and goes on from where one stopped (BR-28 of git-flow): no version made twice,
no tag duplicated or moved, no branch created twice; a state no step matches stops, naming it. It never deploys.
Exit: 0 done (or the next step of the way down said); 1 refused or stopped (the reason printed); 2 usage error.
Example:
  bash scripts/aiwp-cmds.sh bugfix publish 2026-12-05-total-cents --test billing-api="npm ci && npm run build"
  bash scripts/aiwp-cmds.sh bugfix down 2026-12-05-total-cents
  bash scripts/aiwp-cmds.sh bugfix analyze 2026-12-05-total-cents
  bash scripts/aiwp-cmds.sh bugfix regularize acme/billing-api qa developer
USAGE
}

# Prints the index of a repo (projects/<path>) in FIX_PATHS, or fails.
fix_index() {
  local i
  for i in "${!FIX_PATHS[@]}"; do
    [ "${FIX_PATHS[i]}" != "$1" ] || {
      echo "$i"
      return 0
    }
  done
  return 1
}

# Adds a repo of the fix, with its branch and environment, or checks them against the ones known.
fix_add() {
  local path="$1" branch="$2" target="$3" clone="$4" i
  if [ -z "$FIX_BRANCH" ]; then
    FIX_BRANCH="$branch"
    FIX_TARGET="$target"
  elif [ "$branch" != "$FIX_BRANCH" ]; then
    die 1 "the fix of $FIX_WORK is $FIX_BRANCH, and $path is on $branch: one fix per work, on one branch"
  fi
  if i="$(fix_index "$path")"; then
    [ -z "$clone" ] || FIX_CLONES[i]="$clone"
  else
    FIX_PATHS+=("$path")
    FIX_CLONES+=("$clone")
  fi
}

# Reads the fix of a work: its record (once published) and its clones (.work/clones/<work>/*/). Each clone must be on a
# fix-qa/ or fix-main/ branch, all on the same one; a repo outside projects/ is refused.
fix_read() {
  local work="$1" record clone branch kind src path target
  FIX_WORK="$work"
  FIX_BRANCH=""
  FIX_TARGET=""
  FIX_PATHS=()
  FIX_CLONES=()
  [[ "$work" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9]+(-[a-z0-9]+)*$ ]] || die 2 "<work> must be <yyyy-mm-dd>-<kebab-slug>: $work"
  record="$root/.work/merges/.fixes/$work"
  if [ -f "$record" ]; then
    while IFS=$'\t' read -r path branch target; do
      [ -n "$path" ] && fix_add "$path" "$branch" "$target" ""
    done <"$record"
  fi
  for clone in "$root/.work/clones/$work"/*/; do
    clone="${clone%/}"
    [ -e "$clone/.git" ] || continue
    branch="$(git -C "$clone" config --get aiwp.branch 2>/dev/null)" || continue
    kind="$(flow_cli type "$branch" 2>/dev/null)" || kind=""
    case "$kind" in
      fix-qa | fix-main)
        target="$(flow_cli destination "$branch")" ||
          die 1 "the destination of $branch could not be read (python3 -I scripts/git-flow.py destination)"
        ;;
      *) die 1 ".work/clones/$work/${clone##*/} is on $branch, not on a fix of qa or main (fix-qa/<slug>, fix-main/<slug>): /bugfix publishes only those" ;;
    esac
    src="$(git -C "$clone" config --get aiwp.source)"
    case "$src/" in
      "$root/projects/"*) path="${src#"$root"/}" ;;
      *) die 1 ".work/clones/$work/${clone##*/} is a clone of ${src##*/}, outside projects/: /bugfix fixes repos of projects/ only" ;;
    esac
    fix_add "$path" "$branch" "$target" "$clone"
  done
  [ "${#FIX_PATHS[@]}" -gt 0 ] ||
    die 1 "no fix in .work/clones/$work: open its clones first (bash scripts/aiwp-cmds.sh open $work <repo>... --branch fix-qa/<slug> or fix-main/<slug>)"
}

# Puts the repos of the fix in publication order (flow-bugfix.py order: dependencies first) and writes its record
# once.
fix_order() {
  local lines path paths=() clones=() i record="$root/.work/merges/.fixes/$FIX_WORK"
  lines="$(flow_py flow-bugfix.py order --root "$root" "${FIX_PATHS[@]}")" || exit 1
  while IFS= read -r path; do
    [ -n "$path" ] || continue
    i="$(fix_index "$path")"
    paths+=("$path")
    clones+=("${FIX_CLONES[i]}")
  done <<<"$lines"
  FIX_PATHS=("${paths[@]}")
  FIX_CLONES=("${clones[@]}")
  [ ! -f "$record" ] || return 0
  mkdir -p "${record%/*}" || die 1 "could not create ${record#"$root"/}"
  for path in "${FIX_PATHS[@]}"; do
    printf '%s\t%s\t%s\n' "$path" "$FIX_BRANCH" "$FIX_TARGET"
  done >"$record" || die 1 "could not write ${record#"$root"/}"
}

# Prints the value of a key of the last line of FLOW_LOG for a step, done, holding every key=value given; nothing when
# there is none.
log_value() {
  local step="$1" key="$2"
  shift 2
  [ -n "$FLOW_LOG" ] && [ -f "$FLOW_LOG" ] || return 0
  awk -F '\t' -v step="$step" -v key="$key" -v want="$*" '
    $2 == step && $3 == "done" {
      n = split(want, kv, " "); ok = 1
      for (i = 1; i <= n; i++) if (!index(" " $4 " ", " " kv[i] " ")) ok = 0
      if (!ok) next
      m = split($4, field, " ")
      for (i = 1; i <= m; i++) if (index(field[i], key "=") == 1) value = substr(field[i], length(key) + 2)
    }
    END { if (value != "") print value }' "$FLOW_LOG"
}

# The state of one repo of the fix, before anything moves (step 1 of publish). Prints
# "<state> <judged sha> <destination before> <version sha or -> <tag or -> <label or ->", state one of publish (to
# push), pushed (the remote holds it: the local refs and the record left), merged (the pull request of a protected
# destination merged: the version sha is the destination's tip, which holds the tree judged; the tag goes there) or
# published; dies on anything else, a pull request not merged yet included.
fix_state() {
  local path="$1" clone="$2" src name record sha base_then state v tag label remote_branch pending pr
  src="$(repo_src "$path")"
  flow_log_open "$root" "$src" "$FIX_BRANCH" || die 1 "could not open the log of $path"
  v="$(log_value published sha "destination=$FIX_TARGET")"
  if [ -n "$v" ]; then
    echo "published - - $v $(log_value published tag "sha=$v") -"
    return 0
  fi
  [ -n "$clone" ] || die 1 "$path: the fix is not published and its clone is gone: open it again (bash scripts/aiwp-cmds.sh open $FIX_WORK ${path#projects/} --branch $FIX_BRANCH --resume) and run the gate"
  name="${clone##*/}"
  record="$root/.work/clones/$FIX_WORK/.gate-$name"
  [ -f "$record" ] || die 1 "$path: the gate's phase 1 did not pass for .work/clones/$FIX_WORK/$name: bash scripts/aiwp-cmds.sh gate $FIX_WORK/$name --test \"<the build and the tests: bash scripts/execute-before-commit.sh .work/clones/$FIX_WORK/$name $FIX_BRANCH origin/<qa|main> names>\" first"
  read -r sha base_then _ <"$record"
  v="$(log_value version sha "base=$sha")"
  tag="$(log_value version tag "base=$sha")"
  label="$(log_value version label "base=$sha")"
  # A protected destination: the pull request of the version commit (fix_publish_repo) is merged, or waits.
  pr="$(flow_pr_branch "bugfix-$FIX_TARGET" "${tag:--}")"
  if [ -n "$v" ] && [ "$(flow_pr_sha "$pr")" = "$v" ]; then
    state="$(flow_pr_state "$src" "$FIX_TARGET" "$v")" || die 1 "could not read $FIX_TARGET of the remote of $path"
    case "$state" in
      merged\ *)
        echo "merged $sha $base_then ${state#merged } $tag $label"
        return 0
        ;;
      waiting) die 1 "$path: the pull request of $tag ($pr -> $FIX_TARGET) waits for its merge: once the person merges it, the same command tags $FIX_TARGET (on that tree) and goes on; nothing changed" ;;
      *) die 1 "$path: $FIX_TARGET of the remote moved since the pull request of $tag ($pr) and does not hold its tree: tell the human; nothing changed" ;;
    esac
  fi
  state="$(flow_merge_state "$src" "$FIX_TARGET" "${v:-$sha}" "$base_then")" || die 1 "could not read $FIX_TARGET of the remote of $path"
  if [ -n "$v" ] && [ "$state" = merged ]; then
    echo "pushed $sha $base_then $v $tag $label"
    return 0
  fi
  [ "$state" = pending ] ||
    die 1 "$path: $FIX_TARGET moved after the gate's phase 1 (it is not at ${base_then:0:12} any more): run the gate again on .work/clones/$FIX_WORK/$name; nothing changed"
  [ "$(git -C "$clone" rev-parse HEAD)" = "$sha" ] && [ -z "$(git -C "$clone" status --porcelain --untracked-files=no)" ] ||
    die 1 "$path: the clone moved or changed after the gate's phase 1: run the gate again; nothing changed"
  if flow_has_remote "$src"; then
    remote_branch="$(timeout 120 git -C "$src" ls-remote origin "refs/heads/$FIX_BRANCH" | awk '{ print $1; exit }')" || remote_branch=""
    [ "$remote_branch" = "$sha" ] || die 1 "$path: $FIX_BRANCH of the remote is not ${sha:0:12}, the commit the gate judged: push it and run the gate again; nothing changed"
  fi
  flow_require_own_commits "$src" "$clone" "$FIX_BRANCH" "$FIX_TARGET" || exit 1
  pending="$(way_down_pending "$src")" || die 1 "could not read the remote of $path"
  [ -z "$pending" ] ||
    die 1 "$path: an earlier fix has not gone down yet ($(printf '%s' "$pending" | tr '\n' ',' | sed 's/,$//; s/ / -> /g')): a fix ends only when its last step is merged; end it first (bash scripts/aiwp-cmds.sh bugfix down <its work>); nothing changed"
  echo "publish $sha $base_then ${v:--} ${tag:--} ${label:--}"
}

# Makes the version commit of one repo on the judged sha, without touching a checkout; prints
# "<sha> <tag> <label>". The version comes from flow-bugfix.py version, the CHANGELOG.md from flow-bugfix.py changelog.
fix_version_commit() {
  local src="$1" path="$2" sha="$3" date="$4" found tag label message dir tree commit tagobj
  found="$(flow_py flow-bugfix.py version --repo "$src" --rev "$sha" --target "$FIX_TARGET")" ||
    die 1 "$path: no version for the fix (above); nothing moved"
  IFS=$'\t' read -r tag label _ message <<<"$found"
  dir="$SCRATCH/version"
  rm -rf "$dir"
  mkdir -p "$dir"
  flow_py flow-bugfix.py changelog --repo "$src" --rev "$sha" --target "$FIX_TARGET" --label "$label" \
    --date "$date" >"$dir/CHANGELOG.md" || die 1 "$path: the CHANGELOG.md of $tag could not be made; nothing moved"
  tree="$(tree_with "$src" "$sha" "$dir" CHANGELOG.md)" || die 1 "$path: the version commit of $tag could not be made; nothing moved"
  commit="$(git -C "$src" commit-tree "$tree" -p "$sha" -m "chore(release): $tag" -m "[#automatic-agent-commit]")" ||
    die 1 "$path: the version commit of $tag could not be made; nothing moved"
  # The annotated tag object, with its message, is written now (no ref) and recorded: the publication pushes it.
  tagobj="$(tag_object "$src" "$tag" "$commit" "${message:-$tag}")" ||
    die 1 "$path: the tag object of $tag could not be made; nothing moved"
  flow_log version "done" "tag=$tag label=$label sha=$commit base=$sha tagobj=$tagobj" || true
  echo "version: $path: $tag, commit ${commit:0:12} on ${sha:0:12} (${message:-$tag})" >&2
  echo "$commit $tag $label"
}

# Prints the tag object of a fix's version tag for the commit <v> it marks: the one its version commit recorded
# (fix_version_commit), when it is that tag on <v>; else a new one with the recorded message (a protected destination
# merged the pull request into another commit), or the tag's name as its message (a log of an older flow).
fix_tag_object() {
  local src="$1" tag="$2" v="$3" logged message
  logged="$(log_value version tagobj "tag=$tag")"
  if [ -n "$logged" ] && tag_object_on "$src" "$logged" "$tag" "$v"; then
    echo "$logged"
    return 0
  fi
  message=""
  [ -z "$logged" ] || message="$(tag_message "$src" "$logged")"
  tag_object "$src" "$tag" "$v" "${message:-$tag}"
}

# Publishes one repo: the destination and the tag in one atomic push, all or none (a protected destination: the pull
# request of the version commit from bugfix-<qa|main>/<tag>, scripts/lib/flow-pr.sh, nothing tagged until its merge;
# a remote with no atomic push: one at a time, the destination first, push_refs), then the local refs, the record and
# the deletion of the fix branch.
fix_publish_repo() {
  local src="$1" path="$2" state="$3" v="$4" tag="$5" base_then="$6" tagobj spec=- branch rc=0
  tag_check "$src" "$tag" "$v" "nothing moved" || exit 1
  if git -C "$src" rev-parse -q --verify "refs/tags/$tag" >/dev/null; then
    tagobj="$(git -C "$src" rev-parse "refs/tags/$tag")"
  else
    tagobj="$(fix_tag_object "$src" "$tag" "$v")" || die 1 "the tag object of $tag could not be made in $path; nothing moved"
  fi
  if flow_has_remote "$src"; then
    branch="$(flow_pr_branch "bugfix-$FIX_TARGET" "$tag")"
    [ -n "$TAG_REMOTE" ] || spec="$tagobj:refs/tags/$tag"
    flow_push_or_pr "$src" "$FIX_TARGET" "$v" "$spec" "$branch" "Fix $tag" \
      "The fix $tag of $FIX_TARGET ($FIX_BRANCH, ${v:0:12}), proven by /bugfix, opened because the remote refused the direct push of $FIX_TARGET. The tag goes on $FIX_TARGET after the merge, on this tree." || rc=$?
    case "$rc" in
      0) ;;
      1) die 1 "the remote of $path refused $FIX_TARGET, and the branch of its pull request too (above): nothing moved and nothing is tagged; tell the human" ;;
      2) die 1 "the remote of $path refused $FIX_TARGET; $branch is pushed, but the pull request could not be opened: open it on the git server ($branch -> $FIX_TARGET); nothing is tagged" ;;
      3)
        echo "pull request: $FLOW_PR_URL"
        die 1 "the remote of $path refused the push of $FIX_TARGET (a protected $FIX_TARGET): pull request $FLOW_PR_URL opened from $branch; nothing is tagged. Once the person merges it, the same command (bugfix publish $FIX_WORK) tags $FIX_TARGET on that tree and goes on with the way down"
        ;;
      5) die 1 "$path: the pull request of $tag ($branch -> $FIX_TARGET) waits for its merge (above); nothing is tagged" ;;
      6) die 1 "the remote of $path takes no atomic push, and the push one ref at a time stopped halfway (above: what is on the remote already); tell the human: the same command (bugfix publish $FIX_WORK) pushes the rest" ;;
      *) die 1 "the remote of $path refused the tag $tag (above) with $FIX_TARGET at ${v:0:12}: nothing is tagged; tell the human; the same command again tags it" ;;
    esac
  elif [ "$state" = publish ]; then
    flow_local_destination "$src" "$FIX_TARGET" "$v" >&2 || die 1 "$FIX_TARGET of $path could not move (above); nothing moved"
  fi
  flow_log published "done" "tag=$tag sha=$v destination=$FIX_TARGET before=$base_then" || true
  flow_local_destination "$src" "$FIX_TARGET" "$v" || true
  git -C "$src" rev-parse -q --verify "refs/tags/$tag" >/dev/null ||
    git -C "$src" update-ref "refs/tags/$tag" "$tagobj" "" ||
    echo "attention: $tag is on the remote, but the local tag of $path could not be made: git -C $path fetch --tags origin"
  echo "published: $path: $FIX_TARGET at ${v:0:12}, tagged $tag"
}

# Ends the publication of one repo: the shas recorded before the fix branch leaves the remote (BR-26), the branch
# deleted (and the branch of the pull request of a protected destination, once merged), the record of phase 1
# removed.
fix_leave_branch() {
  local src="$1" v="$2" base_then="$3" clone="$4" tag="$5"
  ! flow_has_remote "$src" || flow_pr_leave "$src" "$(flow_pr_branch "bugfix-$FIX_TARGET" "$tag")" "$FIX_TARGET"
  if flow_logged recorded "tip=$v" ||
    flow_log recorded "done" "branch=$FIX_BRANCH tip=$v destination=$FIX_TARGET before=$base_then"; then
    flow_delete_work_branch "$src" "$FIX_BRANCH" "$FIX_TARGET" "$v"
  else
    echo "attention: the shas of the fix could not be recorded under .work/merges/: $FIX_BRANCH stays on the remote"
  fi
  [ -z "$clone" ] || rm -f "$root/.work/clones/$FIX_WORK/.gate-${clone##*/}"
}

# bugfix plan <work>: read only, after a fetch.
cmd_bugfix_plan() {
  local work="${1:-}" i path src state sha base_then v tag label found
  [ $# -eq 1 ] || die 2 "usage: bugfix plan <work>"
  fix_read "$work"
  fix_order_read
  ! fix_migration_lib || migration_gaps "$root" "$FIX_WORK"
  for i in "${!FIX_PATHS[@]}"; do
    path="${FIX_PATHS[i]}"
    src="$(repo_src "$path")"
    fetch_repo "$src"
    flow_log_open "$root" "$src" "$FIX_BRANCH" || true
    v="$(log_value published sha "destination=$FIX_TARGET")"
    if [ -n "$v" ]; then
      echo "$path: published $(log_value published tag "sha=$v") at ${v:0:12} on $FIX_TARGET"
      down_plan "$path" "$src" "$v"
      continue
    fi
    state="$root/.work/clones/$FIX_WORK/.gate-${FIX_CLONES[i]##*/}"
    if [ -z "${FIX_CLONES[i]}" ] || [ ! -f "$state" ]; then
      echo "$path: to publish on $FIX_TARGET after the gate's phase 1 (not passed yet)"
      continue
    fi
    read -r sha base_then _ <"$state"
    found="$(flow_py flow-bugfix.py version --repo "$src" --rev "$sha" --target "$FIX_TARGET" 2>&1)" || {
      echo "$path: STOP: ${found#refused: }"
      continue
    }
    IFS=$'\t' read -r tag label _ _ <<<"$found"
    echo "$path: publish $tag on $FIX_TARGET from ${sha:0:12} (${found##*$'\t'}); then its way down"
  done
}

# bugfix migration <work> <command> [args]: the migration records of the fix of a work (bugfix_usage), by
# migration_bugfix of scripts/lib/flow-migration.sh.
cmd_bugfix_migration() {
  [ -r "$root/scripts/lib/flow-migration.sh" ] || die 1 "scripts/lib/flow-migration.sh not found"
  # shellcheck source=/dev/null
  . "$root/scripts/lib/flow-migration.sh"
  migration_bugfix "$root" "$@"
}

# Loads scripts/lib/flow-migration.sh once, for the migration records the publication and the way down read and
# write (a facilitator, never a block): missing, an attention: line, and fails so the caller goes on by the code.
fix_migration_lib() {
  declare -F migration_read >/dev/null && return 0
  if [ ! -r "$root/scripts/lib/flow-migration.sh" ]; then
    echo "attention: migration: scripts/lib/flow-migration.sh not found: the way down goes on by the code"
    return 1
  fi
  # shellcheck source=/dev/null
  . "$root/scripts/lib/flow-migration.sh"
}

# Puts the repos in publication order without writing the record (plan is read only).
fix_order_read() {
  local lines path paths=() clones=() i
  lines="$(flow_py flow-bugfix.py order --root "$root" "${FIX_PATHS[@]}")" || exit 1
  while IFS= read -r path; do
    [ -n "$path" ] || continue
    i="$(fix_index "$path")"
    paths+=("$path")
    clones+=("${FIX_CLONES[i]}")
  done <<<"$lines"
  FIX_PATHS=("${paths[@]}")
  FIX_CLONES=("${clones[@]}")
}

# bugfix publish <work>: the publication (bugfix_usage).
cmd_bugfix_publish() {
  local work="" untested=" " i path src clone date row state sha base_then v tag label missing=() states=() rows=()
  TESTS=()
  while [ $# -gt 0 ]; do
    case "$1" in
      --test)
        [ $# -ge 2 ] && [[ "$2" == ?*=?* ]] || die 2 "--test needs <repo>=<command>"
        TESTS+=("$2")
        shift
        ;;
      --untested)
        [ $# -ge 2 ] || die 2 "--untested needs a repo"
        untested+="$(repo_key "$2") "
        shift
        ;;
      -*) die 2 "unknown option: $1" ;;
      *)
        [ -z "$work" ] || die 2 "bugfix publish takes one <work>"
        work="$1"
        ;;
    esac
    shift
  done
  [ -n "$work" ] || die 2 "usage: bugfix publish <work> [--test <repo>=<command>]... [--untested <repo>]..."
  fix_read "$work"
  flow_order_require "$root" bugfix merge "$FIX_WORK"
  trap cleanup EXIT
  SCRATCH="$(mktemp -d "${TMPDIR:-/tmp}/aiwp-flow.XXXXXX")"
  fix_order_read
  ! fix_migration_lib || migration_gaps "$root" "$FIX_WORK"
  # 1. The lock and fetch of each repo, then its state; anything wrong stops every repo before anything changes.
  for path in "${FIX_PATHS[@]}"; do
    flow_lock "$root" "$(repo_src "$path")" "bugfix $FIX_TARGET" "$FIX_BRANCH" || exit 1
    LOCKS+=("$FLOW_LOCK")
    FLOW_LOCK=""
  done
  for path in "${FIX_PATHS[@]}"; do fetch_repo "$(repo_src "$path")"; done
  for i in "${!FIX_PATHS[@]}"; do
    row="$(fix_state "${FIX_PATHS[i]}" "${FIX_CLONES[i]}")" || exit 1
    states+=("$row")
    read -r state sha _ v _ <<<"$row"
    [ "$state" = publish ] && [ "$v" = - ] || continue
    path="${FIX_PATHS[i]}"
    test_of "$path" >/dev/null || [[ "$untested" == *" $path "* ]] || missing+=("$path")
  done
  [ "${#missing[@]}" -eq 0 ] || die 2 "the build of each repo to publish: --test <repo>=<command> (or --untested <repo> when it has none) for: ${missing[*]}; nothing changed"
  fix_order
  # 2. The version commit of each repo, and its tests: every repo before any push.
  date="$(date -u +%Y-%m-%d)"
  for i in "${!FIX_PATHS[@]}"; do
    read -r state sha base_then v tag label <<<"${states[i]}"
    path="${FIX_PATHS[i]}"
    src="$(repo_src "$path")"
    flow_log_open "$root" "$src" "$FIX_BRANCH" || die 1 "could not open the log of $path"
    if [ "$state" = publish ] && [ "$v" = - ]; then
      read -r v tag label <<<"$(fix_version_commit "$src" "$path" "$sha" "$date")"
      [ -n "$v" ] || exit 1
    fi
    rows+=("$state $sha $base_then $v $tag $label")
    [ "$state" = publish ] || continue
    if flow_logged tested "sha=$v"; then
      echo "tests: $path at ${v:0:12}: passed before this run (its log)"
    elif test_of "$path" >/dev/null; then
      # shellcheck disable=SC2034 # read by run_tests of aiwp-flow.sh
      AGAIN="fix it in the clone, run the gate again, then the same command"
      run_tests "$src" "$path" "$v" "$(test_of "$path")"
      flow_log tested "done" "sha=$v" || true
    else
      echo "tests: $path: none (--untested: the repo has no build nor unit tests)"
      flow_log untested "done" "sha=$v" || true
    fi
  done
  # 3. The pushes, dependencies first; then the record and the deletion of the fix branch.
  for i in "${!FIX_PATHS[@]}"; do
    read -r state sha base_then v tag label <<<"${rows[i]}"
    path="${FIX_PATHS[i]}"
    src="$(repo_src "$path")"
    flow_log_open "$root" "$src" "$FIX_BRANCH" || die 1 "could not open the log of $path"
    [ "$state" = published ] || fix_publish_repo "$src" "$path" "$state" "$v" "$tag" "$base_then"
    fix_leave_branch "$src" "$v" "$(log_value published before "sha=$v")" "${FIX_CLONES[i]}" "$tag"
  done
  # 4. The closing check of the publication, then the way down.
  missing=()
  for path in "${FIX_PATHS[@]}"; do
    src="$(repo_src "$path")"
    flow_log_open "$root" "$src" "$FIX_BRANCH" || true
    v="$(log_value published sha "destination=$FIX_TARGET")"
    tag="$(log_value published tag "sha=$v")"
    flow_close_check "$src" "$FIX_TARGET" "$v" --branch "$FIX_BRANCH" --tag "$tag=$v" >"$SCRATCH/close" ||
      missing+=("$path")
    grep '^pending:' "$SCRATCH/close" | sed "s|^pending: |pending: $path: |" || true
  done
  [ "${#missing[@]}" -eq 0 ] || die 1 "the publication stands, but its closing check found what is pending (above) in ${missing[*]}: settle it, and the same command goes on from where it stopped"
  echo "publication: passed"
  for i in "${!FIX_PATHS[@]}"; do
    read -r _ _ _ v tag _ <<<"${rows[i]}"
    echo "  ${FIX_PATHS[i]}: $tag at $v"
  done
  ! fix_migration_lib || migration_status "$root" "$FIX_WORK" published
  fix_down
}
