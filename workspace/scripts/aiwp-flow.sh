#!/usr/bin/env bash
# The promotions of the git flow developer -> qa -> main (/promote): the only way qa moves by a promotion. It acts on
# the source repos of projects/ (never in a clone of tmp/work/), from the state of their remote, with the decisions of
# scripts/flow-promote.py (the plan, the changelog), scripts/flow-version.py (the versions) and scripts/git-flow.py
# (the flow), scripts/flow-production.py (the production) and the libraries of scripts/lib/ (the lock and log, the
# closing check, the tags, the production and its cycle close). Called through scripts/aiwp-cmds.sh.
# shellcheck source-path=SCRIPTDIR
set -euo pipefail

# Prints the command reference.
usage() {
  cat <<'USAGE'
Usage: scripts/aiwp-cmds.sh promote qa|main --plan [<project>...]
       scripts/aiwp-cmds.sh promote qa <project>... [--test <repo>=<command>]... [--untested <repo>]...
                                                    [--major <repo>]...
       scripts/aiwp-cmds.sh promote main <project>... [--rc <repo>=<tag>]... [--test <repo>=<command>]...
                                                      [--untested <repo>]... [--lock <repo>=<command>]...
       (this file: scripts/aiwp-flow.sh)

promote qa --plan [<project>...]
      Read only (it fetches each repo's branches and tags first, git fetch --tags origin). With no project: the
      projects of projects/ with something to promote, each repo with its versions, and the ones left out with why
      (scripts/flow-projects.py). With projects: the plan of their promotion (scripts/flow-promote.py plan): the
      projects they depend on joined by the graph (scripts/flow-deps.py), and per repo, in promotion order, what the
      promotion does: promote <tag> (the next candidate X.Y.Z-rc.N), reuse <tag> (nothing new, or a dependency
      unchanged since its version in use: no branch moves, BR-17), the resumption of one that stopped (push, tag,
      done), left out, or STOP (pending work on developer, a state no step matches), with the reason. Exit 1 when it
      stops.
promote qa <project>...
      The promotion of the last version of developer to qa of every repo of the projects named and of the projects
      they depend on, in dependency order, the root repo of a project last. Inside a Claude Code session it runs only
      when the person typed /promote qa in this session (the UserPromptSubmit hook, scripts/session-title.py, appends
      an "order" line to .history/merge-orders/promote/<session id>): an order for qa, younger than 12 hours and not
      spent by a promotion that ended. A /merge is no such order. Outside Claude Code it runs as below. Then:
      1. Takes the lock of each repo (tmp/work/merges/<repo>/, scripts/lib/flow-lock.sh; another merge or promotion
         running there: refused, naming it), fetches its branches and tags, and computes the plan (above). Pending
         work in any project (a change not committed or a commit not pushed on developer) or a state that matches
         no step stops the whole promotion before anything changes, naming the project and what is pending.
      2. Per repo to promote: the version commit "chore(release): <tag>" on the tip of the remote's developer, made
         without touching the checkout: its CHANGELOG.md with Unreleased released as the candidate (the open cycle
         renamed in place; a project root repo also gets its "Components" table). Then the build and unit tests of
         the repo (--test <repo>=<command>, run with bash -c in a temporary worktree of that exact commit,
         tmp/flow/<repo>/, outside tmp/work/; the tracked files must stay unchanged), or --untested <repo> when the
         repo has neither, said in the report. Every repo is tested before any of them is pushed.
      3. Per repo, in order: the tag is checked first (a tag of that name on another commit, here or on the remote:
         refused, nothing moved); then one atomic push of developer and qa to the version commit (fast-forwards) and
         of the annotated tag on it: a remote that refuses any of them (a protected qa) moves none, and nothing is
         tagged; a remote with no atomic push gets them one by one, developer, qa, then the tag. Then the local
         developer, qa and tag of projects/<repo> follow. No remote: the local refs only.
      4. Each request of custom/requests/qa/<project>/ with no "Published in qa" line gets "Published in qa <tag>"
         (the root repo's tag, else each repo's "<repo> <tag>"), committed by path in custom/ and pushed when it has
         a remote (BR-39).
      5. The closing check of each repo promoted (scripts/lib/flow-close.sh: the commit on developer and qa of the
         remote and of projects/<repo>, the tag on the remote on it, the checkout clean). Then "promotion done" and,
         per repo, its tag and commit (promoted, or reused), and an "order" spent ("promoted" line).
      Every step reads the state first and goes on from where one stopped (BR-28): a version commit already on
      developer is never made again, a tag on the same commit is kept, never duplicated; the same command again,
      under the same /promote, ends what was left. It never deletes a branch or a tag and never deploys.
      --test <repo>=<command>  <repo>: its path below projects/ (acme/billing-api) or projects/<path>.
      --major <repo>           the major increment the human asked for, explicitly; never otherwise.
promote main --plan [<project>...]
      Read only, after the fetch. With no project: the projects with something to promote to main (flow-projects.py
      --to main). With projects: the plan of their production (scripts/flow-production.py plan): per repo, in
      promotion order, its source, the newest candidate tag qa holds (never the tip of qa: what entered qa after it
      stays out), and promote <tag> from <candidate>, join (the first production of a main holding code never
      homologated), tag, close (the cycle close left), reuse, left out or STOP; whether its full suite runs (proof:
      the repos this production changes and the ones that depend on them, by the graph; never the others); the
      references to its dependencies' candidates made final, and its lockfiles to regenerate. Exit 1 when it stops.
promote main <project>... [--rc <repo>=<tag>]... [--test <repo>=<command>]... [--untested <repo>]...
                          [--lock <repo>=<command>]...
      The production of the homologated candidates, under the person's /promote main (the order of promote qa, for
      main). --rc: the candidate the person confirmed (another newest one stops). Then:
      1. The lock and fetch of each repo, and the plan (above); what it stops on stops everything before anything
         changes (pending work on qa or developer, a state no step matches, a reference the flow cannot update).
      2. Per repo to promote, made without touching the checkout: the version commit "chore(release): <tag>" on the
         candidate, its CHANGELOG.md with the candidate section made final [X.Y.Z] (a project root repo: its
         Components table with final versions and the "Production versions" table of its README.md), the
         references of its manifests to the candidates of its dependencies made final (exactly the ones homologated,
         BR-18) and its lockfiles regenerated by --lock <repo>=<command> in a temporary worktree (only the lockfiles
         may change, and none may keep the candidate). The first production of a main that holds commits never
         homologated: first a commit with the candidate's tree whose parents are main and the candidate (the trees
         compared), then the version commit on it; no history is rewritten.
      3. The proof: the full suite of each repo due (--test <repo>=<command>, the production proof of a repository,
         on the exact commit main gets, in tmp/flow/<repo>/), or --untested <repo>. Every suite runs, a failing one
         does not stop the others, the results are consolidated ("proof: N passed, M failed"), and nothing moves
         while one fails.
      4. Per repo, dependencies first: the tag checked (a tag of that name on another commit: refused, nothing
         moved), then one atomic push of main (a fast-forward) and the annotated tag. A remote that refuses main (a
         protected main): the version commit is pushed to promote-main/<tag> and a pull request opened (gh, or
         AIWP_GH); nothing is tagged, and the same /promote main after its merge tags main when it holds the tree the
         proof judged (else it stops).
      5. The cycle close of each repo (scripts/lib/flow-cycle.sh): qa and developer take the final commit, by a
         fast-forward or a close commit "chore(release): close <tag>" whose tree is their own with the candidate
         sections made [X.Y.Z] with exactly the published entries (later ones back to Unreleased) and the references
         made final; one atomic push of both. Main stays in qa and qa in developer. A second run changes nothing.
      6. The requests of custom/requests/qa/<project>/ whose "Published in qa" tags are all in production move to
         custom/requests/done/<project>/, committed by path in custom/ (their review is the skill's, BR-39); the
         closing check of each repo (main, the tag, qa, developer, no way down pending, the checkout clean); then
         "promotion done" and per repo its tag and commit.
      Every step reads the state first and goes on from where one stopped: a version commit made and not pushed is
      taken again from the log (tmp/work/merges/<repo>/promote-main.log), a suite passed on that tree is not run
      again, a tag on its commit is kept, a closed branch is left. It deletes no branch or tag and never deploys.
      --lock <repo>=<command>  the command that regenerates the lockfiles of a repo (npm install --package-lock-only).

Exit: 0 done; 1 refused, stopped or a closing check that failed (each reason printed); 2 usage error.
Example:
  bash scripts/aiwp-cmds.sh promote qa --plan
  bash scripts/aiwp-cmds.sh promote qa acme --test "acme/billing-api=npm ci && npm run build && npm test"
  bash scripts/aiwp-cmds.sh promote main acme --rc acme/billing-api=v1.1.0-rc.2 --test "acme/billing-api=npm ci && npm test"
USAGE
}

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
for lib in projects.sh flow-merge.sh flow-lock.sh flow-close.sh flow-tag.sh flow-production.sh flow-cycle.sh; do
  [ -r "$root/scripts/lib/$lib" ] || {
    echo "error: scripts/lib/$lib not found" >&2
    exit 2
  }
  # shellcheck source=/dev/null
  . "$root/scripts/lib/$lib"
