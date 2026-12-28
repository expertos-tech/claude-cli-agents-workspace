# shellcheck shell=bash disable=SC2154  # root, work_root, clone_dir, requests, request_re, maintenance_repo: globals of tests/caw-work-legacy.sh
# The operations of the git flow developer -> qa -> main in the maintenance (git-flow BR-11, BR-12, BR-24, BR-29):
# promote qa|main (/caw-promote), bugfix (/caw-bugfix) and down (the way down of a fix and the cycle close of a
# production). Kept, run by nothing (the maintenance runs the unified command: tests/caw-work.sh). Sourced by the old
# command, tests/caw-work-legacy.sh, which defines die, flow, fetch_origin, write_hooks, copy_language,
# clone_path, clone_branch, scan_leaving, delete_remote_branch, flow_locks_apply and index_lib. Every decision comes
# from the product (workspace/scripts/git-flow.py, flow-version.py) and every move from its libraries
# (workspace/scripts/lib/:
# the lock and log, the tag check and object, the atomic push, the merge lock, the closing check, the owner's order, the
# pull request of a protected qa or main),
# with this repository as the one source repository: the root. A move happens only in this file, from the root, under
# the owner's /caw-promote or /caw-bugfix --merge of the session (the order the UserPromptSubmit hook
# tests/caw-order.py records; a /caw-bugfix qa or main only opens and works a fix), after the company-terms scan of
# what leaves; never forced, never a moved tag. A promotion moves its requests
# (dev -> qa, qa -> main) in its version commit, never in a commit of their own (index-json part 4, BR-5).

FLOW_LIBS_LOADED=0
# The owner keeps the company terms of what a publication sends (--accept-terms of promote, bugfix and down; flow_scan)
# and the command to run again after a warning, set by each command.
FLOW_ACCEPT_TERMS=0
FLOW_COMMAND=""

# Loads the product's libraries of the flow, once. They take the folder of git-flow.py from the caller, never from
# where they are: FLOW_SCRIPTS, this repository's workspace/scripts (a restored old command keeps running on them).
flow_libs() {
  local lib
  [ "$FLOW_LIBS_LOADED" -eq 0 ] || return 0
  export FLOW_SCRIPTS="$root/workspace/scripts"
  for lib in flow-merge.sh flow-lock.sh flow-tag.sh flow-commit.sh flow-close.sh flow-order.sh flow-pr.sh; do
    [ -r "$root/workspace/scripts/lib/$lib" ] || die 1 "workspace/scripts/lib/$lib not found"
    # shellcheck source=/dev/null
    . "$root/workspace/scripts/lib/$lib"
  done
  FLOW_LIBS_LOADED=1
  trap 'flow_unlock' EXIT
}

# Runs the product's version engine (python3 -I workspace/scripts/flow-version.py --help).
flow_version() {
  python3 -I "$root/workspace/scripts/flow-version.py" "$@"
}

# The shared helpers of the maintenance (tests/lib/caw_common.py --help): <command> [<args>...].
flow_common() {
  python3 -I -B "$root/tests/lib/caw_common.py" "$@"
}

# Prints the root that keeps the owner's orders: the main root when this repository is a work clone of it (a session
# started in a clone), else this root (tests/caw-order.py writes there); the one rule of tests/lib/caw_common.py.
order_root() {
  flow_common main-root "$root"
}

# The owner's order, in a session only (outside it, nothing to check: BR-6): the product's flow_order_require on the
# orders of order_root, its words those of the maintenance (/caw-promote, /caw-bugfix; tests/lib/caw_common.py
# product-commands, the rule of the root guard's reasons too): <kind> <target> [<work>], merge <work> for the
# publication, the way down and the close of a fix (/caw-bugfix --merge, of that work when it names one; bugfix-flow
# BR-13, BR-14). Sets FLOW_ORDER_FILE.
flow_require_order() {
  local kind="$1" target="$2" work="${3:-}" out orders
  FLOW_ORDER_FILE=""
  flow_locks_apply || return 0
  orders="$(order_root)" || die 1 "the root of the owner's orders cannot be told (tests/lib/caw_common.py, above); nothing moved"
  out="$( (flow_order_require "$orders" "$kind" "$target" "$work" && printf 'FILE=%s\n' "$FLOW_ORDER_FILE") 2>&1)" || {
    printf '%s\n' "$out" | flow_common product-commands >&2
    exit 1
  }
  FLOW_ORDER_FILE="$(printf '%s\n' "$out" | sed -n 's/^FILE=//p' | tail -n 1)"
}

# Makes a clone of this repository for the flow under .work/clones/<work>/, its hooks set at the clone, its origin the
# root's, with the remote's branches and tags only. Prints nothing; dies, leaving nothing, when it cannot.
flow_clone() {
  local work="$1" clone="$work_root/$1/$clone_dir" url c
  url="$(git -C "$root" remote get-url origin 2>/dev/null)" || die 1 "this repository has no origin remote"
  mkdir -p "$work_root/$work"
  if ! git clone -q --local -c "core.hooksPath=$clone/.git/hooks" "$root" "$clone"; then
    rm -rf "${clone:?}"
    rmdir "$work_root/$work" 2>/dev/null || true
    die 1 "could not clone this repository"
  fi
  git -C "$clone" remote set-url origin "$url"
  git -C "$clone" for-each-ref --format='%(refname)' refs/remotes/origin refs/tags | while IFS= read -r c; do
    git -C "$clone" update-ref -d "$c"
  done
  if ! { fetch_origin "$clone" && with_timeout 120 git -C "$clone" fetch -q --tags origin 2>/dev/null; }; then
    rm -rf "${clone:?}"
    rmdir "$work_root/$work" 2>/dev/null || true
    die 1 "could not fetch origin ($url)"
  fi
}

# Leaves a flow clone that could not be prepared: removes it and dies with the reason.
flow_abandon() {
  rm -rf "${1:?}"
  rmdir "$(dirname "$1")" 2>/dev/null || true
  die 1 "$2; nothing was created"
}

# Writes the text a version transformation prints over a file of the clone: <clone> <file> <args of flow-version.py>.
# Returns 1, with the reason on stderr and the file unchanged, when the transformation refuses.
flow_rewrite() {
  local clone="$1" file="$2" out
  shift 2
  out="$(mktemp)"
  if ! flow_version "$@" "$clone/$file" >"$out" 2>"$out.err"; then
    cat "$out.err" >&2
    rm -f "$out" "$out.err"
    return 1
  fi
  rm -f "$out.err"
  cat "$out" >"$clone/$file"
  rm -f "$out"
}

# The two tag series of this repository (git-flow part 2, BR-10): the product's vX.Y.Z (candidates vX.Y.Z-rc.N) and
# the maintenance's vmX.Y.Z (vmX.Y.Z-rc.N), each with its own counter; the installer reads only vX.Y.Z. A publication
# with a product change makes both tags, in one atomic push; one without, only the maintenance's (BR-11).
PRODUCT_SERIES=v
MAINTENANCE_SERIES=vm
# The product: a change there is a product change (its changelog, workspace/VERSION, a tag vX.Y.Z).
PRODUCT_PATHS=(workspace install.sh)
# The maintenance's own files: everything else but its records and documents (the root CHANGELOG.md, which records
# every publication of the product, maintainers/, the translations of i18n/, the root docs/ and README.md). Said in
# the plan of a promotion, for the owner; it changes no command (maintenance-speed part 1, BR-7).
MAINTENANCE_PATHS=(. ':(exclude)workspace' ':(exclude)install.sh' ':(exclude)CHANGELOG.md' ':(exclude)maintainers'
  ':(exclude)i18n' ':(exclude)docs' ':(exclude)README.md')

# The newest tag of a series that a ref holds: series_tag <repo> <ref> <v|vm> rc|final; nothing when none.
series_tag() {
  local repo="$1" ref="$2" series="$3" kind="$4"
  if [ "$kind" = rc ]; then
    git -C "$repo" tag --merged "$ref" --list "${series}[0-9]*-rc.*" --sort=-v:refname | head -n 1
  else
    git -C "$repo" tag --merged "$ref" --list "${series}[0-9]*" --sort=-v:refname | { grep -v -- '-rc' || true; } | head -n 1
  fi
}

# The number of commits of <from>..<to> (no <from>: every commit of <to>) that touch the paths given.
changed_count() {
  local repo="$1" from="$2" to="$3"
  shift 3
  git -C "$repo" rev-list --count ${from:+"^$from"} "$to" -- "$@"
}

# BR-12 of git-flow part 2: a promotion follows the owner's order, the maintenance alone too, when nothing is pending
# at the root: no file left uncommitted there, no commit of developer the remote lacks. Dies naming what is pending.
root_pending_refuse() {
  local why=""
  [ -z "$(git -C "$root" status --porcelain 2>/dev/null)" ] || why="files not committed at the root"
  if git -C "$root" rev-parse -q --verify refs/heads/developer >/dev/null &&
    git -C "$root" rev-parse -q --verify refs/remotes/origin/developer >/dev/null &&
    [ "$(git -C "$root" rev-list --count refs/remotes/origin/developer..refs/heads/developer)" != 0 ]; then
    why="${why:+$why; }developer at the root holds commits origin/developer lacks"
  fi
  [ -z "$why" ] || die 1 "pending at the root: $why; settle it first (commit it through /caw-merge, or put it away); nothing was created"
}

# Prints the plan of the proof of a promotion (maintenance-speed part 1, BR-7): the deterministic validations of what
# it promotes, never a suite or a test installation, since each area was proven by the request that changed it
# (tests/proofs.json). qa: bash tests/check.sh --validations --base origin/qa --i18n-pending (the translations are
# brought up to date in the promotion, reported as pending until the production); main: strict, --validations --base
# <last final tag of main> (the maintenance's, else the product's, else origin/main), with no --i18n-pending, then the
# document proof at the publication. Says first what changed of each project, for the owner: it changes no command.
# The command is recorded in the clone (git config caw.proof, commands separated by "; ") for proof_run and
# proof_missing. proof_plan <clone> qa|main <start> <product base> <maintenance base>; a base is a ref, or "".
proof_plan() {
  local clone="$1" target="$2" start="$3" pbase="$4" mbase="$5" n since cmd
  n="$(changed_count "$clone" "$pbase" "$start" "${PRODUCT_PATHS[@]}")"
  since="since ${pbase:-the first commit}"
  [ "$target" = main ] || since="since qa"
  if [ "$n" -gt 0 ]; then
    echo "proof: the product changed $since ($n commit(s) in workspace/, install.sh)"
  else
    echo "proof: the product unchanged $since"
  fi
  n="$(changed_count "$clone" "$mbase" "$start" "${MAINTENANCE_PATHS[@]}")"
  since="since ${mbase:-the first commit}"
  [ "$target" = main ] || since="since qa"
  if [ "$n" -gt 0 ]; then
    echo "proof: the maintenance changed $since ($n commit(s) outside workspace/, install.sh and its records and documents)"
  else
    echo "proof: the maintenance unchanged $since (only its records and documents: CHANGELOG.md, maintainers/, i18n/, docs/, README.md)"
  fi
  if [ "$target" = qa ]; then
    cmd="bash tests/check.sh --validations --base origin/qa --i18n-pending"
  else
    cmd="bash tests/check.sh --validations --base ${mbase:-${pbase:-origin/main}}"
  fi
  git -C "$clone" config caw.proof "$cmd"
  echo "proof: no suite and no test installation: each area was proven by the request that changed it (tests/proofs.json); the validations of what it promotes"
  echo "proof: run in the clone: $cmd"
  echo "proof: each through bash tests/caw-work.sh run $(basename "$(dirname "$clone")") -- <command>, on the version commit with nothing uncommitted: it records the pass of that commit; the publication refuses without it"
  [ "$target" = qa ] ||
    echo "proof: the documents from main $(git -C "$clone" rev-parse --short=12 refs/remotes/origin/main), the root CHANGELOG.md among them: the publication proves them (workspace/scripts/flow-docs.py check)"
}

# The plan of the proof of a fix of <qa|main> (maintenance-speed part 1, BR-7): the check of a merge in its own clone,
# the validations of the difference (bash tests/check.sh --help, --merge: a fix branch gets no check of the area
# proofs, as a work branch), strict for main. Its tests are those workspace/scripts/execute-before-commit.sh names
# with the base origin/<qa|main>, run by name through the record (fix_tests): a partial run is the proof.
fix_plan() { # dest
  if [ "$1" = qa ]; then
    echo "bash tests/check.sh --merge --base origin/qa --i18n-pending"
  else
    echo "bash tests/check.sh --merge --base origin/main"
  fi
}

# Prints the "proof:" line that names the tests of a fix or of a way down: those
# workspace/scripts/execute-before-commit.sh names for <clone> on <branch> with the base <base>, each run by name
# through the record at <level> (3, the gate of a fix into qa or main; 1, a step of its way down), never a whole suite
# or a whole area proof because the change touches the area.
fix_tests() { # clone, branch, base, level
  echo "proof: its tests are those bash workspace/scripts/execute-before-commit.sh $1 $2 $3 names, each run by name through bash tests/caw-work.sh run $(basename "$(dirname "$1")") --level $4 -- <test>: a partial run is the proof"
}

# The files a way-down clone adapted: those where HEAD differs from what git merges by itself of <lower> and <up>
# (git merge-tree --write-tree; a conflicted file holds its markers there, so it differs), but the migration records
# (migration/: the outcomes and the status a step writes are records, never code). One per line; nothing for a clean
# merge. Fails when git cannot make that merge (git older than 2.38).
down_adapted() { # clone, lower ref, upper sha
  local tree
  tree="$(git -C "$1" merge-tree --write-tree --no-messages "$2" "$3" 2>/dev/null | head -n 1)" || true
  if [ -z "$tree" ] || ! git -C "$1" cat-file -e "$tree^{tree}" 2>/dev/null; then return 1; fi
  git -C "$1" diff --name-only "$tree" HEAD -- . ":(exclude)$CAW_MIGRATION_DIR"
}

# The plan of the proof of an adapted step of the cycle close of a production into <lower> (maintenance-speed part 1,
# BR-7; /caw-promote main, unchanged by bugfix-flow step1): the validations of the
# difference, then the proofs of the areas of tests/proofs.json the adapted <files> fall in (python3 -I -B
# tests/proofs.py areas; a file in no area is named by the validations' proof-map). A proof's command is its words
# joined by a space, as run compares it. Prints the commands separated by "; ", or fails, with the reason on stderr,
# when the areas cannot be read.
down_plan_areas() { # clone, lower, files (one per line)
  local clone="$1" lower="$2" files="$3" f proofs list=()
  while IFS= read -r f; do
    [ -z "$f" ] || list+=("$f")
  done <<<"$files"
  proofs="$(python3 -I -B "$root/tests/proofs.py" --root "$clone" list --json | python3 -I -c '
import json, subprocess, sys
data = json.load(sys.stdin)
out = subprocess.run([sys.executable, "-I", "-B", sys.argv[1], "--root", sys.argv[2], "areas", *sys.argv[3:]],
                     capture_output=True, text=True)
names = set()
for line in out.stdout.splitlines():
    names.update(n.strip() for n in line.rpartition(": ")[2].split(","))
seen = []
for area in data["areas"]:
    if area["name"] in names:
        for proof in area["proofs"]:
            command = " ".join(proof["command"])
            if command not in seen:
                seen.append(command)
print("; ".join(seen))
' "$root/tests/proofs.py" "$clone" ${list[@]+"${list[@]}"})" || {
    echo "the areas of tests/proofs.json could not be read in the way-down clone" >&2
    return 1
  }
  printf 'bash tests/check.sh --validations --base origin/%s --i18n-pending%s\n' "$lower" "${proofs:+; $proofs}"
}

# The plan of the proof of an adapted way down of a fix into <lower> (maintenance-speed part 1, BR-7): the validations of the
# difference alone; its tests are those workspace/scripts/execute-before-commit.sh names for the way-down clone with
# the base origin/<lower> (fix_tests), never the whole proofs of the areas the adapted files fall in.
down_plan() { # lower
  printf 'bash tests/check.sh --validations --base origin/%s --i18n-pending\n' "$1"
}

# Refuses, with nothing moved, a publication of <sha> from <clone> with a command of its plan (caw.proof) not passed on
# <sha>: names each run to make (bash tests/caw-work.sh run <work> -- <command>).
proof_require() { # clone, work, sha, what moves
  local missing
  proof_ledger "$1"
  missing="$(proof_missing "$1" "$3")"
  [ -z "$missing" ] && return 0
  printf '%s\n' "$missing" | sed "s#^#  bash tests/caw-work.sh run $2 -- #" >&2
  die 1 "no recorded passing proof of ${3:0:12} for the command(s) of its plan above: run each, then this again; nothing moved${4:+ on $4}"
}

# The record of the proof of a promotion: the product's check ledger (workspace/scripts/check-ledger.sh), the one of
# the clone (its git-ignored .history/check-ledger), one key per commit judged and command of the plan (caw.proof).
# proof_ledger <clone> loads it for that clone; proof_key <sha> <command> prints a key.
proof_ledger() { # clone
  [ -r "$root/workspace/scripts/check-ledger.sh" ] || die 1 "workspace/scripts/check-ledger.sh not found"
  # shellcheck source=/dev/null
  . "$root/workspace/scripts/check-ledger.sh"
  # shellcheck disable=SC2034  # read by ledger_dir of check-ledger.sh
  LEDGER_ROOT="$1"
}
proof_key() { # sha, command
  printf 'caw-proof\n%s\n%s\n' "$1" "$2" | ledger_hash
}

