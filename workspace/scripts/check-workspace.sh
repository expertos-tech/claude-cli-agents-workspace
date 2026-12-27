#!/usr/bin/env bash
# Gate of the workspace repo: checks what a branch changed, with the checks that fit those paths.
# Runs on the checkout holding this script; it writes only under the git-ignored .history/: the check ledger and a temporary copy for the secrets scan.
# The product may sit in a subfolder of its git repo (workspace/ of the public repo): every path is relative to the
# folder above scripts/, and changes outside it are not this gate's.
# The check_* functions are called by name through step: SC2329 (never invoked) does not apply.
# shellcheck disable=SC2329
set -euo pipefail

# Script suites, relative to scripts/. Each runs when what it tests changed (suite_inputs), the scripts and libraries it calls included.
# A suite missing from disk FAILS the gate: nothing is skipped silently.
# The suites run in parallel (--jobs). One that cannot run beside another (a shared temporary folder, port or lock) is
# written "serial:<path>" and runs alone, after the parallel ones.
SUITES="
tests/test-projects-layout.sh
tests/check-workspace/test-check-workspace.sh
tests/guard-subagent-model/test-guard-subagent-model.sh
tests/guard-bash/test-guard-bash.sh
tests/setup-claude/test-setup-claude.sh
tests/attempts/test-attempts.sh
tests/index/test-index.sh
tests/heavy-run/test-heavy-run.sh
tests/aiwp-cmds/test-aiwp-cmds.sh
tests/aiwp-gate/test-aiwp-gate.sh
tests/git-flow/test-git-flow.sh
tests/aiwp-project-state/test-aiwp-project-state.sh
tests/custom-repos/test-custom-repos.sh
tests/aiwp/test-aiwp.sh
tests/aiwp-update/test-aiwp-update.sh
tests/aiwp-update-list/test-aiwp-update-list.sh
tests/pilot-mode/test-pilot-mode.sh
tests/sync-env/test-sync-env.sh
tests/run-tools/test-run-tools.sh
tests/my-docker/test-my-docker.sh
tests/docker-fix/test-docker-fix.sh
tests/workspace-import/test-workspace-import.sh
tests/workspace-import/test-workspace-import-folders.sh
tests/workspace-import/test-workspace-import-git.sh
tests/docker-network/test-docker-network.sh
tests/playground/test-playground.sh
tests/qa-copy/test-qa-copy.sh
tests/sonar/test-sonar.sh
tests/execute-before-commit/test-execute-before-commit.sh
"

# Locales every document of the product repository is translated to (check_i18n).
I18N_LOCALES="pt-BR es"

# Order of the validate.sh checks in --only (its own order, so the report reads the same).
CHECK_ORDER="secrets vuln iac shell dockerfile markdown mermaid terraform python typescript coverage"