done
# The person's orders to promote, one file per Claude Code session (scripts/session-title.py), apart from /merge's.
PROMOTE_ORDERS="$root/.history/merge-orders/promote"
SESSION_ID_RE='^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$'
REFUSED_ORDER="refused: a promotion happens only when the person types /promote in this session"
ORDER_TTL=43200
ORDER_FILE=""
LOCKS=()
TESTS=()
TAGGED=()
COMMITS=()
REPORT=()
BUILT=()
# shellcheck disable=SC2034  # filled and read by lib/flow-production.sh and lib/flow-cycle.sh
PRODUCED=()
# shellcheck disable=SC2034
CLOSED=()
WORKTREE=""
SCRATCH=""
LOG_NAME="promote-qa"

# Prints an error and exits with the given code.
die() {
  local code="$1"
  shift
  echo "error: $*" >&2
  exit "$code"
}

# Frees what this run holds: the temporary worktree and file, and the lock of each repo.
cleanup() {
  local lock
  [ -z "$WORKTREE" ] || remove_worktree
  [ -z "$SCRATCH" ] || rm -rf "$SCRATCH"
  for lock in ${LOCKS[@]+"${LOCKS[@]}"}; do
    FLOW_LOCK="$lock"
    flow_unlock
  done
}

# Runs a Python script of scripts/.
flow_py() {
  local script="$1"
  shift
  python3 -I "$root/scripts/$script" "$@"
}

