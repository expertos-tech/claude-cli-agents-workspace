# shellcheck shell=bash
# stack-images.sh: the image tags of a final stack, for aiwp-stack.sh: rollback-latest and rollback-<stamp> before a
# build, published-<stamp>-<sha> after it, the newest 3 of each kept. Sourced after side-common.sh.

# image_name <ref>: an image reference with no tag.
image_name() {
  echo "${1%:*}"
}

# stack_images <folder> <compose options>: "<image reference> <image id>" of each container of the stack.
stack_images() {
  local folder="$1"
  shift
  (cd "$folder" && docker compose "$@" ps -aq) | while IFS= read -r id; do
    [ -n "$id" ] && docker inspect -f '{{.Config.Image}} {{.Image}}' "$id"
  done | sort -u
}

# stamped_tags <name> <prefix>: its tags <prefix>-<yyyymmdd>-<hhmmss>..., the newest first.
stamped_tags() {
  docker image ls --format '{{.Tag}}' "$1" | { grep -E "^$2-[0-9]{8}-[0-9]{6}" || true; } | sort -r
}

# prune_tags <name> <prefix>: keeps the newest 3; removes only the tag, never an image another tag uses.
prune_tags() {
  local name="$1" tag
  stamped_tags "$name" "$2" | tail -n +4 | while IFS= read -r tag; do
    if docker image rm "$name:$tag" >/dev/null 2>&1; then echo "untagged: $name:$tag"; else echo "attention: kept $name:$tag (in use)"; fi
  done
}

# checkpoint <name> <image> <stamp> <said>: an image tagged for rollback.
checkpoint() {
  docker tag "$2" "$1:rollback-latest"
  docker tag "$2" "$1:rollback-$3"
  echo "rollback: $1:rollback-latest ($4)"
  prune_tags "$1" rollback
}

# tag_rollback <folder> <stamp> <compose options>: the images the stack runs now; for one with no container (the stack is
# down), its newest published tag, when there is one.
tag_rollback() {
  local folder="$1" stamp="$2" ref id name covered=" " last
  shift 2
  while read -r ref id; do
    [ -n "$ref" ] || continue
    name="$(image_name "$ref")"
    checkpoint "$name" "$id" "$stamp" "$id"
    covered+="$name "
  done < <(stack_images "$folder" "$@")
  while IFS= read -r ref; do
    [ -n "$ref" ] || continue
    name="$(image_name "$ref")"
    case "$covered" in *" $name "*) continue ;; esac
    last="$(stamped_tags "$name" published | head -n 1)"
    [ -n "$last" ] || { echo "first publication of $name: no checkpoint yet"; continue; }
    checkpoint "$name" "$name:$last" "$stamp" "$last"
  done < <(cd "$folder" && docker compose "$@" config --images)
}

# tag_published <folder> <stamp> <sha> <compose options>: the images the stack runs after the build.
tag_published() {
  local folder="$1" stamp="$2" sha="$3" ref id name
  shift 3
  while read -r ref id; do
    [ -n "$ref" ] || continue
    name="$(image_name "$ref")"
    docker tag "$id" "$name:published-$stamp-$sha"
    prune_tags "$name" published
  done < <(stack_images "$folder" "$@")
}
