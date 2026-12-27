# shellcheck shell=bash disable=SC2154  # root, custom, work: globals of scripts/custom-repos.sh
# The POCs and tools an older core made repositories of their own (legacy item repositories,
# custom/<type>/<name>/.git), brought into the repository of their type by scripts/custom-repos.sh apply: which ones
# there are and why one cannot come yet, what is read from their remote, their refs and history brought into the
# repository being built (lib/item-history.sh), its two branches combined, and their ignore rules carried. Sourced by
# scripts/custom-repos.sh; it uses its globals root, custom and work and its functions type_folders, is_repo and
# escape_glob.
# - main of the type repository: each legacy item at its own main; developer: main when no legacy item has anything
#   beyond its main, else one commit on top of it (first parent main, then the developer of each such item) holding
#   each legacy item at its own developer. main is an ancestor of developer, and every commit brought is reachable
#   from developer.
# - Nothing is ever pushed to the remote of a legacy item repository; a fetch only reads it.

# legacy_items <type>: the item folders of custom/<type>/ that hold a .git (a repository of its own, or a .git file
# legacy_stop names), one name per line; a folder outside the workspace (an excluded POC) is left out.
legacy_items() {
  local t="$1" name
  while IFS= read -r name; do
    if [ -z "$name" ] || [ ! -e "$custom/$t/$name/.git" ] || custom_item_outside "$root" "$t" "$name"; then continue; fi
    printf '%s\n' "$name"
  done < <(type_folders "$t")
}

# legacy_label <type> <name>: the path of a legacy item as the lines show it.
legacy_label() { printf 'custom/%s/%s\n' "$1" "$2"; }

# legacy_dev <dir>: prints developer when the repository has it, else main.
legacy_dev() {
  if git -C "$1" rev-parse -q --verify refs/heads/developer >/dev/null; then echo developer; else echo main; fi
}