# Succeeds when <command> is one of the plan of the proof (caw.proof) of a clone of the flow: a promotion clone
# (promote --open), a fix clone (bugfix --version) or a way-down clone whose adaptation down planned. Only this file
# writes caw.proof.
proof_due() { # clone, command
  local plan cmd
  plan="$(git -C "$1" config --get caw.proof 2>/dev/null)" || return 1
  [ -n "$plan" ] || return 1
  while IFS= read -r cmd; do
    [ "$cmd" != "$2" ] || return 0
  done <<<"${plan//; /$'\n'}"
  return 1
}

# Runs a command of the proof of a clone of the flow (from run, in the clone) and, when it passes on HEAD with nothing
# uncommitted before and after and HEAD unchanged, records the pass of HEAD in the ledger. Returns its exit code.
proof_run() { # clone, command...
  local clone="$1" sha clean=0 rc=0
  shift
  sha="$(git -C "$clone" rev-parse HEAD)"
  [ -n "$(git -C "$clone" status --porcelain)" ] || clean=1
  "$@" || rc=$?
  if [ "$rc" != 0 ]; then
    echo "proof: $*: failed (exit $rc) on ${sha:0:12}; nothing recorded"
    # A finding of a promotion (git-flow part 2, AC-5): its route, the product's "What a promotion finds".
    case "$(git -C "$clone" config --get caw.flow 2>/dev/null)" in
      promote-qa) echo "proof: a finding of the promotion: nothing moves on qa and nothing is tagged; fix it by a fix/<slug> clone from developer and /caw-merge, then /caw-promote qa again" ;;
      promote-main) echo "proof: a finding of the production: nothing moves on main and nothing is tagged; fix it by /caw-bugfix qa (a new candidate of qa), then /caw-promote main again, on that candidate" ;;
    esac
  elif [ "$clean" = 1 ] && [ -z "$(git -C "$clone" status --porcelain)" ] && [ "$(git -C "$clone" rev-parse HEAD)" = "$sha" ]; then
    proof_ledger "$clone"
    ledger_record "$(proof_key "$sha" "$*")"
    echo "proof: $*: passed on ${sha:0:12}, recorded for its publication"
  else
    echo "proof: $*: passed, but not on ${sha:0:12} alone (files not committed, or HEAD moved): nothing recorded; commit, then run it again"
  fi
  return "$rc"
}

# Prints each command of the plan of the proof of a clone of the flow (caw.proof) with no pass of <sha> recorded in the
# ledger proof_ledger loaded (an unreadable ledger: every command).
proof_missing() { # clone, sha
  local plan cmd
  plan="$(git -C "$1" config --get caw.proof 2>/dev/null)" || return 0
  [ -n "$plan" ] || return 0
  while IFS= read -r cmd; do
    ledger_hit "$(proof_key "$2" "$cmd")" || printf '%s\n' "$cmd"
  done <<<"${plan//; /$'\n'}"
}

# The lines a promotion or a fix writes under "### Product" of the root CHANGELOG.md for the publication of product
# <tag> (BR-11 of git-flow part 2): in qa (a candidate) or released (a final).
product_entry() {
  case "$1" in
    *-rc.*) echo "Product $1 published in qa: see [workspace/CHANGELOG.md](workspace/CHANGELOG.md)." ;;
    *) echo "Product $1 released: see [workspace/CHANGELOG.md](workspace/CHANGELOG.md)." ;;
  esac
}

# The next candidate tag of a series from a changelog of the clone (flow-version.py next --prefix): next_candidate
# <clone> <v|vm> <changelog file|->; prints the tag, or the reason on stderr and fails.
next_candidate() {
  local clone="$1" series="$2" file="$3" out
  out="$(flow_version next --prefix "$series" --repo "$clone" --changelog "$file" 2>&1)" || {
    printf '%s\n' "${out%%$'\n'*}" >&2
    return 1
  }
  printf '%s\n' "$out" | awk '$1 == "candidate" { print $2; exit }'
}

# The versions the groups of an Unreleased in group form get (flow-version.py next --json, its "groups"), newest
# first, one "<X.Y.Z> <title>" per line: next_groups <clone> <v|vm> <changelog file|->. Nothing for a category form,
# or when next refuses (next_candidate says why).
next_groups() {
  { flow_version next --json --prefix "$2" --repo "$1" --changelog "$3" 2>/dev/null || true; } |
    python3 -I -c '
import json, sys
try:
    data = json.load(sys.stdin)
except ValueError:
    data = {}
for group in data.get("groups", []):
    print(group["version"], group["title"])
'
}

# How a changelog was released, for a "version:" line: "released as <n> versions, <lowest> to <highest>" for groups
# (next_groups), else "released as [<label>]". released_as <groups> <label>.
released_as() {
  local n
  n="$(printf '%s\n' "$1" | awk 'NF { n++ } END { print n + 0 }')"
  if [ "$n" -gt 1 ]; then
    echo "released as $n versions, $(printf '%s\n' "$1" | awk 'NF { v = $1 } END { print v }') to ${1%% *}"
  else
    echo "released as [$2]"
  fi
}

# The X.Y.Z of a tag of a series: release_version <tag> <v|vm>.
release_version() {
  local v="${1#"$2"}"
  printf '%s\n' "${v%-rc.*}"
}

# The X.Y.Z of each candidate section of a changelog (flow-version.py parse --json), one per line: the versions the
# cycle in qa already published. candidate_versions <changelog file|->.
candidate_versions() {
  { flow_version parse --json "$1" 2>/dev/null || true; } | python3 -I -c '
import json, sys
try:
    sections = json.load(sys.stdin)
except ValueError:
    sections = []
for section in sections:
    if section.get("kind") == "candidate" and section.get("version"):
        print(section["version"])
'
}

# BR-10 of changelog-version-groups: each file workspace/migrations/X.Y.Z.md added since the last final product tag
# <start> holds (none: since the first commit) is named for a version this publication gives a group of the product's
# changelog. <versions>: the "<X.Y.Z> <title>" lines of next_groups, or the candidate's X.Y.Z alone (a category form).
# Prints, one per line, each file named for another version; nothing when they hold.
migration_problems() { # clone, start, versions
  local clone="$1" start="$2" versions="$3" last from f v
  last="$(series_tag "$clone" "$start" "$PRODUCT_SERIES" final)"
  from="${last:-$(git -C "$clone" hash-object -t tree /dev/null)}"
  git -C "$clone" -c core.quotePath=false diff --name-only --no-renames --diff-filter=A "$from" "$start" -- \
    workspace/migrations/ | while IFS= read -r f; do
    v="${f##*/}"
    v="${v%.md}"
    [[ "$v" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || continue
    printf '%s\n' "$versions" | awk -v v="$v" '$1 == v { found = 1 } END { exit !found }' || printf '%s\n' "$f"
  done
}

# The root CHANGELOG.md of a clone without the records product_entry writes: the maintenance's own entries.
own_entries() {
  local record='^- Product v[0-9]+\.[0-9]+\.[0-9]+(-rc\.[0-9]+)? (published in qa|released): '
  grep -Ev "${record}see \[workspace/CHANGELOG\.md\]" "$1/CHANGELOG.md"
}

# The maintenance's next candidate from its own entries: a record of a publication of the product (product_entry), the
# one about to be written or one of the cycle in QA, is no change of the maintenance and never raises its version (as
# ### Product it would count as a minor). With no entry of its own under Unreleased, the record of <ptag> is what it
# releases, counted under <category>: Fixed in a fix (a patch, or the next rc of the cycle in QA), Product in a
# promotion. maintenance_candidate <clone> <ptag|""> <category>: prints the tag, or the reason and fails.
maintenance_candidate() {
  local clone="$1" ptag="$2" category="$3" out
  if out="$(own_entries "$clone" | next_candidate "$clone" "$MAINTENANCE_SERIES" - 2>&1)"; then
    printf '%s\n' "$out"
    return 0
  fi
  [ -n "$ptag" ] || { printf '%s\n' "$out"; return 1; }
  own_entries "$clone" | flow_version entry --category "$category" --text "$(product_entry "$ptag")" - 2>/dev/null |
    next_candidate "$clone" "$MAINTENANCE_SERIES" - 2>&1
}

# The labels (comma separated) of the candidates of a series the release of <tag> on <start> replaces (flow-version.py
# replaced: below its X.Y.Z, held by <start> and by no final tag; a fix of main took their version, or the cycle moved
# above it); nothing for none.
# Fails, the reason on stderr, when the product refuses.
replaced_candidates() { # clone, start, tag, series
  flow_version replaced --repo "$1" --rev "$2" --version "$(release_version "$3" "$4")" --prefix "$4"
}

# The requests a promotion moves (index-json part 4, BR-5, D-28): in its version commit, never in a commit of their own
# on qa or main. The status before a promotion: dev for qa, qa for main.
promotion_source() {
  if [ "$1" = qa ]; then echo dev; else echo qa; fi
}

# Prints the requests (their names, one per line) of the index of <data root> that index.py reached <qa|main> names as
# reached at <commit> of <clone> (--at: the commit promoted), and one "stays: request:<name>  <why>" line per request
# of the status before it that stays; returns 1, saying why on stderr, when the script fails. The repository of their
# repos is this one, <clone> (maintenance_repo: --self-repo when the data root is in the clone, else found under
# --workspace, the clone's folder).
promotion_reached() {
  local data="$1" clone="$2" target="$3" commit="$4" out line
  out="$(python3 -I -B "$root/workspace/scripts/index.py" --root "$data" --self-repo "$maintenance_repo" \
    reached "$target" --workspace "$(dirname "$clone")" --at "$maintenance_repo=$commit" 2>&1)" || {
    printf 'index.py reached %s failed: %s\n' "$target" "$out" >&2
    return 1
  }
  while IFS= read -r line; do
    case "$line" in
      "request:"*"  reached $target") line="${line%%  *}"; echo "${line#request:}" ;;
      "request:"*"  stays: "*) echo "stays: $line" ;;
    esac
  done <<<"$out"
}

# Moves, in the promotion clone, every request of dev (qa, for main) whose recorded sha is in <start>, the commit
# promoted, to <qa|main> through the index script (index.py move), staged for the version commit that carries them; one
# that stays is named. No index in the clone: nothing. Returns 1 when a move fails (the clone is then abandoned).
promote_requests() {
  local clone="$1" target="$2" start="$3" data="$1/maintainers" source out line names=() name
  [ -f "$data/requests/index.json" ] || return 0
  [ -f "$root/workspace/scripts/index.py" ] || { echo "workspace/scripts/index.py not found at the root" >&2; return 1; }
  source="$(promotion_source "$target")"
  out="$(promotion_reached "$data" "$clone" "$target" "$start")" || return 1
  while IFS= read -r line; do
    case "$line" in
      "") ;;
      "stays: "*) line="${line#stays: }"; echo "requests: ${line%%  *} stays in $source: ${line#*  stays: }" ;;
      *) names+=("$line") ;;
    esac
  done <<<"$out"
  if [ "${#names[@]}" -eq 0 ]; then
    echo "requests: none of $source reached $target"
    return 0
  fi
  for name in "${names[@]}"; do
    out="$(python3 -I -B "$root/workspace/scripts/index.py" --root "$data" move "request:$name" "$target" 2>&1)" || {
      printf 'index.py move request:%s %s refused: %s\n' "$name" "$target" "$out" >&2
      return 1
    }
  done
  git -C "$clone" add -A -- maintainers/requests || return 1
  echo "requests: ${#names[@]} moved from $source to $target in the version commit: ${names[*]}"
}

# Prints, one per line, why what the version commit <start>..<sha> of a promotion clone to <qa|main> does in
# maintainers/ is not what the maintenance accepts (index-json part 4, BR-5): only requests/index.json and pure renames
# (content 100% equal) of request files from requests/dev/ to qa/ (qa/ to main/), the index changed by those moves
# alone (index.py shape on a commit of the version's maintainers/ over <start>, field by field), and exactly the
# requests index.py reached names at <start>. The rest of the version commit (the changelogs, the translations,
# workspace/VERSION) is not judged here. Prints nothing when it holds.
version_requests_problems() {
  local clone="$1" target="$2" start="$3" sha="$4" source status from to n line names=() reached=() index=0 tmp tree
  local probe out
  source="$(promotion_source "$target")"
  while IFS=$'\t' read -r status from to; do
    [ -n "$status" ] || continue
    case "$status:$from" in
      M:maintainers/requests/index.json) index=1 ;;
      R100:maintainers/requests/"$source"/*.md)
        n="${from##*/}"
        if [ "$to" = "maintainers/requests/$target/$n" ] && [[ "${n%.md}" =~ $request_re ]]; then
          names+=("${n%.md}")
        else
          echo "the version commit renames $from to $to: only requests/$source/<name>.md to requests/$target/<name>.md"
        fi
        ;;
      *) echo "the version commit changes maintainers/ beyond the moves of its requests: $status $from${to:+ -> $to} (only requests/index.json and pure renames from requests/$source/ to requests/$target/)" ;;
    esac
  done < <(git -C "$clone" diff --no-color --no-ext-diff --name-status -M100% "$start" "$sha" -- maintainers)
  [ "$index" -eq 1 ] || [ "${#names[@]}" -eq 0 ] ||
    echo "the version commit renames request files with no change of requests/index.json: a move is the file and its entry"
  [ "$index" -eq 0 ] || [ "${#names[@]}" -gt 0 ] ||
    echo "the version commit changes requests/index.json with no request moved"
  git -C "$clone" cat-file -e "$start:maintainers/requests/index.json" 2>/dev/null || return 0
  tmp="$(mktemp -d "${TMPDIR:-/tmp}/caw-version.XXXXXX")" || { echo "no temporary folder for the check of the requests"; return 0; }
  if ! git -C "$clone" archive --format=tar "$start" -- maintainers | tar -x -C "$tmp"; then
    rm -rf "${tmp:?}"
    echo "maintainers/ of ${start:0:12} could not be read"
    return 0
  fi
  if ! out="$(promotion_reached "$tmp/maintainers" "$clone" "$target" "$start" 2>&1)"; then
    rm -rf "${tmp:?}"
    echo "$out"
    return 0
  fi
  while IFS= read -r line; do
    case "$line" in "" | "stays: "*) ;; *) reached+=("$line") ;; esac
  done <<<"$out"
  for n in ${reached[@]+"${reached[@]}"}; do
    case " ${names[*]-} " in *" $n "*) ;; *) echo "request:$n reached $target (its sha is in ${start:0:12}) and the version commit does not move it: bash tests/caw-work.sh promote $target --open moves it" ;; esac
  done
  for n in ${names[@]+"${names[@]}"}; do
    case " ${reached[*]-} " in *" $n "*) ;; *) echo "request:$n is moved to $target, but its recorded sha is not in ${start:0:12} (index.py reached $target)" ;; esac
  done
  if [ "${#names[@]}" -gt 0 ]; then
    # The version's maintainers/ over the tree of <start>: a commit of the moves alone, for index.py shape.
    if GIT_INDEX_FILE="$tmp/index" git -C "$clone" read-tree "$start" &&
      GIT_INDEX_FILE="$tmp/index" git -C "$clone" rm -r -q -f --cached -- maintainers >/dev/null &&
      GIT_INDEX_FILE="$tmp/index" git -C "$clone" read-tree --prefix=maintainers/ "$sha:maintainers" &&
      tree="$(GIT_INDEX_FILE="$tmp/index" git -C "$clone" write-tree)" &&
      probe="$(echo "the requests of ${sha:0:12}" | git -C "$clone" commit-tree "$tree" -p "$start")"; then
      out="$(python3 -I -B "$root/workspace/scripts/index.py" --root "$clone/maintainers" shape "$probe" \
        "${names[@]/#/request:}" --to "$target" 2>&1)" || printf '%s\n' "$out"
    else
      echo "the moves of the version commit could not be checked (the probe commit of maintainers/ was not made)"
    fi
  fi
  rm -rf "${tmp:?}"
}

