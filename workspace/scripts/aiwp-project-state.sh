#!/usr/bin/env bash
# Prints whether each project of projects/ and each POC of custom/pocs/ is a workspace project, and of which version:
# the marker on line 1 of its README.md against the workspace VERSION and migrations/; and, for a project, whether a
# way down waits (a fix of main not in qa, or of qa not in developer). Read only: it never writes,
# fetches or changes a checkout, so the UserPromptSubmit hook, aiwp-cmds.sh open, the gate and /normalize-projects can
# all call it.
# shellcheck source-path=SCRIPTDIR
set -euo pipefail

# Prints the command reference.
usage() {
  cat <<'USAGE'
Usage: scripts/aiwp-project-state.sh [--porcelain] [--] [<project>...]

The marker is line 1 of the README.md of a project (or of a POC folder), read with the fixed expression
  ^<!-- AI-WORKSPACE-PROJECT ([0-9]+\.[0-9]+\.[0-9]+) -->$   (a trailing carriage return is ignored)
For a project of projects/ the README.md that counts is the committed one of developer (git show, never the
checkout); without developer, the one of main; a repo with no commit yet, the file in the folder. For a POC,
custom/pocs/<poc>/README.md. The project is out of date only when a file migrations/<x.y.z>.md exists with a version
above its marker and up to the workspace VERSION: a newer workspace with no new migration asks nothing.

States:
  none        no marker (or no README.md): not a workspace project yet; /normalize-projects brings it in
  current     the marker has no migration pending
  outdated    migrations newer than the marker are pending (listed)
  newer       the marker is above the workspace VERSION: the project was normalized by a newer workspace
  workspace   the workspace's own repository (claude-cli-agents-workspace): recognized, never normalized

<project>: a folder relative to projects/ (billing-api, acme/billing-web), projects/<path>, custom/pocs/<poc>,
pocs/<poc>, or a bare name, matched against the last folder of every repo of projects/ and every POC (all matches
are printed). No <project>: every repo of projects/, at any depth, a repo inside another one included
(billing/billing-api, where billing/ is a repo too), and every POC that custom/pocs/.gitignore keeps (custom/pocs is
the repository of the POCs, which custom/ ignores; a legacy POC of its own of an older workspace included).

Way down pending: the permanent branches of a repo, in the chain main -> qa -> developer, each hold the one above
it; a fix merged on main goes down to qa, and one merged on qa (or come down from main) to developer. Pending when,
among the branches the repo has, an upper one is not an ancestor of the next lower one (main of qa, qa of developer;
main of developer when the repo has no qa yet) and the descent tag of its last version is not in the repository
(python3 -I scripts/git-flow.py way-down, BR-8 of bugfix-flow: a way down made by hand stays pending until bash
scripts/aiwp-cmds.sh bugfix regularize). Read from the remote-tracking refs origin/main, origin/qa and
origin/developer and the local tags as they are (never fetched here); a branch with no tracking ref is read from the
local branch.

Output, one line per project:
  <path>: <state in words>; developer <exists|missing>; checkout on <branch>[; way down pending: <upper> is not
  merged into <lower>[, ...] (the fix goes down the chain main -> qa -> developer)]
--porcelain: tab-separated fields, for scripts:
  kind name path state marker version pending source developer checkout hotfix down
  (kind project|poc; marker and pending "-" when empty, pending comma-separated; source developer|main|folder|file;
  developer yes|no and checkout <branch>|detached for a project, "-" for a POC; hotfix always "-" (kept so the fields
  after it keep their place; the way down is down); down yes|no for a project with at least two of main, qa and
  developer, "-" otherwise and for a POC. New fields are only ever added at the end)

Exit: 0 every project named was found (whatever its state); 1 a project not found, or VERSION unreadable; 2 usage.

Examples:
  bash scripts/aiwp-project-state.sh
  bash scripts/aiwp-project-state.sh billing-api custom/pocs/cache-test
  bash scripts/aiwp-project-state.sh --porcelain acme/billing-web
USAGE
}

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
[ -r "$root/scripts/lib/projects.sh" ] || { echo "error: scripts/lib/projects.sh not found" >&2; exit 2; }
# shellcheck source=lib/projects.sh
. "$root/scripts/lib/projects.sh"
MARKER_RE='^<!-- AI-WORKSPACE-PROJECT ([0-9]+\.[0-9]+\.[0-9]+) -->$'
SEMVER_RE='^[0-9]+\.[0-9]+\.[0-9]+$'
OWN_NAME="claude-cli-agents-workspace"
porcelain=0
args=()

