#!/usr/bin/env bash
# The only ways into projects/ besides /promote and /bugfix (promote and bugfix of scripts/aiwp-cmds.sh): the gate (a
# clone of .work/clones/ into the permanent branch its type gives, scripts/git-flow.py), the Terraform apply from main,
# the steps of /normalize-projects (developer, checkpoint, bring) and of /import-workspace (bring, bring-branch). Called
# through scripts/aiwp-cmds.sh.
# shellcheck source-path=SCRIPTDIR
set -euo pipefail

# Prints the command reference.
usage() {
  cat <<'USAGE'
Usage: scripts/aiwp-cmds.sh gate | apply | developer | checkpoint | bring | bring-branch ...
       (this file: scripts/aiwp-gate.sh)

gate <work>/<clone> [--test "<command>" | --docs-only | --untested] [--item-test <item>=<command>]...
      Phase 1, checks. The destination is the one the type of the branch gives (python3 -I scripts/git-flow.py base:
      developer for <type>/<slug>, qa for fix-qa/<slug>, main for fix-main/<slug>, before the adoption main), never
      chosen here; a clone whose recorded base (the base of its record, bash scripts/aiwp-cmds.sh record) is not it,
      opened by an older flow, is refused with the way out (close <work> --discard, then open again: its commits stay
      on the remote branch). A work whose request
      (open --request) has more than one step and a step not done is refused before anything changes, naming the steps
      left and the next one, which /request runs (index.py steps-left): the work enters only after its last step;
      phase 2 refuses it the same way, before the person's order is read. The kind of the source
      repo (git-flow.py kind) gives the types it takes: custom/, a POC or a tool with developer enters developer, never
      main, and main moves only by /promote main <target>. In the source repo
      (projects/<repo>, clean, and on the destination, or on developer when the destination is qa or main): fast-forward
      the destination to the remote. Prints the state of the project (scripts/aiwp-project-state.sh): with no marker,
      out of date or a way down pending, an attention: line, never a failure. The merge lock, before anything changes:
      the branch brings only its own commits, nothing of another permanent branch (git-flow.py check-merge: a fix-qa/
      carrying a commit of developer, or a branch that merged qa in, is refused, a merge commit included). In the
      clone: merge the updated destination into the branch and push it (refused first, merging nothing, when a path
      changed on either side has the attribute merge=aiwp-index of the index and the clone's merge.aiwp-index.driver
      is not configured: git would merge it as plain text; the message names the configuration and aiwp-cmds.sh open,
      which writes it; then index.py check on the data root of each such index the branch brings in, a failure
      refuses: python3 -I -B scripts/index.py --help, "The merge driver"); run the
      test command of the difference (--test: the build and the tests scripts/execute-before-commit.sh names with the
      base, required unless every changed file is documentation and --docs-only is given; a legacy item repository
      of an older workspace, custom/<type>/<name>: the command of its README "How to test", narrowed the same way); a
      clone of the repository of a type (custom/pocs, custom/tools) runs the test of each item the difference
      touches (python3 -I -B scripts/type-repo.py touched: the first folder of each changed path), a difference in
      several items being no refusal: each item's command is --item-test <item>=<command> when given (repeatable),
      else the first fenced block under "## How to test" of its README (type-repo.py test-command); every command
      is resolved first, and an item with none refuses before any test runs, naming it and the way out (a block of
      comments alone, the placeholder of scripts/init-repo.sh, is none; only an item new in the range with it is not
      refused: "SKIP tests: custom/<type>/<item>: new, its \"## How to test\" still holds the placeholder", never
      passed); then each runs in <clone>/<item>/ ("tests: custom/<type>/<item>: <command>", passed or FAILED), all of them, any failure
      refusing; an item the branch removes is skipped (SKIP tests: ... removed by the branch), the root files (the
      index, the .gitignore) have no test, only root files changed is "SKIP tests: only the root of custom/<type>
      changed"; --test there is an extra test at the clone root after the item tests, never a replacement;
      --item-test naming an item the difference does not touch, or given with --docs-only or --untested or outside
      such a clone, is a usage error (exit 2); a clone of custom/ itself with no --test runs
      the tests of what changed by kind instead: an index of requests, plans or the archive, its index.py check (the
      one above); the rules configuration (rules-config.json, my-rules/, rules/), the build of
      scripts/rules-config.py on the clone, each of its warnings a WARNING (an invalid configuration never fails it);
      a container stack (a file of my-dockers/<stack>/, its folder still holding a compose.yaml),
      scripts/my-docker.py check on the clone: its variables against its .env.example, docker compose config with it,
      and the rule of a stack (host paths inside its folder, written relative; name: my-dockers-<stack>), a failure
      refuses like a failing test, no docker on the machine a WARNING that it was not tested; before them, a clone of
      custom/ whose branch adds or changes a file under the old my-docker/ is refused, naming aiwp docker-fix (a
      removal, the rename to my-dockers/, passes);
      a path of no such kind, none; run
      scripts/validate.sh --path <clone>: first its secrets check alone (gitleaks and trivy's secret scanner; a
      failure refuses: a secret, or a tracked .env or local.settings.json, is a hard rule, rules/security.md), then
      every other check (--skip secrets; vuln is then the vulnerability scanner only), whose failures are warnings,
      not refusals: one "WARNING: <what> — <why> — <what the person can do>" line per failed check, printed at the
      end and written under "## Warnings" of the audit, for /merge to list; validate.sh that exits 2 or fails with
      no FAIL line (it could not run) still refuses. Refuse env files and secrets in
      base..HEAD; write the audit of what leaves the base (deleted or renamed-away files, removed or disabled tests,
      destructive SQL, infra and dependency changes, large deletions, the warnings) to .work/clones/<work>/gate-<clone>.md.
      The tests and checks must leave the tracked files unchanged. On success records the checked sha, writes the
      phase1 line of the log of the merge (.work/merges/<repo>/<branch>.log, scripts/lib/flow-lock.sh) and prints
      the merge command.
      The normalization (/normalize-projects, branch feat/ai-workspace-migration, or
      feat/ai-workspace-migration-<x>-<y>-<z> for a later version) is judged on what the branch adds,
      because what is there today is reported, never fixed by it: the project must need it (state none or out of date;
      a -x-y-z suffix names a pending migration); line 1 of README.md must be the marker of this workspace VERSION;
      the branch may add or change only documentation, images, .gitignore and the sample .env (deletions are
      allowed); validate.sh runs only its lint
      checks, only on the files the branch changed, and their failures are warnings as above; the secret check is the
      scan of the commits the branch adds
      (their added lines: a new secret or env file still fails, one already in the base does not); --untested is
      accepted when the person chose to go on without running the branch, and the audit says so.
gate --merge <work>/<clone> <sha>
      Phase 2, merge, into the destination of phase 1 only. Only the sha phase 1 passed, still the clone's HEAD and on
      the remote, and only when the destination did not move; the merge lock again, on that sha. One operation at a
      time per repository: the lock of .work/merges/<repo>/ (scripts/lib/flow-lock.sh); another one running there
      is refused, naming it. Pushes the sha to the destination of the remote (a fast-forward; a refused push changes
      nothing; the way down of a production fix into a protected qa: the sha pushed to bugfix-qa/<its branch, / as ->
      and a pull request of it opened, gh or AIWP_GH, scripts/lib/flow-pr.sh, and the same gate --merge after its
      merge goes on from the tip of qa that holds it, then deletes that branch too, its sha recorded), then moves the local destination (a merge --ff-only when it is checked out, else the ref; one that
      cannot follow, a lock file in the checkout, is an attention: line naming what blocks it, and the merge goes on);
      then records in the log the shas a way down or a resumption needs (the branch, its tip, the destination before
      and after), and only then deletes the work branch from the remote, the normalization branch included (its sha is
      in the log; its checkpoint tags stay). Then destroys the clone's Docker copy groups (aiwp-cmds.sh
      _destroy-copies: by label, agent_ names only; a failure is reported and the merge stands). A fix on qa or main
      leaves a way down pending (attention: line; /bugfix takes it down). Last, the closing check
      (scripts/lib/flow-close.sh): the sha on the destination of the remote and of projects/<repo>, its checkout
      clean, the work branch gone, the clone with nothing beyond the sha and no file never added, the shas recorded;
      it prints "closing check: passed", or each "pending: <what>" and exits 1 (the merge stands: settle what it
      names). It acts from the state, so the same phase 2 again goes on from where one stopped: the destination of the
      remote already at the sha, it resumes ("resumed:"; the local destination, the shas recorded, the work branch off
      the remote, the closing check, each only if not done yet), under the same order; at the sha and moved past it
      since, it stops and changes nothing (tell the human); moved to anything else, it is refused as moved after phase
      1. The record of phase 1 stays until the closing check passes. No tag, no promotion, no publication. The review
      against the request and the human's answers happen between the two phases.
      The person's order, first of all: inside a Claude Code session (CLAUDECODE set, or Claude Code among the
      processes above: python3 -I scripts/git-flow.py session; when that test cannot answer, it is one) it runs only
      when the person typed /merge in this session (CLAUDE_CODE_SESSION_ID): the UserPromptSubmit hook
      (scripts/session-title.py) appends an "order" line to .history/merge-orders/<session id>, followed by a "cover"
      line per clone the session had ready when the person typed it (scripts/session-clones.py: owned by the session,
      the session of its record, and a commit ahead of origin/<its base>), and a phase 2 that merges appends a "merged"
      line there.
      It needs an order newer than the last merge, not newer than phase 1, because /merge runs phase 1 itself: the
      order always comes first. One /merge covers the clones of its cover lines, of every work, each merged once; a
      clone not among them (another session's, one opened or taken over after the order, one with no commit ahead
      then) is refused as not covered, and a clone already merged under it is refused, both needing a new /merge. The
      sha of a cover line is a record only: the sha merged is the one phase 1 passed, so a covered clone that phase 1
      checks again (its destination moved by another covered clone) still enters. An order with no cover line (an
      older hook, a listing that failed) covers the clones of one work, the first it merges, each once. The order
      expires after 12 hours (MERGE_ORDER_TTL), or earlier when gate --end-order ends it. /merge takes no parameter:
      an order typed with one is refused. Refused with no session id or no such order. Outside Claude Code (the person
      in a terminal) it runs as above.
      By the type of the branch: a fix-qa/ or fix-main/ clone never enters here (refused before anything: it enters
      qa or main with its version and tag through bash scripts/aiwp-cmds.sh bugfix publish <work>, under /bugfix
      --merge); a way-down clone (fix-qa-<sha>/, fix-main-<sha>/, opened by bugfix down) enters developer or qa here,
      with no review, under the person's /bugfix --merge (scripts/lib/flow-order.sh:
      .history/merge-orders/bugfix/<session id>; one naming a work orders that fix only), never under a /merge or a
      /bugfix qa|main,
      and then names the next step of the fix: bash scripts/aiwp-cmds.sh bugfix down <work of the fix>. Its tags go
      in the same push as the destination (atomic, or one ref at a time on a remote with none), from the version
      file bugfix down wrote (.work/merges/<repo>/<branch, / as _>.version): into qa the new candidate the step
      made (annotated, its message naming the fix; its section must be in the CHANGELOG.md of the sha), into the
      lowest permanent branch of the table (developer) the descent tag down/<the version tag the step carries>,
      never a version tag; each checked first (on another commit: refused, nothing changed), one already on the
      remote on that commit skipped, and named by the closing check. A protected qa: the tags go after the merge of
      its pull request, by the same gate --merge; one merged by a squash (qa holds the step's tree, not its commit)
      also gets the descent tag of the version the step carries, on the commit qa took: the way down is read from
      that tag from then on, never from the content. A descent tag a commit the sha holds already carries (that
      squash, when the next step carries the same version) is kept there, never made again. A new candidate of qa
      prints "homologation: restarts on <tag>".
gate --end-order
      Ends the last /merge of this session (CLAUDE_CODE_SESSION_ID): appends an "ended" line to
      .history/merge-orders/<session id>, after which no clone enters under that order (a new /merge is needed); the
      resumption of a merge it already made still goes on. It can only restrict: it never creates an order nor
      writes a file that does not exist. With no session id, no order file or an order already ended, it changes
      nothing and says so (exit 0).
developer <repo> [--create]
      Brings projects/<repo> to developer, for /normalize-projects: needs a remote (none: fails, the person creates
      the repository first) and a clean checkout; a checkout on another branch is switched only when that branch has
      nothing the remote lacks. developer not on the remote: fails, unless --create, which pushes the local developer,
      else main of the remote, as developer. Only after the person confirms.
checkpoint <repo> [--date <yyyy-mm-dd>]
      The return point of /normalize-projects, before any change: on projects/<repo> (clean, on developer, both bases
      updated from the remote), annotated tags ai-workspace-migration/<date>/developer and .../main on their heads,
      then pushed to the remote. A tag that exists on another commit, here or on the remote, is never moved: it
      fails. Only after the person confirms.
bring <git-url | folder> <path relative to projects/>
      For /normalize-projects --from: clones a project into projects/<path>. A folder (outside the workspace) keeps
      every local branch and tag, its origin becomes the folder's own origin remote (none: no remote, reported), and
      what a clone cannot carry is reported: uncommitted files (names only), stashes, local commits that remote lacks (per branch: not on the remote, or N commit(s) the remote does not have).
      The checkout ends on developer, else main. An existing projects/<path> is refused, but an empty folder (the
      checkout of a parent repo that tracks the nested one as a gitlink).
      A folder with missing objects (a snapshot taken while git wrote in it; a clone made with --shared or --reference
      whose objects/info/alternates names a folder that is gone, named in an attention: line): every branch and tag
      whose objects are complete is brought, by name, and each one that is not is named ("not brought, a missing
      object in it or in its history: <refs>"); with no complete branch it fails, saying so, and leaves nothing.
      Also a step of /import-workspace (scripts/workspace-import.py). The source is only read: its own filters and
      fsmonitor never run.
bring-branch <folder> <repo> <ref> <branch>
      For /import-workspace: fetches one commit of a local repository outside the workspace (a worktree or a work
      clone of an older workspace) into projects/<repo> as the new local branch <branch>: <ref> is a branch of the
      folder, HEAD (a detached worktree) or the full sha a branch or HEAD of the folder points at. The folder may be
      the own git folder of a linked worktree, <repo>/.git/worktrees/<name>: a worktree moved with its workspace,
      whose .git file names a path that is gone. Refused when <branch> exists in projects/<repo> or is no valid
      branch name, and when <ref> points to a missing object or misses one in its history, saying so. Never touches
      the folder nor the checkout of projects/<repo>, never pushes. The folder's own filters, fsmonitor and hooks
      never run.
apply <repo> <module folder>
      Phase 1: in a temporary worktree of main (equal to the remote) under .work/clones/_apply/, terraform init and plan
      -out, prints the plan and the apply command, and records it as the latest plan of that module. Changes nothing
      in the cloud; projects/<repo> stays on developer.
apply <repo> <module folder> --apply <plan file>
      Phase 2: only the latest plan shown for that module, unchanged (sha256), from the same main commit; terraform
      apply of that plan file in a new temporary worktree of main. Only on the human's request, confirmed before it
      runs.

<repo>: a repo folder relative to projects/, at any depth, a repo inside another one included (billing/billing-api,
where billing/ may be a repo itself); a path belongs to the nearest .git above it. bring may put a project inside a
repo. A clean checkout: git status shows nothing but the repos inside it, ignored by it or not, and the commits of
the ones it tracks as gitlinks.

Terraform runs on the host when it is on PATH, else in the workspace Docker toolbox with the ARM_* and TF_VAR_*
variables of the environment (the image has no az CLI). AIWP_TERRAFORM replaces it (tests).
Exit: 0 ok; 1 refused or failed; 2 usage error.
USAGE
}

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
work_root="$root/.work/clones"
cmds="$root/scripts/aiwp-cmds.sh"
[ -r "$root/scripts/lib/projects.sh" ] || { echo "error: scripts/lib/projects.sh not found" >&2; exit 2; }
# shellcheck source=lib/projects.sh
. "$root/scripts/lib/projects.sh"
# The home of the container stacks in a clone of custom/, and the legacy one: a branch that adds or changes a file
# there is refused (aiwp docker-fix moves it); its removal, the rename itself, passes.
STACKS_DIR=my-dockers
STACKS_LEGACY_DIR=my-docker
# The branch of /normalize-projects: the first one, or the one of a later version when that one is on the remote.
NORMALIZATION_RE='^feat/ai-workspace-migration(-[0-9]+-[0-9]+-[0-9]+)?$'
# The checks of validate.sh that judge only the files they are given; the others judge the whole tree.
LINT_CHECKS="shell,dockerfile,markdown,mermaid,python,typescript"
# The only files a normalization adds or changes: documentation, its images, .gitignore and the sample .env. Deleting
# a file (an instruction file whose content moved) is allowed and listed in the audit; code, infrastructure and
# dependencies are an ordinary request's.
NORMALIZATION_FILES_RE='(\.(md|mmd|png|jpe?g|gif|svg|webp)|(^|/)\.gitignore|(^|/)([^/]*\.)?env\.(example|sample))$'
# The person's orders to merge, one file per Claude Code session, written by the UserPromptSubmit hook
# (scripts/session-title.py, an "order" line per /merge typed) and by phase 2 (a "merged" line per merge). The session
# id names the file, so it is a plain name: the same pattern as the hook's.
MERGE_ORDERS="$root/.history/merge-orders"
SESSION_ID_RE='^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$'
REFUSED_ORDER="refused: the merge happens only when the person types /merge in this session"
# An order older than this many seconds is spent: a /merge typed hours ago, refused or declined, is no order now.
MERGE_ORDER_TTL=43200
ORDER_FILE=""
# The sha of the merge the last order already made of this clone (require_merge_order): only its resumption may run.
ORDER_USED=""
# The clone a phase names and the record of its work branch (clone_path), read once per phase.
CLONE=""
CLONE_RECORD=""
# The WARNING lines of a phase 1 (validate_warn), one per line: printed at its end and written into its audit.
WARNINGS=""
# The commands of --item-test <item>=<command> (a clone of the repository of a type), one entry each.
ITEM_TESTS=()

# Prints an error and exits with the given code.
die() {
  local code="$1"
  shift
  echo "error: $*" >&2
  exit "$code"
}

# Prints the physical path of a folder, or fails.
physical() {
  (cd "$1" 2>/dev/null && pwd -P)
}

# Resolves <work>/<clone> to a clone made by aiwp-cmds.sh open, or exits 1: CLONE, its physical path, and
# CLONE_RECORD, the record of its work branch (record_key reads it). A clone is one when bash scripts/aiwp-cmds.sh
# record <work>/<clone> gives its record with a source; an older core's aiwp.* record is adopted on that first read.
clone_path() {
  local path
  path="$(physical "$work_root/${1#.work/clones/}")" || die 1 "not found: $1"
  case "$path/" in "$work_root"/*/*/) ;; *) die 1 "refused: $1 is not a clone under .work/clones/<work>/" ;; esac
  CLONE_RECORD="$(bash "$cmds" record "$(basename "$(dirname "$path")")/$(basename "$path")")" &&
    [ -n "$(record_key source)" ] || die 1 "not a clone made by aiwp-cmds.sh open: $1"
  CLONE="$path"
}

