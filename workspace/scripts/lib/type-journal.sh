# shellcheck shell=bash disable=SC2154  # root, custom, work: globals of scripts/custom-repos.sh
# The journal of the switch that makes custom/<type> one repository (scripts/custom-repos.sh apply): the work folder
# .work/type-repos/<type>/ ($work) keeps the build, the saved .gitignore and index of custom/, and the file journal,
# one line written before each step of the switch runs:
#   committed <custom/ HEAD before> <the commit of custom/>   HEAD of custom/ moves to it, .gitignore and the index follow
#   gitignore                                                 those two written
#   moved <name> <kept path>                                  custom/<type>/<name>/.git renamed to <kept path>
#   installed                                                 $work/build/.git renamed to custom/<type>/.git
#   proved                                                    the proof in place passed
# A run that stops anywhere (killed, a power cut) leaves the journal; the next apply reads it first (journal_resume):
# with "installed" and the switch in place it finishes, else it puts back, in reverse order, only what it finds as the
# journal left it (a compare and swap at each step), so it ends as a run with no stop would. Nothing of the person is
# deleted: a .git only moves by rename. Sourced by scripts/custom-repos.sh; it uses its globals root, custom and work,
# and its functions is_repo and changed_set.

# journal_add <word>...: appends one line to the journal.
journal_add() { printf '%s\n' "$*" >>"$work/journal"; }

# journal_has <word>: succeeds when a line of the journal starts with that word.
journal_has() { [ -f "$work/journal" ] && grep -Eq "^$1( |\$)" "$work/journal"; }

# die_at <point>: the test hook: AIWP_TEST_DIE_AT=<point> kills this script right after that point (built, committed,
# gitignore, moved:<name>, installed, proved), between a journal line and its step (journal:committed,
# journal:moved:<name>, journal:installed), or inside the removal of the work folder (removing), as a power cut would.
die_at() { [ "${AIWP_TEST_DIE_AT:-}" != "$1" ] || kill -9 $$; }

# fail_at <point>: the test hook: succeeds when AIWP_TEST_FAIL_AT=<point> (moved:<name>: the move of that .git fails
# halfway), so the step fails there and everything is put back.
fail_at() { [ "${AIWP_TEST_FAIL_AT:-}" = "$1" ]; }

# journal_refs <git dir>: the refs of a repository, one "<sha> <ref>" per line (what "installed" compares).
journal_refs() { git --git-dir="$1" for-each-ref --format='%(objectname) %(refname)'; }

# undo_installed <type>: custom/<type>/.git back to $work/build/.git, only while its refs are those it was installed
# with. Prints the reason and fails otherwise.
undo_installed() {
  local dir="$custom/$1"
  [ -e "$dir/.git" ] || return 0
  if [ -e "$work/build/.git" ]; then
    echo "custom/$1/.git and ${work#"$root"/}/build/.git both exist"
    return 1
  fi
  if [ "$(journal_refs "$dir/.git")" != "$(cat "$work/refs.installed" 2>/dev/null)" ]; then
    echo "custom/$1 has refs made after the migration: keep them by moving its .git aside (mv custom/$1/.git .work/$1-after-stop.git), then run bash scripts/custom-repos.sh apply custom/$1 again"
    return 1
  fi
  mv "$dir/.git" "$work/build/.git" || { echo "custom/$1/.git could not be moved back"; return 1; }
}

# undo_moved <type> <name> <kept path>: the kept .git back to custom/<type>/<name>/.git (core.bare false again), its
# map back into $work. Nothing when the move never happened.
undo_moved() {
  local src="$custom/$1/$2/.git" k="$root/$3" map="$root/${3%.git}.map"
  if [ -e "$k" ] && [ ! -e "$src" ]; then
    git --git-dir="$k" config core.bare false || { echo "$3: core.bare could not be set back"; return 1; }
    mv "$k" "$src" || { echo "$3 could not be moved back to custom/$1/$2/.git"; return 1; }
    [ ! -f "$map" ] || mv "$map" "$work/map/$2.map"
    return 0
  fi
  if [ ! -e "$k" ] && [ -e "$src" ]; then
    [ ! -f "$map" ] || mv "$map" "$work/map/$2.map"
    return 0
  fi
  echo "custom/$1/$2/.git and $3 are not as the journal left them"
  return 1
}

