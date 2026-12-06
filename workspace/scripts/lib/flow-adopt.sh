# shellcheck shell=bash disable=SC2154  # root, LOCKS: globals of scripts/aiwp-flow.sh
# The adoption of the git flow by a repository of projects/ (BR-30 of git-flow, /normalize-projects with the
# migration of migrations/0.2.0.md): qa created on its remote, on the commit of the code published in QA, else on the
# tip of main, by scripts/flow-adopt.py; main never moves, no history is rewritten, no base goes back. Sourced by
# scripts/aiwp-flow.sh, whose helpers it uses (die, flow_py, repo_src, cleanup, LOCKS). A way down the
# adoption leaves pending (main not in qa, or qa not in developer: a fix merged on main or qa outside the flow,
# A-6) is recorded as a published fix, so /bugfix takes it down (scripts/lib/flow-down.sh): its record
# .work/work/merges/.fixes/<work> and the "published" line of its log, as bugfix publish writes them.

# Prints the reference of the adoption.
adopt_usage() {
  cat <<'USAGE'
Usage: scripts/aiwp-cmds.sh qa <repo> [--at <revision>] [--create]
       (these files: scripts/aiwp-flow.sh, scripts/lib/flow-adopt.sh, scripts/flow-adopt.py)

The adoption of the git flow developer -> qa -> main by projects/<repo> (/normalize-projects, migrations/0.2.0.md).
qa <repo>
      Read only, after a fetch of its branches and tags: where qa lands on the remote and why (python3 -I
      scripts/flow-adopt.py --help): already there (checked, never moved); else the commit of the code published in
      QA, found by reading only (--at, the commit the person names; the newest candidate tag of the open cycle; the
      newest tag of the QA environment; the newest published release or fix branch of QA), else the tip of main;
      each piece of evidence with its verdict; and the way down the adoption leaves pending. Exit 1 when it stops (no
      remote, no main or no developer on the remote, an --at that cannot hold qa).
qa <repo> --create
      Only after the person confirmed the plan above (like developer --create). Takes the lock of the repo
      (.work/work/merges/<repo>/, scripts/lib/flow-lock.sh), fetches, plans again, then:
      1. qa missing on the remote: pushes the commit of the plan as qa (a new branch; nothing else moves), and the
         local qa of projects/<repo> follows. qa already there: never moved, only the local qa follows.
      2. A way down pending (main not in qa: main -> qa -> developer; qa not in developer: qa -> developer): recorded
         once as the fix <yyyy-mm-dd>-adopt-<repo> (.work/work/merges/.fixes/), which the person's /bugfix main (or
         /bugfix qa) takes down: bash scripts/aiwp-cmds.sh bugfix down <work>. A record of an earlier adoption of
         the repo is reused, never written twice.
      3. The closing check: qa of the remote at the commit, main where it was. "adoption done".
      The same command again changes nothing: qa is checked, the record found.
<repo>: a repo folder relative to projects/, at any depth (acme/billing-api).
Exit: 0 done (or planned); 1 refused or stopped (the reason printed); 2 usage error.
Example:
  bash scripts/aiwp-cmds.sh qa acme/billing-api
  bash scripts/aiwp-cmds.sh qa acme/billing-api --create
  bash scripts/aiwp-cmds.sh qa acme/billing-api --at v1.4.0-rc.2 --create
USAGE
}

# Prints the work name of an adoption's way down for a repo path: <date>-adopt-<the path in kebab case>.
adopt_work_name() {
  local path="$1" slug
  slug="$(printf '%s' "${path#projects/}" | tr '[:upper:]' '[:lower:]' | sed -e 's/[^a-z0-9]\{1,\}/-/g' -e 's/^-//' -e 's/-$//')"
  printf '%s-adopt-%s\n' "$(date -u +%Y-%m-%d)" "${slug:-repo}"
}

# Prints the record of an earlier adoption's way down of a repo path ("<work><TAB><branch><TAB><target>"), or nothing.
adopt_record_of() {
  local path="$1" file
  for file in "$root/.work/work/merges/.fixes"/*; do
    [ -f "$file" ] || continue
    awk -F '\t' -v p="$path" -v w="${file##*/}" '$1 == p && ($2 == "fix-main/adoption" || $2 == "fix-qa/adoption") {
      print w "\t" $2 "\t" $3; found = 1; exit } END { exit !found }' "$file" && return 0
  done
  return 0
}

