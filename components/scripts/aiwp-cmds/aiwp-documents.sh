#!/usr/bin/env bash
# aiwp-documents.sh: the document proof of a production, the same for every layout: the documents main gets from a
# version commit (the Markdown files that differ from main: the side's flow-docs.py list), each in its place and with no
# reference from it or to it broken (flow-docs.py check), and each to its standard: the side's validate.sh --only
# markdown on a copy of each document, made under the tmp/ folder of the tree that validate.sh judges (--tree) and
# removed after, with the repository's own markdownlint configuration copied beside them; when it
# fails, flow-docs.py standard keeps the findings on the lines the range wrote. A finding counts only when the
# promotion introduced it: pre-existing debt is printed, never judged. The program the profile names as
# caller.publication.documents; promote main runs it before anything is pushed.
#
# Usage: aiwp-documents.sh --docs <flow-docs.py> --validate <validate.sh> --tree <folder> <repo> <from|-> <to>
# --docs, --validate: the side's programs, absolute paths; --tree: the tree validate.sh judges its --path in, absolute;
# <repo>: the repository, absolute; <from>: the tip of main (-: a main with nothing yet, every document of <to>); <to>:
# the version commit.
# Exit: 0 passed; 1 a finding, or the proof could not run; 2 a usage error.
# Example: aiwp-documents.sh --docs /ws/scripts/flow-docs.py --validate /ws/scripts/validate.sh --tree /ws \
#   /ws/projects/acme/api 0123abc 4567def
# shellcheck source-path=SCRIPTDIR
set -uo pipefail

command_folder="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
# shellcheck source=lib/side-common.sh
. "$command_folder/lib/side-common.sh"

docs="" validate="" tree_root=""
while [ $# -gt 0 ]; do
  case "$1" in
    --docs) option_path "$@"; docs="$2"; shift 2 ;;
    --validate) option_path "$@"; validate="$2"; shift 2 ;;
    --tree) option_path "$@"; tree_root="$2"; shift 2 ;;
    --help | -h) side_usage "${BASH_SOURCE[0]}"; exit 0 ;;
    -*) die 2 "unknown option: $1" ;;
    *) break ;;
  esac
done
[ -n "$docs" ] && [ -n "$validate" ] && [ -n "$tree_root" ] && [ $# -eq 3 ] ||
  die 2 "usage: aiwp-documents.sh --docs <flow-docs.py> --validate <validate.sh> --tree <folder> <repo> <from|-> <to>"
repo="$1" from="$2" to="$3"
case "$repo" in /*) ;; *) die 2 "<repo> takes an absolute path: $repo" ;; esac
git -C "$repo" rev-parse -q --verify "$to^{commit}" >/dev/null || die 2 "$to is no commit of $repo"
range=(--repo "$repo" --to "$to")
[ "$from" = - ] || range=(--repo "$repo" --from "$from" --to "$to")
[ -d "$tree_root" ] || die 2 "--tree is not a folder: $tree_root"
rc=0
since="main ${from:0:12}"
[ "$from" != - ] || since="no main"

echo "documents: $since to ${to:0:12}: their place and references (flow-docs.py check)"
out="$(python3 -I "$docs" check "${range[@]}" 2>&1)" || rc=1
printf '%s\n' "$out" | { grep -v '^document: ' || true; } | sed 's/^/  /'
list="$(python3 -I "$docs" list "${range[@]}")" || rc=1
if [ -n "$list" ]; then
  echo "documents: their standard, validate.sh --only markdown on $(grep -c . <<<"$list") file(s)"
  dir=""
  if mkdir -p "$tree_root/tmp" && dir="$(mktemp -d "$tree_root/tmp/aiwp-documents.XXXXXX")"; then
    at="tmp/${dir##*/}"
    : >"$dir.list"
    # The repository's own markdownlint configuration goes with the copy, never judged itself.
    git -C "$repo" ls-tree --name-only "$to" | { grep '^\.markdownlint' || true; } | while IFS= read -r p; do
      git -C "$repo" show "$to:$p" >"$dir/$p" 2>/dev/null || true
    done
    while IFS= read -r p; do
      [ -n "$p" ] || continue
      if ! mkdir -p "$dir/$(dirname "$p")" || ! git -C "$repo" show "$to:$p" >"$dir/$p"; then
        echo "  $p could not be read at ${to:0:12}"
        rc=1
        continue
      fi
      printf '%s/%s\n' "$at" "$p" >>"$dir.list"
    done <<<"$list"
    if [ "$rc" = 0 ]; then
      if bash "$validate" --path "$at" --only markdown --files "$dir.list" --verbose >"$dir.lint" 2>&1; then
        echo "  standard: passed"
      else
        out="$(python3 -I "$docs" standard "${range[@]}" --at "$at" --output "$dir.lint" 2>&1)" || rc=1
        printf '%s\n' "$out" | sed -e "s#$at/##g" -e 's/^/  /'
      fi
    fi
    rm -rf "${dir:?}" "$dir.list" "$dir.lint"
  else
    echo "  the copy of the documents under tmp/ could not be made"
    rc=1
  fi
fi
if [ "$rc" = 0 ]; then
  echo "documents: ${to:0:12}: passed"
else
  echo "documents: ${to:0:12}: FAILED (above)"
fi
exit "$rc"