# promote qa|main --open: the clone of a promotion, on a detached HEAD at what it promotes, with the version files
# prepared; promote qa|main <work>: its publication.
cmd_promote() {
  local target="${1:-}"
  case "$target" in
    --help | -h) usage; return 0 ;;
    qa | main) ;;
    *) die 2 "usage: promote qa|main --open | promote qa|main <work> <sha> [--accept-terms]" ;;
  esac
  if [ $# -eq 4 ] && [ "$4" = --accept-terms ]; then
    FLOW_ACCEPT_TERMS=1
    set -- "$1" "$2" "$3"
  fi
  { [ $# -eq 2 ] && [ "$2" = --open ] && [ "$FLOW_ACCEPT_TERMS" = 0 ]; } ||
    { [ $# -eq 3 ] && [ "$2" != --open ] && [ "$2" != --accept-terms ] && [ -n "$3" ] && [ "$3" != --accept-terms ]; } ||
    die 2 "usage: promote $target --open | promote $target <work> <sha> [--accept-terms] (<sha>: the commit the proof judged)"
  flow_libs
  if [ "$2" = --open ]; then promote_open "$target"; else
    FLOW_COMMAND="promote $target $2 $3"
    promote_publish "$target" "$2" "$3"
  fi
}

# Opens the promotion clone (see usage). qa: a product tag only when workspace/ or install.sh changed since qa, the
# maintenance's tag always; main: the final of the newest maintenance candidate of qa, and of the product's when one
# of its candidates there is not final yet.
promote_open() {
  local target="$1" work clone start final moved today ptag="" mtag="" prc="" mrc="" tags pbase mbase pgroups=""
  local mgroups="" versions bad cycle preplaced="" mreplaced=""
  today="$(date +%Y-%m-%d)"
  work="$today-promote-$target"
  clone="$work_root/$work/$clone_dir"
  [ ! -e "$clone" ] || die 1 ".work/clones/$work is open already: publish it (promote $target $work) or close it (close $work --discard)"
  if [ "$target" = qa ]; then
    fetch_root || die 1 "could not fetch origin at the root; nothing was created"
    root_pending_refuse
  fi
  flow_clone "$work"
  git -C "$clone" rev-parse -q --verify refs/remotes/origin/qa >/dev/null ||
    flow_abandon "$clone" "origin has no qa: this repository has not adopted the git flow yet (docs/releases.md, \"Adoption\")"
  if [ "$target" = qa ]; then
    start="$(git -C "$clone" rev-parse refs/remotes/origin/developer)"
    git -C "$clone" merge-base --is-ancestor refs/remotes/origin/qa "$start" ||
      flow_abandon "$clone" "qa holds a fix developer lacks: its way down is pending (bash tests/caw-work.sh down <its work>)"
    [ "$(git -C "$clone" rev-parse refs/remotes/origin/qa)" != "$start" ] || flow_abandon "$clone" "nothing to promote: qa is developer"
    if [ "$(changed_count "$clone" refs/remotes/origin/qa "$start" "${PRODUCT_PATHS[@]}")" -gt 0 ]; then
      ptag="$(git -C "$clone" show "$start:workspace/CHANGELOG.md" | next_candidate "$clone" "$PRODUCT_SERIES" - 2>&1)" ||
        flow_abandon "$clone" "the product changed since qa (workspace/, install.sh), but workspace/CHANGELOG.md has nothing to release ($ptag): /caw-merge writes its entries"
      pgroups="$(git -C "$clone" show "$start:workspace/CHANGELOG.md" | next_groups "$clone" "$PRODUCT_SERIES" -)"
      versions="$pgroups"
      [ -n "$versions" ] || versions="$(release_version "$ptag" "$PRODUCT_SERIES")"
      # The versions the cycle in qa already published (a second candidate): their migrations went with them.
      cycle="$(git -C "$clone" show "$start:workspace/CHANGELOG.md" | candidate_versions -)"
      [ -z "$cycle" ] || versions="$versions"$'\n'"$(printf '%s\n' "$cycle" | sed 's/$/ (in qa)/')"
      bad="$(migration_problems "$clone" "$start" "$versions")" || flow_abandon "$clone" "the files of workspace/migrations/ could not be read"
      if [ -n "$bad" ]; then
        flow_abandon "$clone" "$(printf '%s\n' "$bad" | paste -sd ' ' - | sed 's/ /, /g') named for a version no group of this publication gets (workspace/CHANGELOG.md: $(printf '%s\n' "$versions" | paste -sd ';' - | sed 's/;/; /g')): name each migration for the version of its group"
      fi
    fi
  else
    mrc="$(series_tag "$clone" refs/remotes/origin/qa "$MAINTENANCE_SERIES" rc)"
    [ -n "$mrc" ] || flow_abandon "$clone" "qa holds no candidate (${MAINTENANCE_SERIES}X.Y.Z-rc.N): /caw-promote qa first"
    start="$(git -C "$clone" rev-parse "$mrc^{commit}")"
    mtag="${mrc%-rc.*}"
    ! git -C "$clone" rev-parse -q --verify "refs/tags/$mtag" >/dev/null || flow_abandon "$clone" "$mtag exists already: $mrc is in production"
    prc="$(series_tag "$clone" refs/remotes/origin/qa "$PRODUCT_SERIES" rc)"
    if [ -n "$prc" ] && ! git -C "$clone" rev-parse -q --verify "refs/tags/${prc%-rc.*}" >/dev/null; then
      git -C "$clone" merge-base --is-ancestor "$prc^{commit}" "$start" ||
        flow_abandon "$clone" "$prc is not in $mrc, the newest candidate of qa: a state no step matches; tell the owner"
      ptag="${prc%-rc.*}"
    fi
    git -C "$clone" merge-base --is-ancestor refs/remotes/origin/main "$start" ||
      flow_abandon "$clone" "main holds commits $mrc lacks (code never homologated, git-flow BR-31): tell the owner; nothing moves"
    moved="$(git -C "$clone" rev-list --count "$start..refs/remotes/origin/qa")"
    [ "$moved" = 0 ] || echo "attention: $moved commit(s) of qa after $mrc stay out of this production"
  fi
  git -C "$clone" switch -q --detach "$start"
  git -C "$clone" for-each-ref --format='%(refname:short)' refs/heads | while IFS= read -r final; do
    git -C "$clone" branch -q -D "$final"
  done
  if [ "$target" = qa ]; then
    # Each group of a changelog in group form becomes a version of its own, the top one the tag (flow-version.py
    # to-rc, --prefix the series of its "Published within" lines).
    if [ -n "$ptag" ]; then
      flow_rewrite "$clone" workspace/CHANGELOG.md to-rc --label "${ptag#"$PRODUCT_SERIES"}" --date "$today" \
        --prefix "$PRODUCT_SERIES" || flow_abandon "$clone" "workspace/CHANGELOG.md could not take ${ptag#"$PRODUCT_SERIES"}"
    fi
    # The maintenance's candidate from its own entries, before the record of the product's candidate is written.
    mgroups="$(own_entries "$clone" | next_groups "$clone" "$MAINTENANCE_SERIES" -)"
    mtag="$(maintenance_candidate "$clone" "$ptag" Product)" ||
      flow_abandon "$clone" "nothing to promote: CHANGELOG.md has nothing to release ($mtag)"
    if [ -n "$mgroups" ]; then
      # Groups: released first; the record of the product's candidate goes into the newest section, never into a
      # group (flow-version.py entry refuses a grouped Unreleased).
      flow_rewrite "$clone" CHANGELOG.md to-rc --label "${mtag#"$MAINTENANCE_SERIES"}" --date "$today" \
        --prefix "$MAINTENANCE_SERIES" || flow_abandon "$clone" "CHANGELOG.md could not take ${mtag#"$MAINTENANCE_SERIES"}"
      if [ -n "$ptag" ]; then
        flow_rewrite "$clone" CHANGELOG.md entry --category Product --section "${mtag#"$MAINTENANCE_SERIES"}" \
          --text "$(product_entry "$ptag")" || flow_abandon "$clone" "CHANGELOG.md could not record $ptag"
      fi
    else
      if [ -n "$ptag" ]; then
        flow_rewrite "$clone" CHANGELOG.md entry --category Product --text "$(product_entry "$ptag")" ||
          flow_abandon "$clone" "CHANGELOG.md could not record $ptag"
      fi
      flow_rewrite "$clone" CHANGELOG.md to-rc --label "${mtag#"$MAINTENANCE_SERIES"}" --date "$today" \
        --prefix "$MAINTENANCE_SERIES" || flow_abandon "$clone" "CHANGELOG.md could not take ${mtag#"$MAINTENANCE_SERIES"}"
    fi
  else
    # Every candidate section of the cycle made final (a grouped one: the lower ones "Published within" the tag); the
    # candidates a fix of main replaced (their version taken by it) named in the final section (flow-version.py
    # replaced, to-final --replaces).
    if [ -n "$ptag" ]; then
      preplaced="$(replaced_candidates "$clone" "$start" "$ptag" "$PRODUCT_SERIES")" ||
        flow_abandon "$clone" "the candidates $ptag replaces could not be told (above)"
      flow_rewrite "$clone" workspace/CHANGELOG.md to-final --version "${ptag#"$PRODUCT_SERIES"}" --date "$today" \
        --prefix "$PRODUCT_SERIES" ${preplaced:+--replaces "$preplaced"} ||
        flow_abandon "$clone" "workspace/CHANGELOG.md could not make $prc final"
      printf '%s\n' "${ptag#"$PRODUCT_SERIES"}" >"$clone/workspace/VERSION"
    fi
    mreplaced="$(replaced_candidates "$clone" "$start" "$mtag" "$MAINTENANCE_SERIES")" ||
      flow_abandon "$clone" "the candidates $mtag replaces could not be told (above)"
    flow_rewrite "$clone" CHANGELOG.md to-final --version "${mtag#"$MAINTENANCE_SERIES"}" --date "$today" \
      --prefix "$MAINTENANCE_SERIES" ${mreplaced:+--replaces "$mreplaced"} ||
      flow_abandon "$clone" "CHANGELOG.md could not make $mrc final"
    if [ -n "$ptag" ]; then
      flow_rewrite "$clone" CHANGELOG.md entry --category Product --section "${mtag#"$MAINTENANCE_SERIES"}" \
        --text "$(product_entry "$ptag")" || flow_abandon "$clone" "CHANGELOG.md could not record $ptag"
    fi
  fi
  promote_requests "$clone" "$target" "$start" || flow_abandon "$clone" "the requests that reached $target could not be moved (above)"
  tags="${ptag:+$ptag }$mtag"
  git -C "$clone" config caw.branch "promote-$target"
  git -C "$clone" config caw.flow "promote-$target"
  git -C "$clone" config caw.base "$target"
  git -C "$clone" config caw.start "$start"
  git -C "$clone" config caw.tag "$tags"
  [ -z "$mrc" ] || git -C "$clone" config caw.rc "$mrc"
  write_hooks "$clone"
  copy_language "$clone"
  if [ "$target" = qa ]; then
    if [ -n "$ptag" ]; then
      echo "version: $ptag, the product's candidate (workspace/CHANGELOG.md $(released_as "$pgroups" "${ptag#"$PRODUCT_SERIES"}"); CHANGELOG.md records it)"
    else
      echo "version: no product version: workspace/ and install.sh unchanged since qa"
    fi
    echo "version: $mtag, the maintenance's candidate of developer at ${start:0:12} (CHANGELOG.md $(released_as "$mgroups" "${mtag#"$MAINTENANCE_SERIES"}"))"
    pbase=refs/remotes/origin/qa
    mbase=refs/remotes/origin/qa
  else
    if [ -n "$ptag" ]; then
      echo "version: $ptag, the production of $prc (workspace/CHANGELOG.md made final, every candidate section of the cycle up to [${ptag#"$PRODUCT_SERIES"}], workspace/VERSION ${ptag#"$PRODUCT_SERIES"}; CHANGELOG.md records it)"
    else
      echo "version: no product version: qa holds no product candidate not in production"
    fi
    echo "version: $mtag, the production of $mrc at ${start:0:12} (CHANGELOG.md made final, every candidate section of the cycle up to [${mtag#"$MAINTENANCE_SERIES"}])"
    [ -z "$preplaced" ] || echo "version: $ptag replaces the candidates never released: $preplaced"
    [ -z "$mreplaced" ] || echo "version: $mtag replaces the candidates never released: $mreplaced"
    pbase="$(series_tag "$clone" refs/remotes/origin/main "$PRODUCT_SERIES" final)"
    mbase="$(series_tag "$clone" refs/remotes/origin/main "$MAINTENANCE_SERIES" final)"
  fi
  proof_plan "$clone" "$target" "$start" "$pbase" "$mbase"
  echo "next: the rest of the version commit in the clone, then one commit \"chore(release): $tags\"; then bash tests/caw-work.sh promote $target $work"
  echo "path: .work/clones/$work/$clone_dir"
}

# Fetches the commit a clone holds at HEAD into the root, which pushes it: the root has no hooks (git-flow A-12), and
# what leaves was scanned first (scan_leaving).
flow_take_to_root() {
  local clone="$1" sha="$2"
  with_timeout 120 git -C "$root" fetch -q --no-tags "$clone" HEAD 2>/dev/null || die 1 "could not bring ${sha:0:12} to the root; nothing moved"
  git -C "$root" cat-file -e "$sha^{commit}" 2>/dev/null || die 1 "the root does not hold ${sha:0:12}; nothing moved"
}

# Reads the output of scan_leaving on stdin and prints it with each matching line (<label>:<line>:<text>,
# tests/lib/terms.sh terms_scan) as one WARNING line that names the place and never the term (.claude/rules/security.md
# "What never goes in"); <kept> 1: the owner kept them (--accept-terms), so each is said as kept. The push's own
# warning (push --accept-terms) is left out: this command's route replaces it.
flow_scan_say() {
  local kept="$1" line where
  local what="this repository is public: once published, anyone can read it"
  local route="keep it: bash tests/caw-work.sh $FLOW_COMMAND --accept-terms (the owner confirms; that term is not asked again), or rewrite the commit in the clone without it, then run bash tests/caw-work.sh $FLOW_COMMAND again"
  while IFS= read -r line; do
    case "$line" in
      "WARNING: a company term in what this push would send"*) continue ;;
      "caw-work: "* | "SKIP "* | "") printf '%s\n' "$line"; continue ;;
    esac
    if [[ "$line" =~ ^([0-9a-f]{12}):message:([0-9]+): ]]; then
      where="${BASH_REMATCH[1]}:message:${BASH_REMATCH[2]} (the commit message)"
    elif [[ "$line" =~ ^([0-9a-f]{12}):([^:]+):([0-9]+): ]]; then
      where="${BASH_REMATCH[1]}:${BASH_REMATCH[2]}:${BASH_REMATCH[3]}"
    elif [[ "$line" =~ ^path:[0-9]+:([0-9a-f]{12})\  ]]; then
      where="${BASH_REMATCH[1]} (the path of a file it adds or changes)"
    elif [[ "$line" =~ ^identity:[0-9]+:([0-9a-f]+)\  ]]; then
      where="${BASH_REMATCH[1]} (its author or committer)"
    else
      where="what leaves (a line of the scan)"
    fi
    if [ "$kept" = 1 ]; then
      printf 'company term at %s: kept by the owner (--accept-terms)\n' "$where"
    else
      printf 'WARNING: company term at %s — %s — %s\n' "$where" "$what" "$route"
    fi
  done
}

# The company-terms scan of what a push of <sha> sends (this repository is public): a company term is a warning, never a
# refusal (.claude/rules/security.md "What never goes in"). A term the owner kept (the accepted list of the terms list,
# which push --accept-terms and this command's --accept-terms record; tests/lib/terms.sh) is not reported; one not
# kept yet prints its WARNING line (flow_scan_say) and stops the command, nothing moved, until the owner keeps it
# (FLOW_COMMAND again with --accept-terms) or rewrites it. With FLOW_ACCEPT_TERMS 1 the terms that match are recorded
# as kept and the command goes on.
flow_scan() {
  local clone="$1" sha="$2" rc=0 out
  out="$(scan_leaving "$clone" origin "$sha" "$FLOW_ACCEPT_TERMS" 2>&1)" || rc=$?
  [ -z "$out" ] || printf '%s\n' "$out" | flow_scan_say "$([ "$rc" = 0 ] && echo "$FLOW_ACCEPT_TERMS" || echo 0)" >&2
  case "$rc" in
    0) return 0 ;;
    3) die 1 "NOT moved, waiting for the owner (a warning, not an error): keep the term with bash tests/caw-work.sh $FLOW_COMMAND --accept-terms, or rewrite the commit in the clone and run this again" ;;
    *) die 1 "NOT moved: the terms scan refused (above)" ;;
  esac
}

# Sets FLOW_TAG_SPEC to the push spec of the annotated tag <tag> on <sha> from the root (<tag object>:refs/tags/<tag>,
# or - when the remote already holds it there) and FLOW_TAGOBJ to its object, the tag checked first (the product's
# tag_check and tag_object, its message the one of FLOW_TAG_MESSAGES, else its name); dies with nothing moved when the
# tag is on another commit.
flow_tag_set() {
  local sha="$1" tag="$2" message
  tag_check "$root" "$tag" "$sha" "nothing moved" || exit 1
  message="$(flow_tag_message "$tag")"
  if git -C "$root" rev-parse -q --verify "refs/tags/$tag" >/dev/null; then
    FLOW_TAGOBJ="$(git -C "$root" rev-parse "refs/tags/$tag")"
  else
    FLOW_TAGOBJ="$(tag_object "$root" "$tag" "$sha" "${message:-$tag}")" ||
      die 1 "the tag object of $tag could not be made; nothing moved"
  fi
  FLOW_TAG_SPEC="$FLOW_TAGOBJ:refs/tags/$tag"
  [ -z "$TAG_REMOTE" ] || FLOW_TAG_SPEC=-
}

# Sets FLOW_TAG_SPECS to the push specs of the annotated tags <tag>... on <sha> from the root that the remote does not
# hold yet, and FLOW_TAG_OBJS to <tag>=<object> of each, every tag checked first (flow_tag_set): the tags of one
# publication, the product's and the maintenance's, go in its one atomic push (git-flow part 2, BR-11).
flow_tags_set() {
  local sha="$1" tag
  shift
  FLOW_TAG_SPECS=()
  FLOW_TAG_OBJS=()
  for tag in "$@"; do
    flow_tag_set "$sha" "$tag"
    FLOW_TAG_OBJS+=("$tag=$FLOW_TAGOBJ")
    [ "$FLOW_TAG_SPEC" = - ] || FLOW_TAG_SPECS+=("$FLOW_TAG_SPEC")
  done
}

# Makes the root's local tags of FLOW_TAG_OBJS (flow_tags_set) once the remote holds them.
flow_local_tags() {
  local pair tag
  for pair in ${FLOW_TAG_OBJS[@]+"${FLOW_TAG_OBJS[@]}"}; do
    tag="${pair%%=*}"
    git -C "$root" rev-parse -q --verify "refs/tags/$tag" >/dev/null && continue
    git -C "$root" update-ref "refs/tags/$tag" "${pair#*=}" "" ||
      echo "attention: $tag is on the remote, but the local tag could not be made: git fetch --tags origin"
  done
}

# Pushes <specs> (sha:refs/heads/<branch>) and the annotated tags <tags> (space separated) on <sha> from the root in
# one atomic push, the tags checked first (a remote with no atomic push: one ref at a time, the branches first, the
# product's push_refs); then the root's local branches and tags follow. Dies with nothing moved when the remote
# refuses.
flow_publish() {
  local sha="$1" tags="$2" rc=0 spec list=()
  shift 2
  FLOW_TAG_OBJS=()
  read -r -a list <<<"$tags"
  if [ "${#list[@]}" -gt 0 ]; then
    flow_tags_set "$sha" "${list[@]}"
    set -- "$@" ${FLOW_TAG_SPECS[@]+"${FLOW_TAG_SPECS[@]}"}
  fi
  push_refs "$root" "$@" || rc=$?
  case "$rc" in
    0) ;;
    3) die 1 "the remote takes no atomic push, and the push one ref at a time stopped halfway (above: what is on the remote already); tell the owner: the same command again pushes the rest" ;;
    *) die 1 "the remote refused the push of ${*##*:} (a protected branch, or one that moved): nothing moved and nothing is tagged; tell the owner" ;;
  esac
  for spec in "$@"; do
    case "$spec" in *:refs/heads/*) flow_local_destination "$root" "${spec##*:refs/heads/}" "$sha" || true ;; esac
  done
  flow_local_tags
}

# Publishes <sha> to qa or main (<dest>) with the tags <tags> (space separated; none: "") and the other <specs> from the
# root, all in one atomic push (one ref at a time on a remote with none), through the product's push or pull request (workspace/scripts/lib/flow-pr.sh): a protected <dest> gets the pull request of <sha>
# from <branch> (gh, or AIWP_GH), nothing tagged, and this dies saying so; the same command after its merge goes on
# (flow_pr_merged_tip). Then the root's local branches and tag follow what the remote holds.
flow_publish_or_pr() {
  local sha="$1" tags="$2" dest="$3" branch="$4" title="$5" spec=- rc=0 name list=()
  shift 5
  FLOW_TAG_OBJS=()
  read -r -a list <<<"$tags"
  if [ "${#list[@]}" -gt 0 ]; then
    flow_tags_set "$sha" "${list[@]}"
    if [ "${#FLOW_TAG_SPECS[@]}" -gt 0 ]; then
      spec="${FLOW_TAG_SPECS[0]}"
      set -- "$@" "${FLOW_TAG_SPECS[@]:1}"
    fi
  fi
  flow_push_or_pr "$root" "$dest" "$sha" "$spec" "$branch" "$title" \
    "$title (${sha:0:12}), judged by the checks of the maintenance, opened because the remote refused the direct push of $dest. Nothing is tagged before its merge, on this tree." "$@" || rc=$?
  case "$rc" in
    0) ;;
    3)
      echo "pull request: $FLOW_PR_URL"
      die 1 "the remote refused the push of $dest (a protected $dest): pull request $FLOW_PR_URL opened from $branch; nothing is tagged. Once the owner merges it, the same command goes on from there"
      ;;
    5) die 1 "the pull request of ${sha:0:12} ($branch -> $dest) waits for its merge (above): once the owner merges it, the same command goes on" ;;
    1) die 1 "the remote refused $dest and the branch of its pull request (above): nothing moved and nothing is tagged; tell the owner" ;;
    2) die 1 "the remote refused $dest; $branch is pushed, but its pull request could not be opened: open it on the git server ($branch -> $dest); nothing is tagged" ;;
    6) die 1 "the remote takes no atomic push, and the push one ref at a time stopped halfway (above: what is on the remote already); tell the owner: the same command again pushes the rest" ;;
    *) die 1 "the remote refused the tags of $dest at ${sha:0:12} (above): none is pushed; tell the owner, then run this again" ;;
  esac
  flow_local_destination "$root" "$dest" "$sha" || true
  for spec in "$@"; do
    case "$spec" in *:refs/heads/*) ;; *) continue ;; esac
    name="${spec##*:refs/heads/}"
    [ "$(flow_permanent_sha "$root" "$name" 2>/dev/null)" != "$sha" ] || flow_local_destination "$root" "$name" "$sha" || true
  done
  flow_local_tags
}

# Prints the tip of <dest> on the remote that holds the pull request of <sha> from <branch>, once it is merged;
# nothing when none was opened for <sha> (the log). Dies while it waits for its merge, and when <dest> moved without
# its tree.
flow_pr_merged_tip() {
  local dest="$1" branch="$2" sha="$3" state
  [ "$(flow_pr_sha "$branch")" = "$sha" ] || return 0
  state="$(flow_pr_state "$root" "$dest" "$sha")" || die 1 "the remote cannot be read: $dest is unknown there; nothing moved"
  case "$state" in
    merged\ *) printf '%s\n' "${state#merged }" ;;
    waiting) die 1 "the pull request of ${sha:0:12} ($branch -> $dest) waits for its merge: once the owner merges it, the same command goes on; nothing moved" ;;
    *) die 1 "$dest of the remote moved since the pull request of ${sha:0:12} ($branch) and does not hold its tree: tell the owner; nothing moved" ;;
  esac
}

# Runs the closing check of each <destination> holding <sha> (the product's flow_close_check), with the tags <tags>
# (space separated) when given; returns 1 when one fails.
flow_closing() {
  local sha="$1" tags="$2" dest bad=0 args=() out tag
  shift 2
  for tag in $tags; do args+=(--tag "$tag=$sha"); done
  for dest in "$@"; do
    out="$(flow_close_check "$root" "$dest" "$sha" ${args[@]+"${args[@]}"})" || bad=1
    printf '%s\n' "$out" | grep '^pending: ' || true
  done
  if [ "$bad" -eq 0 ]; then echo "closing check: passed"; else echo "closing check: failed"; fi
  return "$bad"
}

# The document proof of a production (git-flow part 2, BR-5, BR-6), the product's rule for the maintenance and the
# product alike: the documents main gets from <sha> (the Markdown files that differ from main, the root CHANGELOG.md,
# docs/, README.md and maintainers/ among them: workspace/scripts/flow-docs.py list), each in its place and with no
# reference from it or to it broken (flow-docs.py check), and each to its standard (flow_documents_standard). A finding
# counts only when this promotion introduced it; a document main already holds is not judged again, and pre-existing
# debt is printed, never judged. Dies, with nothing moved, on a finding.
flow_prove_documents() {
  local clone="$1" sha="$2" from out list rc=0
  from="$(git -C "$clone" rev-parse refs/remotes/origin/main)"
  echo "documents: main ${from:0:12} to ${sha:0:12}: their place and references (workspace/scripts/flow-docs.py check)"
  out="$(python3 -I "$root/workspace/scripts/flow-docs.py" check --repo "$clone" --from "$from" --to "$sha" 2>&1)" || rc=$?
  printf '%s\n' "$out" | { grep -v '^document: ' || true; } | sed 's/^/  /'
  list="$(python3 -I "$root/workspace/scripts/flow-docs.py" list --repo "$clone" --from "$from" --to "$sha")" || rc=1
  if [ -n "$list" ]; then
    echo "documents: their standard, workspace/scripts/validate.sh --only markdown on $(grep -c . <<<"$list") file(s)"
    flow_documents_standard "$clone" "$from" "$sha" "$list" || rc=1
  fi
  [ "$rc" = 0 ] || die 1 "the documents of the production have findings (above); nothing moved on main and nothing is tagged: fix it by /caw-bugfix qa (a new candidate of qa), then /caw-promote main again, on that candidate"
}

# The standard of the documents <list> (paths of the repository, one per line) as <sha> of <clone> holds them, judged
# as the product judges its own: workspace/scripts/validate.sh --only markdown (markdownlint with the product's
# configuration), then, when it fails, workspace/scripts/flow-docs.py standard, which keeps the findings on the lines
# the range <from>..<sha> wrote. validate.sh judges only files of workspace/: a copy of each document, made under the
# git-ignored workspace/tmp/ of the root and removed after, holds those outside workspace/ too (validate.sh, like the
# product's proof, leaves out those of .claude/). Prints its lines; returns 1 on a finding or when it could not run.
flow_documents_standard() {
  local clone="$1" from="$2" sha="$3" docs="$4" dir at p out rc=0
  if ! mkdir -p "$root/workspace/tmp" || ! dir="$(mktemp -d "$root/workspace/tmp/caw-documents.XXXXXX")"; then
    echo "  the copy of the documents under workspace/tmp/ could not be made"
    return 1
  fi
  at="tmp/${dir##*/}"
  : >"$dir.list"
  while IFS= read -r p; do
    [ -n "$p" ] || continue
    if ! mkdir -p "$dir/$(dirname "$p")" || ! git -C "$clone" show "$sha:$p" >"$dir/$p"; then
      echo "  $p could not be read at ${sha:0:12}"
      rc=1
      continue
    fi
    printf '%s/%s\n' "$at" "$p" >>"$dir.list"
  done <<<"$docs"
  if [ "$rc" = 0 ]; then
    if bash "$root/workspace/scripts/validate.sh" --path "$at" --only markdown --files "$dir.list" --verbose >"$dir.lint" 2>&1; then
      echo "  standard: passed"
    else
      out="$(python3 -I "$root/workspace/scripts/flow-docs.py" standard --repo "$clone" --from "$from" --to "$sha" \
        --at "$at" --output "$dir.lint" 2>&1)" || rc=1
      printf '%s\n' "$out" | sed -e "s#$at/##g" -e 's/^/  /'
    fi
  fi
  rm -rf "${dir:?}" "$dir.list" "$dir.lint"
  [ "$rc" = 0 ]
}

