# shellcheck shell=bash
# The version tags of the git flow: a tag is checked before anything moves and never moved, overwritten or reused
# (BR-15 of git-flow); its object is written with no ref and pushed with the branch it marks. Sourced by
# scripts/aiwp-gate.sh (a way-down step) and the older scripts/aiwp-flow.sh, kept and no longer run. <src> is a source repo (projects/<repo>, a physical path). A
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

# tag_object <src> <tag> <commit> [<message>]
# Writes the annotated tag object of a version tag (or of a descent tag) on the commit, with no ref (git mktag), and
# prints its sha: the promotion pushes it with the branches it marks, in one push, and makes the local ref only once
# the remote holds it, so a refused push leaves no tag anywhere. The message is the tag's name unless one is given
# (a fix: "v1.4.7: a patch of v1.4.6", scripts/flow-bugfix.py).
tag_object() {
  local src="$1" tag="$2" commit="$3" message="${4:-$2}" ident
  ident="$(git -C "$src" var GIT_COMMITTER_IDENT)" || return 1
  printf 'object %s\ntype commit\ntag %s\ntagger %s\n\n%s\n' "$commit" "$tag" "$ident" "$message" | git -C "$src" mktag
}

# tag_message <src> <tag object>
# Prints the message of an annotated tag object (the text after its header), or nothing when it is no tag object.
tag_message() {
  [ "$(git -C "$1" cat-file -t "$2" 2>/dev/null)" = tag ] || return 0
  git -C "$1" cat-file tag "$2" | awk 'body { print; next } /^$/ { body = 1 }'
}

# tag_object_on <src> <tag object> <tag> <commit>
# Succeeds when the object is an annotated tag named <tag> on <commit>.
tag_object_on() {
  [ "$(git -C "$1" cat-file -t "$2" 2>/dev/null)" = tag ] &&
    git -C "$1" cat-file tag "$2" | awk -v o="object $4" -v t="tag $3" '/^$/ { h = 1 } !h && $0 == o { a = 1 } !h && $0 == t { b = 1 } END { exit !(a && b) }'
}

# tag_down_file <root> <src> <way-down branch>
# Prints the file where a step of the way down of a fix keeps its version (.work/merges/<repo>/<branch, / as _>.version,
# beside the log of the branch): one line "<carries><TAB><action><TAB><tag><TAB><label><TAB><message>", the version
# tag the step carries and what the branch below becomes by scripts/flow-bugfix.py down-version ("-" for none). bugfix
# down writes it; the gate's merge of the step reads it to push the new candidate tag and the descent tag with the
# branch. It outlives the clone, so a step resumed from its remote branch keeps its decision.
tag_down_file() {
  printf '%s/.work/merges/%s/%s.version\n' "$1" "$(flow_repo_key "$1" "$2")" "${3//\//_}"
}
