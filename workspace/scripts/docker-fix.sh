#!/usr/bin/env bash
# The work behind aiwp docker-fix: records, in custom/ of a workspace, the request that moves the person's container
# stacks from the legacy folder custom/my-docker/ to custom/my-dockers/, for /request to run. Deterministic: no Docker
# command, no stack file touched; only the request file and its index entry are written, committed and pushed, from a
# temporary clone of custom/ (lib/index-driver.sh index_move_open), never in its checkout.
# shellcheck source-path=SCRIPTDIR
set -euo pipefail

# The core holding this script: the index script, its library, my-docker.py and the template come from it. The
# workspace whose custom/ is written is the argument, never inferred from this path.
core="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
NAME=docker-fix-my-dockers
TEMPLATE="$core/templates/docker-fix-request.md"
INDEX="$core/scripts/index.py"
DRIVER="$core/scripts/lib/index-driver.sh"
MY_DOCKER="$core/scripts/my-docker.py"
MARK='{{stacks}}'
KEYWORDS='["docker","my-dockers","docker-fix","stacks","volumes"]'
STEPS='[{"id":"step1","profile":["developer"],"model":"claude-opus-5-5","effort":"high","status":"pending"}]'

# Prints the command reference.
usage() {
  cat <<'USAGE'
Usage: bash scripts/docker-fix.sh <workspace>
       bash scripts/docker-fix.sh --help

The work behind aiwp docker-fix (aiwp --help): records, in custom/ of the workspace given, the request
docker-fix-my-dockers that moves the person's container stacks from the old folder custom/my-docker/ to
custom/my-dockers/, so /request docker-fix-my-dockers runs it. It runs no Docker command and touches no stack file.

What it does, in order, writing nothing until every check passed:
  1. The stacks of the old folder, from scripts/my-docker.py <workspace> legacy (its folders holding a compose.yaml);
     no old folder: nothing to fix.
  2. custom/ is a git repository of its own. Every write below is made in a temporary clone of it, on developer of
     its remote (its own branch with no remote), under .work/index-moves/ of the workspace, removed at the end
     (lib/index-driver.sh index_move_open): the checkout of custom/ gets no commit, whatever it holds.
  3. The request in the index of developer of custom/ (scripts/index.py show): in to-do or doing, it is already
     recorded: nothing written, its path printed; in dev, qa, main or the archive while the old folder remains:
     refused, naming what that folder still holds.
  4. custom/requests/to-do/docker-fix-my-dockers.md written from templates/docker-fix-request.md, its line {{stacks}}
     replaced by one line per stack (or none), never over a file that exists (in the checkout of custom/ or on
     developer); then scripts/index.py add with ready
     true, focus custom, type fix, a summary, keywords and one step (developer, claude-opus-5-5, effort high).
  5. The file and its entry committed alone as "chore(requests): add docker-fix-my-dockers" (lib/index-driver.sh
     index_commit, checked by index.py shape --add; inside Claude Code the message ends with
     [#automatic-agent-commit]).
  6. Pushed from the clone to developer of custom/ at once (index_move_publish: another session's push meanwhile is
     merged with the index merge driver, then pushed once more); then the checkout of custom/ only fast-forwards when
     it has nothing uncommitted, and stays as it was otherwise (an attention: line). With no remote, the commit goes to the branch of
     custom/ itself. A refusal anywhere: nothing written in custom/.
Then it prints the request's path and that /request docker-fix-my-dockers runs it.

Exit codes: 0 recorded, or already in to-do or doing (nothing written); 1 nothing written, the reason named (no old
folder, custom/ not a repository, its remote unreachable or with no developer, the request already in dev, qa, main
or the archive while the old folder remains, a file in the way, a core missing a file this needs, a commit index
shape refuses, a push refused twice); 2 usage error.

Examples:
  bash scripts/docker-fix.sh "$PWD"
  aiwp docker-fix
USAGE
}

# Prints an error and exits with code $1.
die() {
  local code="$1"
  shift
  echo "error: $*" >&2
  exit "$code"
}

# The index script on custom/ of the workspace.
index_cmd() { python3 -I -B "$INDEX" --root "$custom" "$@"; }

# Prints what folder $1 holds, relative to it, joined by ", ": its files, links and empty folders, at most 20 named.
held() {
  local n=0 line out=""
  while IFS= read -r line; do
    n=$((n + 1))
    if [ "$n" -le 20 ]; then out="$out${out:+, }$line"; fi
  done < <(cd "$1" && find . -mindepth 1 \( -type d -empty -o ! -type d \) -print | sed 's|^\./||' | LC_ALL=C sort)
  if [ "$n" -gt 20 ]; then out="$out and $((n - 20)) more"; fi
  printf '%s\n' "${out:-nothing (an empty folder)}"
}

# Prints the lines that replace the mark of the template: one per stack, or one saying there is none.
# shellcheck disable=SC2016  # the backticks are Markdown, printed as they are
stack_lines() {
  local i
  if [ "${#stacks[@]}" -eq 0 ]; then
    printf -- '- none: no folder of `%s/` holds a `compose.yaml`; only the folder, its other files and its references move.\n' "$old_dir"
    return 0
  fi
  for i in "${!stacks[@]}"; do
    printf -- '- `%s`: the folder `%s/%s/` and the compose project `%s` move to `%s/%s/` and `%s`.\n' \
      "${stacks[$i]}" "$old_dir" "${stacks[$i]}" "${olds[$i]}" "$new_dir" "${stacks[$i]}" "${news[$i]}"
  done
}

# Prints the request: the template with its mark line replaced by the stack lines.
render() {
  local line
  while IFS= read -r line || [ -n "$line" ]; do
    if [ "$line" = "$MARK" ]; then stack_lines; else printf '%s\n' "$line"; fi
  done <"$TEMPLATE"
}

ws=""
while [ $# -gt 0 ]; do
  case "$1" in
    --help | -h) usage; exit 0 ;;
    -*) die 2 "unknown option: $1 (bash scripts/docker-fix.sh --help)" ;;
    *) [ -z "$ws" ] || die 2 "one workspace only (bash scripts/docker-fix.sh --help)"; ws="$1" ;;
  esac
  shift
