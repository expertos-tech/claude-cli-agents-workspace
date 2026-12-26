#!/usr/bin/env bash
# caw-version.sh: the versions of a promotion where the repository is the root and carries two tag series, the
# product's (v, a change of workspace/ or install.sh) and the maintenance's (vm, always), and the files of its version
# commit, written in the release path where the session completes that commit. The program the profile names as
# caller.publication.version (by "session") for promote.
#
# Usage: caw-version.sh --engine <file> plan qa|main --repo <root> [--start <sha>]
#        caw-version.sh --engine <file> candidate main --repo <root>
#        caw-version.sh --engine <file> write qa|main --repo <root> --path <release path> --start <sha> --tags "<tags>"
#                       [--join <main sha>]
#        caw-version.sh --engine <file> --bugfix <file> fix qa|main --repo <root> --path <fix clone>
# --engine: the version program of the changelogs (workspace/scripts/flow-version.py), absolute; --bugfix, for fix:
# the program of the fixes (workspace/scripts/flow-bugfix.py), absolute.
# plan qa (--start, the tip of developer): read only, before anything is created: refused (exit 1) when the root has
# something pending (files not committed; developer holding commits <remote>/developer lacks), when the product changed
# since qa and its changelog has nothing to release, when a migration of workspace/migrations/ is named for a version no
# group gets, and when the root CHANGELOG.md has nothing to release; otherwise prints "tags=<product tag> <maintenance
# tag>" (the product's only when workspace/ or install.sh changed since qa).
# plan main: the newest candidate of the maintenance qa holds is the production; refused when qa holds none, when its
# final tag exists already, or when the newest product candidate not in production is not in it; prints "start=<its
# commit>", "rc=<its tag>", "tags=[<product final>] <maintenance final>" and "join=<main sha>" when main holds commits
# the candidate lacks (a first production: the version commit goes on a join), else "join=-"; the commits of qa after
# the candidate, an attention line.
# candidate main: "start=<commit> rc=<tag>" of the newest candidate of the maintenance qa holds; exit 1 when none.
# write: in the release path, at <start>: qa, the product's changelog made a candidate and the root CHANGELOG.md the
# maintenance's candidate with the record of the product's; main, every candidate section of the cycle made final (the
# candidates a fix of main replaced named), workspace/VERSION, the record of the product's final, and with --join the
# path's HEAD moved to the join of main and the candidate (its tree the candidate's); then the "version:" and "proof:"
# lines.
# fix: in the fix clone, after a fetch of its remote: the product's changelog released as the fix's version when the
# fix changed workspace/ or install.sh (and workspace/VERSION for main), the root CHANGELOG.md released as the
# maintenance's with the record of the product's (flow-bugfix.py version and changelog; the maintenance's patch on a
# main with no final tag of its series yet continues the newest final section of CHANGELOG.md); then "tags=<tags>",
# one "message=<tag> <message>" per tag and the "version:" lines. Refused when a tag exists already.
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

engine="" bugfix=""
case "${1:-}" in
  --help | -h) side_usage "${BASH_SOURCE[0]}"; exit 0 ;;
  --engine) option_path "$@"; engine="$2"; shift 2 ;;
  *) die 2 "--engine <file> is required (--help)" ;;
esac
if [ "${1:-}" = --bugfix ]; then
  option_path "$@"
  bugfix="$2"
  shift 2
fi
[ $# -ge 2 ] || die 2 "plan qa|main, candidate main, write qa|main, fix qa|main, with their options (--help)"
mode="$1" target="$2"
shift 2
case "$target" in qa | main) ;; *) die 2 "$mode takes qa or main: $target" ;; esac
[ "$mode" != candidate ] || [ "$target" = main ] || die 2 "candidate takes main"
[ "$mode" != fix ] || [ -n "$bugfix" ] || die 2 "fix needs --bugfix <file>"
repo="" path="" start="" tags="" join=""
while [ $# -gt 0 ]; do
  case "$1" in
    --repo) option_path "$@"; repo="$2" ;;
    --path) option_path "$@"; path="$2" ;;
    --start) option_value "$@"; start="$2" ;;
    --tags) option_value "$@"; tags="$2" ;;
    --join) option_value "$@"; join="$2" ;;
    *) die 2 "unknown option: $1" ;;
  esac
  shift 2