# legacy_worktrees <dir>: the number of linked worktrees of the repository whose folder is still there (a stale entry,
# its folder gone, is not counted).
legacy_worktrees() {
  local w g live=0
  for w in "$1/.git/worktrees"/*/; do
    [ -f "$w/gitdir" ] || continue
    g="$(head -n 1 "$w/gitdir")"
    case "$g" in /*) ;; *) g="$w$g" ;; esac
    [ ! -e "$g" ] || live=$((live + 1))
  done
  echo "$live"
}

# legacy_stop <type> <name>: prints why the legacy item repository cannot be brought now, with the way out, or nothing:
# a name git refuses in a ref (its refs and tags become <name>/...), a .git that is a file, a linked worktree (the
# switch would break it), no commit, no main, a checkout on another branch than developer (main when it has no
# developer) or detached, main with commits developer lacks.
legacy_stop() {
  local t="$1" n="$2" d="$custom/$1/$2" l b want w
  l="$(legacy_label "$t" "$n")"
  if ! git check-ref-format "refs/legacy/$n/heads/main"; then
    echo "$l: git refuses the name $n in a ref, and its tags become $n/<tag>: rename its folder to a name with no .. and no final . or .lock (mv $l custom/$t/<new name>), and its line in custom/.gitignore with it"
    return 0
  fi
  if [ ! -d "$d/.git" ] || ! is_repo "$d"; then
    echo "$l/.git is not a repository of its own (a .git file?): move it away first"
    return 0
  fi
  w="$(legacy_worktrees "$d")"
  if [ "$w" -gt 0 ]; then
    echo "$l has $w linked worktree(s), which the switch would break: git -C $l worktree list, then commit what each holds and remove it (git -C $l worktree remove <path>)"
    return 0
  fi
  if ! git -C "$d" rev-parse -q --verify 'HEAD^{commit}' >/dev/null; then
    echo "$l is a repository with no commit: commit its files (git -C $l commit) or move its .git away"
    return 0
  fi
  if ! git -C "$d" rev-parse -q --verify 'refs/heads/main^{commit}' >/dev/null; then
    echo "$l has no main: make it where its last published version is (git -C $l branch main <commit>)"
    return 0
  fi
  want="$(legacy_dev "$d")"
  if ! b="$(git -C "$d" symbolic-ref -q --short HEAD)"; then
    echo "$l is not on a branch (a detached HEAD): git -C $l switch $want"
    return 0
  fi
  if [ "$b" != "$want" ]; then
    echo "$l is on the branch $b, not $want: commit or stash its changes there, then git -C $l switch $want (the branch $b stays in its repository)"
    return 0
  fi
  if [ "$want" = developer ] && ! git -C "$d" merge-base --is-ancestor main developer; then
    echo "$l has commits on main that developer lacks: bring them to developer first (git -C $l merge main)"
  fi
  return 0
}

# legacy_remote <type> <name>: reads the remote of the legacy item repository, when it has one, before it is brought:
# its developer and main into refs/remotes/origin/, its tags this repository lacks into refs/tags/ (a tag it already
# has on another object stays as it is, named). Prints "attention: ..." lines, and "stop ..." for a local developer
# or main the remote is ahead of (or a developer only the remote has), with the command; returns 1 after a stop line.
# A remote that cannot be read: an attention: line, and what is local is brought. Never pushes.
legacy_remote() {
  local t="$1" n="$2" d="$custom/$1/$2" l heads specs=() b r_sha tag sha have rc=0
  l="$(legacy_label "$t" "$n")"
  git -C "$d" remote get-url origin >/dev/null 2>&1 || return 0
  if ! heads="$(timeout 120 git -C "$d" ls-remote --heads --tags origin 2>/dev/null)"; then
    echo "attention: the remote of $l could not be read: its developer, main and tags are brought as they are here"
    return 0
  fi
  for b in developer main; do
    awk -v r="refs/heads/$b" '$2 == r { f = 1 } END { exit !f }' <<<"$heads" &&
      specs+=("+refs/heads/$b:refs/remotes/origin/$b")
  done
  while IFS=$'\t' read -r sha tag; do
    case "$tag" in refs/tags/*'^{}' | '') continue ;; refs/tags/*) ;; *) continue ;; esac
    if have="$(git -C "$d" rev-parse -q --verify "$tag")"; then
      [ "$have" = "$sha" ] ||
        echo "attention: $l: the tag ${tag#refs/tags/} is on another object on its remote; the one here is brought"
      continue
    fi
    specs+=("$tag:$tag")
  done <<<"$heads"
  if [ "${#specs[@]}" -gt 0 ] && ! timeout 120 git -C "$d" fetch -q --no-tags origin "${specs[@]}" 2>/dev/null; then
    echo "attention: the remote of $l could not be read: its developer, main and tags are brought as they are here"
    return 0
  fi
  for b in developer main; do
    r_sha="$(git -C "$d" rev-parse -q --verify "refs/remotes/origin/$b")" || continue
    if ! git -C "$d" rev-parse -q --verify "refs/heads/$b" >/dev/null; then
      if [ "$b" = developer ]; then
        echo "stop $l has no developer and its remote has one: git -C $l switch developer"
      else
        echo "stop $l has no main and its remote has one: git -C $l branch --track main origin/main"
      fi
      rc=1
      continue
    fi
    git -C "$d" merge-base --is-ancestor "$r_sha" "refs/heads/$b" && continue
    if [ "$(git -C "$d" symbolic-ref -q --short HEAD)" = "$b" ]; then
      echo "stop $l: $b of its remote has commits the local $b lacks: git -C $l merge --ff-only origin/$b"
    else
      echo "stop $l: $b of its remote has commits the local $b lacks: git -C $l fetch origin $b:$b"
    fi
    rc=1
  done
  return "$rc"
}

# legacy_kept <type> <name>: the path, from the workspace root, where the .git of the legacy item repository will be
# kept: .work/item-repos/<type>-<name>.git, or -2, -3... when taken.
legacy_kept() {
  local base=".work/item-repos/$1-$2" k i=1
  k="$base.git"
  while [ -e "$root/$k" ] || [ -e "$root/${k%.git}.map" ]; do
    i=$((i + 1))
    k="$base-$i.git"
  done
  printf '%s\n' "$k"
}

# legacy_bring <git dir> <type> <name>: brings the legacy item repository into the repository being built in <git
# dir>: its main, its developer and every tag fetched under refs/legacy/<name>/, every commit reachable from them
# rewritten under <name>/ (prefix_history), its tags made <name>/<tag> (prefix_tags). Appends to $work/legacy
# "<name><TAB><kept path>", to $work/tags the renamed tags, to $work/attention the tags left and the other branches
# that stay in the kept repository; writes the map $work/map/<name>.map ("# custom/<type>/<name>" then "<old> <new>"
# per commit). Fails when git fails.
legacy_bring() {
  local gd="$1" t="$2" n="$3" d="$custom/$2/$3" maps="$work/map/$3" kept specs refs=() ref what ptype tag why f b
  kept="$(legacy_kept "$t" "$n")"
  specs=("+refs/heads/main:refs/legacy/$n/heads/main" "+refs/tags/*:refs/legacy/$n/tags/*")
  [ "$(legacy_dev "$d")" = main ] || specs+=("+refs/heads/developer:refs/legacy/$n/heads/developer")
  git --git-dir="$gd" fetch -q --no-tags "$d" "${specs[@]}" || return 1
  while read -r ref what ptype; do
    if [ "$what" = commit ] || [ "$ptype" = commit ]; then refs+=("$ref"); fi
  done < <(git --git-dir="$gd" for-each-ref --format='%(refname) %(objecttype) %(*objecttype)' "refs/legacy/$n")
  prefix_history "$gd" "$n" "$maps" "${refs[@]}" || return 1
  prefix_tags "$gd" "$n" "$maps" "refs/legacy/$n/tags" >"$work/tags.$n" || return 1
  while IFS=$'\t' read -r what tag why; do
    case "$what" in
      renamed) printf '%s/%s\n' "$n" "$tag" >>"$work/tags" ;;
      left) echo "attention: custom/$t/$n: the tag $tag is not brought ($why); it stays in the kept repository $kept" >>"$work/attention" ;;
    esac
  done <"$work/tags.$n"
  rm -f "$work/tags.$n"
  while IFS= read -r b; do
    case "$b" in main | developer | '') continue ;; esac
    echo "attention: custom/$t/$n: the branch $b is not brought; it stays in the kept repository $kept" >>"$work/attention"
  done < <(git -C "$d" for-each-ref --format='%(refname:short)' refs/heads)
  legacy_left_lines "$d/.git" "$t" "$n" "$kept" >>"$work/attention"
  {
    printf '# custom/%s/%s\n' "$t" "$n"
    for f in "$maps"/*; do
      [ -f "$f" ] && printf '%s %s\n' "${f##*/}" "$(cat "$f")"
    done
  } >"$work/map/$n.map"
  printf '%s\t%s\n' "$n" "$kept" >>"$work/legacy"
}