# same_file <a> <b>: succeeds when both files are missing or both hold the same bytes.
same_file() {
  if [ -e "$1" ] || [ -e "$2" ]; then cmp -s "$1" "$2"; fi
}

# inside_index <index file> <type>: "<sha> <path>" of the entries of .gitignore and <type>/ in an index of custom/.
inside_index() {
  GIT_INDEX_FILE="$1" git -C "$custom" ls-files -s -- .gitignore "$2" | awk -F'\t' '{ split($1, m, " "); print m[2] " " $2 }'
}

# inside_tree <commit> <type>: the same of the tree of a commit of custom/.
inside_tree() {
  git -C "$custom" ls-tree -r "$1" -- .gitignore "$2" | awk -F'\t' '{ split($1, m, " "); print m[3] " " $2 }'
}

# parent_ours <type> <commit>: succeeds when the .gitignore of custom/ and its index entries of .gitignore and <type>/
# (the only ones the switch touches; every other entry is never put back, so a later staged change stays) hold nothing
# made after the switch started: .gitignore as saved, as the switch wrote it or as HEAD has it; those entries as saved,
# as the switch left them (<commit>'s) or as HEAD has them. Prints why, with the commands that end it, otherwise.
parent_ours() {
  local t="$1" index_file cur
  index_file="$(git -C "$custom" rev-parse --absolute-git-dir)/index"
  local why="custom/ has a .gitignore or staged changes under .gitignore or $t/ made after the migration of custom/$t started (git -C custom status -- .gitignore $t): keep a copy of what you need, then git -C custom restore --staged -- .gitignore $t && git -C custom checkout -- .gitignore, and run bash scripts/custom-repos.sh apply custom/$t again"
  if ! same_file "$custom/.gitignore" "$work/gitignore.before" && ! same_file "$custom/.gitignore" "$work/gitignore.after" &&
    ! git -C "$custom" show HEAD:.gitignore 2>/dev/null | cmp -s - "$custom/.gitignore"; then
    echo "$why"
    return 1
  fi
  cur="$(inside_index "$index_file" "$t")"
  [ ! -f "$work/index.before" ] || [ "$cur" != "$(inside_index "$work/index.before" "$t")" ] || return 0
  [ "$cur" = "$(inside_tree "$2" "$t")" ] || [ "$cur" = "$(inside_tree HEAD "$t")" ] || { echo "$why"; return 1; }
}

# back_commit <type> <before> <cur>: prints a commit on <cur> whose tree is <cur>'s with .gitignore and <type>/ as
# <before> has them: the commit of the switch taken back while the commits made on it stay.
back_commit() {
  local t="$1" idx="$work/index.back" tree
  rm -f "$idx"
  if ! { GIT_INDEX_FILE="$idx" git -C "$custom" read-tree "$3" &&
    GIT_INDEX_FILE="$idx" git -C "$custom" rm -q -r --cached --ignore-unmatch -- .gitignore "$t" >/dev/null &&
    git -C "$custom" ls-tree -r "$2" -- .gitignore "$t" | GIT_INDEX_FILE="$idx" git -C "$custom" update-index --index-info &&
    tree="$(GIT_INDEX_FILE="$idx" git -C "$custom" write-tree)"; }; then
    rm -f "$idx"
    return 1
  fi
  rm -f "$idx"
  printf 'chore(custom): %s back into custom/\n\nIts migration into one repository stopped and was put back; the commits made meanwhile stay.\n' "$t" |
    git -C "$custom" commit-tree "$tree" -p "$3" -F -
}