# Prints the value of <key> in CLONE_RECORD (the key=value lines of aiwp-cmds.sh record; branch is the branch the
# record is under), nothing when it holds none.
record_key() {
  printf '%s\n' "$CLONE_RECORD" | awk -v key="$1=" 'index($0, key) == 1 { print substr($0, length(key) + 1); exit }'
}

# Resolves a repo of projects/ (relative path), or exits 1.
project_repo() {
  local src
  case "$1" in /* | *..* | '') die 2 "<repo> is a folder relative to projects/: $1" ;; esac
  src="$(physical "$root/projects/$1")" || die 1 "repo not found: projects/$1"
  [ "$(git -C "$src" rev-parse --show-toplevel 2>/dev/null)" = "$src" ] || die 1 "not the root of a git repo: projects/$1"
  echo "$src"
}

# Fails unless the checkout of a source repo has no change. A repo inside it, ignored or not, is not a change of it
# (projects_changes): any layout of projects/ passes.
require_clean() {
  local changes
  changes="$(projects_changes "$1")" || die 1 "git status failed in ${1#"$root"/}: tell the human"
  [ -z "$changes" ] || die 1 "${1#"$root"/} has changes in its checkout; nobody edits projects/: tell the human"
}

# Fails unless a repo checkout has no change and is on the given branch.
require_clean_on() {
  local repo="$1" branch="$2" current
  require_clean "$repo"
  current="$(git -C "$repo" symbolic-ref -q --short HEAD || echo detached)"
  [ "$current" = "$branch" ] || die 1 "${repo#"$root"/} is on $current, not $branch: tell the human"
}

# Brings a local branch of the source repo to its remote by fast-forward (no remote: nothing to do). A branch that is
# not checked out and is ahead of its remote branch only with commits the remote holds on other branches (a local main
# whose work developer already carries) is realigned to the remote branch: nothing is lost. A branch with commits the
# remote does not have (checked out or not) fails, saying whether it is ahead or diverged; so does a remote that lacks
# the branch.
sync_branch() {
  local repo="$1" branch="$2" ahead behind
  git -C "$repo" remote get-url origin >/dev/null 2>&1 || return 0
  timeout 120 git -C "$repo" fetch -q origin "$branch" || die 1 "could not fetch $branch of ${repo#"$root"/} from the remote"
  git -C "$repo" rev-parse -q --verify "refs/remotes/origin/$branch" >/dev/null ||
    die 1 "the fetch of $branch of ${repo#"$root"/} left no origin/$branch (a fetch refspec that skips it?): tell the human"
  if ! git -C "$repo" rev-parse -q --verify "refs/heads/$branch" >/dev/null; then
    git -C "$repo" branch -q --no-track "$branch" "refs/remotes/origin/$branch" || die 1 "could not create $branch of ${repo#"$root"/} from the remote"
    return 0
  fi
  ahead="$(git -C "$repo" rev-list --count "refs/remotes/origin/$branch..refs/heads/$branch")"
  behind="$(git -C "$repo" rev-list --count "refs/heads/$branch..refs/remotes/origin/$branch")"
  [ "$ahead" != 0 ] || [ "$behind" != 0 ] || return 0
  if [ "$ahead" = 0 ]; then
    if [ "$(git -C "$repo" symbolic-ref -q --short HEAD)" = "$branch" ]; then
      git -C "$repo" merge -q --ff-only "origin/$branch" || die 1 "$branch of ${repo#"$root"/} could not fast-forward to the remote: tell the human"
    else
      git -C "$repo" fetch -q . "origin/$branch:$branch" || die 1 "$branch of ${repo#"$root"/} could not fast-forward to the remote: tell the human"
    fi
    return 0
  fi
  if [ "$(git -C "$repo" symbolic-ref -q --short HEAD)" = "$branch" ]; then
    [ "$behind" != 0 ] || die 1 "$branch of ${repo#"$root"/} is checked out $ahead commit(s) ahead of origin/$branch: tell the human (push them, or move them to a branch)"
  else
    # Whether its commits are on the remote is judged on the remote's live branches: a pruning fetch drops the
    # tracking refs of branches deleted there, so a stale ref never vouches for a commit.
    timeout 120 git -C "$repo" fetch -q --prune origin || die 1 "could not fetch from the remote of ${repo#"$root"/}"
    if [ -z "$(git -C "$repo" rev-list -n 1 "refs/heads/$branch" --not --remotes=origin)" ]; then
      git -C "$repo" update-ref "refs/heads/$branch" "refs/remotes/origin/$branch" "$(git -C "$repo" rev-parse "refs/heads/$branch")" ||
        die 1 "could not realign $branch of ${repo#"$root"/} to the remote"
      echo "realigned: $branch of ${repo#"$root"/} to origin/$branch (its local commits are all on the remote)"
      return 0
    fi
  fi
  if [ "$behind" = 0 ]; then
    die 1 "$branch of ${repo#"$root"/} is $ahead commit(s) ahead of the remote, with commits the remote does not have: tell the human (push them, or move them to a branch)"
  fi
  die 1 "$branch of ${repo#"$root"/} diverged from the remote ($ahead ahead, $behind behind): tell the human"
}

# The path of a source repo to show: projects/<repo>, or custom.
shown() {
  printf '%s\n' "${1#"$root"/}"
}

# Loads the libraries of the two phases of the gate (scripts/lib/): flow-merge.sh (destination, merge lock, move,
# deletion), flow-lock.sh (the lock and log of a repository), flow-close.sh (the closing check), flow-order.sh (the
# /bugfix order of a way down). The other commands never need them.
load_flow_libs() {
  local f
  for f in flow-merge.sh flow-lock.sh flow-close.sh flow-order.sh index-driver.sh; do
    [ -r "$root/scripts/lib/$f" ] || die 1 "scripts/lib/$f not found"
    # shellcheck source=/dev/null
    . "$root/scripts/lib/$f"
  done
}

# Loads the pull-request route of a protected qa or main (scripts/lib/flow-pr.sh, with the push of
# scripts/lib/flow-commit.sh), only for a merge into one of them.
load_pr_libs() {
  local f
  for f in flow-commit.sh flow-pr.sh; do
    [ -r "$root/scripts/lib/$f" ] || die 1 "scripts/lib/$f not found"
    # shellcheck source=/dev/null
    . "$root/scripts/lib/$f"
  done
}

# Loads what the merge of a way-down step of /bugfix needs besides (scripts/lib/): flow-commit.sh (push_refs, the
# branch and its tags in one push) and flow-tag.sh (the tags checked and made, the step's version file).
load_down_libs() {
  local f
  for f in flow-commit.sh flow-tag.sh; do
    [ -r "$root/scripts/lib/$f" ] || die 1 "scripts/lib/$f not found"
    # shellcheck source=/dev/null
    . "$root/scripts/lib/$f"
  done
}

# Writes the audit of base..HEAD of a clone, in Markdown, to the given file.
write_audit() {
  local clone="$1" range="$2" out="$3" f n
  {
    echo "# Gate audit: ${clone#"$work_root"/}"
    echo
    echo "- Range: \`$range\` ($(git -C "$clone" rev-list --count "$range") commits)"
    echo "- Generated at: $(date '+%Y-%m-%d %H:%M:%S %z')"
    echo
    echo "## Deleted files"
    echo
    git -C "$clone" diff --no-renames --name-only --diff-filter=D "$range" | sed 's/^/- /' | grep . || echo "none"
    echo
    echo "## Removed or disabled tests"
    echo
    git -C "$clone" diff --no-renames --name-only --diff-filter=D "$range" |
      grep -E '(^|/)(tests?|__tests__|spec)(/|$)|[._-](test|spec)\.[a-z]+$|_test\.go$|Tests?\.cs$' | sed 's/^/- deleted test file: /' || true
    git -C "$clone" diff --no-renames -U0 --no-color "$range" | awk '
      /^--- / { old = substr($0, 7); next }
      /^\+\+\+ / { file = ($0 == "+++ /dev/null") ? old : substr($0, 7); next }
      /^-[^-]/ && /(^-[[:space:]]*(it|test|describe)\(|def test_|func Test|\[Fact\]|\[Test\]|\[Theory\]|@Test)/ { removed[file]++ }
      /^\+[^+]/ && /(\.skip\(|(^|[^[:alnum:]_])x(it|describe)\(|\.only\(|@Disabled|@Ignore|\[Ignore|pytest\.mark\.skip|t\.Skip\()/ { disabled[file]++ }
      /^-[^-]/ && /(expect\(|assert|Assert\.)/ { asserts_out[file]++ }
      /^\+[^+]/ && /(expect\(|assert|Assert\.)/ { asserts_in[file]++ }
      END {
        for (f in removed) printf "- %s: %d test case(s) removed\n", f, removed[f]
        for (f in disabled) printf "- %s: %d test(s) disabled (skip, only, ignore)\n", f, disabled[f]
        for (f in asserts_out) if (asserts_out[f] > asserts_in[f] + 0) printf "- %s: %d fewer assert(s)\n", f, asserts_out[f] - asserts_in[f]
      }' | sort
    echo
    echo "## Destructive SQL and migrations"
    echo
    git -C "$clone" diff -U0 --no-color "$range" | awk '
      /^\+\+\+ / { file = substr($0, 7); next }
      /^\+[^+]/ && toupper($0) ~ /(DROP[[:space:]]+(TABLE|COLUMN|DATABASE|SCHEMA|INDEX)|TRUNCATE|DELETE[[:space:]]+FROM|ALTER[[:space:]]+TABLE.*DROP|DROPCOLUMN|DROPTABLE)/ { print "- " file ": " substr($0, 2, 160) }'
    git -C "$clone" diff --name-only "$range" | grep -Ei '(^|/)migrations?/|\.sql$' | sed 's/^/- changed migration: /' || true
    echo
    echo "## Infrastructure"
    echo
    git -C "$clone" diff --name-status "$range" |
      grep -Ei '\.(tf|tfvars|hcl)$|(^|[/[:space:]])(docker-)?compose[^/]*\.ya?ml$|(^|[/[:space:]])Dockerfile[^/]*$|(^|[/[:space:]])(k8s|kubernetes|helm|deploy)/|\.bicep$' | sed 's/^/- /' || true
    echo
    echo "## Dependencies"
    echo
    git -C "$clone" diff --name-only "$range" |
      { grep -E '(^|/)(package\.json|go\.mod|requirements[^/]*\.txt|pyproject\.toml|Cargo\.toml|[^/]*\.csproj|Directory\.Packages\.props|pom\.xml|build\.gradle(\.kts)?)$' || true; } |
      while IFS= read -r f; do
        n="$(git -C "$clone" diff -U0 "$range" -- "$f" | grep -c '^-[^-]' || true)"
        echo "- $f: $n line(s) removed or replaced"
      done
    echo
    echo "## Sample configuration"
    echo
    git -C "$clone" diff -U0 --no-color "$range" -- '*.env.example' '*.env.sample' '*appsettings*.json' | awk '
      /^\+\+\+ / { file = substr($0, 7); next }
      /^-[^-]/ { line = substr($0, 2); if (line !~ /[=:]/) { print "- " file ": removed a line with no key (never copied here)"; next } sub(/[[:space:]]*[=:].*/, "", line); print "- " file ": removed the line of " substr(line, 1, 80) " (its value is never copied here)" }'
    echo
    echo "## Large removals (more than 200 lines in one file)"
    echo
    git -C "$clone" diff --numstat "$range" | awk '$2 != "-" && $2 > 200 { print "- " $3 ": -" $2 " +" $1 }'
  } >"$out"
}