# Publishes a promotion clone (see usage).
promote_publish() {
  local target="$1" work="$2" judged="$3" clone start tag sha rc now specs=() pr="" merged="" moved problems
  clone="$(clone_path "$work")"
  [ "$(git -C "$clone" config --get caw.flow)" = "promote-$target" ] ||
    die 1 ".work/clones/$work is no promotion to $target (bash tests/caw-work.sh promote $target --open makes one)"
  flow_require_order promote "$target"
  flow_lock "$root" "$root" "promote-$target" "promote-$target" || exit 1
  start="$(git -C "$clone" config --get caw.start)"
  tag="$(git -C "$clone" config --get caw.tag)"
  [ -z "$(git -C "$clone" status --porcelain)" ] ||
    die 1 "the promotion clone has files not committed: commit them in \"chore(release): $tag\" first; nothing moved"
  sha="$(git -C "$clone" rev-parse HEAD)"
  [ "$(git -C "$clone" log -1 --format=%s HEAD)" = "chore(release): $tag" ] ||
    die 1 "HEAD of the promotion clone is not the version commit \"chore(release): $tag\"; nothing moved"
  [ "$(git -C "$clone" rev-parse -q --verify "$judged^{commit}" || true)" = "$sha" ] ||
    die 1 "HEAD of the promotion clone is ${sha:0:12}, not ${judged:0:12}, the commit the checks judged: run them again on HEAD; nothing moved"
  git -C "$clone" config --get caw.proof >/dev/null ||
    die 1 "the promotion clone records no plan of its proof (caw.proof: opened before the plan was recorded): close it (close $work --discard) and open it again; nothing moved"
  proof_require "$clone" "$work" "$sha"
  fetch_origin "$clone" || die 1 "could not fetch origin; nothing moved"
  if [ "$target" = qa ]; then
    # developer at the version commit: this publication stopped halfway on a remote with no atomic push (push_refs).
    case "$(git -C "$clone" rev-parse refs/remotes/origin/developer)" in
      "$start" | "$sha") ;;
      *) die 1 "developer moved since the promotion opened: close it (close $work --discard) and open it again; nothing moved" ;;
    esac
    git -C "$clone" merge-base --is-ancestor "$start" "$sha" || die 1 "the version commit is not on developer ${start:0:12}; nothing moved"
    git -C "$clone" merge-base --is-ancestor refs/remotes/origin/qa "$sha" ||
      die 1 "qa is not in the candidate (no fast-forward): its way down is pending; nothing moved"
    specs=("$sha:refs/heads/developer" "$sha:refs/heads/qa")
  else
    rc="$(git -C "$clone" config --get caw.rc)"
    with_timeout 120 git -C "$clone" fetch -q --tags origin 2>/dev/null || die 1 "could not fetch the tags of origin; nothing moved"
    now="$(series_tag "$clone" refs/remotes/origin/qa "$MAINTENANCE_SERIES" rc)"
    [ "$now" = "$rc" ] || die 1 "the newest candidate of qa is ${now:-none}, not $rc: open the production again; nothing moved"
    [ "$(git -C "$clone" rev-parse "$sha^")" = "$start" ] && [ "$(git -C "$clone" rev-list --count "$start..$sha")" = 1 ] ||
      die 1 "the production is $rc plus its one version commit, nothing else; nothing moved"
    # A protected main: the pull request of the version commit (promote-main/<tag>); merged since, main is tagged on
    # the tip that holds its tree.
    pr="$(flow_pr_branch promote-main "${tag%% *}")"
    merged="$(flow_pr_merged_tip main "$pr" "$sha")" || exit 1
    [ -n "$merged" ] || git -C "$clone" merge-base --is-ancestor refs/remotes/origin/main "$sha" ||
      die 1 "main is not in the candidate (no fast-forward); tell the owner; nothing moved"
    [ -n "$merged" ] || flow_prove_documents "$clone" "$sha"
    [ -n "$merged" ] || [ "$(git -C "$clone" rev-parse refs/remotes/origin/qa)" != "$start" ] || specs+=("$sha:refs/heads/qa")
  fi
  # The requests of its version commit (index-json part 4, BR-5): only their moves, exactly the ones reached.
  problems="$(version_requests_problems "$clone" "$target" "$start" "$sha")"
  if [ -n "$problems" ]; then
    printf '%s\n' "$problems" | sed 's/^/  /' >&2
    die 1 "the version commit moves its requests otherwise than the promotion does (above): make it again (close $work --discard, then promote $target --open); nothing moved"
  fi
  flow_scan "$clone" "$sha"
  flow_take_to_root "$clone" "$sha"
  if [ "$target" = qa ]; then
    flow_publish "$sha" "$tag" "${specs[@]}"
    moved="${specs[*]##*refs/heads/}"
  else
    flow_publish_or_pr "${merged:-$sha}" "$tag" main "$pr" "Release $tag" ${specs[@]+"${specs[@]}"}
    sha="${merged:-$sha}"
    moved="main"
    [ "$(flow_permanent_sha "$root" qa)" != "$sha" ] || moved+=" qa"
    flow_pr_leave "$root" "$pr" main
  fi
  flow_log promoted "done" "tag=${tag// /,} sha=$sha" || true
  echo "promotion done: $tag at ${sha:0:12} ($moved)"
  rc=0
  if [ "$target" = qa ]; then
    flow_closing "$sha" "$tag" developer qa || rc=$?
    flow_order_note promoted "$tag"
  else
    flow_closing "$sha" "$tag" main || rc=$?
    echo "next: the cycle close, qa and developer take $tag: bash tests/caw-work.sh down $work"
  fi
  return "$rc"
}