done
[ -n "$ws" ] || die 2 "the workspace is missing: bash scripts/docker-fix.sh <workspace>"
ws="$(cd "$ws" 2>/dev/null && pwd -P)" || die 1 "not a folder: $ws; nothing written"
custom="$ws/custom"
rel="requests/to-do/$NAME.md"

for f in "$TEMPLATE" "$INDEX" "$DRIVER" "$MY_DOCKER"; do
  [ -f "$f" ] || die 1 "this core has no ${f#"$core"/}: it does not know custom/my-dockers/ yet; run aiwp update first; nothing written"
done
[ "$(grep -cxF -- "$MARK" "$TEMPLATE")" = 1 ] ||
  die 1 "templates/docker-fix-request.md has no single line $MARK: run aiwp repair; nothing written"

# 1. The stacks of the old folder (my-docker.py legacy: its message, on stderr, says why when there is nothing to fix).
listing="$(AIWP_CUSTOM_DIR='' python3 -I -B "$MY_DOCKER" "$ws" legacy)" || exit 1
old_dir="" new_dir=""
stacks=() olds=() news=()
while IFS=$'\t' read -r kind a b c; do
  case "$kind" in
    folder) old_dir="$a" new_dir="$b" ;;
    stack) stacks+=("$a") olds+=("$b") news+=("$c") ;;
  esac
done <<<"$listing"
[ -n "$old_dir" ] && [ -n "$new_dir" ] || die 1 "scripts/my-docker.py legacy gave no folder line; nothing written"

# 2. custom/: a repository of its own. Every write below is made in a temporary clone of it on developer of its remote
# (index_move_open of lib/index-driver.sh), never in the checkout, and taken to developer of custom/ at once.
[ -d "$custom" ] && [ "$(git -C "$custom" rev-parse --show-toplevel 2>/dev/null)" = "$(cd "$custom" && pwd -P)" ] ||
  die 1 "custom/ is not a git repository of its own (bash scripts/setup-claude.sh clones it); nothing written"
