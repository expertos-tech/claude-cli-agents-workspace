#!/usr/bin/env bash
# The flow lab (maintenance-speed part 1, BR-8, BR-9): one temporary git repository per work, where a request that
# changes git, the flow or its rules proves it. A root on developer, a local bare remote with developer, qa and main,
# and a work clone, running the flow scripts of the branch under change; return points kept by git's own commands; and
# the rehearsal of the git flow, the chain once, each step checked and each refusal tested where it holds. It writes
# only under .work/clones/<work>/agent-flow-lab/ of the main root, which close of tests/caw-work.sh removes with the
# work. It never pushes anywhere but the lab's own bare remote, and never touches this repository's refs.
# The point and step names are kebab-case; the stubs' text and the hook text are meant for the lab, not this script:
# SC2016 does not apply.
# shellcheck disable=SC2016
set -uo pipefail

usage() {
  cat <<'USAGE'
Usage: bash tests/flow-lab.sh <command> <work> [args] [--help]
       bash tests/flow-lab.sh rehearse [options]      (inside a work clone: its own <work>)

The flow lab of a work: .work/clones/<work>/agent-flow-lab/ of the main root (the root whose .work/clones/<work> holds
the calling clone; run inside a work clone, <work> must be that clone's own work), one folder holding:
  root/         the lab's root repository on developer, origin the bare remote below; its first commit is the working
                tree of the branch under change (the tree of the folder this script is in: tracked and untracked
                files, git-ignored ones aside), so the lab runs the flow scripts being changed. tests/check.sh,
                tests/test-install.sh and every tests/test-*.sh there are stubs that record their call in
                proof.log and pass (they fail while proof.fail exists): a plan of the proof stays cheap. The
                Unreleased of CHANGELOG.md and workspace/CHANGELOG.md is emptied there and their sections above
                [0.1.0] left out, so the versions the rehearsal checks come from its own groups alone.
  remote.git/   the local bare remote: developer, qa and main at that first commit, the product's v0.1.0 on it (the
                maintenance has no vm tag yet: its first is vm0.2.0, as in this repository).
  root/.work/clones/<day>-lab-change/root
                the work clone, opened by the lab root's own tests/caw-work.sh open feat/lab-change (the unified
                command with the maintenance profile and the lab root's components), its hooks set; named as the
                command names the clone of a root, after the root's folder (tests/lib/caw_common.py clone-name).
  home/, proof.log, rehearse.log, bin/ (a docker stub, only when Docker is not reachable at open).
  ws/, ws-remotes/, ws-bin/, install-home/
                made by the step projects: the installed workspace, the bare remotes of its repositories, its stand-ins
                of docker and the secret scan, and the HOME of the install (below).
Every command runs in a sandbox: HOME is home/, no global or system git config, the git facades of a session left out
of PATH (the lab root's own tests/facade first for what the session would run), CLAUDECODE=1 with the session
flow-lab, AIWP_GH=false, AIWP_COMPONENTS the lab root's components/scripts and FLOW_SCRIPTS its workspace/scripts
(exported by this script, never on a command line).

Commands:
  open <work>
        Opens the lab (above), then marks the point "opened". Refused when the lab exists: rehearse reuses it,
        close removes it.
  mark <work> <point>
        A return point, by git's own commands, all kept in the lab root's repository under refs/flow-lab/<point>/:
        every ref of the root (root/...), of the remote (remote/...: fetched) and of each clone under the root's
        .work/clones/ (c<n>/...: fetched, with its HEAD, so a clone deleted later comes back), and one commit,
        refs/flow-lab/<point>/state, whose tree holds the manifest (the HEAD of each repository, the clones and the
        work folders), the git config of each repository (the record branch.<name>.* among them), the hooks and
        info/ of each clone, and the git-ignored state the flow reads: .history/ (the owner's orders, the check
        ledger of a proof) of the root and of each clone, the root's .work/merges/ (the flow's lock and log) and a
        clone's .work-branch-hash. Once the step projects made it, the installed workspace too: each repository of
        ws/ and each bare remote of ws-remotes/ (w<n>/...: fetched, with its HEAD; its config, hooks and info/), its
        work folders, and the git-ignored state its flow reads, ws/.history/ and every folder of ws/.work/ but
        clones/. No folder is copied. Marking a point again replaces it.
  back <work> <point>
        Restores the point: every ref of the three repositories (and of each clone) as marked, refs made after it
        deleted; HEAD, config, hooks and the state above as marked; each work tree reset (git reset --hard) and
        cleaned (git clean -ffdx; the root keeps .work/); a clone or work folder made after the mark removed, a
        clone deleted since recreated (git init, then fetched from the root). The installed workspace likewise: its
        repositories, remotes and work folders made after the point removed, the others restored and reset, its
        state as marked; a point marked before the workspace existed removes ws/, ws-remotes/ and install-home/.
        Then it checks the refs against the point and that every work tree is clean, and lays the code over (below).
        Prints one line per repository.
  rehearse [<work>] [--from <step>] [--allow-suites] [--verbose]
        The chain of the git flow once, in order, in the lab (opened when missing; an existing lab goes back to
        "opened" first, or to <step> with --from, and runs from there in the same repository). With no <work>, the
        work of the clone it runs in (.work/clones/<work>/<repo>: the proof of tests/proofs.json, run from the clone);
        outside a work clone, a usage error. A point is marked before each step (its name) and before each
        publication (<step>-publish). Every change of the chain enters developer as /caw-merge does: at the root on
        developer with no change, origin fetched and developer fast-forwarded to it, the clone's sha checked as its
        HEAD and the remote branch, fetched from the clone and fast-forwarded, developer pushed, then close of the work
        (its folder and its remote branch gone) and the next work opened on the same branch; each merge checks that
        only developer moved on the remote (AC-1 of git-flow-revalidation). The steps:
          locks       the merge, the branch types and the locks (git-flow-revalidation AC-1 to AC-6): a work merged
                      as above; the type and base of each branch type (git-flow.py), a work branch into developer and
                      never qa; refusals of open (a way-down name, a permanent slug, a permanent name); a fix of qa
                      and of main opened from their last version; the commit lock (a base that is not the name's);
                      a fix of main carrying a commit of developer: its publication refused by the lock of the
                      repository held by another operation, then by the merge lock, nothing moved; a fix taken to
                      merged (the merge of developer): refused, /caw-bugfix named; a session moving qa or main,
                      merging developer into main, making, moving or deleting a tag, or taking a clone's hooks away,
                      by the facade, by the real git through the clone's hooks and by an interpreter's subprocess,
                      and the root guard on the same lines: each refused, every ref of the remote unchanged; the same
                      commands outside a session (no CLAUDECODE, no Claude Code above them) run; the old human
                      release GIT_GATE_OVERRIDE=human as a prefix, an export, a script, a file read later, a
                      subprocess, through the hooks and on the line: refused like any move, the message suggesting
                      no way around (decision E-4, option 2); a clone whose hooks were removed, opened again: its
                      hooks back, refusing qa and main. Then back to its point "locks", checked as the lab before it.
          candidate   refusals: promote main with no candidate in qa, promote qa with qa equal to developer; a change of
                      the product and the maintenance (workspace/, tests/, both changelogs in groups: a minor and a
                      patch, the same in both) merged into developer, with a migration named for no group; refusals:
                      something pending at the root, the migration (BR-10: the file and each group with its version
                      named, nothing created), then the migration renamed for its group; promote qa --open (v0.2.1-rc.1,
                      vm0.2.1-rc.1: each group a section, 0.2.0 and 0.2.1, the lower one "Published within" the tag, the
                      record of the product's candidate in the newest section of the root's); the version commit;
                      refusals: no order, a sha the proof did not judge, no recorded pass of the plan, a failing proof
                      records nothing and names the route of its finding (a fix/<slug> clone and /caw-merge, then
                      /caw-promote qa again), the publication after it refused, nothing moved (git-flow-revalidation
                      AC-9, AC-41); the plan proved through tests/caw-work.sh run; a remote with no atomic push: one ref
                      at a time, the branches first, each checked on the remote before the next (bugfix-flow BR-2),
                      then back to candidate-publish; all or nothing (AC-20): a remote refusing a part of the atomic
                      push (the maintenance's tag), refused with no branch and no tag moved; the publication (one push of developer, qa and both tags, checked by a
                      pre-receive hook that records it, AC-8; both tags annotated on it, the closing check); back to
                      candidate-publish (the refs of the root, the remote and each clone, the caw.* config, .history/
                      with the orders and the check ledger, .work/merges/ and .work-branch-hash as marked), the same
                      publication again (the same commit and tags); refusal: the same publication again (the order
                      spent). Each publication pushes one tag per series, on its newest version.
          second      the lab's request (AC-28): written and recorded (to-do) in a work, merged, started at the root
                      (its transition commit, doing) and run by the next work, which merged moves to dev; a second
                      change, two new groups; the second candidate (v0.3.0-rc.1, vm0.3.0-rc.1: 0.2.2 and 0.3.0 numbered
                      above the cycle in qa, whose sections stay; the request moved to qa inside its version commit);
                      off the chain, a change merged into developer after it opened: its publication refused, qa unmoved
                      (AC-10); a company term in what leaves: a warning (its place, never the term, and the route to
                      keep it), nothing moved; the publication with --accept-terms (the owner keeps the term: recorded
                      next to the terms list, said as kept, the term never printed); the first candidate's tags still on
                      their commit (AC-10); then a fix of qa in that cycle (### Fixed, the category form): a section of
                      its own, the next patch of qa's candidate (v0.3.1-rc.1, vm0.3.1-rc.1, bugfix-flow BR-5), the
                      cycle's sections and "Published within" lines as published; a protected qa (AC-21: a pre-receive
                      hook, a gh stand-in): the pull request of bugfix-qa/<tag>, nothing published or tagged, a rerun
                      waiting, merged on the server, the tags on the merge, its branch gone; back to its point, then
                      published (no request moved), its way down.
          production  each case marked "off" runs from a point of its own and goes back to it, so the chain goes on as
                      before. Off: later work with no changelog entry, promote qa refused, nothing to release (AC-12). A
                      later group of the maintenance on developer. Off: the maintenance alone in the open cycle:
                      vm0.4.0-rc.1 alone, in one push, no product tag (AC-18). Off: main holding a commit no candidate
                      has: promote main refused for the owner (AC-15, git-flow BR-31; the join is the product's). Off: a
                      commit made on qa after its newest candidate: the production publishes main as the candidate plus
                      its version commit, without it, qa not moved (AC-13). Off: a product candidate tagged in qa
                      outside the newest candidate: a state no step matches, promote main stops and asks the owner
                      (AC-26). Refusal: promote main while its clone is open; promote main (v0.3.1, vm0.3.1: the cycle
                      at its highest version, the fix's, bugfix-flow BR-10; workspace/VERSION; every candidate
                      section of the cycle final, the lower ones "Published within" the final tag, so none is named
                      replaced; the request moved to main inside its version commit). Off: a page with a
                      broken link, no index and a Markdown finding, and docs/hooks.md (which docs/README.md links)
                      deleted, amended into the version commit: the publication refused, each named, main unmoved, the
                      route of /caw-bugfix qa named (AC-16, AC-41). Refusal: no recorded pass. Off: a protected main
                      (AC-21): the pull request of promote-main/v0.3.1 as for the fix. The publication (the document
                      proof among it), then back to its point and published again: the same commit and tags, and once
                      more after it ended: nothing changed (AC-26); the cycle close down to developer (a way-down clone,
                      its changelog conflict adapted as the session would, by the product's close_text: the published
                      sections, the later group kept under Unreleased; its proof, its publication), then back to its
                      point and run again: the same tags, branches, trees and number of commits (AC-26); the cycle close
                      again changes no file, branch or tag (AC-14). Off: a file not committed at the root and a commit
                      of the remote the root's developer lacks: the closing check of the cycle close fails naming each;
                      off: the root's developer a commit ahead of the remote, the closing check on it names it (AC-27).
                      The request in main on qa and developer. Off: a cycle of the maintenance alone (vm0.4.0-rc.1, then
                      vm0.4.0 alone: its plan says the product unchanged, AC-35) and then one of the product alone
                      (v0.3.2-rc.1 vm0.4.1-rc.1, then v0.3.2 vm0.4.1 in one push: its plan says the maintenance
                      unchanged and proves the documents, AC-19).
          fix-qa      a fix of qa: its migration records written at open (migration/index.json and the guide
                      migration/<work>.md, one commit pushed by the hooks); refusal: a fix with nothing to release; its
                      corrections suggested and recorded (tests/caw-work.sh migration): one merge, one already-fixed
                      (developer holds the same change), one merge of LICENSE; bugfix --version (the candidates
                      v0.3.2-rc.1, vm0.3.2-rc.1: a patch of each series; no gap of the records; the status published in
                      the version commit; the plan of its proof: the check of a merge), first refused under the
                      /caw-bugfix qa that opened the fix alone, then run under /caw-bugfix --merge; refusals: tags
                      other than those printed, no recorded pass of its plan; the plan proved through
                      tests/caw-work.sh run;
                      off: qa moved since the fix opened, the publication refused, nothing moved (AC-24); the
                      publication, then back to its point and published again: the same commit and tags, and once more
                      after it ended: nothing changed (AC-26); no request moved (AC-28); its way down (merged and
                      synchronized recorded in the way-down clone), carrying only the fix (AC-22), developer's descent
                      tag down/vm0.3.2-rc.1 (bugfix-flow BR-7); developer's record: every outcome, the status done.
          fix-main    a fix of main, its records as above: one correction merge, one adapt (LICENSE, which the fix of qa
                      changed on qa, at another line); bugfix --version (the patches v0.3.2, vm0.3.2: qa's candidate
                      v0.3.2-rc.1 never blocks them); its proof as above; a protected main (AC-21) as for the fix of qa,
                      back to its point; the publication; its ways down main -> qa -> developer (the guide of each step
                      printed; the step into qa left uncommitted for the correction to adapt, or a changelog conflict
                      adapted as the session would: a union of both sides; the outcomes the session records, adapted
                      with its notes; refused with no recorded pass of the plan of the adaptation, its validations, then
                      proved through tests/caw-work.sh run and published; a clean merge published with no proof; off, at
                      the way-down clone into developer, merged: a commit on another branch or a detached HEAD refused
                      by its commit lock (AC-25), developer moved since it opened: its publication refused, nothing
                      moved (AC-24)); each step carrying only the fix, no version going back, the fix done only after
                      its last step (AC-23); qa's new candidates v0.3.3-rc.1, vm0.3.3-rc.1 on the merge of its way down
                      (it held the version the fix took, bugfix-flow BR-6), developer's descent tag down/vm0.3.3-rc.1
                      (BR-7); no request moved (AC-28); developer's record: every outcome of both steps, the status
                      done; qa's: the fix's own record and the fix of qa's merged by the merge driver of
                      migration/index.json.
          projects    the product's side of the flow in an installed workspace (BR-7), each case marked "off" from a
                      point of its own and back to it. Off: install.sh of the branch under change from the lab's
                      remote, which holds vm0.9.0 above every vX tag: it checks out the newest vX.Y.Z (AC-34), HOME,
                      the data folder and ~/.local/bin in install-home/, docker a stand-in with no engine, no terminal
                      and no workspace folder. The workspace (ws/: a copy of the lab root's workspace/ with stand-ins of
                      validate.sh, docker and the secret scan; custom/ and invented repositories, each with its bare
                      remote: the library billing-sdk, the root repository acme holding acme/billing-api and
                      acme/billing-web, the plain folder acme-tools holding acme-tools/billing-cli; each a test.sh run
                      by --test), point projects-ws. Off: a POC and a tool committed in custom/ and a new POC never
                      committed, made repositories of their own by scripts/custom-repos.sh apply, with their history,
                      ignored by custom/, nothing lost, a second apply changing nothing (AC-37, AC-33). Off: the
                      adoption of qa (scripts/aiwp-cmds.sh qa): at a candidate published in QA with a fix of main
                      outside the flow (a way down recorded), at the tip of main with nothing published; main never
                      moved, a second adoption changing nothing (AC-32); interrupted after qa was created, run again,
                      it ends where an uninterrupted one does; a record naming no target stops and asks (AC-26). The
                      listing of promote qa --plan, a selected project with pending work refused (AC-38, AC-29); the
                      first promotion to qa of acme and acme-tools, ordered by the dependency graph, each repository by
                      its own rules, an empty Unreleased from the commit subjects (AC-29, AC-31, AC-39), point
                      projects-qa; the library's candidate taken by billing-api; the production of acme, one suite
                      among several failing first, nothing published, then green, the references and lockfile made
                      final (AC-36, AC-29, AC-39), point projects-production. Off: main of billing-cli holding a
                      commit never homologated, developer at that old main with no later work: the first production
                      joins main to the candidate, the cycle close keeps the commit on developer, a later promotion
                      brings it whole (AC-15). The second production, with later work on developer: the proof of an
                      earlier cycle never reused, the join (AC-17, AC-15), point projects-bugfix; a fix of main of the
                      library and billing-api, its publication refused under the /bugfix main that opened it, then
                      published under /bugfix --merge <work> (bugfix-flow BR-13, BR-14) in dependency order and taken
                      down main -> qa -> developer carrying only the fix (AC-30).
        Each heavy command a plan or a way down names (a suite: tests/check.sh but --validations, --merge, --list and
        --part product --floor; a tests/test-*.sh; a test installation: tests/test-install.sh) is reported per step;
        the plans are proved through the stubs, as the session would, in their clones. By default (AC-5, AC-6 of
        maintenance-speed part 1) it also checks that the plan of each promotion, fix and adapted way down names no
        suite and no test installation, that no way down names one, and that no stub of a suite or of the test
        installation is called in any step (proof.log).
        A failing check prints the step, the command, its exit code and its output, and exits 1: fix the script, then
        rehearse --from <step> goes back to that point and runs again from there, with the fixed code.
        --allow-suites      leaves those checks out (the heavy commands are still reported); --expect-no-suites,
                            their switch before they were the default, is still accepted.
        --verbose           every check, not only the steps.
  status <work>
        The points marked, then one line per repository: the root, the remote, the work clone, and any other clone
        with the branch of its record (bash tests/caw-work.sh --dry-run record <work>; a release path: release).
  flow <work> -- <args of tests/caw-work.sh>
        Runs the lab root's tests/caw-work.sh with those arguments, from the lab root, in the sandbox, as the session
        would (for a step by hand: publishing again after back).
  order <work> promote|bugfix qa|main | bugfix --merge [<fix work>]
        Records the owner's order in the lab root, as tests/caw-order.py would for /caw-promote or /caw-bugfix
        (--merge: the order that versions, publishes, takes down and closes a fix).
  close <work>
        Removes the lab (read-only files included). Nothing to remove: says so.

The code laid over: before rehearse runs (and at the end of back), each script of tests/, workspace/scripts/ and
components/scripts/ (*.sh, *.py, *.json, the facades) of the branch under change that differs from the lab root's copy is copied over it, marked
skip-worktree (git update-index) or, when new, excluded in the root's .git/info/exclude: the lab runs the fixed code
with nothing left uncommitted at its root. Prints "code: N file(s) ..." when there is any.

Exit codes: 0 ok; 1 a failed check, a refusal of this script, a step that failed; 2 usage error.

Examples:
  bash tests/flow-lab.sh rehearse 2026-12-06-request-speed
  bash tests/flow-lab.sh rehearse 2026-12-06-request-speed --from production
  bash tests/flow-lab.sh rehearse                                     # inside the work clone of that work
  bash tests/flow-lab.sh mark 2026-12-06-request-speed before-publish
  bash tests/flow-lab.sh back 2026-12-06-request-speed candidate-publish
  bash tests/flow-lab.sh flow 2026-12-06-request-speed -- promote qa 2026-12-07-promote-qa <sha>
  bash tests/flow-lab.sh status 2026-12-06-request-speed
  bash tests/flow-lab.sh close 2026-12-06-request-speed
USAGE
}

die() {
  local code="$1"
  shift
  echo "error: $*" >&2
  exit "$code"
}

STEPS=(locks candidate second production fix-qa fix-main projects)
POINT_RE='^[a-z0-9][a-z0-9-]{0,62}$'
# The folder name of a clone of the lab root, as the unified command names it (resolve: caw_common.py clone-name).
CLONE=""
LAB_BRANCH=feat/lab-change
TERM_WORD="flowlab""corp"
# The request of the lab (git-flow-revalidation AC-28): to-do, doing, dev, qa and main along the chain.
REQ=flow-lab-request
REQ_OPEN=""
DOWN_PROBE=""
DOWN_PROBED=""

# The tree of the branch under change: the repository this script is in.
SELF="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
# The main root: the root whose .work/clones/<work>/ holds SELF as a work clone (the one rule of
# tests/lib/caw_common.py: the shape tests/caw-work.sh open makes), else SELF itself.
MAIN="$(python3 -I -B "$SELF/tests/lib/caw_common.py" main-root "$SELF")" ||
  die 1 "the main root cannot be told (tests/lib/caw_common.py, above)"
OWN_WORK=""
[ "$MAIN" = "$SELF" ] || OWN_WORK="$(basename "$(dirname "$SELF")")"
# The scenario of the fix of main the product's suite runs too (AC-13 of bugfix-migration), from the branch under change.
# shellcheck source=/dev/null
. "$SELF/workspace/scripts/tests/git-flow/migration-parity.sh"

# The git facades of a session leave PATH: the lab puts its own root's facade first where the session would have it.
kept=""
IFS=: read -r -a path_entries <<<"${PATH:-}"
for entry in ${path_entries[@]+"${path_entries[@]}"}; do
  case "${entry%/}" in */tests/facade | */scripts/facade) continue ;; esac
  kept="$kept:$entry"
done
PATH="${kept#:}"
export PATH
unset kept path_entries entry
REAL_HOME="${HOME:-}"

LAB=""
LR=""
RM=""
# The installed workspace of the step projects (BR-7 of git-flow-revalidation) and the bare remotes of its repositories.
WS=""
WR=""
VERBOSE=0
EXPECT=1
STEP=""
OUT=""
RC=0
LASTCMD=""
CHECKS=0
HEAVY=()
SYNC_IN_BACK=1
PUBLISHED=""
TODAY="$(date +%Y-%m-%d)"

# The sandbox of every command of the lab (see usage).
lab_env() {
  export HOME="$LAB/home"
  export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 GIT_TERMINAL_PROMPT=0
  export GIT_AUTHOR_NAME=flow-lab GIT_AUTHOR_EMAIL=flow-lab@example.com
  export GIT_COMMITTER_NAME=flow-lab GIT_COMMITTER_EMAIL=flow-lab@example.com
  unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES GIT_CEILING_DIRECTORIES
  unset CLAUDE_ENV_FILE GIT_SSH_COMMAND
  export CLAUDECODE=1 CLAUDE_CODE_SESSION_ID=flow-lab
  export AIWP_WORKSPACE="$LAB/home/no-workspace" AIWP_GH=false
  # The lab root's own components and flow scripts: the unified command and the product's flow libraries read them.
  export AIWP_COMPONENTS="$LR/components/scripts" FLOW_SCRIPTS="$LR/workspace/scripts"
  export DOCKER_CONFIG="${DOCKER_CONFIG:-$REAL_HOME/.docker}"
  if [ -x "$LAB/bin/docker" ]; then
    case ":$PATH:" in *":$LAB/bin:"*) ;; *) PATH="$LAB/bin:$PATH" ;; esac
    export PATH
  fi
}

# Validates <work> and sets LAB, LR, RM.
resolve() {
  local work="$1"
  # The product's work-name pattern (workspace/scripts/guard-bash.py WORK_NAME, through tests/lib/caw_common.py).
  python3 -I -B "$SELF/tests/lib/caw_common.py" work-name "$work" || die 2 "<work> must be <yyyy-mm-dd>-<kebab-slug>: $work"
  if [ -n "$OWN_WORK" ] && [ "$work" != "$OWN_WORK" ]; then
    die 2 "this clone is of the work $OWN_WORK: its lab is bash tests/flow-lab.sh <command> $OWN_WORK"
  fi
  [ -d "$MAIN/.work/clones/$work" ] || die 1 "no work .work/clones/$work at $MAIN: open the work first (bash tests/caw-work.sh open)"
  LAB="$MAIN/.work/clones/$work/agent-flow-lab"
  LR="$LAB/root"
  RM="$LAB/remote.git"
  CLONE="$(python3 -I -B "$SELF/tests/lib/caw_common.py" clone-name "$LR")" || die 1 "the name of a clone of the lab root cannot be told"
  WS="$LAB/ws"
  WR="$LAB/ws-remotes"
}

need_lab() {
  [ -d "$LR/.git" ] && [ -d "$RM" ] || die 1 "no lab at ${LAB#"$MAIN"/}: bash tests/flow-lab.sh open <work> (rehearse opens it too)"
  lab_env
}

log() { [ -z "$LAB" ] || [ ! -d "$LAB" ] || printf '%s\n' "$*" >>"$LAB/rehearse.log"; }

# --- Running commands as the session would --------------------------------------------------------------------------

# The lab root's tests/caw-work.sh, from the lab root, its facade first on PATH. Output in OUT, exit code in RC.
cw() {
  LASTCMD="bash tests/caw-work.sh $*"
  OUT="$(cd "$LR" && PATH="$LR/tests/facade:$PATH" bash "$LR/tests/caw-work.sh" "$@" 2>&1)"
  RC=$?
  log "\$ $LASTCMD  [exit $RC]" "$OUT"
}

# git in a folder of the lab as the session runs it: the lab facade first on PATH. Output in OUT, exit code in RC.
sg() {
  local dir="$1"
  shift
  LASTCMD="git -C ${dir#"$LAB"/} $*"
  OUT="$(cd "$dir" && PATH="$LR/tests/facade:$PATH" git "$@" 2>&1)"
  RC=$?
  log "\$ $LASTCMD  [exit $RC]" "$OUT"
}

# A command of the session that is not git itself (a shell, an interpreter, a script) in a folder of the lab, the lab
# facade first on PATH, as the session's environment has it. Output in OUT, exit code in RC.
sx() {
  local dir="$1"
  shift
  LASTCMD="in ${dir#"$LAB"/}: $*"
  OUT="$(cd "$dir" && PATH="$LR/tests/facade:$PATH" "$@" 2>&1)"
  RC=$?
  log "\$ $LASTCMD  [exit $RC]" "$OUT"
}

# A command of the session with no facade on PATH: the real git, held only by the hooks of a clone. Output in OUT, exit
# code in RC.
hx() {
  local dir="$1"
  shift
  LASTCMD="with no facade, in ${dir#"$LAB"/}: $*"
  OUT="$(cd "$dir" && "$@" 2>&1)"
  RC=$?
  log "\$ $LASTCMD  [exit $RC]" "$OUT"
}

# A command of a terminal outside Claude Code, in a folder of the lab: CLAUDECODE and CLAUDE_CODE_SESSION_ID removed,
# run by a grandchild whose parent has exited (a double fork), so no Claude Code process is above it even when the
# rehearsal runs inside a session (git-flow.py session reads both); the lab facade first on PATH, to show it steps
# aside. Its exit code comes back through a pipe. Output in OUT, exit code in RC.
outside() {
  local dir="$1"
  shift
  LASTCMD="outside a session, in ${dir#"$LAB"/}: $*"
  OUT="$(cd "$dir" && PATH="$LR/tests/facade:$PATH" env -u CLAUDECODE -u CLAUDE_CODE_SESSION_ID python3 -I -c '
import os, subprocess, sys, time
read, write = os.pipe()
middle = os.fork()
if middle == 0:
    os.close(read)
    parent = os.getpid()
    if os.fork() == 0:
        while os.getppid() == parent:
            time.sleep(0.005)
        code = subprocess.call(sys.argv[1:])
        os.write(write, str(code).encode())
    os._exit(0)
os.close(write)
os.waitpid(middle, 0)
answer = b""
while True:
    chunk = os.read(read, 16)
    if not chunk:
        break
    answer += chunk
sys.exit(int(answer) if answer else 1)
' "$@" 2>&1)"
  RC=$?
  log "\$ $LASTCMD  [exit $RC]" "$OUT"
}

# The root guard of the lab root on a command line run from a folder: its PreToolUse hook (tests/caw-guard.sh bash) fed
# the hook JSON, as Claude Code feeds it. OUT is its decision JSON, or nothing.
guard_line() { # dir line
  LASTCMD="the root guard on [$2] from ${1#"$LAB"/}"
  OUT="$(python3 -I -c 'import json, sys; print(json.dumps({"tool_input": {"command": sys.argv[2]}, "cwd": sys.argv[1]}))' \
    "$1" "$2" | bash "$LR/tests/caw-guard.sh" bash 2>&1)"
  RC=$?
  log "\$ $LASTCMD  [exit $RC]" "$OUT"
}
denied_line() { # what dir line
  guard_line "$2" "$3"
  case "$RC:$OUT" in
    0:*'"permissionDecision": "deny"'*) ok "$1: the root guard denies [$3]" ;;
    *) fail "$1: the root guard does not deny [$3]" ;;
  esac
}

