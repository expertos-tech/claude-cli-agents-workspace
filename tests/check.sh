#!/usr/bin/env bash
# shellcheck source-path=SCRIPTDIR
# Gate of the repository, run from its root by whoever maintains it: the product gate on workspace/, then the
# company-terms scan of the whole repository (the files outside workspace/ included). It writes nothing in the
# repository but the git-ignored check ledger of the product gate, a copy under the git-ignored workspace/tmp/ removed
# after it, and (--merge) the execution record of the proofs it runs.
set -uo pipefail

usage() {
  cat <<'USAGE'
Usage: tests/check.sh --merge --base <ref> [--proofs] [--i18n-pending] [--no-cache] [--verbose]
       tests/check.sh --validations --base <ref> [--i18n-pending] [--no-cache] [--verbose]
       tests/check.sh [--part product|maintenance] [check-workspace.sh options]      (the full run, a tool)
       tests/check.sh --list
       tests/check.sh --help

--validations --base <ref>: the deterministic validations of the difference, never a suite (.claude/rules/process.md
step 5): what changed since the merge base of HEAD and <ref>, committed or not, untracked files included. Each prints
PASS, SKIP or FAIL; every one runs, whatever failed before it:
  proof-map    every changed path is in an area of tests/proofs.json or among its paths with no proof
               (python3 -I -B tests/proofs.py unmapped --base <ref>); a path in neither is named and fails;
  caw-layers   the check of the layers (step 3 below), not its scenarios;
  changelogs   the Unreleased of CHANGELOG.md and workspace/CHANGELOG.md (python3 -I
               workspace/scripts/flow-version.py check, its --help): --merge into developer adds --groups (the group
               form kept there: "### <title> (minor|patch)" with "####" categories); --validations (promotions, fixes,
               ways down) and --merge on a fix branch (fix-qa/<slug>, fix-main/<slug>), whose clone writes the
               category form (### Fixed), do not. Each problem is named "<file>:<line>: <reason>" (a group without a
               size, a mixed form, an unknown category) and fails;
  outside      the changed files outside workspace/ (the root, .claude/, tests/, maintainers/, docs/, i18n/): each
               *.json parses; then workspace/scripts/validate.sh, the product's pinned images and configuration, judges a
               copy of them made under the git-ignored workspace/tmp/ and removed after (validate.sh judges only
               files of workspace/; in the copy .claude/ is dot-claude/, which validate.sh would leave out): secrets
               on every file, markdown and mermaid on *.md, shell (shellcheck, with every *.sh of the repository
               copied for its sources) on *.sh, python (ruff check and format) on *.py. Its lines name the real paths;
  product gate workspace/scripts/check-workspace.sh --floor --base <ref> with the options given: its checks other
               than its suites (decisions, custom-terms, i18n, settings, parse, the lint and the secrets of the
               changed files of workspace/);
  index        the check of the index of maintainers/ of step 2 below;
  repo-terms   the company-terms scan of step 2 below: a warning, never a refusal.
  The outside lint runs alongside the product gate (both start containers). Promotions and ways down run it
  (/caw-promote, /caw-bugfix).
--merge --base <ref>: --validations, then, when they passed, on a fix branch (fix-qa/<slug>, fix-main/<slug>, the
  plan of /caw-bugfix) or with --proofs, the check of the proofs
  (python3 -I -B tests/proofs.py check --base <ref>, its --help): for each area the difference touches, each proof of
  the area needs a recorded pass in the execution record of this work clone on a commit that holds the last commit
  of the branch that changed the area, recorded on a clean tree; one missing runs there, alone, through the record,
  and must pass. One line per proof: "proof <area>/<name>: recorded pass on <sha12> (<date>)", or "missing (<why>)"
  then "ran: pass|fail". Areas changed only by paths with no proof: nothing runs. The validations failing: "SKIP
  proofs", exit 1. Any other branch (a work branch into developer, what /caw-merge runs) gets no check of the proofs,
  "SKIP proofs: a work branch": its tests are those workspace/scripts/execute-before-commit.sh names with the base,
  run by /caw-merge before this check (CLAUDE.md "The maintenance process", step 5).
  Both take only --base (required), --i18n-pending, --no-cache and --verbose (passed to the product gate; --verbose
  also to the outside lint), --merge also --proofs; never --part, --all or --floor.

With neither (nor --list), the full run, a tool the owner asks for or the proof of an area that calls it (--all for
every suite whatever changed): every step below, the suites included. The steps of the full run:
  1. workspace/scripts/check-workspace.sh with the options given (for example --all, --base <ref>, --floor,
     --i18n-pending: translation findings are reported as pending and pass, until the release),
     judging the product in workspace/ only;
  2. index: python3 -I -B workspace/scripts/index.py --root maintainers check, the invariants of the index of
     maintainers/ (every entry has its file and every file its entry, the folder of each status, the references, the
     schema, the transitions), once an index exists there (none yet: SKIP), with --part product too;
     repo-terms: the files of the repository, tracked or untracked, outside or inside workspace/ (but
     workspace/custom/), scanned for the lines of the terms list (extended regex, any case; blank and # lines
     ignored). Nothing is exempt here: no history, no changelog. No terms list prints SKIP. A company term is a
     warning, never a refusal (.claude/rules/security.md "What never goes in"): each line that holds a term the owner
     has not accepted prints "WARNING: company term at <path>:<line> — <why> — <what to do>", never the term, the
     route to keep it being bash tests/caw-work.sh push <work> --accept-terms; the scan still passes. A term the owner
     kept (recorded in <terms list>.accepted) is not reported: PASS says how many matching lines it skipped. Only a
     search that failed is a FAIL.
  3. caw-layers: every maintenance skill (.claude/skills/caw-<name>) and rule (.claude/rules/<name>.md) with a
     product counterpart is a layer over it, with its three sections (CLAUDE.md "Layout"; tests/lib/layers.sh); every
     agent (.claude/agents/<name>.md) with a product counterpart workspace/rules/agents/<name>.md is a layer over it,
     with "Mapping" and "CAW rules", and each profile agent (developer, architect, qa, reviewer) must exist; and
     so is .claude/assisted.md, the boxes of /caw-pilot assisted, over workspace/rules/assisted.md;
     the session index .claude/session-index.md is a layer over workspace/AGENTS.md with its three sections, and
     .claude/settings.json registers its SessionStart hook tests/caw-session-index.py; the work folder: .gitignore
     ignores /.work/, and .claude/settings.json keeps .work/ out of the context (claudeMdExcludes) and allows
     Edit(/.work/clones/**);
     caw-layers-tests: tests/test-caw-layers.sh, the scenarios of that check on throwaway trees;
     caw-session-index: tests/test-caw-session-index.sh, the scenarios of the SessionStart hook
     tests/caw-session-index.py on this tree (read only) and on throwaway copies;
     caw-language: tests/test-caw-language.sh, the scenarios of the SessionStart hook tests/caw-language.py (it asks
     for the preferred language when no "language" setting is set) on throwaway folders, never the real settings,
     and that .claude/settings.json registers it;
     caw-ask-question-format: tests/test-caw-ask-question-format.py, the scenarios of tests/caw-ask-question-format.py
     (the once-per-clone choice of root or global for the decision format of AskUserQuestion) on throwaway folders,
     never the real user settings, and that .claude/settings.json registers its three moments;
     caw-session-name: tests/test-caw-session-name.py, the scenarios of tests/caw-session-name.py (the session names
     of the maintenance, the product's naming with this repository's profile) on throwaway copies of a root and a
     clone with a fake registry, and that .claude/settings.json registers the hook and allows the rename;
     caw-migrate-index: tests/test-caw-migrate-index.py, the scenarios of tests/caw-migrate-index.py (the one move of
     maintainers/ to the index, run once by the owner) on throwaway repositories with a bare origin, and its dry run
     of this checkout, read only: the committed answers leave no open question and the result passes the check.
  4. caw-work: tests/test-caw-work.sh, the scenarios of tests/caw-work.sh (work clones under .work/clones/, their
     git hooks, and the git flow: promote, bugfix, down), in a throwaway repository with a local remote; it never
     touches this repository.
     caw-guard: tests/test-caw-guard.sh, the scenarios of the root guard (tests/caw-guard.py and its hook command
     tests/caw-guard.sh, the facade tests/facade/git, the orders of tests/caw-order.py) in a throwaway repository,
     and that .claude/settings.json registers them.
  5. review-fixtures: tests/test-review-fixtures.sh, the judge of tests/review-fixtures.sh and the fixture set (one
     BLOCKER fixture per hard rule of workspace/rules/security.md), with made-up reports. The fixtures themselves run
     against the reviewer only when the owner asks, or a request changes the review rules or the fixtures (bash
     tests/review-fixtures.sh --help): they call the model.

--list: prints the areas of the repository (tests/proofs.json, through python3 -I -B tests/proofs.py list): for each,
what it proves and when, its paths and the proofs whoever changes it calls; then the paths with no proof. Nothing else
runs; its exit code is that of tests/proofs.py.

--part product|maintenance: the full run of one of the two projects of this repository (--part product is the proof
of the product gate's area, tests/proofs.json). A usage error with --merge or --validations, which judge what changed
in both projects.
  product      steps 1 and 2 (index, repo-terms) only: the product gate with the options given; none of the maintenance's
               suites (caw-layers to review-fixtures).
  maintenance  every step, the product gate with --floor added: none of the product's script suites, its other
               checks (i18n of the documents of the repository, decisions, terms, the lint of changed files) still
               run.
Without it, both.

Terms list (company terms that must never reach the public repository), the first that exists:
  1. $AIWP_TERMS_FILE (set but missing: the gate fails);
  2. $AIWP_WORKSPACE/custom/core-terms.txt, the custom layer of a work workspace;
     AIWP_WORKSPACE defaults to $HOME/Development/ai-workspace;
  3. workspace/custom/core-terms.txt (git-ignored), the product gate's own lookup.
The list found is passed to the product gate as AIWP_TERMS_FILE; with accepted terms, a private temporary copy of the
list without them is passed instead. repo-terms prints where a term is, never the line; the product gate's
custom-terms prints its matching lines: never paste them into an issue, a commit or a pull request.

Exit codes: 0 every check passed; 1 a check failed (--merge: a validation, an unmapped path, or a proof that ran
failed); 2 usage error (--merge, --validations: also a <ref> with no merge base with HEAD).

Examples:
  bash tests/check.sh --list                                                 # the areas and their proofs
  bash tests/check.sh --merge --base origin/developer --i18n-pending         # what /caw-merge runs
  bash tests/check.sh --merge --proofs --base origin/developer --i18n-pending  # with the check of the area proofs
  bash tests/check.sh --validations --base origin/qa --i18n-pending          # the validations of a difference
  bash tests/check.sh --all
  bash tests/check.sh --all --base "$(git rev-list --max-parents=0 HEAD)"   # judge every file since the first commit
  bash tests/check.sh --part product --all --base v0.2.0                     # the product's full proof of a production
USAGE
}

for arg in "$@"; do
  case "$arg" in --help | -h) usage; exit 0 ;; esac
done

# --list: the map of proofs, alone.
if [ "${1:-}" = "--list" ]; then
  [ $# -eq 1 ] || { echo "error: --list takes no other option" >&2; exit 2; }
  exec python3 -I -B "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)/tests/proofs.py" list
fi

# The mode (full, validations, merge), --part, --base and --proofs, taken out of the options the product gate gets.
mode=full
part=""
proofs=""
base=""
gate_args=()
set_mode() {
  [ "$mode" = full ] || { echo "error: --merge and --validations are two modes: give one" >&2; exit 2; }
  mode="$1"
}
while [ $# -gt 0 ]; do
  case "$1" in
    --merge | --validations)
      set_mode "${1#--}"
      shift
      ;;
    --proofs)
      proofs=1
      shift
      ;;
    --part)
      [ $# -ge 2 ] || { echo "error: --part needs product or maintenance" >&2; exit 2; }
      part="$2"
      shift 2
      ;;
    --part=*)
      part="${1#--part=}"
      shift
      ;;
    --base)
      [ $# -ge 2 ] || { echo "error: --base needs a ref" >&2; exit 2; }
      base="$2"
      gate_args+=(--base "$2")
      shift 2
      ;;
    --base=*)
      base="${1#--base=}"
      gate_args+=("$1")
      shift
      ;;
    *)
      gate_args+=("$1")
      shift
      ;;
  esac
done
verbose=""
[ -z "$proofs" ] || [ "$mode" = merge ] || { echo "error: --proofs goes only with --merge" >&2; exit 2; }
if [ "$mode" != full ]; then
  [ -z "$part" ] || { echo "error: --$mode judges what changed in both projects: it takes no --part" >&2; exit 2; }
  [ -n "$base" ] || { echo "error: --$mode needs --base <ref>" >&2; exit 2; }
  extra=()
  set -- ${gate_args[@]+"${gate_args[@]}"}
  while [ $# -gt 0 ]; do
    case "$1" in
      --base) shift 2 ;;
      --base=*) shift ;;
      --i18n-pending | --no-cache | --verbose)
        [ "$1" != --verbose ] || verbose=--verbose
        extra+=("$1")
        shift
        ;;
      *)
        echo "error: --$mode takes only --base, --i18n-pending, --no-cache and --verbose, not $1" >&2
        exit 2
        ;;
    esac
  done
  gate_args=(--floor --base "$base" ${extra[@]+"${extra[@]}"})
else
  case "$part" in
    "" | product) ;;
    maintenance) gate_args+=(--floor) ;;
    *) echo "error: --part takes product or maintenance, not $part" >&2; exit 2 ;;
  esac
fi
set -- ${gate_args[@]+"${gate_args[@]}"}

repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
gate="$repo/workspace/scripts/check-workspace.sh"
[ -f "$gate" ] || { echo "error: product gate not found: $gate" >&2; exit 2; }
[ -r "$repo/tests/lib/terms.sh" ] || { echo "error: tests/lib/terms.sh not found" >&2; exit 2; }
# shellcheck source=lib/terms.sh
. "$repo/tests/lib/terms.sh"
[ -r "$repo/tests/lib/layers.sh" ] || { echo "error: tests/lib/layers.sh not found" >&2; exit 2; }
# shellcheck source=lib/layers.sh
. "$repo/tests/lib/layers.sh"

list="$(terms_list "$repo")" || { echo "error: AIWP_TERMS_FILE names no file: $AIWP_TERMS_FILE" >&2; exit 1; }
failed=0
# The terms a scan reports (active), the ones the owner accepted (tests/lib/terms.sh) and the matches of repo-terms
# (hits), in private temporary files.
active="$(mktemp)"
accepted="$(mktemp)"
hits="$(mktemp)"
trap 'rm -f "$active" "$accepted" "$hits"' EXIT
if [ -n "$list" ]; then
  terms_active "$list" >"$active"
  terms_accepted "$list" >"$accepted"
fi

# The product gate on workspace/ with the options given, the terms list passed as AIWP_TERMS_FILE (without the
# accepted terms when there are some). Exits 2 on its usage error; a failure sets failed.
product_gate() {
  local rc
  echo "== product gate (workspace/)"
  if [ -z "$list" ]; then
    bash "$gate" "$@"
  elif [ -s "$accepted" ]; then
    AIWP_TERMS_FILE="$active" bash "$gate" "$@"
  else
    AIWP_TERMS_FILE="$list" bash "$gate" "$@"
  fi
  rc=$?
  [ "$rc" -eq 2 ] && exit 2
  [ "$rc" -eq 0 ] || failed=1
}

# The index of maintainers/ (index-json part 4, BR-4; step 2 of the usage): index.py check on its data root, once an
# index exists there; both parts, since a promotion of either moves its requests. A failure sets failed.
index_check() {
  local idx_out
  if [ -f "$repo/maintainers/requests/index.json" ] || [ -f "$repo/maintainers/plans/index.json" ] ||
    [ -f "$repo/maintainers/archive/index.json" ]; then
    if idx_out="$(python3 -I -B "$repo/workspace/scripts/index.py" --root "$repo/maintainers" check 2>&1)"; then
      echo "PASS index"
    else
      printf '%s\n' "$idx_out"
      echo "FAIL index: the index of maintainers/ above (python3 -I -B workspace/scripts/index.py --root maintainers check);" \
        "a person, never the model, fixes a broken index with the script"
      failed=1
    fi
  else
    echo "SKIP index: maintainers/ has no index yet"
  fi
}
# The suites of the maintenance (none with --part product).
maintenance_suites() {
  if check_caw_layers "$repo"; then
    echo "PASS caw-layers"
  else
    echo "FAIL caw-layers: a layer (skill, rule, agent, the boxes, session index) must point at its product file and" \
      "hold its sections, the settings must register the session index hook, and .gitignore and the settings must" \
      "hold the work folder's entries (CLAUDE.md, tests/lib/layers.sh)"
    failed=1
  fi
  if layers_out="$(bash "$repo/tests/test-caw-layers.sh" 2>&1)"; then
    echo "PASS caw-layers-tests"
  else
    printf '%s\n' "$layers_out"
    echo "FAIL caw-layers-tests: the scenarios of tests/lib/layers.sh above failed (bash tests/test-caw-layers.sh)"
    failed=1
  fi
  if index_out="$(bash "$repo/tests/test-caw-session-index.sh" 2>&1)"; then
    echo "PASS caw-session-index"
  else
    printf '%s\n' "$index_out"
    echo "FAIL caw-session-index: the scenarios of tests/caw-session-index.py above failed" \
      "(bash tests/test-caw-session-index.sh)"
    failed=1
  fi
  if language_out="$(bash "$repo/tests/test-caw-language.sh" 2>&1)"; then
    echo "PASS caw-language"
  else
    printf '%s\n' "$language_out"
    echo "FAIL caw-language: the scenarios of tests/caw-language.py above failed (bash tests/test-caw-language.sh)"
    failed=1
  fi
  if format_out="$(python3 -I -B "$repo/tests/test-caw-ask-question-format.py" 2>&1)"; then
    echo "PASS caw-ask-question-format"
  else
    printf '%s\n' "$format_out"
    echo "FAIL caw-ask-question-format: the scenarios of tests/caw-ask-question-format.py above failed" \
      "(python3 -I -B tests/test-caw-ask-question-format.py)"
    failed=1
  fi
  if names_out="$(python3 -I -B "$repo/tests/test-caw-session-name.py" 2>&1)"; then
    echo "PASS caw-session-name"
  else
    printf '%s\n' "$names_out"
    echo "FAIL caw-session-name: the scenarios of tests/caw-session-name.py above failed" \
      "(python3 -I -B tests/test-caw-session-name.py)"
    failed=1
  fi
  if migrate_out="$(python3 -I -B "$repo/tests/test-caw-migrate-index.py" 2>&1)"; then
    echo "PASS caw-migrate-index"
  else
    printf '%s\n' "$migrate_out"
    echo "FAIL caw-migrate-index: the scenarios of tests/caw-migrate-index.py above failed" \
      "(python3 -I -B tests/test-caw-migrate-index.py)"
    failed=1
  fi
  if caw_out="$(bash "$repo/tests/test-caw-work.sh" 2>&1)"; then
    echo "PASS caw-work"
  else
    printf '%s\n' "$caw_out"
    echo "FAIL caw-work: the scenarios of tests/caw-work.sh above failed (bash tests/test-caw-work.sh)"
    failed=1
  fi
  if guard_out="$(bash "$repo/tests/test-caw-guard.sh" 2>&1)"; then
    echo "PASS caw-guard"
  else
    printf '%s\n' "$guard_out"
    echo "FAIL caw-guard: the scenarios of the root guard above failed (bash tests/test-caw-guard.sh)"
    failed=1
  fi
  if fixtures_out="$(bash "$repo/tests/test-review-fixtures.sh" 2>&1)"; then
    echo "PASS review-fixtures"
  else
    printf '%s\n' "$fixtures_out"
    echo "FAIL review-fixtures: the review fixtures or their judge above (bash tests/test-review-fixtures.sh)"
    failed=1
  fi
}
# Reads the output of git grep -z -n on stdin (path NUL line NUL text, one match per line) and prints "<path>:<line>"
# for each match, never its text.
term_locations() {
  python3 -I -B -c '
import sys

data = sys.stdin.buffer.read()
at = 0
while at < len(data):
    path_end = data.index(b"\0", at)
    line_end = data.index(b"\0", path_end + 1)
    text_end = data.find(b"\n", line_end + 1)
    path = data[at:path_end].decode("utf-8", "replace")
    print(path + ":" + data[path_end + 1 : line_end].decode("ascii", "replace"))
    at = len(data) if text_end < 0 else text_end + 1
'
}

# The company-terms scan of the whole repository (step 2 of the usage). A company term is a warning, never a refusal
# (.claude/rules/security.md "What never goes in"): each line that holds a term the owner has not accepted prints one
# WARNING line with its path and line number, never the term, and the scan passes; only a search that failed sets
# failed. The terms the owner accepted are not reported, only counted.
repo_terms() {
  local grc note skipped n work="<work>" up loc
  if [ -z "$list" ]; then
    echo "SKIP repo-terms: no terms list (set AIWP_TERMS_FILE or AIWP_WORKSPACE)"
  elif [ ! -s "$active" ] && [ ! -s "$accepted" ]; then
    echo "SKIP repo-terms: the terms list holds no term"
  else
    grc=1
    if [ -s "$active" ]; then
      grc=0
      git -C "$repo" grep -z -n -I -i -E --untracked -f "$active" -- . ':(exclude)workspace/custom/' >"$hits" ||
        grc=$?
    fi
    note=""
    if [ -s "$accepted" ]; then
      skipped="$(git -C "$repo" grep -c -I -i -E --untracked -f "$accepted" -- . ':(exclude)workspace/custom/' \
        2>/dev/null | awk -F: '{ s += $NF } END { print s + 0 }')"
      note=" (skipped $skipped matching line(s) of company terms the owner accepted)"
    fi
    case "$grc" in
      1) echo "PASS repo-terms$note" ;;
      0)
        # The work of this clone names the route to keep a term; outside a work clone, the placeholder.
        case "$repo" in */.work/clones/*/*) up="${repo%/*}"; work="${up##*/}" ;; esac
        n=0
        while IFS= read -r loc; do
          echo "WARNING: company term at $loc — this repository is public: once merged, anyone can read it — reword" \
            "it without the name, or keep it: bash tests/caw-work.sh push $work --accept-terms (the owner confirms;" \
            "that term is not asked again)"
          n=$((n + 1))
        done < <(term_locations <"$hits")
        echo "PASS repo-terms: a warning, not a refusal: $n line(s) above hold a company term the owner has not" \
          "accepted$note"
        ;;
      *)
        echo "FAIL repo-terms: the search failed (git grep $grc)"
        failed=1
        ;;
    esac
  fi
}