# Prints yes when every changed file of the range is documentation. In a clone of custom/ itself (index=1), the
# index.json of each collection at its root (requests/, plans/, archive/; paths relative to the clone, custom/'s root)
# counts too: the plans and requests a /draft-prompt or /new-request clone saves move their entries with them, and
# phase 1 runs the index check on the merged state before this. Any other index.json is not documentation.
docs_only() {
  local clone="$1" range="$2" index="${3:-0}" f
  while IFS= read -r f; do
    case "$f" in
      *.md | *.mmd) ;;
      requests/index.json | plans/index.json | archive/index.json) [ "$index" = 1 ] || { echo no; return; } ;;
      *) echo no; return ;;
    esac
  done < <(git -C "$clone" diff --no-renames --name-only "$range")
  echo yes
}

# Fails unless line 1 of README.md at a commit of the clone is the marker of this workspace's VERSION.
require_marker() {
  local clone="$1" sha="$2" want line
  want="<!-- AI-WORKSPACE-PROJECT $(tr -d '[:space:]' <"$root/VERSION") -->"
  line="$(git -C "$clone" show "$sha:README.md" 2>/dev/null | head -n 1 | tr -d '\r')" || true
  [ "$line" = "$want" ] || die 1 "a normalization ends with the marker on line 1 of README.md: $want"
}

# Fails when a normalization range adds or changes a file outside documentation, images, .gitignore and the sample
# .env (deletions are allowed).
require_normalization_scope() {
  local clone="$1" range="$2" off
  off="$(git -C "$clone" diff --no-renames --name-only --diff-filter=d "$range" | grep -v -E "$NORMALIZATION_FILES_RE" || true)"
  [ -z "$off" ] || die 1 "a normalization changes only documentation, images, .gitignore and the sample .env (it rewrites no code, infrastructure or dependency); move these to an ordinary request: $(echo "$off" | tr '\n' ' ')"
}

# Fails unless the source repo needs the normalization its branch name claims: the state of projects/<repo> (its
# developer is the base just updated) is none or outdated, and a -x-y-z suffix names a pending migration.
require_normalization_state() {
  local src="$1" branch="$2" rel line kind state pending suffix
  case "$src/" in "$root/projects/"*) rel="${src#"$root"/projects/}" ;; *) die 1 "$branch is the branch of /normalize-projects, for a project of projects/ only" ;; esac
  line="$(bash "$root/scripts/aiwp-project-state.sh" --porcelain -- "$rel" 2>/dev/null | head -n 1)" || true
  IFS=$'\t' read -r kind _ _ state _ _ pending _ <<<"$line"
  [ "$kind" = project ] || die 1 "the state of projects/$rel cannot be read: no normalization gate without it"
  case "$state" in
    none | outdated) ;;
    *) die 1 "$branch is the branch of /normalize-projects, and projects/$rel needs no normalization (state $state): use another branch" ;;
  esac
  suffix="${branch#feat/ai-workspace-migration}"
  if [ -n "$suffix" ]; then
    suffix="${suffix#-}"
    suffix="${suffix//-/.}"
    case ",$pending," in *",$suffix,"*) ;; *) die 1 "$branch names no pending migration of projects/$rel (pending: $pending)" ;; esac
  fi
}

# Writes to file $3 the files the range changes that exist at the sha, relative to the workspace root.
changed_files() {
  local clone="$1" range="$2" out="$3" f
  : >"$out"
  while IFS= read -r f; do
    [ -n "$f" ] && [ -f "$clone/$f" ] && printf '%s\n' "${clone#"$root"/}/$f" >>"$out"
  done < <(git -C "$clone" diff --no-renames --name-only --diff-filter=d "$range")
}

# Prints the WARNING line (rules/security.md "Warnings") of a check of scripts/validate.sh that failed on the clone
# (workspace-relative path $2): not a hard rule, so phase 1 goes on and the person decides at /merge.
check_warning() {
  local check="$1" rel="$2" why fix
  fix="read its output above (bash scripts/validate.sh --path $rel --only $check --verbose); fix it in the clone and run the gate again, or merge it as it is"
  case "$check" in
    vuln) why="trivy found a HIGH or CRITICAL dependency vulnerability (its secret scanner runs in secrets, a hard rule)" ;;
    iac) why="trivy found a HIGH or CRITICAL misconfiguration in Terraform, Dockerfile or Kubernetes files" ;;
    terraform) why="a Terraform module fails fmt, init, validate or tflint" ;;
    coverage) why="a module is under 85% of lines or branches, or its tests fail under coverage" ;;
    shell | dockerfile | markdown | mermaid | python | typescript) why="lint or format findings enter the base with the branch" ;;
    *) why="its findings enter the base with the branch" ;;
  esac
  printf 'WARNING: the %s check of validate.sh failed on %s — %s — %s\n' "$check" "$rel" "$why" "$fix"
}

# Runs scripts/validate.sh with the arguments after $1 (the clone, workspace-relative), its output shown as it goes, and
# adds to WARNINGS one WARNING line per check that failed (its FAIL line): a failed check that is not a hard rule never
# refuses. validate.sh exiting 2, or failing with no FAIL line, judged nothing: that refuses.
validate_warn() {
  local rel="$1" log rc=0 failed c
  shift
  log="$(mktemp)" || die 1 "could not create a temporary file for the output of validate"
  bash "$root/scripts/validate.sh" "$@" 2>&1 | tee "$log" || rc=$?
  failed="$(sed -n 's/^FAIL \([a-z][a-z]*\)$/\1/p' "$log")"
  rm -f "$log"
  [ "$rc" != 0 ] || return 0
  [ "$rc" = 1 ] && [ -n "$failed" ] || die 1 "validate could not run its checks (exit $rc, above): fix that and run the gate again"
  for c in $failed; do
    [ "$c" != secrets ] || die 1 "the secrets check failed (above): a secret, or a tracked .env or local.settings.json, never enters the base"
    WARNINGS="$WARNINGS$(check_warning "$c" "$rel")"$'\n'
    echo "not refused: $c is not a hard rule (rules/security.md); its WARNING is in the summary below and in the audit"
  done
}

# The tests of what changed in a clone of custom/ itself, which has no test command of its own (BR-5 of
# product-urgent-fixes), by the kind of each changed path: an index of requests, plans or the archive, its index.py check
# (done in step 2 on every index the branch brings in: index_check_changed); the rules configuration
# (rules-config.json, my-rules/, or rules/, its former name), the build of scripts/rules-config.py on the clone, whose
# warnings (an invalid configuration never fails it, by design) are WARNING lines, never a refusal; a container stack
# (any file of my-dockers/<stack>/ whose folder still holds a compose.yaml; a deleted stack is skipped),
# scripts/my-docker.py check on the clone: its compose configuration against its .env.example, its validation and the
# contract of its rule (custom/my-dockers/README.md), whose failure refuses like a failing test; with no docker on this
# machine, a WARNING that the stack was not tested. A path of no such kind needs no check here.
custom_checks() {
  local clone="$1" range="$2" paths ws out line rc s n=0
  local -a stacks=()
  paths="$(git -C "$clone" diff --name-only "$range")"
  if printf '%s\n' "$paths" | grep -qE '(^|/)index\.json$'; then
    echo "tests: the index of what changed: index.py check passed in step 2"
    n=$((n + 1))
  fi
  if printf '%s\n' "$paths" | grep -qE '^(rules-config\.json$|my-rules/|rules/)'; then
    # rules-config.py reads <root>/custom/ and the core <root>/rules/: a temporary root holds both, the clone as custom.
    ws="$(mktemp -d "${TMPDIR:-/tmp}/aiwp-gate-rules.XXXXXX")"
    ln -s "$root/rules" "$ws/rules"
    ln -s "$root/AGENTS.md" "$ws/AGENTS.md"
    ln -s "$clone" "$ws/custom"
    out="$(python3 -I -B "$root/scripts/rules-config.py" build --root "$ws" --out "$ws/out" 2>&1 >/dev/null)" || {
      rm -rf "$ws"
      die 1 "the check of the rules configuration could not run (python3 -I -B scripts/rules-config.py build): ${out%%$'\n'*}"
    }
    rm -rf "$ws"
    while IFS= read -r line; do
      [ -n "$line" ] || continue
      WARNINGS="$WARNINGS""WARNING: the rules configuration — ${line#warning: } — fix it in the clone or accept it at /merge"$'\n'
    done <<<"$out"
    echo "tests: the rules configuration (scripts/rules-config.py build): $(if [ -n "$out" ]; then echo "warnings, listed below"; else echo passed; fi)"
    n=$((n + 1))
  fi
  while IFS= read -r s; do
    if [ -n "$s" ] && [ -f "$clone/$STACKS_DIR/$s/compose.yaml" ]; then stacks+=("$s"); fi
  done < <(printf '%s\n' "$paths" | sed -n "s#^$STACKS_DIR/\\([^/][^/]*\\)/.*#\\1#p" | sort -u)
  if [ "${#stacks[@]}" -gt 0 ]; then
    rc=0
    out="$(python3 -I -B "$root/scripts/my-docker.py" "$root" check "$clone" "${stacks[@]}" 2>&1)" || rc=$?
    [ -z "$out" ] || printf '%s\n' "$out"
    case "$rc:$out" in
      "0:skip: docker not found"*)
        line="WARNING: the container stacks ${stacks[*]} of $STACKS_DIR/ — not tested: docker is not on this machine"
        WARNINGS="$WARNINGS$line — run the gate again where docker is, or accept it at /merge"$'\n'
        echo "tests: the stacks of $STACKS_DIR/ (scripts/my-docker.py check): not tested, listed below"
        ;;
      0:*) echo "tests: the stacks of $STACKS_DIR/ (scripts/my-docker.py check: ${stacks[*]}): passed" ;;
      1:*)
        die 1 "the container stack check failed (above): fix the stack in the clone (the rules:" \
          "custom/$STACKS_DIR/README.md), commit, and run the gate again"
        ;;
      *)
        die 1 "the check of the container stacks could not run (python3 -I -B scripts/my-docker.py check," \
          "exit $rc): ${out%%$'\n'*}"
        ;;
    esac
    n=$((n + 1))
  fi
  [ "$n" -gt 0 ] || echo "SKIP tests: custom/ has no test command, and no index, rules configuration or container stack changed"
}

# Refuses a branch of a clone of custom/ that adds or changes a file under the legacy home of the stacks,
# $STACKS_LEGACY_DIR/ (no second folder: aiwp docker-fix moves it to $STACKS_DIR/); a removal, the rename itself, passes.
legacy_stacks_refusal() {
  local clone="$1" range="$2" paths
  paths="$(git -C "$clone" diff --no-renames --diff-filter=d --name-only "$range" -- "$STACKS_LEGACY_DIR/")"
  [ -n "$paths" ] || return 0
  printf '%s\n' "$paths" | sed 's/^/  /'
  die 1 "the branch adds or changes files under $STACKS_LEGACY_DIR/ (above), the old home of the container stacks:" \
    "run aiwp docker-fix to move them to $STACKS_DIR/, then write the change there"
}

