# shellcheck shell=bash
# The history of a POC or tool that an older core made a repository of its own (a legacy item repository), rewritten
# under its folder so it lives in the repository of its type: each commit becomes one whose tree holds the item's tree
# at <name>/, with the same author, committer, dates and message and its parents mapped; each tag becomes
# <name>/<tag>. Git plumbing only, no git filter-repo; the map is a folder of files, one per commit, so it runs on the
# bash of macOS too. Sourced by scripts/custom-repos.sh (apply), which fetches the item's refs into the repository being
# built first.

ITEM_EMPTY_TREE=4b825dc642cb6eb9a060e54bf8d69288fbee4904

# prefix_history <git dir> <name> <map dir> <ref>...: rewrites every commit reachable from the refs (each a commit) of
# the repository <git dir>, oldest first, as a commit whose tree is "<name>/<its tree>" (an empty tree stays empty);
# writes <map dir>/<old sha> holding the new sha. Fails when git fails.
prefix_history() {
  local gd="$1" name="$2" maps="$3" rec line sha parents tree new p np an ae ad cn ce cd msg
  shift 3
  [ $# -gt 0 ] || return 0
  mkdir -p "$maps"
  while IFS= read -r -d '' rec; do
    line="${rec%%$'\x1f'*}"
    rec="${rec#*$'\x1f'}"
    sha="${line%% *}"
    parents=""
    [ "$line" = "$sha" ] || parents="${line#* }"
    IFS=$'\x1f' read -r tree an ae ad cn ce cd <<<"${rec%%$'\x1f\x1e'*}"
    msg="${rec#*$'\x1f\x1e'}"
    if [ "$tree" != "$ITEM_EMPTY_TREE" ]; then
      tree="$(printf '040000 tree %s\t%s\n' "$tree" "$name" | git --git-dir="$gd" mktree)" || return 1
    fi
    np=()
    for p in $parents; do
      [ -f "$maps/$p" ] || return 1
      np+=(-p "$(cat "$maps/$p")")
    done
    new="$(printf '%s' "$msg" | GIT_AUTHOR_NAME="$an" GIT_AUTHOR_EMAIL="$ae" GIT_AUTHOR_DATE="$ad" \
      GIT_COMMITTER_NAME="$cn" GIT_COMMITTER_EMAIL="$ce" GIT_COMMITTER_DATE="$cd" \
      git --git-dir="$gd" commit-tree "$tree" ${np[@]+"${np[@]}"} -F -)" || return 1
    printf '%s\n' "$new" >"$maps/$sha"
  done < <(git --git-dir="$gd" log -z --reverse --topo-order --date=raw \
    --format='%H %P%x1f%T%x1f%an%x1f%ae%x1f%ad%x1f%cn%x1f%ce%x1f%cd%x1f%x1e%B' "$@" --)
}

# prefix_tags <git dir> <name> <map dir> <ref prefix>: makes refs/tags/<name>/<tag> for each ref <ref prefix>/<tag>
# (the item's tags, fetched there): a lightweight tag on the mapped commit, an annotated one recreated with git mktag
# (its tagger and message kept, its object the mapped commit, its name <name>/<tag>). Prints one line per tag:
# "renamed<TAB><tag>" or "left<TAB><tag><TAB><why>" (a tag of a tag, of a tree or a blob). Fails when a tag made does
# not point at the map of its old commit.
prefix_tags() {
  local gd="$1" name="$2" maps="$3" src="$4" ref type obj ptype pobj tag mapped new
  while IFS=$'\t' read -r ref type obj ptype pobj; do
    [ -n "$ref" ] || continue
    tag="${ref#"$src"/}"
    if [ "$type" = commit ]; then
      [ -f "$maps/$obj" ] || return 1
      mapped="$(cat "$maps/$obj")"
      git --git-dir="$gd" update-ref "refs/tags/$name/$tag" "$mapped" "" || return 1
    elif [ "$type" = tag ] && [ "$ptype" = commit ]; then
      [ -f "$maps/$pobj" ] || return 1
      mapped="$(cat "$maps/$pobj")"
      new="$(git --git-dir="$gd" cat-file tag "$obj" | NEW="$mapped" NAME="$name/$tag" awk '
        !h && /^object / { print "object " ENVIRON["NEW"]; next }
        !h && /^tag / { print "tag " ENVIRON["NAME"]; next }
        /^$/ { h = 1 }
        { print }' | git --git-dir="$gd" mktag)" || return 1
      git --git-dir="$gd" update-ref "refs/tags/$name/$tag" "$new" "" || return 1
    else
      printf 'left\t%s\t%s\n' "$tag" "it points at a ${ptype:-$type}, not a commit"
      continue
    fi
    [ "$(git --git-dir="$gd" rev-parse "refs/tags/$name/$tag^{commit}")" = "$mapped" ] || return 1
    printf 'renamed\t%s\n' "$tag"
  done < <(git --git-dir="$gd" for-each-ref \
    --format='%(refname)%09%(objecttype)%09%(objectname)%09%(*objecttype)%09%(*objectname)' "$src")
}
