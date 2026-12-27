#!/usr/bin/env bash
# The promotions of the git flow developer -> qa -> main (/promote) and the fixes of qa and main (/bugfix): the only
# ways qa and main move, and the promotion of custom/ and of the repositories of the POCs and the tools from developer straight to main
# (scripts/lib/flow-direct.sh with scripts/flow-direct.py). It acts on the source repos of projects/ and of custom/
# (never in a clone of .work/clones/, but the way-down merge of a fix), from the state of their remote, with the
# decisions of scripts/flow-promote.py (the plan, the
# changelog), scripts/flow-version.py (the versions) and scripts/git-flow.py (the flow), scripts/flow-production.py (the
# production), scripts/flow-bugfix.py (the fixes) and the libraries of scripts/lib/ (the lock and log, the closing
# check, the tags, the commits, the orders, the production and its cycle close, the fix and its way down, the
# adoption of qa: scripts/lib/flow-adopt.sh with scripts/flow-adopt.py). Called through scripts/aiwp-cmds.sh.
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
       scripts/aiwp-cmds.sh promote main <target>... [--major <target>]...
       scripts/aiwp-cmds.sh bugfix plan|publish|down|analyze|migration <work> ...   (bugfix --help)
       scripts/aiwp-cmds.sh bugfix regularize <repo> <upper> <lower>   (bugfix --help)
       scripts/aiwp-cmds.sh qa <repo> [--at <revision>] [--create]   (qa --help: the adoption of qa)
       (this file: scripts/aiwp-flow.sh)