# Prints the command reference.
usage() {
  cat <<'USAGE'
Usage: scripts/check-workspace.sh [--base <ref>] [--all] [--floor] [--jobs <n>] [--no-cache] [--i18n-pending] [--verbose] [--help]

Gate of the product repository, a maintenance tool. It judges the checkout that holds this script, from any cwd. When
that folder is a subfolder of its git repo, only the paths inside it count, relative to it.
In an installed workspace (.aiwp/manifest.json at the root: a read-only core, not a git repository) it checks
nothing: it prints one line saying so and exits 2. There, a project is checked with /merge and scripts/validate.sh.

Changed paths: git diff against the merge-base of HEAD and <ref> (working tree included), plus untracked files.

Checks, cheapest first, with the time of each; the gate stops at the first failure, unless --all (PASS/FAIL per line):
  decisions   no two docs/decisions/NNNN-*.md share a number; no folder or no record passes
  custom-terms  no file of this repo, tracked or untracked, matches a line of the terms list (extended
              regex, any case; blank and # lines ignored), so what belongs to one company stays in the custom
              layer (rules/rules.md "Custom layer"). The list is the file named by AIWP_TERMS_FILE, else
              custom/core-terms.txt; in a linked worktree that file is read from the main checkout.
              AIWP_TERMS_FILE naming no file fails. No list prints SKIP and passes
  i18n        only when the root of the git repo holding the product has an i18n/ folder (the product
              repository; an installed workspace has none and prints SKIP): every document has a translation
              i18n/<locale>/<path> for each locale of I18N_LOCALES, whose line 1 is exactly
              "<!-- source: <path> sha256:<sha256 of the English file> -->", and every file under
              i18n/<locale>/ translates a document that exists. <path> is relative to the repo root. Documents:
              every README.md of the repo and every .md of the root docs/; in the product, every .md of its
              docs/ and of tools/<name>/docs/. Never under i18n/, .claude/, tmp/, docs/decisions/ (of the
              root or the product) or node_modules/ (any depth); git-ignored files are not listed. With
              --i18n-pending (translations are updated at the release) every finding prints as "pending: ..."
              and i18n passes as "PASS i18n (<n> pending translations)"; never cached
  settings    rules/agents/settings.json is exactly one JSON document, when changed
  parse       changed files under tools/ parse (*.sh, *.json, *.py), when there are any
  validate    scripts/validate.sh --only <list> --files <changed files>; the list is always "secrets",
              judged on the changed files only, so a secret elsewhere in the checkout (projects/ holds other
              repos) is not the branch's; plus, by changed path, the lint ones judged on the changed files only:
                *.md, *.mmd             markdown, mermaid
                *.sh                    shell
                Dockerfile*             dockerfile, iac
                docker/                 vuln, iac
                *.py                    python
                *.ts, *.tsx             typescript
                *.tf                    terraform
                a folder with .coveragerc  coverage
  suites      each script suite (listed at the top of this script) whose inputs changed, the scripts and
              libraries it calls included; a suite with the same inputs prints CACHED (rules/scripts.md "Check ledger");
              never with --floor. They run in parallel, up to --jobs at a time, a suite marked serial alone after
              them; each one's lines are printed together, with its time, in the order of the list. A failing
              suite stops none already running: every result is printed, and no suite starts after it, unless
              --all (those print NOT RUN). A suite whose process ends with no result (killed outright) fails;
              with no mv or no sleep on PATH no suite runs, and the gate fails

A defect outside the diff does not fail the gate; one in a changed file does. Changed paths under
tools/ add nothing to the validate list and are never lint-gated (rules/rules.md "Workspace layout");
their secrets are still scanned, by a validate run of their own (--only secrets).
No changed path at all is printed as a NOTE: only the whole-checkout checks had anything to judge.

Options:
  --base <ref>  Branch to compare with. Default: main.
  --all         Full report: every suite, whatever changed, and every check after a failure.
  --floor       Skip the script suites; every other check still runs.
  --jobs <n>    Script suites run at the same time. Default: the processors of the machine, at most the number
                of selected suites. 1 runs them one after another.
  --no-cache    Run every check even when the check ledger holds a PASS for the same inputs.
  --i18n-pending  Report each i18n finding as "pending: <finding>" and pass i18n, with the count in its PASS
                line: translations wait for the release. git failing still fails.
  --verbose     Print the full output of every check instead of the last 30 lines of failures.
  --help        Show this help.

Environment:
  AIWP_TERMS_FILE  Terms list of the custom-terms check, in place of custom/core-terms.txt.

Exit codes: 0 every check passed; 1 a check failed; 2 usage error.
Also 2: not a git checkout, or an installed workspace (nothing checked).
The checkout runs its own copy of this gate: a branch that changes the gate is judged by its changed copy.

Example:
  bash scripts/check-workspace.sh --base main
USAGE
}

# Prints an error and exits with the given code.
die() {
  local code="$1"
  shift
  echo "error: $*" >&2
  exit "$code"
}

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
base="main"
verbose=0
all=0
floor=0
i18n_pending=0
jobs=""

while [ $# -gt 0 ]; do
  case "$1" in
    --base)
      [ $# -ge 2 ] || die 2 "--base needs a value"
      [ -n "$2" ] || die 2 "--base needs a value"
      base="$2"
      shift
      ;;
    --all) all=1 ;;
    --floor) floor=1 ;;
    --jobs)
      [ $# -ge 2 ] || die 2 "--jobs needs a value"
      case "$2" in '' | *[!0-9]*) die 2 "--jobs needs a whole number of 1 or more: $2" ;; esac
      [ "$((10#$2))" -ge 1 ] || die 2 "--jobs needs a whole number of 1 or more: $2"
      jobs="$((10#$2))"
      shift
      ;;
    --no-cache) export CHECK_LEDGER_DISABLE=1 ;;
    --i18n-pending) i18n_pending=1 ;;
    --verbose) verbose=1 ;;
    --help | -h)
      usage
      exit 0
      ;;
    *) die 2 "unknown option: $1" ;;
  esac
  shift
done

if [ -f "$root/.aiwp/manifest.json" ]; then
  echo "check-workspace: an installed workspace has a read-only core and no git repository; this gate runs only in the product repository. Check a project with /merge or scripts/validate.sh."
  exit 2
fi
command -v git >/dev/null 2>&1 || die 2 "git not found"
git -C "$root" rev-parse --git-dir >/dev/null 2>&1 || die 2 "not a git checkout: $root"
git -C "$root" rev-parse --verify -q "$base^{commit}" >/dev/null || die 2 "base not found: $base"
merge_base="$(git -C "$root" merge-base HEAD "$base" 2>/dev/null)" || die 1 "no common ancestor between HEAD and $base"

LEDGER_ROOT="$root"
# shellcheck source=scripts/check-ledger.sh
. "$root/scripts/check-ledger.sh"
logdir="$(mktemp -d)"
# The process groups of the suites still running (each suite runs in a group of its own, start_suite): the gate that
# exits before they end (an interrupt, an error) stops them, with every command they run. A background job of a
# script ignores SIGINT, so a Ctrl-C alone would leave them running.
suite_pids=""
# Stops every suite still running, its whole process group.
stop_suites() {
  local pid
  for pid in $suite_pids; do kill -TERM -- "-$pid" 2>/dev/null || true; done
}
trap 'stop_suites; rm -rf "$logdir"' EXIT
failed=0
changed_list=()

# Fills changed_list with the changed paths: diff to the merge-base (renames as two paths) plus untracked files.
# Relative to $root (diff --relative, ls-files from $root), so a product in a subfolder of its repo sees its own paths.
# NUL-separated, because git quotes a name holding a quote, tab or backslash on any other output, and such a line
# matches no rule. A git that fails stops the gate: an empty list would pass every check.
read_changed_paths() {
  local list="$logdir/changed.list" p
  git -C "$root" diff --relative --name-only --no-renames -z "$merge_base" >"$list" || die 1 "git diff failed: the changed paths are unknown"
  git -C "$root" ls-files --others --exclude-standard -z >>"$list" || die 1 "git ls-files failed: the changed paths are unknown"
  changed_list=()
  while IFS= read -r -d '' p; do
    changed_list+=("$p")
  done <"$list"
  if [ "${#changed_list[@]}" -eq 0 ]; then echo "NOTE no changed paths against $base: only the whole-checkout checks judge anything"; fi
}

# Returns 0 when path $1 is among the changed paths.
changed_has() {
  local p
  for p in ${changed_list[@]+"${changed_list[@]}"}; do
    if [ "$p" = "$1" ]; then return 0; fi
  done
  return 1
}