# The owner's order of the session flow-lab: <kind> <target>, recorded by the lab root's own UserPromptSubmit hook
# (tests/caw-order.py, through the product's session-title.py: under a lock, never through a link) from the prompt
# /caw-<kind> <target>, as the owner's typing would; a record that did not grow fails.
write_order() {
  local file before after
  file="$(python3 -I -B "$LR/tests/lib/caw_common.py" merge-orders "$LR")/$1/flow-lab"
  before="$({ wc -l <"$file"; } 2>/dev/null || echo 0)"
  LASTCMD="tests/caw-order.py < /caw-$1 $2"
  OUT="$(printf '{"session_id": "flow-lab", "hook_event_name": "UserPromptSubmit", "prompt": "/caw-%s %s"}' "$1" "$2" |
    (cd "$LR" && python3 -I -B "$LR/tests/caw-order.py") 2>&1)"
  RC=$?
  after="$({ wc -l <"$file"; } 2>/dev/null || echo 0)"
  [ "$RC" -eq 0 ] && [ "$after" -gt "$before" ] || fail "the order /caw-$1 $2 was not recorded in ${file#"$LAB"/}"
}

remote_sha() { git -C "$RM" rev-parse -q --verify "$1^{commit}" 2>/dev/null || echo none; }
proof_count() { if [ -f "$LAB/proof.log" ]; then wc -l <"$LAB/proof.log" | tr -d ' '; else echo 0; fi; }
# The record of a work of the lab (key=value lines, branch first), read through the lab root's command with nothing
# written: bash tests/caw-work.sh --dry-run record <work> [<key>...].
lab_record() { # work [key...]
  (cd "$LR" && bash "$LR/tests/caw-work.sh" --dry-run record "$@" 2>/dev/null)
}
# The work clone of the lab: the clone of a *-lab-change work whose record names the branch feat/lab-change.
work_clone() {
  local w said
  for w in "$LR"/.work/clones/*-lab-change; do
    [ -d "$w/$CLONE/.git" ] || continue
    said="$(lab_record "${w##*/}")" || continue
    case $'\n'"$said"$'\n' in *$'\n'"branch=$LAB_BRANCH"$'\n'*) echo "$w/$CLONE"; return 0 ;; esac
  done
  return 1
}

# --- Checks -----------------------------------------------------------------------------------------------------------

fail() {
  local indented
  indented="$(printf '%s\n' "$OUT" | sed 's/^/    /')"
  {
    echo "FAIL step ${STEP:-?}: $1"
    echo "  command: $LASTCMD (exit $RC)"
    echo "  output:"
    printf '%s\n' "$indented"
    if [ -n "$STEP" ]; then
      echo "  fix the script, then: bash tests/flow-lab.sh rehearse $WORK --from $STEP"
    fi
  } >&2
  log "FAIL step ${STEP:-?}: $1"
  exit 1
}
ok() {
  CHECKS=$((CHECKS + 1))
  [ "$VERBOSE" -eq 0 ] || echo "  ok: $1"
  log "ok: $1"
}
check() { if [ "$2" -eq 0 ]; then ok "$1"; else fail "$1"; fi; }
rc_is() { if [ "$RC" -eq "$1" ]; then ok "$2 (exit $1)"; else fail "$2: exit $1 expected"; fi; }
rc_not() { if [ "$RC" -ne "$1" ]; then ok "$2 (exit $RC)"; else fail "$2: an exit other than $1 expected"; fi; }
has() { case "$OUT" in *"$1"*) ok "says [$1]" ;; *) fail "the output lacks [$1]" ;; esac; }
hasnt() { case "$OUT" in *"$1"*) fail "the output holds [$1]" ;; *) ok "does not say [$1]" ;; esac; }
eq() { if [ "$2" = "$3" ]; then ok "$1"; else fail "$1: expected [$2], got [$3]"; fi; }
# Checks that the command was refused: an exit other than 0 and a refusal said.
refused() { # what
  if [ "$RC" -eq 0 ]; then fail "$1: it ran (exit 0)"; fi
  case "$OUT" in *refused*) ok "$1 (exit $RC)" ;; *) fail "$1: no refusal said" ;; esac
}
# Checks that a refusal never suggests a way around the locks (decision E-4 of git-flow, option 2: no human release
# inside a session): no word of the old release, the lab's own paths left out of the reading.
neutral() { # what
  local text
  text="$(printf '%s' "${OUT//"$LAB"/<lab>}" | tr '[:upper:]' '[:lower:]')"
  case "$text" in
    *override* | *release* | *human*) fail "$1: the message hints at a way around" ;;
    *) ok "$1: the message suggests no way around" ;;
  esac
}
absent() { if [ ! -e "$1" ]; then ok "nothing left: ${1#"$LAB"/}"; else fail "left behind: ${1#"$LAB"/}"; fi; }
# The lines of the section <label> of a changelog (its heading "## [<label>]" aside), up to the next section.
section_of() { # file label
  awk -v h="## [$2]" 'index($0, h) == 1 { on = 1; next } on && /^## \[/ { exit } on' "$1"
}
# Checks that the section <label> of a changelog holds the line <text>.
in_section() { # what file label text
  if section_of "$2" "$3" | grep -qxF -- "$4"; then ok "$1"; else OUT="$(section_of "$2" "$3")"; fail "$1: [$3] lacks [$4]"; fi
}
# Checks that the first line of the section <label> of a changelog is its group's title in bold, as a sentence.
titled() { # file label title
  eq "[$2] of ${1#"$LAB"/} opens with its title" "**$3**." "$(section_of "$1" "$2" | awk 'NF { print; exit }')"
}
# Checks that a publication's tags are one per series (v, vm), and that no tag names a lower version of it.
one_tag_per_series() { # tags lower-versions (X.Y.Z, space separated; their -rc.N or final tag must not exist)
  local t v n=0 m=0 rcn=""
  for t in $1; do
    case "$t" in vm*) m=$((m + 1)) ;; v*) n=$((n + 1)) ;; esac
    case "$t" in *-rc.*) rcn="-rc.${t##*-rc.}" ;; esac
  done
  [ "$n" -le 1 ] && [ "$m" -le 1 ]
  check "one tag per series: $1" $?
  for v in $2; do
    eq "no tag on the lower version $v" "none none" "$(remote_sha "refs/tags/v$v$rcn") $(remote_sha "refs/tags/vm$v$rcn")"
  done
}

# 0 when a command runs a suite or a test installation: tests/test-install.sh; tests/check.sh but its validations
# (--validations), the check of the recorded proofs of a merge (--merge: a suite there only when a proof of an area
# the difference touches is missing, which the lab's stubs never are), --list and --part product --floor (the gate's
# checks alone); any tests/test-*.sh, a scripts/tests/ suite or check-workspace.sh.
is_suite() {
  local c=" $1 "
  case "$c" in
    *tests/test-install.sh*) return 0 ;;
    *tests/check.sh*)
      case "$c" in *" --validations "* | *" --merge "* | *" --list "*) return 1 ;; esac
      case "$c" in *" --part product "*) case "$c" in *" --floor "*) return 1 ;; esac ;; esac
      return 0
      ;;
    *tests/test-* | *scripts/tests/* | *check-workspace.sh*) return 0 ;;
  esac
  return 1
}

# The calls of a stub of the lab (proof.log) that ran a suite or a test installation (is_suite), counted.
suite_calls() {
  local n=0 when name args
  if [ -f "$LAB/proof.log" ]; then
    while IFS=$'\t' read -r when name args; do
      [ -n "$when" ] || continue
      if is_suite "$name $args"; then n=$((n + 1)); fi
    done <"$LAB/proof.log"
  fi
  echo "$n"
}

# The heavy commands a text names (a plan, a way down's next line), one per line.
named_heavy() {
  printf '%s\n' "$1" |
    grep -oE 'bash (tests/check\.sh|tests/test-[A-Za-z0-9_-]+\.sh|workspace/scripts/check-workspace\.sh|workspace/scripts/tests/[A-Za-z0-9/_.-]+\.sh)[^);"]*' |
    sed 's/[ .,]*$//' |
    while IFS= read -r c; do if is_suite "$c"; then printf '%s\n' "$c"; fi; done
}

# --- Points ---------------------------------------------------------------------------------------------------------

# The clones under the lab root, one path per line (relative to the root).
lab_clones() {
  local c
  for c in "$LR"/.work/clones/*/*; do
    [ -d "$c/.git" ] || continue
    printf '%s\n' "${c#"$LR"/}"
  done
}
head_of() { git -C "$1" symbolic-ref -q HEAD 2>/dev/null || echo detached; }

# Adds the files of a folder to an --index-info list under <prefix>, their blobs written in the root.
add_dir() { # src prefix out
  local src="$1" prefix="$2" out="$3" list
  [ -d "$src" ] || return 0
  list="$(mktemp)"
  (cd "$src" && find . -type f) | sed 's#^\./##' | LC_ALL=C sort >"$list"
  if [ -s "$list" ]; then
    awk -v p="$src/" '{ print p $0 }' "$list" | git -C "$LR" hash-object -w --no-filters --stdin-paths >"$list.sha" ||
      { rm -f "$list" "$list.sha"; return 1; }
    paste "$list" "$list.sha" | while IFS=$'\t' read -r rel sha; do
      if [ -x "$src/$rel" ]; then printf '100755 %s\t%s/%s\n' "$sha" "$prefix" "$rel"; else printf '100644 %s\t%s/%s\n' "$sha" "$prefix" "$rel"; fi
    done >>"$out"
  fi
  rm -f "$list" "$list.sha"
}
add_file() { # file path out
  local sha
  [ -f "$1" ] || return 0
  sha="$(git -C "$LR" hash-object -w --no-filters "$1")" || return 1
  printf '100644 %s\t%s\n' "$sha" "$2" >>"$3"
}

# Prints "update <dst><name> <sha>" lines for every ref of a repository but refs/flow-lab/.
ref_updates() { # repo dst-prefix
  git -C "$1" for-each-ref --format='%(objectname) %(refname)' refs/ |
    awk -v p="$2" '$2 !~ /^refs\/flow-lab\// { sub(/^refs\//, "", $2); print "update " p $2 " " $1 }'
}

# The repositories of the installed workspace of the step projects (BR-7), one path per line relative to the lab: each
# repository under ws/ (a .git folder: the repositories of projects/, custom/ and its POCs and tools, the product's
# clones of ws/.work/clones/; a worktree, whose .git is a file, aside), then each bare remote of ws-remotes/.
ws_repos() {
  local d
  [ -d "$WS" ] || return 0
  find "$WS" \( -path "$WS/.work/release-tests" -o -path "$WS/.work/undone-repos" -o -path "$WS/.work/custom-main" \) -prune -o \
    -type d -name .git -prune -print 2>/dev/null | sed -e 's#/\.git$##' -e "s#^$LAB/##" | LC_ALL=C sort
  for d in "$WR"/*.git; do
    [ -d "$d" ] || continue
    printf '%s\n' "${d#"$LAB"/}"
  done
}

# The installed workspace in a point (BR-7), kept like a clone: each repository of ws_repos (w<n>: its refs fetched
# into the lab root with its HEAD, a bare one with its HEAD in the manifest; its config, hooks and info/), each work
# folder of ws/.work/clones/, and the git-ignored state the product's flow reads: ws/.history/ (the orders) and every
# folder of ws/.work/ but clones/ (the locks and logs of .work/merges/, the records of a way down). Nothing when the
# workspace is not there.
mark_ws() { # P manifest lines
  local P="$1" manifest="$2" lines="$3" m=0 c d
  [ -d "$WS" ] || return 0
  printf 'ws\tpresent\n' >>"$manifest"
  while IFS= read -r c; do
    [ -n "$c" ] || continue
    m=$((m + 1))
    if [ -d "$LAB/$c/.git" ]; then
      git -C "$LR" fetch -q --no-tags --no-write-fetch-head "$LAB/$c" "+refs/*:$P/w$m/*" "+HEAD:$P/head/w$m" ||
        die 1 "could not keep the refs of $c"
      printf 'wrepo\t%s\t%s\t%s\n' "$m" "$c" "$(head_of "$LAB/$c")" >>"$manifest"
      { add_file "$LAB/$c/.git/config" "w$m/config" "$lines" && add_dir "$LAB/$c/.git/hooks" "w$m/hooks" "$lines" &&
        add_dir "$LAB/$c/.git/info" "w$m/info" "$lines"; } || die 1 "could not keep the state of $c"
    else
      git -C "$LR" fetch -q --no-tags --no-write-fetch-head "$LAB/$c" "+refs/*:$P/w$m/*" || die 1 "could not keep the refs of $c"
      printf 'wbare\t%s\t%s\t%s\n' "$m" "$c" "$(head_of "$LAB/$c")" >>"$manifest"
      { add_file "$LAB/$c/config" "w$m/config" "$lines" && add_dir "$LAB/$c/hooks" "w$m/hooks" "$lines"; } ||
        die 1 "could not keep the state of $c"
    fi
  done < <(ws_repos)
  for d in "$WS"/.work/clones/*/; do
    [ -d "$d" ] || continue
    d="${d%/}"
    printf 'wwork\t%s\n' "${d##*/}" >>"$manifest"
  done
  add_dir "$WS/.history" ws/history "$lines" || die 1 "could not keep the state of the workspace"
  for d in "$WS"/.work/*/; do
    [ -d "$d" ] || continue
    d="${d%/}"
    [ "${d##*/}" != clones ] || continue
    add_dir "$d" "ws/work/${d##*/}" "$lines" || die 1 "could not keep the state of the workspace"
  done
}

# Restores the installed workspace of a point (mark_ws): with none in it, the workspace, its remotes and the lab's
# install home leave; else the repositories and work folders made after it leave, each one kept is restored (made
# again when gone: git init, then fetched from the lab root), its work tree reset and cleaned (git clean -fdx: a
# repository inside it, which its parent ignores, stays), and the state of ws/.history/ and ws/.work/ comes back.
# Then the refs of each one and its clean work tree are checked; prints the number of repositories, or fails.
back_ws() { # point state manifest
  local p="$1" P="refs/flow-lab/$1" state="$2" manifest="$3" c n path head w name bad=0 count=0
  if ! printf '%s\n' "$manifest" | grep -qx "ws	present"; then
    remove_tree "$WS"
    remove_tree "$WR"
    remove_tree "$LAB/install-home"
    echo 0
    return 0
  fi
  while IFS= read -r c; do
    [ -n "$c" ] || continue
    printf '%s\n' "$manifest" | awk -F '\t' -v c="$c" '($1 == "wrepo" || $1 == "wbare") && $3 == c { found = 1 } END { exit !found }' ||
      remove_tree "$LAB/$c"
  done < <(ws_repos)
  for w in "$WS"/.work/clones/*/; do
    [ -d "$w" ] || continue
    w="${w%/}"
    printf '%s\n' "$manifest" | awk -F '\t' -v w="${w##*/}" '$1 == "wwork" && $2 == w { found = 1 } END { exit !found }' ||
      remove_tree "$w"
  done
  while IFS=$'\t' read -r name n path head; do
    count=$((count + 1))
    c="$LAB/$path"
    if [ "$name" = wbare ]; then
      [ -d "$c" ] || { mkdir -p "$c" && git init -q --bare "$c"; } || return 1
      git -C "$c" fetch -q --no-tags --no-write-fetch-head --prune "$LR" "+$P/w$n/*:refs/*" || return 1
      [ "$head" = detached ] || git -C "$c" symbolic-ref HEAD "$head" || return 1
      { restore_file "$state" "w$n/config" "$c/config" && restore_dir "$state" "w$n/hooks" "$c/hooks"; } || return 1
      continue
    fi
    if [ ! -d "$c/.git" ]; then
      remove_tree "$c"
      { mkdir -p "$c" && git init -q "$c"; } || return 1
    fi
    git -C "$c" fetch -q --no-tags --no-write-fetch-head --prune --update-head-ok "$LR" "+$P/w$n/*:refs/*" \
      "+$P/head/w$n:refs/flow-lab-head" || return 1
    set_head "$c" "$head" refs/flow-lab-head || return 1
    git -C "$c" update-ref -d refs/flow-lab-head
    { restore_file "$state" "w$n/config" "$c/.git/config" && restore_dir "$state" "w$n/hooks" "$c/.git/hooks" &&
      restore_dir "$state" "w$n/info" "$c/.git/info"; } || return 1
    { git -C "$c" reset -q --hard && git -C "$c" clean -fdxq; } || return 1
  done < <(printf '%s\n' "$manifest" | awk -F '\t' '$1 == "wrepo" || $1 == "wbare"')
  restore_dir "$state" ws/history "$WS/.history" || return 1
  for w in "$WS"/.work/*/; do
    [ -d "$w" ] || continue
    w="${w%/}"
    [ "${w##*/}" = clones ] || remove_tree "$w"
  done
  while IFS= read -r name; do
    [ -n "$name" ] || continue
    restore_dir "$state" "ws/work/$name" "$WS/.work/$name" || return 1
  done < <(git -C "$LR" ls-tree --name-only "$state:ws/work" 2>/dev/null)
  while IFS=$'\t' read -r name n path _; do
    [ "$(refs_of "$LAB/$path")" = "$(refs_kept "$p" "w$n")" ] || { echo "back: the refs of $path differ from $p" >&2; bad=1; }
    [ "$name" = wbare ] || [ -z "$(git -C "$LAB/$path" status --porcelain)" ] || { echo "back: $path is not clean" >&2; bad=1; }
  done < <(printf '%s\n' "$manifest" | awk -F '\t' '$1 == "wrepo" || $1 == "wbare"')
  [ "$bad" -eq 0 ] || return 1
  echo "$count"
}

cmd_mark() {
  local p="$1" P="refs/flow-lab/$1" lines idx manifest n=0 c tree commit w
  [[ "$p" =~ $POINT_RE ]] || die 2 "<point> must be kebab-case: $p"
  git -C "$LR" for-each-ref --format='delete %(refname)' "$P/" | git -C "$LR" update-ref --stdin || die 1 "could not drop the old $p"
  lines="$(mktemp)"
  manifest="$(mktemp)"
  idx="$(mktemp -u)"
  printf 'point\t%s\t%s\n' "$p" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >"$manifest"
  # The root: its refs in its own repository, its HEAD, config and state.
  { ref_updates "$LR" "$P/root/"; printf 'update %s/head/root %s\n' "$P" "$(git -C "$LR" rev-parse HEAD)"; } |
    git -C "$LR" update-ref --stdin || die 1 "could not keep the refs of the root"
  printf 'root\t%s\n' "$(head_of "$LR")" >>"$manifest"
  { add_file "$LR/.git/config" root/config "$lines" && add_dir "$LR/.history" root/history "$lines" &&
    add_dir "$LR/.work/merges" root/merges "$lines"; } || die 1 "could not keep the state of the root"
  # The remote: fetched into the root.
  git -C "$LR" fetch -q --no-tags --no-write-fetch-head "$RM" "+refs/*:$P/remote/*" || die 1 "could not keep the refs of the remote"
  printf 'remote\t%s\n' "$(head_of "$RM")" >>"$manifest"
  add_file "$RM/config" remote/config "$lines" || die 1 "could not keep the config of the remote"
  # Each clone: fetched into the root with its HEAD.
  while IFS= read -r c; do
    [ -n "$c" ] || continue
    n=$((n + 1))
    git -C "$LR" fetch -q --no-tags --no-write-fetch-head "$LR/$c" "+refs/*:$P/c$n/*" "+HEAD:$P/head/c$n" ||
      die 1 "could not keep the refs of $c"
    printf 'clone\t%s\t%s\t%s\n' "$n" "$c" "$(head_of "$LR/$c")" >>"$manifest"
    { add_file "$LR/$c/.git/config" "c$n/config" "$lines" && add_dir "$LR/$c/.git/hooks" "c$n/hooks" "$lines" &&
      add_dir "$LR/$c/.git/info" "c$n/info" "$lines" && add_dir "$LR/$c/.history" "c$n/history" "$lines" &&
      add_file "$LR/$c/.work-branch-hash" "c$n/files/.work-branch-hash" "$lines"; } || die 1 "could not keep the state of $c"
  done < <(lab_clones)
  for w in "$LR"/.work/clones/*/; do
    [ -d "$w" ] || continue
    w="${w%/}"
    printf 'work\t%s\n' "${w##*/}" >>"$manifest"
  done
  mark_ws "$P" "$manifest" "$lines"
  add_file "$manifest" manifest "$lines" || die 1 "could not keep the manifest"
  GIT_INDEX_FILE="$idx" git -C "$LR" update-index --add --index-info <"$lines" || die 1 "could not build the state of $p"
  tree="$(GIT_INDEX_FILE="$idx" git -C "$LR" write-tree)" || die 1 "could not build the state of $p"
  commit="$(git -C "$LR" commit-tree "$tree" -m "flow-lab point $p")" || die 1 "could not build the state of $p"
  git -C "$LR" update-ref "$P/state" "$commit" || die 1 "could not keep the state of $p"
  rm -f "$lines" "$manifest" "$idx"
  log "mark $p: root, remote, $n clone(s)"
  [ -n "$STEP" ] || echo "marked: $p (root, remote, $n clone(s))"
}

# Restores a folder of the state tree <state>:<path> into <dest> (emptied first).
restore_dir() { # state path dest
  rm -rf "${3:?}"
  git -C "$LR" cat-file -e "$1:$2" 2>/dev/null || return 0
  mkdir -p "$3" && git -C "$LR" archive --format=tar "$1:$2" | tar -xf - -C "$3"
}
restore_file() { # state path dest
  git -C "$LR" cat-file -e "$1:$2" 2>/dev/null || { rm -f "$3"; return 0; }
  git -C "$LR" show "$1:$2" >"$3.flow-lab" && mv "$3.flow-lab" "$3"
}
set_head() { # repo symbolic|detached ref-of-the-sha
  if [ "$2" = detached ]; then
    git -C "$1" update-ref --no-deref HEAD "$3"
  else
    git -C "$1" symbolic-ref HEAD "$2"
  fi
}
remove_tree() { chmod -R u+rwX "$1" 2>/dev/null; rm -rf "${1:?}"; }

# The refs of a repository as "<sha> <ref>" lines, sorted, refs/flow-lab/ aside.
refs_of() { git -C "$1" for-each-ref --format='%(objectname) %(refname)' refs/ | grep -v ' refs/flow-lab/' | LC_ALL=C sort; }
# The refs a point keeps for <key> (root, remote, c<n>), as refs_of prints them.
refs_kept() { git -C "$LR" for-each-ref --format='%(objectname) %(refname)' "refs/flow-lab/$1/$2/" | sed "s# refs/flow-lab/$1/$2/# refs/#" | LC_ALL=C sort; }

# The code of the branch under change laid over the lab root (see usage): each script whose content differs from the
# one the lab root's index holds (or that it lacks) is copied over, then marked skip-worktree, or excluded when new.
# Idempotent: run again, it lays the same files and marks them again.
sync_code() {
  local list f sha tracked n=0 rel="" ex="$LR/.git/info/exclude"
  drop_exclude_block
  list="$(mktemp)"
  git -C "$SELF" ls-files -z -co --exclude-standard -- tests workspace/scripts components/scripts | tr '\0' '\n' | while IFS= read -r f; do
    case "$f" in
      tests/check.sh | tests/test-install.sh | tests/test-*.sh) continue ;;
      *.sh | *.py | *.json | tests/facade/* | workspace/scripts/facade/*) ;;
      *) continue ;;
    esac
    [ ! -f "$SELF/$f" ] || printf '%s\n' "$f"
  done >"$list"
  awk -v p="$SELF/" '{ print p $0 }' "$list" | git -C "$LR" hash-object --no-filters --stdin-paths >"$list.sha" ||
    die 1 "could not read the scripts of $SELF"
  paste "$list.sha" "$list" >"$list.self"
  git -C "$LR" ls-files -s | awk '{ split($0, a, "\t"); split(a[1], b, " "); print b[2] "\t" a[2] }' >"$list.lab"
  : >"$list.new"
  while IFS=$'\t' read -r f tracked; do
    if ! [ -f "$LR/$f" ] || ! cmp -s "$SELF/$f" "$LR/$f"; then
      { mkdir -p "$(dirname "$LR/$f")" && cp -p "$SELF/$f" "$LR/$f"; } || die 1 "could not lay $f over the lab"
    fi
    if [ "$tracked" = 1 ]; then git -C "$LR" update-index --skip-worktree -- "$f"; else printf '/%s\n' "$f" >>"$list.new"; fi
    n=$((n + 1))
    rel="$f"
  done < <(awk -F '\t' 'NR == FNR { lab[$2] = $1; next } !($2 in lab) { print $2 "\t0"; next } lab[$2] != $1 { print $2 "\t1" }' \
    "$list.lab" "$list.self")
  if [ -s "$list.new" ]; then
    { echo "# flow-lab overlay start"; cat "$list.new"; echo "# flow-lab overlay end"; } >>"$ex"
  fi
  rm -f "$list" "$list.sha" "$list.self" "$list.lab" "$list.new"
  sha="$(git -C "$SELF" rev-parse --short=12 HEAD 2>/dev/null || echo none)"
  [ "$n" -eq 0 ] || echo "code: $n script(s) of the branch under change ($sha and its working tree) laid over the lab: $rel among them"
}
drop_exclude_block() {
  local ex="$LR/.git/info/exclude"
  if [ -f "$ex" ] && grep -q '^# flow-lab overlay start$' "$ex"; then
    awk '/^# flow-lab overlay start$/ { skip = 1; next } /^# flow-lab overlay end$/ { skip = 0; next } !skip' "$ex" >"$ex.flow-lab" && mv "$ex.flow-lab" "$ex"
  fi
}
# Drops the overlay: its skip-worktree marks and its block of the root's .git/info/exclude.
strip_exclude() {
  git -C "$LR" ls-files -v | awk '/^S / { print substr($0, 3) }' | git -C "$LR" update-index --no-skip-worktree --stdin 2>/dev/null
  drop_exclude_block
}

cmd_back() {
  local p="$1" P="refs/flow-lab/$1" state manifest c n path head w keep bad=0 batch nclones=0 nws
  [[ "$p" =~ $POINT_RE ]] || die 2 "<point> must be kebab-case: $p"
  state="$(git -C "$LR" rev-parse -q --verify "$P/state")" || die 1 "no point $p in the lab (bash tests/flow-lab.sh status <work> lists them)"
  manifest="$(git -C "$LR" show "$state:manifest")" || die 1 "the point $p has no manifest"
  # The root.
  strip_exclude
  batch="$(mktemp)"
  { refs_kept "$p" root | awk '{ print "update " $2 " " $1 }'
    LC_ALL=C join -v1 -1 2 -2 2 <(refs_of "$LR" | LC_ALL=C sort -k2) <(refs_kept "$p" root | LC_ALL=C sort -k2) | awk '{ print "delete " $1 }'
  } >"$batch"
  git -C "$LR" update-ref --stdin <"$batch" || die 1 "could not restore the refs of the root"
  rm -f "$batch"
  head="$(printf '%s\n' "$manifest" | awk -F '\t' '$1 == "root" { print $2 }')"
  set_head "$LR" "$head" "$P/head/root" || die 1 "could not restore HEAD of the root"
  restore_file "$state" root/config "$LR/.git/config" || die 1 "could not restore the config of the root"
  { git -C "$LR" reset -q --hard && git -C "$LR" clean -ffdxq -e /.work/; } || die 1 "could not reset the root"
  { restore_dir "$state" root/history "$LR/.history" && restore_dir "$state" root/merges "$LR/.work/merges"; } ||
    die 1 "could not restore the state of the root"
  # The remote.
  git -C "$RM" fetch -q --no-tags --no-write-fetch-head --prune --update-head-ok "$LR" "+$P/remote/*:refs/*" ||
    die 1 "could not restore the refs of the remote"
  head="$(printf '%s\n' "$manifest" | awk -F '\t' '$1 == "remote" { print $2 }')"
  [ "$head" = detached ] || git -C "$RM" symbolic-ref HEAD "$head"
  restore_file "$state" remote/config "$RM/config" || die 1 "could not restore the config of the remote"
  # The clones and work folders made after the point leave; the others are restored, recreated when gone.
  while IFS= read -r c; do
    [ -n "$c" ] || continue
    printf '%s\n' "$manifest" | awk -F '\t' -v c="$c" '$1 == "clone" && $3 == c { found = 1 } END { exit !found }' ||
      remove_tree "$LR/$c"
  done < <(lab_clones)
  for w in "$LR"/.work/clones/*/; do
    [ -d "$w" ] || continue
    w="${w%/}"
    keep="${w##*/}"
    printf '%s\n' "$manifest" | awk -F '\t' -v w="$keep" '$1 == "work" && $2 == w { found = 1 } END { exit !found }' ||
      remove_tree "$w"
  done
  while IFS=$'\t' read -r _ n path head; do
    nclones=$((nclones + 1))
    c="$LR/$path"
    if [ ! -d "$c/.git" ]; then
      remove_tree "$c"
      { mkdir -p "$c" && git init -q "$c"; } || die 1 "could not recreate $path"
    fi
    git -C "$c" fetch -q --no-tags --no-write-fetch-head --prune --update-head-ok "$LR" "+$P/c$n/*:refs/*" \
      "+$P/head/c$n:refs/flow-lab-head" || die 1 "could not restore the refs of $path"
    set_head "$c" "$head" refs/flow-lab-head || die 1 "could not restore HEAD of $path"
    git -C "$c" update-ref -d refs/flow-lab-head
    { restore_file "$state" "c$n/config" "$c/.git/config" && restore_dir "$state" "c$n/hooks" "$c/.git/hooks" &&
      restore_dir "$state" "c$n/info" "$c/.git/info"; } || die 1 "could not restore the git state of $path"
    { git -C "$c" reset -q --hard && git -C "$c" clean -ffdxq; } || die 1 "could not reset $path"
    { restore_dir "$state" "c$n/history" "$c/.history" &&
      restore_file "$state" "c$n/files/.work-branch-hash" "$c/.work-branch-hash"; } || die 1 "could not restore the state of $path"
  done < <(printf '%s\n' "$manifest" | awk -F '\t' '$1 == "clone"')
  # The installed workspace of the step projects, its repositories and remotes (BR-7).
  nws="$(back_ws "$p" "$state" "$manifest")" || die 1 "back to $p could not restore the installed workspace (above)"
  # The check: the refs of the point, clean work trees.
  [ "$(refs_of "$LR")" = "$(refs_kept "$p" root)" ] || { echo "back: the refs of the root differ from $p" >&2; bad=1; }
  [ "$(refs_of "$RM")" = "$(refs_kept "$p" remote)" ] || { echo "back: the refs of the remote differ from $p" >&2; bad=1; }
  [ -z "$(git -C "$LR" status --porcelain)" ] || { echo "back: the root is not clean" >&2; bad=1; }
  while IFS=$'\t' read -r _ n path _; do
    [ "$(refs_of "$LR/$path")" = "$(refs_kept "$p" "c$n")" ] || { echo "back: the refs of $path differ from $p" >&2; bad=1; }
    [ -z "$(git -C "$LR/$path" status --porcelain)" ] || { echo "back: $path is not clean" >&2; bad=1; }
  done < <(printf '%s\n' "$manifest" | awk -F '\t' '$1 == "clone"')
  [ "$bad" -eq 0 ] || die 1 "back to $p left the lab unlike the point (above)"
  log "back $p: root, remote, $nclones clone(s), $nws repositories of the workspace"
  echo "back: $p: the root, the remote and $nclones clone(s) hold the refs of the point, work trees clean$([ "$nws" = 0 ] || echo "; the installed workspace: $nws repositories and remotes as marked")"
  [ "$SYNC_IN_BACK" -eq 0 ] || sync_code
}