promote qa --plan [<project>...]
      Read only (it fetches each repo's branches and tags first, git fetch --tags origin). With no project: the
      projects of projects/ with something to promote, each repo with its versions, and the ones left out with why
      (scripts/flow-projects.py). With projects: the plan of their promotion (scripts/flow-promote.py plan): the
      projects they depend on joined by the graph (scripts/flow-deps.py), and per repo, in promotion order, what the
      promotion does: promote <tag> (the next candidate X.Y.Z-rc.N) with the difference its proof covers
      (origin/qa..<tip of developer>), reuse <tag> (nothing new, or a dependency unchanged since its version in use:
      no branch moves, BR-17), the resumption of one that stopped (push, tag, done), left out, or STOP (pending work
      on developer, a state no step matches), with the reason. Exit 1 when it stops.
promote qa <project>...
      The promotion of the last version of developer to qa of every repo of the projects named and of the projects
      they depend on, in dependency order, the root repo of a project last. Inside a Claude Code session it runs only
      when the person typed /promote qa in this session (the UserPromptSubmit hook, scripts/session-title.py, appends
      an "order" line to .history/merge-orders/promote/<session id>): an order for qa, younger than 12 hours and not
      spent by a promotion that ended. A /merge is no such order. Outside Claude Code it runs as below. Then:
      1. Takes the lock of each repo (.work/merges/<repo>/, scripts/lib/flow-lock.sh; another merge or promotion
         running there: refused, naming it), fetches its branches and tags, and computes the plan (above). Pending
         work in any project (a change not committed or a commit not pushed on developer) or a state that matches
         no step stops the whole promotion before anything changes, naming the project and what is pending.
      2. Per repo to promote: the version commit "chore(release): <tag>" on the tip of the remote's developer, made
         without touching the checkout: its CHANGELOG.md with Unreleased released as the candidate (the open cycle
         renamed in place; a project root repo also gets its "Components" table). Then the build of that commit,
         once (--test <repo>=<its build command>, run with bash -c in a temporary worktree of that exact commit,
         .work/release-tests/<repo>/, outside .work/clones/; the tracked files must stay unchanged), or --untested
         <repo> when the repo has no build, said in the report. Every repo is built before any of them is pushed. A
         failing build: nothing moved on qa and nothing is tagged; the fix goes by a fix/<slug> clone opened from
         developer and /merge, then the same promotion again. The test of the difference from the previous qa and the
         review of the integration run on the published candidate, after the push (rules/quality.md "Test levels",
         level 4); a defect they find goes to /bugfix qa from that candidate.
      3. Per repo, in order: the tag is checked first (a tag of that name on another commit, here or on the remote:
         refused, nothing moved); then one atomic push of developer and qa to the version commit (fast-forwards) and
         of the annotated tag on it: a remote that refuses any of them (a protected qa) moves none, and nothing is
         tagged. A remote with no atomic push gets them one ref at a time, the branches first, then the tag, each
         checked on the remote before the next; a stop halfway names what is on the remote, and the same /promote qa
         again skips it and pushes the rest. Then the local developer, qa and tag of projects/<repo> follow. No
         remote: the local refs only.
      4. The requests of the index of custom/ in dev whose sha, in every repository of the git flow of their repos,
         is now in qa move to qa (custom/requests/qa/), in one commit of custom/ "chore(requests): promote <n>
         requests to qa", made in a clone of custom/ on developer of its remote, never in the checkout of custom/
         (scripts/lib/index-driver.sh index_move_open, .work/index-moves/, no hooks, removed at the end), checked by
         index.py shape, then pushed from it to developer of custom/ at once (another session's push meanwhile:
         merged with the index merge driver, pushed once more; still refused: exit 1, the promotion stands, nothing
         changed in custom/, and the same /promote qa moves them). The checkout then only fast-forwards when it has
         nothing uncommitted, else
         an attention: line and it stays as it was. The commits of the checkout not pushed that change only the
         files of the requests it moves (an Execution block committed by path) leave with the move; any other stays
         in the checkout, never pushed. A request with a repository not in qa yet stays in dev (index show <name>
         names the missing ones). No tag is written: index show reads it from git.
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
      difference a repo promoted takes to main (main..<candidate>, the diff the plan of the proof reads, and its
      documents the document proof judges); the references to its dependencies' candidates made final, and its
      lockfiles to regenerate. Exit 1 when it stops.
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
         on the exact commit main gets, in .work/release-tests/<repo>/), or --untested <repo> (no suite: never run, never
         counted passed), named again by every run. Every suite runs, a failing one does not stop the others, the
         results are consolidated ("proof: N passed, M failed, K untested"). A suite passed is reused only by a run
         of the same promotion (its resumption) on the same code, dependencies, command and composition, and said
         with its run; never from an earlier production. Then the document proof of each repo promoted: the *.md
         files that differ from main to the version commit, each in its place, with no reference from it or to it
         broken (scripts/flow-docs.py check), and to its standard (scripts/validate.sh --only markdown on those
         files, in .work/release-tests/<repo>/, the repo's own markdownlint config applying); only what the promotion
         introduced blocks, the pre-existing debt is said (scripts/flow-docs.py standard). Nothing moves on main and
         nothing is tagged while a suite or a document fails; the fix goes by /bugfix qa, then the same production
         again, on the new candidate.
      4. Per repo, dependencies first: the tag checked (a tag of that name on another commit: refused, nothing
         moved), then one atomic push of main (a fast-forward) and the annotated tag, all or none (a remote with no
         atomic push: one ref at a time, main first, each checked on the remote). A remote that refuses it (a
         protected main): nothing
         published, the version commit is pushed to promote-main/<tag> and a pull request opened (gh, or AIWP_GH);
         nothing is tagged, and the same /promote main after its merge tags main, the tags in one atomic push, when
         it holds the tree the proof judged (else it stops).
      5. The cycle close of each repo (scripts/lib/flow-cycle.sh): qa and developer take the final commit, by a
         fast-forward or a close commit "chore(release): close <tag>" whose tree is their own with the candidate
         sections made [X.Y.Z] with exactly the published entries (later ones back to Unreleased) and the references
         made final; one atomic push of both (one ref at a time on a remote with no atomic push). Main stays in qa and qa in developer. A second run changes nothing.
      6. The requests of the index of custom/ in qa whose sha, in every repository of the git flow of their repos,
         is now in main move to main (custom/requests/main/), in one commit "chore(requests): promote <n> requests
         to main" made as in step 4 of promote qa (a request in dev whose code reached qa, left by a promotion that
         stopped, goes to qa first, in its own commit); their review is the skill's, BR-39. Then the closing check
         of each repo (main, the tag, qa, developer, no way down pending, the checkout clean); then "promotion done"
         and per repo its tag and commit.
      Every step reads the state first and goes on from where one stopped: a version commit made and not pushed is
      taken again from the log (.work/merges/<repo>/promote-main.log), a suite passed on that tree is not run
      again, a tag on its commit is kept, a closed branch is left. It deletes no branch or tag and never deploys.
      --lock <repo>=<command>  the command that regenerates the lockfiles of a repo (npm install --package-lock-only).