done
[ -n "$repo" ] || die 2 "$mode needs --repo"
if [ -z "$start" ]; then
  case "$mode:$target" in plan:main | candidate:main | fix:*) ;; *) die 2 "$mode needs --start" ;; esac
fi
qa="refs/remotes/origin/qa"
main="refs/remotes/origin/main"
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
  case "$1" in
    *-rc.*) echo "Product $1 published in qa: see [workspace/CHANGELOG.md](workspace/CHANGELOG.md)." ;;
    *) echo "Product $1 released: see [workspace/CHANGELOG.md](workspace/CHANGELOG.md)." ;;
  esac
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

# rewrite <file of the path> <args of the engine>: the file as the transformation prints it; 1 when it refuses, with
# its reason on stderr. The notes the engine prints on a success stay out of the output, as the flow of today keeps them.
rewrite() {
  local file="$path/$1" out
  shift
  out="$(mktemp "${TMPDIR:-/tmp}/caw-version.XXXXXX")"
  if ! flow_version "$@" "$file" >"$out" 2>"$out.err"; then
    cat "$out.err" >&2
    rm -f "$out" "$out.err"
    return 1
  fi
  rm -f "$out.err"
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
  [ -z "$why" ] || die 1 "pending at the root: $why; settle it first (commit it through /caw-merge, or put it away); nothing was created"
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

# newest_candidate: "<tag> <commit>" of the newest candidate of the maintenance qa holds, or nothing.
newest_candidate() {
  local tag
  tag="$(series_tag "$qa" "$MAINTENANCE_SERIES" rc)"
  [ -z "$tag" ] || printf '%s %s\n' "$tag" "$(git -C "$repo" rev-parse "$tag^{commit}")"
}

candidate() {
  local found
  found="$(newest_candidate)"
  [ -n "$found" ] || die 1 "qa holds no candidate (${MAINTENANCE_SERIES}X.Y.Z-rc.N): promote qa first"
  echo "start=${found#* } rc=${found%% *}"
}

plan_main() {
  local found mrc mtag prc ptag="" moved
  found="$(newest_candidate)"
  [ -n "$found" ] || die 1 "qa holds no candidate (${MAINTENANCE_SERIES}X.Y.Z-rc.N): promote qa first; nothing was created"
  mrc="${found%% *}" start="${found#* }"
  mtag="${mrc%-rc.*}"
  ! git -C "$repo" rev-parse -q --verify "refs/tags/$mtag" >/dev/null ||
    die 1 "$mtag exists already: $mrc is in production; nothing was created"
  prc="$(series_tag "$qa" "$PRODUCT_SERIES" rc)"
  if [ -n "$prc" ] && ! git -C "$repo" rev-parse -q --verify "refs/tags/${prc%-rc.*}" >/dev/null; then
    git -C "$repo" merge-base --is-ancestor "$prc^{commit}" "$start" ||
      die 1 "$prc is not in $mrc, the newest candidate of qa: a state no step matches; tell the owner; nothing was created"
    ptag="${prc%-rc.*}"
  fi
  moved="$(git -C "$repo" rev-list --count "$start..$qa")"
  [ "$moved" = 0 ] || echo "attention: $moved commit(s) of qa after $mrc stay out of this production" >&2
  echo "start=$start"
  echo "rc=$mrc"
  echo "tags=${ptag:+$ptag }$mtag"
  if git -C "$repo" merge-base --is-ancestor "$main" "$start"; then
    echo "join=-"
  else
    echo "join=$(git -C "$repo" rev-parse "$main")"
  fi
}

write_main() {
  local ptag="" mtag preplaced="" mreplaced="" pbase mbase n joined prc mrc
  [ -n "$path" ] && [ -n "$tags" ] || die 2 "write needs --path and --tags"
  prc="$(series_tag "$qa" "$PRODUCT_SERIES" rc)"
  mrc="$(series_tag "$qa" "$MAINTENANCE_SERIES" rc)"
  case "$tags" in
    "$PRODUCT_SERIES"[0-9]*" $MAINTENANCE_SERIES"*) ptag="${tags%% *}"; mtag="${tags#* }" ;;
    "$MAINTENANCE_SERIES"*) mtag="$tags" ;;
    *) die 2 "--tags: [<product tag>] <maintenance tag>: $tags" ;;
  esac
  if [ -n "$join" ]; then
    joined="$(git -C "$path" commit-tree "$start^{tree}" -p "$join" -p "$start" -m "chore(release): join main to $mrc" \
      -m "The first production of a main that holds commits never homologated: this commit has the tree of the candidate, so main holds exactly the homologated code; those commits stay on developer." \
      -m "[#automatic-agent-commit]")" || die 1 "the join of main to the candidate could not be made"
    git -C "$path" switch -q --detach "$joined" || die 1 "the release path could not move to the join ${joined:0:12}"
    echo "first production: main ${join:0:12} joined to $mrc by ${joined:0:12}, its tree equal to $mrc's ($(git -C "$path" rev-parse --short "$start^{tree}"))"
  fi
  if [ -n "$ptag" ]; then
    preplaced="$(flow_version replaced --repo "$repo" --rev "$start" --version "${ptag#"$PRODUCT_SERIES"}" --prefix "$PRODUCT_SERIES")" ||
      die 1 "the candidates $ptag replaces could not be told (above)"
    rewrite workspace/CHANGELOG.md to-final --version "${ptag#"$PRODUCT_SERIES"}" --date "$today" --prefix "$PRODUCT_SERIES" \
      ${preplaced:+--replaces "$preplaced"} || die 1 "workspace/CHANGELOG.md could not make ${ptag#"$PRODUCT_SERIES"} final"
    printf '%s\n' "${ptag#"$PRODUCT_SERIES"}" >"$path/workspace/VERSION"
  fi
  mreplaced="$(flow_version replaced --repo "$repo" --rev "$start" --version "${mtag#"$MAINTENANCE_SERIES"}" --prefix "$MAINTENANCE_SERIES")" ||
    die 1 "the candidates $mtag replaces could not be told (above)"
  rewrite CHANGELOG.md to-final --version "${mtag#"$MAINTENANCE_SERIES"}" --date "$today" --prefix "$MAINTENANCE_SERIES" \
    ${mreplaced:+--replaces "$mreplaced"} || die 1 "CHANGELOG.md could not make ${mtag#"$MAINTENANCE_SERIES"} final"
  if [ -n "$ptag" ]; then
    rewrite CHANGELOG.md entry --category Product --section "${mtag#"$MAINTENANCE_SERIES"}" --text "$(product_entry "$ptag")" ||
      die 1 "CHANGELOG.md could not record $ptag"
  fi
  if [ -n "$ptag" ]; then
    echo "version: $ptag, the production of $prc (workspace/CHANGELOG.md made final, every candidate section of the cycle up to [${ptag#"$PRODUCT_SERIES"}], workspace/VERSION ${ptag#"$PRODUCT_SERIES"}; CHANGELOG.md records it)"
  else
    echo "version: no product version: qa holds no product candidate not in production"
  fi
  echo "version: $mtag, the production of $mrc at ${start:0:12} (CHANGELOG.md made final, every candidate section of the cycle up to [${mtag#"$MAINTENANCE_SERIES"}])"
  [ -z "$preplaced" ] || echo "version: $ptag replaces the candidates never released: $preplaced"
  [ -z "$mreplaced" ] || echo "version: $mtag replaces the candidates never released: $mreplaced"
  pbase="$(series_tag "$main" "$PRODUCT_SERIES" final)"
  mbase="$(series_tag "$main" "$MAINTENANCE_SERIES" final)"
  n="$(changed_count "$pbase" "$start" "${PRODUCT_PATHS[@]}")"
  if [ "$n" -gt 0 ]; then
    echo "proof: the product changed since ${pbase:-the first commit} ($n commit(s) in workspace/, install.sh)"
  else
    echo "proof: the product unchanged since ${pbase:-the first commit}"
  fi
  n="$(changed_count "$mbase" "$start" "${MAINTENANCE_PATHS[@]}")"
  if [ "$n" -gt 0 ]; then
    echo "proof: the maintenance changed since ${mbase:-the first commit} ($n commit(s) outside workspace/, install.sh and its records and documents)"
  else
    echo "proof: the maintenance unchanged since ${mbase:-the first commit} (only its records and documents: CHANGELOG.md, maintainers/, i18n/, docs/, README.md)"
  fi
  echo "proof: no suite and no test installation: each area was proven by the request that changed it (tests/proofs.json); the validations of what it promotes"
  echo "proof: the documents from main $(git -C "$repo" rev-parse --short=12 "$main"), the root CHANGELOG.md among them: the publication proves them"
}

# ----- A fix of qa or main, in its clone -----

flow_bugfix() { python3 -I "$bugfix" "$@"; }

# series_changelog v|vm: the changelog of a series.
series_changelog() {
  if [ "$1" = "$PRODUCT_SERIES" ]; then echo workspace/CHANGELOG.md; else echo CHANGELOG.md; fi
}

# flow_probe <file>: a commit holding only <file> as CHANGELOG.md, what flow-bugfix.py reads of a fix not committed.
flow_probe() {
  local blob tree
  blob="$(git -C "$path" hash-object -w --no-filters -- "$1")" || return 1
  tree="$(printf '100644 blob %s\tCHANGELOG.md\n' "$blob" | git -C "$path" mktree)" || return 1
  git -C "$path" commit-tree "$tree" -m "probe: the changelog of a fix" </dev/null
}

# fix_version v|vm: "<tag> <label> <kind> <message>" (tab-separated) of the series, or the reason and a failure. On a
# main with no final tag of the maintenance yet, the next patch of the newest final section of CHANGELOG.md.
fix_version() {
  local series="$1" probe out version patch
  probe="$(flow_probe "$path/$(series_changelog "$series")")" || {
    echo "$(series_changelog "$series") could not be read"
    return 1
  }
  if out="$(flow_bugfix version --repo "$path" --rev "$probe" --target "$target" --remote origin --prefix "$series" 2>&1)"; then
    printf '%s\n' "$out"
    return 0
  fi
  if [ "$target" = main ] && [ "$series" = "$MAINTENANCE_SERIES" ] &&
    [ -z "$(series_tag refs/remotes/origin/main "$series" final)" ]; then
    version="$(flow_version parse --json "$path/CHANGELOG.md" |
      python3 -I -c 'import json, sys; print(next((s["version"] for s in json.load(sys.stdin) if s["kind"] == "final"), ""))')"
    if [ -n "$version" ]; then
      patch=$((${version##*.} + 1))
      while git -C "$path" rev-parse -q --verify "refs/tags/$series${version%.*}.$patch" >/dev/null; do
        patch=$((patch + 1))
      done
      printf '%s\t%s\tfinal\t%s: a patch of %s (CHANGELOG.md)\n' "$series${version%.*}.$patch" \
        "${version%.*}.$patch" "$series${version%.*}.$patch" "$version"
      return 0
    fi
  fi
  printf '%s\n' "$out" | tail -n 1
  return 1
}

# fix_release <file> <label>: the Unreleased of a changelog of the clone released as the fix's section.
fix_release() {
  local file="$1" probe out
  probe="$(flow_probe "$path/$file")" || return 1
  out="$(mktemp "${TMPDIR:-/tmp}/caw-version.XXXXXX")"
  if ! flow_bugfix changelog --repo "$path" --rev "$probe" --target "$target" --label "$2" --date "$today" >"$out"; then
    rm -f "$out"
    return 1
  fi
  cat "$out" >"$path/$file"
  rm -f "$out"
}

# own_unreleased: the Unreleased of the clone's CHANGELOG.md holds an entry of the maintenance's own.
own_unreleased() {
  grep -Ev "$RECORD" "$path/CHANGELOG.md" | flow_version next --prefix "$MAINTENANCE_SERIES" --repo "$path" --changelog - \
    >/dev/null 2>&1
}

fix() {
  local ptag="" plabel pmsg mtag mlabel mmsg fork line recorded=0 product=0
  [ -n "$path" ] || die 2 "fix needs --path"
  repo="$path"
  git -C "$path" fetch -q --prune --tags origin 2>/dev/null || die 1 "could not fetch origin in the fix clone"
  fork="$(git -C "$path" merge-base "refs/remotes/origin/$target" HEAD)" || die 1 "the fix does not share history with $target"
  if [ "$(changed_count "$fork" HEAD "${PRODUCT_PATHS[@]}")" -gt 0 ] ||
    [ -n "$(git -C "$path" status --porcelain -- "${PRODUCT_PATHS[@]}")" ]; then
    product=1
  fi
  if [ "$product" = 1 ]; then
    line="$(fix_version "$PRODUCT_SERIES")" ||
      die 1 "no product version for the fix: $line (its entry goes under ## [Unreleased], ### Fixed of workspace/CHANGELOG.md)"
    IFS=$'\t' read -r ptag plabel _ pmsg <<<"$line"
    ! git -C "$path" rev-parse -q --verify "refs/tags/$ptag" >/dev/null || die 1 "$ptag exists already: tell the owner"
    fix_release workspace/CHANGELOG.md "$plabel" || die 1 "workspace/CHANGELOG.md could not take $plabel (above)"
    [ "$target" = qa ] || printf '%s\n' "$plabel" >"$path/workspace/VERSION"
  fi
  if [ -n "$ptag" ] && ! own_unreleased; then
    rewrite CHANGELOG.md entry --category Product --text "$(product_entry "$ptag")" || die 1 "CHANGELOG.md could not record $ptag"
    recorded=1
  fi
  line="$(fix_version "$MAINTENANCE_SERIES")" ||
    die 1 "no version for the fix: $line (its entry goes under ## [Unreleased], ### Fixed of CHANGELOG.md)"
  IFS=$'\t' read -r mtag mlabel _ mmsg <<<"$line"
  ! git -C "$path" rev-parse -q --verify "refs/tags/$mtag" >/dev/null || die 1 "$mtag exists already: tell the owner"
  fix_release CHANGELOG.md "$mlabel" || die 1 "CHANGELOG.md could not take $mlabel (above)"
  if [ -n "$ptag" ] && [ "$recorded" = 0 ]; then
    rewrite CHANGELOG.md entry --category Product --section "$mlabel" --text "$(product_entry "$ptag")" ||
      die 1 "CHANGELOG.md could not record $ptag"
  fi
  echo "tags=${ptag:+$ptag }$mtag"
  [ -z "$ptag" ] || echo "message=$ptag $pmsg"
  echo "message=$mtag $mmsg"
  [ -z "$ptag" ] || echo "version: $ptag, the product's ($pmsg)"
  [ -n "$ptag" ] || echo "version: no product version: the fix leaves workspace/ and install.sh as they are"
  echo "version: $mtag, the maintenance's ($mmsg)"
}

case "$mode:$target" in
  fix:*) fix ;;
  plan:qa) plan ;;
  plan:main) plan_main ;;
  candidate:main) candidate ;;
  write:qa) write ;;
  write:main) write_main ;;
  *) die 2 "unknown mode: $mode $target (--help)" ;;
esac