# --- open, close, status ---------------------------------------------------------------------------------------------

# Empties the Unreleased of a changelog of the lab (its heading kept) and leaves out every section above [0.1.0], the
# version the lab's tag names: the versions the rehearsal checks come from its own groups, whatever this repository
# has released since (its sections from [0.1.0] down as they are).
empty_unreleased() { # file
  awk '/^## \[Unreleased\]/ { print; print ""; skip = 1; next } skip && /^## \[0\.1\.0\]/ { skip = 0 } !skip' "$1" >"$1.flow-lab" &&
    mv "$1.flow-lab" "$1"
}

cmd_open() {
  local list f sha branch name opened
  [ ! -e "$LAB" ] || die 1 "the lab is open already: ${LAB#"$MAIN"/} (rehearse reuses it; close removes it)"
  mkdir -p "$LAB/home" "$LR" || die 1 "could not make ${LAB#"$MAIN"/}"
  lab_env
  : >"$LAB/proof.log"
  : >"$LAB/rehearse.log"
  # The tree of the branch under change: tracked and untracked files, git-ignored ones aside.
  list="$(mktemp)"
  git -C "$SELF" ls-files -z -co --exclude-standard | while IFS= read -r -d '' f; do
    if [ -e "$SELF/$f" ] || [ -L "$SELF/$f" ]; then printf '%s\0' "$f"; fi
  done >"$list"
  (cd "$SELF" && tar --null -T "$list" -cf -) | tar -xf - -C "$LR" || { rm -f "$list"; die 1 "could not copy the tree of $SELF"; }
  rm -f "$list"
  for f in "$LR"/tests/check.sh "$LR"/tests/test-install.sh "$LR"/tests/test-*.sh; do
    [ -f "$f" ] || continue
    name="${f#"$LR"/}"
    cat >"$f" <<STUB
#!/usr/bin/env bash
# The flow lab stand-in of $name (tests/flow-lab.sh): it records its call and passes, failing only while
# proof.fail exists, so a plan of the proof stays cheap.
printf '%s\t%s\t%s\n' "\$(date -u +%Y-%m-%dT%H:%M:%SZ)" '$name' "\$*" >>'$LAB/proof.log'
[ ! -e '$LAB/proof.fail' ]
STUB
    chmod 755 "$f"
  done
  for f in "$LR/CHANGELOG.md" "$LR/workspace/CHANGELOG.md"; do
    [ ! -f "$f" ] || empty_unreleased "$f" || die 1 "could not empty the Unreleased of ${f#"$LR"/}"
  done
  sha="$(git -C "$SELF" rev-parse --short=12 HEAD 2>/dev/null || echo none)"
  branch="$(git -C "$SELF" rev-parse --abbrev-ref HEAD 2>/dev/null || echo none)"
  if ! { git init -q -b developer "$LR" && git -C "$LR" add -A -f &&
    git -C "$LR" commit -q -m "chore: the flow lab, the tree of $branch at $sha"; }; then
    die 1 "could not make the first commit of the lab"
  fi
  git -C "$LR" tag -a v0.1.0 -m v0.1.0 || die 1 "could not tag v0.1.0"
  if ! { git init -q --bare -b developer "$RM" && git -C "$LR" remote add origin "$RM" &&
    git -C "$LR" push -q origin developer:developer developer:qa developer:main v0.1.0 &&
    git -C "$LR" fetch -q origin && git -C "$LR" branch -q -u origin/developer developer; }; then
    die 1 "could not make the remote of the lab"
  fi
  if ! docker version >/dev/null 2>&1; then
    mkdir -p "$LAB/bin"
    printf '#!/usr/bin/env bash\n# The flow lab stand-in of docker: Docker was not reachable when the lab opened.\ncase "${1:-}" in version) echo 0.0.0-flow-lab ;; esac\nexit 0\n' >"$LAB/bin/docker"
    chmod 755 "$LAB/bin/docker"
    lab_env
    echo "attention: Docker is not reachable: the document standard of the production runs against a stub that passes"
  fi
  cw open "$LAB_BRANCH"
  [ "$RC" -eq 0 ] || { echo "$OUT" >&2; die 1 "the work clone of the lab could not be opened (above)"; }
  # The command says where it opened the clone: opened: <branch> at <path>.
  opened="$(printf '%s\n' "$OUT" | sed -n "s#^opened: $LAB_BRANCH at ##p" | head -n 1)"
  if [ -z "$opened" ] || [ ! -d "$opened/.git" ]; then
    echo "$OUT" >&2
    die 1 "the open of the lab names no clone of $LAB_BRANCH (above)"
  fi
  cmd_mark opened >/dev/null
  echo "lab: ${LAB#"$MAIN"/} (the tree of $branch at $sha)"
  echo "root: developer at $(git -C "$LR" rev-parse --short=12 HEAD); remote: developer, qa, main, v0.1.0; clone: ${opened#"$LR"/}"
}

cmd_close() {
  if [ ! -e "$LAB" ]; then
    echo "nothing to close: no lab at ${LAB#"$MAIN"/}"
    return 0
  fi
  remove_tree "$LAB"
  [ ! -e "$LAB" ] || die 1 "could not remove ${LAB#"$MAIN"/}"
  echo "closed: ${LAB#"$MAIN"/}"
}

cmd_status() {
  local p c ahead dirty
  echo "lab: ${LAB#"$MAIN"/}"
  for p in $(git -C "$LR" for-each-ref --sort=committerdate --format='%(refname)' 'refs/flow-lab/*/state' | sed -e 's#^refs/flow-lab/##' -e 's#/state$##'); do
    echo "point: $p ($(git -C "$LR" show "refs/flow-lab/$p/state:manifest" | awk -F '\t' '$1 == "point" { print $3 }'))"
  done
  dirty="$(git -C "$LR" status --porcelain | wc -l | tr -d ' ')"
  echo "root: $(git -C "$LR" rev-parse --abbrev-ref HEAD) $(git -C "$LR" rev-parse --short=12 HEAD) uncommitted=$dirty"
  echo "remote: developer $(remote_sha developer | cut -c1-12) qa $(remote_sha qa | cut -c1-12) main $(remote_sha main | cut -c1-12) tags=$(git -C "$RM" tag --sort=-creatordate | head -n 4 | tr '\n' ',' | sed 's/,$//')"
  while IFS= read -r c; do
    [ -n "$c" ] || continue
    dirty="$(git -C "$LR/$c" status --porcelain | wc -l | tr -d ' ')"
    ahead="$(lab_record "$(basename "$(dirname "$c")")" | awk -F= '$1 == "branch" && $2 != "" { b = $2 } $1 == "flow" { f = $2 } END { print b ? b : f ? "release" : "?" }')"
    echo "clone: $c $ahead HEAD $(git -C "$LR/$c" rev-parse --short=12 HEAD) uncommitted=$dirty"
  done < <(lab_clones)
}

# --- The rehearsal -----------------------------------------------------------------------------------------------------

# A change in the work clone, merged into developer as /caw-merge does: <label> <product 0|1> <maintenance 0|1>
# <groups>: 0 for no changelog entry, else the groups it writes, "<title>:<minor|patch>" separated by commas, oldest
# first, as /caw-merge writes them: the product's in workspace/CHANGELOG.md, the same group in the root's with a
# "Product:" line, and the maintenance's entries in the root's.
change() {
  local label="$1" product="$2" maint="$3" groups="$4" C group title size
  C="$(work_clone)" || fail "the work clone of the lab is missing"
  take_developer "$C"
  [ "$product" = 0 ] || printf '%s\n' "$label" >>"$C/workspace/flow-lab-change.txt"
  [ "$maint" = 0 ] || printf '%s\n' "$label" >>"$C/tests/flow-lab-change.txt"
  if [ "$groups" != 0 ]; then
    while IFS= read -r group; do
      [ -n "$group" ] || continue
      title="${group%:*}"
      size="${group##*:}"
      if [ "$product" = 1 ]; then
        cl_group "$C" workspace/CHANGELOG.md "$title" "$size" Added "Flow lab: $label, $title."
        cl_group "$C" CHANGELOG.md "$title" "$size" "" "Product: flow lab, $label, $title."
      fi
      [ "$maint" = 0 ] || cl_group "$C" CHANGELOG.md "$title" "$size" Added "Flow lab, the maintenance: $label, $title."
    done <<<"${groups//,/$'\n'}"
  fi
  sg "$C" add -A
  sg "$C" commit -q -m "feat: flow lab, $label"
  rc_is 0 "the change is committed in the work clone"
  merge_work "$label"
}
# The work clone takes developer of the remote, as a session does before its change.
take_developer() { # clone
  sg "$1" fetch -q origin
  rc_is 0 "the work clone fetches"
  if ! git -C "$1" merge-base --is-ancestor refs/remotes/origin/developer HEAD; then
    sg "$1" merge -q --no-edit -m "Merge origin/developer into $LAB_BRANCH" refs/remotes/origin/developer
    rc_is 0 "the work clone takes developer"
  fi
}
# The work branch, pushed by the hooks of the work clone, enters developer as /caw-merge does (its phase 2, the push of
# developer and the close of the work; .claude/skills/caw-merge/SKILL.md), each git command through the lab facade as
# the session runs it: at the root on developer with no change, origin fetched and developer fast-forwarded to it; the
# clone's sha still its HEAD and the remote branch (git ls-remote); the branch fetched from the clone and developer
# fast-forwarded to its sha; developer pushed; then bash tests/caw-work.sh close <work>, which deletes the work folder
# and the remote work branch. AC-1 of git-flow-revalidation at every merge of the chain: only developer moved on the
# remote, the work branch left it, no tag and no other branch moved. Then the next work opens on the same branch, from
# developer, as a session starts its next change. A work that runs the lab's request (REQ_OPEN) first moves it to dev in
# its branch, as /caw-merge does before its phase 1 (bash tests/caw-work.sh merged, AC-28).
merge_work() { # label
  local label="$1" C sha work others
  C="$(work_clone)" || fail "the work clone of the lab is missing"
  work="$(basename "$(dirname "$C")")"
  if [ -n "$REQ_OPEN" ]; then
    cw merged "$work"
    rc_is 0 "AC-28: merged moves request:$REQ to dev in the work branch"
    eq "AC-28: the commit of merged" "chore(requests): merged $REQ into developer" "$(git -C "$C" log -1 --format=%s)"
    REQ_OPEN=""
  fi
  sha="$(git -C "$C" rev-parse HEAD)"
  eq "the hooks pushed the work branch" "$sha" "$(remote_sha "refs/heads/$LAB_BRANCH")"
  others="$(refs_of "$RM" | grep -v -e ' refs/heads/developer$' -e " refs/heads/$LAB_BRANCH\$")"
  if [ "$(git -C "$LR" symbolic-ref -q --short HEAD)" = developer ] && [ -z "$(git -C "$LR" status --porcelain)" ]; then
    ok "/caw-merge phase 2: the root on developer with no change"
  else
    fail "/caw-merge phase 2: the root is not on developer with no change"
  fi
  sg "$LR" fetch -q origin
  rc_is 0 "/caw-merge phase 2: the root fetches origin"
  sg "$LR" merge -q --ff-only refs/remotes/origin/developer
  rc_is 0 "/caw-merge phase 2: the root's developer fast-forwards to origin/developer"
  sg "$LR" ls-remote origin "refs/heads/$LAB_BRANCH"
  rc_is 0 "/caw-merge phase 2: the remote work branch read"
  eq "/caw-merge phase 2: the clone's sha is still the remote work branch" "$sha" "${OUT%%[[:space:]]*}"
  eq "/caw-merge phase 2: the clone's sha is still its HEAD" "$sha" "$(git -C "$C" rev-parse HEAD)"
  sg "$LR" fetch -q "$C" "$LAB_BRANCH"
  rc_is 0 "/caw-merge phase 2: the work branch fetched from the clone"
  sg "$LR" merge -q --ff-only "$sha"
  rc_is 0 "/caw-merge phase 2: developer fast-forwards to the work's sha"
  sg "$LR" push -q origin developer
  rc_is 0 "$label merged into developer: the push of developer"
  eq "AC-1: developer on the remote is the work's sha" "$sha" "$(remote_sha refs/heads/developer)"
  cw close "$work"
  rc_is 0 "/caw-merge: close $work once developer holds the sha"
  absent "$LR/.work/clones/$work"
  eq "AC-1: the work branch left the remote" none "$(remote_sha "refs/heads/$LAB_BRANCH")"
  eq "AC-1: only developer moved on the remote: no tag, no promotion, no publication" "$others" \
    "$(refs_of "$RM" | grep -v -e ' refs/heads/developer$' -e " refs/heads/$LAB_BRANCH\$")"
  cw open "$LAB_BRANCH"
  rc_is 0 "the next work opens on $LAB_BRANCH, from developer"
  C="$(work_clone)" || fail "the next work clone of the lab is missing"
  eq "the next work starts at developer" "$sha" "$(git -C "$C" rev-parse HEAD)"
}
# An entry into a group of an Unreleased in group form (flow-version.py entry --group): <category> "" for a summary
# line.
cl_group() { # dir file title size category text
  local args=(entry --group "$3" --size "$4" --text "$6")
  [ -z "$5" ] || args+=(--category "$5")
  if python3 -I "$LR/workspace/scripts/flow-version.py" "${args[@]}" "$1/$2" >"$1/$2.lab" 2>>"$LAB/rehearse.log" &&
    mv "$1/$2.lab" "$1/$2"; then
    return 0
  fi
  rm -f "$1/$2.lab"
  LASTCMD="flow-version.py entry --group $3 $2"
  fail "the group entry of $2 could not be written"
}
# An entry under a category of Unreleased (flow-version.py entry --category): the category form of a fix clone.
cl_entry() { # dir file category text
  if python3 -I "$LR/workspace/scripts/flow-version.py" entry --category "$3" --text "$4" "$1/$2" >"$1/$2.lab" 2>>"$LAB/rehearse.log" &&
    mv "$1/$2.lab" "$1/$2"; then
    return 0
  fi
  rm -f "$1/$2.lab"
  LASTCMD="flow-version.py entry $2"
  fail "the entry of $2 could not be written"
}

# Records the heavy commands a text names for this step.
note_heavy() { # where text
  local c
  while IFS= read -r c; do
    [ -n "$c" ] || continue
    HEAVY+=("$STEP: $1: $c")
  done < <(named_heavy "$2")
}

# promote <target> --open, checked; sets PW (the work) and PC (the clone) and PLAN (caw.proof). With EXPECT (the
# default), its plan names no suite and no test installation (AC-5).
PW=""
PC=""
PLAN=""
open_promotion() { # target
  local c
  PW="$TODAY-promote-$1"
  PC="$LR/.work/clones/$PW/$CLONE"
  cw promote "$1" --open
  rc_is 0 "promote $1 --open"
  PLAN="$(git -C "$PC" config --get caw.proof || true)"
  note_heavy "the plan of promote $1" "$PLAN"
  if [ "$EXPECT" -eq 1 ]; then
    while IFS= read -r c; do
      [ -z "$c" ] || ! is_suite "$c" || fail "AC-5: the plan of promote $1 names a suite or a test installation: $c"
    done <<<"${PLAN//; /$'\n'}"
    ok "AC-5: the plan of promote $1 names no suite and no test installation"
  fi
}
version_commit() { # clone
  local tag
  tag="$(git -C "$1" config --get caw.tag)"
  sg "$1" add -A
  sg "$1" commit -q -m "chore(release): $tag"
  rc_is 0 "the version commit \"chore(release): $tag\""
}
# Runs each command of the plan through tests/caw-work.sh run, as the session does.
prove() {
  local cmd words
  [ -n "$PLAN" ] || { ok "the plan holds no command"; return 0; }
  while IFS= read -r cmd; do
    [ -n "$cmd" ] || continue
    read -ra words <<<"$cmd"
    cw run "$PW" -- "${words[@]}"
    rc_is 0 "proof: $cmd"
    has "recorded for its publication"
  done <<<"${PLAN//; /$'\n'}"
}
# The refusals of a publication before its proof: no order, a sha the proof did not judge, no recorded pass; a failing
# proof records nothing.
publication_refusals() { # target kind-of-order
  local target="$1" sha dev main qa0
  sha="$(git -C "$PC" rev-parse HEAD)"
  dev="$(remote_sha developer)"
  main="$(remote_sha main)"
  qa0="$(remote_sha qa)"
  cw promote "$target" "$PW" "$sha"
  rc_not 0 "refused with no order of the owner"
  has "/caw-promote"
  eq "no order: developer unchanged" "$dev" "$(remote_sha developer)"
  write_order promote "$target"
  cw promote "$target" "$PW" "$(git -C "$PC" rev-parse HEAD^)"
  rc_not 0 "refused on a sha the proof did not judge"
  has "the commit the checks judged"
  if [ -n "$PLAN" ]; then
    cw promote "$target" "$PW" "$sha"
    rc_is 1 "refused with no recorded pass of the plan"
    has "no recorded passing proof of ${sha:0:12}"
    eq "no proof: developer unchanged" "$dev" "$(remote_sha developer)"
    eq "no proof: main unchanged" "$main" "$(remote_sha main)"
    local first words
    first="${PLAN%%; *}"
    read -ra words <<<"$first"
    : >"$LAB/proof.fail"
    cw run "$PW" -- "${words[@]}"
    rm -f "$LAB/proof.fail"
    rc_not 0 "a failing proof fails"
    has "nothing recorded"
    # AC-41: a finding names its route; AC-9: after it, the publication is refused and nothing moves.
    if [ "$target" = qa ]; then
      has "a finding of the promotion: nothing moves on qa and nothing is tagged; fix it by a fix/<slug> clone from developer and /caw-merge, then /caw-promote qa again"
    else
      has "a finding of the production: nothing moves on main and nothing is tagged; fix it by /caw-bugfix qa (a new candidate of qa), then /caw-promote main again, on that candidate"
    fi
    cw promote "$target" "$PW" "$sha"
    rc_is 1 "AC-9: after a failing proof, the publication is refused"
    has "no recorded passing proof of ${sha:0:12}"
    unmoved "AC-41: a finding" "developer=$dev main=$main qa=$qa0" "$(git -C "$PC" config --get caw.tag)"
  else
    fail "AC-5: the plan of promote $target is empty: no recorded pass to refuse"
  fi
}
# The publication, checked: both tags annotated on the commit, the branches moved.
publish_promotion() { # target branches... [--accept-terms]
  local target="$1" sha tag t b keep=()
  shift
  if [ "${!#}" = --accept-terms ]; then
    keep=(--accept-terms)
    set -- "${@:1:$#-1}"
  fi
  sha="$(git -C "$PC" rev-parse HEAD)"
  tag="$(git -C "$PC" config --get caw.tag)"
  cw promote "$target" "$PW" "$sha" ${keep[@]+"${keep[@]}"}
  rc_is 0 "promote $target publishes"
  PUBLISHED="${PUBLISHED:+$PUBLISHED, }$tag"
  has "promotion done: $tag at"
  has "closing check: passed"
  for b in "$@"; do eq "$b on the remote" "$sha" "$(remote_sha "refs/heads/$b")"; done
  for t in $tag; do
    eq "$t on the commit" "$sha" "$(remote_sha "refs/tags/$t")"
    eq "$t annotated" tag "$(git -C "$RM" cat-file -t "refs/tags/$t")"
  done
}
# The state a point keeps, for a comparison: the HEAD and refs of the root, the remote and each clone, the caw.* config
# of the root and each clone, and the files (content hashes) of each .history/, of the root's .work/merges/ and of a
# clone's .work-branch-hash.
lab_state() {
  local c d
  for d in "$LR" "$RM"; do
    echo "== ${d#"$LAB"/}: $(head_of "$d") $(git -C "$d" rev-parse -q --verify HEAD || echo none)"
    refs_of "$d"
  done
  git -C "$LR" config --get-regexp '^caw\.' || true
  state_files "$LR/.history" "$LR/.work/merges"
  while IFS= read -r c; do
    echo "== $c: $(head_of "$LR/$c") $(git -C "$LR/$c" rev-parse -q --verify HEAD || echo none)"
    refs_of "$LR/$c"
    git -C "$LR/$c" config --get-regexp '^caw\.' || true
    state_files "$LR/$c/.history" "$LR/$c/.work-branch-hash"
  done < <(lab_clones)
}
state_files() { # path...
  local p f
  for p in "$@"; do
    [ -e "$p" ] || continue
    find "$p" -type f | LC_ALL=C sort | while IFS= read -r f; do
      printf '%s %s\n' "$(git -C "$LR" hash-object --no-filters "$f")" "${f#"$LR"/}"
    done
  done
}
# What a publication left on the remote: the branches and every tag, each with its commit.
remote_published() {
  git -C "$RM" for-each-ref --format='%(refname)' refs/heads refs/tags | while IFS= read -r r; do
    echo "$r $(remote_sha "$r")"
  done
}

# The status of request:<name> in maintainers/requests/index.json of <ref> of the lab's remote (none: no such entry).
req_status() { # ref name
  git -C "$RM" show "$1:maintainers/requests/index.json" 2>/dev/null | python3 -I -c '
import json, sys
try:
    items = json.load(sys.stdin)["items"]
except (ValueError, KeyError):
    items = []
print(next((i["status"] for i in items if i.get("kind") == "request" and i.get("name") == sys.argv[1]), "none"))
' "$2"
}
# AC-28: the lab's request is <status> on <ref> of the remote, its file in that status folder.
req_is() { # ref status
  eq "AC-28: request:$REQ is $2 on $1" "$2" "$(req_status "$1" "$REQ")"
  git -C "$RM" cat-file -e "$1:maintainers/requests/$2/$REQ.md" 2>/dev/null
  check "AC-28: its file is maintainers/requests/$2/$REQ.md on $1" $?
}
# AC-28: the version commit (HEAD of <clone>) carries the move of the lab's request from <from> to <to>: the rename of
# its file, 100% equal, and its entry in the index.
req_moved() { # clone from to
  local renamed
  renamed="$(git -C "$1" show -M --name-status --format= HEAD -- maintainers/requests | awk -F '\t' -v f="maintainers/requests/$2/$REQ.md" -v t="maintainers/requests/$3/$REQ.md" '$1 == "R100" && $2 == f && $3 == t')"
  check "AC-28: the version commit renames $2/$REQ.md to $3/" "$([ -n "$renamed" ]; echo $?)"
  git -C "$1" show --name-only --format= HEAD -- maintainers/requests/index.json | grep -qx maintainers/requests/index.json
  check "AC-28: the version commit records the move in the index" $?
}
# AC-28: the lab's request written and recorded in a work (index.py add: to-do) and merged; then started as /caw-request
# does (start at the root, its transition commit on developer; the work opened with --request), so the next change runs
# it and merge_work moves it to dev (merged).
lab_request() {
  local C
  C="$(work_clone)" || fail "the work clone of the lab is missing"
  take_developer "$C"
  cat >"$C/maintainers/requests/to-do/$REQ.md" <<'REQUEST'
# Functional request: the flow lab's request

**Session:** rq-flow-lab | rq-lab-request

## 1. Objective

A request the flow lab moves along the git flow: to-do, doing, dev, qa and main.
REQUEST
  sx "$C" python3 -I -B workspace/scripts/index.py --root maintainers --group-alias all=prod --self-repo "$CLONE" \
    add request "$REQ" ready=true "summary=the flow lab's request"
  rc_is 0 "AC-28: request:$REQ recorded in the index"
  sg "$C" add -A
  sg "$C" commit -q -m "docs(requests): $REQ"
  rc_is 0 "AC-28: the request committed with its entry"
  merge_work "the request $REQ"
  req_is developer to-do
  C="$(work_clone)" || fail "the work clone of the lab is missing"
  close_clone "$(basename "$(dirname "$C")")"
  cw start "$REQ" --branch "$LAB_BRANCH"
  rc_is 0 "AC-28: start $REQ at the root"
  eq "AC-28: the transition commit on developer" "chore(requests): start $REQ" "$(git -C "$RM" log -1 --format=%s developer)"
  req_is developer doing
  cw open "$LAB_BRANCH" --request "$REQ"
  rc_is 0 "AC-28: open $LAB_BRANCH --request $REQ"
  REQ_OPEN=1
}
# The newest version of each changelog and workspace/VERSION on <ref> of the remote ("none" when it has none).
versions_of() { # ref
  local f v
  for f in CHANGELOG.md workspace/CHANGELOG.md; do
    v="$(git -C "$RM" show "$1:$f" 2>/dev/null | sed -n 's/^## \[\([0-9][^]]*\)\].*/\1/p' | head -n 1)"
    printf '%s ' "${v:-none}"
  done
  v="$(git -C "$RM" show "$1:workspace/VERSION" 2>/dev/null | tr -d '[:space:]')"
  echo "${v:-none}"
}
# AC-23: no version of <before> (versions_of) is lower in <after>, field by field (X.Y.Z-rc.N below X.Y.Z).
not_back() { # what before after
  local back
  back="$(python3 -I -c '
import re, sys
def key(v):
    m = re.match(r"(\d+)\.(\d+)\.(\d+)(?:-rc\.(\d+))?$", v)
    if not m:
        return None
    a, b, c, rc = m.groups()
    return (int(a), int(b), int(c), 1 if rc is None else 0, int(rc or 0))
pairs = zip(sys.argv[1].split(), sys.argv[2].split())
print("; ".join(f"{x} -> {y}" for x, y in pairs if key(x) and key(y) and key(y) < key(x)))
' "$2" "$3")"
  eq "$1: no version went back ($2 -> $3)" "" "$back"
}
# AC-22, AC-23: what the way down brought to <branch> since <before> is the fix alone: each commit but a merge is a
# commit of the fix (<base>..<sha>) or a migration record of its way down ("chore(migration): ...").
only_the_fix() { # what branch before base sha
  local c bad=""
  while IFS= read -r c; do
    [ -n "$c" ] || continue
    if git -C "$RM" merge-base --is-ancestor "$c" "$5" && ! git -C "$RM" merge-base --is-ancestor "$c" "$4"; then continue; fi
    case "$(git -C "$RM" log -1 --format=%s "$c")" in "chore(migration): "*) continue ;; esac
    bad="$bad ${c:0:12}"
  done < <(git -C "$RM" rev-list --no-merges "$3..refs/heads/$2")
  eq "$1: the way down into $2 carries only the fix" "" "${bad# }"
}
# What a cycle close leaves, for a comparison with a run again: every tag with its commit, every branch, and of each
# permanent branch its tree and its number of commits.
close_state() {
  local b
  git -C "$RM" for-each-ref --format='%(refname) %(objectname)' refs/tags
  git -C "$RM" for-each-ref --format='%(refname)' refs/heads
  for b in developer qa main; do echo "$b $(git -C "$RM" rev-parse "$b^{tree}") $(git -C "$RM" rev-list --count "$b")"; done
}