promote main [--plan] <target>... [--major <target>]...
      <target>: custom, custom/pocs or custom/tools, a repository of the kind custom of the flow (python3 -I
      scripts/git-flow.py table, "Kinds of repository"): developer and main only, no qa. custom/pocs/<name> or
      custom/tools/<name> names its type repository (a line says so), whose promotion releases every item changed
      since its last tag; it is a target of its own only as a legacy item repository (its type not one repository
      yet). --plan: read only,
      after the fetch, the plan of scripts/flow-direct.py; with no target at all, promote main --plan lists them after
      the projects (one with no developer left out, named). The promotion, under the person's /promote main (the
      order, lock, log .work/merges/<repo>/promote-main.log and resumption of a production), from the tip of
      developer straight to main, with no candidate, no qa and no suite of a project (the tests of what changed ran
      at its /merge):
      1. The lock and fetch of each target, and the plan; what it stops on stops everything before anything changes
         (a target with no developer: it has not adopted the flow, aiwp update adopts it first; pending work on
         developer; main not in developer; a tag on another commit).
      2. Per target to promote, made without touching the checkout: the version commit "chore(release): <tag>" on
         the tip of developer, its CHANGELOG.md with Unreleased released as the final [X.Y.Z] - <date> (an empty
         Unreleased gets an entry per commit subject, a patch; none: one is made); the version from the changelog and
         the last tag (scripts/flow-version.py), a major only with --major <target>; the tag in the repository's own
         format, else vX.Y.Z. A type repository: each item changed since its last tag <item>/<tag> (else since main;
         with no tag yet, also one whose <item>/CHANGELOG.md has entries under Unreleased) gets its version the same
         way from <item>/CHANGELOG.md, a major only with --major custom/<type>/<item>, and its tag <item>/vX.Y.Z (its
         own format when its tags have one); one version commit "chore(release): <tag> <tag>..." holds the
         <item>/CHANGELOG.md of each; an item with no change gets no tag, and the plan names each item released and
         each one left out, with why. No item changed: nothing to promote.
      3. Per target: the tags checked (one of that name on another commit: refused, nothing moved), then one atomic
         push of main and developer (fast-forwards) to the version commit and of the annotated tags, all or none (a
         remote that refuses any of them: nothing moved, nothing tagged; one with no atomic push: one ref at a time,
         the branches first, each checked on the remote); then the local main,
         developer and tag follow. No remote: the local refs only. For custom/, the read-only copy of its main the
         container stacks start from, .work/custom-main/, is then made again from that commit
         (scripts/custom-repos.sh main-copy); a failure there is an attention: line, the promotion stands.
      4. The requests of the index of custom/ in dev whose repos are all repositories of custom/ (none of
         projects/: they have no qa) and whose sha is now in main of each move to main (custom/requests/main/), in one
         commit "chore(requests): promote <n> requests to main" made, checked (index.py shape, dev -> main only for
         such a request), pushed and resumed as in step 4 of promote qa; a request with a project in its repos keeps
         the path of the projects (dev -> qa -> main), and one in qa whose code reached main moves with them. Then the
         closing check of each target (main, developer and the tag on the remote and in the repository, the checkout
         clean); then "promotion done" and per target its tags and commit.
      A project of projects/ and a target of custom/ in one call: refused (exit 2), each kind by its own call and
      /promote main. --rc, --test, --untested and --lock are a project's: refused for a target. promote qa with a
      target: refused, it has no qa. Every step reads the state first and goes on from where one stopped: a version
      commit made and not pushed is taken again from the log, a tag on its commit kept, a target already promoted
      only followed locally.

Exit: 0 done; 1 refused, stopped or a closing check that failed (each reason printed); 2 usage error.
Example:
  bash scripts/aiwp-cmds.sh promote qa --plan
  bash scripts/aiwp-cmds.sh promote qa acme --test "acme/billing-api=npm ci && npm run build"
  bash scripts/aiwp-cmds.sh promote main acme --rc acme/billing-api=v1.1.0-rc.2 --test "acme/billing-api=npm ci && npm test"
  bash scripts/aiwp-cmds.sh promote main custom/pocs
USAGE
}

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
for lib in projects.sh flow-merge.sh flow-lock.sh flow-close.sh flow-tag.sh flow-commit.sh flow-pr.sh flow-production.sh flow-cycle.sh \
  flow-direct.sh flow-order.sh flow-bugfix.sh flow-down.sh flow-adopt.sh index-driver.sh; do
  [ -r "$root/scripts/lib/$lib" ] || {
    echo "error: scripts/lib/$lib not found" >&2
    exit 2
  }
  # shellcheck source=/dev/null
  . "$root/scripts/lib/$lib"
done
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
# The route of a finding of the promotion (rules/skills/promote/SKILL.md "What a promotion finds").
AGAIN="fix it by the normal flow, a fix/<slug> clone opened from developer (bash scripts/aiwp-cmds.sh open <work> <repo> --branch fix/<slug>) and /merge, then /promote qa again (it goes on from where it stopped)"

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