# legacy_refs_left <git dir>: the refs of a legacy item repository that are never brought (outside refs/heads,
# refs/tags and refs/remotes), one line per kind, the stash first: "stash<TAB><entries>" or "refs/<kind>/<TAB><refs>".
legacy_refs_left() {
  local gd="$1" ref kind
  git --git-dir="$gd" for-each-ref --format='%(refname)' | while IFS= read -r ref; do
    case "$ref" in
      refs/heads/* | refs/tags/* | refs/remotes/*) continue ;;
      refs/stash) printf 'stash\t%s\n' "$(git --git-dir="$gd" reflog show refs/stash 2>/dev/null | wc -l | tr -d ' ')" ;;
      refs/*/*)
        kind="${ref#refs/}"
        printf 'refs/%s/\n' "${kind%%/*}"
        ;;
      *) printf '%s/\n' "$ref" ;;
    esac
  done | awk -F'\t' '$1 == "stash" { print "0\t" $0; next } { n[$1]++ } END { for (k in n) printf "1\t%s\t%d\n", k, n[k] }' |
    LC_ALL=C sort | cut -f2-
}

# legacy_staged <git dir>: the paths whose staged version differs from HEAD in the index of a legacy item repository,
# comma separated (nothing when none).
legacy_staged() {
  git --git-dir="$1" diff --cached --name-only -z HEAD 2>/dev/null | tr '\0' '\n' | sed '/^$/d' | paste -sd, - |
    sed 's/,/, /g'
}