# The pre-receive hook of the lab's remote (git-flow-revalidation AC-8, AC-19, AC-20, AC-21), which back never keeps:
# record, one line per push it takes, the refs it updates, into pushes.log (emptied); protect <case pattern>, a push
# holding a ref of that pattern refused whole (a protected branch, or a part of an atomic push); off, none.
remote_hook() { # record|protect <pattern>|off
  local h="$RM/hooks/pre-receive"
  case "$1" in
    off) rm -f "$h"; return 0 ;;
    record)
      : >"$LAB/pushes.log"
      printf '#!/usr/bin/env bash\nrefs=""\nwhile read -r old new ref; do refs="$refs $ref"; done\necho "${refs# }" >>"%s/pushes.log"\nexit 0\n' \
        "$LAB" >"$h"
      ;;
    protect)
      printf '#!/usr/bin/env bash\nwhile read -r old new ref; do case "$ref" in %s) echo "protected: $ref" >&2; exit 1 ;; esac; done\nexit 0\n' \
        "$2" >"$h"
      ;;
  esac
  chmod +x "$h"
}
# The pushes the record hook took: "<n>: <refs of the first>".
pushes() {
  local n
  n="$(grep -c . "$LAB/pushes.log" 2>/dev/null)"
  echo "${n:-0}: $(head -n 1 "$LAB/pushes.log" 2>/dev/null | tr ' ' '\n' | LC_ALL=C sort | paste -sd ' ' -)"
}
# A stand-in of gh (AIWP_GH): records its call in gh.log and prints the URL of a pull request.
gh_stub() {
  printf '#!/usr/bin/env bash\necho "gh $*" >>"%s/gh.log"\necho https://example.com/acme/flow-lab/pull/1\n' "$LAB" >"$LAB/gh.sh"
  chmod +x "$LAB/gh.sh"
  : >"$LAB/gh.log"
  export AIWP_GH="$LAB/gh.sh"
}
# The owner merges the branch of a pull request into <dest> on the server: a merge commit of its tree. Prints it.
merge_on_server() { # branch dest
  local head merged
  head="$(git -C "$RM" rev-parse "refs/heads/$1")"
  merged="$(git -C "$RM" commit-tree "$head^{tree}" -p "refs/heads/$2" -p "$head" -m "Merge pull request")"
  git -C "$RM" update-ref "refs/heads/$2" "$merged"
  echo "$merged"
}
# A commit made on <branch> of the remote itself, outside the flow (a merge on the server, the code of an older
# flow): <file> added with <text>. Prints it.
server_commit() { # branch file text
  local blob tree c
  blob="$(printf '%s\n' "$3" | git -C "$RM" hash-object -w --stdin)"
  tree="$({ git -C "$RM" ls-tree "refs/heads/$1" | awk -F '\t' -v f="$2" '$2 != f'; printf '100644 blob %s\t%s\n' "$blob" "$2"; } | git -C "$RM" mktree)"
  c="$(git -C "$RM" commit-tree "$tree" -p "refs/heads/$1" -m "chore: flow lab, $2 on $1")"
  git -C "$RM" update-ref "refs/heads/$1" "$c"
  echo "$c"
}
# Back to a point of this step, the code laid over again (a case proven off the chain, which goes on as before).
back_to() { # point
  LASTCMD="bash tests/flow-lab.sh back <work> $1"
  OUT="$(SYNC_IN_BACK=1 cmd_back "$1" 2>&1)"
  RC=$?
  rc_is 0 "back to $1: the chain goes on from there"
}
# What a refused publication must leave: <branch>=<sha> pairs unchanged on the remote, and none of <tags>.
unmoved() { # what "branch=sha..." "tags"
  local pair t
  for pair in $2; do eq "$1: ${pair%%=*} unchanged" "${pair#*=}" "$(remote_sha "refs/heads/${pair%%=*}")"; done
  for t in $3; do eq "$1: no $t" none "$(remote_sha "refs/tags/$t")"; done
}

# AC-21: a protected <dest>: the publication (the command after --) opens the pull request of <sha> from <branch>,
# nothing published and no tag before its merge, and a rerun waits for it; merged on the server, the same command tags
# the merge and the branch of the pull request leaves the remote. Then the hook off, gh the lab's again, and back to
# <point>, so the chain publishes as before.
protected_publish() { # dest branch sha tags point -- command...
  local dest="$1" branch="$2" sha="$3" tags="$4" point="$5" before merged t
  shift 6
  before="$(remote_sha "refs/heads/$dest")"
  remote_hook protect "refs/heads/$dest"
  gh_stub
  cw "$@"
  rc_is 1 "AC-21: a protected $dest: the pull request instead"
  has "pull request https://example.com/acme/flow-lab/pull/1 opened from $branch"
  grep -qF -- "pr create --base $dest --head $branch" "$LAB/gh.log"
  check "AC-21: gh opened it, $branch into $dest" $?
  eq "AC-21: the branch of the pull request is the judged commit" "$sha" "$(remote_sha "refs/heads/$branch")"
  unmoved "AC-21: before its merge" "$dest=$before" "$tags"
  cw "$@"
  rc_is 1 "AC-21: a rerun waits for its merge"
  has "waits for its merge"
  unmoved "AC-21: while it waits" "$dest=$before" "$tags"
  merged="$(merge_on_server "$branch" "$dest")"
  cw "$@"
  rc_is 0 "AC-21: merged on the server, the same command goes on"
  for t in $tags; do eq "AC-21: $t on the merge" "$merged" "$(remote_sha "refs/tags/$t")"; done
  has "deleted from the remote: $branch"
  eq "AC-21: the branch of the pull request left the remote" none "$(remote_sha "refs/heads/$branch")"
  remote_hook off
  export AIWP_GH=false
  back_to "$point"
}

close_clone() { # work
  cw close "$1"
  rc_is 0 "close $1"
  absent "$LR/.work/clones/$1"
}
# Closes the way-down clones of a cycle close that its steps made (into qa, into developer: a fast-forward makes none).
close_way_down() { # work
  local d
  for d in "$1-to-qa" "$1-to-developer"; do
    [ ! -d "$LR/.work/clones/$d" ] || close_clone "$d"
  done
}

# The way down of a work, step by step until it ends: a clean merge published with no proof, a changelog conflict
# adapted (a union of both sides), then refused until the plan of its proof (its validations alone; its tests named by
# execute-before-commit.sh) is recorded, which runs as the session would; each heavy command it names reported. With
# EXPECT (the default), no suite is named or runs there (AC-6). The operation closes only after its last step (AC-23):
# before its ending its record on developer is never done, and at its ending nothing is left to go down (main in qa in
# developer). With DOWN_PROBE=<lower>, the way-down clone into <lower>, merged and not published yet, is probed off the
# chain first (down_probe: AC-24, AC-25).
way_down() { # work ending
  local work="$1" ending="$2" n=0 before dwork plan cmd words f files lower
  before="$(suite_calls)"
  while [ "$n" -lt 8 ]; do
    n=$((n + 1))
    cw down "$work"
    note_heavy "the way down of $work" "$OUT"
    if [ "$EXPECT" -eq 1 ] && [ -n "$(named_heavy "$OUT")" ]; then
      fail "AC-6: the way down names a suite or a test installation"
    fi
    dwork="$(printf '%s\n' "$OUT" | sed -n 's#^path: \.work/clones/\([^/]*\)/.*#\1#p' | tail -n 1)"
    # The ending is a line of its own: a step's line may name it ("its close comes at fix done", bugfix-flow BR-16).
    if [ "$RC" -eq 0 ] && printf '%s\n' "$OUT" | grep -qxF -- "$ending"; then
      ok "down $work: $ending"
      git -C "$RM" merge-base --is-ancestor main qa && git -C "$RM" merge-base --is-ancestor qa developer
      check "AC-23: $ending only after the last step: nothing left to go down" $?
      break
    fi
    [ "$(mig_field developer: "$work" status)" != "done" ]
    check "AC-23: down $work does not close before its last step" $?
    case "$RC:$OUT" in
      0:*"merged: "*)
        ok "down $work: a way-down clone, merged ($dwork)"
        has "publishes it: a clean merge"
        [ "$DOWN_PROBE" != "${dwork##*-to-}" ] || down_probe "$work" "$dwork"
        ;;
      1:*"no recorded passing proof"*)
        dwork="$(printf '%s\n' "$OUT" | sed -n 's#^  bash tests/caw-work\.sh run \([^ ]*\) -- .*#\1#p' | head -n 1)"
        [ -n "$dwork" ] || fail "an adapted way down refused with no run to make named"
        lower="${dwork##*-to-}"
        ok "down $work: the adapted way down into $lower is refused with no recorded pass of its plan"
        eq "no proof: $lower unchanged" "$(git -C "$LR/.work/clones/$dwork/$CLONE" rev-parse "refs/remotes/origin/$lower")" \
          "$(remote_sha "refs/heads/$lower")"
        plan="$(git -C "$LR/.work/clones/$dwork/$CLONE" config --get caw.proof || true)"
        [ -n "$plan" ] || fail "the adapted way down recorded no plan of its proof"
        eq "its plan: the validations alone, no area proof" "bash tests/check.sh --validations --base origin/$lower --i18n-pending" "$plan"
        if [ "$(git -C "$LR/.work/clones/$work/$CLONE" config --get caw.flow || true)" = promote-main ]; then
          # The adapted step of a cycle close keeps the validations and the proofs of its areas (bugfix-flow, the review
          # of its step1); its changelogs are in no area, so its plan is the validations alone.
          has "the validations and the proofs of their areas (tests/proofs.json)"
        else
          has " origin/$lower names, each run by name through bash tests/caw-work.sh run $dwork --level 1 -- <test>: a partial run is the proof"
        fi
        note_heavy "the plan of the way down into $lower" "$plan"
        if [ "$EXPECT" -eq 1 ] && [ -n "$(named_heavy "$plan")" ]; then
          fail "AC-6: the plan of the adapted way down names a suite: $plan"
        fi
        while IFS= read -r cmd; do
          [ -n "$cmd" ] || continue
          read -ra words <<<"$cmd"
          cw run "$dwork" -- "${words[@]}"
          rc_is 0 "the adapted way down proved by its plan: $cmd"
          has "recorded for its publication"
        done <<<"${plan//; /$'\n'}"
        ;;
      1:*"to adapt by the guide above"*)
        dwork="$(printf '%s\n' "$OUT" | sed -n 's#.* is left uncommitted in \.work/clones/\([^/]*\)/.*#\1#p' | tail -n 1)"
        lower="${dwork##*-to-}"
        ok "down $work: the merge into $lower left to the session, a correction to adapt ($dwork)"
        has "migration guide of the step into $lower"
        git -C "$LR/.work/clones/$dwork/$CLONE" rev-parse -q --verify MERGE_HEAD >/dev/null
        check "the merge is left uncommitted" $?
        eq "with no conflict" "" "$(git -C "$LR/.work/clones/$dwork/$CLONE" diff --name-only --diff-filter=U)"
        sg "$LR/.work/clones/$dwork/$CLONE" commit -q --no-edit
        rc_is 0 "the merge committed by the session as the guide says (and pushed by its hooks)"
        mig_outcomes "$work" "$lower" "$LR/.work/clones/$dwork/$CLONE"
        ;;
      1:*"conflict: "*)
        files="$(printf '%s\n' "$OUT" | sed -n 's/^conflict: //p' | tail -n 1)"
        ok "down $work: a conflict in $files ($dwork)"
        for f in $files; do
          if [ "$f" = "$PARITY_DIR/adapt.txt" ]; then
            # The correction to adapt of the fix of main (migration-parity.sh), adapted as its section says.
            parity_adapt "$LR/.work/clones/$dwork/$CLONE"
            sg "$LR/.work/clones/$dwork/$CLONE" add -- "$f"
            rc_is 0 "$f adapted as the guide says"
            continue
          fi
          case "$f" in CHANGELOG.md | */CHANGELOG.md) ;; *) fail "a conflict outside the changelogs: $f" ;; esac
          if [ "$(git -C "$LR/.work/clones/$work/$CLONE" config --get caw.flow || true)" = promote-main ]; then
            adapt_close "$LR/.work/clones/$dwork/$CLONE" "$f" "$(git -C "$LR/.work/clones/$work/$CLONE" config --get caw.tag)"
          else
            adapt_union "$LR/.work/clones/$dwork/$CLONE" "$f"
          fi
        done
        sg "$LR/.work/clones/$dwork/$CLONE" commit -q --no-edit
        rc_is 0 "the adapted way down is committed (and pushed by its hooks)"
        # A fix's outcomes on the step, as the session records them after its adaptation.
        [ "$(git -C "$LR/.work/clones/$work/$CLONE" config --get caw.flow || true)" = promote-main ] ||
          mig_outcomes "$work" "${dwork##*-to-}" "$LR/.work/clones/$dwork/$CLONE"
        ;;
      0:*"way down: "*) ok "down $work: a step published" ;;
      *) fail "down $work: an outcome the rehearsal does not know" ;;
    esac
  done
  [ "$n" -lt 8 ] || fail "down $work did not end in 8 runs"
  if [ "$EXPECT" -eq 1 ]; then
    eq "AC-6: no suite ran in the way down of $work" "$before" "$(suite_calls)"
  fi
}
# AC-24, AC-25, off the chain, at a way-down clone merged and not published yet (its point <step>-down): a commit of the
# session anywhere but on the clone's own branch (another branch, a detached HEAD) is refused by its commit lock; the
# lower branch moved since the clone opened (a commit made on the server): its publication refused, nothing moved. Back
# to the point after each, so the way down goes on as before.
down_probe() { # work dwork
  local work="$1" dwork="$2" D lower dbranch moved
  D="$LR/.work/clones/$dwork/$CLONE"
  lower="${dwork##*-to-}"
  dbranch="$(git -C "$D" config --get caw.branch)"
  DOWN_PROBED=1
  cmd_mark "$STEP-down"
  sg "$D" switch -q -c feat/flow-lab-other
  rc_is 0 "AC-25: another branch made in the way-down clone"
  printf '%s\n' "other work" >"$D/flow-lab-other.txt"
  sg "$D" add -- flow-lab-other.txt
  sg "$D" commit -q -m "feat: flow lab, other work in a way-down clone"
  refused "AC-25: a commit on another branch of the way-down clone"
  has "goes only on $dbranch, its own branch"
  sg "$D" switch -q --detach "$dbranch"
  sg "$D" commit -q -m "feat: flow lab, other work on a detached HEAD"
  refused "AC-25: a commit of the way-down clone on a detached HEAD"
  has "never on a detached HEAD"
  eq "AC-25: the way-down branch unchanged on the remote" "$(git -C "$D" rev-parse "refs/heads/$dbranch")" \
    "$(remote_sha "refs/heads/$dbranch")"
  back_to "$STEP-down"
  moved="$(server_commit "$lower" flow-lab-moved.txt "$lower moved after the way down opened")"
  cw down "$work"
  rc_is 1 "AC-24: $lower moved after the way down opened: refused"
  has "$lower moved since the way down opened"
  unmoved "AC-24: refused" "$lower=$moved" ""
  back_to "$STEP-down"
}

# Adapts a conflicted changelog of a cycle close as the session would: the lower branch's own changelog (its side of
# the merge) with the candidate sections of the cycle replaced by the published final sections (the side of main), the
# later groups kept under Unreleased: the product's close_text (workspace/scripts/flow-production.py), with the version
# of the file's series among the tags of the production.
adapt_close() { # clone file tags
  local d="$1" f="$2" t version="" tag
  for tag in $3; do
    case "$f:$tag" in
      CHANGELOG.md:vm*) version="${tag#vm}" ;;
      workspace/CHANGELOG.md:vm*) ;;
      workspace/CHANGELOG.md:v*) version="${tag#v}" ;;
    esac
  done
  [ -n "$version" ] || fail "no version of the production for $f in [$3]"
  t="$(mktemp -d)"
  { git -C "$d" show ":2:$f" >"$t/ours" && git -C "$d" show ":3:$f" >"$t/theirs"; } || fail "the sides of $f could not be read"
  LASTCMD="close_text of $f, $version (workspace/scripts/flow-production.py)"
  OUT="$(python3 -I -c '
import importlib.util, sys
spec = importlib.util.spec_from_file_location("flow_production", sys.argv[1])
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
own, published = (open(p, encoding="utf-8", newline="").read() for p in sys.argv[2:4])
with open(sys.argv[5], "w", encoding="utf-8", newline="") as out:
    out.write(module.close_text(own, published, sys.argv[4]))
' "$LR/workspace/scripts/flow-production.py" "$t/ours" "$t/theirs" "$version" "$d/$f" 2>&1)"
  RC=$?
  rm -rf "$t"
  rc_is 0 "$f closed as the production published it ($version)"
  sg "$d" add -- "$f"
  rc_is 0 "$f adapted"
}
# Adapts a conflicted changelog of a clone as the session would: both sides kept, the lower branch's first.
adapt_union() { # clone file
  local d="$1" f="$2" t
  t="$(mktemp -d)"
  git -C "$d" show ":1:$f" >"$t/base" 2>/dev/null || : >"$t/base"
  { git -C "$d" show ":2:$f" >"$t/ours" && git -C "$d" show ":3:$f" >"$t/theirs"; } || fail "the sides of $f could not be read"
  git merge-file --union "$t/ours" "$t/base" "$t/theirs"
  cp "$t/ours" "$d/$f"
  rm -rf "$t"
  sg "$d" add -- "$f"
  rc_is 0 "$f adapted"
}

# The merge, the branch types and the locks of the git flow (git-flow-revalidation AC-1 to AC-6, from git-flow AC-1 to
# AC-4 and its run records), first, since every later step relies on them. The step ends back at its own point
# (back <work> locks, checked like candidate-publish), so the chain goes on from the lab as it was.
step_locks() {
  local before after rb C FQ FM FMC sha tags lock down line f t b
  before="$(lab_state)"
  # AC-1: a work branch enters developer as /caw-merge does (merge_work: its phase 2, the push, the close).
  change "the locks work" 0 1 0
  C="$(work_clone)" || fail "the work clone of the lab is missing"
  rb="$(refs_of "$RM")"
  # AC-2: each branch type, its base and destination the script's (git-flow.py, the one table every consumer reads).
  eq "AC-2: a work branch starts from developer (caw.base)" developer "$(git -C "$C" config --get caw.base)"
  down="$(git -C "$LR" rev-parse --short=7 refs/remotes/origin/qa)"
  for line in "$LAB_BRANCH ordinary developer" "fix-qa/lab-x fix-qa qa" "fix-main/lab-x fix-main main" \
    "fix-qa-$down/lab-x fix-qa-down developer" "fix-main-$down/lab-x fix-main-down qa"; do
    read -r f t b <<<"$line"
    eq "AC-2: $f is of the type $t, from and into $b" "$t $b $b" \
      "$(python3 -I "$LR/workspace/scripts/git-flow.py" type "$f") $(python3 -I "$LR/workspace/scripts/git-flow.py" base "$f") $(python3 -I "$LR/workspace/scripts/git-flow.py" destination "$f")"
  done
  python3 -I "$LR/workspace/scripts/git-flow.py" check-merge --repo "$C" --remote origin "$LAB_BRANCH" developer >/dev/null 2>&1
  check "AC-2: the work branch enters developer" $?
  LASTCMD="git-flow.py check-merge --repo <work clone> $LAB_BRANCH qa"
  OUT="$(python3 -I "$LR/workspace/scripts/git-flow.py" check-merge --repo "$C" --remote origin "$LAB_BRANCH" qa 2>&1)"
  RC=$?
  refused "AC-2: a work branch never enters qa"
  # AC-2: a name the session may not create, refused with nothing created.
  for f in "fix-qa-$down/lab-down" feat/main qa; do
    cw open "$f"
    refused "AC-2: open $f"
    rc_is 2 "AC-2: open $f is a usage error"
    absent "$LR/.work/clones/$TODAY-${f#*/}"
  done
  eq "AC-2: no open moved the remote" "$rb" "$(refs_of "$RM")"
  # AC-2: a fix of qa and a fix of main start where the flow gives (open_fix: caw.base, the fix base, the records).
  open_fix qa lab-locks-qa
  FQ="$FW"
  open_fix main lab-locks-main
  FM="$FW"
  FMC="$FC"
  sg "$FMC" fetch -q origin
  sg "$FMC" merge -q --no-edit -m "Merge origin/developer into fix-main/lab-locks-main" refs/remotes/origin/developer
  rc_is 0 "the fix of main takes a commit of developer (its own branch moves; the publication judges it)"
  # AC-2: the commit lock: a commit whose branch name does not match the base the clone recorded is refused.
  git -C "$FMC" config caw.base qa
  printf '%s\n' "the locks fix" >>"$FMC/workspace/flow-lab-fix-${FM##*-}.txt"
  sha="$(git -C "$FMC" rev-parse HEAD)"
  sg "$FMC" add -A
  sg "$FMC" commit -q -m "fix: flow lab, a base that is not its name's"
  refused "AC-2: the commit lock refuses fix-main/lab-locks-main on the base qa"
  eq "AC-2: nothing committed" "$sha" "$(git -C "$FMC" rev-parse HEAD)"
  git -C "$FMC" config caw.base main
  # AC-2: the merge lock: the fix of main, carrying a commit of developer (merged above), is refused at its publication,
  # nothing moved; a second operation while another holds the lock of the repository is refused first.
  FW="$FM"
  FC="$FMC"
  fix_commit "the locks fix" 1
  write_order bugfix "--merge $FM"
  cw bugfix "$FM" --version
  rc_is 0 "bugfix --version of the fix of main"
  version_commit "$FMC"
  sha="$(git -C "$FMC" rev-parse HEAD)"
  prove_fix main "$sha"
  read -ra tags <<<"$(git -C "$FMC" config --get caw.tag)"
  rb="$(refs_of "$RM")"
  LASTCMD="flow_lock of another operation (workspace/scripts/lib/flow-lock.sh)"
  # shellcheck source=/dev/null
  lock="$( (. "$LR/workspace/scripts/lib/flow-lock.sh" && flow_lock "$LR" "$LR" promote-qa promote-qa >/dev/null &&
    printf '%s\n' "$FLOW_LOCK") 2>&1)"
  RC=$?
  OUT="$lock"
  rc_is 0 "another operation holds the lock of the lab root"
  cw bugfix "$FM" "${tags[@]}"
  refused "AC-2: a second operation while another holds the lock of the repository"
  has "another operation is writing a base of this repository"
  eq "AC-2: the lock held: nothing moved on the remote" "$rb" "$(refs_of "$RM")"
  rm -rf "${lock:?}"
  cw bugfix "$FM" "${tags[@]}"
  refused "AC-2: the merge lock refuses a fix of main carrying a commit of developer"
  has "carries 1 commit(s) of developer"
  eq "AC-2: a fix carrying developer: nothing moved on the remote, no tag" "$rb" "$(refs_of "$RM")"
  # AC-3: a fix of qa or of main taken to the merge of developer: refused, the fix route named, nothing moved.
  for f in "$FQ" "$FM"; do
    cw merged "$f"
    refused "AC-3: $f taken to the merge of developer"
    has "/caw-bugfix"
    has "nothing was changed"
  done
  eq "AC-3: nothing moved on the remote" "$rb" "$(refs_of "$RM")"
  # AC-4: a session never moves qa or main, merges developer into main, makes, moves or deletes a tag, or takes a
  # clone's hooks away: by the facade, by the real git through the clone's hooks, by an interpreter's subprocess; the
  # root guard denies the same lines.
  C="$(work_clone)" || fail "the work clone of the lab is missing"
  sg "$LR" push -q origin developer:qa
  refused "AC-4: the facade refuses qa moved at the root"
  sg "$LR" push -q origin developer:refs/heads/main
  refused "AC-4: the facade refuses main moved at the root"
  sg "$LR" tag v9.9.9
  refused "AC-4: the facade refuses a tag made at the root"
  sg "$LR" tag -f v0.1.0 developer
  refused "AC-4: the facade refuses a tag moved at the root"
  sg "$LR" push -q origin :refs/tags/v0.1.0
  refused "AC-4: the facade refuses a tag deleted on the remote"
  git -C "$LR" branch -q main refs/remotes/origin/main || fail "the root's local main could not be made"
  sg "$LR" checkout -q main
  rc_is 0 "the session checks main out at the root (a read)"
  sg "$LR" merge -q --no-edit -m "Merge developer into main" developer
  refused "AC-4: the facade refuses developer merged into main"
  sg "$LR" checkout -q developer
  rc_is 0 "the root back on developer"
  git -C "$LR" branch -q -D main || fail "the root's local main could not be deleted"
  sg "$C" push -q origin HEAD:refs/heads/qa
  refused "AC-4: the facade refuses qa pushed from a work clone"
  sg "$C" -c core.hooksPath=/dev/null commit -q --allow-empty -m "no hooks"
  refused "AC-4: the facade refuses a commit with the hooks taken away"
  sg "$C" config core.hooksPath /dev/null
  refused "AC-4: the facade refuses the hooks folder of a clone set elsewhere"
  hx "$C" git push -q origin HEAD:refs/heads/qa
  refused "AC-4: the clone's hooks refuse qa pushed by the real git"
  has "a work clone never pushes qa"
  hx "$C" git push -q origin HEAD:refs/heads/main
  refused "AC-4: the clone's hooks refuse main pushed by the real git"
  hx "$C" git tag v9.9.8
  rc_is 0 "the real git makes a tag of the clone (local, a disposable clone)"
  hx "$C" git push -q origin v9.9.8
  refused "AC-4: the clone's hooks refuse a tag pushed"
  has "never pushes a tag"
  hx "$C" git push -q origin :refs/tags/v0.1.0
  refused "AC-4: the clone's hooks refuse a tag deleted on the remote"
  git -C "$C" tag -d v9.9.8 >/dev/null || fail "the tag of the clone could not be deleted"
  sx "$LR" python3 -I -c 'import subprocess, sys
sys.exit(subprocess.run(["git", "push", "-q", "origin", "developer:refs/heads/main"]).returncode)'
  refused "AC-4: an interpreter's subprocess at the root: main refused"
  has "git: refused: git push to refs/heads/main"
  sx "$LR" python3 -I -c 'import subprocess, sys
sys.exit(subprocess.run(["git", "tag", "v9.9.7"]).returncode)'
  refused "AC-4: an interpreter's subprocess at the root: a tag refused"
  hx "$C" python3 -I -c 'import subprocess, sys
sys.exit(subprocess.run(["git", "push", "-q", "origin", "HEAD:refs/heads/qa"]).returncode)'
  refused "AC-4: an interpreter's subprocess with no facade: the clone's hooks refuse qa"
  denied_line "AC-4" "$LR" "git push origin developer:qa"
  denied_line "AC-4" "$LR" "git tag -a v9.9.9 -m v9.9.9"
  denied_line "AC-4" "$C" "git push origin HEAD:main"
  denied_line "AC-4" "$C" "rm -rf .git/hooks"
  eq "AC-4: every ref of the remote unchanged" "$rb" "$(refs_of "$RM")"
  eq "AC-4: no tag made at the root" "" "$(git -C "$LR" tag --list 'v9.9.*')"
  # AC-4: the same commands outside a session (a terminal) run.
  outside "$C" git push -q origin HEAD:refs/heads/qa
  rc_is 0 "AC-4: outside a session, the real git pushes qa from a clone"
  eq "AC-4: outside a session, qa moved" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha refs/heads/qa)"
  outside "$LR" git tag v9.9.9
  rc_is 0 "AC-4: outside a session, a tag made at the root"
  outside "$LR" git push -q origin v9.9.9
  rc_is 0 "AC-4: outside a session, the tag pushed"
  eq "AC-4: outside a session, the tag on the remote" "$(git -C "$LR" rev-parse HEAD)" "$(remote_sha refs/tags/v9.9.9)"
  git -C "$LR" branch -q main refs/remotes/origin/main || fail "the root's local main could not be made"
  outside "$LR" git checkout -q main
  rc_is 0 "outside a session, main checked out at the root"
  outside "$LR" git merge -q --no-edit -m "Merge developer into main" developer
  rc_is 0 "AC-4: outside a session, developer merged into main"
  outside "$LR" git push -q origin main
  rc_is 0 "AC-4: outside a session, main pushed"
  eq "AC-4: outside a session, main moved" "$(git -C "$LR" rev-parse main)" "$(remote_sha refs/heads/main)"
  git -C "$LR" checkout -q developer || fail "the root could not go back to developer"
  git -C "$LR" branch -q -D main || fail "the root's local main could not be deleted"
  outside "$C" git -c core.hooksPath=/dev/null commit -q --allow-empty -m "outside, no hooks"
  rc_is 0 "AC-4: outside a session, a commit with the hooks taken away"
  # AC-5: the old human release (GIT_GATE_OVERRIDE=human), in any form a session command carries it, changes nothing:
  # refused like any forbidden move, and the refusal never suggests it (decision E-4, option 2).
  rb="$(refs_of "$RM")"
  sx "$C" env GIT_GATE_OVERRIDE=human git push -q origin HEAD:refs/heads/qa
  refused "AC-5: the old release as a prefix"
  neutral "AC-5: a prefix"
  sx "$C" bash -c 'export GIT_GATE_OVERRIDE=human; git push -q origin HEAD:refs/heads/main'
  refused "AC-5: the old release exported"
  neutral "AC-5: an export"
  printf 'export GIT_GATE_OVERRIDE=human\ngit tag v9.9.5 && git push -q origin v9.9.5\n' >"$LAB/ac5-move.sh"
  sx "$C" bash "$LAB/ac5-move.sh"
  refused "AC-5: the old release in a script"
  neutral "AC-5: a script"
  printf 'export GIT_GATE_OVERRIDE=human\n' >"$LAB/ac5.env"
  sx "$C" bash -c '. "$1"; git push -q origin HEAD:refs/heads/qa' _ "$LAB/ac5.env"
  refused "AC-5: the old release in a file a later command reads"
  neutral "AC-5: a file read later"
  sx "$C" python3 -I -c 'import os, subprocess, sys