# The tests of a clone of the repository of a type ($4: custom/pocs or custom/tools): the command of each item the range
# touches (scripts/type-repo.py touched), --item-test <item>=<command> (ITEM_TESTS) or the first fenced block under
# "## How to test" of its README, every command resolved before any runs; each runs in <clone>/<item>/, all of them,
# then --test ($3) at the clone root. An item new in the range whose block holds only the placeholder of init-repo.sh
# is skipped, never shown as passed. Exits 1 on an item with no command (or only the placeholder, already on the
# base) or a failing test, 2 on an --item-test of an item the range does not touch.
type_repo_tests() {
  local clone="$1" range="$2" test_cmd="$3" label="$4" touched first second pair item cmd found out
  local changed=() roots=() commands=() missing=() failed=() placeholders=" " i
  touched="$(python3 -I -B "$root/scripts/type-repo.py" touched --repo "$clone" --range "$range")" ||
    die 1 "the items the branch touches could not be read (above)"
  while IFS=$'\t' read -r first second; do
    [ -n "$first" ] || continue
    if [ "$first" = - ]; then
      roots+=("$second")
    elif [ "$second" = removed ]; then
      echo "SKIP tests: $label/$first: removed by the branch"
    else
      changed+=("$first")
    fi
  done <<<"$touched"
  for pair in ${ITEM_TESTS[@]+"${ITEM_TESTS[@]}"}; do
    case " ${changed[*]-} " in *" ${pair%%=*} "*) ;; *) die 2 "--item-test ${pair%%=*}: the branch does not change $label/${pair%%=*}" ;; esac
  done
  [ "${#roots[@]}" -eq 0 ] || echo "tests: the root of $label (${roots[*]}): no test, the index and the ignore rules"
  for item in ${changed[@]+"${changed[@]}"}; do
    found=""
    for pair in ${ITEM_TESTS[@]+"${ITEM_TESTS[@]}"}; do
      [ "${pair%%=*}" != "$item" ] || found="${pair#*=}"
    done
    if [ -z "$found" ]; then
      if out="$(python3 -I -B "$root/scripts/type-repo.py" test-command --readme "$clone/$item/README.md" 2>&1)"; then
        found="$out"
      elif [[ "$out" == *"only the placeholder"* ]] && ! git -C "$clone" cat-file -e "${range%%..*}:$item" 2>/dev/null; then
        # An item new in the range whose block still holds the template's placeholder: not tested, and said so.
        placeholders+="$item "
      else
        missing+=("$label/$item")
      fi
    fi
    commands+=("$found")
  done
  [ "${#missing[@]}" -eq 0 ] ||
    die 1 "no test command for ${missing[*]} (no fenced block under \"## How to test\" of its README, or only the placeholder of an item already on the base): write the command there, or give --item-test <item>=<command>; no test ran"
  for i in "${!changed[@]}"; do
    item="${changed[$i]}"
    cmd="${commands[$i]}"
    case "$placeholders" in
      *" $item "*)
        echo "SKIP tests: $label/$item: new, its \"## How to test\" still holds the placeholder"
        continue
        ;;
    esac
    echo "tests: $label/$item: $cmd"
    # Below a shell of its own, which waits for it, so the tests are never a child of this script (see below).
    # shellcheck disable=SC2016  # the inner shell expands its own argument
    if (cd "$clone/$item" && bash -c 'bash -c "$1"; exit $?' gate-tests "$cmd"); then
      echo "passed: $label/$item"
    else
      echo "FAILED: $label/$item"
      failed+=("$item")
    fi
  done
  if [ -n "$test_cmd" ]; then
    echo "tests: $label (--test): $test_cmd"
    # shellcheck disable=SC2016  # the inner shell expands its own argument
    if (cd "$clone" && bash -c 'bash -c "$1"; exit $?' gate-tests "$test_cmd"); then
      echo "passed: $label (--test)"
    else
      echo "FAILED: $label (--test)"
      failed+=("--test")
    fi
  elif [ "${#changed[@]}" -eq 0 ] && [ "${#roots[@]}" -gt 0 ]; then
    echo "SKIP tests: only the root of $label changed"
  fi
  [ "${#failed[@]}" -eq 0 ] || die 1 "the tests of ${failed[*]} failed: fix in the clone and run the gate again"
}

# Prints the <repo> argument of aiwp-cmds.sh open for a source repo: its path relative to projects/, or custom,
# custom/pocs, custom/tools (custom/<type>/<name> for a legacy item repository).
open_arg() {
  case "$1" in
    "$root/projects/"*) printf '%s\n' "${1#"$root"/projects/}" ;;
    *) printf '%s\n' "${1#"$root"/}" ;;
  esac
}

# gate phase 1: checks and audit.
# Refuses, before anything changes, the clone of an ordinary branch whose work records a request (open --request,
# .work/clones/<work>/.request) with more than one step and a step not done: the work enters its base, and the request
# dev, only after its last step; /request runs the next one (index_steps_done, scripts/lib/index-driver.sh). A fix of
# qa or main and its way down are /bugfix's, a work with no request is merged as before. Needs load_flow_libs.
require_steps_done() {
  local work="$1" branch="$2" rel name
  case "$(flow_cli type "$branch" 2>/dev/null || true)" in fix-qa | fix-main | fix-qa-down | fix-main-down) return 0 ;; esac
  [ -f "$work_root/$work/.request" ] || return 0
  rel="$(head -n 1 "$work_root/$work/.request")"
  name="${rel#custom/requests/doing/}"
  name="${name%.md}"
  [ -n "$name" ] && [ "$name" != "$rel" ] || return 0
  index_steps_done "$root/scripts/index.py" "$root/custom" "$name" /request || exit 1
}

cmd_gate_check() {
  local given="$1" test_cmd="$2" docs_flag="$3" untested="$4" clone src base branch work name sha range report record
  local in_custom repo_kind
  local base_sha normalization=0 files dest home
  clone_path "$given"
  clone="$CLONE"
  src="$(record_key source)"
  base="$(record_key base)"
  branch="$(record_key branch)"
  work="$(basename "$(dirname "$clone")")"
  name="$(basename "$clone")"
  [[ "$branch" =~ $NORMALIZATION_RE ]] && normalization=1
  [ "$untested" = 0 ] || [ "$normalization" = 1 ] || die 2 "--untested is only for a normalization (feat/ai-workspace-migration)"
  [ -z "$(git -C "$clone" status --porcelain)" ] || die 1 "the clone has changes not committed: commit them first"
  [ "$(git -C "$clone" symbolic-ref -q --short HEAD)" = "$branch" ] || die 1 "the clone is not on $branch"
  load_flow_libs
  require_steps_done "$work" "$branch"
  repo_kind="$(flow_cli kind "$(open_arg "$src")")" || die 1 "the git flow gave no kind for $(shown "$src")"
  dest="$(flow_destination "$src" "$branch" "$base" "$work" "$repo_kind")" || exit 1
  home="$(flow_checkout_home "$src" "$dest")"
  require_clean_on "$src" "$home"
  if [ "$home" = "$dest" ]; then
    echo "== 1/6 base: $dest of $(shown "$src")"
  else
    echo "== 1/6 base: $dest of $(shown "$src") (the checkout stays on $home)"
  fi
  sync_branch "$src" "$dest"
  case "$src/" in "$root/projects/"*) [ "$normalization" = 1 ] || bash "$cmds" _state-note "${src#"$root"/projects/}" ;; esac
  echo "merge lock: $branch brings only its own commits into $dest"
  flow_require_own_commits "$src" "$clone" "$branch" "$dest" || exit 1
  echo "== 2/6 merge of the updated base into $branch"
  # The base is the sha of projects/<repo>, read here; no ref of the clone, which the session can move, stands for it.
  base_sha="$(git -C "$src" rev-parse "refs/heads/$base")"
  git -C "$clone" cat-file -e "$base_sha^{commit}" 2>/dev/null ||
    timeout 120 git -C "$clone" fetch -q origin "$base" 2>/dev/null || true
  git -C "$clone" cat-file -e "$base_sha^{commit}" 2>/dev/null || git -C "$clone" fetch -q "$src" "$base_sha"
  # An index.json the branch or the base changed is merged by the driver of the index, never as plain text, which git
  # does with no error when the driver is not configured (scripts/lib/index-driver.sh).
  index_driver_require "$clone" "bash scripts/aiwp-cmds.sh open $branch $(open_arg "$src") --work $work configures a clone open already" "$base_sha" ||
    die 1 "the merge driver of the index is missing (above)"
  if ! git -C "$clone" merge -q --no-edit "$base_sha" 2>&1; then
    git -C "$clone" merge --abort 2>/dev/null || true
    die 1 "conflict merging $base: resolve it in the clone (git merge origin/$base), commit, and run the gate again"
  fi
  # What enters the base passes the full check of each index it changes: files against entries too.
  index_check_changed "$clone" "$root/scripts/index.py" "$base_sha" HEAD ||
    die 1 "the index check failed with $base merged in (above): a person, never the model, fixes the index in the clone (scripts/index.py), commits, and runs the gate again"
  bash "$cmds" push "$work/$name" || die 1 "the branch is not on the remote: run the gate again after the push works"
  sha="$(git -C "$clone" rev-parse HEAD)"
  range="$base_sha..$sha"
  [ "$(git -C "$clone" rev-list --count "$range")" -gt 0 ] || die 1 "$branch adds nothing to $base"
  if [ "$normalization" = 1 ]; then
    echo "normalization: judged on what $branch adds"
    require_normalization_state "$src" "$branch"
    require_marker "$clone" "$sha"
    require_normalization_scope "$clone" "$range"
  fi
  echo "== 3/6 tests"
  if [ "${#ITEM_TESTS[@]}" -gt 0 ] && [ "$src" != "$root/custom/pocs" ] && [ "$src" != "$root/custom/tools" ]; then
    die 2 "--item-test is only for a clone of custom/pocs or custom/tools, the repository of a type"
  fi
  [ "$src" != "$root/custom" ] || legacy_stacks_refusal "$clone" "$range"
  if [ "$docs_flag" = 1 ]; then
    in_custom=0
    [ "$src" != "$root/custom" ] || in_custom=1
    [ "$(docs_only "$clone" "$range" "$in_custom")" = yes ] ||
      die 2 "--docs-only, but the branch changes more than documentation"
    echo "SKIP tests: documentation only"
  elif [ "$untested" = 1 ]; then
    echo "SKIP tests: the person chose to go on with the normalization untested"
  elif [ "$src" = "$root/custom/pocs" ] || [ "$src" = "$root/custom/tools" ]; then
    # The repository of a type: the test of each item the difference touches (type_repo_tests).
    type_repo_tests "$clone" "$range" "$test_cmd" "custom/${src##*/}"
  elif [ -z "$test_cmd" ] && [ "$src" = "$root/custom" ]; then
    # custom/ itself has no test command: the checks of what changed, by kind (custom_checks).
    custom_checks "$clone" "$range"
  else
    [ -n "$test_cmd" ] || die 2 "--test \"<the build and the tests scripts/execute-before-commit.sh names with the base>\" is required (from its README, \"How to test\"; a legacy item repository of custom/: the command of its README \"How to test\", narrowed the same way)"
    # Below a shell of its own, which waits for it, so the tests are never a child of this script: the git facade
    # takes only the flow's own processes for the flow (scripts/guard_flow.py flow_owned).
    # shellcheck disable=SC2016  # the inner shell expands its own argument
    (cd "$clone" && bash -c 'bash -c "$1"; exit $?' gate-tests "$test_cmd") || die 1 "the tests failed: fix in the clone and run the gate again"
  fi
  if [ "$normalization" = 1 ]; then
    echo "== 4/6 validate, the lint checks on the files the normalization changed"
    files="$work_root/$work/.gate-files-$name"
    # The list goes whatever happens next, a refusal included.
    trap 'rm -f "${files:-}"' EXIT
    changed_files "$clone" "$range" "$files"
    if [ -s "$files" ]; then
      # Lint findings are warnings, never a refusal (validate_warn).
      validate_warn "${clone#"$root"/}" --path "${clone#"$root"/}" --only "$LINT_CHECKS" --files "$files"
    else
      echo "SKIP validate: the normalization only deletes files"
    fi
    rm -f "$files"
    trap - EXIT
  else
    echo "== 4/6 validate: secrets, a hard rule, then every other check, whose failures are warnings"
    bash "$root/scripts/validate.sh" --path "${clone#"$root"/}" --only secrets ||
      die 1 "the secrets check failed (above): a secret, or a tracked .env or local.settings.json, never enters the base: remove it from the branch in the clone (rotate a key that left the machine) and run the gate again"
    validate_warn "${clone#"$root"/}" --path "${clone#"$root"/}" --skip secrets
  fi
  # What passed must be the commit that is recorded: a test or a check that rewrote a tracked file (a formatter, lint
  # --fix, a snapshot update) passed on another tree.
  [ "$(git -C "$clone" rev-parse HEAD)" = "$sha" ] && [ -z "$(git -C "$clone" status --porcelain --untracked-files=no)" ] ||
    die 1 "the tests or the checks changed tracked files of the clone: commit the change, or make them not write, and run the gate again"
  echo "== 5/6 env files and secrets of every commit entering $base"
  [ "$normalization" = 0 ] || echo "the added lines only: what the base already holds is reported by /normalize-projects, never judged here"
  bash "$cmds" leave "$clone" "$sha" --not "$base_sha" || die 1 "env files or secrets in the commits: rewrite the branch in the clone"
  echo "== 6/6 audit"
  report="$work_root/$work/gate-$name.md"
  write_audit "$clone" "$range" "$report"
  if [ "$normalization" = 1 ]; then
    {
      echo
      echo "## Normalization"
      echo
      echo "- Judged on what the branch adds: marker checked, lint checks on the changed files, secrets in the added lines."
      if [ "$untested" = 1 ]; then echo "- Tests: not run; the person chose to go on untested."; fi
    } >>"$report"
  fi
  # The checks that failed but are not hard rules: /merge shows them in its warnings board, the person decides each.
  {
    echo
    echo "## Warnings"
    echo
    if [ -n "$WARNINGS" ]; then printf '%s' "$WARNINGS" | sed 's/^/- /'; else echo "none"; fi
  } >>"$report"
  record="$work_root/$work/.gate-$name"
  printf '%s %s %s\n' "$sha" "$base_sha" "$(date +%s)" >"$record"
  { flow_log_open "$root" "$src" "$branch" && flow_log phase1 "done" "sha=$sha base=$base_sha destination=$dest"; } ||
    echo "attention: could not write the log of this merge under .work/merges/: phase 2 will try again"
  echo
  if [ -n "$WARNINGS" ]; then
    printf '%s' "$WARNINGS"
    echo "gate: checks passed for $sha, with $(printf '%s' "$WARNINGS" | grep -c '^WARNING:') warning(s): not refused, listed in the audit under Warnings for the person to decide at /merge"
  else
    echo "gate: checks passed for $sha"
  fi
  echo "audit: ${report#"$root"/}"
  # A step of the way down of a fix has no review (BR-15 of bugfix-flow), even with a conflict adapted: it is proven
  # by prove and published by bugfix down, under the same /bugfix --merge; the gate's merge still takes the way-down
  # clone an older core opened (cmd_gate_merge), so that one goes on as it did.
  case "$(flow_cli type "$branch" 2>/dev/null || true)" in
    fix-qa-down | fix-main-down)
      local fix_work
      fix_work="$(record_key fix)"
      echo "next: no review (a way down has none, even with a conflict adapted); under the same /bugfix --merge:"
      echo "      bash scripts/aiwp-cmds.sh prove $work/$name $sha --test \"<its build and tests>\""
      echo "      then bash scripts/aiwp-cmds.sh bugfix down ${fix_work:-<the work of the fix>}"
      echo "      (a way-down clone an older core opened: bash scripts/aiwp-cmds.sh gate --merge $work/$name $sha)"
      return 0
      ;;
  esac
  echo "next: review the audit and the diff ($range) against the request; ask the human only what the request does"
  # A fix of qa or main never enters through the gate's merge (phase 2 refuses it): it goes on by /bugfix.
  case "$(flow_cli type "$branch" 2>/dev/null || true)" in
    fix-qa | fix-main)
      echo "      not explain; then, under the person's /bugfix --merge: bash scripts/aiwp-cmds.sh bugfix plan $work, then"
      echo "      bash scripts/aiwp-cmds.sh bugfix publish $work (a fix of $base never enters through the gate's merge)"
      ;;
    *) echo "      not explain; then: bash scripts/aiwp-cmds.sh gate --merge $work/$name $sha" ;;
  esac
}