# legacy_left_lines <git dir> <type> <name> <kept path>: the attention: lines of what of a legacy item repository is
# not brought besides its other branches and tags: its stash, each other kind of ref (notes...), the staged version of
# its paths (the files on disk are brought); each stays in the kept repository, with the command that shows it.
legacy_left_lines() {
  local gd="$1" l="custom/$2/$3" kept="$4" kind count staged
  while IFS=$'\t' read -r kind count; do
    case "$kind" in
      '') continue ;;
      stash) echo "attention: $l: its stash ($count entry(ies)) is not brought; it stays in the kept repository $kept: git --git-dir=$kept reflog show refs/stash" ;;
      *) echo "attention: $l: its refs $kind ($count) are not brought; they stay in the kept repository $kept: git --git-dir=$kept for-each-ref $kind" ;;
    esac
  done < <(legacy_refs_left "$gd")
  staged="$(legacy_staged "$gd")"
  [ -z "$staged" ] ||
    echo "attention: $l: the staged version of $staged is not brought (the files on disk are); it stays in the index of the kept repository $kept: git --git-dir=$kept diff --cached"
}

# legacy_kept_left <type> <name> <kept path>: what the kept repository of a legacy item still holds that is nowhere
# else, read from it now, comma separated (nothing when nothing): its branches other than main and developer, its
# tags the repository of the type lacks as <name>/<tag>, its stash, its other kinds of refs, its staged paths.
legacy_kept_left() {
  local t="$1" n="$2" gd="$root/$3" parts=() b tag kind count staged list
  list=""
  while IFS= read -r b; do
    case "$b" in main | developer | '') continue ;; esac
    list="${list:+$list, }$b"
  done < <(git --git-dir="$gd" for-each-ref --format='%(refname:short)' refs/heads)
  [ -z "$list" ] || parts+=("the branches $list")
  list=""
  if is_repo "$custom/$t"; then
    while IFS= read -r tag; do
      [ -n "$tag" ] || continue
      git -C "$custom/$t" rev-parse -q --verify "refs/tags/$n/$tag" >/dev/null || list="${list:+$list, }$tag"
    done < <(git --git-dir="$gd" for-each-ref --format='%(refname:lstrip=2)' refs/tags)
  fi
  [ -z "$list" ] || parts+=("the tags $list")
  while IFS=$'\t' read -r kind count; do
    case "$kind" in
      '') ;;
      stash) parts+=("the stash ($count)") ;;
      *) parts+=("the refs $kind ($count)") ;;
    esac
  done < <(legacy_refs_left "$gd")
  staged="$(legacy_staged "$gd")"
  [ -z "$staged" ] || parts+=("the staged version of $staged")
  [ "${#parts[@]}" -eq 0 ] || printf '%s\n' "${parts[@]}" | paste -sd';' - | sed 's/;/; /g'
}

# legacy_mapped <name> <ref>: the commit of the repository being built that the commit of refs/legacy/<name>/<ref>
# became.
legacy_mapped() {
  cat "$work/map/$1/$(git --git-dir="$work/build/.git" rev-parse "refs/legacy/$1/$2^{commit}")"
}

# tree_with <git dir> <tree or ""> <name>=<tree>...: prints a tree: the root entries of <tree> (none when "") with each
# <name> set to that tree.
tree_with() {
  local gd="$1" base="$2" e name spec drop=" "
  shift 2
  for spec in "$@"; do drop+="${spec%%=*} "; done
  {
    if [ -n "$base" ]; then
      git --git-dir="$gd" ls-tree -z "$base" | while IFS= read -r -d '' e; do
        name="${e#*$'\t'}"
        case "$drop" in *" $name "*) continue ;; esac
        printf '%s\0' "$e"
      done
    fi
    for spec in "$@"; do printf '040000 tree %s\t%s\0' "${spec#*=}" "${spec%%=*}"; done
  } | git --git-dir="$gd" mktree -z
}

# combine_main <git dir> <type> <tip or ""> <name>...: prints the commit main of the type repository holds before the
# commit of what is on disk: the history of the type folder in custom/ (<tip>) with each legacy item at its own main
# (a legacy item wins over a folder of that name custom/ still tracked); one commit "chore(custom): <type> becomes one
# repository" whose parents are <tip> and each item's mapped main, or that one parent when it already has that tree.
combine_main() {
  local gd="$1" t="$2" tip="$3" n specs=() parents=() tree p commit base=""
  shift 3
  [ -z "$tip" ] || { parents+=("$tip"); base="$tip^{tree}"; }
  for n in "$@"; do
    specs+=("$n=$(git --git-dir="$gd" rev-parse "refs/legacy/$n/heads/main^{tree}")")
    parents+=("$(legacy_mapped "$n" heads/main)")
  done
  tree="$(tree_with "$gd" "$base" "${specs[@]}")" || return 1
  if [ "${#parents[@]}" -eq 1 ] && [ "$(git --git-dir="$gd" rev-parse "${parents[0]}^{tree}")" = "$tree" ]; then
    printf '%s\n' "${parents[0]}"
    return 0
  fi
  commit=()
  for p in "${parents[@]}"; do commit+=(-p "$p"); done
  printf 'chore(custom): %s becomes one repository\n\nThe repositories of their own brought, each tag named <item>/<tag>: %s.\n' \
    "$t" "$(printf '%s\n' "$@" | paste -sd, - | sed 's/,/, /g')" | git --git-dir="$gd" commit-tree "$tree" "${commit[@]}" -F -
}