# bugfix <work> --version: the version files of the fix prepared in its clone; bugfix <work> <tag>...: its publication.
# Both under the owner's /caw-bugfix --merge only (a /caw-bugfix qa or main versions nothing: bugfix-flow BR-13).
cmd_bugfix() {
  case "${1:-}" in --help | -h) usage; return 0 ;; esac
  if [ $# -ge 3 ] && [ "${!#}" = --accept-terms ]; then
    FLOW_ACCEPT_TERMS=1
    set -- "${@:1:$#-1}"
  fi
  [ $# -ge 2 ] || die 2 "usage: bugfix <work> --version | bugfix <work> <tag>... [--accept-terms]"
  { [ "$2" != --version ] || { [ $# -eq 2 ] && [ "$FLOW_ACCEPT_TERMS" = 0 ]; }; } ||
    die 2 "usage: bugfix <work> --version | bugfix <work> <tag>... [--accept-terms]"
  flow_libs
  local clone branch kind dest work="$1"
  clone="$(clone_path "$1")"
  branch="$(clone_branch "$clone")"
  kind="$(flow type "$branch" 2>/dev/null)" || kind=""
  case "$kind" in
    fix-qa | fix-main) dest="$(flow destination "$branch")" || die 1 "the destination of $branch could not be read (python3 -I workspace/scripts/git-flow.py destination)" ;;
    *) die 1 "$branch is no fix of qa or main (fix-qa/<slug>, fix-main/<slug>): /caw-merge takes it" ;;
  esac
  shift
  if [ "$1" = --version ]; then
    FLOW_COMMAND="bugfix $work --version"
    flow_require_order bugfix merge "$work"
    bugfix_version "$clone" "$dest"
  else
    FLOW_COMMAND="bugfix $work $*"
    bugfix_publish "$work" "$clone" "$branch" "$dest" "$*"
  fi
}

# The product's commands of the fixes (python3 -I workspace/scripts/flow-bugfix.py --help): the version a fix
# publishes, the CHANGELOG.md of its version commit, what a lower branch becomes on its way down, the CHANGELOG.md of a
# step of the way down and the package of a conflict. The maintenance computes none of it itself.
flow_bugfix() {
  python3 -I "$root/workspace/scripts/flow-bugfix.py" "$@"
}

# The changelog of a series in this repository: the product's workspace/CHANGELOG.md, the maintenance's CHANGELOG.md.
series_changelog() { # v|vm
  if [ "$1" = "$PRODUCT_SERIES" ]; then echo workspace/CHANGELOG.md; else echo CHANGELOG.md; fi
}

# The version tag of a series a way down carries from a commit: the nearest version tag or descent tag of the series
# it holds (git describe); a descent tag is read as the version it names (git-flow.py descent --parse), a version tag
# of the series on the same commit winning: the squash a protected branch took for a step (down_squashed) carries the
# version of its descent tag, never the older one git describe would reach through it (BR-7, BR-8 of bugfix-flow).
# Nothing when it holds none.
series_carried() { # repo, rev, v|vm
  local found commit version pattern
  pattern="$(flow descent "$3[0-9]*" 2>/dev/null)" || pattern=""
  found="$(git -C "$1" describe --tags --abbrev=0 --match "$3[0-9]*" ${pattern:+--match "$pattern"} "$2" 2>/dev/null)" ||
    return 0
  case "$found" in
    "$3"[0-9]*) printf '%s\n' "$found" ;;
    *)
      commit="$(git -C "$1" rev-parse "refs/tags/$found^{commit}")"
      version="$(git -C "$1" tag --points-at "$commit" -l "$3[0-9]*" | head -n 1)"
      [ -n "$version" ] || version="$(flow descent --parse "$found" 2>/dev/null)" || version=""
      [ -z "$version" ] || printf '%s\n' "$version"
      ;;
  esac
}

# A commit object of <repo> whose tree is <file> alone as CHANGELOG.md, with no ref: the product's flow-bugfix.py
# reads the CHANGELOG.md of a commit (--rev), and the changelog of a series here is a file of the worktree, the
# product's under workspace/. Prints its sha; fails when git cannot write it.
flow_probe() { # repo, file
  local blob tree
  blob="$(git -C "$1" hash-object -w --no-filters -- "$2")" || return 1
  tree="$(printf '100644 blob %s\tCHANGELOG.md\n' "$blob" | git -C "$1" mktree)" || return 1
  git -C "$1" commit-tree "$tree" -m "probe: the changelog of a fix" </dev/null
}

# The version a fix of <dest> publishes in a series (flow-bugfix.py version --prefix, on the changelog of the series as
# the clone holds it): prints "<tag><TAB><label><TAB><candidate|final><TAB><message>", or the reason and fails. The one
# difference of the maintenance (A-1 of git-flow part 2): a fix of main in its series with no final tag on main yet
# continues the numbering of the newest final section of CHANGELOG.md (fix_version_from_changelog).
fix_version() { # clone, dest, series
  local clone="$1" dest="$2" series="$3" probe out
  probe="$(flow_probe "$clone" "$clone/$(series_changelog "$series")")" || {
    echo "$(series_changelog "$series") could not be read"
    return 1
  }
  if out="$(flow_bugfix version --repo "$clone" --rev "$probe" --target "$dest" --remote origin --prefix "$series" 2>&1)"; then
    printf '%s\n' "$out"
    return 0
  fi
  if [ "$dest" = main ] && [ "$series" = "$MAINTENANCE_SERIES" ] &&
    [ -z "$(series_tag "$clone" refs/remotes/origin/main "$series" final)" ]; then
    fix_version_from_changelog "$clone" "$series" && return 0
  fi
  printf "%s\n" "$out" | tail -n 1
  return 1
}

# A-1 of git-flow part 2: the maintenance's patch on main before its first final tag, from the newest final section of
# CHANGELOG.md, by the product's rule (a version a final tag of the series used passes to the next one; a candidate
# never blocks a final). Prints the line of fix_version; fails when the changelog has no final section.
fix_version_from_changelog() { # clone, series
  local clone="$1" series="$2" version patch
  version="$(flow_version parse --json "$clone/CHANGELOG.md" |
    python3 -I -c 'import json, sys; print(next((s["version"] for s in json.load(sys.stdin) if s["kind"] == "final"), ""))')"
  [ -n "$version" ] || return 1
  patch=$((${version##*.} + 1))
  while git -C "$clone" rev-parse -q --verify "refs/tags/$series${version%.*}.$patch" >/dev/null; do
    patch=$((patch + 1))
  done
  printf '%s\t%s\tfinal\t%s: a patch of %s (CHANGELOG.md)\n' "$series${version%.*}.$patch" "${version%.*}.$patch" \
    "$series${version%.*}.$patch" "$version"
}

# Releases the Unreleased of a changelog of the clone as the section of the fix (flow-bugfix.py changelog: a candidate
# X.Y.Z-rc.N for qa, a final X.Y.Z for main; group form: one section, the newest group's title). Fails, the file
# unchanged and the reason on stderr, when the product refuses.
fix_release() { # clone, dest, file, label, date
  local clone="$1" dest="$2" file="$3" probe out
  probe="$(flow_probe "$clone" "$clone/$file")" || { echo "$file could not be read" >&2; return 1; }
  out="$(mktemp)"
  if ! flow_bugfix changelog --repo "$clone" --rev "$probe" --target "$dest" --label "$4" --date "$5" >"$out"; then
    rm -f "$out"
    return 1
  fi
  cat "$out" >"$clone/$file"
  rm -f "$out"
}

# Succeeds when the Unreleased of the root CHANGELOG.md of the clone holds an entry of the maintenance's own (not a
# record of a publication of the product: own_entries).
own_unreleased() { # clone
  own_entries "$1" | flow_version next --prefix "$MAINTENANCE_SERIES" --repo "$1" --changelog - >/dev/null 2>&1
}

# The messages of the annotated tags a publication makes, one "<tag><TAB><message>" per line (flow_tag_set): the
# version a fix patches, the fix a candidate of a way down includes, the way down a descent tag ends. A tag with none:
# its name.
FLOW_TAG_MESSAGES=""

# Adds the message of a tag to FLOW_TAG_MESSAGES.
flow_tag_message_add() { # tag, message
  FLOW_TAG_MESSAGES+="$1"$'\t'"$2"$'\n'
}

# Prints the message of a tag of FLOW_TAG_MESSAGES, or nothing.
flow_tag_message() { # tag
  printf '%s' "$FLOW_TAG_MESSAGES" | awk -F '\t' -v t="$1" '$1 == t { print $2; exit }'
}

# Prepares the version of a fix (see usage): each series from the product's flow-bugfix.py version, qa the next patch
# as its rc.1, main the patch of the version main holds (a qa candidate never blocks it); the changelogs released by
# flow-bugfix.py changelog. The product's tag only when the fix changes workspace/ or install.sh; the maintenance's
# always, since the root CHANGELOG.md records the fix (git-flow part 2, BR-11). The message of each tag (the version
# it patches) is recorded in the clone (caw.tagmessage) for its publication.
bugfix_version() {
  local clone="$1" dest="$2" ptag="" plabel pmsg mtag mlabel mmsg today fork product=0 line recorded=0
  today="$(date +%Y-%m-%d)"
  with_timeout 120 git -C "$clone" fetch -q --tags origin 2>/dev/null || die 1 "could not fetch the tags of origin"
  fetch_origin "$clone" || die 1 "could not fetch origin"
  fork="$(git -C "$clone" merge-base "refs/remotes/origin/$dest" HEAD)" || die 1 "the fix does not share history with $dest"
  # The product changed: a commit of the fix, or a file not committed yet, in workspace/ or install.sh.
  if [ "$(changed_count "$clone" "$fork" HEAD "${PRODUCT_PATHS[@]}")" -gt 0 ] ||
    [ -n "$(git -C "$clone" status --porcelain -- "${PRODUCT_PATHS[@]}")" ]; then
    product=1
  fi
  if [ "$product" = 1 ]; then
    line="$(fix_version "$clone" "$dest" "$PRODUCT_SERIES")" ||
      die 1 "no product version for the fix: $line (its entry goes under ## [Unreleased], ### Fixed of workspace/CHANGELOG.md)"
    IFS=$'\t' read -r ptag plabel _ pmsg <<<"$line"
    ! git -C "$clone" rev-parse -q --verify "refs/tags/$ptag" >/dev/null || die 1 "$ptag exists already: tell the owner"
    fix_release "$clone" "$dest" workspace/CHANGELOG.md "$plabel" "$today" ||
      die 1 "workspace/CHANGELOG.md could not take $plabel (above)"
    [ "$dest" = qa ] || printf '%s\n' "$plabel" >"$clone/workspace/VERSION"
  fi
  # A fix of the product alone: its record is the maintenance's entry, released with it; else it goes into the
  # released section, after the release (an Unreleased in group form takes no entry).
  if [ -n "$ptag" ] && ! own_unreleased "$clone"; then
    flow_rewrite "$clone" CHANGELOG.md entry --category Product --text "$(product_entry "$ptag")" ||
      die 1 "CHANGELOG.md could not record $ptag"
    recorded=1
  fi
  line="$(fix_version "$clone" "$dest" "$MAINTENANCE_SERIES")" ||
    die 1 "no version for the fix: $line (its entry goes under ## [Unreleased], ### Fixed of CHANGELOG.md)"
  IFS=$'\t' read -r mtag mlabel _ mmsg <<<"$line"
  ! git -C "$clone" rev-parse -q --verify "refs/tags/$mtag" >/dev/null || die 1 "$mtag exists already: tell the owner"
  fix_release "$clone" "$dest" CHANGELOG.md "$mlabel" "$today" || die 1 "CHANGELOG.md could not take $mlabel (above)"
  if [ -n "$ptag" ] && [ "$recorded" = 0 ]; then
    flow_rewrite "$clone" CHANGELOG.md entry --category Product --section "$mlabel" --text "$(product_entry "$ptag")" ||
      die 1 "CHANGELOG.md could not record $ptag"
  fi
  git -C "$clone" config caw.tag "${ptag:+$ptag }$mtag"
  git -C "$clone" config --unset-all caw.tagmessage 2>/dev/null || true
  [ -z "$ptag" ] || git -C "$clone" config --add caw.tagmessage "$ptag $pmsg"
  git -C "$clone" config --add caw.tagmessage "$mtag $mmsg"
  git -C "$clone" config caw.proof "$(fix_plan "$dest")"
  # The migration records of the fix: its gaps said, never a stop; and its status published written here, left for the
  # version commit: the maintenance commits nothing after the publication (qa and main move only by the flow, and the
  # fix branch leaves the remote), so the record goes up inside the version commit (the product writes it in custom/
  # once published).
  if caw_migration_lib; then
    caw_migration_at "$clone" "$clone"
    migration_gaps "$root" "$(basename "$(dirname "$clone")")"
    MIGRATION_COMMITTER=""
    migration_status "$root" "$(basename "$(dirname "$clone")")" published
    MIGRATION_COMMITTER=caw_migration_commit
  fi
  [ -z "$ptag" ] || echo "version: $ptag, the product's ($pmsg)"
  [ -n "$ptag" ] || echo "version: no product version: the fix leaves workspace/ and install.sh as they are"
  echo "version: $mtag, the maintenance's ($mmsg)"
  echo "proof: no suite because it exists and no whole area proof because the fix touches the area: the validations of the fix and its tests"
  echo "proof: run in the clone: $(fix_plan "$dest")"
  fix_tests "$clone" "$(clone_branch "$clone")" "origin/$dest" 3
  echo "next: the version commit \"chore(release): ${ptag:+$ptag }$mtag\" in the clone (the hooks push it); the proof through bash tests/caw-work.sh run <work> -- <command> on it, which records its pass; then bash tests/caw-work.sh bugfix <work> ${ptag:+$ptag }$mtag"
}

# Publishes a fix of qa or main (see usage).
bugfix_publish() {
  local work="$1" clone="$2" branch="$3" dest="$4" tag="$5" sha url rc=0 pr merged t line
  for t in $tag; do
    case "$dest:$t" in
      qa:v[0-9]*.[0-9]*.[0-9]*-rc.[0-9]* | qa:vm[0-9]*.[0-9]*.[0-9]*-rc.[0-9]* | main:v[0-9]*.[0-9]*.[0-9]* | main:vm[0-9]*.[0-9]*.[0-9]*) ;;
      *) die 2 "a fix of $dest publishes $([ "$dest" = qa ] && echo 'candidates vX.Y.Z-rc.N, vmX.Y.Z-rc.N' || echo 'finals vX.Y.Z, vmX.Y.Z'), not $t" ;;
    esac
    [ "$dest" = qa ] || [[ "$t" != *-rc* ]] || die 2 "a fix of main publishes finals vX.Y.Z, vmX.Y.Z, not $t"
  done
  [ "$tag" = "$(git -C "$clone" config --get caw.tag || true)" ] ||
    die 2 "the tags of this fix are the ones bugfix $work --version printed ($(git -C "$clone" config --get caw.tag || echo 'none yet')), not $tag"
  flow_require_order bugfix merge "$work"
  flow_lock "$root" "$root" "bugfix-$dest" "$branch" || exit 1
  [ -z "$(git -C "$clone" status --porcelain)" ] || die 1 "the fix clone has files not committed; nothing moved"
  sha="$(git -C "$clone" rev-parse HEAD)"
  [ "$(git -C "$clone" log -1 --format=%s HEAD)" = "chore(release): $tag" ] ||
    die 1 "HEAD of the fix is not its version commit \"chore(release): $tag\" (bugfix $work --version); nothing moved"
  # The gaps of the migration records of the fix, said; the publication goes on.
  if caw_migration_lib; then
    caw_migration_at "$clone" "$clone"
    migration_gaps "$root" "$work"
  fi
  # The plan of a fix is its check of a merge (fix_plan); a clone versioned before the plan was recorded gets it now.
  git -C "$clone" config --get caw.proof >/dev/null || git -C "$clone" config caw.proof "$(fix_plan "$dest")"
  proof_require "$clone" "$work" "$sha" "$dest"
  fetch_origin "$clone" || die 1 "could not fetch origin; nothing moved"
  [ "$(git -C "$clone" rev-parse -q --verify "refs/remotes/origin/$branch" || true)" = "$sha" ] ||
    die 1 "the fix is not pushed as it is here: bash tests/caw-work.sh push $work, then this again; nothing moved"
  # A protected destination: the pull request of the version commit (bugfix-<qa|main>/<tag>); merged since, the
  # destination is tagged on the tip that holds its tree.
  pr="$(flow_pr_branch "bugfix-$dest" "${tag%% *}")"
  merged="$(flow_pr_merged_tip "$dest" "$pr" "$sha")" || exit 1
  if [ -z "$merged" ]; then
    flow_require_own_commits "$root" "$clone" "$branch" "$dest" || exit 1
    git -C "$clone" merge-base --is-ancestor "refs/remotes/origin/$dest" "$sha" ||
      die 1 "$dest moved since the fix started: merge origin/$dest into the clone, then its proof and this again; nothing moved"
  fi
  flow_scan "$clone" "$sha"
  flow_take_to_root "$clone" "$sha"
  # Each tag says which version it patches (bugfix --version recorded it).
  while read -r t line; do
    [ -z "$t" ] || flow_tag_message_add "$t" "$line"
  done < <(git -C "$clone" config --get-all caw.tagmessage 2>/dev/null || true)
  flow_publish_or_pr "${merged:-$sha}" "$tag" "$dest" "$pr" "Fix $tag"
  sha="${merged:-$sha}"
  flow_log published "done" "tag=${tag// /,} sha=$sha" || true
  url="$(git -C "$clone" remote get-url origin)"
  delete_remote_branch "$url" "$branch"
  flow_pr_leave "$root" "$pr" "$dest"
  echo "published: $dest at ${sha:0:12}, tagged $tag"
  flow_closing "$sha" "$tag" "$dest" || rc=$?
  echo "next: the way down: bash tests/caw-work.sh down $work"
  return "$rc"
}