# undo_committed <type> <before> <commit>: HEAD of custom/ back to <before> while it is <commit>; nothing when <commit>
# is not in its history; with commits made on <commit> (they stay), one commit on them taking .gitignore and <type>/
# back as <before> has them (back_commit), refused when they change those. Then .gitignore back when it is the one the
# switch wrote, and the index entries of .gitignore and <type>/ as HEAD has them; any other entry is left as it is.
# Refused, touching nothing, when those hold something made after the switch started (parent_ours).
undo_committed() {
  local t="$1" before="$2" commit="$3" cur back
  cur="$(git -C "$custom" rev-parse HEAD)"
  if [ "$cur" != "$commit" ] && [ "$cur" != "$before" ] && git -C "$custom" merge-base --is-ancestor "$commit" "$cur" &&
    [ "$(inside_tree "$cur" "$t")" != "$(inside_tree "$commit" "$t")" ]; then
    echo "custom/ has commits made after the migration of custom/$t started that change .gitignore or $t/ (git -C custom log ${commit:0:12}..HEAD -- .gitignore $t): take those changes back in a new commit (git -C custom revert --no-edit <each sha>), then run bash scripts/custom-repos.sh apply custom/$t again"
    return 1
  fi
  parent_ours "$t" "$commit" || return 1
  if [ "$cur" = "$commit" ]; then
    git -C "$custom" update-ref -m "custom-repos: put back" HEAD "$before" "$commit" || { echo "HEAD of custom/ could not be put back"; return 1; }
  elif [ "$cur" != "$before" ] && git -C "$custom" merge-base --is-ancestor "$commit" "$cur"; then
    if ! back="$(back_commit "$t" "$before" "$cur")" ||
      ! git -C "$custom" update-ref -m "custom-repos: put back" HEAD "$back" "$cur"; then
      echo "HEAD of custom/ could not be put back"
      return 1
    fi
  fi
  if same_file "$custom/.gitignore" "$work/gitignore.after"; then
    if [ -f "$work/gitignore.before" ]; then cp -p "$work/gitignore.before" "$custom/.gitignore"; else rm -f "$custom/.gitignore"; fi
  fi
  git -C "$custom" reset -q HEAD -- .gitignore "$t" 2>/dev/null || true
}

# journal_undo <type>: puts back, in reverse order, what the journal says the switch did. Prints the reason and fails
# at the first step it cannot put back, touching nothing more.
journal_undo() {
  local t="$1" word a b
  [ -f "$work/journal" ] || return 0
  while read -r word a b; do
    case "$word" in
      installed) undo_installed "$t" || return 1 ;;
      moved) undo_moved "$t" "$a" "$b" || return 1 ;;
      committed) undo_committed "$t" "$a" "$b" || return 1 ;;
    esac
  done < <(awk '{ l[NR] = $0 } END { for (i = NR; i > 0; i--) print l[i] }' "$work/journal")
}

# journal_in_place <type>: the switch the journal records is in place: custom/<type> a repository with the refs it was
# installed with (or later ones holding them), the commit of custom/ in the history of its HEAD, each legacy .git in
# its kept path and gone from its folder.
journal_in_place() {
  local t="$1" dir="$custom/$1" word a b ref sha
  journal_has installed && is_repo "$dir" || return 1
  while read -r word a b; do
    case "$word" in
      committed) git -C "$custom" merge-base --is-ancestor "$b" HEAD 2>/dev/null || return 1 ;;
      moved) [ -e "$root/$b" ] && [ ! -e "$dir/$a/.git" ] || return 1 ;;
    esac
  done <"$work/journal"
  while read -r sha ref; do
    case "$ref" in refs/heads/main | refs/heads/developer) ;; *) continue ;; esac
    git -C "$dir" merge-base --is-ancestor "$sha" "$ref" 2>/dev/null || return 1
  done <"$work/refs.installed"
}