# combine_developer <git dir> <type> <main> <name>...: prints the commit developer of the type repository starts on:
# <main> when no legacy item has a developer beyond its main; else one commit "chore(custom): <type>: the unreleased
# work of <items> on developer", its first parent <main>, then the mapped developer of each such item, holding each
# at its own developer.
combine_developer() {
  local gd="$1" t="$2" main="$3" n specs=() parents=(-p "$3") ahead=() tree
  shift 3
  for n in "$@"; do
    git --git-dir="$gd" rev-parse -q --verify "refs/legacy/$n/heads/developer" >/dev/null || continue
    [ "$(git --git-dir="$gd" rev-parse "refs/legacy/$n/heads/developer")" != \
      "$(git --git-dir="$gd" rev-parse "refs/legacy/$n/heads/main")" ] || continue
    specs+=("$n=$(git --git-dir="$gd" rev-parse "refs/legacy/$n/heads/developer^{tree}")")
    parents+=(-p "$(legacy_mapped "$n" heads/developer)")
    ahead+=("$n")
  done
  if [ "${#ahead[@]}" -eq 0 ]; then
    printf '%s\n' "$main"
    return 0
  fi
  tree="$(tree_with "$gd" "$main^{tree}" "${specs[@]}")" || return 1
  printf 'chore(custom): %s: the unreleased work of %s on developer\n\nmain holds each item at its last main; developer each at its own developer.\n' \
    "$t" "$(printf '%s\n' "${ahead[@]}" | paste -sd, - | sed 's/,/, /g')" |
    git --git-dir="$gd" commit-tree "$tree" "${parents[@]}" -F -
}

# legacy_exclude <type> <name>: the lines of the exclude file of the type repository for a legacy item: the rules of
# custom/ above do not apply under its folder (it was ignored whole there), its own .git/info/exclude rewritten under
# /<name>/ (a pattern with no inner slash p -> /<name>/**/p, any other a/b -> /<name>/a/b, a leading ! kept), and the
# exact list of what it ignores today. Its .gitignore files are in its tree.
legacy_exclude() {
  local t="$1" n="$2" d="$custom/$1/$2" line neg body
  printf '# custom/%s/%s, a repository of its own before: its ignore rules, under its folder.\n' "$t" "$n"
  printf '!/%s/**\n' "$n"
  if [ -f "$d/.git/info/exclude" ]; then
    while IFS= read -r line || [ -n "$line" ]; do
      line="${line%$'\r'}"
      case "$line" in '' | '#'*) continue ;; esac
      neg=""
      body="$line"
      case "$body" in '!'*) neg='!'; body="${body#!}" ;; esac
      case "${body%/}" in
        */*) printf '%s/%s/%s\n' "$neg" "$n" "${body#/}" ;;
        *) printf '%s/%s/**/%s\n' "$neg" "$n" "$body" ;;
      esac
    done <"$d/.git/info/exclude"
  fi
  git -C "$d" ls-files -z --others --ignored --exclude-standard --directory | while IFS= read -r -d '' line; do
    [ -n "$line" ] && printf '/%s/%s\n' "$n" "$(escape_glob "$line")"
  done
}

# legacy_changed <type> <name>: the paths of the legacy item that differ from its HEAD or are untracked and not
# ignored, each as <name>/<path>, sorted.
legacy_changed() {
  local d="$custom/$1/$2"
  {
    git -C "$d" diff --name-only -z --no-renames HEAD
    git -C "$d" ls-files -z --others --exclude-standard
  } | tr '\0' '\n' | sed '/^$/d' | sed "s|^|$2/|" | LC_ALL=C sort -u
}
