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
# and its functions is_repo, restore_files and changed_set.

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
    echo "custom/$1 has refs made after the migration: keep it (git -C custom/$1 log) or move custom/$1/.git away yourself"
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

# parent_ours <type>: succeeds when .gitignore and the index of custom/ hold nothing made after the switch started, so
# putting the saved ones back drops nothing of the person's: .gitignore as saved or as the switch wrote it; every index
# entry outside .gitignore and <type>/ as saved; those under them as saved or as the switch left them (none under
# <type>/, .gitignore at the one written). Prints why, with the way out, otherwise.
parent_ours() {
  local t="$1" index_file before cur blob
  index_file="$(git -C "$custom" rev-parse --absolute-git-dir)/index"
  local why="custom/ has staged changes or a .gitignore made after the migration of custom/$t started (git -C custom status): set them aside and unstage them (git -C custom restore --staged <path>), then run bash scripts/custom-repos.sh apply custom/$t again"
  same_file "$custom/.gitignore" "$work/gitignore.before" || same_file "$custom/.gitignore" "$work/gitignore.after" ||
    { echo "$why"; return 1; }
  [ -f "$work/index.before" ] || return 0
  before="$(GIT_INDEX_FILE="$work/index.before" git -C "$custom" ls-files -s)"
  cur="$(GIT_INDEX_FILE="$index_file" git -C "$custom" ls-files -s)"
  [ "$(index_part "$t" out <<<"$before")" = "$(index_part "$t" out <<<"$cur")" ] || { echo "$why"; return 1; }
  [ "$(index_part "$t" in <<<"$before")" != "$(index_part "$t" in <<<"$cur")" ] || return 0
  blob="$(git -C "$custom" hash-object --path .gitignore "$work/gitignore.after" 2>/dev/null)" || blob=""
  [ "$(index_part "$t" in <<<"$cur")" = "$blob .gitignore" ] || { echo "$why"; return 1; }
}

# index_part <type> in|out: of the "git ls-files -s" lines on stdin, "<sha> <path>" of those under .gitignore and
# <type>/ (in) or of the others (out).
index_part() {
  awk -v t="$1/" -v want="$2" '{ split($0, f, "\t"); split(f[1], m, " "); p = f[2]
    inside = (p == ".gitignore" || substr(p, 1, length(t)) == t)
    if ((want == "in") == inside) print m[2] " " p }'
}

# undo_committed <type> <before> <commit>: HEAD of custom/ back to <before> while it is <commit>; nothing when it is
# <before> already; then .gitignore and the index of custom/ as they were saved. Refused, touching nothing, when they
# hold something made after the switch started (parent_ours).
undo_committed() {
  local cur
  parent_ours "$1" || return 1
  shift
  cur="$(git -C "$custom" rev-parse HEAD)"
  if [ "$cur" = "$2" ]; then
    git -C "$custom" update-ref -m "custom-repos: put back" HEAD "$1" "$2" || { echo "HEAD of custom/ could not be put back"; return 1; }
  elif [ "$cur" != "$1" ]; then
    echo "custom/ has commits made after the migration started: git -C custom log $1..HEAD"
    return 1
  fi
  restore_files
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