while [ $# -gt 0 ]; do
  case "$1" in
    --porcelain) porcelain=1 ;;
    --help | -h) usage; exit 0 ;;
    --) shift; args+=("$@"); break ;;
    -*) echo "error: unknown option: $1" >&2; exit 2 ;;
    *) args+=("$1") ;;
  esac
  shift
done

version="$(tr -d '[:space:]' <"$root/VERSION" 2>/dev/null || true)"
[[ "$version" =~ $SEMVER_RE ]] || { echo "error: VERSION of the workspace is missing or not x.y.z" >&2; exit 1; }

# Succeeds when version $1 is above version $2 (both x.y.z).
version_gt() {
  local a1 a2 a3 b1 b2 b3
  IFS=. read -r a1 a2 a3 <<<"$1"
  IFS=. read -r b1 b2 b3 <<<"$2"
  [ "$((10#$a1))" -ne "$((10#$b1))" ] && { [ "$((10#$a1))" -gt "$((10#$b1))" ]; return; }
  [ "$((10#$a2))" -ne "$((10#$b2))" ] && { [ "$((10#$a2))" -gt "$((10#$b2))" ]; return; }
  [ "$((10#$a3))" -gt "$((10#$b3))" ]
}

# Prints the versions of migrations/<x.y.z>.md, one per line, in ascending order.
migration_versions() {
  local f v list=()
  for f in "$root/migrations"/*.md; do
    [ -f "$f" ] || continue
    v="${f##*/}"
    v="${v%.md}"
    [[ "$v" =~ $SEMVER_RE ]] && list+=("$v")
  done
  [ "${#list[@]}" -gt 0 ] || return 0
  printf '%s\n' "${list[@]}" | sort -t. -k1,1n -k2,2n -k3,3n
}
migrations="$(migration_versions)"

# Prints the marker version of a README first line read on stdin, or nothing.
marker_of() {
  local line
  IFS= read -r line || [ -n "$line" ] || return 0
  line="${line%$'\r'}"
  if [[ "$line" =~ $MARKER_RE ]]; then printf '%s\n' "${BASH_REMATCH[1]}"; fi
}

# Prints the migrations pending for a marker, comma-separated, or nothing.
pending_for() {
  local marker="$1" v out=""
  while IFS= read -r v; do
    [ -n "$v" ] || continue
    if version_gt "$v" "$marker" && ! version_gt "$v" "$version"; then out="${out:+$out,}$v"; fi
  done <<<"$migrations"
  printf '%s' "$out"
}

# Succeeds when the repo at $1 is the workspace's own repository: its folder or origin is named after it, or a
# branch of it holds the product layout (workspace/VERSION and workspace/scripts/aiwp-cmds.sh).
is_own_repo() {
  local repo="$1" url ref
  [ "${repo##*/}" = "$OWN_NAME" ] && return 0
  url="$(git --no-optional-locks -C "$repo" remote get-url origin 2>/dev/null || true)"
  url="${url%/}"
  url="${url%.git}"
  [ "${url##*[/:]}" = "$OWN_NAME" ] && return 0
  for ref in refs/heads/developer refs/heads/main HEAD; do
    git --no-optional-locks -C "$repo" cat-file -e "$ref:workspace/VERSION" 2>/dev/null &&
      git --no-optional-locks -C "$repo" cat-file -e "$ref:workspace/scripts/aiwp-cmds.sh" 2>/dev/null && return 0
  done
  return 1
}