# Records the way down an adoption leaves pending as a published fix of the repo (once): the record of its work and
# the "published" line of the log of its branch, which bugfix down reads. Prints the work.
adopt_record_down() {
  local src="$1" path="$2" target="$3" sha="$4" tag="$5" found work branch dir n=2
  found="$(adopt_record_of "$path")"
  if [ -n "$found" ]; then
    IFS=$'\t' read -r work branch target <<<"$found"
    [ "$target" = main ] || [ "$target" = qa ] || die 1 "the record .work/work/merges/.fixes/$work names no target (main or qa): tell the human"
  else
    dir="$root/.work/work/merges/.fixes"
    work="$(adopt_work_name "$path")"
    while [ -e "$dir/$work" ]; do
      work="$(adopt_work_name "$path")-$n"
      n=$((n + 1))
    done
    branch="fix-$target/adoption"
    mkdir -p "$dir" || die 1 "could not create .work/work/merges/.fixes"
    printf '%s\t%s\t%s\n' "$path" "$branch" "$target" >"$dir/$work" || die 1 "could not write .work/work/merges/.fixes/$work"
  fi
  flow_log_open "$root" "$src" "$branch" || die 1 "could not open the log of $path"
  flow_logged published "sha=$sha" ||
    flow_log published "done" "tag=${tag:--} sha=$sha destination=$target" || die 1 "could not write the log of $path"
  printf '%s\t%s\n' "$work" "$target"
}

# qa <repo> [--at <revision>] [--create]: the adoption (adopt_usage).
cmd_qa() {
  local repo="" at="" create=0 path src plan args action qa source evidence down down_sha down_tag main developer now \
    record
  while [ $# -gt 0 ]; do
    case "$1" in
      --help | -h) adopt_usage; return 0 ;;
      --create) create=1 ;;
      --at) [ $# -ge 2 ] && [ -n "$2" ] || die 2 "--at needs a revision"; at="$2"; shift ;;
      -*) die 2 "unknown option: $1" ;;
      *) [ -z "$repo" ] || die 2 "qa takes one <repo>"; repo="$1" ;;
    esac
    shift
  done
  [ -n "$repo" ] || die 2 "usage: qa <repo> [--at <revision>] [--create] (qa --help)"
  path="projects/${repo#projects/}"
  src="$(repo_src "$path")"
  [ -e "$src/.git" ] || die 1 "$path is not a repository"
  git -C "$src" remote get-url origin >/dev/null 2>&1 ||
    die 1 "$path has no remote: qa is adopted on the remote; create the repository on the git server, add it as origin, and run again"
  args=(plan --repo "$src")
  [ -z "$at" ] || args+=(--at "$at")
  if [ "$create" = 1 ]; then
    trap cleanup EXIT
    flow_lock "$root" "$src" "adopt qa" "adopt-qa" || exit 1
    LOCKS+=("$FLOW_LOCK")
  fi
  # The branches with the ones gone from the remote pruned, then the tags (never pruned: a local tag stays).
  if ! timeout 120 git -C "$src" fetch -q --prune origin || ! timeout 120 git -C "$src" fetch -q --tags origin; then
    die 1 "could not fetch the branches and tags of $path; nothing changed"
  fi
  echo "$path:"
  flow_py flow-adopt.py "${args[@]}" | sed 's/^/  /' || die 1 "the adoption of $path stops before anything changes (above)"
  [ "$create" = 1 ] || return 0
  plan="$(flow_py flow-adopt.py "${args[@]}" --tsv)" || die 1 "the adoption of $path stops before anything changes (above)"
  IFS=$'\t' read -r action qa source evidence down down_sha down_tag main developer _ <<<"$plan"
  [ "$evidence" != - ] || evidence=""
  # 1. qa on the remote: created once, never moved.
  if [ "$action" = create ]; then
    timeout 120 git -C "$src" push -q origin "$qa:refs/heads/qa" ||
      die 1 "the remote of $path refused the creation of qa (above): nothing moved; tell the human"
    flow_log created "done" "sha=$qa source=$source evidence=$evidence" || true
    echo "created on the remote: qa at ${qa:0:12} ($source${evidence:+ $evidence})"
  fi
  now="$(flow_permanent_sha "$src" qa)" || die 1 "could not read qa of the remote of $path"
  [ "$now" = "$qa" ] || die 1 "qa of the remote of $path is at ${now:0:12}, not ${qa:0:12}: someone moved it meanwhile; nothing else changed; tell the human"
  flow_local_destination "$src" qa "$qa" || true
  # 2. The way down the adoption leaves pending, recorded once as a published fix.
  if [ "$down" != - ]; then
    [ "$down_tag" != - ] || down_tag=""
    record="$(adopt_record_down "$src" "$path" "$down" "$down_sha" "$down_tag")" || exit 1
    echo "way down pending: recorded as the fix ${record%%$'\t'*}: under the person's /bugfix ${record#*$'\t'}, bash scripts/aiwp-cmds.sh bugfix down ${record%%$'\t'*} takes it down (bash scripts/aiwp-cmds.sh bugfix --help)"
  fi
  # 3. The closing check: qa where the plan put it, main where it was.
  now="$(flow_permanent_sha "$src" main)" || die 1 "could not read main of the remote of $path"
  [ "$now" = "$main" ] || die 1 "main of the remote of $path moved during the adoption (${main:0:12} -> ${now:0:12}): not by this command; tell the human"
  echo "closing check: passed (qa at ${qa:0:12}, main at ${main:0:12} not moved, developer at ${developer:0:12})"
  echo "adoption done: $path"
}