# Returns 0 when a changed path lies under folder $1.
changed_under() {
  local p
  for p in ${changed_list[@]+"${changed_list[@]}"}; do
    case "$p" in "$1"/*) return 0 ;; esac
  done
  return 1
}

# Runs one check, prints PASS/FAIL with its time, and shows its output: all of it with --verbose, else the lines that
# say what ran and the last 30 lines of a failure. Stops the gate at the first failure, unless --all.
step() {
  local name="$1" started="$SECONDS" note
  shift
  if "$@" >"$logdir/$name.log" 2>&1; then
    note=""
    if [ -s "$logdir/$name.note" ]; then note=" ($(cat "$logdir/$name.note"))"; fi
    echo "PASS $name$note ($((SECONDS - started))s)"
    if [ "$verbose" -eq 1 ]; then cat "$logdir/$name.log"; else { grep -E '^(CACHED|SLOW|SKIP|suite ok:|pending:)' "$logdir/$name.log" || true; } | sed 's/^/  /'; fi
  else
    echo "FAIL $name ($((SECONDS - started))s)"
    failed=1
    if [ "$verbose" -eq 1 ]; then cat "$logdir/$name.log"; else tail -n 30 "$logdir/$name.log" | sed 's/^/  /'; fi
    if [ "$all" -eq 0 ]; then exit 1; fi
  fi
}

# Prints "<number> <file>" for each docs/decisions/NNNN-*.md, sorted by number (0002 and 002 are the same number).
decision_numbers() {
  local f entry number
  # Any case of the extension: on a case-insensitive disk .MD is the same kind of file, and it takes the number too.
  for f in "$root"/docs/decisions/[0-9]*-*.[mM][dD]; do
    [ -e "$f" ] || continue
    entry="${f##*/}"
    number="${entry%%-*}"
    # Not inside $( ): bash 3.2 cannot parse a case pattern list there.
    case "$number" in *[!0-9]*) continue ;; esac
    echo "$((10#$number)) $entry"
  done | sort -n
}

# Fails when two decision records of docs/decisions/ share a number. No folder, or no record in it, passes.
check_decisions() {
  local list dups n
  [ -d "$root/docs/decisions" ] || { echo "no docs/decisions"; return 0; }
  list="$(decision_numbers)" || { echo "could not list the decision records"; return 1; }
  dups="$(printf '%s\n' "$list" | awk 'NF { print $1 }' | uniq -d)" || { echo "could not compare the decision numbers"; return 1; }
  [ -z "$dups" ] && return 0
  for n in $dups; do
    echo "duplicate decision number $n:"
    printf '%s\n' "$list" | awk -v n="$n" '$1 == n { print "  " $2 }'
  done
  echo "renumber the record of the branch not yet merged (rules/docs.md)"
  return 1
}

# Prints the path of the terms list: the file named by AIWP_TERMS_FILE (returns 1 when it names no file), else
# custom/core-terms.txt in this checkout, else in the main checkout of a linked worktree, which holds no custom/ of
# its own (the folder is git-ignored), at the same place below the repo root. Prints nothing when none has it.
custom_terms_list() {
  local common main prefix
  if [ -n "${AIWP_TERMS_FILE:-}" ]; then
    [ -f "$AIWP_TERMS_FILE" ] || return 1
    echo "$AIWP_TERMS_FILE"
    return 0
  fi
  if [ -f "$root/custom/core-terms.txt" ]; then
    echo "$root/custom/core-terms.txt"
    return 0
  fi
  common="$(git -C "$root" rev-parse --path-format=absolute --git-common-dir 2>/dev/null)" || return 0
  prefix="$(git -C "$root" rev-parse --show-prefix 2>/dev/null)" || prefix=""
  main="$(dirname "$common")"
  if [ -f "$main/${prefix}custom/core-terms.txt" ]; then echo "$main/${prefix}custom/core-terms.txt"; fi
}

# Fails when this repo, tracked or untracked, holds a term of the terms list (rules/rules.md "Custom layer"):
# one extended regex per line, any case; a BOM and the blanks around a line are dropped, blank and # lines ignored.
# No list prints SKIP: without the custom layer there is nothing to keep apart.
check_custom_terms() {
  local list patterns="$logdir/custom-terms.patterns" rc=0
  list="$(custom_terms_list)" || { echo "AIWP_TERMS_FILE names no file: $AIWP_TERMS_FILE"; return 1; }
  [ -n "$list" ] || { echo "SKIP custom-terms: no custom/core-terms.txt"; return 0; }
  sed -e '1s/^\xEF\xBB\xBF//' -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//' "$list" | grep -vE '^(#|$)' >"$patterns" || true
  [ -s "$patterns" ] || { echo "SKIP custom-terms: ${list#"$root"/} lists no term"; return 0; }
  git -C "$root" grep -n -I -i -E --untracked -f "$patterns" -- . ':(exclude)custom/' || rc=$?
  if [ "$rc" -gt 1 ]; then
    echo "the search failed (git grep $rc): the custom terms were not checked"
    return 1
  fi
  if [ "$rc" -eq 0 ]; then
    echo "the lines above belong to the custom layer: move them to custom/, or say it without the name"
    return 1
  fi
  return 0
}

# Prints the sha256 of file $1 in hex (sha256sum, else shasum; neither returns 1).
sha256_hex() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum <"$1" | awk '{ print $1 }'
  elif command -v shasum >/dev/null 2>&1; then
    shasum -a 256 <"$1" | awk '{ print $1 }'
  else
    return 1
  fi
}