# The path of a changed file in the copy of the outside lint: every .claude folder becomes dot-claude, which
# validate.sh does not leave out.
outside_copy_path() {
  local p="/$1"
  p="${p//\/.claude\//\/dot-claude\/}"
  printf '%s\n' "${p#/}"
}

# The lint of the changed files outside workspace/ listed in <list> (one path of the repository per line), through
# workspace/scripts/validate.sh on a copy under the git-ignored workspace/tmp/, removed after (see usage, "outside").
# Prints its lines with the real paths; returns 1 on a finding or when it could not run.
outside_lint() {
  local files="$1" dir at p q checks="secrets" n=0 md="" sh="" py="" bad=0 json_bad=""
  if [ ! -s "$files" ]; then
    echo "SKIP outside: no changed file outside workspace/"
    return 0
  fi
  while IFS= read -r p; do
    case "$p" in
      *.json) python3 -I -c 'import json, sys; json.load(open(sys.argv[1], encoding="utf-8"))' "$repo/$p" 2>/dev/null ||
        json_bad="$json_bad $p" ;;
    esac
  done <"$files"
  if [ -n "$json_bad" ]; then
    echo "  not one JSON document:$json_bad"
    bad=1
  fi
  if ! mkdir -p "$repo/workspace/tmp" || ! dir="$(mktemp -d "$repo/workspace/tmp/caw-validations.XXXXXX")"; then
    echo "FAIL outside: the copy under workspace/tmp/ could not be made"
    return 1
  fi
  at="tmp/${dir##*/}"
  : >"$dir.list"
  while IFS= read -r p; do
    q="$(outside_copy_path "$p")"
    if ! { mkdir -p "$dir/$(dirname "$q")" && cp -p "$repo/$p" "$dir/$q"; }; then
      bad=1
      echo "  $p could not be copied"
      continue
    fi
    printf '%s/%s\n' "$at" "$q" >>"$dir.list"
    n=$((n + 1))
    case "$p" in
      *.md) md=1 ;;
      *.sh) sh=1 ;;
      *.py) py=1 ;;
    esac
  done <"$files"
  # The scripts a changed one may source (shellcheck -x follows them, ../workspace/scripts/ included): every *.sh of
  # the repository, copied in place and never judged.
  if [ -n "$sh" ]; then
    while IFS= read -r p; do
      q="$(outside_copy_path "$p")"
      [ -e "$dir/$q" ] || [ ! -f "$repo/$p" ] || { mkdir -p "$dir/$(dirname "$q")" && cp -p "$repo/$p" "$dir/$q"; } ||
        true
    done < <(git -C "$repo" ls-files -- '*.sh')
  fi
  [ -z "$md" ] || checks="$checks,markdown,mermaid"
  [ -z "$sh" ] || checks="$checks,shell"
  [ -z "$py" ] || checks="$checks,python"
  if ! bash "$repo/workspace/scripts/validate.sh" --path "$at" --only "$checks" --files "$dir.list" $verbose \
    >"$dir.out" 2>&1; then
    bad=1
  fi
  sed -e "s#/work/$at/##g" -e "s#$at/##g" -e 's#dot-claude/#.claude/#g' -e 's/^/  /' "$dir.out"
  rm -rf "${dir:?}" "$dir.list" "$dir.out"
  if [ "$bad" -eq 0 ]; then
    echo "PASS outside ($n file(s): json, $checks)"
  else
    echo "FAIL outside: the changed files outside workspace/ above ($n file(s): json, $checks)"
  fi
  return "$bad"
}