# The person's order of a promotion, before anything else (scripts/lib/flow-order.sh): inside Claude Code the session
# must have a /promote for this environment, younger than its time limit and not spent by a promotion that ended. A
# promotion that stopped did not spend it: the same command again goes on under it.
require_promote_order() {
  flow_order_require "$root" promote "$1"
}

# Records that a promotion ended, which spends the order. A failure is said; the promotion stands.
record_promoted() {
  flow_order_note promoted "$1"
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

# Runs the build and unit tests of a repo on one commit (worktree_run); stops when they fail.
run_tests() {
  local src="$1" path="$2" sha="$3" command="$4" rc=0
  echo "tests: $path at ${sha:0:12}: $command"
  worktree_run "$src" "$path" "$sha" "$command" || rc=$?
  [ "$rc" = 0 ] || die 1 "the build of $path failed on ${sha:0:12} (exit $rc); nothing moved on qa and nothing is tagged: $AGAIN"
  echo "tests passed: $path at ${sha:0:12}"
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
      3) die 1 "the remote of $path takes no atomic push, and the push one ref at a time stopped halfway (above: what is on the remote already); tell the human: /promote qa again pushes the rest" ;;
      *) die 1 "the remote of $path refused the push of ${specs[*]##*:} (a protected qa?): nothing moved and nothing is tagged; tell the human (the promotion goes on from here once the remote takes it: /promote qa again)" ;;
    esac
  fi
  flow_log pushed "done" "tag=$tag sha=$sha" || true
  flow_local_destination "$src" developer "$sha" || true
  flow_local_destination "$src" qa "$sha" || true
  git -C "$src" rev-parse -q --verify "refs/tags/$tag" >/dev/null ||
    git -C "$src" update-ref "refs/tags/$tag" "$tagobj" "" ||
    echo "attention: $tag is on the remote, but the local tag of $path could not be made: git -C $path fetch --tags origin"
  flow_log tagged "done" "tag=$tag sha=$sha" || true
  if [ "${#specs[@]}" -eq 0 ]; then
    echo "already promoted: $path: developer and qa at ${sha:0:12}, tagged $tag; nothing pushed"
  else
    echo "promoted: $path: developer and qa at ${sha:0:12}, tagged $tag"
  fi
  return 0
}

# Moves to <qa|main> the requests of the index of custom/ whose code the promotion brought there (index-json part 3,
# BR-3): every request in dev (qa: in qa, for main; main: also in dev, a request of custom/ alone, whose repositories
# have no qa, product-urgent-fixes BR-3) whose sha, in every repository of the git flow of its repos, is in that branch
# of its repository, in one commit "chore(requests): promote <n> requests to <qa|main>" made in a temporary clone of
# custom/ on developer of its remote (index_move_open, scripts/lib/index-driver.sh; the commit by index_promote_commit
# there, checked by index.py shape) and pushed from it to developer of custom/ at once (index_move_publish: another
# session's push meanwhile merged with the index merge driver); the checkout of custom/ gets no commit, and
# only fast-forwards when it has nothing uncommitted (index-moves-in-branch AC-8). Right after the publication: a promotion that stopped before
# it moves nothing, and one that stopped after it moves them when it runs again (its resume), once. A request with a
# repository not there yet stays (index show names it). No custom/ repository or no index: nothing. $2 ("later": the
# move to qa of a production, the move to main right after it) is taken and changes nothing: nothing is left behind
# in the checkout to push.
promote_requests() {
  local to="$1" custom="$root/custom" out rc=0 trailer="" commit line
  [ -d "$custom" ] && [ "$(git -C "$custom" rev-parse --show-toplevel 2>/dev/null)" = "$(cd "$custom" && pwd -P)" ] || {
    echo "attention: custom/ is no git repository: no request moves to $to"
    return 0
  }
  git -C "$custom" cat-file -e HEAD:requests/index.json 2>/dev/null ||
    git -C "$custom" remote get-url origin >/dev/null 2>&1 || return 0
  index_move_open "$custom" "$root/scripts/index.py" "$root/.work/index-moves" ||
    die 1 "the promotion stands, but its requests could not move to $to in custom/ (above): nothing committed there; /promote $to again moves them (it goes on from where it stopped)"
  if ! git -C "$INDEX_MOVE_CLONE" cat-file -e HEAD:requests/index.json 2>/dev/null; then
    index_move_close
    return 0
  fi
  # The Execution blocks of the requests it moves, committed by path in the checkout (/promote main step 3), leave
  # with the move.
  local from=('requests/dev/*.md')
  [ "$to" = qa ] || from+=('requests/qa/*.md')
  index_move_take "${from[@]}" || {
    index_move_close
    die 1 "the promotion stands, but its requests could not move to $to in custom/ (above): nothing committed there; /promote $to again moves them (it goes on from where it stopped)"
  }
  [ -z "${CLAUDECODE:-}" ] || trailer="[#automatic-agent-commit]"
  out="$(index_promote_commit "$INDEX_MOVE_CLONE" "$root/scripts/index.py" "$INDEX_MOVE_CLONE" "$to" "$root" "$trailer")" || rc=$?
  case "$rc" in
    0) ;;
    3)
      index_move_close
      echo "requests to $to: none reached (each one in $(if [ "$to" = qa ]; then echo dev; else echo "qa, or in dev for a request of custom/ alone,"; fi) waits for a repository: bash scripts/aiwp-cmds.sh index reached $to)"
      return 0
      ;;
    *)
      index_move_close
      die 1 "the promotion stands, but its requests could not move to $to in custom/ (above): nothing committed there; /promote $to again moves them (it goes on from where it stopped)"
      ;;
  esac
  commit="${out%%$'\n'*}"
  echo "requests to $to: committed in custom/ $(git -C "$INDEX_MOVE_CLONE" rev-parse --short "$commit") chore(requests): promote $(printf '%s\n' "$out" | grep -c '^request:') requests to $to"
  while IFS= read -r line; do
    case "$line" in request:*) echo "  $line" ;; esac
  done <<<"$out"
  rc=0
  index_move_publish "$root/scripts/index.py" custom/ || rc=$?
  index_move_close
  [ "$rc" -eq 0 ] ||
    die 1 "the promotion stands, but the move of its requests to $to was not pushed to custom/ (above): nothing changed there; /promote $to again moves them (it goes on from where it stopped)"
}