# Prints one line for a state: path, kind, state, marker, pending, source, developer, checkout, down (yes|no|-) and
# the pairs of the chain whose way down is pending ("main:qa qa:developer").
report() {
  local path="$1" kind="$2" state="$3" marker="$4" pending="$5" source="$6" developer="$7" checkout="$8" down="$9"
  local pairs="${10:-}" words where pair down_words=""
  if [ "$porcelain" -eq 1 ]; then
    printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$kind" "${path##*/}" "$path" "$state" "${marker:--}" \
      "$version" "${pending:--}" "$source" "$developer" "$checkout" - "$down"
    return 0
  fi
  case "$source" in
    developer | main) where="README.md of $source" ;;
    folder) where="README.md of the folder (no commit yet)" ;;
    *) where="$path/README.md" ;;
  esac
  case "$state" in
    none) words="not a workspace project: no marker in $where" ;;
    current) words="up to date (marker $marker, workspace $version)" ;;
    outdated) words="out of date: marker $marker, workspace $version, pending migrations ${pending//,/, }" ;;
    newer) words="marker $marker is newer than the workspace ($version): update the workspace" ;;
    workspace) words="the workspace's own repository: never normalized" ;;
  esac
  if [ "$kind" = project ]; then
    if [ "$developer" = yes ]; then words="$words; developer exists"; else words="$words; developer missing"; fi
    words="$words; checkout on $checkout"
    if [ "$down" = yes ]; then
      for pair in $pairs; do down_words="${down_words:+$down_words, }${pair%%:*} is not merged into ${pair#*:}"; done
      words="$words; way down pending: $down_words (the fix goes down the chain main -> qa -> developer)"
    fi
  fi
  printf '%s: %s\n' "$path" "$words"
}

# Prints the state from a marker (empty: none).
state_of() {
  local marker="$1"
  if [ -z "$marker" ]; then
    echo none
  elif version_gt "$marker" "$version"; then
    echo newer
  elif [ -n "$(pending_for "$marker")" ]; then
    echo outdated
  else
    echo current
  fi
}

# Prints the ref a branch is judged on: its remote-tracking ref origin/<branch>, else the local branch, else nothing.
judged_ref() {
  local repo="$1" branch="$2" ref
  for ref in "refs/remotes/origin/$branch" "refs/heads/$branch"; do
    if git --no-optional-locks -C "$repo" rev-parse -q --verify "$ref" >/dev/null 2>&1; then
      printf '%s\n' "$ref"
      return 0
    fi
  done
}

# Prints the way down of a repo: "-" when it has fewer than two of main, qa and developer, or git cannot tell; "no"
# when each of them it has is an ancestor of the next lower one in the chain main -> qa -> developer, or its way down
# is done by the descent tag of its last version (scripts/git-flow.py way-down, when the workspace has it); else
# "yes" followed by each pair whose way down is pending ("yes main:qa qa:developer"). Read only: the refs and tags as
# they are, never fetched.
down_of() {
  local repo="$1" branch ref out="" rc i names=() refs=()
  for branch in main qa developer; do
    ref="$(judged_ref "$repo" "$branch")"
    [ -n "$ref" ] || continue
    names+=("$branch")
    refs+=("$ref")
  done
  if [ "${#refs[@]}" -lt 2 ]; then
    echo -
    return 0
  fi
  for ((i = 0; i + 1 < ${#refs[@]}; i++)); do
    rc=0
    git --no-optional-locks -C "$repo" merge-base --is-ancestor "${refs[i]}" "${refs[i + 1]}" 2>/dev/null || rc=$?
    if [ "$rc" = 1 ] && [ -r "$root/scripts/git-flow.py" ] &&
      python3 -I -B "$root/scripts/git-flow.py" way-down --repo "$repo" --remote origin "${names[i]}" "${names[i + 1]}" \
        >/dev/null 2>&1; then
      rc=0
    fi
    case "$rc" in
      0) ;;
      1) out="$out ${names[i]}:${names[i + 1]}" ;;
      *) echo -; return 0 ;;
    esac
  done
  if [ -n "$out" ]; then echo "yes$out"; else echo no; fi
}