# The person's order of a merge (BR-13), checked before anything else of phase 2. Outside Claude Code (the person in a
# terminal: no CLAUDECODE and no Claude Code among the processes above, python3 -I scripts/git-flow.py session, the one
# test the hooks and the facade share, exit 1) there is nothing to check; a process the session starts with CLAUDECODE
# removed is still the session's, and a test that cannot answer (any other exit) requires the order too. Inside, the session (CLAUDE_CODE_SESSION_ID) must have an
# "order" line (a /merge the person typed, recorded by the UserPromptSubmit hook) newer than its last merge. Newer
# than the last merge and not than phase 1: /merge runs phase 1 itself, so its order always comes before phase 1. The
# "cover" lines the hook wrote with the last order name the clones it covers (the session's ready clones then,
# scripts/session-clones.py), of any work, each merged once: a clone not among them is refused as not covered. Their
# sha is a record only: what merges is the sha phase 1 passed. An order with no cover line (an older hook, a listing
# that failed) keeps the rule before them: each "merged" line after it binds it to its work, so it takes the clones of
# one work in, each once; another work needs a new /merge. An "ended" line after the last order (gate --end-order)
# ends it: no clone enters under it. The last order must be younger than MERGE_ORDER_TTL and plain: /merge takes no
# parameter, so an order the hook recorded with one (a kind after its time: "text", or the work and project targets
# of an older hook) is refused. Sets ORDER_FILE for
# record_merge. A clone the last order already merged sets ORDER_USED to the sha of that merge instead: cmd_gate_merge
# refuses it (refuse_used_order) unless it is the resumption of that same merge (BR-28 of git-flow: the destination
# already at that sha, so nothing more enters).
require_merge_order() {
  local work="$1" name="$2" id="${CLAUDE_CODE_SESSION_ID:-}" file verdict rc=0
  ORDER_FILE=""
  ORDER_USED=""
  if [ -z "${CLAUDECODE:-}" ]; then
    python3 -I "$root/scripts/git-flow.py" session >/dev/null 2>&1 || rc=$?
    [ "$rc" != 1 ] || return 0
  fi
  [ -n "$id" ] || die 1 "$REFUSED_ORDER (no CLAUDE_CODE_SESSION_ID in this environment); never ask the person to let you run it: offer /merge"
  [[ "$id" =~ $SESSION_ID_RE ]] || die 1 "$REFUSED_ORDER (CLAUDE_CODE_SESSION_ID is not a session id)"
  file="$MERGE_ORDERS/$id"
  { [ -f "$file" ] && [ ! -L "$file" ]; } || die 1 "$REFUSED_ORDER: no /merge from this session yet; never ask the person to let you run it: offer /merge"
  verdict="$(awk -F '\t' -v work="$work" -v clone="$work/$name" -v now="$(date -u +%s)" -v ttl="$MERGE_ORDER_TTL" '
    # Seconds since 1970 of a UTC time yyyy-mm-ddThh:mm:ssZ (days from the civil date), -1 when it is not one.
    function epoch(t,  y, m, d) {
      if (t !~ /^[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9]Z$/) return -1
      y = substr(t, 1, 4) + 0; m = substr(t, 6, 2) + 0; d = substr(t, 9, 2) + 0
      if (m <= 2) { y--; m += 12 }
      return (365 * y + int(y / 4) - int(y / 100) + int(y / 400) + int((153 * (m - 3) + 2) / 5) + d - 719469) * 86400 \
        + substr(t, 12, 2) * 3600 + substr(t, 15, 2) * 60 + substr(t, 18, 2)
    }
    $1 == "order" { orders++; bound = ""; at = $2; kind = $3; covers = 0; ended = 0; next }
    $1 == "cover" && orders { covers++; covered[$2] = orders; next }
    $1 == "ended" && orders { ended = 1; next }
    $1 == "merged" && orders {
      if (bound == "") { bound = $3; sub(/\/.*/, "", bound) }
      merged[$3] = orders
      merged_sha[$3] = $4
    }
    END {
      if (!orders) print "none"
      else if (epoch(at) < 0 || now - epoch(at) > ttl) print "expired " at
      else if (merged[clone] == orders) print "used " merged_sha[clone]
      else if (kind != "") print "parameter"
      else if (ended) print "ended"
      else if (covers) print (covered[clone] == orders) ? "ok" : "uncovered"
      else print (bound != "" && bound != work) ? "other " bound : "ok"
    }' "$file")" || die 1 "$REFUSED_ORDER: could not read .history/merge-orders/$id"
  case "$verdict" in
    ok) ORDER_FILE="$file" ;;
    none) die 1 "$REFUSED_ORDER: no /merge from this session yet; never ask the person to let you run it: offer /merge" ;;
    expired\ *) die 1 "$REFUSED_ORDER: the last /merge (${verdict#expired }) is older than $((MERGE_ORDER_TTL / 3600)) hours; a merge now needs a new /merge from the person" ;;
    parameter) die 1 "$REFUSED_ORDER: the last /merge was typed with a parameter, and /merge takes none (/promote and /bugfix do promotions and fixes); the person types /merge alone" ;;
    used\ *) ORDER_USED="${verdict#used }" ;;
    other\ *) die 1 "$REFUSED_ORDER: the last /merge took in the work ${verdict#other }; $work is another work and needs a new /merge from the person" ;;
    uncovered) die 1 "$REFUSED_ORDER: $work/$name is not covered by the last /merge (not a clone of this session with a commit ahead of its base when the person typed it); merging it needs a new /merge from the person" ;;
    ended) die 1 "$REFUSED_ORDER: the last /merge was ended (gate --end-order); a merge now needs a new /merge from the person" ;;
    *) die 1 "$REFUSED_ORDER: could not read .history/merge-orders/$id" ;;
  esac
}

# Refuses a clone the last order already merged (ORDER_USED).
refuse_used_order() {
  die 1 "$REFUSED_ORDER: the last /merge already merged $1/$2; another merge needs a new /merge from the person"
}

# gate --end-order: ends the last order of the session (CLAUDE_CODE_SESSION_ID) with an "ended" line, appended in one
# write to its existing order file, so no clone enters under it any more (require_merge_order). It only restricts:
# no session id, no file (or a link), no order, or an order already ended changes nothing and exits 0.
cmd_gate_end_order() {
  local id="${CLAUDE_CODE_SESSION_ID:-}" file state
  if [ -z "$id" ]; then
    echo "no Claude Code session (no CLAUDE_CODE_SESSION_ID): no /merge order to end"
    return 0
  fi
  [[ "$id" =~ $SESSION_ID_RE ]] || die 1 "CLAUDE_CODE_SESSION_ID is not a session id; nothing changed"
  file="$MERGE_ORDERS/$id"
  if [ -L "$file" ] || [ ! -f "$file" ]; then
    echo "no /merge from this session: no order to end"
    return 0
  fi
  state="$(awk -F '\t' '$1 == "order" { orders++; ended = 0 } $1 == "ended" && orders { ended = 1 }
    END { print (!orders) ? "none" : (ended ? "ended" : "open") }' "$file")" ||
    die 1 "could not read .history/merge-orders/$id; nothing changed"
  case "$state" in
    none) echo "no /merge from this session: no order to end" ;;
    ended) echo "the last /merge of this session is ended already" ;;
    *)
      printf 'ended\t%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >>"$file" ||
        die 1 "could not write .history/merge-orders/$id: the order stays open until it expires"
      echo "ended: the last /merge of this session; a merge now needs a new /merge from the person"
      ;;
  esac
}

# Records that a merge used the person's order (require_merge_order), once the base moved: a "merged" line, appended in
# one write. A failure here does not undo the merge; it is said.
record_merge() {
  local clone="$1" sha="$2"
  [ -n "$ORDER_FILE" ] || return 0
  printf 'merged\t%s\t%s\t%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$clone" "$sha" >>"$ORDER_FILE" 2>/dev/null ||
    echo "attention: could not record this merge in ${ORDER_FILE#"$root"/}, so the /merge stays open: tell the person"
}

# The move of qa or main to the sha by the gate (the way down of a production fix into qa): the fast-forward of
# flow_move_destination, but a remote that refuses it (a protected branch) gets the pull request of the sha from
# <pr branch> instead (scripts/lib/flow-pr.sh), and the merge stops there until the person merges it.
merge_or_pull_request() {
  local src="$1" dest="$2" sha="$3" base_then="$4" branch="$5" pr="$6" work="$7" name="$8" rc=0
  git -C "$src" merge-base --is-ancestor "$base_then" "$sha" ||
    die 1 "$dest cannot fast-forward to $sha: run the gate again; nothing changed"
  flow_push_or_pr "$src" "$dest" "$sha" - "$pr" "Way down: $branch into $dest" \
    "The way down of a production fix ($branch, ${sha:0:12}) into $dest, judged by the gate, opened because the remote refused the direct push of $dest." \
    ${DOWN_SPECS[@]+"${DOWN_SPECS[@]}"} || rc=$?
  case "$rc" in
    0) flow_local_destination "$src" "$dest" "$sha" || true ;;
    3)
      echo "pull request: $FLOW_PR_URL"
      die 1 "the remote refused the push of $dest (a protected $dest): pull request $FLOW_PR_URL opened from $pr; nothing merged. Once the person merges it, the same bash scripts/aiwp-cmds.sh gate --merge $work/$name $sha goes on from there"
      ;;
    2) die 1 "the remote refused $dest; $pr is pushed, but the pull request could not be opened: open it on the git server ($pr -> $dest); nothing merged" ;;
    5) die 1 "the pull request of $branch ($pr -> $dest) waits for its merge (above); nothing merged" ;;
    6) die 1 "the remote takes no atomic push, and the push one ref at a time stopped halfway (above: what is on the remote already); tell the human: the same bash scripts/aiwp-cmds.sh gate --merge $work/$name $sha pushes the rest" ;;
    *) die 1 "the remote refused the push of $dest and of $pr (above); nothing changed: tell the human" ;;
  esac
}

# The tags the merge of a way-down step leaves (BR-6, BR-7 of bugfix-flow), from the step's version file (bugfix down,
# tag_down_file of scripts/lib/flow-tag.sh): the new candidate of the destination when the step made one (annotated,
# its message; its label must be a section of the CHANGELOG.md of the sha), and into the lowest permanent branch of
# the table (flow_lowest_permanent) the descent tag down/<the version tag the step carries> (git-flow.py descent);
# into another branch, that descent tag too when <squash> is 1: the step's pull request was merged by a squash, so the
# branch holds its tree but not its commit, and the tag ends the way down (BR-8: never read by content). A descent tag
# that a commit the sha holds already carries (the squash of the step above, tagged then: the same version carried on)
# is that step's tag, kept where it is and never made again. Each other one is checked before anything moves
# (tag_check: on another commit, here or on the remote, refused, nothing changed). Sets DOWN_SPECS
# ("<object>:refs/tags/<tag>", each one the remote lacks: pushed with the branch), DOWN_TAGS ("<tag>=<its commit>", for
# the closing check), DOWN_NEW ("<tag> <object>", the local refs made after the push) and DOWN_CANDIDATE (the new
# candidate of the destination, or nothing).
down_tags() {
  local src="$1" branch="$2" dest="$3" sha="$4" squash="${5:-0}" file carries=- action=- vtag=- vlabel=- vmessage=- descent i obj \
    held names=() messages=() descents=()
  DOWN_CANDIDATE=""
  DOWN_SPECS=()
  DOWN_TAGS=()
  DOWN_NEW=()
  file="$(tag_down_file "$root" "$src" "$branch")"
  if [ ! -f "$file" ]; then
    echo "attention: ${file#"$root"/} is missing (a step opened by an older flow): this merge leaves no version tag; bash scripts/aiwp-cmds.sh bugfix regularize ends its way down afterwards"
    return 0
  fi
  IFS=$'\t' read -r carries action vtag vlabel vmessage <"$file" || true
  if [ "$action" = tag ] && [ -n "$vtag" ] && [ "$vtag" != - ]; then
    git -C "$src" show "$sha:CHANGELOG.md" 2>/dev/null | awk -v h="## [$vlabel]" 'index($0, h) == 1 { f = 1 } END { exit !f }' ||
      die 1 "refused: the CHANGELOG.md of ${sha:0:12} has no section [$vlabel], the version the way down makes on $dest ($vtag): run bugfix down of the fix again, then the gate; nothing changed"
    names+=("$vtag")
    messages+=("$vmessage")
    descents+=(0)
    DOWN_CANDIDATE="$vtag"
  fi
  if [ "$dest" = "$(flow_lowest_permanent)" ]; then
    if [ -n "$carries" ] && [ "$carries" != - ] && descent="$(flow_cli descent "$carries")"; then
      names+=("$descent")
      messages+=("$descent: the way down of $carries into $dest")
      descents+=(1)
    else
      echo "attention: the step carries no version tag: no descent tag on $dest; bash scripts/aiwp-cmds.sh bugfix regularize ends its way down afterwards"
    fi
  elif [ "$squash" = 1 ]; then
    if [ -n "$carries" ] && [ "$carries" != - ] && descent="$(flow_cli descent "$carries")"; then
      names+=("$descent")
      messages+=("$descent: the way down of $carries into $dest, its pull request merged by a squash")
      descents+=(1)
    else
      echo "attention: the step, merged by a squash, carries no version tag: no descent tag on $dest; bash scripts/aiwp-cmds.sh bugfix regularize ends its way down afterwards"
    fi
  fi
  for i in "${!names[@]}"; do
    if [ "${descents[i]}" = 1 ]; then
      held="$(git -C "$src" rev-parse -q --verify "refs/tags/${names[i]}^{commit}" 2>/dev/null)" ||
        held="$(flow_has_remote "$src" && timeout 120 git -C "$src" ls-remote origin "refs/tags/${names[i]}^{}" | awk '{ print $1; exit }')" ||
        held=""
      if [ -n "$held" ] && [ "$held" != "$sha" ] && git -C "$src" merge-base --is-ancestor "$held" "$sha" 2>/dev/null; then
        echo "kept: ${names[i]} on ${held:0:12}, which $dest holds now (the squash of the step above, tagged then): the way down of $carries is recorded there"
        DOWN_TAGS+=("${names[i]}=$held")
        continue
      fi
    fi
    tag_check "$src" "${names[i]}" "$sha" "nothing changed" || exit 1
    if git -C "$src" rev-parse -q --verify "refs/tags/${names[i]}" >/dev/null; then
      obj="$(git -C "$src" rev-parse "refs/tags/${names[i]}")"
    elif [ -n "$TAG_REMOTE" ]; then
      obj="$TAG_REMOTE"
    else
      obj="$(tag_object "$src" "${names[i]}" "$sha" "${messages[i]}")" ||
        die 1 "the tag object of ${names[i]} could not be made; nothing changed"
    fi
    DOWN_TAGS+=("${names[i]}=$sha")
    DOWN_NEW+=("${names[i]} $obj")
    [ -n "$TAG_REMOTE" ] || DOWN_SPECS+=("$obj:refs/tags/${names[i]}")
  done
}