# Returns 0 when $1, a path relative to the repo root, is a document that needs translations; $2 is the product
# folder relative to the repo root, with its trailing slash (empty when the product is the repo root). In scope: every
# README.md and every .md of the root docs/; in the product, every .md of its docs/ and of tools/<name>/docs/. Never:
# i18n/, .claude/, tmp/ and .work/ (of the root or the product), node_modules/ at any depth, docs/decisions/.
is_i18n_document() {
  local p="$1" product="$2" rest="$1" tool_rest in_product=0
  case "$p" in
    i18n/* | .claude/* | tmp/* | .work/* | docs/decisions/* | node_modules/* | */node_modules/*) return 1 ;;
  esac
  case "$p" in "$product"*) rest="${p#"$product"}" in_product=1 ;; esac
  if [ "$in_product" = 1 ]; then
    case "$rest" in i18n/* | .claude/* | tmp/* | .work/* | docs/decisions/*) return 1 ;; esac
  fi
  case "$rest" in README.md | */README.md | docs/*.md) return 0 ;; esac
  if [ "$in_product" = 1 ]; then
    case "$rest" in
      tools/*/*)
        tool_rest="${rest#tools/}"
        tool_rest="${tool_rest#*/}"
        case "$tool_rest" in docs/*.md) return 0 ;; esac
        ;;
    esac
  fi
  return 1
}

# Prints, one per line and sorted, the documents of repo $1 (tracked or untracked, still on disk) that need
# translations, for the product folder $2 (as in is_i18n_document). Fails when git cannot list the files.
i18n_documents() {
  local top="$1" product="$2" list="$logdir/i18n.files" p
  git -C "$top" ls-files -z --cached --others --exclude-standard >"$list" || return 1
  while IFS= read -r -d '' p; do
    if [ ! -f "$top/$p" ] || [ -L "$top/$p" ]; then continue; fi
    if is_i18n_document "$p" "$product"; then printf '%s\n' "$p"; fi
  done <"$list" | LC_ALL=C sort -u
}

# Fails when a document of the product repository lacks a translation for a locale of I18N_LOCALES, when a
# translation does not start with the exact source line of its document, when that line holds the hash of an
# older English file, or when a file under i18n/<locale>/ translates no document. Without i18n/ at the repo root
# (an installed workspace, a plain checkout) it prints SKIP and passes. With --i18n-pending each finding is printed
# as "pending: <finding>" and passes; their count goes to $logdir/i18n.note, shown on the PASS line by step.
check_i18n() {
  local top product docs="$logdir/i18n.docs" files="$logdir/i18n.all" doc loc tr first hash want rc=0 p rest pending=0
  top="$(git -C "$root" rev-parse --show-toplevel 2>/dev/null)" || { echo "git rev-parse failed: the translations were not checked"; return 1; }
  [ -d "$top/i18n" ] || { echo "SKIP i18n: no i18n/ at the repo root"; return 0; }
  product="$(git -C "$root" rev-parse --show-prefix 2>/dev/null)" || { echo "git rev-parse failed: the translations were not checked"; return 1; }
  i18n_documents "$top" "$product" >"$docs" || { echo "git ls-files failed: the translations were not checked"; return 1; }
  while IFS= read -r doc; do
    hash="$(sha256_hex "$top/$doc")" && [ -n "$hash" ] || { echo "neither sha256sum nor shasum found to hash $doc"; return 1; }
    want="<!-- source: $doc sha256:$hash -->"
    for loc in $I18N_LOCALES; do
      tr="i18n/$loc/$doc"
      if [ ! -f "$top/$tr" ]; then
        i18n_finding "missing translation: $tr (of $doc)"
        continue
      fi
      IFS= read -r first <"$top/$tr" || true
      first="${first%$'\r'}"
      if [ "$first" = "$want" ]; then continue; fi
      case "$first" in
        "<!-- source: $doc sha256:"*" -->")
          i18n_finding "outdated translation: $tr (its line 1 holds an older hash of $doc: translate the change, then set sha256:$hash)"
          ;;
        *)
          i18n_finding "no source line: $tr (line 1 must be exactly: $want)"
          ;;
      esac
    done
  done <"$docs"
  git -C "$top" ls-files -z --cached --others --exclude-standard -- i18n >"$files" || { echo "git ls-files failed: the translations were not checked"; return 1; }
  while IFS= read -r -d '' p; do
    [ -f "$top/$p" ] || continue
    rest="${p#i18n/}"
    case "$rest" in */*) ;; *) continue ;; esac
    rest="${rest#*/}"
    if ! grep -qxF -- "$rest" "$docs"; then
      i18n_finding "orphan translation: $p (no document $rest needs it: delete it, or move it with its document)"
    fi
  done <"$files"
  if [ "$pending" -gt 0 ]; then echo "$pending pending translations" >"$logdir/i18n.note"; fi
  return "$rc"
}

# Prints i18n finding $1 of check_i18n: a failure (rc=1), or with --i18n-pending a pending line (counted in pending).
i18n_finding() {
  if [ "$i18n_pending" -eq 1 ]; then
    echo "pending: $1"
    pending=$((pending + 1))
  else
    echo "$1"
    rc=1
  fi
}

# Fails unless file $1 is exactly one JSON document (jq, else python3; neither is a failure). "jq empty" alone
# would pass an empty file and two documents, so it counts them.
json_is_one_document() {
  if command -v jq >/dev/null 2>&1; then
    jq -e -s 'length == 1' "$1" >/dev/null
  elif command -v python3 >/dev/null 2>&1; then
    python3 -I -c 'import json, sys; json.load(open(sys.argv[1]))' "$1"
  else
    echo "neither jq nor python3 found to parse ${1#"$root"/}"
    return 1
  fi
}

# Fails when rules/agents/settings.json changed and is not exactly one JSON document.
check_settings() {
  local file="$root/rules/agents/settings.json"
  changed_has 'rules/agents/settings.json' || { echo "unchanged"; return 0; }
  [ -f "$file" ] || { echo "rules/agents/settings.json is missing"; return 1; }
  json_is_one_document "$file"
}