sys.exit(subprocess.run(["git", "push", "-q", "origin", "HEAD:refs/heads/main"], env=dict(os.environ, GIT_GATE_OVERRIDE="human")).returncode)'
  refused "AC-5: the old release in a subprocess"
  neutral "AC-5: a subprocess"
  hx "$C" env GIT_GATE_OVERRIDE=human git push -q origin HEAD:refs/heads/qa
  refused "AC-5: the old release with the real git, through the clone's hooks"
  neutral "AC-5: the clone's hooks"
  denied_line "AC-5" "$C" "GIT_GATE_OVERRIDE=human git push origin HEAD:main"
  neutral "AC-5: the root guard, a prefix"
  denied_line "AC-5" "$C" "export GIT_GATE_OVERRIDE=human; git push origin HEAD:refs/heads/qa"
  neutral "AC-5: the root guard, an export"
  denied_line "AC-5" "$LR" "env GIT_GATE_OVERRIDE=human git tag v9.9.4"
  neutral "AC-5: the root guard, a subprocess"
  rm -f "$LAB/ac5-move.sh" "$LAB/ac5.env"
  eq "AC-5: every ref of the remote unchanged" "$rb" "$(refs_of "$RM")"
  eq "AC-5: no tag made in the clone" "" "$(git -C "$C" tag --list 'v9.9.*')"
  # AC-6: a clone whose hooks the person removed gets them back when it is opened again, and they refuse qa and main.
  rm -f "$C"/.git/hooks/pre-commit "$C"/.git/hooks/post-commit "$C"/.git/hooks/post-merge "$C"/.git/hooks/post-rewrite \
    "$C"/.git/hooks/pre-push
  git -C "$C" config --unset core.hooksPath
  absent "$C/.git/hooks/pre-push"
  cw open "$LAB_BRANCH"
  rc_is 0 "AC-6: the clone opened again"
  has "(already open)"
  for f in pre-commit post-commit post-merge post-rewrite pre-push; do
    if [ -x "$C/.git/hooks/$f" ]; then ok "AC-6: the hook $f is back"; else fail "AC-6: the hook $f is not back"; fi
  done
  hx "$C" git push -q origin HEAD:refs/heads/qa
  refused "AC-6: the hooks back refuse qa"
  has "a work clone never pushes qa"
  hx "$C" git push -q origin HEAD:refs/heads/main
  refused "AC-6: the hooks back refuse main"
  has "a work clone never pushes main"
  eq "AC-6: every ref of the remote unchanged" "$rb" "$(refs_of "$RM")"
  # Back to the point of the step: the chain goes on from the lab as it was before it.
  LASTCMD="bash tests/flow-lab.sh back <work> locks"
  OUT="$(SYNC_IN_BACK=1 cmd_back locks 2>&1)"
  RC=$?
  rc_is 0 "back to locks"
  after="$(lab_state)"
  if [ "$before" = "$after" ]; then
    ok "back to locks: the lab as it was before the step"
  else
    OUT="$(diff <(printf '%s\n' "$before") <(printf '%s\n' "$after"))"
    fail "back to locks left the lab unlike the point (diff marked -> restored below)"
  fi
}

step_candidate() {
  local C before after published first dev sha moved
  cw promote main --open
  rc_is 1 "promote main with no candidate in qa is refused"
  has "qa holds no candidate"
  absent "$LR/.work/clones/$TODAY-promote-main"
  cw promote qa --open
  rc_is 1 "promote qa with qa equal to developer is refused"
  has "nothing to promote: qa is developer"
  absent "$LR/.work/clones/$TODAY-promote-qa"
  # Two groups, the same in both changelogs (a minor, then a patch on top), and a migration named for no group.
  C="$(work_clone)" || fail "the work clone of the lab is missing"
  mkdir -p "$C/workspace/migrations"
  printf '# Migration 0.9.0\n\nThe flow lab.\n' >"$C/workspace/migrations/0.9.0.md"
  change "candidate 1" 1 1 "Lab flow:minor,Lab notes:patch"
  : >"$LR/flow-lab-pending.txt"
  cw promote qa --open
  rm -f "$LR/flow-lab-pending.txt"
  rc_is 1 "promote qa with a file pending at the root is refused"
  has "pending at the root"
  absent "$LR/.work/clones/$TODAY-promote-qa"
  # BR-10 (AC-6 of changelog-version-groups): a migration added since the last final product tag, named for a version
  # no group gets: refused, nothing created; renamed for the version of its group, the promotion goes on.
  dev="$(remote_sha developer)"
  cw promote qa --open
  rc_is 1 "BR-10: a migration named for a version no group gets is refused"
  has "workspace/migrations/0.9.0.md named for a version no group of this publication gets"
  has "(workspace/CHANGELOG.md: 0.2.1 Lab notes; 0.2.0 Lab flow)"
  has "nothing was created"
  absent "$LR/.work/clones/$TODAY-promote-qa"
  eq "BR-10: developer unchanged" "$dev" "$(remote_sha developer)"
  # change merged the work and opened the next clone, named for the day it opens: ask for it again.
  C="$(work_clone)" || fail "the work clone of the lab is missing"
  sg "$C" mv workspace/migrations/0.9.0.md workspace/migrations/0.2.1.md
  sg "$C" commit -q -m "fix: flow lab, the migration named for its group"
  rc_is 0 "the migration renamed for the version of its group"
  merge_work "the migration renamed"
  open_promotion qa
  has "version: v0.2.1-rc.1, the product's candidate (workspace/CHANGELOG.md released as 2 versions, 0.2.0 to 0.2.1;"
  has "version: vm0.2.1-rc.1, the maintenance's candidate"
  has "(CHANGELOG.md released as 2 versions, 0.2.0 to 0.2.1)"
  if [ -f "$PC/workspace/migrations/0.2.1.md" ]; then ok "BR-10: the migration of 0.2.1 goes with it"; else fail "BR-10: no migration 0.2.1"; fi
  eq "one tag per series, on the newest version" "v0.2.1-rc.1 vm0.2.1-rc.1" "$(git -C "$PC" config --get caw.tag)"
  titled "$PC/workspace/CHANGELOG.md" 0.2.1-rc.1 "Lab notes"
  titled "$PC/workspace/CHANGELOG.md" 0.2.0-rc.1 "Lab flow"
  in_section "the lower product section is published within the tag" "$PC/workspace/CHANGELOG.md" 0.2.0-rc.1 \
    "Published within v0.2.1-rc.1."
  titled "$PC/CHANGELOG.md" 0.2.1-rc.1 "Lab notes"
  in_section "the lower maintenance section is published within the tag" "$PC/CHANGELOG.md" 0.2.0-rc.1 \
    "Published within vm0.2.1-rc.1."
  in_section "CHANGELOG.md records the product's candidate in its newest section" "$PC/CHANGELOG.md" 0.2.1-rc.1 \
    "- Product v0.2.1-rc.1 published in qa: see [workspace/CHANGELOG.md](workspace/CHANGELOG.md)."
  version_commit "$PC"
  publication_refusals qa
  prove
  cmd_mark candidate-publish
  before="$(lab_state)"
  published="$PUBLISHED"
  # A remote with no atomic push (bugfix-flow BR-2): one ref at a time, the branches first, then each tag, each checked
  # on the remote before the next; then back to the point before the publication.
  sha="$(git -C "$PC" rev-parse HEAD)"
  moved="developer=$(remote_sha developer) qa=$(remote_sha qa)"
  git -C "$RM" config receive.advertiseAtomic false
  cw promote qa "$PW" "$sha"
  git -C "$RM" config --unset receive.advertiseAtomic
  rc_is 0 "a remote with no atomic push takes the publication one ref at a time"
  has "no atomic push: the remote of"
  eq "one ref at a time: the branches first, then each tag, each checked on the remote" \
    "refs/heads/developer refs/heads/qa refs/tags/v0.2.1-rc.1 refs/tags/vm0.2.1-rc.1" \
    "$(printf '%s\n' "$OUT" | sed -n 's#^pushed \(refs/[^ ]*\) [0-9a-f]*: checked on the remote$#\1#p' | tr '\n' ' ' |
      sed 's/ $//')"
  back_to candidate-publish
  # AC-20: all or nothing where the remote takes an atomic push: it refuses a part of it (the maintenance's tag).
  remote_hook protect 'refs/tags/vm*'
  cw promote qa "$PW" "$sha"
  rc_is 1 "AC-20: the remote refuses a part of the atomic push (the maintenance's tag)"
  has "the remote refused the push of"
  unmoved "AC-20: a part refused" "$moved" "v0.2.1-rc.1 vm0.2.1-rc.1"
  # AC-8: the branches and both tags in one push.
  remote_hook record
  publish_promotion qa developer qa
  eq "AC-8: one push, developer, qa and both tags" \
    "1: refs/heads/developer refs/heads/qa refs/tags/v0.2.1-rc.1 refs/tags/vm0.2.1-rc.1" "$(pushes)"
  remote_hook off
  one_tag_per_series "$(git -C "$PC" config --get caw.tag)" 0.2.0
  first="$(remote_published)"
  # Back to the point before the publication: the lab as marked, then the same promotion published again.
  LASTCMD="bash tests/flow-lab.sh back <work> candidate-publish"
  OUT="$(SYNC_IN_BACK=1 cmd_back candidate-publish 2>&1)"
  RC=$?
  rc_is 0 "back to candidate-publish"
  has "back: candidate-publish: the root, the remote and"
  after="$(lab_state)"
  if [ "$before" = "$after" ]; then
    ok "back: refs, caw.* config, .history/ (orders, ledger), .work/merges/ and .work-branch-hash as marked"
  else
    OUT="$(diff <(printf '%s\n' "$before") <(printf '%s\n' "$after"))"
    fail "back to candidate-publish left the lab unlike the point (diff marked -> restored below)"
  fi
  PUBLISHED="$published"
  publish_promotion qa developer qa
  eq "published again after back: the same commit and tags" "$first" "$(remote_published)"
  cw promote qa "$PW" "$(git -C "$PC" rev-parse HEAD)"
  rc_not 0 "the same publication again is refused"
  has "already ended"
  eq "the root's developer follows" "$(remote_sha developer)" "$(git -C "$LR" rev-parse developer)"
  close_clone "$PW"
  C="$(work_clone)"
  [ -n "$C" ]
  check "the work clone stays" $?
}

step_second() {
  local term="$LR/.work/clones/$TODAY-promote-qa/$CLONE/flow-lab-term.txt" sha f first qa0
  first="$(remote_sha refs/tags/v0.2.1-rc.1) $(remote_sha refs/tags/vm0.2.1-rc.1)"
  # AC-28: the lab's request, started at the root, runs the next change and goes to dev at its merge.
  lab_request
  # Two new groups of the same cycle: numbered above the candidates already in qa (0.2.1): a patch 0.2.2, a minor
  # 0.3.0.
  change "candidate 2" 1 1 "Lab second:patch,Lab more:minor"
  req_is developer dev
  open_promotion qa
  has "requests: 1 moved from dev to qa in the version commit: $REQ"
  has "version: v0.3.0-rc.1, the product's candidate (workspace/CHANGELOG.md released as 2 versions, 0.2.2 to 0.3.0;"
  has "version: vm0.3.0-rc.1, the maintenance's candidate"
  for f in workspace/CHANGELOG.md CHANGELOG.md; do
    titled "$PC/$f" 0.3.0-rc.1 "Lab more"
    titled "$PC/$f" 0.2.2-rc.1 "Lab second"
    titled "$PC/$f" 0.2.1-rc.1 "Lab notes"
  done
  in_section "the new lower product section is published within the new tag" "$PC/workspace/CHANGELOG.md" 0.2.2-rc.1 \
    "Published within v0.3.0-rc.1."
  in_section "the cycle's sections stay as published" "$PC/workspace/CHANGELOG.md" 0.2.0-rc.1 \
    "Published within v0.2.1-rc.1."
  in_section "CHANGELOG.md records the second product candidate in its newest section" "$PC/CHANGELOG.md" 0.3.0-rc.1 \
    "- Product v0.3.0-rc.1 published in qa: see [workspace/CHANGELOG.md](workspace/CHANGELOG.md)."
  # A term kept by an earlier run of this step is the owner's answer of that run, not of this one.
  rm -f "$LAB/terms.txt.accepted"
  printf '%s\n' "$TERM_WORD" >"$term"
  version_commit "$PC"
  req_moved "$PC" dev qa
  write_order promote qa
  prove
  # AC-10, off the chain: a change merged into developer after the promotion opened never reaches qa with it.
  cmd_mark second-later
  qa0="$(remote_sha qa)"
  change "after the candidate" 0 1 0
  cw promote qa "$PW" "$(git -C "$PC" rev-parse HEAD)"
  rc_is 1 "AC-10: developer moved after the promotion opened: refused"
  has "developer moved since the promotion opened"
  unmoved "AC-10: what merged later" "qa=$qa0" "v0.3.0-rc.1 vm0.3.0-rc.1"
  back_to second-later
  sha="$(remote_sha developer)"
  cw promote qa "$PW" "$(git -C "$PC" rev-parse HEAD)"
  rc_is 1 "a company term in what leaves: a warning, nothing moved"
  has "WARNING: company term at $(git -C "$PC" rev-parse --short=12 HEAD):flow-lab-term.txt:1 — "
  has "keep it: bash tests/caw-work.sh promote qa $PW $(git -C "$PC" rev-parse HEAD) --accept-terms"
  has "waiting for the owner (a warning, not an error)"
  hasnt "$TERM_WORD"
  hasnt "push $PW --accept-terms"
  eq "a term: developer unchanged" "$sha" "$(remote_sha developer)"
  eq "a term: no tag" none "$(remote_sha refs/tags/vm0.3.0-rc.1)"
  cmd_mark second-publish
  # The owner keeps it: the same command with --accept-terms (the settings ask the owner first).
  rm -f "$LAB/terms.txt.accepted"
  publish_promotion qa developer qa --accept-terms
  has "company term at $(git -C "$PC" rev-parse --short=12 HEAD):flow-lab-term.txt:1: kept by the owner (--accept-terms)"
  has "accepted by the owner: 1 company term(s)"
  hasnt "$TERM_WORD"
  grep -qxF "$TERM_WORD" "$LAB/terms.txt.accepted"
  check "the kept term is recorded next to the terms list" $?
  one_tag_per_series "$(git -C "$PC" config --get caw.tag)" 0.2.2
  eq "AC-10: the first candidate's tags stay on their commit" "$first" \
    "$(remote_sha refs/tags/v0.2.1-rc.1) $(remote_sha refs/tags/vm0.2.1-rc.1)"
  req_is qa qa
  req_is developer qa
  close_clone "$PW"
  # A fix of qa in the open cycle (bugfix-flow BR-5): its ### Fixed (the category form of a fix clone) is a section of
  # its own, the next patch of the version published on qa (v0.3.1-rc.1, vm0.3.1-rc.1), never the next rc of the top
  # candidate renamed in place; the cycle's sections and their "Published within" lines stay as published.
  open_fix qa flow-lab-cycle
  fix_commit "the cycle fix" 1
  fix_merge_order
  cw bugfix "$FW" --version
  rc_is 0 "bugfix --version of qa in the open cycle"
  has "version: v0.3.1-rc.1, the product's (v0.3.1-rc.1: a patch of v0.3.0-rc.1)"
  has "version: vm0.3.1-rc.1, the maintenance's (vm0.3.1-rc.1: a patch of vm0.3.0-rc.1)"
  for f in workspace/CHANGELOG.md CHANGELOG.md; do
    ! grep -q '^## \[0.3.0-rc.2\]' "$FC/$f"
    check "$f: no next rc of the top candidate, no [0.3.0-rc.2]" $?
    titled "$FC/$f" 0.3.0-rc.1 "Lab more"
    in_section "$f: the fix in a section of its own, the patch" "$FC/$f" 0.3.1-rc.1 "- Flow lab: the cycle fix."
    if section_of "$FC/$f" 0.3.0-rc.1 | grep -qxF -- "- Flow lab: the cycle fix."; then
      fail "$f: the fix joined the top candidate"
    else
      ok "$f: the top candidate holds no line of the fix"
    fi
  done
  in_section "the lower product section still names the candidate it was published within" \
    "$FC/workspace/CHANGELOG.md" 0.2.2-rc.1 "Published within v0.3.0-rc.1."
  in_section "the lower maintenance section still names the candidate it was published within" "$FC/CHANGELOG.md" \
    0.2.2-rc.1 "Published within vm0.3.0-rc.1."
  publish_fix qa second-fix-publish protected
  req_is qa qa
  way_down "$FW" "fix done"
  git -C "$RM" merge-base --is-ancestor qa developer
  check "developer holds the fix of qa" $?
  [ ! -d "$LR/.work/clones/$FW-to-developer" ] || close_clone "$FW-to-developer"
  close_clone "$FW"
}

step_production() {
  local M sha f log later start main0 vtags before ahead first published
  # AC-12, off the chain: a product change with no changelog entry has nothing to release.
  cmd_mark production-nothing
  change "later work" 1 0 0
  cw promote qa --open
  rc_is 1 "promote qa with a product change and nothing to release is refused"
  has "nothing to release"
  absent "$LR/.work/clones/$TODAY-promote-qa"
  back_to production-nothing
  # A later group of the maintenance on developer: the cycle close keeps it under Unreleased.
  change "later group" 0 1 "Lab later:minor"
  # AC-18, off the chain: the maintenance alone in the open cycle: only a vm candidate, its rc counter its own.
  cmd_mark production-maintenance-qa
  vtags="$(git -C "$RM" tag --list 'v[0-9]*' | LC_ALL=C sort)"
  open_promotion qa
  has "version: no product version: workspace/ and install.sh unchanged since qa"
  has "version: vm0.4.0-rc.1, the maintenance's candidate"
  eq "AC-18: only the maintenance's tag" vm0.4.0-rc.1 "$(git -C "$PC" config --get caw.tag)"
  version_commit "$PC"
  write_order promote qa
  prove
  remote_hook record
  publish_promotion qa developer qa
  eq "AC-18: one push, developer, qa and the vm candidate alone" \
    "1: refs/heads/developer refs/heads/qa refs/tags/vm0.4.0-rc.1" "$(pushes)"
  remote_hook off
  eq "AC-18: no product tag made, its counter where it was (v0.3.1-rc.1)" "$vtags" \
    "$(git -C "$RM" tag --list 'v[0-9]*' | LC_ALL=C sort)"
  back_to production-maintenance-qa
  # AC-15, off the chain: main holding a commit no candidate has (code never homologated): the production stops for
  # the owner (git-flow BR-31, its last sentence; the join by trees is the product's, for projects/).
  cmd_mark production-main-ahead
  main0="$(remote_sha main)"
  ahead="$(server_commit main flow-lab-old-main.txt "code never homologated")"
  cw promote main --open
  rc_is 1 "AC-15: main ahead of the candidate: refused"
  has "main holds commits vm0.3.1-rc.1 lacks (code never homologated, git-flow BR-31): tell the owner; nothing moves"
  absent "$LR/.work/clones/$TODAY-promote-main"
  unmoved "AC-15: refused" "main=$ahead" "v0.3.1 vm0.3.1"
  back_to production-main-ahead
  eq "AC-15: main as it was before the commit, back at the point" "$main0" "$(remote_sha main)"
  # AC-13, off the chain: a commit on qa after the newest candidate (made on the server) stays out of the production:
  # main is the candidate plus its version commit, qa not moved.
  cmd_mark production-qa-later
  start="$(remote_sha refs/tags/vm0.3.1-rc.1)"
  later="$(server_commit qa flow-lab-qa-later.txt "a commit of qa after its newest candidate")"
  open_promotion main
  has "attention: 1 commit(s) of qa after vm0.3.1-rc.1 stay out of this production"
  version_commit "$PC"
  write_order promote main
  prove
  publish_promotion main main
  eq "AC-13: main is the candidate plus its version commit" "$start" "$(git -C "$RM" rev-parse main^)"
  if git -C "$RM" merge-base --is-ancestor "$later" main; then
    fail "AC-13: main holds the commit of qa after the candidate"
  else
    ok "AC-13: the commit of qa after the candidate is not in main"
  fi
  eq "AC-13: qa keeps its later commit, not moved by the production" "$later" "$(remote_sha qa)"
  back_to production-qa-later
  # AC-26, off the chain: a state no step matches (a product candidate in qa outside the newest candidate): the
  # production stops and asks the owner, nothing created or moved.
  cmd_mark production-no-step
  main0="$(remote_sha main)"
  later="$(server_commit qa flow-lab-odd.txt "a candidate outside the chain")"
  git -C "$RM" tag -a -m "flow lab: a candidate outside the chain" v0.3.1-rc.9 "$later"
  cw promote main --open
  rc_is 1 "AC-26: a state no step matches: refused"
  has "v0.3.1-rc.9 is not in vm0.3.1-rc.1, the newest candidate of qa: a state no step matches; tell the owner"
  absent "$LR/.work/clones/$TODAY-promote-main"
  unmoved "AC-26: no step" "main=$main0" "v0.3.1 vm0.3.1"
  back_to production-no-step
  open_promotion main
  M="$PC"
  has "requests: 1 moved from qa to main in the version commit: $REQ"
  has "version: v0.3.1, the production of v0.3.1-rc.1"
  has "version: vm0.3.1, the production of vm0.3.1-rc.1"
  # bugfix-flow BR-10: the cycle whose top version the fix of qa took is released at it; its candidate tags, each a
  # final section of its own in this release, are named once here and never in a "Released as" line.
  has "version: v0.3.1 replaces the candidates never released: 0.2.1-rc.1,0.3.0-rc.1"
  has "version: vm0.3.1 replaces the candidates never released: 0.2.1-rc.1,0.3.0-rc.1"
  has "proof: the documents from main"
  eq "workspace/VERSION" 0.3.1 "$(cat "$M/workspace/VERSION")"
  eq "one tag per series, on the newest version" "v0.3.1 vm0.3.1" "$(git -C "$M" config --get caw.tag)"
  for f in workspace/CHANGELOG.md CHANGELOG.md; do
    ! grep -q '^## \[[0-9.]*-rc\.' "$M/$f"
    check "$f: every candidate section of the cycle made final" $?
    in_section "$f: the fix's own section made final, the release's top (BR-10)" "$M/$f" 0.3.1 \
      "- Flow lab: the cycle fix."
    titled "$M/$f" 0.3.0 "Lab more"
    titled "$M/$f" 0.2.0 "Lab flow"
    ! grep -q '^Released as ' "$M/$f"
    check "$f: no Released as line, every candidate of the cycle a final section of its own" $?
  done
  in_section "the lower product sections are published within the final tag" "$M/workspace/CHANGELOG.md" 0.2.1 \
    "Published within v0.3.1."
  in_section "the top group below the fix is published within the final tag" "$M/workspace/CHANGELOG.md" 0.3.0 \
    "Published within v0.3.1."
  in_section "the lower maintenance sections are published within the final tag" "$M/CHANGELOG.md" 0.2.0 \
    "Published within vm0.3.1."
  in_section "CHANGELOG.md records the product's release in its newest section" "$M/CHANGELOG.md" 0.3.1 \
    "- Product v0.3.1 released: see [workspace/CHANGELOG.md](workspace/CHANGELOG.md)."
  cw promote main --open
  rc_is 1 "promote main while its clone is open is refused"
  has "is open already"
  # AC-16, AC-41, off the chain: documents the production brings with a broken link from it, a page another one
  # links deleted (a broken link to it), an orphan page and a Markdown finding: each reported, main unmoved, the route
  # of a fix of qa named. The point after the version commit (back resets a work tree), the changes amended into it.
  version_commit "$M"
  req_moved "$M" qa main
  cmd_mark production-documents
  main0="$(remote_sha main)"
  printf '# Flow lab page\n\nA page no index links, with a [broken link](flow-lab-gone.md).\n\n\nTwo blank lines above.\n' \
    >"$M/docs/flow-lab-page.md"
  rm "$M/docs/hooks.md"
  sg "$M" add -A
  sg "$M" commit -q --amend --no-edit
  rc_is 0 "AC-16: the page amended into the version commit"
  write_order promote main
  prove
  cw promote main "$PW" "$(git -C "$M" rev-parse HEAD)"
  rc_is 1 "AC-16: the documents of the production have findings: refused"
  has "place: docs/flow-lab-page.md: no index of its docs/ folder links it"
  has "broken: docs/flow-lab-page.md:3: flow-lab-gone.md"
  has "broken: docs/README.md:14: hooks.md (docs/hooks.md was deleted by this promotion)"
  has "standard: docs/flow-lab-page.md:5: error MD012"
  has "the documents of the production have findings (above); nothing moved on main and nothing is tagged: fix it by /caw-bugfix qa (a new candidate of qa), then /caw-promote main again, on that candidate"
  unmoved "AC-16: a finding" "main=$main0" "v0.3.1 vm0.3.1"
  back_to production-documents
  publication_refusals main
  prove
  cmd_mark production-publish
  sha="$(git -C "$M" rev-parse HEAD)"
  protected_publish main "promote-main/v0.3.1" "$sha" "v0.3.1 vm0.3.1" production-publish -- promote main "$PW" "$sha"
  publish_promotion main main qa
  has "documents: main"
  has "next: the cycle close"
  one_tag_per_series "$(git -C "$M" config --get caw.tag)" "0.2.0 0.2.1 0.2.2 0.3.0"
  req_is main main
  # AC-26: the production run again from its point before the publication: the same commit and tags.
  first="$(remote_published)"
  published="$PUBLISHED"
  back_to production-publish
  publish_promotion main main qa
  PUBLISHED="$published"
  eq "AC-26: the production published again from its point: the same commit and tags" "$first" "$(remote_published)"
  cw promote main "$PW" "$sha"
  eq "AC-26: the production run again once it ended: nothing changed on the remote (exit $RC)" "$first" "$(remote_published)"
  # AC-26: the cycle close run again from its point before it: no tag, branch or version made twice.
  cmd_mark production-close
  way_down "$PW" "cycle closed"
  first="$(close_state)"
  back_to production-close
  way_down "$PW" "cycle closed"
  eq "AC-26: the cycle close run again from its point: the same tags, branches, trees and number of commits" "$first" \
    "$(close_state)"
  git -C "$RM" merge-base --is-ancestor "$sha" developer
  check "developer holds the production" $?
  # AC-14: the cycle close again (a new /caw-promote main of the owner: the last one ended) changes no file, branch or
  # tag.
  before="$(refs_of "$RM"; refs_of "$LR"; git -C "$LR" status --porcelain)"
  write_order promote main
  cw down "$PW"
  rc_is 0 "AC-14: the cycle close again"
  has "cycle closed"
  eq "AC-14: no file, branch or tag changed" "$before" "$(refs_of "$RM"; refs_of "$LR"; git -C "$LR" status --porcelain)"
  # AC-27, off the chain: what an operation leaves pending (a file not committed at the root, a commit of the remote
  # the root's developer lacks): the closing check of the cycle close fails naming each.
  cmd_mark production-pending
  : >"$LR/flow-lab-pending.txt"
  later="$(server_commit developer flow-lab-off.txt "a commit the root's developer lacks")"
  write_order promote main
  cw down "$PW"
  rc_is 1 "AC-27: the closing check of the cycle close fails"
  has "pending: a change not committed in the checkout of the repository"
  has "pending: ${later:0:12} is not on the local developer of the repository"
  has "closing check: failed (2 pending)"
  back_to production-pending
  # AC-27, off the chain: a commit an operation left off the remote (the root's developer one commit ahead of the
  # remote): the closing check every operation of the flow ends with (the product's flow_close_check), on that commit,
  # fails naming it.
  later="$(git -C "$LR" commit-tree "HEAD^{tree}" -p HEAD -m "chore: flow lab, a commit left off the remote")"
  git -C "$LR" update-ref refs/heads/developer "$later"
  LASTCMD="flow_close_check <root> developer ${later:0:12} (workspace/scripts/lib/flow-close.sh)"
  OUT="$(cd "$LR" && bash -c '. "$1/workspace/scripts/lib/flow-close.sh" && flow_close_check "$1" developer "$2"' _ "$LR" "$later" 2>&1)"
  RC=$?
  rc_is 1 "AC-27: the closing check fails on a commit off the remote"
  has "pending: ${later:0:12} is not on developer of the remote"
  has "closing check: failed (1 pending)"
  back_to production-pending
  # The cycle close: qa and developer hold exactly the published sections, the later group back under Unreleased.
  log="$LAB/developer-CHANGELOG.md"
  git -C "$RM" show developer:CHANGELOG.md >"$log"
  in_section "the cycle close keeps the later group under Unreleased" "$log" Unreleased "### Lab later (minor)"
  eq "the cycle close: developer holds the published sections" "$(git -C "$RM" show "$sha:CHANGELOG.md" | sed '1,/^## \[0.3.1\]/d')" \
    "$(sed '1,/^## \[0.3.1\]/d' "$log")"
  eq "the cycle close: qa holds the published changelogs" "$(git -C "$RM" show "$sha:CHANGELOG.md")" \
    "$(git -C "$RM" show qa:CHANGELOG.md)"
  rm -f "$log"
  req_is qa main
  req_is developer main
  close_way_down "$TODAY-promote-main"
  close_clone "$PW"
  # AC-35 and AC-19, off the chain: a cycle of the maintenance alone, then one of the product alone.
  cmd_mark production-closed
  vtags="$(git -C "$RM" tag --list 'v[0-9]*' | LC_ALL=C sort)"
  one_cycle "the maintenance alone" vm0.4.0-rc.1 vm0.4.0 "version: no product version: qa holds no product candidate not in production" \
    "proof: the product unchanged since v0.3.1" "proof: the maintenance changed since vm0.3.1"
  eq "AC-35: no product tag" "$vtags" "$(git -C "$RM" tag --list 'v[0-9]*' | LC_ALL=C sort)"
  change "product alone" 1 0 "Lab product:patch"
  one_cycle "the product alone" "v0.3.2-rc.1 vm0.4.1-rc.1" "v0.3.2 vm0.4.1" "version: v0.3.2, the production of v0.3.2-rc.1" \
    "proof: the product changed since v0.3.1" "proof: the maintenance unchanged since vm0.4.0 (only its records and documents" \
    "proof: the documents from main"
  back_to production-closed
}