# Reports a repo of projects/ given relative to projects/.
project_state() {
  local rel="$1" repo="$root/projects/$1" g developer=no checkout source marker="" state pending="" down pairs
  g=(git --no-optional-locks -C "$repo")
  git -C "$repo" rev-parse -q --verify refs/heads/developer >/dev/null 2>&1 && developer=yes
  checkout="$("${g[@]}" symbolic-ref -q --short HEAD 2>/dev/null || echo detached)"
  down="$(down_of "$repo")"
  pairs=""
  case "$down" in yes*) pairs="${down#yes}" ;; esac
  down="${down%% *}"
  if is_own_repo "$repo"; then
    report "projects/$rel" project workspace "" "" - "$developer" "$checkout" "$down" "$pairs"
    return 0
  fi
  if [ "$developer" = yes ]; then
    source=developer
  elif "${g[@]}" rev-parse -q --verify refs/heads/main >/dev/null 2>&1; then
    source=main
  else
    source=folder
  fi
  if [ "$source" = folder ]; then
    [ -f "$repo/README.md" ] && marker="$(marker_of <"$repo/README.md")"
  else
    marker="$("${g[@]}" show "refs/heads/$source:README.md" 2>/dev/null | marker_of || true)"
  fi
  state="$(state_of "$marker")"
  [ "$state" != outdated ] || pending="$(pending_for "$marker")"
  report "projects/$rel" project "$state" "$marker" "$pending" "$source" "$developer" "$checkout" "$down" "$pairs"
}

# Reports a POC folder of custom/pocs/.
poc_state() {
  local name="$1" marker="" state pending=""
  [ -f "$root/custom/pocs/$name/README.md" ] && marker="$(marker_of <"$root/custom/pocs/$name/README.md")"
  state="$(state_of "$marker")"
  [ "$state" != outdated ] || pending="$(pending_for "$marker")"
  report "custom/pocs/$name" poc "$state" "$marker" "$pending" file - - -
}

# Prints the POC folders of custom/pocs/ the custom layer keeps (one the repository of the POCs ignores is outside the
# workspace; the line custom/.gitignore holds for that repository, or for a legacy POC of its own, does not count:
# custom_item_outside).
poc_names() {
  local d name
  for d in "$root/custom/pocs"/*/; do
    d="${d%/}"
    [ -d "$d" ] && [ ! -L "$d" ] || continue
    name="${d##*/}"
    custom_item_outside "$root" pocs "$name" && continue
    printf '%s\n' "$name"
  done
}

# Succeeds when projects/<rel> is the root of a repo of projects/.
is_project() {
  local rel="$1"
  [ -n "$rel" ] && [ -e "$root/projects/$rel/.git" ] && [ ! -L "$root/projects/$rel" ]
}

# Reports one argument; fails when it names nothing.
report_arg() {
  local arg="${1%/}" found=0 rel name
  case "$arg" in
    /* | *..* | '') echo "error: not a project of projects/ or a POC of custom/pocs/: $1" >&2; return 1 ;;
  esac
  case "$arg" in
    custom/pocs/* | pocs/*)
      name="${arg#custom/}"
      name="${name#pocs/}"
      if [[ "$name" != */* ]] && [ -d "$root/custom/pocs/$name" ]; then
        if custom_item_outside "$root" pocs "$name"; then
          echo "error: $1 is ignored by the custom layer (custom/pocs/.gitignore): outside this workspace" >&2
          return 1
        fi
        poc_state "$name"
        return 0
      fi
      echo "error: POC not found: $1" >&2
      return 1
      ;;
    projects/*) arg="${arg#projects/}" ;;
  esac
  if is_project "$arg"; then
    project_state "$arg"
    return 0
  fi
  if [[ "$arg" != */* ]]; then
    while IFS= read -r rel; do
      [ -n "$rel" ] || continue
      rel="${rel#projects/}"
      [ "${rel##*/}" = "$arg" ] || continue
      project_state "$rel"
      found=1
    done < <(projects_repos "$root")
    if [ -d "$root/custom/pocs/$arg" ] && ! custom_item_outside "$root" pocs "$arg"; then
      poc_state "$arg"
      found=1
    fi
  fi
  [ "$found" -eq 1 ] && return 0
  echo "error: project not found: $1" >&2
  return 1
}

rc=0
if [ "${#args[@]}" -eq 0 ]; then
  while IFS= read -r rel; do
    [ -n "$rel" ] && project_state "${rel#projects/}"
  done < <(projects_repos "$root")
  while IFS= read -r name; do
    [ -n "$name" ] && poc_state "$name"
  done < <(poc_names)
else
  for a in "${args[@]}"; do
    report_arg "$a" || rc=1
  done
fi
exit "$rc"