# down <work>: the next step of the way down of a fix (or of the cycle close of a production), main -> qa ->
# developer, until none is pending: a lower branch inside the upper one fast-forwards (but for a fix with its migration
# record: its way-down clone, published in the same run); any other gets a way-down clone (.work/clones/<work>-to-
# <lower>/, on fix-<upper>-<sha>/<slug>) with the upper commit merged, which the same command publishes: a clean merge
# with no plan recorded, an adapted one once the plan of what the adaptation touches is recorded.
cmd_down() {
  case "${1:-}" in --help | -h) usage; return 0 ;; esac
  if [ $# -eq 2 ] && [ "$2" = --accept-terms ]; then
    FLOW_ACCEPT_TERMS=1
    set -- "$1"
  fi
  [ $# -eq 1 ] || die 2 "usage: down <work> [--accept-terms]"
  flow_common work-name "$1" || die 2 "usage: down <work> [--accept-terms]"
  FLOW_COMMAND="down $1"
  flow_libs
  local work="$1" origin kind="" pairs upper lower up low rc ff
  origin="$work_root/$work/$clone_dir"
  [ -e "$origin/.git" ] || die 1 "not found: .work/clones/$work/$clone_dir (the fix or the production the way down comes from)"
  kind="$(git -C "$origin" config --get caw.flow || flow type "$(clone_branch "$origin")" 2>/dev/null || true)"
  case "$kind" in
    promote-main) flow_require_order promote main ;;
    fix-qa | fix-main) flow_require_order bugfix merge "$work" ;;
    *) die 1 ".work/clones/$work is no fix of qa or main nor a production: nothing goes down from it" ;;
  esac
  flow_lock "$root" "$root" down "down-$work" || exit 1
  while :; do
    fetch_root || die 1 "could not fetch origin at the root"
    down_leave_merged "$work"
    pairs="$(way_down_pending "$root")" || die 1 "the remote cannot be read: whether a way down is pending is unknown"
    if [ -z "$pairs" ]; then
      flow_close_check "$root" developer "$(git -C "$root" rev-parse refs/remotes/origin/developer)" --down || return 1
      if [ "$kind" = promote-main ]; then flow_order_note promoted cycle-closed; echo "cycle closed"; else
        caw_migration_left "$kind" "$work"
        down_close_works "$work" ||
          die 1 "the fix stands (published and taken down), but closing its works would lose what is above: nothing is closed in any of them; commit or push it there (or settle it), then bash tests/caw-work.sh down $work again lists the works to close"
        echo "fix done"
        flow_order_note fixed "$work"
      fi
      return 0
    fi
    if printf '%s\n' "$pairs" | grep -q '^main '; then read -r upper lower < <(printf '%s\n' "$pairs" | grep '^main '); else read -r upper lower <<<"$pairs"; fi
    up="$(git -C "$root" rev-parse "refs/remotes/origin/$upper")"
    low="$(git -C "$root" rev-parse "refs/remotes/origin/$lower")"
    # The step's pull request into a protected lower branch merged by a squash (it holds the step's tree, not its
    # commit): its tags and the descent tag go on the commit it took (down_squashed), never read from the content.
    down_squashed "$work" "$origin" "$kind" "$upper" "$lower" "$up" && continue
    # A step that could fast-forward: a fix with its migration record goes through its way-down clone all the same,
    # so the outcomes of the step are committed on its own branch at the time of the step (caw_migration_recorded);
    # with nothing to adapt, that clean merge is published in the same run. Anything else fast-forwards.
    ff=0
    if git -C "$root" merge-base --is-ancestor "$low" "$up"; then
      ff=1
      if ! caw_migration_recorded "$kind" "$work" "$up"; then
        # The product's line of a fix with no record (migration_guide), a fast-forward too.
        case "$kind" in
          fix-qa | fix-main)
            [ -n "$(caw_migration_status "$kind" "$work" "$up")" ] ||
              echo "migration: no record of $work: the way down goes on by the code"
            ;;
        esac
        down_tags_set "$kind" "$lower" "$up" ""
        down_publish "$up" "$lower" "fix-$upper-${up:0:12}/$(down_slug "$origin" "$kind")" "$DOWN_TAGS"
        flow_log down "done" "upper=$upper lower=$lower sha=$up${DOWN_TAGS:+ tag=${DOWN_TAGS// /,}}" || true
        echo "way down: $lower fast-forwarded to $upper (${up:0:12})"
        continue
      fi
    fi
    rc=0
    down_step "$work" "$origin" "$kind" "$upper" "$lower" "$up" || rc=$?
    case "$rc" in
      0) ;;
      10) [ "$ff" = 1 ] || return 0 ;;
      *) return 1 ;;
    esac
  done
}

# What the line of a step published says of its way-down work: a fix's works are closed together at "fix done"
# (down_close_works); the cycle close of a production names the close of its own.
down_close_note() { # kind, way-down work
  if [ "$1" = promote-main ]; then echo "close it once it is done: bash tests/caw-work.sh close $2"; else
    echo "its close comes at fix done"
  fi
}

# The close of the works of a fix at "fix done" (bugfix-flow BR-16), as the product's down_close_works: the fix's work
# and each way-down work (<work>-to-<lower>) still in .work/clones/, through close's own check (close_check_works of
# tests/caw-work.sh, close_losses: nothing uncommitted, no stash, nothing off the remote, each branch in its base, no
# foreign file), all or none, read only. Passed: one "close: <work>" line each, for the session to run the footer
# and then bash tests/caw-work.sh close <work> of each; else close's lines of what each would lose, and fails: nothing
# is closed in any of them.
down_close_works() { # work
  local work="$1" lower works=()
  works+=("$work")
  for lower in qa developer; do
    [ ! -d "$work_root/$work-to-$lower" ] || works+=("$work-to-$lower")
  done
  close_check_works "${works[@]}"
}

# The slug of the way-down branches of a work: the fix's own, or close-<version> for the cycle close of a production.
down_slug() {
  local origin="$1" kind="$2" slug
  if [ "$kind" = promote-main ]; then
    slug="$(git -C "$origin" config --get caw.tag)"
    slug="close-$(printf '%s\n' "${slug%% *}" | tr '.' '-')"
    printf '%s\n' "${slug//v/}"
  else
    slug="$(clone_branch "$origin")"
    printf '%s\n' "${slug#*/}"
  fi
}

# Moves <lower> of the remote to <sha> from the root (a step of the way down, or of the cycle close), with the tags
# <tags> (space separated; down_tags_set) on <sha> in the same push: a protected qa gets the pull request of <sha> from
# bugfix-qa/<the step's branch, its / written -> instead (flow_publish_or_pr), nothing tagged before its merge;
# developer as before.
down_publish() {
  local sha="$1" lower="$2" step="$3" tags="${4:-}"
  if [ "$lower" = developer ]; then
    flow_publish "$sha" "$tags" "$sha:refs/heads/$lower"
  else
    flow_publish_or_pr "$sha" "$tags" "$lower" "$(flow_pr_branch "bugfix-$lower" "$step")" "Way down: $step into $lower"
  fi
}

# ----- The versions, tags and changelogs of the way down of a fix (bugfix-flow BR-6, BR-7, BR-9, BR-11) -------------
# The product computes them (python3 -I workspace/scripts/flow-bugfix.py down-version, down-changelog, package;
# python3 -I workspace/scripts/git-flow.py descent); the maintenance runs them per series of this repository (the
# product's v with workspace/CHANGELOG.md, the maintenance's vm with CHANGELOG.md) and writes their results.

# Sets DOWN_TAGS to the tags (space separated) a step of the way down of a fix publishes with <lower>, their messages
# added to FLOW_TAG_MESSAGES: into qa, the new candidates down_versions recorded in its way-down clone <dclone>
# (caw.downtag; none for a fast-forward); into developer, never a version, the one descent tag of the fix (BR-7),
# down/<the maintenance's version tag the way down carries> (series_carried of <up>, git-flow.py descent). Nothing for
# the cycle close of a production.
down_tags_set() { # kind, lower, up, dclone
  local kind="$1" lower="$2" up="$3" dclone="$4" t message carried descent held
  DOWN_TAGS=""
  case "$kind" in fix-qa | fix-main) ;; *) return 0 ;; esac
  if [ "$lower" = developer ]; then
    carried="$(series_carried "$root" "$up" "$MAINTENANCE_SERIES")"
    if [ -z "$carried" ]; then
      echo "attention: ${up:0:12} holds no ${MAINTENANCE_SERIES}X.Y.Z: developer gets no descent tag"
      return 0
    fi
    descent="$(flow descent "$carried")" || die 1 "the descent tag of $carried could not be told (git-flow.py descent, above); nothing moved"
    # Held already by a commit <up> holds (the squash of the step above, tagged then, carrying the same version):
    # that is the step's own descent tag, kept there and never made again.
    held="$(git -C "$root" rev-parse -q --verify "refs/tags/$descent^{commit}" 2>/dev/null)" || held=""
    if [ -n "$held" ] && git -C "$root" merge-base --is-ancestor "$held" "$up" 2>/dev/null; then
      echo "kept: $descent on ${held:0:12}, which developer gets with ${up:0:12} (the squash of the step above, tagged then)"
      return 0
    fi
    flow_tag_message_add "$descent" "$descent: the way down of $carried into developer"
    DOWN_TAGS="$descent"
    return 0
  fi
  [ -n "$dclone" ] || return 0
  while read -r t message; do
    [ -n "$t" ] || continue
    flow_tag_message_add "$t" "$message"
    DOWN_TAGS="${DOWN_TAGS:+$DOWN_TAGS }$t"
  done < <(git -C "$dclone" config --get-all caw.downtag 2>/dev/null || true)
}

# What <lower> becomes on the way down of the fix of <origin> (flow-bugfix.py down-version, per series of the fix's
# tags, caw.tag of its clone), before the merge in its way-down clone <dclone>, when <lower> is not inside <up>: a new
# candidate (tag: recorded in caw.downtag, "<tag> <message>", for the publication of the step), the top title moved
# (title), or nothing (unchanged, fast-forward, done); and how the merge writes each changelog (caw.downchangelog,
# "<file> [<down-changelog options>]": --fix the fix's own section, --top and --date the new top version), recorded in
# the clone so its publication can tell the text the flow wrote. Prints one "version:" line per series. Fails, the
# reason on stderr, when the product refuses.
down_versions() { # dclone, origin, lower, up, date
  local dclone="$1" origin="$2" lower="$3" up="$4" date="$5" fix series file carried out action tag label message
  local args seen=""
  git -C "$dclone" config --unset-all caw.downtag 2>/dev/null || true
  git -C "$dclone" config --unset-all caw.downchangelog 2>/dev/null || true
  for fix in $(git -C "$origin" config --get caw.tag 2>/dev/null || true); do
    case "$fix" in "$MAINTENANCE_SERIES"[0-9]*) series="$MAINTENANCE_SERIES" ;; *) series="$PRODUCT_SERIES" ;; esac
    file="$(series_changelog "$series")"
    seen+=" $file"
    args="--fix ${fix#"$series"}"
    carried="$(series_carried "$dclone" "$up" "$series")"
    [ -n "$carried" ] || carried="$fix"
    out="$(git -C "$dclone" show "refs/remotes/origin/$lower:$file" 2>/dev/null |
      flow_bugfix down-version --repo "$dclone" --lower "$lower" --fix "$carried" --remote origin --prefix "$series" \
        --changelog - 2>&1)" || {
      printf 'flow-bugfix.py down-version %s %s: %s\n' "$lower" "$carried" "$out" >&2
      return 1
    }
    IFS=$'\t' read -r action tag label message <<<"$out"
    case "$action" in
      tag)
        git -C "$dclone" config --add caw.downtag "$tag $message"
        args+=" --top $label --date $date"
        echo "version: $lower takes $tag ($message)"
        ;;
      title)
        args+=" --top $label --date $date"
        echo "version: $lower's top title becomes $label in $file ($message)"
        ;;
      *) echo "version: $lower $action ($message)" ;;
    esac
    git -C "$dclone" config --add caw.downchangelog "$file $args"
  done
  # A changelog of a series the fix did not version: its sections merged by the product all the same, never by git.
  for file in CHANGELOG.md workspace/CHANGELOG.md; do
    case "$seen " in *" $file "*) continue ;; esac
    git -C "$dclone" config --add caw.downchangelog "$file"
  done
}

# The text of a changelog of a step of the way down (flow-bugfix.py down-changelog <options>): the lower branch's file
# at <ours> (a ref) with the fix's at <up>, printed. Fails, the reason on stderr, when the product refuses.
down_changelog_text() { # dclone, ours, up, file, options...
  local dclone="$1" ours="$2" up="$3" file="$4" dir rc=0
  shift 4
  dir="$(mktemp -d "${TMPDIR:-/tmp}/caw-down.XXXXXX")" || return 1
  git -C "$dclone" show "$up:$file" >"$dir/theirs" 2>/dev/null || { rm -rf "$dir"; return 1; }
  git -C "$dclone" show "$ours:$file" >"$dir/ours" 2>/dev/null || cp "$dir/theirs" "$dir/ours"
  flow_bugfix down-changelog "$@" "$dir/ours" "$dir/theirs" 2>"$dir/err" || rc=$?
  [ "$rc" = 0 ] || cat "$dir/err" >&2
  rm -rf "$dir"
  return "$rc"
}

# Writes, in a merge started in <dclone> (MERGE_HEAD), each changelog down_versions recorded with the product's
# down-changelog (BR-9: git's text merge never decides it), staged. Fails, the reason on stderr, when one cannot be
# made.
down_changelogs() { # dclone, up
  local dclone="$1" up="$2" file args out
  while read -r file args; do
    [ -n "$file" ] || continue
    git -C "$dclone" cat-file -e "$up:$file" 2>/dev/null || continue
    out="$(mktemp)" || return 1
    # shellcheck disable=SC2086  # the options of down-changelog, words with no space
    if ! down_changelog_text "$dclone" HEAD "$up" "$file" $args >"$out"; then
      rm -f "$out"
      return 1
    fi
    cat "$out" >"$dclone/$file"
    rm -f "$out"
    git -C "$dclone" add -- "$file" || return 1
    echo "changelog: $file of the way down written by flow-bugfix.py down-changelog${args:+ $args}"
  done < <(git -C "$dclone" config --get-all caw.downchangelog 2>/dev/null || true)
}

# Prints each changelog of <dclone> HEAD that is the text the flow wrote at its merge (down_changelogs, again on the
# lower branch <lower> of the remote): a file the session did not adapt, so no proof is due for it.
down_changelogs_kept() { # dclone, lower, up
  local dclone="$1" lower="$2" up="$3" file args out
  out="$(mktemp)" || return 0
  while read -r file args; do
    [ -n "$file" ] || continue
    # shellcheck disable=SC2086  # the options of down-changelog, words with no space
    down_changelog_text "$dclone" "refs/remotes/origin/$lower" "$up" "$file" $args >"$out" 2>/dev/null || continue
    if git -C "$dclone" show "HEAD:$file" 2>/dev/null | cmp -s - "$out"; then printf '%s\n' "$file"; fi
  done < <(git -C "$dclone" config --get-all caw.downchangelog 2>/dev/null || true)
  rm -f "$out"
}

# The package that analyzes a way down in conflict (BR-11; flow-bugfix.py package: index.txt, the trees, the diffs of
# the fix and of the lower branch, the conflicts), written to .work/way-down/<work>/<lower>/ of the root, made again
# at each conflict. Prints the folder relative to the root, or nothing when it could not be made (said on stderr).
down_package() { # work, dclone, lower, up
  local out="$root/.work/way-down/$1/$3"
  rm -rf "${out:?}"
  mkdir -p "$(dirname "$out")"
  if flow_bugfix package --repo "$2" --upper "$4" --lower "refs/remotes/origin/$3" --out "$out" >/dev/null; then
    printf '%s\n' ".work/way-down/$1/$3/"
  else
    echo "attention: the analysis package of the way down into $3 could not be made (above)" >&2
  fi
}