# shellcheck source=lib/index-driver.sh
. "$DRIVER"
index_move_open "$custom" "$INDEX" "$ws/.work/index-moves" ||
  die 1 "the clone of custom/ that records the request could not be made (above); nothing written"
trap index_move_close EXIT
checkout="$custom"
custom="$INDEX_MOVE_CLONE"

# 3. The request already in the index of developer of custom/.
rc=0
out="$(index_cmd show "request:$NAME" --json 2>&1)" || rc=$?
if [ "$rc" -eq 0 ]; then
  read -r status path < <(printf '%s' "$out" | python3 -I -c '
import json, sys
item = json.load(sys.stdin)["item"]
print(item["status"], item["path"])') || die 1 "the index of custom/ gave no entry for request:$NAME; nothing written"
  case "$status" in
    to-do | doing)
      echo "already: request:$NAME is in $status: $path; nothing written"
      if [ "$status" = doing ]; then
        echo "next: it is in progress; /request $NAME resumes it, in a Claude Code session of this workspace"
      else
        echo "next: in a Claude Code session of this workspace, /request $NAME moves the stacks and their data"
      fi
      exit 0 ;;
    *)
      die 1 "request:$NAME is already in $status ($path), yet $old_dir/ remains, holding: $(held "$ws/$old_dir"). Its Execution block names why each stack stayed; once that is fixed, carry what is left with a new request (/new-request); nothing written" ;;
  esac
elif [ "$rc" -ne 2 ]; then
  die 1 "the index of custom/ cannot be read: ${out#refused: } (bash scripts/aiwp-cmds.sh index check); nothing written"
fi
[ ! -e "$checkout/$rel" ] && [ ! -L "$checkout/$rel" ] ||
  die 1 "custom/$rel exists and is not in the index: it is never overwritten; move it away, then aiwp docker-fix again; nothing written"
[ ! -e "$custom/$rel" ] && [ ! -L "$custom/$rel" ] ||
  die 1 "custom/$rel exists on developer of custom/ and is not in the index: it is never overwritten; move it away, then aiwp docker-fix again; nothing written"

# 4. The request file and its entry, in the clone.
mkdir -p "$custom/requests/to-do"
(set -C && render >"$custom/$rel") || die 1 "custom/$rel could not be written; nothing written"
stack_names="none"
if [ "${#stacks[@]}" -gt 0 ]; then
  stack_names="$(printf '%s, ' "${stacks[@]}")"
  stack_names="${stack_names%, }"
fi
summary="Move the container stacks of $old_dir/ to $new_dir/ with their data, recorded by aiwp docker-fix"
rc=0
out="$(index_cmd add request "$NAME" ready=true focus=custom type=fix "summary=$summary" "keywords=$KEYWORDS" \
  "steps=$STEPS" 2>&1)" || rc=$?
[ "$rc" -eq 0 ] || die 1 "index add of request:$NAME refused: ${out#refused: }; nothing written"

# 5. The commit of the file and its entry alone, checked by index shape before HEAD moves.
msg="chore(requests): add $NAME"$'\n\n'"- recorded by aiwp docker-fix: the stacks of $old_dir/ ($stack_names) move to $new_dir/"
[ -z "${CLAUDECODE:-}" ] || msg+=$'\n\n[#automatic-agent-commit]'
rc=0
commit="$(index_commit "$custom" "$INDEX" "$custom" "$msg" "request:$NAME --add" requests/index.json "$rel")" || rc=$?
[ "$rc" -eq 0 ] || die 1 "the commit of custom/$rel and its entry was refused (above); custom/ is as it was; nothing written"
echo "recorded: custom/$rel (request:$NAME, to-do); the stacks of $old_dir/ to move: $stack_names"
echo "committed in custom/: $(git -C "$custom" rev-parse --short "$commit") chore(requests): add $NAME"

# 6. The push, from the clone to developer of custom/; the checkout follows when it has nothing uncommitted.
index_move_publish "$INDEX" custom/ ||
  die 1 "the commit of request:$NAME was not pushed to custom/ (above): nothing written in custom/; run aiwp docker-fix again"
echo "next: in a Claude Code session of this workspace, /request $NAME moves the stacks and their data"
