#!/usr/bin/env bash
# caw-version.sh: the versions of a promotion to qa where the repository is the root and carries two tag series, the
# product's (v, a change of workspace/ or install.sh) and the maintenance's (vm, always), and the files of its version
# commit, written in the release path where the session completes that commit. The program the profile names as
# caller.publication.version (by "session") for promote.
#
# Usage: caw-version.sh --engine <file> plan qa --repo <root> --start <sha>
#        caw-version.sh --engine <file> write qa --repo <root> --path <release path> --start <sha> --tags "<tags>"
# --engine: the version program of the changelogs (workspace/scripts/flow-version.py), absolute.
# plan: read only, before anything is created: refused (exit 1) when the root has something pending (files not
# committed; developer holding commits <remote>/developer lacks), when the product changed since qa and its changelog
# has nothing to release, when a migration of workspace/migrations/ is named for a version no group gets, and when the
# root CHANGELOG.md has nothing to release; otherwise prints "tags=<product tag> <maintenance tag>" (the product's only
# when workspace/ or install.sh changed since qa).
# write: in the release path, at <start>: the product's changelog made a candidate, the root CHANGELOG.md made the
# maintenance's candidate with the record of the product's; then the "version:" and "proof:" lines.
# Exit: 0 done; 1 refused or failed; 2 a usage error.
# Example: caw-version.sh --engine /repo/workspace/scripts/flow-version.py plan qa --repo /repo --start 0123abc
# shellcheck source-path=SCRIPTDIR
set -euo pipefail

command_folder="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
# shellcheck source=lib/side-common.sh
. "$command_folder/lib/side-common.sh"

PRODUCT_SERIES=v
MAINTENANCE_SERIES=vm
PRODUCT_PATHS=(workspace install.sh)
MAINTENANCE_PATHS=(. ':(exclude)workspace' ':(exclude)install.sh' ':(exclude)CHANGELOG.md' ':(exclude)maintainers'
  ':(exclude)i18n' ':(exclude)docs' ':(exclude)README.md')
RECORD='^- Product v[0-9]+\.[0-9]+\.[0-9]+(-rc\.[0-9]+)? (published in qa|released): see \[workspace/CHANGELOG\.md\]'

engine=""
case "${1:-}" in
  --help | -h) side_usage "${BASH_SOURCE[0]}"; exit 0 ;;
  --engine) option_path "$@"; engine="$2"; shift 2 ;;
  *) die 2 "--engine <file> is required (--help)" ;;
esac
[ $# -ge 2 ] || die 2 "plan qa | write qa, with their options (--help)"
mode="$1" target="$2"
shift 2
[ "$target" = qa ] || die 2 "$mode takes qa: the production is not here yet"
repo="" path="" start="" tags=""
while [ $# -gt 0 ]; do
  case "$1" in
    --repo) option_path "$@"; repo="$2" ;;
    --path) option_path "$@"; path="$2" ;;
    --start) option_value "$@"; start="$2" ;;
    --tags) option_value "$@"; tags="$2" ;;
    *) die 2 "unknown option: $1" ;;
  esac
  shift 2
done
[ -n "$repo" ] && [ -n "$start" ] || die 2 "$mode needs --repo and --start"
qa="refs/remotes/origin/qa"
today="$(date -u +%Y-%m-%d)"

flow_version() { python3 -I "$engine" "$@"; }

# changed_count <from> <to> <path>...: the commits of <from>..<to> that touch the paths.
changed_count() {
  local from="$1" to="$2"
  shift 2
  git -C "$repo" rev-list --count ${from:+"^$from"} "$to" -- "$@"
}

# series_tag <ref> <series> rc|final: the newest tag of a series the ref holds.
series_tag() {
  if [ "$3" = rc ]; then
    git -C "$repo" tag --merged "$1" --list "${2}[0-9]*-rc.*" --sort=-v:refname | head -n 1
  else
    git -C "$repo" tag --merged "$1" --list "${2}[0-9]*" --sort=-v:refname | { grep -v -- '-rc' || true; } | head -n 1
  fi
}

product_entry() {
  echo "Product $1 published in qa: see [workspace/CHANGELOG.md](workspace/CHANGELOG.md)."
}

# next_candidate <series> <changelog file|->: the next candidate tag, or the reason on stderr and a failure.
next_candidate() {
  local out
  out="$(flow_version next --prefix "$1" --repo "$repo" --changelog "$2" 2>&1)" || {
    printf '%s\n' "${out%%$'\n'*}" >&2
    return 1
  }
  printf '%s\n' "$out" | awk '$1 == "candidate" { print $2; exit }'
}