# regularize <upper> <lower> (see usage; BR-8 of bugfix-flow): a way down whose content <lower> already holds (taken by
# another route: a squash, a cherry-pick) gets its descent tag on the tip of <lower> of the remote, on the owner's
# /caw-bugfix order: down/<the maintenance's version tag <upper> carries> (series_carried, git-flow.py descent), only
# when merging <upper> into <lower> changes nothing of <lower>'s tree (git merge-tree --write-tree, no conflict). Then
# the product's way-down check of the pair is printed. Refused, nothing moved, otherwise.
cmd_regularize() {
  case "${1:-}" in --help | -h) usage; return 0 ;; esac
  [ $# -eq 2 ] || die 2 "usage: regularize <upper> <lower> (a pair of the way down: main qa, qa developer)"
  flow_libs
  local upper="$1" lower="$2" pair="" up low tag descent tree n out
  while read -r pair; do
    [ "$pair" != "$upper $lower" ] || break
    pair=""
  done < <(flow_down_pairs)
  [ -n "$pair" ] || die 2 "usage: regularize <upper> <lower>: a pair of the way down ($(flow_down_pairs | paste -sd ',' - | sed 's/,/, /g')), not $upper $lower"
  FLOW_COMMAND="regularize $upper $lower"
  flow_require_order bugfix any
  flow_lock "$root" "$root" regularize "regularize-$upper-$lower" || exit 1
  fetch_root || die 1 "could not fetch origin at the root; nothing moved"
  with_timeout 120 git -C "$root" fetch -q --tags origin 2>/dev/null || die 1 "could not fetch the tags of origin; nothing moved"
  up="$(git -C "$root" rev-parse -q --verify "refs/remotes/origin/$upper")" || die 1 "origin has no $upper; nothing moved"
  low="$(git -C "$root" rev-parse -q --verify "refs/remotes/origin/$lower")" || die 1 "origin has no $lower; nothing moved"
  if git -C "$root" merge-base --is-ancestor "$up" "$low"; then
    echo "regularize: $lower holds $upper (${up:0:12}): no way down pending, nothing to regularize"
    return 0
  fi
  # The descent tag the product's check names for the pair (git-flow.py way-down), as the product's bugfix regularize
  # takes it: the one of the maintenance's series among those it names.
  # Done already by its descent tag: that tag, which the rest finds on the remote (a rerun).
  out="$(flow way-down --repo "$root" --remote origin "$upper" "$lower" 2>&1)" || true
  descent=""
  case "$out" in
    "done: "*" exists: "*) descent="${out#done: }" descent="${descent%% *}" ;;
    *" there is no "*)
      for tag in ${out##* there is no }; do
        [ "$tag" != nor ] || continue
        case "$tag" in "$(flow descent "${MAINTENANCE_SERIES}0.0.0" | sed 's/0\.0\.0$//')"*) descent="$tag"; break ;; esac
      done
      ;;
  esac
  [ -n "$descent" ] || die 1 "$upper (${up:0:12}) holds no version of the maintenance (${MAINTENANCE_SERIES}X.Y.Z) to take down to $lower (${out#pending: }): no descent tag to make; nothing moved"
  tag="$(flow descent --parse "$descent")" || die 1 "the version of $descent could not be told (git-flow.py descent --parse, above); nothing moved"
  tree="$(git -C "$root" merge-tree --write-tree --no-messages "$low" "$up" 2>/dev/null)" ||
    die 1 "merging $upper (${up:0:12}) into $lower (${low:0:12}) conflicts: $lower does not hold its content; the way down is due (bash tests/caw-work.sh down <the work of the fix>), not a regularization; nothing moved"
  tree="${tree%%$'\n'*}"
  if [ "$tree" != "$(git -C "$root" rev-parse "$low^{tree}")" ]; then
    n="$(git -C "$root" diff --name-only "$low" "$tree" | grep -c . || true)"
    die 1 "merging $upper (${up:0:12}) into $lower (${low:0:12}) changes $n file(s) of $lower: $lower does not hold its content; the way down is due (bash tests/caw-work.sh down <the work of the fix>), not a regularization; nothing moved"
  fi
  flow_tag_message_add "$descent" "$descent: $lower ${low:0:12} holds the content of $upper ${up:0:12} ($tag), regularized"
  flow_tags_set "$low" "$descent"
  if [ "${#FLOW_TAG_SPECS[@]}" -eq 0 ]; then
    echo "regularize: $descent is on the remote already, on $lower ${low:0:12}"
  else
    push_refs "$root" "${FLOW_TAG_SPECS[@]}" || die 1 "the remote refused $descent (above): nothing moved; tell the owner"
    echo "regularized: $descent on $lower at ${low:0:12} (merging $upper ${up:0:12} changes nothing of it)"
  fi
  flow_local_tags
  flow_log regularized "done" "upper=$upper lower=$lower tag=$descent sha=$low" || true
  out="$(flow way-down --repo "$root" --remote origin "$upper" "$lower" 2>&1)" || true
  echo "way down: $upper -> $lower $out"
}

# What a step taken in by a pull request leaves on the remote once its merge is there: the branch of each pull request
# merged (the product's flow_pr_leave_all, its sha in the log first) and the way-down branch of a clone of the work
# whose commit the branch below now holds.
down_leave_merged() {
  local work="$1" lower dclone dbranch
  flow_pr_leave_all "$root"
  for lower in qa developer; do
    dclone="$work_root/$work-to-$lower/$clone_dir"
    [ -e "$dclone/.git" ] || continue
    dbranch="$(clone_branch "$dclone")" || continue
    git -C "$root" rev-parse -q --verify "refs/remotes/origin/$lower" >/dev/null || continue
    git -C "$root" merge-base --is-ancestor "$(git -C "$dclone" rev-parse HEAD)" "refs/remotes/origin/$lower" 2>/dev/null || continue
    with_timeout 60 git -C "$root" ls-remote --exit-code origin "refs/heads/$dbranch" >/dev/null 2>&1 || continue
    delete_remote_branch "$(git -C "$dclone" remote get-url origin)" "$dbranch"
  done
}

# The step of the way down <upper> -> <lower> of the work, when its pull request into a protected <lower> was merged
# by a squash (<lower> of the remote at a commit holding the tree of the commit the pull request carried, not that
# commit; flow_pr_merged_tip): the tags of the step (down_tags_set) and the descent tag of the maintenance's version tag
# <up> carries (series_carried, git-flow.py descent), and the product's when <up> holds one, go on that commit in one push, so the way down is read from that
# tag from then on, never from the content (BR-8 of bugfix-flow); then the step's branch leaves the remote. Returns 1,
# doing nothing, for any other step (no pull request, one not merged yet, or merged keeping its commit).
down_squashed() { # work, origin, kind, upper, lower, up
  local work="$1" origin="$2" kind="$3" upper="$4" lower="$5" up="$6" dwork dclone="" dbranch pr sha tip carried descent \
    url
  [ "$lower" != developer ] || return 1
  dwork="$work-to-$lower"
  dbranch="fix-$upper-${up:0:12}/$(down_slug "$origin" "$kind")"
  pr="$(flow_pr_branch "bugfix-$lower" "$dbranch")"
  sha="$(flow_pr_sha "$pr")"
  [ -n "$sha" ] || return 1
  tip="$(flow_pr_merged_tip "$lower" "$pr" "$sha")" || exit 1
  [ -n "$tip" ] && ! git -C "$root" merge-base --is-ancestor "$sha" "$tip" || return 1
  [ ! -e "$work_root/$dwork/$clone_dir/.git" ] || dclone="$work_root/$dwork/$clone_dir"
  down_tags_set "$kind" "$lower" "$up" "$dclone"
  carried="$(series_carried "$root" "$up" "$MAINTENANCE_SERIES")"
  if [ -n "$carried" ]; then
    descent="$(flow descent "$carried")" || die 1 "the descent tag of $carried could not be told (git-flow.py descent, above); nothing moved"
    flow_tag_message_add "$descent" "$descent: the way down of $carried into $lower, its pull request merged by a squash"
    DOWN_TAGS="${DOWN_TAGS:+$DOWN_TAGS }$descent"
  else
    echo "attention: ${up:0:12} holds no ${MAINTENANCE_SERIES}X.Y.Z: $lower gets no descent tag; bash tests/caw-work.sh regularize $upper $lower ends its way down afterwards"
  fi
  # The product's version of <up> too, when <up> itself holds one (a fix of the product): so the step below reads
  # the version of each series from the squash (series_carried), never the older one git describe reaches through it.
  carried="$(git -C "$root" tag --points-at "$up" -l "${PRODUCT_SERIES}[0-9]*" | head -n 1)"
  if [ -n "$carried" ]; then
    descent="$(flow descent "$carried")" || die 1 "the descent tag of $carried could not be told (git-flow.py descent, above); nothing moved"
    flow_tag_message_add "$descent" "$descent: the way down of $carried into $lower, its pull request merged by a squash"
    DOWN_TAGS="${DOWN_TAGS:+$DOWN_TAGS }$descent"
  fi
  [ -z "$DOWN_TAGS" ] || flow_publish "$tip" "$DOWN_TAGS"
  # The clone of the step holds, as its branch in <lower>, the commit <lower> took for the commit the pull request
  # carried (caw.held, caw.heldfrom; read by close_losses): from the tags just made, never from the content.
  if [ -n "$dclone" ]; then
    { git -C "$dclone" config caw.held "$tip" && git -C "$dclone" config caw.heldfrom "$sha"; } ||
      echo "attention: could not record caw.held in .work/clones/$dwork: its close names its branch"
  fi
  flow_local_destination "$root" "$lower" "$tip" || true
  flow_log down "done" "upper=$upper lower=$lower sha=$tip squash=$sha${DOWN_TAGS:+ tag=${DOWN_TAGS// /,}}" || true
  url="$(git -C "${dclone:-$root}" remote get-url origin)"
  ! with_timeout 60 git -C "$root" ls-remote --exit-code origin "refs/heads/$dbranch" >/dev/null 2>&1 ||
    delete_remote_branch "$url" "$dbranch"
  echo "way down: $lower took ${sha:0:12} by a squash at ${tip:0:12}${DOWN_TAGS:+, tagged $DOWN_TAGS}${dclone:+; $(down_close_note "$kind" "$dwork")}"
  down_homologation
}

# Prints "homologation: restarts on <tags>" when the step just published gave its branch new candidates (the version
# tags of DOWN_TAGS, the descent tags left out; BR-6 of bugfix-flow): the closing board names them.
down_homologation() {
  local t found=""
  for t in $DOWN_TAGS; do
    case "$t" in "$MAINTENANCE_SERIES"[0-9]* | "$PRODUCT_SERIES"[0-9]*) found="${found:+$found }$t" ;; esac
  done
  [ -z "$found" ] || echo "homologation: restarts on $found"
}

# One step of the way down that needs a merge: opens its clone with the upper commit merged (exit 1 with the
# conflicts, else 0), or publishes the clone, merged clean or adapted by the session and proved (down_prove); returns 0
# when it moved the lower branch (cmd_down goes on), 10 when the merge is made, 11 on a conflict to adapt.
down_step() {
  local work="$1" origin="$2" kind="$3" upper="$4" lower="$5" up="$6" dwork dclone dbranch slug line base start sha conflicts url
  dwork="$work-to-$lower"
  dclone="$work_root/$dwork/$clone_dir"
  index_lib
  if [ -e "$dclone/.git" ]; then
    dbranch="$(clone_branch "$dclone")" || die 1 ".work/clones/$dwork/$clone_dir is not a clone made by this script"
    [ -z "$(git -C "$dclone" status --porcelain)" ] || die 1 ".work/clones/$dwork has files not committed (a conflict not committed?); nothing moved"
    # The migration records of the fix: what is missing said, the status done at the last step (a commit of the clone).
    [ "$kind" = promote-main ] || caw_migration_publish "$work" "$kind" "$lower" "$up" "$dclone"
    sha="$(git -C "$dclone" rev-parse HEAD)"
    fetch_origin "$dclone" || die 1 "could not fetch origin; nothing moved"
    [ "$(git -C "$dclone" rev-parse -q --verify "refs/remotes/origin/$dbranch" || true)" = "$sha" ] ||
      die 1 "the way down is not pushed as it is here: bash tests/caw-work.sh push $dwork, then this again; nothing moved"
    git -C "$dclone" merge-base --is-ancestor "$up" "$sha" ||
      die 1 ".work/clones/$dwork does not hold $upper at ${up:0:12} ($upper moved since it opened): close it (close $dwork --discard) and run this again; nothing moved"
    flow_require_own_commits "$root" "$dclone" "$dbranch" "$lower" || exit 1
    git -C "$dclone" merge-base --is-ancestor "refs/remotes/origin/$lower" "$sha" ||
      die 1 "$lower moved since the way down opened: merge origin/$lower into .work/clones/$dwork, then this again; nothing moved"
    index_check_changed "$dclone" "$root/workspace/scripts/index.py" "refs/remotes/origin/$lower" "$sha" ||
      die 1 "the index check fails in .work/clones/$dwork (above): a person, never the model, fixes the index there (workspace/scripts/index.py), commits, then this again, which names the proof of what that changed; nothing moved"
    down_prove "$dclone" "$dwork" "$lower" "$up" "$sha"
    flow_scan "$dclone" "$sha"
    flow_take_to_root "$dclone" "$sha"
    down_tags_set "$kind" "$lower" "$up" "$dclone"
    down_publish "$sha" "$lower" "$dbranch" "$DOWN_TAGS"
    flow_log down "done" "upper=$upper lower=$lower sha=$sha${DOWN_TAGS:+ tag=${DOWN_TAGS// /,}}" || true
    url="$(git -C "$dclone" remote get-url origin)"
    delete_remote_branch "$url" "$dbranch"
    echo "way down: $lower at ${sha:0:12} (merged $upper ${up:0:12})${DOWN_TAGS:+, tagged $DOWN_TAGS}; $(down_close_note "$kind" "$dwork")"
    down_homologation
    return 0
  fi
  slug="$(down_slug "$origin" "$kind")"
  dbranch="fix-$upper-${up:0:12}/$slug"
  line="$(flow check-create --by flow "$dbranch" 2>&1)" || die 1 "refused: ${line#refused: }"
  flow_clone "$dwork"
  line="$(flow start --repo "$dclone" "$dbranch" 2>&1)" || flow_abandon "$dclone" "refused: ${line#refused: }"
  read -r base start _ <<<"$line"
  git -C "$dclone" switch -q --no-track -c "$dbranch" "$start"
  git -C "$dclone" for-each-ref --format='%(refname:short)' refs/heads | while IFS= read -r line; do
    [ "$line" = "$dbranch" ] || git -C "$dclone" branch -q -D "$line"
  done
  git -C "$dclone" config caw.branch "$dbranch"
  git -C "$dclone" config caw.base "$base"
  write_hooks "$dclone"
  copy_language "$dclone"
  echo "path: .work/clones/$dwork/$clone_dir ($dbranch, from $lower at ${start:0:12})"
  # What the lower branch becomes and how the merge writes the changelogs (the product's down-version): a step that
  # could fast-forward takes the upper commit as it is.
  if [ "$kind" != promote-main ] && ! git -C "$dclone" merge-base --is-ancestor "refs/remotes/origin/$lower" "$up"; then
    down_versions "$dclone" "$origin" "$lower" "$up" "$(date +%Y-%m-%d)" ||
      flow_abandon "$dclone" "what $lower becomes on the way down could not be told (above)"
  fi
  # The clone's merge drivers of the index and of the migration records are configured (write_hooks): an index both
  # sides changed merges by its own. A fix merges by its migration records (caw_migration_merge, the product's way).
  if [ "$kind" != promote-main ]; then
    caw_migration_merge "$work" "$upper" "$lower" "$up" "$dwork" "$dclone" || return 11
  elif ! git -C "$dclone" merge -q --no-ff --no-edit -m "Merge $upper ${up:0:12} into $lower: the way down" "$up" >/dev/null 2>&1; then
    conflicts="$(git -C "$dclone" diff --name-only --diff-filter=U | tr '\n' ' ')"
    echo "conflict: ${conflicts% }"
    line="$(down_package "$work" "$dclone" "$lower" "$up")"
    echo "next: adapt each file in .work/clones/$dwork/$clone_dir keeping the fix and the newer work of $lower (the development version never goes back)${line:+, the analysis package in $line}, git add, git commit; then bash tests/caw-work.sh down $work names the proof of what the adaptation touches"
    return 11
  fi
  echo "merged: $upper ${up:0:12} into $dbranch, pushed by the clone's hooks"
  [ "$kind" = promote-main ] || caw_migration_outcomes "$work" "$lower" "$dclone"
  if ! index_check_changed "$dclone" "$root/workspace/scripts/index.py" "$start" HEAD; then
    echo "next: the index check failed after the merge (above): a person, never the model, fixes the index in .work/clones/$dwork/$clone_dir (workspace/scripts/index.py), commits; then bash tests/caw-work.sh down $work names the proof of what that changed"
    return 11
  fi
  if [ "$kind" = promote-main ]; then
    echo "next: bash tests/caw-work.sh down $work publishes it: a clean merge carries commits already proven, no proof"
  else
    fix_tests "$dclone" "$dbranch" "origin/$lower" 1
    echo "next: those tests, then bash tests/caw-work.sh down $work publishes it: a clean merge records no plan"
  fi
  return 10
}

# The proof of a way-down clone before its publication (maintenance-speed part 1, BR-7): a clean merge of <lower> and
# <up> records no plan (a fix's tests named when it merged; a promotion's, commits already proven); an adapted one (down_adapted: files that differ from git's own merge)
# gets the plan of down_plan (a fix: the validations, and the tests execute-before-commit.sh names, fix_tests) or of
# down_plan_areas (the cycle close of a production: the validations and the proofs of its areas), recorded in the clone
# (caw.proof); its publication refuses <sha> with a command of the plan not passed there
# (proof_require). Dies, with nothing moved, when the adaptation cannot be judged.
down_prove() { # clone, work of the clone, lower, upper sha, sha
  local dclone="$1" dwork="$2" lower="$3" up="$4" sha="$5" files plan synced kept
  files="$(down_adapted "$dclone" "refs/remotes/origin/$lower" "$up")" ||
    die 1 "the adaptation of .work/clones/$dwork could not be judged (git merge-tree --write-tree, git 2.38 or later); nothing moved"
  # A file kept as the lower branch has it for a correction synchronized on the step carries nothing new: no proof.
  synced="$(caw_migration_synced "$dclone" "${dwork%-to-"$lower"}" "$lower" "$files")"
  if [ -n "$synced" ]; then
    echo "proof: kept as $lower has them, by the corrections synchronized on the step: $(printf '%s\n' "$synced" | tr '\n' ' ' | sed 's/ $//')"
    files="$(printf '%s\n' "$files" | grep -vxF -f <(printf '%s\n' "$synced") || true)"
  fi
  # A changelog that is the text the flow wrote at the merge (down_changelogs) is no adaptation: no proof.
  kept="$(down_changelogs_kept "$dclone" "$lower" "$up")"
  if [ -n "$kept" ] && [ -n "$files" ]; then
    files="$(printf '%s\n' "$files" | grep -vxF -f <(printf '%s\n' "$kept") || true)"
  fi
  if [ -z "$files" ]; then
    git -C "$dclone" config --unset caw.proof 2>/dev/null || true
    if [ "$kind" = promote-main ]; then
      echo "proof: a clean merge of $lower and ${up:0:12}: commits already proven, no proof"
    else
      echo "proof: a clean merge of $lower and ${up:0:12}: no plan to record; its tests were named when it merged"
    fi
    return 0
  fi
  if [ "$kind" = promote-main ]; then
    plan="$(down_plan_areas "$dclone" "$lower" "$files")" || die 1 "the plan of the proof of .work/clones/$dwork could not be made (above); nothing moved"
    git -C "$dclone" config caw.proof "$plan"
    echo "proof: the adaptation touches $(printf '%s\n' "$files" | tr '\n' ' ' | sed 's/ $//'): the validations and the proofs of their areas (tests/proofs.json)"
    echo "proof: run in the clone: $plan"
  else
    plan="$(down_plan "$lower")"
    git -C "$dclone" config caw.proof "$plan"
    echo "proof: the adaptation touches $(printf '%s\n' "$files" | tr '\n' ' ' | sed 's/ $//'): the validations and its tests, never a whole area proof"
    echo "proof: run in the clone: $plan"
    fix_tests "$dclone" "$(clone_branch "$dclone")" "origin/$lower" 1
  fi
  proof_require "$dclone" "$dwork" "$sha" "$lower"
}