# Moves the destination to the sha with the tags of the way down (DOWN_SPECS) in one push of the remote (push_refs:
# atomic, or one ref at a time, the branch first, on a remote with none), then the local destination; no remote: the
# local branch.
move_with_tags() {
  local src="$1" dest="$2" sha="$3" base_then="$4" work="$5" name="$6" rc=0
  if [ "${#DOWN_SPECS[@]}" -eq 0 ] || ! flow_has_remote "$src"; then
    flow_move_destination "$src" "$dest" "$sha" "$base_then" || exit 1
    return 0
  fi
  git -C "$src" merge-base --is-ancestor "$base_then" "$sha" || die 1 "$dest cannot fast-forward to $sha: run the gate again; nothing changed"
  push_refs "$src" "$sha:refs/heads/$dest" "${DOWN_SPECS[@]}" || rc=$?
  case "$rc" in
    0) flow_local_destination "$src" "$dest" "$sha" || true ;;
    3) die 1 "the remote takes no atomic push, and the push one ref at a time stopped halfway (above: what is on the remote already): the same bash scripts/aiwp-cmds.sh gate --merge $work/$name $sha pushes the rest" ;;
    *) die 1 "the remote refused the push of $dest with its tags (above); nothing changed: tell the human" ;;
  esac
}

# The local refs of the tags of the way down once the remote holds them (DOWN_NEW; no remote: made here only), each
# said.
local_down_tags() {
  local src="$1" dest="$2" sha="$3" i name obj
  for i in "${!DOWN_NEW[@]}"; do
    name="${DOWN_NEW[i]% *}"
    obj="${DOWN_NEW[i]#* }"
    git -C "$src" rev-parse -q --verify "refs/tags/$name" >/dev/null ||
      git -C "$src" update-ref "refs/tags/$name" "$obj" "" ||
      echo "attention: $name is on the remote, but the local tag could not be made: git -C $(shown "$src") fetch --tags origin"
    echo "tagged: $name on $dest at ${sha:0:12}"
  done
}

# gate phase 2: the merge of the checked sha into the destination its type gives. The person's order comes first
# (require_merge_order), then the lock of the repository (flow_lock), held to the end. It acts from the state of the
# destination (flow_merge_state, BR-28 of git-flow): still at the commit phase 1 judged, it merges; already at the sha
# (a phase 2 that stopped after the merge), it resumes: the local destination, the shas recorded, the work branch off
# the remote and the closing check, each step done only when the state and the log show it is not done yet.
cmd_gate_merge() {
  local given="$1" want="$2" clone src base branch work name record sha base_then dest home pending lower state kind \
    fix_work="" pr_branch="" pr_state judged="" squash=0 t tags=()
  DOWN_SPECS=()
  DOWN_TAGS=()
  DOWN_NEW=()
  DOWN_CANDIDATE=""
  clone_path "$given"
  clone="$CLONE"
  work="$(basename "$(dirname "$clone")")"
  name="$(basename "$clone")"
  src="$(record_key source)"
  base="$(record_key base)"
  branch="$(record_key branch)"
  load_flow_libs
  # The order the type of the branch needs: a fix of qa or main is never merged here; a way down needs /bugfix --merge
  # (of its fix, when the order names one).
  kind="$(flow_cli type "$branch" 2>/dev/null)" || kind=""
  case "$kind" in
    fix-qa | fix-main)
      die 1 "refused: $branch is a fix of ${base}: it enters $base only with its version and tag, under the person's /bugfix --merge (bash scripts/aiwp-cmds.sh bugfix publish $work), never through the gate's merge; nothing changed"
      ;;
    fix-qa-down | fix-main-down)
      fix_work="$(record_key fix)"
      flow_order_require "$root" bugfix merge "$fix_work"
      load_down_libs
      ORDER_USED=""
      ;;
    *)
      require_steps_done "$work" "$branch"
      require_merge_order "$work" "$name"
      ;;
  esac
  record="$work_root/$work/.gate-$name"
  dest="$(flow_destination "$src" "$branch" "$base" "$work" "$(flow_cli kind "$(open_arg "$src")")")" || exit 1
  flow_lock "$root" "$src" "merge into $dest" "$branch" || exit 1
  trap 'flow_unlock' EXIT
  if [ ! -f "$record" ]; then
    [ -z "$ORDER_USED" ] || refuse_used_order "$work" "$name"
    die 1 "phase 1 did not pass for this clone: run bash scripts/aiwp-cmds.sh gate $work/$name first"
  fi
  read -r sha base_then _ <"$record"
  [ "$(git -C "$clone" rev-parse "$want" 2>/dev/null)" = "$sha" ] || die 1 "$want is not the sha phase 1 checked ($sha)"
  [ "$(git -C "$clone" rev-parse HEAD)" = "$sha" ] || die 1 "the clone moved after phase 1: run the gate again"
  [ -z "$(git -C "$clone" status --porcelain --untracked-files=no)" ] || die 1 "the clone has tracked changes after phase 1: run the gate again"
  home="$(flow_checkout_home "$src" "$dest")"
  require_clean_on "$src" "$home"
  # A way down into qa or main (of a production fix) with a remote that refuses it goes through a pull request
  # (scripts/lib/flow-pr.sh): one opened for this sha and merged since (a merge commit or a fast-forward) resumes from
  # the tip of the destination that holds it; one not merged yet stops.
  case "$kind:$dest" in
    fix-qa-down:qa | fix-qa-down:main | fix-main-down:qa | fix-main-down:main)
      if flow_has_remote "$src"; then
        load_pr_libs
        pr_branch="$(flow_pr_branch "bugfix-$dest" "$branch")"
        if [ "$(flow_pr_sha "$pr_branch")" = "$sha" ]; then
          pr_state="$(flow_pr_state "$src" "$dest" "$sha")" || die 1 "could not read $dest of the remote of $(shown "$src")"
          case "$pr_state" in
            merged\ *)
              echo "pull request merged: $pr_branch into $dest at ${pr_state#merged }"
              judged="$sha"
              sha="${pr_state#merged }"
              # Merged by a squash (the tree of the judged commit, not the commit): the descent tag of the step marks
              # it, read from then on instead of the content (down_tags).
              git -C "$src" merge-base --is-ancestor "$judged" "$sha" 2>/dev/null || squash=1
              ;;
            waiting) die 1 "the pull request of $branch ($pr_branch -> $dest) waits for its merge: once the person merges it, the same gate --merge goes on; nothing changed" ;;
            *) die 1 "$dest of the remote moved since the pull request of $branch ($pr_branch) and does not hold its tree: tell the human; nothing changed" ;;
          esac
        fi
      fi
      ;;
  esac
  state="$(flow_merge_state "$src" "$dest" "$sha" "$base_then")" || die 1 "could not read $dest of the remote of $(shown "$src")"
  [ "$state" != past ] ||
    die 1 "$dest of the remote holds $sha but moved past it since: no step of phase 2 goes on from that state; nothing changed: tell the human"
  if [ -n "$ORDER_USED" ] && { [ "$state" != merged ] || [ "$ORDER_USED" != "$sha" ]; }; then
    refuse_used_order "$work" "$name"
  fi
  [ -z "$fix_work" ] || gate_migration_step "$fix_work" "$src" "$dest" "$clone" "$base_then" "${judged:-$sha}" "$branch"
  case "$state" in
    merged)
      echo "resumed: $dest of the remote is already at $sha (a phase 2 that stopped after the merge): going on from there"
      flow_log phase2 resumed "sha=$sha destination=$dest" || echo "attention: could not write the log of this merge"
      flow_local_destination "$src" "$dest" "$sha" || true
      case "$kind" in fix-qa-down | fix-main-down) down_tags "$src" "$branch" "$dest" "$sha" "$squash" ;; esac
      # The tags of a way-down step the remote lacks still (a pull request merged since, a push one ref at a time
      # that stopped): pushed now, on the commit the destination holds.
      if [ "${#DOWN_SPECS[@]}" -gt 0 ] && flow_has_remote "$src"; then
        push_refs "$src" "${DOWN_SPECS[@]}" ||
          die 1 "$dest is at ${sha:0:12}, but the remote refused its tags (above): the same bash scripts/aiwp-cmds.sh gate --merge $work/$name $want pushes them"
      fi
      ;;
    *)
      sync_branch "$src" "$dest"
      [ "$(git -C "$src" rev-parse "refs/heads/$dest")" = "$base_then" ] || die 1 "$dest moved after phase 1: run the gate again"
      flow_require_own_commits "$src" "$clone" "$branch" "$dest" || exit 1
      if flow_has_remote "$src"; then
        timeout 120 git -C "$src" fetch -q origin "$branch" || die 1 "could not fetch $branch from the remote"
        [ "$(git -C "$src" rev-parse FETCH_HEAD)" = "$sha" ] || die 1 "the remote $branch is not $sha: push it and run the gate again"
      else
        git -C "$src" rev-parse -q --verify "refs/heads/$branch" >/dev/null || die 1 "$branch not found in ${src#"$root"/}"
        [ "$(git -C "$src" rev-parse "refs/heads/$branch")" = "$sha" ] || die 1 "$branch in ${src#"$root"/} is not $sha"
      fi
      # The tags of a way-down step (a new candidate, the descent tag), checked before anything moves, once the
      # repository holds the sha.
      case "$kind" in fix-qa-down | fix-main-down) down_tags "$src" "$branch" "$dest" "$sha" ;; esac
      flow_log phase2 started "sha=$sha destination=$dest" || echo "attention: could not write the log of this merge"
      if [ -n "$pr_branch" ]; then
        merge_or_pull_request "$src" "$dest" "$sha" "$base_then" "$branch" "$pr_branch" "$work" "$name"
      else
        move_with_tags "$src" "$dest" "$sha" "$base_then" "$work" "$name"
      fi
      echo "merged: $sha into $dest of ${src#"$root"/}"
      if flow_has_remote "$src"; then echo "pushed: $dest"; else echo "no remote: $dest moved locally only"; fi
      ;;
  esac
  local_down_tags "$src" "$dest" "$sha"
  # BR-6 of bugfix-flow: a new candidate the way down made restarts the homologation; the closing board says it.
  [ -z "$DOWN_CANDIDATE" ] || echo "homologation: restarts on $DOWN_CANDIDATE"
  [ -n "$ORDER_USED" ] || record_merge "$work/$name" "$sha"
  flow_logged merged "after=$sha" || flow_log merged "done" "destination=$dest before=$base_then after=$sha" || true
  # The shas a way down or a resumption needs, recorded before the work branch leaves (BR-26 of git-flow): a record
  # that cannot be written keeps the branch on the remote.
  if flow_logged recorded "tip=$sha" || flow_log recorded "done" "branch=$branch tip=$sha destination=$dest before=$base_then"; then
    echo "recorded: $branch at $sha into $dest, in ${FLOW_LOG#"$root"/}"
    flow_delete_work_branch "$src" "$branch" "$dest" "$sha"
  else
    echo "attention: the shas of this merge could not be recorded under .work/merges/: $branch stays on the remote"
  fi
  [ -z "$pr_branch" ] || flow_pr_leave "$src" "$pr_branch" "$dest"
  # The task's Docker copy served its purpose: its groups go, by label and agent_ name only. A failure is said and
  # never undoes or fails the merge.
  bash "$cmds" _destroy-copies "$work/$name" ||
    echo "attention: a Docker copy group of $work/$name was not destroyed (above); the merge stands; bash scripts/aiwp-cmds.sh close $work destroys it"
  # A fix merged on qa or main leaves a way down pending: the business of /bugfix, never of this merge.
  if pending="$(way_down_pending "$src")"; then
    while read -r _ lower; do
      [ -n "$lower" ] || continue
      echo "attention: way down pending: $dest is not in $lower; /bugfix takes the fix down"
    done < <(printf '%s\n' "$pending" | awk -v d="$dest" '$1 == d')
  fi
  # The record of phase 1 stays until the closing check passes: phase 2 again resumes from it.
  for t in ${DOWN_TAGS[@]+"${DOWN_TAGS[@]}"}; do tags+=(--tag "$t"); done
  if flow_close_check "$src" "$dest" "$sha" --branch "$branch" --clone "$clone" --judged "${judged:-$sha}" \
    --recorded "$FLOW_LOG" ${tags[@]+"${tags[@]}"}; then
    flow_log close passed "sha=$sha" || true
    # The sha phase 1 judged stays for /merge step 8 (aiwp-cmds.sh merged records it in the request's repos), under a
    # name phase 2 never reads, so phase 2 again still says phase 1 did not pass.
    mv -f "$record" "$record.merged"
  else
    flow_log close failed "sha=$sha" || true
    die 1 "the merge stands, but the closing check found what is pending (above): settle it, and the same phase 2 again goes on from where it stopped (bash scripts/aiwp-cmds.sh gate --merge $work/$name $sha); then bash scripts/aiwp-cmds.sh close $work"
  fi
  # A legacy item repository (custom/<type>/<name> of its own): its published versions with no tag, named.
  case "$src/" in "$root/custom/pocs/"?* | "$root/custom/tools/"?*) bash "$cmds" _custom-tag-note "${src#"$root"/}" ;; esac
  if [ -n "$fix_work" ]; then
    echo "next: bash scripts/aiwp-cmds.sh bugfix down $fix_work (the next step of the fix; then close $work)"
  else
    echo "next: bash scripts/aiwp-cmds.sh close $work"
  fi
}