# promote <qa|main> --plan [<project>...]: read only, after a fetch. The repositories of custom/ (the kind custom of
# the flow) have no qa: promote main --plan <target> plans them (scripts/lib/flow-direct.sh), and with no target their
# listing follows the projects'.
cmd_plan() {
  local to="$1" repos path rc=0
  shift 2
  if [ $# -eq 0 ]; then
    while IFS= read -r path; do
      [ -n "$path" ] && fetch_repo "$root/$path"
    done < <(projects_repos "$root")
    flow_py flow-projects.py --to "$to" || rc=$?
    [ "$to" = qa ] || [ "$rc" != 0 ] || direct_plan || true
    return "$rc"
  fi
  if direct_targets "$@"; then
    [ "$to" = main ] || die 2 "a repository of custom/ has no qa: it goes from developer straight to main, promote main --plan $*"
    direct_plan "$@"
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
  [ "${#missing[@]}" -eq 0 ] || die 2 "the build of each repo to promote: --test <repo>=<its build command> (or --untested <repo> when it has none) for: ${missing[*]}; nothing changed"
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
      flow_log untested "done" "sha=${COMMITS[i]}" || true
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
  # 4. The requests whose code is now in qa move to qa in custom/ (index-json part 3, BR-3).
  local entry
  promote_requests qa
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
          if [ "$1" = qa ]; then
            shift
            ! direct_targets "$@" || die 2 "a repository of custom/ has no qa: it goes from developer straight to main by /promote main (promote main <target>)"
            cmd_promote "$@"
          else
            shift
            if direct_targets "$@"; then cmd_direct "$@"; else cmd_main "$@"; fi
          fi
        fi
        ;;
      --help | -h) usage ;;
      *) die 2 "usage: promote qa|main --plan [<project>...] | promote qa|main <project>... (promote --help)" ;;
    esac
    ;;
  bugfix)
    sub="${1:-}"
    shift || true
    case "$sub" in
      plan) cmd_bugfix_plan "$@" ;;
      publish) cmd_bugfix_publish "$@" ;;
      down) cmd_bugfix_down "$@" ;;
      analyze) cmd_bugfix_analyze "$@" ;;
      regularize) cmd_bugfix_regularize "$@" ;;
      migration) cmd_bugfix_migration "$@" ;;
      --help | -h | help) bugfix_usage ;;
      *) die 2 "usage: bugfix plan|publish|down|analyze|migration <work> ..., bugfix regularize <repo> <upper> <lower> (bugfix --help)" ;;
    esac
    ;;
  qa) cmd_qa "$@" ;;
  *)
    echo "error: unknown command: $command" >&2
    usage >&2
    exit 2
    ;;
esac
