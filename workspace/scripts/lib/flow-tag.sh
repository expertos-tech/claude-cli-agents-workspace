# shellcheck shell=bash
# The version tags of the git flow: a tag is checked before anything moves and never moved, overwritten or reused
# (BR-15 of git-flow); its object is written with no ref and pushed with the branch it marks. Sourced by
# scripts/aiwp-flow.sh (the promotions and the fixes). <src> is a source repo (projects/<repo>, a physical path). A
# function that refuses prints "error: <why>" on stderr and returns 1; the caller says what did not move, in the words
# it passes (<unchanged>: "nothing moved").

TAG_REMOTE=""

# tag_check <src> <tag> <commit> <unchanged>
# Checks a version tag before anything moves: a tag of that name on another commit, here or on the remote, fails (a
# tag is never moved), and so do a lightweight local tag and two different tag objects here and there. Sets
# TAG_REMOTE to the remote's tag object when the remote already holds it on that commit.
tag_check() {
  local src="$1" tag="$2" commit="$3" unchanged="$4" lines remote_commit
  TAG_REMOTE=""
  if git -C "$src" rev-parse -q --verify "refs/tags/$tag" >/dev/null; then
    if [ "$(git -C "$src" rev-parse "refs/tags/$tag^{commit}")" != "$commit" ]; then
      echo "error: $tag exists on another commit; a tag is never moved: $unchanged, choose another version" >&2
      return 1
    fi
    if [ "$(git -C "$src" cat-file -t "refs/tags/$tag")" != tag ]; then
      echo "error: $tag exists here as a lightweight tag; a release tag is annotated and never moved: $unchanged, tell the human" >&2
      return 1
    fi
  fi
  git -C "$src" remote get-url origin >/dev/null 2>&1 || return 0
  lines="$(timeout 120 git -C "$src" ls-remote origin "refs/tags/$tag" "refs/tags/$tag^{}")" ||
    {
      echo "error: could not read the tags of the remote: $unchanged" >&2
      return 1
    }
  TAG_REMOTE="$(printf '%s\n' "$lines" | awk -v r="refs/tags/$tag" '$2 == r { print $1 }')"
  remote_commit="$(printf '%s\n' "$lines" | awk -v r="refs/tags/$tag^{}" '$2 == r { print $1 }')"
  [ -n "$remote_commit" ] || remote_commit="$TAG_REMOTE"
  if [ -n "$TAG_REMOTE" ] && [ "$remote_commit" != "$commit" ]; then
    echo "error: $tag exists on the remote on another commit; a tag is never moved: $unchanged, choose another version" >&2
    return 1
  fi
  if [ -n "$TAG_REMOTE" ] && git -C "$src" rev-parse -q --verify "refs/tags/$tag" >/dev/null &&
    [ "$(git -C "$src" rev-parse "refs/tags/$tag")" != "$TAG_REMOTE" ]; then
    echo "error: $tag exists here and on the remote as different tags; a tag is never moved: $unchanged, tell the human" >&2
    return 1
  fi
  return 0
}

# tag_object <src> <tag> <commit>
# Writes the annotated tag object of a version tag on the commit, with no ref (git mktag), and prints its sha: the
# promotion pushes it with the branches it marks, in one push, and makes the local ref only once the remote holds it,
# so a refused push leaves no tag anywhere.
tag_object() {
  local src="$1" tag="$2" commit="$3" ident
  ident="$(git -C "$src" var GIT_COMMITTER_IDENT)" || return 1
  printf 'object %s\ntype commit\ntag %s\ntagger %s\n\n%s\n' "$commit" "$tag" "$ident" "$tag" | git -C "$src" mktag
}