# The migration records of the fix a way-down step carries (scripts/lib/flow-migration.sh migration_step_check): a
# fast-forward step records merged for each correction; else one "migration:" line per correction with no outcome on
# the step, and per file of a synchronized correction the step changes. A facilitator, never a block: nothing here
# stops the merge or changes its exit.
gate_migration_step() {
  local fix_work="$1" src="$2" dest="$3" clone="$4" before="$5" tip="$6" branch="$7" carried key
  case "$src/" in "$root/projects/"?*) key="${src#"$root"/projects/}" ;; *) return 0 ;; esac
  if [ ! -r "$root/scripts/lib/flow-migration.sh" ]; then
    echo "attention: migration: scripts/lib/flow-migration.sh not found: the record of $fix_work is not read"
    return 0
  fi
  # shellcheck source=/dev/null
  declare -F migration_step_check >/dev/null || . "$root/scripts/lib/flow-migration.sh"
  carried="${branch%%/*}"
  carried="${carried##*-}"
  migration_step_check "$root" "$fix_work" "$key" "$dest" "$clone" "$before" "$tip" "$carried" || true
}

# Fails unless the repo has an origin remote.
require_remote() {
  git -C "$1" remote get-url origin >/dev/null 2>&1 ||
    die 1 "${1#"$root"/} has no remote: create the repository on the git server, add it as origin, and run again"
}

# developer: projects/<repo> on developer, with developer on the remote.
cmd_developer() {
  local src create=0 current
  src="$(project_repo "${1:-}")"
  case "${2:-}" in
    "") ;;
    --create) create=1 ;;
    *) die 2 "unknown option: $2" ;;
  esac
  require_remote "$src"
  require_clean "$src"
  timeout 120 git -C "$src" fetch -q --prune origin || die 1 "could not fetch from the remote of ${src#"$root"/}"
  if ! git -C "$src" rev-parse -q --verify refs/remotes/origin/developer >/dev/null; then
    [ "$create" = 1 ] || die 1 "developer is not on the remote of ${src#"$root"/}: ask the person, then run again with --create"
    if git -C "$src" rev-parse -q --verify refs/heads/developer >/dev/null; then
      timeout 120 git -C "$src" push -q origin refs/heads/developer:refs/heads/developer || die 1 "the push of developer failed"
      echo "created on the remote: developer, from the local developer"
    else
      git -C "$src" rev-parse -q --verify refs/remotes/origin/main >/dev/null || die 1 "the remote has neither developer nor main"
      timeout 120 git -C "$src" push -q origin refs/remotes/origin/main:refs/heads/developer || die 1 "the push of developer failed"
      echo "created on the remote: developer, from main"
    fi
    timeout 120 git -C "$src" fetch -q origin developer || die 1 "could not fetch developer"
  fi
  if ! git -C "$src" rev-parse -q --verify refs/heads/developer >/dev/null; then
    git -C "$src" branch -q developer refs/remotes/origin/developer
  fi
  current="$(git -C "$src" symbolic-ref -q --short HEAD || echo detached)"
  if [ "$current" != developer ]; then
    # The branch left behind must hold nothing the remote lacks: switching never strands work in projects/.
    [ -z "$(git -C "$src" rev-list -n 1 HEAD --not --remotes=origin)" ] ||
      die 1 "${src#"$root"/} is on $current, with commits not on the remote: push them first (tell the human)"
    git -C "$src" switch -q developer
    echo "switched: ${src#"$root"/} from $current to developer"
  fi
  sync_branch "$src" developer
  echo "developer: ${src#"$root"/} at $(git -C "$src" rev-parse --short developer), on the remote"
}

# checkpoint: annotated tags on the heads of developer and main, pushed. Never moves a tag.
cmd_checkpoint() {
  local src day tags=() b tag sha have remote_tags
  src="$(project_repo "${1:-}")"
  day="$(date +%Y-%m-%d)"
  case "${2:-}" in
    "") ;;
    --date) day="${3:-}" ;;
    *) die 2 "unknown option: $2" ;;
  esac
  [[ "$day" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] || die 2 "--date must be yyyy-mm-dd: $day"
  require_remote "$src"
  require_clean_on "$src" developer
  sync_branch "$src" developer
  if timeout 120 git -C "$src" ls-remote --exit-code -q origin refs/heads/main >/dev/null 2>&1; then
    sync_branch "$src" main
  fi
  remote_tags="$(timeout 120 git -C "$src" ls-remote origin "refs/tags/ai-workspace-migration/$day/*")" ||
    die 1 "could not read the tags of the remote"
  for b in developer main; do
    git -C "$src" rev-parse -q --verify "refs/heads/$b" >/dev/null || { echo "attention: no $b: no checkpoint tag for it"; continue; }
    tag="ai-workspace-migration/$day/$b"
    sha="$(git -C "$src" rev-parse "refs/heads/$b")"
    if git -C "$src" rev-parse -q --verify "refs/tags/$tag" >/dev/null; then
      [ "$(git -C "$src" rev-parse "refs/tags/$tag^{commit}")" = "$sha" ] ||
        die 1 "$tag exists on another commit; a tag is never moved: use another --date"
    else
      git -C "$src" tag -a "$tag" -m "Checkpoint before the normalization of the workspace: $b at $sha" "$sha"
    fi
    have="$(printf '%s\n' "$remote_tags" | awk -v r="refs/tags/$tag" '$2 == r { print $1 }')"
    [ -z "$have" ] || [ "$have" = "$(git -C "$src" rev-parse "refs/tags/$tag")" ] ||
      die 1 "$tag exists on the remote with another object; a tag is never moved: use another --date"
    tags+=("refs/tags/$tag")
  done
  [ "${#tags[@]}" -gt 0 ] || die 1 "no developer or main to tag"
  timeout 120 git -C "$src" push -q origin "${tags[@]}" || die 1 "the push of the checkpoint tags failed: nothing changed in the project"
  for tag in "${tags[@]}"; do
    echo "pushed: ${tag#refs/tags/} at $(git -C "$src" rev-parse --short "$tag^{commit}")"
  done
  echo "return point: the commits of these tags; they are never moved or deleted"
}

# Runs a read-only git command in a local source folder outside the workspace: no optional lock, and nothing of the
# folder runs (its fsmonitor, its clean and smudge filters, a signature check its config asks for).
source_git() {
  local from="$1" name off=()
  shift
  while IFS= read -r name; do
    [ -n "$name" ] || continue
    off+=(-c "filter.$name.clean=" -c "filter.$name.smudge=" -c "filter.$name.process=")
  done < <(git -C "$from" config --name-only --get-regexp '^filter\..*\.(clean|smudge|process)$' 2>/dev/null |
    sed -E 's/^filter\.(.*)\.[a-z]+$/\1/' | sort -u)
  git --no-optional-locks -c core.fsmonitor=false -c log.showSignature=false ${off[@]+"${off[@]}"} -C "$from" "$@"
}

# The damage of a local source folder (a snapshot taken while git wrote in it, a clone made with --shared or
# --reference whose objects/info/alternates names a folder that is gone): sets GONE_ALTERNATES (those folders),
# DAMAGED_REFS (each branch and tag with a missing object in it or in its history) and COMPLETE_REFS (the others). A
# folder with every object of its branches and tags sets only COMPLETE_REFS, after one walk of them.
source_damage() {
  local from="$1" objects line ref
  GONE_ALTERNATES=() DAMAGED_REFS=() COMPLETE_REFS=()
  objects="$(source_git "$from" rev-parse --git-path objects 2>/dev/null)" || return 0
  case "$objects" in /*) ;; *) objects="$from/$objects" ;; esac
  if [ -f "$objects/info/alternates" ]; then
    while IFS= read -r line; do
      case "$line" in '' | '#'*) continue ;; /*) ;; *) line="$objects/$line" ;; esac
      [ -d "$line" ] || GONE_ALTERNATES+=("$line")
    done <"$objects/info/alternates"
  fi
  if source_git "$from" rev-list --objects --quiet --branches --tags >/dev/null 2>&1; then
    while IFS= read -r ref; do COMPLETE_REFS+=("$ref"); done < <(source_git "$from" for-each-ref --format='%(refname)' refs/heads/ refs/tags/)
    return 0
  fi
  # One walk per ref, stopping at the refs already found complete.
  while IFS= read -r ref; do
    if { printf '%s\n' "$ref"; [ ${#COMPLETE_REFS[@]} -eq 0 ] || printf '^%s\n' "${COMPLETE_REFS[@]}"; } |
      source_git "$from" rev-list --objects --quiet --stdin >/dev/null 2>&1; then
      COMPLETE_REFS+=("$ref")
    else
      DAMAGED_REFS+=("$ref")
    fi
  done < <(source_git "$from" for-each-ref --format='%(refname)' refs/heads/ refs/tags/)
}

# The --exclude options that keep the remote-tracking refs of a folder that point to a missing object out of a
# --remotes of rev-list, one per line.
broken_remote_refs() {
  local listing
  listing="$(source_git "$1" for-each-ref --format='%(objectname) %(refname)' refs/remotes/ 2>/dev/null)" || return 0
  [ -n "$listing" ] || return 0
  # cat-file answers one line per object, in order: "<sha> <type> <size>", or "<sha> missing".
  paste -d ' ' <(printf '%s\n' "$listing" | cut -d ' ' -f 1 | source_git "$1" cat-file --batch-check 2>/dev/null) \
    <(printf '%s\n' "$listing" | cut -d ' ' -f 2) |
    awk '$2 == "missing" { sub("^refs/remotes/", "", $3); print "--exclude=" $3 }'
}

# Prints what a clone of a local folder cannot carry: uncommitted files (names only), stashes, local commits the
# folder's remote lacks, per branch.
source_leftovers() {
  local from="$1" files stashes b n only="" excludes=()
  files="$(source_git "$from" status --porcelain --ignore-submodules=all 2>/dev/null | cut -c4- || true)"
  if [ -n "$files" ]; then
    echo "attention: uncommitted in the source, not brought (a clone carries only commits):"
    printf '%s\n' "$files" | sed 's/^/  /'
  fi
  stashes="$(source_git "$from" stash list 2>/dev/null | wc -l | tr -d ' ')"
  [ "$stashes" = 0 ] || echo "attention: $stashes stash(es) in the source, not brought"
  # A remote-tracking ref to a missing object would fail every count: it is left out of them.
  while IFS= read -r b; do excludes+=("$b"); done < <(broken_remote_refs "$from")
  while IFS= read -r b; do
    [ -n "$b" ] || continue
    case " ${DAMAGED_REFS[*]-} " in *" refs/heads/$b "*) continue ;; esac
    n="$(git -C "$from" rev-list --count "refs/heads/$b" --not ${excludes[@]+"${excludes[@]}"} --remotes=origin 2>/dev/null || echo 0)"
    [ "$n" != 0 ] || continue
    # A branch the remote has, but behind the local one, is named with its count; a branch the remote lacks, alone.
    if git -C "$from" rev-parse -q --verify "refs/remotes/origin/$b" >/dev/null; then
      only+=" $b ($n commit(s) the remote does not have)"
    else
      only+=" $b (not on the remote)"
    fi
  done < <(git -C "$from" for-each-ref --format='%(refname:short)' refs/heads/)
  [ -z "$only" ] || echo "brought, not on the source's remote:$only"
}

# bring: a project cloned into projects/<path>, from a git URL or a local folder.
cmd_bring() {
  local from="${1:-}" rel="${2:-}" dest url local_src="" ref branch
  [ -n "$from" ] && [ -n "$rel" ] && [ $# -eq 2 ] || die 2 "usage: bring <git-url | folder> <path relative to projects/>"
  [[ "$rel" =~ ^[a-z0-9]+(-[a-z0-9]+)*(/[a-z0-9]+(-[a-z0-9]+)*)*$ ]] || die 2 "<path> is kebab-case folders joined by /: $rel"
  dest="$root/projects/$rel"
  # An empty folder is no project: the checkout of a parent repo leaves one where it tracks a nested repo (a gitlink).
  if [ -L "$dest" ] || { [ -e "$dest" ] && { [ ! -d "$dest" ] || [ -n "$(ls -A "$dest")" ]; }; }; then
    die 1 "projects/$rel exists already"
  fi
  if [ -d "$from" ]; then
    local_src="$(physical "$from")"
    case "$local_src/" in "$root/"*) die 1 "the source is inside this workspace: $from" ;; esac
    [ "$(git -C "$local_src" rev-parse --show-toplevel 2>/dev/null)" = "$local_src" ] || die 1 "not the root of a git repo: $from"
  fi
  if [ -n "$local_src" ]; then
    source_damage "$local_src"
    if [ ${#GONE_ALTERNATES[@]} -gt 0 ] && [ ${#DAMAGED_REFS[@]} -gt 0 ]; then
      echo "attention: its objects/info/alternates names ${GONE_ALTERNATES[*]}, which is gone: the objects it borrowed from there are missing (a clone made with --shared or --reference)"
    fi
    if [ ${#DAMAGED_REFS[@]} -gt 0 ] && ! printf '%s\n' ${COMPLETE_REFS[@]+"${COMPLETE_REFS[@]}"} | grep -q '^refs/heads/'; then
      die 1 "nothing of $from can be brought: every branch has a missing object in it or in its history (${DAMAGED_REFS[*]}); bring it from its remote, if it has one, then its local branches with bring-branch"
    fi
  fi
  mkdir -p "$(dirname "$dest")"
  if [ -n "$local_src" ] && [ ${#DAMAGED_REFS[@]} -gt 0 ]; then
    # A damaged folder: only its complete branches and tags, fetched by name into a new repository, so no missing
    # object is carried over. On a failure nothing is left but the empty folder.
    local specs=() head err
    for ref in "${COMPLETE_REFS[@]}"; do specs+=("+$ref:$ref"); done
    git -c init.defaultBranch=main init -q "$dest" || die 1 "could not create projects/$rel"
    if ! err="$(git -C "$dest" fetch -q --no-tags --update-head-ok "$local_src" "${specs[@]}" 2>&1 | tr -d '\000')"; then
      rm -rf "$dest/.git"
      [ -z "$err" ] || printf '%s\n' "$err" >&2
      die 1 "could not fetch the complete branches of $from"
    fi
    head="$(source_git "$local_src" symbolic-ref -q HEAD || true)"
    git -C "$dest" rev-parse -q --verify "$head" >/dev/null 2>&1 ||
      head="$(git -C "$dest" for-each-ref --count=1 --format='%(refname)' refs/heads/)"
    git -C "$dest" symbolic-ref HEAD "$head"
    echo "attention: not brought, a missing object in it or in its history: ${DAMAGED_REFS[*]}"
  elif [ -n "$local_src" ]; then
    git clone -q --no-checkout "$local_src" "$dest" || die 1 "could not clone $from"
    # Every local branch and tag of the folder, the ones never pushed included.
    git -C "$dest" fetch -q --update-head-ok --tags "$local_src" '+refs/heads/*:refs/heads/*' || die 1 "could not fetch the branches of $from"
    git -C "$dest" for-each-ref --format='%(refname)' refs/remotes/origin | while IFS= read -r ref; do
      git -C "$dest" update-ref -d "$ref"
    done
  fi
  if [ -n "$local_src" ]; then
    url="$(git -C "$local_src" remote get-url origin 2>/dev/null || true)"
    if [ -n "$url" ]; then
      git -C "$dest" remote get-url origin >/dev/null 2>&1 || git -C "$dest" remote add origin "$url"
      git -C "$dest" remote set-url origin "$url"
      timeout 120 git -C "$dest" fetch -q origin 2>/dev/null || echo "attention: could not fetch from the remote of the source; run the fetch later"
      echo "origin: the source's remote"
    else
      ! git -C "$dest" remote get-url origin >/dev/null 2>&1 || git -C "$dest" remote remove origin
      echo "attention: the source has no remote; /normalize-projects stops at stage 2 until the repository has one"
    fi
    source_leftovers "$local_src"
  else
    git clone -q --no-checkout "$from" "$dest" || die 1 "could not clone $from"
  fi
  # The clone has no checkout yet: -f writes the files of the branch chosen, developer, else main, else master, else
  # the default branch.
  for branch in developer main master ""; do
    if [ -z "$branch" ]; then
      git -C "$dest" checkout -q -f
    elif git -C "$dest" rev-parse -q --verify "refs/heads/$branch" >/dev/null; then
      git -C "$dest" checkout -q -f "$branch"
    elif git -C "$dest" rev-parse -q --verify "refs/remotes/origin/$branch" >/dev/null; then
      git -C "$dest" checkout -q -f -b "$branch" "origin/$branch"
    else
      continue
    fi
    break
  done
  echo "brought: projects/$rel, on $(git -C "$dest" symbolic-ref -q --short HEAD || echo detached)"
}

# bring-branch: one commit of a local repository outside the workspace (a worktree, a work clone) into projects/<repo>,
# as a new local branch. The folder is only read; the checkout of projects/<repo> is not touched; nothing is pushed.
cmd_bring_branch() {
  local from="${1:-}" repo="${2:-}" ref="${3:-}" branch="${4:-}" dest src sha
  [ $# -eq 4 ] && [ -n "$from" ] && [ -n "$ref" ] && [ -n "$branch" ] ||
    die 2 "usage: bring-branch <folder> <repo> <ref> <branch>"
  case "$ref" in -* | *:*) die 2 "<ref> is a branch of the folder, HEAD or a sha: $ref" ;; esac
  case "$branch" in -*) die 2 "not a valid branch name: $branch" ;; esac
  git check-ref-format --branch "$branch" >/dev/null 2>&1 || die 2 "not a valid branch name: $branch"
  dest="$(project_repo "$repo")"
  src="$(physical "$from")" || die 1 "not found: $from"
  case "$src/" in "$root/"*) die 1 "the source is inside this workspace: $from" ;; esac
  if [ "$(source_git "$src" rev-parse --show-toplevel 2>/dev/null)" != "$src" ]; then
    # The own git folder of a linked worktree, <repo>/.git/worktrees/<name>: a worktree moved with its workspace,
    # whose .git file names a path that is gone, is read through it.
    case "$src" in */.git/worktrees/*/*) die 1 "not the root of a git repo: $from" ;; */.git/worktrees/?*) ;; *) die 1 "not the root of a git repo: $from" ;; esac
    [ -f "$src/commondir" ] && [ "$(source_git "$src" rev-parse --absolute-git-dir 2>/dev/null)" = "$src" ] ||
      die 1 "not the root of a git repo: $from"
  fi
  if ! sha="$(source_git "$src" rev-parse -q --verify "$ref^{commit}")"; then
    ! source_git "$src" rev-parse -q --verify "$ref" >/dev/null ||
      die 1 "$ref of $from points to a missing object: it cannot be brought (a snapshot taken while git wrote it?)"
    die 1 "no commit $ref in $from"
  fi
  ! git -C "$dest" rev-parse -q --verify "refs/heads/$branch" >/dev/null ||
    die 1 "projects/$repo has a branch $branch already: choose another name"
  # A local folder serves its branches and HEAD by name, not a bare sha: a sha is fetched through the branch or HEAD
  # that holds it, then checked.
  if [ "$(source_git "$src" rev-parse -q --verify "$ref")" = "$ref" ]; then
    local holder
    holder="$(source_git "$src" for-each-ref --format='%(refname)' --points-at "$sha" refs/heads/ | head -n 1)"
    [ -n "$holder" ] || { [ "$(source_git "$src" rev-parse HEAD)" = "$sha" ] && holder=HEAD; } ||
      die 1 "no branch or HEAD of $from points at $ref"
    ref="$holder"
  fi
  # git's own errors, NUL bytes of a broken pack taken out, are shown only when the reason is not a missing object.
  local err
  if ! err="$(git -C "$dest" fetch -q --no-tags "$src" "$ref:refs/heads/$branch" 2>&1 | tr -d '\000')"; then
    source_git "$src" rev-list --objects --quiet "$sha" >/dev/null 2>&1 ||
      die 1 "$ref of $from misses an object of its history (a missing object): it cannot be brought"
    [ -z "$err" ] || printf '%s\n' "$err" >&2
    die 1 "could not fetch $ref of $from"
  fi
  [ -z "$err" ] || printf '%s\n' "$err" >&2
  [ "$(git -C "$dest" rev-parse "refs/heads/$branch")" = "$sha" ] ||
    echo "attention: $ref of $from moved while it was fetched: $branch is at $(git -C "$dest" rev-parse --short "refs/heads/$branch")"
  echo "brought: $branch into projects/$repo, at $(git -C "$dest" rev-parse --short "refs/heads/$branch")"
}