# The Unreleased of both changelogs (see usage, "changelogs"): workspace/scripts/flow-version.py check on each that
# exists, with --groups in a merge into developer (a fix branch aside). A problem sets failed.
changelogs_check() {
  local f out branch bad=0 flag=() files=()
  if [ "$mode" = merge ]; then
    branch="$(git -C "$repo" symbolic-ref -q --short HEAD 2>/dev/null || true)"
    case "$branch" in fix-*) ;; *) flag=(--groups) ;; esac
  fi
  for f in CHANGELOG.md workspace/CHANGELOG.md; do
    [ ! -f "$repo/$f" ] || files+=("$f")
  done
  if [ "${#files[@]}" -eq 0 ]; then
    echo "SKIP changelogs: no CHANGELOG.md"
    return 0
  fi
  if [ ! -f "$repo/workspace/scripts/flow-version.py" ]; then
    echo "FAIL changelogs: workspace/scripts/flow-version.py not found"
    failed=1
    return 0
  fi
  for f in "${files[@]}"; do
    if ! out="$(cd "$repo" && python3 -I workspace/scripts/flow-version.py check ${flag[@]+"${flag[@]}"} "$f" 2>&1)"; then
      printf '%s\n' "$out" | sed 's/^/  /'
      bad=1
    fi
  done
  if [ "$bad" -eq 0 ]; then
    echo "PASS changelogs (${files[*]}${flag[*]:+: groups})"
  else
    echo "FAIL changelogs: the Unreleased above (python3 -I workspace/scripts/flow-version.py check${flag[*]:+ ${flag[*]}}):" \
      "groups \"### <title> (minor)\" or \"(patch)\" with \"####\" categories, every entry in one (.claude/rules/docs.md \"Changelogs\")"
    failed=1
  fi
}