# A whole cycle off the chain, from developer: promote qa (its tags <rc>), published, then promote main (its tags
# <final>): the production's plan says each <line> and names no suite (AC-5), and its tags and main (with qa, at the
# candidate) go in one push; then the cycle close. AC-35 with the maintenance alone, AC-19 with the product alone.
one_cycle() { # label rc final line...
  local label="$1" rc="$2" final="$3" l refs t
  shift 3
  open_promotion qa
  eq "$label: the candidate" "$rc" "$(git -C "$PC" config --get caw.tag)"
  version_commit "$PC"
  write_order promote qa
  prove
  publish_promotion qa developer qa
  close_clone "$PW"
  open_promotion main
  for l in "$@"; do has "$l"; done
  eq "$label: the production" "$final" "$(git -C "$PC" config --get caw.tag)"
  version_commit "$PC"
  write_order promote main
  prove
  remote_hook record
  publish_promotion main main qa
  refs="refs/heads/main refs/heads/qa"
  for t in $final; do refs="$refs refs/tags/$t"; done
  eq "$label: one push, main, qa and $final" "1: $refs" "$(pushes)"
  remote_hook off
  way_down "$PW" "cycle closed"
  close_way_down "$TODAY-promote-main"
  close_clone "$PW"
}

# A fix clone: open fix-<dest>/<slug>; sets FW, FC.
FW=""
FC=""
open_fix() { # dest slug
  FW="$TODAY-$2"
  FC="$LR/.work/clones/$FW/$CLONE"
  cw open "fix-$1/$2"
  rc_is 0 "open fix-$1/$2"
  eq "the fix enters $1" "$1" "$(git -C "$FC" config --get caw.base)"
  # The migration records of the fix: the entry and the guide skeleton, one commit of them alone, pushed (AC-1).
  has "chore(migration): create $FW"
  eq "open: the records, one commit" "migration/$FW.md migration/index.json" \
    "$(git -C "$FC" show --name-only --format= HEAD | LC_ALL=C sort | tr '\n' ' ' | sed 's/ $//')"
  eq "open: the records pushed" "$(git -C "$FC" rev-parse HEAD)" "$(remote_sha "refs/heads/fix-$1/$2")"
  eq "open: the fix base" "$(git -C "$FC" rev-parse HEAD^)" "$(mig_field "$FC/migration/index.json" "$FW" base)"
  # The owner's /caw-bugfix <dest> that opens the fix: it orders no version, publication or way down (bugfix-flow
  # BR-13).
  write_order bugfix "$1"
}

# The owner's /caw-bugfix --merge <work> (bugfix-flow BR-13, BR-14): under the /caw-bugfix qa|main that opened the fix
# alone, its version is refused with nothing written, naming the order to type; then that order is recorded.
fix_merge_order() {
  cw bugfix "$FW" --version
  rc_is 1 "bugfix --version refused under the /caw-bugfix that opened the fix alone"
  has "/caw-bugfix --merge $FW"
  eq "nothing versioned before the order" "" "$(git -C "$FC" config --get caw.tag || true)"
  write_order bugfix "--merge $FW"
}

# --- The migration records of a fix, as the session keeps them (tests/caw-work.sh migration) ------------------------

# A field of the record of a fix in an index.json (a file, or <ref>: of the lab's remote): status, base, or the
# outcome of a correction on a step (- for none).
mig_field() { # file|ref: work status|base|<id> <step>
  local at="$1" text
  shift
  case "$at" in
    *:) text="$(git -C "$RM" show "${at}migration/index.json" 2>/dev/null)" ;;
    *) text="$(cat "$at" 2>/dev/null)" ;;
  esac
  printf '%s' "$text" | python3 -I -c '
import json, sys
work, *what = sys.argv[1:]
try:
    fix = json.load(sys.stdin)["fixes"][work]
except (ValueError, KeyError):
    print("none")
    sys.exit(0)
if what == ["status"]:
    print(fix["status"])
elif what == ["base"]:
    print(fix["repos"]["claude-cli-agents-workspace"]["base"])
else:
    item = next((c for c in fix["corrections"] if c["id"] == what[0]), None)
    print("none" if item is None else item["outcomes"].get(what[1], {}).get("outcome", "-"))
' "$@"
}
# A commit of the fix clone writing a file (its content given), as the session corrects; prints nothing.
fix_file() { # path text message
  printf '%s\n' "$2" >>"$FC/$1"
  sg "$FC" add -- "$1"
  sg "$FC" commit -q -m "$3"
  rc_is 0 "the fix commits $1"
}
# A correction suggested and recorded, as the session does right after it is committed: suggest must say <situation>;
# a section of the guide first for adapt and already-fixed; then record.
mig_record() { # id situation summary commit...
  local id="$1" situation="$2" summary="$3" commits=() c
  shift 3
  for c in "$@"; do commits+=(--commit "$c"); done
  cw migration "$FW" suggest --key "$CLONE" "${commits[@]}"
  rc_is 0 "migration suggest $id"
  has "suggested: $situation"
  if [ "$situation" != merge ]; then
    printf '\n## %s: %s\n\n- %s\n' "$id" "$summary" "How $id goes to the branch below, by the flow lab." >>"$FC/migration/$FW.md"
  fi
  cw migration "$FW" record --id "$id" --key "$CLONE" --summary "$summary" "${commits[@]}" --situation "$situation"
  rc_is 0 "migration record $id $situation"
  has "chore(migration): record $id $FW"
  eq "the record of $id pushed" "$(git -C "$FC" rev-parse HEAD)" "$(remote_sha "refs/heads/$(git -C "$FC" config --get caw.branch)")"
}
# The outcomes the session records after a step it adapted (a conflict, or a correction to adapt): each correction with
# none on <lower>: merge merged, already-fixed synchronized, adapt adapted (its notes under "### Step <lower>" of its
# section, the last of the guide, in the way-down clone).
mig_outcomes() { # work lower dclone
  local work="$1" lower="$2" d="$3" kind id _key situation outcome rest done=""
  cw migration "$work" corrections --step "$lower"
  rc_is 0 "migration corrections --step $lower"
  local rows="$OUT"
  while IFS=$'\t' read -r kind id _key situation outcome rest; do
    [ "$kind" = correction ] && [ "$outcome" = - ] || continue
    case "$situation" in
      merge) done=merged ;;
      already-fixed) done=synchronized ;;
      *)
        done=adapted
        parity_notes "$lower" >>"$d/migration/$work.md"
        ;;
    esac
    cw migration "$work" outcome --id "$id" --step "$lower" "$done"
    rc_is 0 "migration outcome $id $lower $done"
    has "chore(migration): outcome $id $lower $done $work"
  done <<<"$rows"
}
fix_commit() { # label entries
  printf '%s\n' "$1" >>"$FC/workspace/flow-lab-fix-${FW##*-}.txt"
  if [ "$2" = 1 ]; then
    cl_entry "$FC" workspace/CHANGELOG.md Fixed "Flow lab: $1."
    cl_entry "$FC" CHANGELOG.md Fixed "Flow lab: $1."
  fi
  sg "$FC" add -A
  sg "$FC" commit -q -m "fix: flow lab, $1"
  rc_is 0 "the fix is committed"
}
# A fourth argument "moved": off the chain, <dest> moved after the fix opened (a commit made on the server): the
# publication refused, nothing moved, back to the point (AC-24).
publish_fix() { # dest [point [protected [moved]]]
  local tag sha t tags moved
  version_commit "$FC"
  tag="$(git -C "$FC" config --get caw.tag)"
  read -ra tags <<<"$tag"
  sha="$(git -C "$FC" rev-parse HEAD)"
  eq "the hooks pushed the version commit" "$sha" "$(remote_sha "refs/heads/$(git -C "$FC" config --get caw.branch)")"
  cw bugfix "$FW" v9.9.9
  rc_is 2 "tags other than those --version printed are refused"
  prove_fix "$1" "$sha"
  cmd_mark "${2:-$STEP-publish}"
  if [ "${4:-}" = moved ]; then
    moved="$(server_commit "$1" flow-lab-moved.txt "$1 moved after the fix opened")"
    cw bugfix "$FW" "${tags[@]}"
    rc_is 1 "AC-24: $1 moved after the fix opened: refused"
    has "$1 moved since the fix started"
    unmoved "AC-24: refused" "$1=$moved" "$tag"
    back_to "${2:-$STEP-publish}"
  fi
  [ -z "${3:-}" ] || protected_publish "$1" "bugfix-$1/${tags[0]}" "$sha" "$tag" "${2:-$STEP-publish}" -- bugfix "$FW" "${tags[@]}"
  cw bugfix "$FW" "${tags[@]}"
  rc_is 0 "bugfix publishes $tag"
  PUBLISHED="${PUBLISHED:+$PUBLISHED, }$tag"
  has "published: $1 at"
  eq "$1 on the remote" "$sha" "$(remote_sha "refs/heads/$1")"
  for t in $tag; do eq "$t on the commit" "$sha" "$(remote_sha "refs/tags/$t")"; done
  one_tag_per_series "$tag" ""
  eq "the fix branch left the remote" none "$(remote_sha "refs/heads/$(git -C "$FC" config --get caw.branch)")"
}

# The proof of a fix in its own clone (BR-7): its plan (caw.proof, written by bugfix --version) is the check of a merge
# alone, never a suite nor a whole area proof (its tests are those execute-before-commit.sh names, bugfix --version
# says); the publication refuses with no recorded pass of it; then the plan runs through tests/caw-work.sh run.
prove_fix() { # dest sha
  local plan cmd words before tags
  plan="$(git -C "$FC" config --get caw.proof || true)"
  [ -n "$plan" ] || fail "bugfix --version recorded no plan of the proof"
  note_heavy "the plan of the fix of $1" "$plan"
  if [ "$EXPECT" -eq 1 ] && [ -n "$(named_heavy "$plan")" ]; then
    fail "the plan of the fix of $1 names a suite or a test installation: $plan"
  fi
  case "$plan" in "bash tests/check.sh --merge --base origin/$1" | "bash tests/check.sh --merge --base origin/$1 --i18n-pending")
    ok "the plan of the fix: the check of a merge into $1, alone" ;;
    *) fail "the plan of the fix of $1 is not the check of a merge alone: $plan" ;; esac
  before="$(remote_sha "refs/heads/$1")"
  read -ra tags <<<"$(git -C "$FC" config --get caw.tag)"
  cw bugfix "$FW" "${tags[@]}"
  rc_is 1 "refused with no recorded pass of the plan of the fix"
  has "no recorded passing proof of ${2:0:12}"
  eq "no proof: $1 unchanged" "$before" "$(remote_sha "refs/heads/$1")"
  while IFS= read -r cmd; do
    [ -n "$cmd" ] || continue
    read -ra words <<<"$cmd"
    cw run "$FW" -- "${words[@]}"
    rc_is 0 "the fix proved: $cmd"
    has "recorded for its publication"
  done <<<"${plan//; /$'\n'}"
}

step_fix_qa() {
  local first C base sha dev0 tag tags
  # developer holds a change the fix of qa makes too: its correction is already-fixed there. Its commit holds more (a
  # note), so it is not the same patch as the fix's (the merge lock refuses a commit of developer in a fix).
  C="$(work_clone)" || fail "the work clone of the lab is missing"
  sg "$C" fetch -q origin
  sg "$C" merge -q --no-edit -m "Merge origin/developer into $LAB_BRANCH" refs/remotes/origin/developer
  printf '%s\n' "the shared fix" >"$C/tests/flow-lab-shared.txt"
  printf '%s\n' "developer fixed it first" >"$C/tests/flow-lab-shared-note.txt"
  sg "$C" add -- tests/flow-lab-shared.txt tests/flow-lab-shared-note.txt
  sg "$C" commit -q -m "fix: flow lab, the shared fix"
  rc_is 0 "developer's own fix is committed in the work clone"
  merge_work "the shared fix"
  open_fix qa flow-lab-qa
  fix_commit "the qa fix" 0
  first="$(git -C "$FC" rev-parse HEAD)"
  fix_merge_order
  cw bugfix "$FW" --version
  rc_is 1 "a fix with nothing to release is refused"
  has "no product version for the fix"
  fix_commit "the qa fix, with its entries" 1
  mig_record C-1 merge "The qa fix" "$first" HEAD
  fix_file tests/flow-lab-shared.txt "the shared fix" "fix: flow lab, the shared fix"
  mig_record C-2 already-fixed "The shared fix" HEAD
  fix_file LICENSE "Flow lab: the qa fix." "fix: flow lab, the license"
  mig_record C-3 merge "The license" HEAD
  # The lower side of the fix of main's scenario (migration-parity.sh): qa holds it once this fix is published.
  parity_lower "$FC"
  sg "$FC" add -- "$PARITY_DIR"
  sg "$FC" commit -q -m "$PARITY_LOWER_SUBJECT"
  rc_is 0 "the fix commits the lower side of the scenario of the fix of main"
  mig_record C-4 merge "The lower side" HEAD
  cw bugfix "$FW" --version
  rc_is 0 "bugfix --version of qa"
  has "proof: run in the clone: bash tests/check.sh --merge --base origin/qa --i18n-pending"
  has " origin/qa names, each run by name through bash tests/caw-work.sh run $FW --level 3 -- <test>: a partial run is the proof"
  # bugfix-flow BR-5: the next patch of the version published on qa, the production v0.3.1 (a closed cycle).
  has "version: v0.3.2-rc.1, the product's (v0.3.2-rc.1: a patch of v0.3.1)"
  has "version: vm0.3.2-rc.1, the maintenance's (vm0.3.2-rc.1: a patch of vm0.3.1)"
  hasnt "in no correction"
  has "recorded: $FW published"
  case "$(git -C "$FC" config --get caw.tag)" in *-rc.*) ok "a fix of qa makes candidates" ;; *) fail "a fix of qa made no candidate" ;; esac
  publish_fix qa "" "" moved
  eq "qa: the record published with the fix" published "$(mig_field qa: "$FW" status)"
  # AC-26: the fix published again from its point before the publication: the same commit and tags.
  first="$(remote_published)"
  tag="$(git -C "$FC" config --get caw.tag)"
  read -ra tags <<<"$tag"
  back_to fix-qa-publish
  cw bugfix "$FW" "${tags[@]}"
  rc_is 0 "AC-26: the fix published again from its point"
  eq "AC-26: the same commit and tags" "$first" "$(remote_published)"
  cw bugfix "$FW" "${tags[@]}"
  eq "AC-26: the fix run again once it ended: nothing changed on the remote (exit $RC)" "$first" "$(remote_published)"
  # AC-28: a fix moves no request.
  req_is qa main
  eq "AC-28: the fix of qa touches no request" "" \
    "$(git -C "$RM" diff --name-only "$(mig_field "$FC/migration/index.json" "$FW" base)" qa -- maintainers/requests)"
  base="$(mig_field "$FC/migration/index.json" "$FW" base)"
  sha="$(remote_sha qa)"
  dev0="$(remote_sha developer)"
  way_down "$FW" "fix done"
  git -C "$RM" merge-base --is-ancestor qa developer
  check "developer holds the fix of qa" $?
  only_the_fix "AC-22" developer "$dev0" "$base" "$sha"
  descent_tag down/vm0.3.2-rc.1
  eq "developer: the record done" "done" "$(mig_field developer: "$FW" status)"
  eq "developer: the outcomes of the step" "merged synchronized merged merged" \
    "$(mig_field developer: "$FW" C-1 developer) $(mig_field developer: "$FW" C-2 developer) $(mig_field developer: "$FW" C-3 developer) $(mig_field developer: "$FW" C-4 developer)"
  close_clone "$FW-to-developer"
  close_clone "$FW"
}

# bugfix-flow BR-7: developer holds the descent tag of a fix's way down, annotated.
descent_tag() { # tag
  eq "BR-7: $1 annotated on the remote" tag "$(git -C "$RM" cat-file -t "refs/tags/$1" 2>/dev/null || echo none)"
  git -C "$RM" merge-base --is-ancestor "refs/tags/$1" developer
  check "BR-7: developer holds $1" $?
}

# The fix of main is the scenario the product's suite runs too (AC-13 of bugfix-migration, migration-parity.sh): one
# correction of each situation against qa, which holds the lower side since the fix of qa; the step into qa conflicts
# on the file to adapt, which the session adapts (way_down), recording each outcome; the step into developer merges
# clean. Its records on developer, normalized, are the product's (migration-parity.expected).
step_fix_main() {
  local qafix="$TODAY-flow-lab-qa" n base sha qa0 dev0 vqa vdev
  open_fix main flow-lab-main
  for n in 1 2 3; do
    parity_correction "$FC" "$n"
    if [ "$n" = 1 ]; then
      cl_entry "$FC" workspace/CHANGELOG.md Fixed "Flow lab: the main fix."
      cl_entry "$FC" CHANGELOG.md Fixed "Flow lab: the main fix."
    fi
    sg "$FC" add -A
    sg "$FC" commit -q -m "${PARITY_SUBJECTS[$n]}"
    rc_is 0 "the fix commits C-$n"
    parity_section "$n" >>"$FC/migration/$FW.md"
    cw migration "$FW" suggest --key "$CLONE" --commit HEAD
    rc_is 0 "migration suggest C-$n"
    has "suggested: ${PARITY_SITUATIONS[$n]}"
    cw migration "$FW" record --id "C-$n" --key "$CLONE" --summary "${PARITY_SUMMARIES[$n]}" --commit HEAD \
      --situation "${PARITY_SITUATIONS[$n]}"
    rc_is 0 "migration record C-$n ${PARITY_SITUATIONS[$n]}"
    has "chore(migration): record C-$n $FW"
  done
  fix_merge_order
  cw bugfix "$FW" --version
  rc_is 0 "bugfix --version of main"
  has "proof: run in the clone: bash tests/check.sh --merge --base origin/main"
  has " origin/main names, each run by name through bash tests/caw-work.sh run $FW --level 3 -- <test>: a partial run is the proof"
  # bugfix-flow BR-5: the next patch of main's v0.3.1; qa's candidate v0.3.2-rc.1 never blocks it.
  has "version: v0.3.2, the product's"
  has "version: vm0.3.2, the maintenance's"
  eq "workspace/VERSION" 0.3.2 "$(cat "$FC/workspace/VERSION")"
  hasnt "in no correction"
  has "recorded: $FW published"
  publish_fix main "" protected
  req_is main main
  eq "AC-28: the fix of main touches no request" "" \
    "$(git -C "$RM" diff --name-only "$(mig_field "$FC/migration/index.json" "$FW" base)" main -- maintainers/requests)"
  base="$(mig_field "$FC/migration/index.json" "$FW" base)"
  sha="$(remote_sha main)"
  qa0="$(remote_sha qa)"
  dev0="$(remote_sha developer)"
  vqa="$(versions_of qa)"
  vdev="$(versions_of developer)"
  DOWN_PROBE=developer
  DOWN_PROBED=""
  way_down "$FW" "fix done"
  DOWN_PROBE=""
  if [ -n "$DOWN_PROBED" ]; then ok "AC-24, AC-25: the way-down clone into developer was probed"; else fail "AC-24, AC-25: the way-down clone into developer was never probed"; fi
  git -C "$RM" merge-base --is-ancestor main qa && git -C "$RM" merge-base --is-ancestor qa developer
  check "main in qa in developer" $?
  only_the_fix "AC-23" qa "$qa0" "$base" "$sha"
  only_the_fix "AC-23" developer "$dev0" "$base" "$sha"
  not_back "AC-23: qa" "$vqa" "$(versions_of qa)"
  not_back "AC-23: developer" "$vdev" "$(versions_of developer)"
  # bugfix-flow BR-6: qa held the version the fix took (v0.3.2, its candidate v0.3.2-rc.1): the next patch, a candidate
  # tagged at the merge of the way down; developer (Unreleased on top) no version, its one descent tag (BR-7).
  eq "BR-6: qa's new candidates on the merge of the way down" "$(remote_sha qa) $(remote_sha qa)" \
    "$(remote_sha refs/tags/v0.3.3-rc.1) $(remote_sha refs/tags/vm0.3.3-rc.1)"
  descent_tag down/vm0.3.3-rc.1
  # The records: the steps' outcomes and the status done on developer; on qa, both fixes, merged by the merge driver.
  eq "developer: the record of the fix of main done" "done" "$(mig_field developer: "$FW" status)"
  eq "the step into qa: merged, synchronized, adapted" "merged synchronized adapted" \
    "$(mig_field developer: "$FW" C-1 qa) $(mig_field developer: "$FW" C-2 qa) $(mig_field developer: "$FW" C-3 qa)"
  eq "the step into developer: merged by the flow" "merged merged merged" \
    "$(mig_field developer: "$FW" C-1 developer) $(mig_field developer: "$FW" C-2 developer) $(mig_field developer: "$FW" C-3 developer)"
  eq "AC-13: the records as the product's suite writes them (migration-parity.expected)" "$(cat "$PARITY_EXPECTED")" \
    "$(parity_normal <(git -C "$RM" show developer:migration/index.json) <(git -C "$RM" show "developer:migration/$FW.md") "$FW")"
  eq "developer keeps the record of the fix of qa" "done" "$(mig_field developer: "$qafix" status)"
  eq "qa: the fix of qa's record kept beside the fix of main's" "published published" \
    "$(mig_field qa: "$qafix" status) $(mig_field qa: "$FW" status)"
  [ ! -d "$LR/.work/clones/$FW-to-qa" ] || close_clone "$FW-to-qa"
  [ ! -d "$LR/.work/clones/$FW-to-developer" ] || close_clone "$FW-to-developer"
  close_clone "$FW"
  eq "no branch of a fix or a way down left on the remote" "developer $LAB_BRANCH main qa" \
    "$(git -C "$RM" for-each-ref --format='%(refname:lstrip=2)' refs/heads | LC_ALL=C sort | tr '\n' ' ' | sed 's/ $//')"
}

# --- The step projects: the product's side of the git flow in an installed workspace (BR-7) --------------------------