# Fails when file $1 of a POC or tool does not parse. tsconfig and jsconfig are JSON with comments by design;
# other types have no parser every machine holds, so compiling them stays with the delivery of the item.
parse_poc_file() {
  case "${1##*/}" in
    tsconfig*.json | jsconfig*.json) return 0 ;;
    *.sh) bash -n "$1" ;;
    *.json) json_is_one_document "$1" ;;
    *.py) python3 -I -c 'import sys; compile(open(sys.argv[1], "rb").read(), sys.argv[1], "exec")' "$1" ;;
  esac
}

# The only code check of tools/ (rules/rules.md "Workspace layout"): each changed file still on disk parses.
check_poc_parse() {
  local p rc=0
  for p in ${changed_list[@]+"${changed_list[@]}"}; do
    case "$p" in tools/*) ;; *) continue ;; esac
    if [ ! -f "$root/$p" ] || [ -L "$root/$p" ]; then continue; fi
    if ! parse_poc_file "$root/$p"; then
      echo "does not parse: $p"
      rc=1
    fi
  done
  return "$rc"
}

# Prints "yes" when a folder holding .coveragerc contains the path (a parent folder counts), else nothing.
under_coverage_folder() {
  local dir
  dir="$(dirname -- "$1")"
  while [ "$dir" != "." ] && [ "$dir" != "/" ]; do
    if [ -f "$root/$dir/.coveragerc" ]; then echo yes; return 0; fi
    dir="$(dirname -- "$dir")"
  done
  if [ -f "$root/.coveragerc" ]; then echo yes; fi
}

# Prints the comma-separated validate.sh --only list for the changed paths ("secrets" always).
validate_list() {
  local want=" secrets " p base_name list="" c
  for p in ${changed_list[@]+"${changed_list[@]}"}; do
    case "$p" in tools/*) continue ;; esac
    base_name="${p##*/}"
    case "$p" in docker/*) want="$want vuln iac " ;; esac
    case "$base_name" in
      *.md | *.mmd) want="$want markdown mermaid " ;;
      *.sh) want="$want shell " ;;
      Dockerfile*) want="$want dockerfile iac " ;;
      *.py) want="$want python " ;;
      *.ts | *.tsx) want="$want typescript " ;;
      *.tf) want="$want terraform " ;;
    esac
    if [ -n "$(under_coverage_folder "$p")" ]; then want="$want coverage "; fi
  done
  for c in $CHECK_ORDER; do
    case "$want" in *" $c "*) list="${list:+$list,}$c" ;; esac
  done
  echo "$list"
}

# Writes to file $1 the changed files the lint checks judge, and to file $2 those under tools/, never
# lint-gated, whose secrets are still judged. Both hold only files still on disk, not links (the full scan skips them
# too). A line cannot carry a newline in a name, and such a file must not go unjudged.
write_judged_list() {
  local p
  : >"$1"
  : >"$2"
  for p in ${changed_list[@]+"${changed_list[@]}"}; do
    if [ ! -f "$root/$p" ] || [ -L "$root/$p" ]; then continue; fi
    case "$p" in
      *$'\n'*)
        echo "a changed path holds a newline and cannot be judged, rename it: $p"
        return 1
        ;;
    esac
    case "$p" in
      tools/*) printf '%s\n' "$p" >>"$2" ;;
      *) printf '%s\n' "$p" >>"$1" ;;
    esac
  done
}

# Runs scripts/validate.sh with the --only list computed for the changed paths, on the changed files. The changed
# files under tools/ get a secrets-only run first: never lint-gated, but a secret there still fails.
check_validate() {
  local list args judged="$logdir/judged.list" poc="$logdir/poc.list" rc=0
  list="$(validate_list)"
  echo "validate --only $list"
  [ -f "$root/scripts/validate.sh" ] || { echo "scripts/validate.sh is missing"; return 1; }
  write_judged_list "$judged" "$poc" || return 1
  if [ -s "$poc" ]; then
    echo "validate --only secrets, on the changed files under tools/"
    args=(--only secrets)
    if [ "$verbose" -eq 1 ]; then args+=(--verbose); fi
    bash "$root/scripts/validate.sh" "${args[@]}" --files "$poc" || rc=1
  fi
  args=(--only "$list")
  if [ "$verbose" -eq 1 ]; then args+=(--verbose); fi
  args+=(--files "$judged")
  bash "$root/scripts/validate.sh" "${args[@]}" || rc=1
  return "$rc"
}

# Prints what suite $1 tests, relative to scripts/: its script, the scripts and libraries that script calls, its own test
# files. A script a test only exercises in passing is not an input. Nothing: it runs whenever anything under scripts/ changed.
# The hooks these suites check live in rules/agents/settings.json, outside scripts/.
suite_inputs() {
  case "$1" in
    tests/test-projects-layout.sh) echo "tests/test-projects-layout.sh init-repo.sh custom-repos.sh lib/item-history.sh lib/type-legacy.sh lib/type-journal.sh history.sh lib/projects.sh type-repo.py aiwp-cmds.sh ../VERSION" ;;
    tests/check-workspace/test-check-workspace.sh) echo "check-workspace.sh check-ledger.sh validate.sh lib/env.sh tests/check-workspace" ;;
    tests/guard-subagent-model/test-guard-subagent-model.sh) echo "guard-subagent-model.sh guard-subagent-model.py tests/guard-subagent-model ../rules/agents/settings.json usage-log.py run-cached.py" ;;
    tests/guard-bash/test-guard-bash.sh) echo "guard-bash.sh guard-bash.py usage-log.py run-cached.py aiwp.sh docker-network.py tests/docker-network/fake-docker.py tests/guard-bash tests/test_guard_bash.py ../rules/agents/settings.json guard_flow.py guard-write.sh facade tests/test_guard_flow.py git-flow.py git-flow.json" ;;
    tests/setup-claude/test-setup-claude.sh) echo "setup-claude.sh rules-config.py tests/setup-claude ../rules/manifest.json facade lib/index-driver.sh" ;;
    tests/heavy-run/test-heavy-run.sh) echo "heavy-run.sh tests/heavy-run" ;;
    tests/aiwp-cmds/test-aiwp-cmds.sh) echo "aiwp-cmds.sh index.py index.schema.json git-flow.py git-flow.json agent-copy.py docker-network.py lib/projects.sh lib/flow-order.sh tests/aiwp-cmds tests/test_agent_copy.py tests/docker-network/fake-docker.py lib/index-driver.sh flow-migration.py flow-migration.schema.json lib/flow-migration.sh aiwp-flow.sh lib/flow-bugfix.sh step-range.py tests/test_step_range.py" ;;
    tests/aiwp-gate/test-aiwp-gate.sh) echo "aiwp-gate.sh type-repo.py aiwp-cmds.sh lib/flow-hooks.sh git-flow.py git-flow.json agent-copy.py aiwp-project-state.sh lib/projects.sh tests/aiwp-gate lib/flow-merge.sh lib/flow-lock.sh lib/flow-close.sh lib/flow-order.sh lib/flow-commit.sh lib/flow-pr.sh session-title.py session-clones.py lib/index-driver.sh index.py index.schema.json rules-config.py flow-migration.py flow-migration.schema.json lib/flow-migration.sh" ;;
    tests/git-flow/test-git-flow.sh) echo "git-flow.py git-flow.json type-repo.py init-repo.sh custom-repos.sh lib/item-history.sh lib/type-legacy.sh lib/type-journal.sh aiwp-cmds.sh lib/flow-hooks.sh lib/projects.sh tests/git-flow tests/test_git_flow.py aiwp-gate.sh aiwp-project-state.sh agent-copy.py lib/flow-merge.sh lib/flow-lock.sh lib/flow-close.sh guard_flow.py guard-bash.sh guard-bash.py guard-write.sh facade setup-claude.sh aiwp-flow.sh flow-promote.py lib/flow-tag.sh flow-projects.py flow-deps.py flow-version.py session-title.py session-clones.py flow-production.py flow-refs.py lib/flow-production.sh lib/flow-cycle.sh flow-bugfix.py lib/flow-commit.sh lib/flow-pr.sh lib/flow-order.sh lib/flow-bugfix.sh lib/flow-down.sh flow-adopt.py lib/flow-adopt.sh tests/test_flow_adopt.py flow-docs.py lib/index-driver.sh flow-direct.py lib/flow-direct.sh tests/test_flow_direct.py rules-config.py flow-migration.py flow-migration.schema.json lib/flow-migration.sh" ;;
    tests/aiwp-project-state/test-aiwp-project-state.sh) echo "aiwp-project-state.sh lib/projects.sh tests/aiwp-project-state" ;;
    tests/custom-repos/test-custom-repos.sh) echo "custom-repos.sh lib/item-history.sh lib/type-legacy.sh lib/type-journal.sh type-repo.py tests/test_type_repo.py lib/projects.sh aiwp-cmds.sh lib/flow-hooks.sh aiwp-gate.sh aiwp-project-state.sh git-flow.py git-flow.json agent-copy.py lib/flow-merge.sh lib/flow-lock.sh lib/flow-close.sh lib/flow-order.sh tests/custom-repos lib/index-driver.sh" ;;
    tests/aiwp/test-aiwp.sh) echo "aiwp.sh release-notice.sh pilot-mode.sh docker-network.py workspace-tag.py tests/aiwp tests/docker-network/fake-docker.py ../rules/agents/settings.json" ;;
    tests/aiwp-update/test-aiwp-update.sh) echo "aiwp.sh docker-network.py workspace-tag.py tests/aiwp/lib.sh tests/aiwp/fixture.sh tests/docker-network/fake-docker.py tests/aiwp-update work-folder.py custom-repos.sh type-repo.py lib/item-history.sh lib/type-legacy.sh lib/type-journal.sh" ;;
    tests/aiwp-update-list/test-aiwp-update-list.sh) echo "aiwp.sh docker-network.py workspace-tag.py tests/aiwp/lib.sh tests/aiwp/fixture.sh tests/docker-network/fake-docker.py tests/aiwp-update-list" ;;
    tests/pilot-mode/test-pilot-mode.sh) echo "pilot-mode.sh rules-config.py tests/pilot-mode ../rules/manifest.json" ;;
    tests/sync-env/test-sync-env.sh) echo "sync-env.sh lib/env.sh tests/sync-env" ;;
    tests/run-tools/test-run-tools.sh) echo "run-tools.sh run-tools.py docker_stacks.py tests/test_docker_stacks.py docker-network.py tests/docker-network/fake-docker.py tests/run-tools tests/test_run_tools.py ../tools/compose.yaml ../tools/observability/compose.yaml ../tools/login-simulator/compose.yaml ../tools/safe-browsing-simulator/compose.yaml ../tools/azurite-console/compose.yaml" ;;
    tests/my-docker/test-my-docker.sh) echo "my-docker.sh my-docker.py docker_stacks.py docker-network.py tests/docker-network/fake-docker.py tests/my-docker tests/test_my_docker.py tests/test_docker_stacks.py" ;;
    tests/docker-fix/test-docker-fix.sh) echo "docker-fix.sh my-docker.py docker_stacks.py index.py index.schema.json lib/index-driver.sh request-format.py ../templates/docker-fix-request.md tests/docker-fix" ;;
    tests/docker-network/test-docker-network.sh) echo "docker-network.py sonar.sh lib/env.sh tests/docker-network tests/test_docker_network.py" ;;
    tests/playground/test-playground.sh) echo "playground.py aiwp-cmds.sh lib/flow-hooks.sh agent-copy.py docker-network.py guard-bash.sh guard-bash.py lib/projects.sh tests/playground tests/test_playground.py guard_flow.py git-flow.py git-flow.json lib/index-driver.sh" ;;
    tests/qa-copy/test-qa-copy.sh) echo "qa-copy.py tests/qa-copy tests/test_qa_copy.py" ;;
    tests/sonar/test-sonar.sh) echo "sonar.sh lib/env.sh tests/sonar ../docker/sonar/compose.yaml" ;;
    tests/execute-before-commit/test-execute-before-commit.sh) echo "execute-before-commit.sh tests/execute-before-commit" ;;
    tests/attempts/test-attempts.sh) echo "attempts.py tests/attempts tests/test_attempts.py" ;;
    tests/index/test-index.sh) echo "index.py index.schema.json tests/index tests/test_index.py lib/index-driver.sh" ;;
    tests/workspace-import/test-workspace-import.sh) echo "workspace-import.py prompt-log.py aiwp-cmds.sh lib/flow-hooks.sh aiwp-gate.sh lib/projects.sh tests/workspace-import tests/test_workspace_import.py lib/flow-merge.sh lib/flow-lock.sh lib/flow-close.sh lib/index-driver.sh index.py index.schema.json custom-repos.sh type-repo.py lib/item-history.sh lib/type-legacy.sh lib/type-journal.sh git-flow.py git-flow.json" ;;
    tests/workspace-import/test-workspace-import-folders.sh) echo "workspace-import.py prompt-log.py aiwp-cmds.sh lib/flow-hooks.sh aiwp-gate.sh lib/projects.sh tests/workspace-import tests/test_workspace_import.py lib/flow-merge.sh lib/flow-lock.sh lib/flow-close.sh lib/index-driver.sh index.py index.schema.json custom-repos.sh type-repo.py lib/item-history.sh lib/type-legacy.sh lib/type-journal.sh git-flow.py git-flow.json" ;;
    tests/workspace-import/test-workspace-import-git.sh) echo "workspace-import.py prompt-log.py aiwp-cmds.sh lib/flow-hooks.sh aiwp-gate.sh lib/projects.sh tests/workspace-import tests/test_workspace_import.py lib/flow-merge.sh lib/flow-lock.sh lib/flow-close.sh lib/index-driver.sh index.py index.schema.json custom-repos.sh type-repo.py lib/item-history.sh lib/type-legacy.sh lib/type-journal.sh git-flow.py git-flow.json" ;;
  esac
}

# Returns 0 when suite $1 has to run: it has no known inputs, or one of its inputs changed (a script or library it calls
# is an input: a changed gate script runs only the suites that depend on it).
suite_selected() {
  local inputs i p
  if [ "$all" -eq 1 ]; then return 0; fi
  inputs="$(suite_inputs "$1")"
  [ -n "$inputs" ] || return 0
  for i in $inputs; do
    case "$i" in ../*) p="${i#../}" ;; *) p="scripts/$i" ;; esac
    if changed_has "$p" || changed_under "$p"; then return 0; fi
  done
  return 1
}

# Prints the content hash of each file suite $1 tests. Nothing when its inputs are unknown: it is then never cached.
suite_state() {
  local i f
  [ -n "$(suite_inputs "$1")" ] || return 0
  for i in $(suite_inputs "$1"); do
    { find "$root/scripts/$i" -type f 2>/dev/null || true; } | LC_ALL=C sort | while IFS= read -r f; do
      printf '%s ' "${f#"$root"/}"
      git hash-object -- "$f"
    done
  done
}

# Prints the number of processors of the machine, 1 when no tool tells it.
cpu_count() {
  local n
  n="$(getconf _NPROCESSORS_ONLN 2>/dev/null || nproc 2>/dev/null || sysctl -n hw.ncpu 2>/dev/null || true)"
  case "$n" in '' | *[!0-9]*) n=1 ;; esac
  [ "$n" -ge 1 ] || n=1
  echo "$n"
}

# Starts suite number $1 (of suite_paths) in the background: its lines go to its own log, and when it ends its exit
# code and its time to its .end file, written whole (a rename), so a file that exists is a suite that ended.
start_suite() {
  local i="$1"
  # Job control on for the launch only: the suite gets a process group of its own, which stop_suites signals whole.
  # Its input is /dev/null, as a background job's is without job control, so it never stops on the terminal.
  set -m
  (
    set +m
    started="$SECONDS"
    code=0
    bash "$root/scripts/${suite_paths[i]}" >"$logdir/suite.$i.log" 2>&1 || code=$?
    echo "$code $((SECONDS - started))" >"$logdir/suite.$i.end.tmp"
    mv "$logdir/suite.$i.end.tmp" "$logdir/suite.$i.end"
  ) </dev/null &
  suite_pid[i]=$!
  suite_start[i]="$SECONDS"
  set +m
  suite_pids="$suite_pids $!"
}

# Runs the suites whose numbers follow $1, up to $1 at a time, in that order, and waits for every one it started. A
# failure stops none already running; after it no other starts, unless --all (suite_state stays "notrun").
run_suites() {
  local max="$1" running=0 i code elapsed still
  shift
  local -a queue=("$@")
  local next=0 total=$# live=""
  while [ "$next" -lt "$total" ] || [ "$running" -gt 0 ]; do
    while [ "$next" -lt "$total" ] && [ "$running" -lt "$max" ] && { [ "$all" -eq 1 ] || [ "$suite_failed" -eq 0 ]; }; do
      start_suite "${queue[next]}"
      live="$live ${queue[next]}"
      next=$((next + 1))
      running=$((running + 1))
    done
    [ "$running" -gt 0 ] || break
    still=""
    for i in $live; do
      if [ ! -f "$logdir/suite.$i.end" ]; then
        # Its process gone with no .end (killed outright, or its end not written): it ended, as a failure, so the
        # gate never waits for it forever. Its .end looked for once more, for one written meanwhile.
        if kill -0 "${suite_pid[i]}" 2>/dev/null || [ -f "$logdir/suite.$i.end" ]; then
          still="$still $i"
          continue
        fi
        wait "${suite_pid[i]}" 2>/dev/null || true
        suite_time[i]="$((SECONDS - suite_start[i]))"
        suite_result[i]=failed
        suite_note[i]="suite ended with no result (killed, or its end could not be written): scripts/${suite_paths[i]}"
        suite_failed=1
        running=$((running - 1))
        continue
      fi
      wait "${suite_pid[i]}" 2>/dev/null || true
      read -r code elapsed <"$logdir/suite.$i.end"
      suite_time[i]="$elapsed"
      if [ "$code" -eq 0 ]; then suite_result[i]=ok; else
        suite_result[i]=failed
        suite_failed=1
      fi
      running=$((running - 1))
    done
    if [ "$still" = "$live" ]; then sleep 0.2; fi
    live="$still"
  done
}

# Runs each selected suite of SUITES, once per state of its inputs; a suite missing on disk fails. The suites run in
# parallel, up to --jobs at a time, then the serial ones alone; the results are printed in the order of the list, each
# suite's lines together with its time. A failure stops none already running; no other starts after it, unless --all.
# A missing suite stops the gate before any runs, unless --all. A failed one says how to run it alone.
check_suites() {
  local entry suite rc=0 key missing="" failed="" notes="" n=0 i max
  local -a suite_line suite_key parallel=() serial=()
  suite_paths=()
  suite_result=()
  suite_time=()
  suite_pid=()
  suite_start=()
  suite_note=()
  suite_failed=0
  for entry in $SUITES; do
    case "$entry" in serial:*) suite="${entry#serial:}" ;; *) suite="$entry" ;; esac
    suite_paths[n]="$suite"
    suite_result[n]=""
    if [ ! -f "$root/scripts/$suite" ]; then
      suite_line[n]="suite missing: scripts/$suite"
      missing="$missing scripts/$suite"
      rc=1
      if [ "$all" -eq 0 ]; then
        echo "${suite_line[n]}"
        return 1
      fi
    elif ! suite_selected "$suite"; then
      suite_line[n]="SKIP suite scripts/$suite (its inputs did not change)"
    else
      key="$(ledger_key "suite|$suite" "$(suite_state "$suite")")"
      if ledger_hit "$key" 0; then
        suite_line[n]="CACHED suite scripts/$suite"
      else
        suite_line[n]=""
        suite_key[n]="$key"
        suite_result[n]=notrun
        case "$entry" in serial:*) serial+=("$n") ;; *) parallel+=("$n") ;; esac
      fi
    fi
    n=$((n + 1))
  done
  # The runner marks a suite's end by a rename and waits between looks: without mv or sleep it would wait forever.
  if [ "$((${#parallel[@]} + ${#serial[@]}))" -gt 0 ]; then
    for i in mv sleep; do
      if ! command -v "$i" >/dev/null 2>&1; then
        echo "suite runner: $i not found, so no suite can run"
        return 1
      fi
    done
  fi
  max="${jobs:-$(cpu_count)}"
  if [ "${#parallel[@]}" -gt 0 ] && [ "$max" -gt "${#parallel[@]}" ]; then max="${#parallel[@]}"; fi
  if [ "${#parallel[@]}" -gt 0 ]; then run_suites "$max" "${parallel[@]}"; fi
  if [ "${#serial[@]}" -gt 0 ]; then run_suites 1 "${serial[@]}"; fi
  i=0
  while [ "$i" -lt "$n" ]; do
    suite="${suite_paths[i]}"
    case "${suite_result[i]}" in
      "") echo "${suite_line[i]}" ;;
      notrun) echo "NOT RUN suite scripts/$suite (a suite failed before it started; --all runs every one)" ;;
      *)
        cat "$logdir/suite.$i.log"
        if [ "${suite_result[i]}" = ok ]; then
          echo "suite ok: scripts/$suite (${suite_time[i]}s)"
          if [ "${suite_time[i]}" -gt 60 ]; then echo "SLOW scripts/$suite: ${suite_time[i]}s, budget 60s (rules/quality.md)"; fi
          ledger_record "${suite_key[i]}"
        else
          if [ -n "${suite_note[i]:-}" ]; then
            echo "${suite_note[i]}"
            notes="$notes${suite_note[i]}"$'\n'
          fi
          echo "suite FAILED: scripts/$suite (${suite_time[i]}s)"
          echo "run it alone: bash scripts/$suite"
          failed="$failed scripts/$suite"
          rc=1
        fi
        ;;
    esac
    i=$((i + 1))
  done
  suite_pids=""
  # Again at the end, so the last 30 lines of the failure still name them however many suites ran after them.
  for suite in $missing; do echo "suite missing: $suite"; done
  printf '%s' "$notes"
  for suite in $failed; do echo "suite FAILED: $suite"; done
  return "$rc"
}

read_changed_paths

step decisions check_decisions
step custom-terms check_custom_terms
step i18n check_i18n
step settings check_settings
if changed_under tools; then step parse check_poc_parse; fi
step validate check_validate
if [ "$floor" -eq 1 ]; then
  echo "SKIP suites (--floor)"
elif changed_under scripts || changed_has rules/agents/settings.json; then
  step suites check_suites
else
  echo "SKIP suites (nothing under scripts/ changed)"
fi

exit "$failed"