# The validations of the difference since the merge base of HEAD and $base (see usage), no suite; a failure sets
# failed. Exits 2 when $base has no merge base with HEAD.
validations() {
  local since out rc outside_out outside_list pid
  since="$(git -C "$repo" merge-base HEAD "$base" 2>/dev/null)" ||
    { echo "error: --base $base: no merge base with HEAD (fetch it, or name another ref)" >&2; exit 2; }
  echo "== validations: the difference since ${since:0:12} ($base), no suite"
  if out="$(python3 -I -B "$repo/tests/proofs.py" unmapped --base "$base" 2>&1)"; then
    echo "PASS proof-map"
  else
    printf '%s\n' "$out" | sed 's/^/  /'
    echo "FAIL proof-map: the changed paths above are in no area of tests/proofs.json and not among its paths with" \
      "no proof: add each to the area whose proofs judge it, or to no_proof (bash tests/check.sh --list)"
    failed=1
  fi
  if check_caw_layers "$repo"; then
    echo "PASS caw-layers"
  else
    echo "FAIL caw-layers: a layer (skill, rule, agent, the boxes, session index) must point at its product file and" \
      "hold its sections, the settings must register the session index hook, and .gitignore and the settings must" \
      "hold the work folder's entries (CLAUDE.md, tests/lib/layers.sh)"
    failed=1
  fi
  changelogs_check
  outside_list="$(mktemp)"
  outside_out="$(mktemp)"
  {
    git -C "$repo" -c core.quotePath=false diff --name-only --no-renames --diff-filter=d "$since"
    git -C "$repo" -c core.quotePath=false ls-files --others --exclude-standard
  } | { grep -v '^workspace/' || true; } | sort -u | while IFS= read -r p; do
    [ -f "$repo/$p" ] && [ ! -L "$repo/$p" ] && printf '%s\n' "$p"
  done >"$outside_list"
  # The outside lint alongside the product gate: both wait on containers.
  outside_lint "$outside_list" >"$outside_out" 2>&1 &
  pid=$!
  product_gate "$@"
  rc=0
  wait "$pid" || rc=$?
  echo "== outside workspace/"
  cat "$outside_out"
  rm -f "$outside_list" "$outside_out"
  [ "$rc" -eq 0 ] || failed=1
  echo "== repository"
  index_check
  repo_terms
}