# The person's order of a promotion, before anything else. Outside Claude Code (python3 -I scripts/git-flow.py session
# exits 1) there is nothing to check; inside, the session must have a last "order" line for this environment, younger
# than ORDER_TTL and with no "promoted" line after it (a promotion that ended spends it). A promotion that stopped did
# not spend it: the same command again goes on under it.
require_promote_order() {
  local target="$1" id="${CLAUDE_CODE_SESSION_ID:-}" file cutoff verdict rc=0
  ORDER_FILE=""
  if [ -z "${CLAUDECODE:-}" ]; then
    python3 -I "$root/scripts/git-flow.py" session >/dev/null 2>&1 || rc=$?
    [ "$rc" != 1 ] || return 0
  fi
  [ -n "$id" ] || die 1 "$REFUSED_ORDER (no CLAUDE_CODE_SESSION_ID in this environment); never ask the person to let you run it: offer /promote $target"
  [[ "$id" =~ $SESSION_ID_RE ]] || die 1 "$REFUSED_ORDER (CLAUDE_CODE_SESSION_ID is not a session id)"
  file="$PROMOTE_ORDERS/$id"
  { [ -f "$file" ] && [ ! -L "$file" ]; } || die 1 "$REFUSED_ORDER: no /promote from this session yet (a /merge is no order to promote); never ask the person to let you run it: offer /promote $target"
  cutoff="$(python3 -I -c 'import sys, time; print(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - int(sys.argv[1]))))' "$ORDER_TTL")"
  verdict="$(awk -F '\t' -v want="$target" -v cutoff="$cutoff" '
    $1 == "order" { at = $2; kind = $3; used = 0; next }
    $1 == "promoted" && at != "" { used = 1 }
    END {
      if (at == "") print "none"
      else if (at !~ /^[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9]Z$/ || at < cutoff) print "expired " at
      else if (used) print "used"
      else if (kind != want) print "other " kind
      else print "ok"
    }' "$file")" || die 1 "$REFUSED_ORDER: could not read .history/merge-orders/promote/$id"
  case "$verdict" in
    ok) ORDER_FILE="$file" ;;
    none) die 1 "$REFUSED_ORDER: no /promote from this session yet; offer /promote $target" ;;
    expired\ *) die 1 "$REFUSED_ORDER: the last /promote (${verdict#expired }) is older than $((ORDER_TTL / 3600)) hours; a promotion now needs a new /promote $target from the person" ;;
    used) die 1 "$REFUSED_ORDER: the last /promote already ended in a promotion; another one needs a new /promote $target from the person" ;;
    other\ *) die 1 "$REFUSED_ORDER: the last /promote was for ${verdict#other }, not $target; the person types /promote $target" ;;
    *) die 1 "$REFUSED_ORDER: could not read .history/merge-orders/promote/$id" ;;
  esac
}