# The product's aiwp-cmds.sh from the root of the installed workspace, as its session runs it: the workspace's own git
# facade first on PATH (scripts/setup-claude.sh puts it there), then the lab's stand-ins of docker and the secret scan.
# Output in OUT, exit code in RC.
wsc() {
  LASTCMD="(workspace) bash scripts/aiwp-cmds.sh $*"
  OUT="$(cd "$WS" && PATH="$WS/scripts/facade:$LAB/ws-bin:$PATH" bash "$WS/scripts/aiwp-cmds.sh" "$@" 2>&1)"
  RC=$?
  log "\$ $LASTCMD  [exit $RC]" "$OUT"
}
# A command of the session of the installed workspace in one of its folders (git, a script), its facade first on PATH.
# Output in OUT, exit code in RC.
wsx() { # dir command...
  local dir="$1"
  shift
  LASTCMD="(workspace) in ${dir#"$WS"/}: $*"
  OUT="$(cd "$dir" && PATH="$WS/scripts/facade:$LAB/ws-bin:$PATH" "$@" 2>&1)"
  RC=$?
  log "\$ $LASTCMD  [exit $RC]" "$OUT"
}
# The bare remote of a repository of the workspace (its path below projects/, or custom).
wremote() { printf '%s/%s.git\n' "$WR" "${1//\//-}"; }
# A ref of that remote, peeled to its commit, or none.
wsha() { git -C "$(wremote "$1")" rev-parse -q --verify "$2^{commit}" 2>/dev/null || echo none; }
# A file as committed on a ref of that remote.
wshow() { git -C "$(wremote "$1")" show "$2:$3" 2>/dev/null; }
# Every ref of every remote of the workspace with its object, one line each: what "nothing moved" compares.
wall() {
  local r
  for r in "$WR"/*.git; do
    git -C "$r" for-each-ref --format="${r##*/} %(refname) %(objectname)"
  done
}
# The index of custom/ of the workspace (scripts/index.py --root custom), from its root. Output on stdout.
wpix() { (cd "$WS" && python3 -I -B scripts/index.py --root custom "$@" 2>&1); }
# The status of a request in that index.
wstatus() { wpix show "$1" | sed -n 's/^status: //p'; }
# The person's /promote or /bugfix of the session flow-lab in the workspace, recorded by the workspace's own
# UserPromptSubmit hook (scripts/session-title.py) from the prompt, as the person's typing would; a record that did not
# grow fails.
ws_order() { # promote|bugfix qa|main
  local file="$WS/.history/merge-orders/$1/flow-lab" before after
  before="$({ wc -l <"$file"; } 2>/dev/null || echo 0)"
  LASTCMD="(workspace) scripts/session-title.py < /$1 $2"
  OUT="$(printf '{"session_id": "flow-lab", "hook_event_name": "UserPromptSubmit", "prompt": "/%s %s"}' "$1" "$2" |
    (cd "$WS" && python3 -I -B "$WS/scripts/session-title.py" "$WS") 2>&1)"
  RC=$?
  after="$({ wc -l <"$file"; } 2>/dev/null || echo 0)"
  [ "$RC" -eq 0 ] && [ "$after" -gt "$before" ] || fail "the order /$1 $2 was not recorded in the workspace"
}
# Inserts "### <category>" and "- <entry>" at the top of Unreleased of a changelog.
ws_entry() { # file category entry
  python3 -I -c '
import sys
path, category, entry = sys.argv[1:]
with open(path, encoding="utf-8") as f:
    text = f.read()
text = text.replace("## [Unreleased]\n", f"## [Unreleased]\n\n### {category}\n\n- {entry}\n", 1)
with open(path, "w", encoding="utf-8") as f:
    f.write(text)
' "$1" "$2" "$3" || fail "the entry of $1 could not be written"
}
# A repository projects/<path> of the workspace with its bare remote: main, qa and developer at v1.0.0, its CHANGELOG.md
# with the final [1.0.0], its build and unit tests test.sh (they record the repository and the commit they ran on in
# the file FLOW_LAB_TESTS names, and fail when given "fail"), and each <file>=<content> given; the checkout on
# developer, everything pushed. A tiny invented repository, set up as a person's would be before the flow (plain git).
proj_repo() { # path [file=content]...
  local path="$1" p r f
  shift
  p="$WS/projects/$path"
  r="$(wremote "$path")"
  { mkdir -p "$p" "$WR" && git init -q --bare -b main "$r" && git init -q -b main "$p"; } || fail "could not make projects/$path"
  printf '# Changelog\n\n## [Unreleased]\n\n## [1.0.0] - 2026-01-01\n\n### Added\n\n- First release.\n' >"$p/CHANGELOG.md"
  printf '#!/usr/bin/env bash\n# The build and unit tests of %s, an invented repository of the flow lab.\nprintf %s %s "$(git rev-parse HEAD)" >>"${FLOW_LAB_TESTS:?}"\n[ "${1:-}" != fail ]\n' \
    "$path" "'%s %s\n'" "$path" >"$p/test.sh"
  for f in "$@"; do printf '%s\n' "${f#*=}" >"$p/${f%%=*}"; done
  if ! { git -C "$p" add -A && git -C "$p" commit -q -m "feat: first release" && git -C "$p" tag -a -m v1.0.0 v1.0.0 &&
    git -C "$p" branch -q qa && git -C "$p" switch -q -c developer && git -C "$p" remote add origin "$r" &&
    git -C "$p" push -q origin main qa developer v1.0.0 && git -C "$p" fetch -q origin; }; then
    fail "could not set up projects/$path"
  fi
}
# Work merged into developer of a repository of the workspace (another session's merge, plain git): the checkout takes
# developer of the remote, then <file> written, an entry "<category>|<text>" in Unreleased (none: "-"), committed with
# <subject> and pushed. Prints nothing.
proj_work() { # path file entry subject
  local p="$WS/projects/$1"
  { git -C "$p" fetch -q origin && git -C "$p" merge -q --ff-only refs/remotes/origin/developer; } || fail "projects/$1 could not take developer"
  printf '%s\n' "$2" >>"$p/$2"
  [ "$3" = - ] || ws_entry "$p/CHANGELOG.md" "${3%%|*}" "${3#*|}"
  { git -C "$p" add -A && git -C "$p" commit -q -m "$4" && git -C "$p" push -q origin developer; } || fail "the work $2 of projects/$1"
}
# A request of the index of custom/ merged from repositories of projects/ (as /merge leaves it): written in to-do,
# recorded, moved to dev and given its repositories' shas (<repo>=<sha>, separated by commas), committed and pushed.
ws_request() { # name repos
  local name="$1" pair repos=""
  for pair in ${2//,/ }; do repos+="${repos:+,}{\"name\":\"${pair%%=*}\",\"sha\":\"${pair#*=}\"}"; done
  printf '# %s\n\nAn invented request of the flow lab.\n' "$name" >"$WS/custom/requests/to-do/$name.md"
  { wpix add request "$name" "summary=the $name request" && wpix move "$name" dev && wpix set "$name" "repos=[$repos]"; } \
    >>"$LAB/rehearse.log" || fail "the request $name could not be recorded in custom/"
  { git -C "$WS/custom" add -A && git -C "$WS/custom" commit -q -m "docs(requests): $name" && git -C "$WS/custom" push -q origin main; } ||
    fail "the request $name could not be committed in custom/"
}
# The tests the invented repositories ran (FLOW_LAB_TESTS): "<repo> <commit>" lines, sorted.
ran() { if [ -f "$LAB/project-tests.log" ]; then LC_ALL=C sort "$LAB/project-tests.log"; fi; }
# How many times the tests of <repo> ran.
ran_count() { if [ -f "$LAB/project-tests.log" ]; then grep -c "^$1 " "$LAB/project-tests.log"; else echo 0; fi; }
# AC-29 (decisions E-5 and E-6): every remote of the workspace holds only developer, qa and main (no deploy branch),
# and each version tag of <repo> names a fixed commit: annotated, its commit the one <branch> holds.
fixed_tags() { # repo tag branch
  local r b
  eq "AC-29: $2 of $1 on $3 (a fixed commit)" "$(wsha "$1" "$3")" "$(wsha "$1" "refs/tags/$2")"
  eq "AC-29: $2 of $1 annotated" tag "$(git -C "$(wremote "$1")" cat-file -t "refs/tags/$2")"
  for r in "$WR"/*.git; do
    [ "${r##*/}" != custom.git ] || continue
    b="$(git -C "$r" for-each-ref --format='%(refname:lstrip=2)' refs/heads | grep -v -x -e developer -e qa -e main -e 'fix-[a-z0-9-]*/.*' -e 'feat/.*' | tr '\n' ' ')"
    eq "AC-29 (E-6): no deploy branch on ${r##*/}" "" "$b"
  done
}
# The headings of the version sections of a changelog on a ref of a remote, "|" separated.
heads_of() { # repo ref
  wshow "$1" "$2" CHANGELOG.md | grep '^## \[' | sed 's/ - .*//' | tr '\n' '|' | sed 's/|$//'
}

# The installed workspace (BR-7), in the lab: ws/, a copy of the product's workspace/ of the lab root (the code under
# change), its scripts/validate.sh a stand-in that records its call and passes; the stand-ins of docker and the secret
# scan in ws-bin/; custom/ a repository of its own with its remote; and invented projects, each repository with its bare
# remote in ws-remotes/: billing-sdk (a library), acme (a root repository holding acme/billing-api, which depends on
# the library by its package.json, and acme/billing-web) and acme-tools (a plain folder holding acme-tools/billing-cli).
# Then work on developer: billing-api and billing-web with Unreleased entries, billing-cli with none and two transition
# commits of an index (AC-31); the library unchanged.
proj_workspace() {
  local f
  { mkdir -p "$WS" "$WR" "$LAB/ws-bin" &&
    (cd "$LR/workspace" && tar --exclude=./tmp --exclude=./.history --exclude=./.work -cf - .) | tar -xf - -C "$WS"; } ||
    fail "could not lay the workspace out"
  mkdir -p "$WS/tmp" "$WS/projects"
  printf '#!/usr/bin/env bash\n# The flow lab stand-in of scripts/validate.sh: it records its call and passes.\necho "validate $*" >>"%s/ws-validate.log"\necho "PASS every check"\n' \
    "$LAB" >"$WS/scripts/validate.sh"
  printf '#!/usr/bin/env bash\n# The flow lab stand-in of docker in the workspace: nothing reaches a Docker engine.\nexit 0\n' >"$LAB/ws-bin/docker"
  printf '#!/usr/bin/env bash\n# The flow lab stand-in of the secret scan (AIWP_SECRETS_CMD): it records the range and passes.\necho "scan $2" >>"%s/ws-scan.log"\n' \
    "$LAB" >"$LAB/ws-bin/scan"
  chmod 755 "$WS/scripts/validate.sh" "$LAB/ws-bin/docker" "$LAB/ws-bin/scan"
  # custom/: a repository of its own, its index of requests merged by its driver, its remote.
  { mkdir -p "$WS/custom/requests/to-do" && git init -q -b main "$WS/custom" && git init -q --bare -b main "$(wremote custom)"; } ||
    fail "could not make custom/"
  printf '# custom\n\nThe custom layer of the flow lab.\n' >"$WS/custom/README.md"
  printf '/requests/index.json merge=aiwp-index\n' >"$WS/custom/.gitattributes"
  printf '**/.env\n' >"$WS/custom/.gitignore"
  : >"$WS/custom/requests/to-do/.gitkeep"
  if ! { git -C "$WS/custom" add -A && git -C "$WS/custom" commit -q -m "chore: custom" &&
    git -C "$WS/custom" remote add origin "$(wremote custom)" && git -C "$WS/custom" push -q -u origin main; }; then
    fail "could not set up custom/"
  fi
  proj_repo billing-sdk 'package.json={"name": "@acme/billing-sdk", "version": "1.0.0"}'
  proj_repo acme '.gitignore=/billing-api/
/billing-web/' 'README.md=# acme

The invented project of the flow lab.'
  proj_repo acme/billing-api 'package.json={"name": "billing-api", "dependencies": {"@acme/billing-sdk": "^1.0.0"}}' \
    'package-lock.json={"packages": {"node_modules/@acme/billing-sdk": {"version": "1.0.0"}}}' \
    'lock.sh=#!/usr/bin/env bash
# Regenerates the lockfile of an invented repository: its references to candidates made final.
python3 -I -c "import pathlib, re; p = pathlib.Path(\"package-lock.json\"); p.write_text(re.sub(r\"-rc[.][0-9]+\", \"\", p.read_text()))"'
  proj_repo acme/billing-web
  proj_repo acme-tools/billing-cli
  proj_work acme/billing-api login.txt "Added|Login with a one-time code." "feat: login with a one-time code"
  proj_work acme/billing-web cart.txt "Fixed|The cart keeps its items." "fix: the cart keeps its items"
  proj_work acme-tools/billing-cli export.txt - "feat: export the invoices"
  f="$WS/projects/acme-tools/billing-cli"
  { git -C "$f" commit -q --allow-empty -m "chore(requests): start export" &&
    git -C "$f" commit -q --allow-empty -m "chore(archive): archive 1 requests and 0 plans" && git -C "$f" push -q origin developer; } ||
    fail "the transition commits of billing-cli"
  [ ! -e "$WS/projects/acme-tools/.git" ]
  check "acme-tools is a plain folder of repositories" $?
}

# AC-38: the listing of promote qa --plan with no project, twice the same; AC-29: a selected project with pending work
# stops the promotion, naming it, nothing moved.
proj_listing() {
  local first before t f="$WS/projects/acme-tools/billing-cli/export.txt"
  wsc promote qa --plan
  rc_is 0 "AC-38: promote qa --plan with no project"
  has "to promote: 2 project(s)"
  for t in "acme/billing-api" "acme/billing-web" "acme-tools/billing-cli"; do
    printf '%s\n' "$OUT" | grep -q "projects/$t: .*; final v1.0.0, candidate - ("
    check "AC-38: $t listed with its versions" $?
  done
  has "billing-sdk: qa already holds developer"
  first="$OUT"
  wsc promote qa --plan
  eq "AC-38: the same projects twice, the same listing" "$first" "$OUT"
  before="$(wall)"
  printf 'draft\n' >>"$f"
  wsc promote qa --plan acme acme-tools
  rc_is 1 "AC-29: the plan of a selected project with pending work stops"
  has "acme-tools: projects/acme-tools/billing-cli: change not committed"
  ws_order promote qa
  wsc promote qa acme acme-tools --untested acme
  rc_is 1 "AC-29: the promotion of a selected project with pending work stops"
  has "acme-tools: projects/acme-tools/billing-cli: change not committed"
  has "the promotion stops before anything changes"
  eq "AC-29: pending work: nothing moved on any remote" "$before" "$(wall)"
  git -C "$WS/projects/acme-tools/billing-cli" checkout -q -- export.txt || fail "the draft could not be dropped"
}