if [ "$mode" != full ]; then
  validations "$@"
  if [ "$mode" = merge ]; then
    echo "== proofs (tests/proofs.json, the execution record)"
    # A fix branch keeps the check of its area proofs (the plan of /caw-bugfix); a work branch is tested by the tests
    # execute-before-commit.sh names, so it gets the check only with --proofs.
    case "$(git -C "$repo" symbolic-ref -q --short HEAD 2>/dev/null || true)" in fix-*) proofs=1 ;; esac
    if [ "$failed" -ne 0 ]; then
      echo "SKIP proofs: the validations above failed: fix them, then run --merge again"
    elif [ -z "$proofs" ]; then
      echo "SKIP proofs: a work branch: its tests are those workspace/scripts/execute-before-commit.sh names with the" \
        "base, run before this check (--proofs checks the area proofs too)"
    else
      python3 -I -B "$repo/tests/proofs.py" check --base "$base"
      rc=$?
      [ "$rc" -eq 2 ] && exit 2
      [ "$rc" -eq 0 ] || failed=1
    fi
  fi
  exit "$failed"
fi

product_gate "$@"
echo "== repository"
index_check
if [ "$part" = product ]; then
  echo "SKIP the maintenance's suites (--part product): caw-layers to review-fixtures"
else
  maintenance_suites
fi
repo_terms

exit "$failed"