# Records that a promotion ended, which spends the order. A failure is said; the promotion stands.
record_promoted() {
  [ -n "$ORDER_FILE" ] || return 0
  printf 'promoted\t%s\t%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$1" >>"$ORDER_FILE" 2>/dev/null ||
    echo "attention: could not record this promotion in ${ORDER_FILE#"$root"/}, so the /promote stays open: tell the person"
}

# Prints the physical path of a repo of projects/ given relative to the workspace root (projects/<path>).
repo_src() {
  (cd "$root/$1" 2>/dev/null && pwd -P) || die 1 "repo not found: $1"
}

# A repo of --test, --untested or --major, written projects/<path>.
repo_key() {
  case "$1" in
    projects/*) printf '%s\n' "$1" ;;
    *) printf 'projects/%s\n' "$1" ;;
  esac
}

# Fetches the branches and tags of a source repo (no remote: nothing to fetch). A tag of the remote that differs from
# a local one of the same name stops here, with git's words.
fetch_repo() {
  local src="$1" err
  flow_has_remote "$src" || return 0
  err="$(timeout 120 git -C "$src" fetch -q --tags origin 2>&1)" ||
    die 1 "could not fetch the branches and tags of $(flow_shown "$src"): ${err%%$'\n'*}; nothing changed"
}

# Removes the temporary worktree of the tests, if any.
remove_worktree() {
  local src="${WORKTREE%%|*}" dir="${WORKTREE#*|}"
  git -C "$src" worktree remove --force "$dir" >/dev/null 2>&1 || rm -rf "$dir"
  git -C "$src" worktree prune >/dev/null 2>&1 || true
  WORKTREE=""
}

# Runs a command on one commit of a repo, in a temporary worktree of it outside tmp/work/ (tmp/flow/<repo>/), its
# output on stderr; returns its status, 1 when it changed a tracked file. Never stops the caller.
worktree_run() {
  local src="$1" path="$2" sha="$3" command="$4" dir rc=0
  worktree_add "$src" "$sha" || return 1
  dir="${WORKTREE#*|}"
  (cd "$dir" && bash -c "$command" </dev/null) >&2 || rc=$?
  if [ "$rc" = 0 ] && [ -n "$(git -C "$dir" status --porcelain --untracked-files=no)" ]; then
    echo "the command on $path changed tracked files:" >&2
    git -C "$dir" status --short --untracked-files=no >&2
    rc=1
  fi
  remove_worktree
  return "$rc"
}

# Makes the temporary worktree of a repo at a commit, tmp/flow/<repo>/ (WORKTREE: "<src>|<folder>"); one left by a run
# that stopped is removed first.
worktree_add() {
  local src="$1" sha="$2" dir
  dir="$root/tmp/flow/$(flow_repo_key "$root" "$src")"
  mkdir -p "$root/tmp/flow"
  if [ -e "$dir" ]; then
    WORKTREE="$src|$dir"
    remove_worktree
  fi
  git -C "$src" worktree add -q --detach "$dir" "$sha" >/dev/null 2>&1 || {
    echo "error: could not make the worktree of $(flow_shown "$src") at ${sha:0:12} in tmp/flow/" >&2
    return 1
  }
  WORKTREE="$src|$dir"
}

# Runs the build and unit tests of a repo on one commit (worktree_run); stops when they fail.
run_tests() {
  local src="$1" path="$2" sha="$3" command="$4" rc=0
  echo "tests: $path at ${sha:0:12}: $command"
  worktree_run "$src" "$path" "$sha" "$command" || rc=$?
  [ "$rc" = 0 ] || die 1 "the build and unit tests of $path failed on ${sha:0:12} (exit $rc); nothing moved: fix it on developer through a request and /merge, then /promote qa again"
  echo "tests passed: $path at ${sha:0:12}"
}

# Prints the tree of a commit with each file given, relative to a folder that holds it, put in it, written through a
# temporary index: the checkout is never touched.
tree_with() {
  local src="$1" rev="$2" dir="$3" index="$SCRATCH/index" f blob mode
  shift 3
  rm -f "$index"
  GIT_INDEX_FILE="$index" git -C "$src" read-tree "$rev" || return 1
  for f in "$@"; do
    blob="$(git -C "$src" hash-object -w --no-filters "$dir/$f")" || return 1
    mode="$(git -C "$src" ls-tree "$rev" -- "$f" | awk '{ print $1 }')"
    GIT_INDEX_FILE="$index" git -C "$src" update-index --add --cacheinfo "${mode:-100644},$blob,$f" || return 1
  done
  GIT_INDEX_FILE="$index" git -C "$src" write-tree
}

# Makes the version commit of a repo on the tip of developer, without touching its checkout: the CHANGELOG.md of
# flow-promote.py changelog, put in that commit's tree (tree_with). Prints its sha.
version_commit() {
  local src="$1" base="$2" tag="$3" label="$4" date="$5" major="$6" components="$7" args dir tree
  args=(changelog --repo "$src" --rev "$base" --label "$label" --date "$date")
  [ "$major" = 0 ] || args+=(--major)
  [ "$components" = - ] || args+=(--components "$components")
  dir="$SCRATCH/version"
  rm -rf "$dir"
  mkdir -p "$dir"
  flow_py flow-promote.py "${args[@]}" >"$dir/CHANGELOG.md" || return 1
  tree="$(tree_with "$src" "$base" "$dir" CHANGELOG.md)" || return 1
  git -C "$src" commit-tree "$tree" -p "$base" -m "chore(release): $tag" -m "[#automatic-agent-commit]"
}

# Pushes refspecs to the remote in one atomic push; a remote with no atomic push gets them one by one, in order.
# Prints why on stderr and fails when the remote refuses.
push_refs() {
  local src="$1" err spec
  shift
  err="$(timeout 120 git -C "$src" push -q --atomic origin "$@" 2>&1)" && return 0
  case "$err" in
    *"support --atomic"*) ;;
    *)
      printf '%s\n' "$err" >&2
      return 1
      ;;
  esac
  echo "attention: the remote of $(flow_shown "$src") has no atomic push: one ref at a time"
  for spec in "$@"; do
    err="$(timeout 120 git -C "$src" push -q origin "$spec" 2>&1)" || {
      printf '%s\n' "$err" >&2
      return 2
    }
    echo "pushed: ${spec#*:}"
  done
}

# Moves the refs of one repo for its action (promote: developer, qa and the tag; push: qa and the tag; tag: the tag;
# done: nothing of the remote): the remote's in one push, then the local ones.
publish_repo() {
  local src="$1" path="$2" action="$3" tag="$4" sha="$5" tagobj="" specs=() rc=0
  tag_check "$src" "$tag" "$sha" "nothing moved" || exit 1
  if git -C "$src" rev-parse -q --verify "refs/tags/$tag" >/dev/null; then
    tagobj="$(git -C "$src" rev-parse "refs/tags/$tag")"
  else
    tagobj="$(tag_object "$src" "$tag" "$sha")" || die 1 "the tag object of $tag could not be made in $path; nothing moved"
  fi
  case "$action" in
    promote) specs=("$sha:refs/heads/developer" "$sha:refs/heads/qa") ;;
    push) specs=("$sha:refs/heads/qa") ;;
  esac
  [ -n "$TAG_REMOTE" ] || specs+=("$tagobj:refs/tags/$tag")
  if flow_has_remote "$src" && [ "${#specs[@]}" -gt 0 ]; then
    push_refs "$src" "${specs[@]}" || rc=$?
    case "$rc" in
      0) ;;
      1) die 1 "the remote of $path refused the push of ${specs[*]##*:} (a protected qa?): nothing moved and nothing is tagged; tell the human (the promotion goes on from here once the remote takes it: /promote qa again)" ;;
      *) die 1 "the remote of $path refused a ref (above) after the ones said pushed moved: nothing is tagged that did not move; tell the human, then /promote qa again goes on from here" ;;
    esac
  fi
  flow_log pushed "done" "tag=$tag sha=$sha" || true
  flow_local_destination "$src" developer "$sha" || true
  flow_local_destination "$src" qa "$sha" || true
  git -C "$src" rev-parse -q --verify "refs/tags/$tag" >/dev/null ||
    git -C "$src" update-ref "refs/tags/$tag" "$tagobj" "" ||
    echo "attention: $tag is on the remote, but the local tag of $path could not be made: git -C $path fetch --tags origin"
  flow_log tagged "done" "tag=$tag sha=$sha" || true
  echo "promoted: $path: developer and qa at ${sha:0:12}, tagged $tag"
  return 0
}

# Appends "Published in qa <tags>" to each request of custom/requests/qa/<project>/ that has no such line, and
# commits them by path in custom/ (pushed when it has an upstream). A request a run that stopped already marked and did
# not commit (its change adds that line) is committed too, never marked twice.
publish_requests() {
  local project="$1" line="$2" dir f rel custom="$root/custom" repo=0 changed=()
  dir="$custom/requests/qa/$project"
  [ -d "$dir" ] || return 0
  git -C "$custom" rev-parse --git-dir >/dev/null 2>&1 && repo=1
  for f in "$dir"/*.md; do
    [ -f "$f" ] || continue
    rel="${f#"$custom/"}"
    if ! grep -q '^Published in qa ' "$f"; then
      printf '\nPublished in qa %s\n' "$line" >>"$f"
      changed+=("$rel")
    elif [ "$repo" = 1 ] && git -C "$custom" diff -U0 HEAD -- "$rel" 2>/dev/null | grep -q '^+Published in qa '; then
      changed+=("$rel")
    fi
  done
  [ "${#changed[@]}" -gt 0 ] || return 0
  echo "published in qa: ${changed[*]}"
  if [ "$repo" = 0 ]; then
    echo "attention: custom/ is no git repository: the requests are written, not committed"
    return 0
  fi
  if ! git -C "$custom" add -- "${changed[@]}" ||
    ! git -C "$custom" commit -q -m "docs(requests): published in qa $project $line" -m "[#automatic-agent-commit]" -- "${changed[@]}"; then
    echo "attention: the requests of qa/$project could not be committed in custom/: commit them by path"
    return 0
  fi
  if git -C "$custom" rev-parse -q --verify '@{upstream}' >/dev/null 2>&1; then
    timeout 120 git -C "$custom" push -q || echo "attention: the commit of custom/ could not be pushed: push it"
  fi
}

# promote <qa|main> --plan [<project>...]: read only, after a fetch.
cmd_plan() {
  local to="$1" repos path
  shift 2
  if [ $# -eq 0 ]; then
    while IFS= read -r path; do
      [ -n "$path" ] && fetch_repo "$root/$path"
    done < <(projects_repos "$root")
    flow_py flow-projects.py --to "$to"
    return
  fi
  repos="$(flow_py flow-promote.py repos "$@")" || exit 1
  while IFS= read -r path; do
    [ -n "$path" ] && fetch_repo "$(repo_src "$path")"
  done <<<"$repos"
  if [ "$to" = qa ]; then flow_py flow-promote.py plan "$@"; else flow_py flow-production.py plan "$@"; fi
}

# Prints the command of --test for a repo (projects/<path>), or fails when none was given.
test_of() {
  local path="$1" spec
  for spec in ${TESTS[@]+"${TESTS[@]}"}; do
    [ "$(repo_key "${spec%%=*}")" = "$path" ] || continue
    printf '%s\n' "${spec#*=}"
    return 0
  done
  return 1
}

# The line of the requests of a project (BR-39): its root repo's tag, else the tag of its one repo, else
# "<repo> <tag>" of each, comma separated. Reads TAGGED ("<project>|<path>|<tag>" per repo promoted).
project_tags() {
  local project="$1" entry path out="" count=0 only=""
  for entry in ${TAGGED[@]+"${TAGGED[@]}"}; do
    [ "${entry%%|*}" = "$project" ] || continue
    entry="${entry#*|}"
    path="${entry%%|*}"
    if [ "$path" = "projects/$project" ]; then
      printf '%s\n' "${entry#*|}"
      return 0
    fi
    count=$((count + 1))
    only="${entry#*|}"
    out+="${out:+, }${path#projects/} ${entry#*|}"
  done
  if [ "$count" = 1 ]; then printf '%s\n' "$only"; else printf '%s\n' "$out"; fi
}

# The closing check of one repo promoted: the commit on qa and developer of the remote and of projects/<repo>, the
# tag on the remote on it, the checkout clean. Prints the pending items, each with the repo; fails when any.
close_repo() {
  local path="$1" tag="$2" sha="$3" src out
  src="$(repo_src "$path")"
  flow_log_open "$root" "$src" "$LOG_NAME" || true
  if out="$(flow_close_check "$src" qa "$sha" --tag "$tag=$sha" && flow_close_check "$src" developer "$sha")"; then
    flow_log close passed "sha=$sha" || true
    return 0
  fi
  printf '%s\n' "$out" | grep '^pending:' | sed "s|^pending: |pending: $path: |"
  flow_log close failed "sha=$sha" || true
  return 1
}

# promote qa <project>...: the promotion (usage).
cmd_promote() {
  local projects=() majors=() plan_args=() untested=" " path project action tag label sha components why src \
  date missing=() rows lines key i major commit
  TESTS=()
  TAGGED=()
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
      --major)
        [ $# -ge 2 ] || die 2 "--major needs a repo"
        majors+=("$(repo_key "$2")")
        shift
        ;;
      -*) die 2 "unknown option: $1" ;;
      *) projects+=("$1") ;;
    esac
    shift
  done
  [ "${#projects[@]}" -gt 0 ] || die 2 "usage: promote qa <project>... (bash scripts/aiwp-cmds.sh promote qa --plan lists them)"
  require_promote_order qa
  trap cleanup EXIT
  SCRATCH="$(mktemp -d "${TMPDIR:-/tmp}/aiwp-flow.XXXXXX")"
  lines="$(flow_py flow-promote.py repos "${projects[@]}")" || exit 1
  # 1. The lock of each repo, then its branches and tags, then the plan.
  while IFS= read -r path; do
    [ -n "$path" ] || continue
    flow_lock "$root" "$(repo_src "$path")" "promote qa" "$LOG_NAME" || exit 1
    LOCKS+=("$FLOW_LOCK")
    FLOW_LOCK=""
  done <<<"$lines"
  while IFS= read -r path; do
    [ -n "$path" ] && fetch_repo "$(repo_src "$path")"
  done <<<"$lines"
  date="$(date -u +%Y-%m-%d)"
  plan_args=(plan --tsv --date "$date")
  for key in ${majors[@]+"${majors[@]}"}; do plan_args+=(--major "$key"); done
  rows="$(flow_py flow-promote.py "${plan_args[@]}" "${projects[@]}")" ||
    die 1 "the promotion stops before anything changes (above); settle it and run /promote qa again"
  # 2. Every repo that gets a version: a test command (or --untested) before anything; then its version commit and its
  # tests, every repo before any push. A version commit a promotion that stopped already tested is not tested again.
  while IFS=$'\t' read -r path project _ action tag label sha components why <&3; do
    case "$action" in promote | push | tag) ;; *) continue ;; esac
    flow_log_open "$root" "$(repo_src "$path")" "$LOG_NAME" || die 1 "could not open the log of $path"
    [ "$action" = promote ] || ! flow_logged tested "sha=$sha" || continue
    test_of "$path" >/dev/null || [[ "$untested" == *" $path "* ]] || missing+=("$path")
  done 3<<<"$rows"
  [ "${#missing[@]}" -eq 0 ] || die 2 "the build and unit tests of each repo to promote: --test <repo>=<command> (or --untested <repo> when it has none) for: ${missing[*]}; nothing changed"
  COMMITS=()
  i=0
  while IFS=$'\t' read -r path project _ action tag label sha components why <&3; do
    i=$((i + 1))
    COMMITS[i]="$sha"
    case "$action" in promote | push | tag) ;; *) continue ;; esac
    src="$(repo_src "$path")"
    flow_log_open "$root" "$src" "$LOG_NAME" || die 1 "could not open the log of $path"
    if [ "$action" = promote ]; then
      major=0
      case " ${majors[*]-} " in *" $path "*) major=1 ;; esac
      commit="$(version_commit "$src" "$sha" "$tag" "$label" "$date" "$major" "$components")" ||
        die 1 "the version commit of $tag could not be made in $path; nothing moved"
      COMMITS[i]="$commit"
      flow_log version "done" "tag=$tag sha=$commit base=$sha" || true
      echo "version: $path: $tag, commit ${commit:0:12} on developer ${sha:0:12} ($why)"
    elif flow_logged tested "sha=$sha"; then
      echo "tests: $path at ${sha:0:12}: passed before this run (its log)"
      continue
    fi
    if test_of "$path" >/dev/null; then
      run_tests "$src" "$path" "${COMMITS[i]}" "$(test_of "$path")"
      flow_log tested "done" "sha=${COMMITS[i]}" || true
    else
      echo "tests: $path: none (--untested: the repo has no build nor unit tests)"
      flow_log tested "done" "sha=${COMMITS[i]} untested=1" || true
    fi
  done 3<<<"$rows"
  # 3. The pushes, in order; then the local refs.
  REPORT=()
  BUILT=()
  i=0
  while IFS=$'\t' read -r path project _ action tag label sha components why <&3; do
    i=$((i + 1))
    src="$(repo_src "$path")"
    flow_log_open "$root" "$src" "$LOG_NAME" || die 1 "could not open the log of $path"
    case "$action" in
      promote | push | tag | done)
        publish_repo "$src" "$path" "$action" "$tag" "${COMMITS[i]}"
        BUILT+=("$path|$tag|${COMMITS[i]}")
        TAGGED+=("$project|$path|$tag")
        REPORT+=("  $path: $tag at ${COMMITS[i]}")
        ;;
      reuse) REPORT+=("  $path: reused $tag at $sha ($why)") ;;
      skip) REPORT+=("  $path: left out ($why)") ;;
    esac
  done 3<<<"$rows"
  # 4. The requests of qa/<project>/ (BR-39).
  local seen=" " entry
  for entry in ${TAGGED[@]+"${TAGGED[@]}"}; do
    project="${entry%%|*}"
    [[ "$seen" == *" $project "* ]] && continue
    seen+="$project "
    publish_requests "$project" "$(project_tags "$project")"
  done
  # 5. The closing check of each repo promoted, then the report.
  missing=()
  for entry in ${BUILT[@]+"${BUILT[@]}"}; do
    IFS='|' read -r path tag sha <<<"$entry"
    close_repo "$path" "$tag" "$sha" || missing+=("$path")
  done
  [ "${#missing[@]}" -eq 0 ] || die 1 "the promotion stands, but the closing check found what is pending (above) in ${missing[*]}: settle it, and /promote qa again goes on from where it stopped"
  echo "closing check: passed"
  echo "promotion done"
  printf '%s\n' ${REPORT[@]+"${REPORT[@]}"}
  record_promoted qa
}

[ $# -ge 1 ] || {
  usage >&2
  exit 2
}
command="$1"
shift
case "$command" in
  --help | -h | help) usage ;;
  promote)
    case "${1:-}" in
      qa | main)
        if [ "${2:-}" = --plan ]; then cmd_plan "$@"; else
          LOG_NAME="promote-$1"
          if [ "$1" = qa ]; then shift && cmd_promote "$@"; else shift && cmd_main "$@"; fi
        fi
        ;;
      --help | -h) usage ;;
      *) die 2 "usage: promote qa|main --plan [<project>...] | promote qa|main <project>... (promote --help)" ;;
    esac
    ;;
  *)
    echo "error: unknown command: $command" >&2
    usage >&2
    exit 2
    ;;
esac