# next_groups <series> <changelog file|->: "<X.Y.Z> <title>" of each group of a grouped Unreleased, newest first.
next_groups() {
  { flow_version next --json --prefix "$1" --repo "$repo" --changelog "$2" 2>/dev/null || true; } |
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

released_as() {
  local n
  n="$(printf '%s\n' "$1" | awk 'NF { n++ } END { print n + 0 }')"
  if [ "$n" -gt 1 ]; then
    echo "released as $n versions, $(printf '%s\n' "$1" | awk 'NF { v = $1 } END { print v }') to ${1%% *}"
  else
    echo "released as [$2]"
  fi
}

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

# migration_problems <versions>: each workspace/migrations/X.Y.Z.md added since the last final product tag <start>
# holds that is named for a version no group of this publication gets.
migration_problems() {
  local last from f v
  last="$(series_tag "$start" "$PRODUCT_SERIES" final)"
  from="${last:-$(git -C "$repo" hash-object -t tree /dev/null)}"
  git -C "$repo" -c core.quotePath=false diff --name-only --no-renames --diff-filter=A "$from" "$start" -- \
    workspace/migrations/ | while IFS= read -r f; do
    v="${f##*/}"
    v="${v%.md}"
    [[ "$v" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || continue
    printf '%s\n' "$1" | awk -v v="$v" '$1 == v { found = 1 } END { exit !found }' || printf '%s\n' "$f"
  done
}

# maintenance_candidate <root changelog file|-> <product tag|"">: the maintenance's next candidate from its own entries;
# with none, the record of the product's candidate is what it releases.
maintenance_candidate() {
  local text out
  text="$(cat "$1")"
  if out="$(printf '%s\n' "$text" | grep -Ev "$RECORD" | next_candidate "$MAINTENANCE_SERIES" - 2>&1)"; then
    printf '%s\n' "$out"
    return 0
  fi
  [ -n "$2" ] || { printf '%s\n' "$out"; return 1; }
  printf '%s\n' "$text" | grep -Ev "$RECORD" | flow_version entry --category Product --text "$(product_entry "$2")" - \
    2>/dev/null | next_candidate "$MAINTENANCE_SERIES" - 2>&1
}

# rewrite <file of the path> <args of the engine>: the file as the transformation prints it; 1 when it refuses.
rewrite() {
  local file="$path/$1" out
  shift
  out="$(mktemp "${TMPDIR:-/tmp}/caw-version.XXXXXX")"
  if ! flow_version "$@" "$file" >"$out"; then
    rm -f "$out"
    return 1
  fi
  cat "$out" >"$file"
  rm -f "$out"
}

plan() {
  local why="" ptag="" pgroups versions cycle bad mtag
  [ -z "$(git -C "$repo" status --porcelain 2>/dev/null)" ] || why="files not committed at the root"
  if git -C "$repo" rev-parse -q --verify refs/heads/developer >/dev/null &&
    git -C "$repo" rev-parse -q --verify refs/remotes/origin/developer >/dev/null &&
    [ "$(git -C "$repo" rev-list --count refs/remotes/origin/developer..refs/heads/developer)" != 0 ]; then
    why="${why:+$why; }developer at the root holds commits origin/developer lacks"
  fi
  [ -z "$why" ] || die 1 "pending at the root: $why; settle it first (commit it through the merge, or put it away); nothing was created"
  if [ "$(changed_count "$qa" "$start" "${PRODUCT_PATHS[@]}")" -gt 0 ]; then
    ptag="$(git -C "$repo" show "$start:workspace/CHANGELOG.md" | next_candidate "$PRODUCT_SERIES" - 2>&1)" ||
      die 1 "the product changed since qa (workspace/, install.sh), but workspace/CHANGELOG.md has nothing to release ($ptag): the merge writes its entries; nothing was created"
    pgroups="$(git -C "$repo" show "$start:workspace/CHANGELOG.md" | next_groups "$PRODUCT_SERIES" -)"
    versions="$pgroups"
    [ -n "$versions" ] || versions="$(printf '%s\n' "${ptag#"$PRODUCT_SERIES"}" | sed 's/-rc\..*//')"
    cycle="$(git -C "$repo" show "$start:workspace/CHANGELOG.md" | candidate_versions -)"
    [ -z "$cycle" ] || versions="$versions"$'\n'"$(printf '%s\n' "$cycle" | sed 's/$/ (in qa)/')"
    bad="$(migration_problems "$versions")" || die 1 "the files of workspace/migrations/ could not be read; nothing was created"
    [ -z "$bad" ] || die 1 "$(printf '%s\n' "$bad" | paste -sd ' ' - | sed 's/ /, /g') named for a version no group of this publication gets (workspace/CHANGELOG.md: $(printf '%s\n' "$versions" | paste -sd ';' - | sed 's/;/; /g')): name each migration for the version of its group; nothing was created"
  fi
  mtag="$(git -C "$repo" show "$start:CHANGELOG.md" | maintenance_candidate - "$ptag")" ||
    die 1 "nothing to promote: CHANGELOG.md has nothing to release ($mtag); nothing was created"
  echo "tags=${ptag:+$ptag }$mtag"
}

write() {
  local ptag="" mtag mgroups pgroups="" n
  [ -n "$path" ] && [ -n "$tags" ] || die 2 "write needs --path and --tags"
  case "$tags" in
    "$PRODUCT_SERIES"[0-9]*" $MAINTENANCE_SERIES"*) ptag="${tags%% *}"; mtag="${tags#* }" ;;
    "$MAINTENANCE_SERIES"*) mtag="$tags" ;;
    *) die 2 "--tags: [<product tag>] <maintenance tag>: $tags" ;;
  esac
  if [ -n "$ptag" ]; then
    pgroups="$(next_groups "$PRODUCT_SERIES" "$path/workspace/CHANGELOG.md")"
    rewrite workspace/CHANGELOG.md to-rc --label "${ptag#"$PRODUCT_SERIES"}" --date "$today" --prefix "$PRODUCT_SERIES" ||
      die 1 "workspace/CHANGELOG.md could not take ${ptag#"$PRODUCT_SERIES"}"
  fi
  mgroups="$(grep -Ev "$RECORD" "$path/CHANGELOG.md" | next_groups "$MAINTENANCE_SERIES" -)"
  if [ -n "$mgroups" ]; then
    rewrite CHANGELOG.md to-rc --label "${mtag#"$MAINTENANCE_SERIES"}" --date "$today" --prefix "$MAINTENANCE_SERIES" ||
      die 1 "CHANGELOG.md could not take ${mtag#"$MAINTENANCE_SERIES"}"
    [ -z "$ptag" ] || rewrite CHANGELOG.md entry --category Product --section "${mtag#"$MAINTENANCE_SERIES"}" \
      --text "$(product_entry "$ptag")" || die 1 "CHANGELOG.md could not record $ptag"
  else
    [ -z "$ptag" ] || rewrite CHANGELOG.md entry --category Product --text "$(product_entry "$ptag")" ||
      die 1 "CHANGELOG.md could not record $ptag"
    rewrite CHANGELOG.md to-rc --label "${mtag#"$MAINTENANCE_SERIES"}" --date "$today" --prefix "$MAINTENANCE_SERIES" ||
      die 1 "CHANGELOG.md could not take ${mtag#"$MAINTENANCE_SERIES"}"
  fi
  if [ -n "$ptag" ]; then
    echo "version: $ptag, the product's candidate (workspace/CHANGELOG.md $(released_as "$pgroups" "${ptag#"$PRODUCT_SERIES"}"); CHANGELOG.md records it)"
  else
    echo "version: no product version: workspace/ and install.sh unchanged since qa"
  fi
  echo "version: $mtag, the maintenance's candidate of developer at ${start:0:12} (CHANGELOG.md $(released_as "$mgroups" "${mtag#"$MAINTENANCE_SERIES"}"))"
  n="$(changed_count "$qa" "$start" "${PRODUCT_PATHS[@]}")"
  if [ "$n" -gt 0 ]; then
    echo "proof: the product changed since qa ($n commit(s) in workspace/, install.sh)"
  else
    echo "proof: the product unchanged since qa"
  fi
  n="$(changed_count "$qa" "$start" "${MAINTENANCE_PATHS[@]}")"
  if [ "$n" -gt 0 ]; then
    echo "proof: the maintenance changed since qa ($n commit(s) outside workspace/, install.sh and its records and documents)"
  else
    echo "proof: the maintenance unchanged since qa (only its records and documents: CHANGELOG.md, maintainers/, i18n/, docs/, README.md)"
  fi
  echo "proof: no suite and no test installation: each area was proven by the request that changed it (tests/proofs.json); the validations of what it promotes"
}

case "$mode" in
  plan) plan ;;
  write) write ;;
  *) die 2 "unknown mode: $mode (--help)" ;;
esac