# ----- The migration records of a fix (/caw-bugfix): the product's, in this repository ---------------------------------
# The records of a fix of qa or main are the product's (python3 -I workspace/scripts/flow-migration.py --help, its
# library workspace/scripts/lib/flow-migration.sh): the same writer, the same lines, the same way down by the situations
# of the corrections. Only where they live and how a write is committed differ: here they are files of this
# repository, flat, migration/index.json and migration/<work>.md, written in the fix clone and, with the outcomes of
# each step, in its way-down clones, each write its own commit there ("chore(migration): <event> <work>", the
# migration files alone), pushed by the clone's hooks after the terms scan; so the guide goes down with the fix. One
# repository: its key is the clone's folder name. The merge driver of migration/index.json (.gitattributes) is the
# writer's, configured in every clone (write_hooks). A facilitator, never a block: nothing of the records refuses,
# stops or changes an exit; what fails there is an "attention: migration: ..." line.
CAW_MIGRATION_DIR=migration

# Loads the product's library of the records once and points it at this repository (its globals); fails, with an
# attention: line, when it or the writer is missing.
caw_migration_lib() {
  if [ ! -r "$root/workspace/scripts/lib/flow-migration.sh" ] || [ ! -r "$root/workspace/scripts/flow-migration.py" ]; then
    echo "attention: migration: workspace/scripts/flow-migration.py or workspace/scripts/lib/flow-migration.sh not found: the records of the fix are left aside"
    return 1
  fi
  if ! declare -F migration_write >/dev/null; then
    # shellcheck source=/dev/null
    . "$root/workspace/scripts/lib/flow-migration.sh"
  fi
  MIGRATION_WRITER="$root/workspace/scripts/flow-migration.py"
  MIGRATION_DIR="$CAW_MIGRATION_DIR"
  # shellcheck disable=SC2034  # read by workspace/scripts/lib/flow-migration.sh
  MIGRATION_FLAT=1
  # shellcheck disable=SC2034  # read by workspace/scripts/lib/flow-migration.sh
  MIGRATION_CUSTOM=0
  # shellcheck disable=SC2034  # read by workspace/scripts/lib/flow-migration.sh
  MIGRATION_COMMITTER=caw_migration_commit
  MIGRATION_CMD="bash tests/caw-work.sh migration"
  # shellcheck disable=SC2034  # read by workspace/scripts/lib/flow-migration.sh
  MIGRATION_START_KEY=caw.start
  MIGRATION_TRAILER=""
  # shellcheck disable=SC2034  # read by workspace/scripts/lib/flow-migration.sh
  [ -z "${CLAUDECODE:-}" ] || MIGRATION_TRAILER="[#automatic-agent-commit]"
}

# caw_migration_at <clone> [<fix clone>]: the records read and written in <clone>/migration/; the fix clone, when given,
# the one clone of the fix (its own commits, its fix base caw.start).
caw_migration_at() {
  # shellcheck disable=SC2034  # read by workspace/scripts/lib/flow-migration.sh
  MIGRATION_REPO="$1"
  MIGRATION_CLONES=()
  # shellcheck disable=SC2034  # read by workspace/scripts/lib/flow-migration.sh
  [ -z "${2:-}" ] || MIGRATION_CLONES=("$clone_dir"$'\t'"$2"$'\t'"$(clone_branch "$2")")
}

# The committer of a write (MIGRATION_COMMITTER, migration_commit's arguments and returns): git add and git commit of
# those paths alone in the clone, so its hooks run (the commit lock, then the push after the terms scan). Prints the
# commit; 3 when nothing changed, 1 when it failed (said on stderr). The hooks' lines are printed on stderr only when
# the branch was not pushed.
caw_migration_commit() {
  local repo="$1" msg="$2" out branch
  shift 2
  out="$(git -C "$repo" add -A -- "$@" 2>&1)" || { printf '%s\n' "$out" >&2; return 1; }
  ! git -C "$repo" diff --cached --quiet -- "$@" || return 3
  out="$(git -C "$repo" commit -q -m "$msg" -- "$@" 2>&1)" || { printf '%s\n' "$out" >&2; return 1; }
  branch="$(clone_branch "$repo")" || branch=""
  [ "$(git -C "$repo" rev-parse -q --verify "refs/remotes/origin/$branch" || true)" = "$(git -C "$repo" rev-parse HEAD)" ] ||
    printf '%s\n' "$out" >&2
  git -C "$repo" rev-parse HEAD
}

# Prints the clone whose migration/ a command of migration <work> reads or writes: create, suggest and record, the fix
# clone (.work/clones/<work>/, before the publication); outcome --step <lower>, the way-down clone of that step when it
# is open; anything else, the newest of the way-down clone into developer, into qa, and the fix clone. Fails with none.
caw_migration_clone() { # work command [args]
  local work="$1" sub="$2" step="" c
  shift 2
  while [ $# -gt 0 ]; do
    [ "$1" != --step ] || step="${2:-}"
    shift
  done
  case "$sub" in
    create | suggest | record) set -- "$work_root/$work/$clone_dir" ;;
    *)
      set -- "$work_root/$work-to-developer/$clone_dir" "$work_root/$work-to-qa/$clone_dir" "$work_root/$work/$clone_dir"
      [ "$sub" != outcome ] || [ -z "$step" ] || set -- "$work_root/$work-to-$step/$clone_dir" "$@"
      ;;
  esac
  for c in "$@"; do
    [ -e "$c/.git" ] || continue
    echo "$c"
    return 0
  done
  return 1
}

# The fix clone of a work when it is open (.work/clones/<work>/ on fix-qa/<slug> or fix-main/<slug>), or nothing.
caw_migration_fix() { # work
  local c="$work_root/$1/$clone_dir"
  case "$(clone_branch "$c" 2>/dev/null || true)" in fix-qa/* | fix-main/*) echo "$c" ;; esac
}

# migration <work> <command> [args] (usage): the product's command of the records (migration_bugfix), on the clone
# caw_migration_clone names, the fix clone given to the writer when it is open.
cmd_migration() {
  case "${1:-}" in --help | -h) usage; return 0 ;; esac
  local usage_line="usage: migration <work> create|suggest|record|outcome|status|check|show|corrections [args]"
  [ $# -ge 2 ] || die 2 "$usage_line"
  is_work_name "$1" || die 2 "<work> must be <yyyy-mm-dd>-<kebab-slug>: $1"
  case "$2" in create | suggest | record | outcome | status | check | show | corrections) ;; *) die 2 "$usage_line" ;; esac
  caw_migration_lib || exit 1
  local clone rc=0
  clone="$(caw_migration_clone "$@")" ||
    die 1 "no clone of the fix of $1: .work/clones/$1 (open fix-qa/<slug> or fix-main/<slug>), nor a way-down clone of it"
  caw_migration_at "$clone" "$(caw_migration_fix "$1")"
  migration_bugfix "$root" "$@" || rc=$?
  return "$rc"
}

# The records of a fix clone right after open (the product's open: the entry and the guide skeleton, from its fix base
# caw.start), committed there and pushed by its hooks. Never stops the open.
caw_migration_open() { # work clone
  local rc=0
  caw_migration_lib || return 0
  caw_migration_at "$2" "$2"
  migration_create "$root" "$MIGRATION_WRITER" "$2" "$MIGRATION_DIR" "$1" 2>&1 || rc=$?
  [ "$rc" -eq 0 ] || echo "attention: migration: the record of $1 was not written (above); the open stands"
}

# The status of the migration record of the fix of <work> at <rev> (open, published, done; empty: no record of a fix
# of qa or main, or one the writer cannot read).
caw_migration_status() { # kind work rev
  local tmp status=""
  case "$1" in fix-qa | fix-main) ;; *) return 0 ;; esac
  caw_migration_lib >/dev/null || return 0
  tmp="$(mktemp -d "${TMPDIR:-/tmp}/caw-migration.XXXXXX")" || return 0
  if git -C "$root" show "$3:$CAW_MIGRATION_DIR/index.json" >"$tmp/index.json" 2>/dev/null; then
    status="$(python3 -I "$MIGRATION_WRITER" corrections --dir "$tmp" --work "$2" 2>/dev/null | awk -F '\t' '$1 == "status" { print $2 }')"
  fi
  rm -rf "$tmp"
  printf '%s\n' "$status"
}

# True when <rev> holds the migration record of the fix of <work> published (a fix-qa or fix-main way down): each step
# of its way down then commits its own outcomes in its way-down clone, a fast-forward too, since the copy of the
# records on each branch holds only what was recorded there.
caw_migration_recorded() { # kind work rev
  [ "$(caw_migration_status "$@")" = published ]
}

# At "fix done": one line when the record of the fix on developer is not done (a facilitator write that failed, at
# --version or at a step: its steps then went down by the code), so a record left behind is never silent.
caw_migration_left() { # kind work
  local status
  status="$(caw_migration_status "$1" "$2" refs/remotes/origin/developer)"
  [ -n "$status" ] && [ "$status" != "done" ] || return 0
  echo "migration: the record of $2 ends $status on developer: the outcomes it lacks were not recorded (bash tests/caw-work.sh migration $2 show, from a clone of it)"
}

# One step of the way down of a fix merged as the product merges it (scripts/lib/flow-down.sh down_merge): the guide
# of the step printed (migration_guide), then the merge by the situations of the corrections on the lower branch
# (migration_mode, migration_merge_keep: already-fixed and mixed keep the lower branch's version); a conflict, or a
# correction to adapt that git merged cleanly, is left to the session (returns 11, saying what to do); else the merge is
# committed (returns 0) and CAW_MIGRATION_MODE kept for caw_migration_outcomes. No record: one line, and the merge as
# git makes it. The record is read from the clone once the merge is in it: the upper branch brought it.
CAW_MIGRATION_MODE=code
caw_migration_merge() { # work upper lower up dwork dclone
  local work="$1" upper="$2" lower="$3" up="$4" dwork="$5" dclone="$6" files lib=0 msg=() package
  CAW_MIGRATION_MODE=code
  git -C "$dclone" merge -q --no-ff --no-commit "$up" >/dev/null 2>&1 || true
  git -C "$dclone" rev-parse -q --verify MERGE_HEAD >/dev/null ||
    die 1 "the merge of $upper ${up:0:12} into .work/clones/$dwork/$clone_dir did not start (git merge failed): tell the owner"
  # The changelogs by the product (down_versions recorded how), never by git's text merge (BR-9).
  down_changelogs "$dclone" "$up" ||
    die 1 "the changelogs of the way down could not be made in .work/clones/$dwork/$clone_dir (above): the merge is left there; tell the owner"
  if caw_migration_lib; then
    lib=1
    caw_migration_at "$dclone"
    migration_guide "$root" "$work" "$lower"
    migration_read "$root" "$work" "$clone_dir" "$lower"
    CAW_MIGRATION_MODE="$(migration_mode "$lower")"
    migration_merge_keep "$dclone" "$lower" "$CAW_MIGRATION_MODE" || CAW_MIGRATION_MODE=code
  fi
  files="$(git -C "$dclone" diff --name-only --diff-filter=U | tr '\n' ' ')"
  if [ -n "$files" ]; then
    echo "conflict: ${files% }"
    package="$(down_package "$work" "$dclone" "$lower" "$up")"
    echo "next: adapt each file in .work/clones/$dwork/$clone_dir keeping the fix and the newer work of $lower (the development version never goes back)${package:+, the analysis package in $package}, git add, git commit; then bash tests/caw-work.sh down $work names the proof of what the adaptation touches"
    [ "$lib" = 0 ] || migration_conflict_line "$work" "$lower" "$CAW_MIGRATION_MODE"
    return 11
  fi
  if [ "$CAW_MIGRATION_MODE" = adapt ]; then
    migration_adapt_line "$up" "$upper" ".work/clones/$dwork/$clone_dir"
    echo "next: apply the instructions of the guide in .work/clones/$dwork/$clone_dir, git add, git commit; then record each outcome ($MIGRATION_CMD $work outcome --id <C-n> --step $lower merged|synchronized|adapted; adapted with its notes under \"### Step $lower\" of the guide); then bash tests/caw-work.sh down $work names the proof of what the adaptation touches"
    return 11
  fi
  msg=(-m "Merge $upper ${up:0:12} into $lower: the way down")
  [ -z "${MIGRATION_NOTE:-}" ] || msg+=(-m "By its migration record, $MIGRATION_NOTE.")
  git -C "$dclone" commit -q "${msg[@]}" >/dev/null 2>&1 ||
    die 1 "the merge commit of the way down could not be made in .work/clones/$dwork/$clone_dir: tell the owner"
}

# The outcomes of a step the flow merged itself (caw_migration_merge), recorded in its way-down clone (each write its
# commit, pushed by the clone's hooks): those of the step (migration_step_outcomes: merged, synchronized), so each
# branch's copy of the records holds the outcome of its own step, written by the step, never guessed later.
caw_migration_outcomes() { # work lower dclone
  local work="$1" lower="$2" dclone="$3"
  caw_migration_lib >/dev/null || return 0
  caw_migration_at "$dclone"
  migration_step_outcomes "$root" "$work" "$lower" "$CAW_MIGRATION_MODE"
}

# The records at the publication of a step (the product's gate --merge, then its fix done): one "migration:" line per
# correction with no outcome on the step and per file of a synchronized correction the step changes; at the last step,
# into developer, the outcomes missing on every step of the fix, then its status done, written and committed in the
# way-down clone (pushed by its hooks): it rides the last step, since nothing is committed on developer outside the
# flow. Never stops the step.
caw_migration_publish() { # work kind lower up dclone
  local work="$1" kind="$2" lower="$3" up="$4" dclone="$5" before step
  caw_migration_lib || return 0
  fetch_origin "$dclone" || { echo "attention: migration: origin could not be fetched into .work/clones/$work-to-$lower: the record is not checked"; return 0; }
  before="$(git -C "$dclone" rev-parse -q --verify "refs/remotes/origin/$lower")" || return 0
  caw_migration_at "$dclone"
  migration_step_check "$root" "$work" "$clone_dir" "$lower" "$dclone" "$before" "$(git -C "$dclone" rev-parse HEAD)" "$up"
  [ "$lower" = developer ] || return 0
  for step in qa developer; do
    [ "$step" != qa ] || [ "$kind" = fix-main ] || continue
    migration_missing "$root" "$work" "$step"
  done
  migration_status "$root" "$work" "done"
}

# The files of an adapted way down that carry nothing new (BR-12 of bugfix-migration: a synchronized step is published
# with no proof): with a correction recorded synchronized on the step, each file that is as the lower branch has it,
# among the files of those corrections (every file, when every correction is synchronized). Prints them, one per line.
caw_migration_synced() { # dclone work lower files
  local dclone="$1" work="$2" lower="$3" files="$4" row outcome rest all=1 synced="" any=0 f ours theirs
  caw_migration_lib >/dev/null || return 0
  caw_migration_at "$dclone"
  migration_read "$root" "$work" "$clone_dir" "$lower" >&2
  for row in ${MIGRATION_ROWS[@]+"${MIGRATION_ROWS[@]}"}; do
    IFS=$'\t' read -r _ _ _ outcome rest <<<"$row"
    if [ "$outcome" = synchronized ]; then
      any=1
      synced+="$(printf '%s\n' "$rest" | tr '\t' '\n')"$'\n'
    else
      all=0
    fi
  done
  [ "$any" = 1 ] || return 0
  while IFS= read -r f; do
    [ -n "$f" ] || continue
    [ "$all" = 1 ] || printf '%s\n' "$synced" | grep -qxF -- "$f" || continue
    ours="$(git -C "$dclone" rev-parse -q --verify "HEAD:$f" 2>/dev/null || echo none)"
    theirs="$(git -C "$dclone" rev-parse -q --verify "refs/remotes/origin/$lower:$f" 2>/dev/null || echo none)"
    [ "$ours" != "$theirs" ] || printf '%s\n' "$f"
  done <<<"$files"
}