# Runs terraform in a module folder: AIWP_TERRAFORM, else the host binary, else the Docker toolbox, where the
# workspace is /work, so host paths in the arguments are mapped there.
tf() {
  local module="$1" var arg envs=() mapped=()
  shift
  if [ -n "${AIWP_TERRAFORM:-}" ]; then
    (cd "$module" && "$AIWP_TERRAFORM" "$@")
  elif command -v terraform >/dev/null 2>&1; then
    (cd "$module" && terraform "$@")
  else
    for var in $(compgen -e | grep -E '^(ARM_|TF_VAR_)' || true); do envs+=(-e "$var"); done
    for arg in "$@"; do mapped+=("${arg//"$root"\//\/work\/}"); done
    WORKSPACE_DIR="$root" docker compose --progress quiet -f "$root/docker/compose.yaml" run --rm -T \
      -w "/work/${module#"$root"/}" ${envs[@]+"${envs[@]}"} terraform "${mapped[@]}"
  fi
}

# Prints the sha256 of a file.
file_sha() {
  sha256sum "$1" | cut -d' ' -f1
}

# apply phase 1 (plan) or phase 2 (apply of the latest plan shown). Terraform runs in a temporary worktree of main
# under .work/clones/_apply/: projects/<repo> stays on developer, untouched, whatever happens.
cmd_apply() {
  local repo="${1:-}" module_rel="${2:-}" mode="${3:-}" plan_arg="${4:-}" src plans key latest plan main_sha wt module
  local want_plan want_sum want_main rc=0 private
  [ -n "$repo" ] && [ -n "$module_rel" ] || die 2 "usage: apply <repo> <module folder> [--apply <plan file>]"
  src="$(project_repo "$repo")"
  case "$module_rel" in /* | *..*) die 2 "<module folder> is relative to projects/$repo" ;; esac
  require_clean_on "$src" developer
  sync_branch "$src" main
  main_sha="$(git -C "$src" rev-parse refs/heads/main)"
  plans="$work_root/_apply"
  mkdir -p "$plans"
  key="${repo//\//-}--${module_rel//\//-}"
  latest="$plans/$key.latest"
  if [ "$mode" = --apply ]; then
    [ -f "$latest" ] || die 1 "no plan shown for $repo $module_rel: run phase 1 first"
    read -r want_plan want_sum want_main <"$latest"
    plan="$(physical "$(dirname "$plan_arg")" 2>/dev/null)/$(basename "$plan_arg")"
    [ "$plan" = "$want_plan" ] || die 1 "not the latest plan shown for $repo $module_rel ($want_plan)"
    # The plan is copied before it is checked, and the copy is what applies: the file under .work/clones cannot change
    # between the check and the apply.
    [ -f "$plan" ] || die 1 "plan file not found: $plan_arg"
    private="$(mktemp -d)"
    cp "$plan" "$private/plan.tfplan"
    [ "$(file_sha "$private/plan.tfplan")" = "$want_sum" ] || { rm -rf "$private"; die 1 "the plan file changed since it was shown: plan again"; }
    [ "$main_sha" = "$want_main" ] || die 1 "main changed since the plan: plan again"
  else
    [ -z "$mode" ] || die 2 "unknown option: $mode"
  fi
  wt="$plans/wt-$key-$(date +%Y%m%d-%H%M%S)-$$"
  git -C "$src" worktree add -q --detach "$wt" "$main_sha"
  # shellcheck disable=SC2064  # the paths go in already expanded: the trap runs after this function returns
  trap "git -C $(printf '%q' "$src") worktree remove --force $(printf '%q' "$wt") 2>/dev/null; git -C $(printf '%q' "$src") worktree prune" EXIT
  module="$(physical "$wt/$module_rel")" || die 1 "module folder not found on main: $module_rel"
  tf "$module" init -input=false
  if [ "$mode" = --apply ]; then
    cp "$private/plan.tfplan" "$plans/.applying-$$.tfplan"
    rm -rf "$private"
    tf "$module" apply -input=false "$plans/.applying-$$.tfplan" || rc=$?
    rm -f "$plans/.applying-$$.tfplan"
    [ "$rc" -eq 0 ] || die 1 "terraform apply failed (exit $rc)"
    rm -f "$plan" "$latest"
    echo "applied: projects/$repo/$module_rel at main $(git -C "$src" rev-parse --short main)"
    return 0
  fi
  plan="$plans/$key-$(date +%Y%m%d-%H%M%S).tfplan"
  tf "$module" plan -input=false -out="$plan"
  printf '%s %s %s\n' "$plan" "$(file_sha "$plan")" "$main_sha" >"$latest"
  tf "$module" show -no-color "$plan"
  echo
  echo "plan: ${plan#"$root"/} (main $(git -C "$src" rev-parse --short main))"
  echo "next, only on the human's request and after the human confirms this plan:"
  echo "      bash scripts/aiwp-cmds.sh apply $repo $module_rel --apply ${plan#"$root"/}"
}

[ $# -ge 1 ] || { usage >&2; exit 2; }
command="$1"
shift
case "$command" in
  --help | -h | help) usage ;;
  gate)
    if [ "${1:-}" = --merge ]; then
      [ $# -eq 3 ] || die 2 "usage: gate --merge <work>/<clone> <sha>"
      cmd_gate_merge "$2" "$3"
    elif [ "${1:-}" = --end-order ]; then
      [ $# -eq 1 ] || die 2 "usage: gate --end-order"
      cmd_gate_end_order
    else
      given="${1:-}"
      [ -n "$given" ] || die 2 "usage: gate <work>/<clone> [--test \"<command>\" | --docs-only | --untested] [--item-test <item>=<command>]..."
      shift
      test_cmd=""
      docs=0
      untested=0
      while [ $# -gt 0 ]; do
        case "$1" in
          --test) [ $# -ge 2 ] || die 2 "--test needs a value"; test_cmd="$2"; shift ;;
          --docs-only) docs=1 ;;
          --untested) untested=1 ;;
          --item-test)
            [ $# -ge 2 ] && [[ "$2" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*=. ]] || die 2 "--item-test needs <item>=<command>"
            ITEM_TESTS+=("$2")
            shift
            ;;
          *) die 2 "unknown option: $1" ;;
        esac
        shift
      done
      [ $((docs + untested + (${#test_cmd} > 0 ? 1 : 0))) -le 1 ] || die 2 "use one of --test, --docs-only and --untested"
      [ "${#ITEM_TESTS[@]}" -eq 0 ] || [ $((docs + untested)) -eq 0 ] || die 2 "--item-test goes with neither --docs-only nor --untested"
      cmd_gate_check "$given" "$test_cmd" "$docs" "$untested"
    fi
    ;;
  apply) cmd_apply "$@" ;;
  developer) cmd_developer "$@" ;;
  checkpoint) cmd_checkpoint "$@" ;;
  bring) cmd_bring "$@" ;;
  bring-branch) cmd_bring_branch "$@" ;;
  *) echo "error: unknown command: $command" >&2; usage >&2; exit 2 ;;
esac