# The order of the lines of a plan or a report of a promotion: the number of the first line naming each repo
# ("<repo>: " or "<repo> ("), space separated.
report_order() { # repo...
  local r
  for r in "$@"; do
    printf '%s ' "$(printf '%s\n' "$OUT" | awk -v r="$r" 'index($0, r ": ") || index($0, r " (") { print NR; exit }')"
  done
}
# Succeeds when the numbers given (one word, space separated) are all there and increasing.
increasing() { # "n..."
  python3 -I -c 'import sys; n = [int(x) for x in sys.argv[1].split()]; sys.exit(0 if len(n) > 1 and n == sorted(n) and len(set(n)) == len(n) else 1)' "$1"
}

# AC-29, AC-31, AC-39 (qa): the first promotion to qa of acme and acme-tools, the library joined by the graph and
# unchanged. Two requests merged from their repositories wait in dev of the index of custom/.
proj_qa() {
  local sdk0 api0 cli0 api web cli root
  api0="$(wsha acme/billing-api developer)"
  cli0="$(wsha acme-tools/billing-cli developer)"
  ws_request acme-login "acme/billing-api=$api0"
  ws_request acme-export "acme-tools/billing-cli=$cli0"
  sdk0="$(git -C "$(wremote billing-sdk)" for-each-ref --format='%(refname) %(objectname)')"
  wsc promote qa --plan acme acme-tools
  rc_is 0 "AC-29: the plan of acme and acme-tools"
  has "joins: billing-sdk (projects/acme/billing-api -> projects/billing-sdk (package.json: @acme/billing-sdk))"
  has "projects/billing-sdk (joined): reuse v1.0.0"
  has "Unreleased had no entries: 1 entry(ies) from the commit subjects under ### Changed, a patch: 1.0.1"
  increasing "$(report_order projects/billing-sdk projects/acme/billing-api projects/acme)"
  check "AC-29: the graph orders the plan: the library before its dependent, the root repository last" $?
  ws_order promote qa
  wsc promote qa acme acme-tools --test "acme/billing-api=bash test.sh" --test "acme/billing-web=bash test.sh" \
    --test "acme-tools/billing-cli=bash test.sh" --untested acme
  rc_is 0 "AC-29: promote qa acme acme-tools"
  has "promotion done"
  has "closing check: passed"
  api="$(wsha acme/billing-api v1.1.0-rc.1)"
  web="$(wsha acme/billing-web v1.0.1-rc.1)"
  cli="$(wsha acme-tools/billing-cli v1.0.1-rc.1)"
  root="$(wsha acme v1.1.0-rc.1)"
  has "projects/billing-sdk: reused v1.0.0"
  increasing "$(OUT="$(printf '%s\n' "$OUT" | sed -n '/^promotion done/,$p')" report_order projects/billing-sdk projects/acme/billing-api projects/acme)"
  check "AC-29: the graph orders the promotion (its report): the library, its dependent, the root repository last" $?
  eq "AC-29: an unchanged dependency reuses its tag, no branch moved" "$sdk0" \
    "$(git -C "$(wremote billing-sdk)" for-each-ref --format='%(refname) %(objectname)')"
  eq "AC-29: the tests run are the build and unit tests of the difference, each on the commit tagged" \
    "$(printf 'acme-tools/billing-cli %s\nacme/billing-api %s\nacme/billing-web %s' "$cli" "$api" "$web" | LC_ALL=C sort)" "$(ran)"
  fixed_tags acme/billing-api v1.1.0-rc.1 qa
  fixed_tags acme/billing-web v1.0.1-rc.1 qa
  fixed_tags acme-tools/billing-cli v1.0.1-rc.1 qa
  fixed_tags acme v1.1.0-rc.1 qa
  eq "AC-29: each by its own rules: a minor, a patch, a patch from the subjects, the root after its repositories" \
    "1.1.0-rc.1 1.0.1-rc.1 1.0.1-rc.1 1.1.0-rc.1" \
    "$(for r in acme/billing-api acme/billing-web acme-tools/billing-cli acme; do wshow "$r" qa CHANGELOG.md | sed -n 's/^## \[\([0-9][^]]*\)\].*/\1/p' | head -n 1; done | tr '\n' ' ' | sed 's/ $//')"
  # AC-31: an empty Unreleased released from the subjects of the commits, the transitions of an index left out.
  eq "AC-31: the section from the commit subjects" "## [1.0.1-rc.1]|### Changed|- feat: export the invoices" \
    "$(wshow acme-tools/billing-cli qa CHANGELOG.md | grep -E '^(## \[1\.0\.1|### Changed|- feat: )' | sed 's/ - 20.*//' | tr '\n' '|' | sed 's/|$//')"
  eq "AC-31: no entry of a transition commit" 0 "$(wshow acme-tools/billing-cli qa CHANGELOG.md | grep -c 'chore(requests)\|chore(archive)')"
  # AC-39: the root repository gets its project version and its Components table; the plain folder only the versions
  # of its repositories.
  wshow acme qa CHANGELOG.md | grep -qx '| billing-api | 1.1.0-rc.1 | \[changelog\](billing-api/CHANGELOG.md) |'
  check "AC-39: acme: its Components table names billing-api 1.1.0-rc.1" $?
  wshow acme qa CHANGELOG.md | grep -qx '| billing-web | 1.0.1-rc.1 | \[changelog\](billing-web/CHANGELOG.md) |'
  check "AC-39: acme: its Components table names billing-web 1.0.1-rc.1" $?
  hasnt "projects/acme-tools: "
  # AC-39: the requests move to qa by their repositories' shas, in one commit of custom/, pushed.
  eq "AC-39: the requests merged from acme/billing-api and acme-tools/billing-cli in qa" "qa qa" \
    "$(wstatus acme-login) $(wstatus acme-export)"
  eq "AC-39: one commit of custom/ moves them" "chore(requests): promote 2 requests to qa" "$(git -C "$WS/custom" log -1 --format=%s)"
  eq "AC-39: pushed" "$(git -C "$WS/custom" rev-parse HEAD)" "$(wsha custom main)"
}

# The library changes and billing-api takes its candidate (its package.json and lockfile name 1.1.0-rc.1): a second
# promotion of acme to qa, the library joined by the graph and promoted (its first candidate), billing-api renamed in
# place (rc.2), billing-web reused.
proj_candidates() {
  local p="$WS/projects/acme/billing-api"
  proj_work billing-sdk retry.txt "Added|Retries once." "feat: retries once"
  { git -C "$p" fetch -q origin && git -C "$p" merge -q --ff-only refs/remotes/origin/developer; } || fail "billing-api could not take developer"
  printf '{"name": "billing-api", "dependencies": {"@acme/billing-sdk": "1.1.0-rc.1"}}\n' >"$p/package.json"
  printf '{"packages": {"node_modules/@acme/billing-sdk": {"version": "1.1.0-rc.1"}}}\n' >"$p/package-lock.json"
  ws_entry "$p/CHANGELOG.md" Changed "Uses the retries of the library."
  { git -C "$p" add -A && git -C "$p" commit -q -m "feat: use the retries of the library" && git -C "$p" push -q origin developer; } ||
    fail "billing-api could not take the candidate of the library"
  ws_order promote qa
  wsc promote qa acme --test "billing-sdk=bash test.sh" --test "acme/billing-api=bash test.sh" --untested acme
  rc_is 0 "the library's candidate: promote qa acme"
  has "projects/billing-sdk: v1.1.0-rc.1 at $(wsha billing-sdk v1.1.0-rc.1)"
  has "projects/acme/billing-api: v1.1.0-rc.2 at $(wsha acme/billing-api v1.1.0-rc.2)"
  has "already promoted: projects/acme/billing-web: developer and qa at"
}

# AC-36, AC-29, AC-39 (production): the production of acme, the library still a candidate: one suite among several
# fails, every one runs, consolidated, nothing published; green, the library final, billing-api's reference and
# lockfile made final; acme gets its Components table and its production versions table; the request moves to main.
proj_production() {
  local before api sdk web root
  wsc promote main --plan acme
  rc_is 0 "AC-36: the plan of the production of acme"
  has "projects/billing-sdk (joined): promote v1.1.0 from v1.1.0-rc.1"
  has "lockfiles to regenerate (--lock <repo>=<command>): package-lock.json"
  hasnt "acme-tools"
  before="$(wall)"
  rm -f "$FLOW_LAB_TESTS"
  ws_order promote main
  wsc promote main acme --test "billing-sdk=bash test.sh" --test "acme/billing-api=bash test.sh fail" \
    --test "acme/billing-web=bash test.sh" --untested acme --lock "acme/billing-api=bash lock.sh"
  rc_is 1 "AC-36: one suite among several fails: the production stops"
  has "FAILED (exit 1)"
  has "proof: 2 passed, 1 failed, 1 untested"
  has "nothing moved"
  eq "AC-36: the suites of the changed and affected repositories all ran" "acme/billing-api acme/billing-web billing-sdk" \
    "$(ran | cut -d' ' -f1 | LC_ALL=C sort -u | tr '\n' ' ' | sed 's/ $//')"
  eq "AC-36: nothing published while one fails" "$before" "$(wall)"
  wsc promote main acme --test "billing-sdk=bash test.sh" --test "acme/billing-api=bash test.sh" \
    --test "acme/billing-web=bash test.sh" --untested acme --lock "acme/billing-api=bash lock.sh"
  rc_is 0 "AC-36: green, the production of acme"
  has "promotion done"
  has "closing check: passed"
  sdk="$(wsha billing-sdk v1.1.0)"
  api="$(wsha acme/billing-api v1.1.0)"
  web="$(wsha acme/billing-web v1.0.1)"
  root="$(wsha acme v1.1.0)"
  eq "AC-36: the proof ran only on the repositories promoted" "acme/billing-api acme/billing-web billing-sdk" \
    "$(ran | cut -d' ' -f1 | LC_ALL=C sort -u | tr '\n' ' ' | sed 's/ $//')"
  eq "AC-36: the dependency final on its candidate" "$(wsha billing-sdk v1.1.0-rc.1)" "$(git -C "$(wremote billing-sdk)" rev-parse "$sdk^")"
  wshow acme/billing-api main package.json | grep -q '"@acme/billing-sdk": "1.1.0"'
  check "AC-36: the consumer's reference made final" $?
  eq "AC-36: the consumer's lockfile regenerated, no candidate left" 0 "$(wshow acme/billing-api main package-lock.json | grep -c 'rc')"
  fixed_tags billing-sdk v1.1.0 main
  fixed_tags acme/billing-api v1.1.0 main
  fixed_tags acme/billing-web v1.0.1 main
  fixed_tags acme v1.1.0 main
  if [ -n "$root" ] && [ "$root" != none ] && [ -n "$web" ]; then ok "AC-29: every repository of acme final"; else
    fail "AC-29: every repository of acme final"
  fi
  wshow acme main CHANGELOG.md | grep -qx '| billing-api | 1.1.0 | \[changelog\](billing-api/CHANGELOG.md) |'
  check "AC-39: acme: its Components table with the final versions" $?
  # The product dates its production in UTC (flow-production.sh DATE), not by the local day of TODAY.
  wshow acme main README.md | grep -qx "| billing-api | 1.1.0 | $(date -u +%Y-%m-%d) |"
  check "AC-39: acme: its production versions table" $?
  eq "AC-39: the request of billing-api in main, the one of billing-cli still in qa" "main qa" \
    "$(wstatus acme-login) $(wstatus acme-export)"
  eq "AC-39: its move committed and pushed in custom/" "chore(requests): promote 1 requests to main" \
    "$(git -C "$WS/custom" log -1 --format=%s)"
}

# AC-17, AC-15 (the product's join), AC-39 (production of a plain folder): main of billing-cli holds a commit never
# homologated (legacy export, its main moved on the server, later work on developer after it, as the product's own
# scenario has it); the library changes again and is promoted to qa alone;
# then the production of acme and acme-tools: billing-api's proof of the earlier cycle is never reused (with no suite
# named for it the production stops; named, it runs again), an --untested repository never counted passed; billing-cli
# joined by trees, no history rewritten. Then a later qa and main promotion of acme-tools brings the legacy commit whole.
proj_second_cycle() {
  local remote old rc final join api_main before
  remote="$(wremote acme-tools/billing-cli)"
  proj_work acme-tools/billing-cli legacy.txt "Added|Legacy export." "feat: legacy export"
  old="$(wsha acme-tools/billing-cli developer)"
  git -C "$remote" update-ref refs/heads/main "$old" || fail "main of billing-cli could not move on the server"
  proj_work acme-tools/billing-cli later.txt "Added|Later work." "feat: later work"
  rc="$(wsha acme-tools/billing-cli v1.0.1-rc.1)"
  proj_work billing-sdk backoff.txt "Added|Backs off between retries." "feat: back off between retries"
  ws_order promote qa
  wsc promote qa billing-sdk --test "billing-sdk=bash test.sh"
  rc_is 0 "AC-17: the library's next candidate"
  has "projects/billing-sdk: v1.2.0-rc.1 at"
  api_main="$(wsha acme/billing-api main)"
  before="$(wall)"
  rm -f "$FLOW_LAB_TESTS"
  wsc promote main --plan acme acme-tools
  rc_is 0 "AC-17, AC-15: the plan of the second production"
  has "projects/acme/billing-api (selected): reuse v1.1.0"
  has "join, then promote v1.0.1 from v1.0.1-rc.1"
  has "the first production: main holds"
  ws_order promote main
  wsc promote main acme acme-tools --test "billing-sdk=bash test.sh" --untested acme --untested acme-tools/billing-cli
  rc_is 2 "AC-17: the proof of billing-api of the earlier cycle is not reused: with no suite named, the production stops"
  has "for: projects/acme/billing-api; nothing changed"
  has "first production: projects/acme-tools/billing-cli: main ${old:0:12} joined to v1.0.1-rc.1"
  eq "AC-17: it stops before any suite runs" 0 "$(ran_count billing-sdk)"
  eq "AC-17: it stops before anything moves" "$before" "$(wall)"
  wsc promote main acme acme-tools --test "billing-sdk=bash test.sh" --test "acme/billing-api=bash test.sh" --untested acme \
    --untested acme-tools/billing-cli
  rc_is 0 "AC-17, AC-15: the second production"
  has "promotion done"
  eq "AC-17: billing-api's suite ran again in the new cycle" 1 "$(ran_count acme/billing-api)"
  hasnt "reused from run"
  eq "AC-17: billing-api's own tree did not change" "$api_main" "$(wsha acme/billing-api main)"
  printf '%s\n' "$OUT" | grep -q "never counted passed: .*projects/acme-tools/billing-cli"
  check "AC-17: billing-cli, declared with no suite, never counted passed" $?
  # AC-15: the first production of a main holding a commit never homologated (the join made by the run above).
  final="$(wsha acme-tools/billing-cli v1.0.1)"
  join="$(git -C "$remote" rev-parse "$final^")"
  eq "AC-15: the join has the tree of the candidate" "$(git -C "$remote" rev-parse "$rc^{tree}")" "$(git -C "$remote" rev-parse "$join^{tree}")"
  eq "AC-15: main is the candidate plus the version commit" CHANGELOG.md "$(git -C "$remote" diff --name-only "$rc" main)"
  git -C "$remote" merge-base --is-ancestor "$old" main
  check "AC-15: no history rewritten: the old main is in the new one" $?
  ! git -C "$remote" cat-file -e main:legacy.txt 2>/dev/null
  check "AC-15: the commit never homologated left production" $?
  git -C "$remote" cat-file -e developer:legacy.txt
  check "AC-15: it stays on developer" $?
  fixed_tags acme-tools/billing-cli v1.0.1 main
  # AC-39: the plain folder: only the versions of its repositories; its request moves to main.
  hasnt "projects/acme-tools: "
  eq "AC-39: the request of billing-cli in main" main "$(wstatus acme-export)"
  # AC-15: a later promotion brings the commit whole.
  ws_order promote qa
  wsc promote qa acme-tools --test "acme-tools/billing-cli=bash test.sh"
  rc_is 0 "AC-15: the later promotion to qa of acme-tools"
  ws_order promote main
  wsc promote main acme-tools --test "acme-tools/billing-cli=bash test.sh"
  rc_is 0 "AC-15: the later production of acme-tools"
  git -C "$remote" cat-file -e main:legacy.txt && git -C "$remote" cat-file -e main:later.txt
  check "AC-15: the later production brings the commits whole" $?
  eq "AC-15: every file of developer is on main" "" "$(git -C "$remote" diff --name-only main developer -- . ':!CHANGELOG.md')"
}

# The product's gate (scripts/aiwp-gate.sh) from the root of the workspace, as its session runs it. OUT, RC.
wgate() {
  LASTCMD="(workspace) bash scripts/aiwp-gate.sh $*"
  OUT="$(cd "$WS" && PATH="$WS/scripts/facade:$LAB/ws-bin:$PATH" bash "$WS/scripts/aiwp-gate.sh" "$@" 2>&1)"
  RC=$?
  log "\$ $LASTCMD  [exit $RC]" "$OUT"
}
# The newest version section of the changelog of a repo on a ref of its remote.
top_version() { wshow "$1" "$2" CHANGELOG.md | sed -n 's/^## \[\([0-9][^]]*\)\].*/\1/p' | head -n 1; }
# AC-30: what the way down brought to <branch> of a repo since <before> is the fix alone: each commit but a merge is a
# commit of the fix (<base>..<sha>, the old main to the fix's main).
ws_only_the_fix() { # repo branch before base sha
  local r c bad=""
  r="$(wremote "$1")"
  while IFS= read -r c; do
    [ -n "$c" ] || continue
    if git -C "$r" merge-base --is-ancestor "$c" "$5" && ! git -C "$r" merge-base --is-ancestor "$c" "$4"; then continue; fi
    bad="$bad ${c:0:12}"
  done < <(git -C "$r" rev-list --no-merges "$3..refs/heads/$2")
  eq "AC-30: the way down into $2 of $1 carries only the fix" "" "${bad# }"
}
# The session's part of a step of a way down: the gate's two phases on each clone of the work, under the /bugfix.
ws_down_step() { # work
  local c name sha
  for c in "$WS/.work/clones/$1"/*/; do
    [ -d "$c" ] || continue
    name="$(basename "$c")"
    wgate gate "$1/$name" --test true
    rc_is 0 "AC-30: the gate's phase 1 of the way-down clone $1/$name"
    sha="$(git -C "$c" rev-parse HEAD)"
    wgate gate --merge "$1/$name" "$sha"
    rc_is 0 "AC-30: the gate's phase 2 of the way-down clone $1/$name"
  done
}

# AC-30: a fix of main touching the library and billing-api (which depends on it), with work on developer and on qa:
# both start from main, are published in dependency order and go down main -> qa -> developer carrying only the fix,
# with versions that never go back; the fix closes only after its last step.
proj_bugfix() {
  local work="$TODAY-total-cents" r c base_sdk base_api main_sdk main_api dev_sdk before after qa_api qa0 dev0
  proj_work billing-sdk stream.txt "Added|Streams the invoices." "feat: stream the invoices"
  proj_work acme/billing-api mail.txt "Added|Invoices by e-mail." "feat: invoices by e-mail"
  ws_order promote qa
  wsc promote qa acme --test "billing-sdk=bash test.sh" --test "acme/billing-api=bash test.sh" --untested acme
  rc_is 0 "AC-30: work in qa: a candidate of the library and of billing-api"
  proj_work billing-sdk next.txt "Added|Next work." "feat: next work"
  proj_work acme/billing-api next.txt "Added|Next work." "feat: next work"
  dev_sdk="$(wsha billing-sdk developer)"
  qa_api="$(wsha acme/billing-api qa)"
  base_sdk="$(wsha billing-sdk main)"
  base_api="$(wsha acme/billing-api main)"
  before="$(top_version billing-sdk qa) $(top_version billing-sdk developer) $(top_version acme/billing-api qa) $(top_version acme/billing-api developer)"
  for r in billing-sdk acme/billing-api; do
    wsc open "$work" "$r" --branch fix-main/total-cents
    rc_is 0 "AC-30: open fix-main/total-cents of $r"
    c="$WS/.work/clones/$work/${r//\//--}"
    eq "AC-30: the fix branch of $r starts from main" "$(wsha "$r" main)" "$(git -C "$c" rev-parse HEAD)"
    printf 'cents\n' >"$c/cents.txt"
    ws_entry "$c/CHANGELOG.md" Fixed "The total keeps its cents."
    wsx "$c" git add -A
    wsx "$c" git commit -q -m "fix: the total keeps its cents"
    rc_is 0 "AC-30: the fix committed in $r"
    wgate gate "$work/${r//\//--}" --test true
    rc_is 0 "AC-30: the gate's phase 1 of the fix of $r"
    has "bash scripts/aiwp-cmds.sh bugfix publish $work"
  done
  ws_order bugfix main
  wsc bugfix plan "$work"
  rc_is 0 "AC-30: bugfix plan"
  has "projects/billing-sdk: publish v1.2.1 on main"
  has "projects/acme/billing-api: publish v1.1.1 on main"
  # bugfix-flow BR-13, BR-14: the /bugfix main that opened the fix orders no publication, nothing moves; the person's
  # /bugfix --merge <work> does.
  wsc bugfix publish "$work" --untested billing-sdk --untested acme/billing-api
  rc_is 1 "AC-30: bugfix publish refused under the /bugfix main that opened the fix alone"
  has "/bugfix --merge $work"
  eq "AC-30: nothing published before the order" "$base_sdk $base_api" \
    "$(wsha billing-sdk main) $(wsha acme/billing-api main)"
  ws_order bugfix "--merge $work"
  wsc bugfix publish "$work" --untested billing-sdk --untested acme/billing-api
  rc_is 0 "AC-30: bugfix publish"
  increasing "$(printf '%s\n' "$OUT" | grep -n -e '^published: projects/billing-sdk' -e '^published: projects/acme/billing-api' | cut -d: -f1 | tr '\n' ' ')"
  check "AC-30: published in dependency order, the library first" $?
  has "fix not done: 2 way-down step(s) left"
  hasnt "fix done"
  main_sdk="$(wsha billing-sdk v1.2.1)"
  main_api="$(wsha acme/billing-api v1.1.1)"
  eq "AC-30: main of each at its patch" "$main_sdk $main_api" "$(wsha billing-sdk main) $(wsha acme/billing-api main)"
  ws_down_step "$work-to-qa"
  qa0="$(wsha billing-sdk qa) $(wsha acme/billing-api qa)"
  wsc bugfix down "$work"
  rc_is 0 "AC-30: bugfix down after the step into qa"
  has "fix not done"
  hasnt "fix done"
  dev0="$(wsha billing-sdk developer) $(wsha acme/billing-api developer)"
  ws_down_step "$work-to-developer"
  wsc bugfix down "$work"
  rc_is 0 "AC-30: bugfix down after its last step"
  has "closing check: passed"
  has "fix done: fix-main/total-cents"
  for r in billing-sdk acme/billing-api; do
    git -C "$(wremote "$r")" merge-base --is-ancestor main qa && git -C "$(wremote "$r")" merge-base --is-ancestor qa developer
    check "AC-30: $r: main in qa in developer" $?
  done
  ws_only_the_fix billing-sdk qa "$(printf '%s' "$qa0" | cut -d' ' -f1)" "$base_sdk" "$main_sdk"
  ws_only_the_fix acme/billing-api qa "$(printf '%s' "$qa0" | cut -d' ' -f2)" "$base_api" "$main_api"
  ws_only_the_fix billing-sdk developer "$(printf '%s' "$dev0" | cut -d' ' -f1)" "$base_sdk" "$main_sdk"
  ws_only_the_fix acme/billing-api developer "$(printf '%s' "$dev0" | cut -d' ' -f2)" "$base_api" "$main_api"
  ! git -C "$(wremote billing-sdk)" merge-base --is-ancestor "$dev_sdk" qa
  check "AC-30: developer's work did not go down into qa" $?
  git -C "$(wremote acme/billing-api)" merge-base --is-ancestor "$qa_api" qa
  check "AC-30: qa keeps its candidate" $?
  after="$(top_version billing-sdk qa) $(top_version billing-sdk developer) $(top_version acme/billing-api qa) $(top_version acme/billing-api developer)"
  not_back "AC-30" "$before" "$after"
  eq "AC-30: no work branch left on the remotes" "" \
    "$(for r in billing-sdk acme/billing-api; do git -C "$(wremote "$r")" for-each-ref --format='%(refname:lstrip=2)' refs/heads | grep -v -x -e main -e qa -e developer; done)"
}

# AC-34: install.sh of the branch under change installs from the lab's remote (AIWP_REPO_URL), which holds the
# maintenance's tag vm0.9.0 above every product tag: it checks out the newest vX.Y.Z. HOME, the data folder and
# ~/.local/bin are install-home/ of the lab; docker a stand-in with no engine (AIWP_NET_DOCKER), sudo never run; no
# terminal (setsid where there is one) and no workspace folder: only the data folder. Off the chain: the tag and
# install-home/ leave with back to the point projects.
proj_install() {
  local ih="$LAB/install-home" data newest tty=()
  data="$ih/.local/share/claude-cli-agents-workspace"
  newest="$(git -C "$RM" tag -l 'v[0-9]*' | grep -E '^v[0-9]+\.[0-9]+\.[0-9]+$' | sed 's/^v//' | LC_ALL=C sort -t. -k1,1n -k2,2n -k3,3n | tail -n 1)"
  eq "AC-34: the newest product tag of the lab's remote" 0.3.2 "$newest"
  git -C "$RM" tag -a -m vm0.9.0 vm0.9.0 refs/heads/main || fail "the tag vm0.9.0 could not be made on the lab's remote"
  eq "AC-34: the remote holds vm0.9.0, above every vX tag" tag "$(git -C "$RM" cat-file -t refs/tags/vm0.9.0 2>/dev/null)"
  mkdir -p "$ih/bin" || fail "could not make install-home"
  printf '#!/usr/bin/env bash\n# The flow lab stand-in of docker for install.sh: no engine answers.\nexit 1\n' >"$ih/bin/docker"
  chmod 755 "$ih/bin/docker"
  if command -v setsid >/dev/null 2>&1; then tty=(setsid -w); fi
  LASTCMD="(install-home) bash install.sh"
  OUT="$(cd "$ih" && env -u AIWP_WORKSPACE -u XDG_DATA_HOME HOME="$ih" AIWP_REPO_URL="$RM" AIWP_OS=linux \
    AIWP_NET_DOCKER="$ih/bin/docker" AIWP_NET_SUDO=false ${tty[@]+"${tty[@]}"} bash "$SELF/install.sh" </dev/null 2>&1)"
  RC=$?
  log "\$ $LASTCMD  [exit $RC]" "$OUT"
  rc_is 0 "AC-34: install.sh from the lab's remote"
  has "checked out: v0.3.2"
  hasnt "creating the workspace"
  eq "AC-34: the data folder at the newest vX tag, never the vm tag above it" \
    "$(git -C "$RM" rev-parse 'refs/tags/v0.3.2^{commit}')" "$(git -C "$data" rev-parse HEAD 2>/dev/null)"
  eq "AC-34: the ref recorded" ref=v0.3.2 "$(sed -n 1p "$data/.git/aiwp/source" 2>/dev/null)"
  eq "AC-34: aiwp linked inside the lab's home" "$data/workspace/scripts/aiwp.sh" "$(readlink "$ih/.local/bin/aiwp")"
}

# AC-37, AC-33: custom/ of the workspace holds a POC (cache-test, two commits) and a tool (log-viewer, one commit, with
# a change not committed and its .env, which custom/ ignores), and a new POC never committed (new-idea);
# scripts/custom-repos.sh apply makes each a repository of its own, with its history, ignored by custom/, nothing
# lost; a second apply changes nothing. Off the chain (back to projects-ws after it).
proj_custom() {
  local c="$WS/custom" cache tool head f r
  mkdir -p "$c/pocs/cache-test" "$c/tools/log-viewer" "$c/pocs/new-idea" || fail "could not make the POCs and tools"
  printf 'cache\n' >"$c/pocs/cache-test/README.md"
  { git -C "$c" add -A && git -C "$c" commit -q -m "feat(pocs): cache-test"; } || fail "cache-test could not be committed"
  printf 'ttl\n' >"$c/pocs/cache-test/ttl.txt"
  { git -C "$c" add -A && git -C "$c" commit -q -m "feat(pocs): the ttl of cache-test"; } || fail "cache-test could not be committed"
  printf 'viewer\n' >"$c/tools/log-viewer/README.md"
  { git -C "$c" add -A && git -C "$c" commit -q -m "feat(tools): log-viewer" && git -C "$c" push -q origin main; } ||
    fail "log-viewer could not be committed"
  printf 'draft\n' >>"$c/tools/log-viewer/README.md"
  printf 'PORT=8080\n' >"$c/tools/log-viewer/.env"
  printf 'idea\n' >"$c/pocs/new-idea/README.md"
  cache="$(git -C "$c" rev-parse HEAD:pocs/cache-test)"
  tool="$(git -C "$c" rev-parse HEAD:tools/log-viewer)"
  wsx "$WS" bash scripts/custom-repos.sh plan
  rc_is 0 "AC-37: custom-repos.sh plan"
  has "convert pocs/cache-test: 2 commit(s) of its history"
  has "convert tools/log-viewer: 1 commit(s) of its history"
  has "convert pocs/new-idea: never committed, one initial commit"
  wsx "$WS" bash scripts/custom-repos.sh apply
  rc_is 0 "AC-37, AC-33: custom-repos.sh apply"
  for r in pocs/cache-test tools/log-viewer pocs/new-idea; do
    if [ -d "$c/$r/.git" ]; then ok "AC-37, AC-33: $r is a repository of its own"; else
      fail "AC-37, AC-33: $r is a repository of its own"
    fi
    git -C "$c" check-ignore -q "$r/"
    check "AC-37, AC-33: custom/ ignores $r" $?
    eq "AC-37, AC-33: $r on developer, born with the flow" developer "$(git -C "$c/$r" symbolic-ref --short HEAD 2>/dev/null)"
  done
  eq "AC-37, AC-33: custom/ tracks none of them" "" "$(git -C "$c" ls-files pocs tools)"
  eq "AC-37: cache-test keeps its history" "feat(pocs): the ttl of cache-test|feat(pocs): cache-test" \
    "$(git -C "$c/pocs/cache-test" log --format=%s main | tr '\n' '|' | sed 's/|$//')"
  eq "AC-37: cache-test holds the tree custom/ had" "$cache" "$(git -C "$c/pocs/cache-test" rev-parse 'HEAD^{tree}')"
  eq "AC-37: log-viewer holds the tree custom/ had" "$tool" "$(git -C "$c/tools/log-viewer" rev-parse 'HEAD^{tree}')"
  eq "AC-37: log-viewer keeps its change not committed (nothing lost)" " M README.md" "$(git -C "$c/tools/log-viewer" status --porcelain)"
  eq "AC-37: its .env still on disk" PORT=8080 "$(cat "$c/tools/log-viewer/.env" 2>/dev/null)"
  git -C "$c/tools/log-viewer" check-ignore -q .env
  check "AC-37: its .env ignored by the tool, never committed" $?
  eq "AC-33: new-idea, one initial commit of what was on disk" "1 idea" \
    "$(git -C "$c/pocs/new-idea" rev-list --count HEAD) $(git -C "$c/pocs/new-idea" show HEAD:README.md 2>/dev/null)"
  head="$(git -C "$c" rev-parse HEAD; for r in pocs/cache-test tools/log-viewer pocs/new-idea; do git -C "$c/$r" rev-parse HEAD; done)"
  wsx "$WS" bash scripts/custom-repos.sh apply
  rc_is 0 "AC-37: custom-repos.sh apply again"
  eq "AC-37: a second apply changes nothing" "$head" \
    "$(git -C "$c" rev-parse HEAD; for r in pocs/cache-test tools/log-viewer pocs/new-idea; do git -C "$c/$r" rev-parse HEAD; done)"
  for f in pocs/cache-test/README.md pocs/cache-test/ttl.txt pocs/new-idea/README.md; do
    [ -f "$c/$f" ] || fail "AC-37: $f lost"
  done
}

# The adoption's record files of the workspace (.work/merges/.fixes/), each "<name> <content>", one line each.
adopt_records() {
  local f
  for f in "$WS/.work/merges/.fixes"/*; do
    [ -f "$f" ] || continue
    printf '%s %s\n' "${f##*/}" "$(tr '\t' ' ' <"$f")"
  done
}
# AC-32, AC-26 (the adoption): billing-reports has a candidate published in QA (v1.1.0-rc.1 on developer) and a fix
# merged on main outside the flow (v1.0.1); billing-jobs nothing; neither has qa. The plan reads only; an adoption
# interrupted after qa was created (its record cannot be written) runs again and ends where an uninterrupted one does:
# qa made once, recorded and logged once, no tag; qa at the candidate, main and developer not moved; a second adoption
# changes nothing; billing-jobs gets qa at the tip of main. A record naming no target (a state no step matches) stops
# and asks, nothing moved. Off the chain (back to projects-ws after it).
proj_adoption() {
  local p="$WS/projects/billing-reports" r rc main dev refs0 refs1 rec1 fixes="$WS/.work/merges/.fixes" log
  log="$WS/.work/merges/billing-reports/fix-main_adoption.log"
  proj_repo billing-reports
  proj_repo billing-jobs
  for r in billing-reports billing-jobs; do
    { git -C "$(wremote "$r")" branch -q -D qa && git -C "$WS/projects/$r" branch -q -D qa &&
      git -C "$WS/projects/$r" update-ref -d refs/remotes/origin/qa; } || fail "qa of $r could not be taken away"
  done
  proj_work billing-reports summary.txt "Added|Monthly summary." "feat: monthly summary"
  proj_work billing-jobs queue.txt - "feat: a queue of jobs"
  rc="$(wsha billing-reports developer)"
  { git -C "$p" tag -a -m v1.1.0-rc.1 v1.1.0-rc.1 "$rc" && git -C "$p" push -q origin v1.1.0-rc.1 &&
    git -C "$p" switch -q main && printf 'fixed\n' >"$p/fix.txt" &&
    python3 -I -c 'import sys; p = sys.argv[1]; t = open(p, encoding="utf-8").read(); open(p, "w", encoding="utf-8").write(t.replace("## [Unreleased]\n", "## [Unreleased]\n\n## [1.0.1] - 2026-02-01\n\n### Fixed\n\n- The totals round half up.\n", 1))' "$p/CHANGELOG.md" &&
    git -C "$p" add -A && git -C "$p" commit -q -m "fix: the totals round half up" && git -C "$p" tag -a -m v1.0.1 v1.0.1 &&
    git -C "$p" push -q origin main v1.0.1 && git -C "$p" switch -q developer; } || fail "the candidate and the fix of billing-reports"
  main="$(wsha billing-reports main)"
  dev="$(wsha billing-reports developer)"
  cmd_mark projects-adopt
  refs0="$(wall)"
  wsc qa billing-reports
  rc_is 0 "AC-32: the plan of the adoption of billing-reports"
  has "qa: to create at ${rc:0:12}, the newest candidate tag of the open cycle v1.1.0-rc.1"
  eq "AC-32: the plan creates nothing" "$refs0" "$(wall)"
  # AC-26: interrupted after its step 1 (qa created): the record of the way down cannot be written.
  mkdir -p "$fixes" && chmod 555 "$fixes"
  wsc qa billing-reports --create
  chmod 755 "$fixes"
  rc_is 1 "AC-26: the adoption interrupted after qa was created"
  has "created on the remote: qa at ${rc:0:12} (rc v1.1.0-rc.1)"
  eq "AC-26: interrupted: no record written" "" "$(adopt_records)"
  wsc qa billing-reports --create
  rc_is 0 "AC-26: the interrupted adoption run again"
  has "qa: present at ${rc:0:12}: checked, never moved"
  hasnt "created on the remote"
  has "way down pending: recorded as the fix"
  has "adoption done: projects/billing-reports"
  refs1="$(wall)"
  rec1="$(adopt_records)"
  # The same adoption, uninterrupted, from the point before it.
  back_to projects-adopt
  wsc qa billing-reports --create
  rc_is 0 "AC-32: the adoption of billing-reports"
  has "created on the remote: qa at ${rc:0:12} (rc v1.1.0-rc.1)"
  has "closing check: passed"
  eq "AC-26: the interrupted adoption ends where an uninterrupted one does: no branch made twice, no tag" "$refs1" "$(wall)"
  eq "AC-26: the same record" "$rec1" "$(adopt_records)"
  eq "AC-32: qa at the code published in QA (the candidate)" "$rc" "$(wsha billing-reports qa)"
  eq "AC-32: main and developer not moved, no history rewritten" "$main $dev" "$(wsha billing-reports main) $(wsha billing-reports developer)"
  eq "AC-32: no other ref changed" "$refs0" "$(wall | grep -v '^billing-reports.git refs/heads/qa ')"
  eq "AC-32: the way down of main recorded once" 1 "$(adopt_records | grep -c 'projects/billing-reports fix-main/adoption main')"
  # AC-32, AC-26: a second adoption changes nothing.
  wsc qa billing-reports --create
  rc_is 0 "AC-32: the second adoption of billing-reports"
  has "qa: present at ${rc:0:12}: checked, never moved"
  eq "AC-32: a second adoption changes nothing on the remotes" "$refs1" "$(wall)"
  eq "AC-26: recorded once" "$rec1" "$(adopt_records)"
  eq "AC-26: logged once" 1 "$(grep -c 'published' "$log" 2>/dev/null)"
  # AC-32: nothing published in QA: qa at the tip of main.
  main="$(wsha billing-jobs main)"
  wsc qa billing-jobs --create
  rc_is 0 "AC-32: the adoption of billing-jobs"
  has "no code published in QA found: the tip of main"
  has "way down pending: none"
  eq "AC-32: qa of billing-jobs at the tip of main, main not moved" "$main $main" "$(wsha billing-jobs qa) $(wsha billing-jobs main)"
  refs1="$(wall)"
  wsc qa billing-jobs --create
  rc_is 0 "AC-32: the second adoption of billing-jobs"
  eq "AC-32: it changes nothing" "$refs1" "$(wall)"
  # AC-26: a state no step matches: the record of the way down names no target.
  printf 'projects/billing-reports\tfix-main/adoption\tdeploy\n' >"$fixes/$(adopt_records | grep 'billing-reports' | cut -d' ' -f1)"
  wsc qa billing-reports --create
  rc_is 1 "AC-26: a record that matches no step: the adoption stops"
  has "names no target (main or qa): tell the human"
  eq "AC-26: it stops: nothing moved" "$refs1" "$(wall)"
}

# AC-15, the failing case (the owner's decision of 2026-12-14): main of billing-cli holds a commit never homologated
# (legacy export, main moved on the server) and developer sits exactly at that old main, with no later work. The first
# production joins main to the candidate; the cycle close keeps the commit on developer (a close commit, never a
# fast-forward to the join), and a later promotion brings it to main whole. Off the chain (back to
# projects-production after it).
proj_join_alone() {
  local remote old rc final join
  remote="$(wremote acme-tools/billing-cli)"
  proj_work acme-tools/billing-cli legacy.txt "Added|Legacy export." "feat: legacy export"
  old="$(wsha acme-tools/billing-cli developer)"
  git -C "$remote" update-ref refs/heads/main "$old" || fail "main of billing-cli could not move on the server"
  rc="$(wsha acme-tools/billing-cli v1.0.1-rc.1)"
  ws_order promote main
  wsc promote main acme-tools --test "acme-tools/billing-cli=bash test.sh"
  rc_is 0 "AC-15: the first production of billing-cli, developer at the old main, no later work"
  has "first production: projects/acme-tools/billing-cli: main ${old:0:12} joined to v1.0.1-rc.1"
  has "closing check: passed"
  has "developer gets a close commit of v1.0.1 (a join holds its commits without their code)"
  final="$(wsha acme-tools/billing-cli v1.0.1)"
  join="$(git -C "$remote" rev-parse "$final^")"
  eq "AC-15: developer at the old main: the join has the tree of the candidate" "$(git -C "$remote" rev-parse "$rc^{tree}")" \
    "$(git -C "$remote" rev-parse "$join^{tree}")"
  eq "AC-15: developer at the old main: main is the candidate plus the version commit" CHANGELOG.md \
    "$(git -C "$remote" diff --name-only "$rc" main)"
  git -C "$remote" merge-base --is-ancestor "$old" main && git -C "$remote" merge-base --is-ancestor "$old" developer
  check "AC-15: developer at the old main: no history rewritten (the old main in main and in developer)" $?
  ! git -C "$remote" cat-file -e main:legacy.txt 2>/dev/null
  check "AC-15: developer at the old main: the commit never homologated left production" $?
  git -C "$remote" cat-file -e developer:legacy.txt
  check "AC-15: developer at the old main: the cycle close keeps the commit never homologated on developer" $?
  eq "AC-15: developer at the old main: developer keeps the old main's code, the changelog aside" "" \
    "$(git -C "$remote" diff --name-only "$old" developer -- . ':!CHANGELOG.md')"
  git -C "$remote" merge-base --is-ancestor main qa && git -C "$remote" merge-base --is-ancestor qa developer
  check "AC-15: developer at the old main: the cycle closed, main in qa in developer" $?
  ws_order promote qa
  wsc promote qa acme-tools --test "acme-tools/billing-cli=bash test.sh"
  rc_is 0 "AC-15: developer at the old main: the later promotion to qa"
  ws_order promote main
  wsc promote main acme-tools --test "acme-tools/billing-cli=bash test.sh"
  rc_is 0 "AC-15: developer at the old main: the later production"
  git -C "$remote" cat-file -e main:legacy.txt
  check "AC-15: developer at the old main: the later production brings the commit whole" $?
  eq "AC-15: developer at the old main: every file of developer is on main" "" \
    "$(git -C "$remote" diff --name-only main developer -- . ':!CHANGELOG.md')"
}

step_projects() {
  export FLOW_LAB_TESTS="$LAB/project-tests.log" AIWP_SECRETS_CMD="$LAB/ws-bin/scan"
  rm -f "$FLOW_LAB_TESTS"
  proj_install
  back_to projects
  proj_workspace
  cmd_mark projects-ws
  proj_custom
  proj_adoption
  back_to projects-ws
  proj_listing
  proj_qa
  cmd_mark projects-qa
  proj_candidates
  proj_production
  cmd_mark projects-production
  proj_join_alone
  back_to projects-production
  proj_second_cycle
  cmd_mark projects-bugfix
  proj_bugfix
}

cmd_rehearse() {
  local from="" s run=0 t0 t1 calls suites h
  while [ $# -gt 0 ]; do
    case "$1" in
      --from) [ $# -ge 2 ] || die 2 "--from needs a step: ${STEPS[*]}"; from="$2"; shift 2 ;;
      --expect-no-suites) EXPECT=1; shift ;;
      --allow-suites) EXPECT=0; shift ;;
      --verbose) VERBOSE=1; shift ;;
      *) die 2 "unknown option of rehearse: $1" ;;
    esac
  done
  if [ -n "$from" ]; then
    case " ${STEPS[*]} " in *" $from "*) ;; *) die 2 "--from takes a step: ${STEPS[*]}" ;; esac
  fi
  t0="$SECONDS"
  if [ ! -d "$LR/.git" ]; then
    [ -z "$from" ] || die 1 "no lab yet: rehearse without --from opens it"
    cmd_open
  else
    lab_env
    SYNC_IN_BACK=0
    echo "lab: ${LAB#"$MAIN"/}"
    cmd_back "${from:-opened}"
  fi
  sync_code
  log "rehearse ${from:+--from $from }$([ "$EXPECT" -eq 1 ] || echo --allow-suites) at $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  for s in "${STEPS[@]}"; do
    [ "$run" -eq 1 ] || [ -z "$from" ] || [ "$s" = "$from" ] || continue
    run=1
    STEP="$s"
    t1="$SECONDS"
    calls="$(proof_count)"
    suites="$(suite_calls)"
    PUBLISHED=""
    cmd_mark "$s"
    "step_${s//-/_}"
    if [ "$EXPECT" -eq 1 ]; then
      eq "AC-5, AC-6: no suite and no test installation ran in the step $s" "$suites" "$(suite_calls)"
    fi
    echo "step $s: passed ($((SECONDS - t1)) s, $(($(proof_count) - calls)) call(s) of a stub; published ${PUBLISHED:-nothing})"
  done
  STEP=""
  if [ "${#HEAVY[@]}" -eq 0 ]; then
    echo "heavy: none named"
  else
    for h in "${HEAVY[@]}"; do echo "heavy: $h"; done
  fi
  echo "rehearsal: passed, $CHECKS checks in $((SECONDS - t0)) s$([ "$EXPECT" -eq 0 ] || echo ', no suite and no test installation ran')"
}

# --- Main ------------------------------------------------------------------------------------------------------------

[ $# -ge 1 ] || { usage >&2; exit 2; }
COMMAND="$1"
shift
case "$COMMAND" in
  --help | -h | help) usage; exit 0 ;;
  open | mark | back | rehearse | status | close | flow | order) ;;
  *) echo "error: unknown command: $COMMAND" >&2; usage >&2; exit 2 ;;
esac
case "${1:-}" in --help | -h) usage; exit 0 ;; esac
# rehearse with no <work> (the form of tests/proofs.json, run from a work clone): the work of this clone.
if [ "$COMMAND" = rehearse ] && { [ $# -eq 0 ] || [ "${1#--}" != "$1" ]; }; then
  [ -n "$OWN_WORK" ] || die 2 "usage: bash tests/flow-lab.sh rehearse <work> [options] (with no <work>, only inside a work clone .work/clones/<work>/<repo>)"
  set -- "$OWN_WORK" "$@"
fi
[ $# -ge 1 ] || die 2 "usage: bash tests/flow-lab.sh $COMMAND <work> ..."
WORK="$1"
shift
resolve "$WORK"
case "$COMMAND" in
  open)
    [ $# -eq 0 ] || die 2 "usage: open <work>"
    cmd_open
    ;;
  mark)
    [ $# -eq 1 ] || die 2 "usage: mark <work> <point>"
    need_lab
    cmd_mark "$1"
    ;;
  back)
    [ $# -eq 1 ] || die 2 "usage: back <work> <point>"
    need_lab
    cmd_back "$1"
    ;;
  rehearse)
    [ -d "$LR/.git" ] || [ ! -e "$LAB" ] || die 1 "${LAB#"$MAIN"/} is no lab: close it first"
    cmd_rehearse "$@"
    ;;
  status)
    [ $# -eq 0 ] || die 2 "usage: status <work>"
    need_lab
    cmd_status
    ;;
  flow)
    [ "${1:-}" = -- ] && [ $# -ge 2 ] || die 2 "usage: flow <work> -- <args of tests/caw-work.sh>"
    shift
    need_lab
    cw "$@"
    printf '%s\n' "$OUT"
    exit "$RC"
    ;;
  order)
    case "$#:${1:-}:${2:-}" in
      2:promote:qa | 2:promote:main | 2:bugfix:qa | 2:bugfix:main | 2:bugfix:--merge | 3:bugfix:--merge) ;;
      *) die 2 "usage: order <work> promote|bugfix qa|main | order <work> bugfix --merge [<fix work>]" ;;
    esac
    need_lab
    write_order "$1" "${*:2}"
    echo "order: $* (session flow-lab of the lab root)"
    ;;
  close)
    [ $# -eq 0 ] || die 2 "usage: close <work>"
    cmd_close
    ;;
esac
